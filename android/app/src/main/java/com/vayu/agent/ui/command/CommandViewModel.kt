package com.vayu.agent.ui.command

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vayu.agent.data.EngineEndpoint
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.domain.model.AgentMode
import com.vayu.agent.domain.model.AuditRecord
import com.vayu.agent.domain.model.MemoryItemUi
import com.vayu.agent.domain.model.PermissionItemUi
import com.vayu.agent.domain.model.RoutineUi
import com.vayu.agent.domain.model.SecurityDashboardUi
import com.vayu.agent.domain.model.TaskFeedItem
import com.vayu.agent.domain.model.TaskStage
import com.vayu.agent.domain.recovery.ClientRecovery
import com.vayu.agent.domain.safety.ClientPermissionPolicy
import com.vayu.agent.voice.VoiceDraftSession
import com.vayu.agent.voice.VoiceInputManager
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class VayuUiState(
    val paired: Boolean = false,
    val engine: EngineEndpoint? = null,
    val offeredEngine: EngineEndpoint? = null,
    val builtInEngine: Boolean = false,
    val activeMode: AgentMode = AgentMode.AGENT,
    val darkTheme: Boolean = true,
    val reducedMotion: Boolean = false,
    val onboardingDismissed: Boolean = false,
    val commandInput: String = "",
    val isThinking: Boolean = false,
    val activeTask: TaskFeedItem? = null,
    val recentTasks: List<TaskFeedItem> = emptyList(),
    val auditEntries: List<AuditRecord> = emptyList(),
    val memoryItems: List<MemoryItemUi> = emptyList(),
    val routines: List<RoutineUi> = emptyList(),
    val permissions: List<PermissionItemUi> = emptyList(),
    val securityStatus: SecurityDashboardUi = SecurityDashboardUi(),
    val activeSessionId: String = "primary_session",
    val statusBanner: String? = null,
    val overlayGranted: Boolean? = null
)

class CommandViewModel(
    private val repository: VayuRepository = VayuRepository(),
    private val voiceManager: VoiceInputManager? = null,
    savedLink: String? = null,
    private val saveLink: (String?) -> Unit = {}
) : ViewModel() {

    private val _uiState = MutableStateFlow(
        VayuUiState(engine = savedLink?.let(EngineEndpoint::parse), builtInEngine = repository.hasBuiltInEngine)
    )
    val uiState: StateFlow<VayuUiState> = _uiState.asStateFlow()

    val voiceState = voiceManager?.state
    private val voiceDraft = VoiceDraftSession()
    private var liveVoiceToken = 0
    private var pendingCommandText: String? = null
    private var pendingCommandKey: String? = null

    init {
        _uiState.value.engine?.let(repository::use)
    }

    /** Signed-out state that still remembers which PC this phone belongs to. */
    private fun signedOut(banner: String? = null) = VayuUiState(
        engine = _uiState.value.engine,
        builtInEngine = repository.hasBuiltInEngine,
        darkTheme = _uiState.value.darkTheme,
        reducedMotion = _uiState.value.reducedMotion,
        statusBanner = banner,
        overlayGranted = _uiState.value.overlayGranted
    )

    fun offerEngine(link: String) {
        val endpoint = EngineEndpoint.parse(link)
        _uiState.value = _uiState.value.copy(
            offeredEngine = endpoint,
            statusBanner = if (endpoint == null) "That isn’t a Vayu pairing link for a private network." else null
        )
    }

    fun declineEngine() {
        _uiState.value = _uiState.value.copy(offeredEngine = null)
    }

    fun acceptEngine() {
        val endpoint = _uiState.value.offeredEngine ?: return
        useEngine(endpoint)
    }

    fun forgetEngine() = useEngine(null)

    private fun useEngine(endpoint: EngineEndpoint?) {
        repository.use(endpoint)
        saveLink(endpoint?.link)
        _uiState.value = signedOut().copy(engine = endpoint)
    }

    fun setMode(mode: AgentMode) {
        _uiState.value = _uiState.value.copy(activeMode = mode)
    }

    fun setDarkTheme(dark: Boolean) {
        _uiState.value = _uiState.value.copy(darkTheme = dark)
    }

    fun setReducedMotion(enabled: Boolean) {
        _uiState.value = _uiState.value.copy(reducedMotion = enabled)
    }

    fun dismissOnboarding() {
        _uiState.value = _uiState.value.copy(onboardingDismissed = true)
    }

    fun pair(key: String, challengeAccount: String? = null) {
        if (_uiState.value.isThinking) return
        _uiState.value = signedOut().copy(isThinking = true)
        viewModelScope.launch {
            val result = repository.pair(key, challengeAccount)
            val paired = result == VayuRepository.PairResult.PAIRED
            _uiState.value = signedOut(
                when (result) {
                    VayuRepository.PairResult.PAIRED -> null
                    VayuRepository.PairResult.UPGRADE -> "Update Vayu to match the engine, then pair again."
                    VayuRepository.PairResult.UNTRUSTED ->
                        "This isn’t the PC you paired with. Scan a new QR code on your PC."
                    VayuRepository.PairResult.UNREACHABLE ->
                        "Can’t reach your PC. Use the same network and check that Vayu is running there."
                    VayuRepository.PairResult.CONSUMED ->
                        "That code was already used. Create a new one on your PC."
                    VayuRepository.PairResult.EXPIRED ->
                        "That code expired. Create a new one on your PC."
                    VayuRepository.PairResult.WRONG_ACCOUNT ->
                        "That code is for a different account. Scan a new QR code on your PC."
                    VayuRepository.PairResult.REJECTED ->
                        if (challengeAccount != null) "Code not accepted. Create a new one on your PC."
                        else "Pairing key not accepted."
                }
            ).copy(paired = paired)
            if (paired) refreshDashboard()
        }
    }

    fun stopVoice() {
        voiceDraft.cancel()
        liveVoiceToken = 0
        voiceManager?.cancel()
    }

    fun updateCommandInput(value: String) {
        voiceDraft.noteUserEdit()
        _uiState.value = _uiState.value.copy(commandInput = value)
    }

    fun submitTextCommand() {
        val text = _uiState.value.commandInput.trim()
        if (_uiState.value.isThinking || text.isEmpty()) return
        _uiState.value = _uiState.value.copy(commandInput = "")
        dispatchCommand(text = text, isVoice = false)
    }

    fun safetyMicrophoneGranted(): Boolean =
        ClientPermissionPolicy.safetyMicrophoneGranted(_uiState.value.permissions)

    fun requestVoiceCapture(): Boolean {
        if (voiceManager?.state?.value?.isListening == true) {
            stopVoice()
            return false
        }
        val safety = safetyMicrophoneGranted()
        if (!safety) {
            val decision = ClientPermissionPolicy.microphoneDecision(safetyGranted = false, osGranted = false)
            _uiState.value = _uiState.value.copy(statusBanner = decision.message)
            return false
        }
        return true
    }

    fun onOsMicrophonePermission(allowed: Boolean) {
        val decision = ClientPermissionPolicy.microphoneDecision(
            safetyGranted = safetyMicrophoneGranted(),
            osGranted = allowed
        )
        if (!decision.startCapture) {
            stopVoice()
            _uiState.value = _uiState.value.copy(
                commandInput = _uiState.value.commandInput,
                statusBanner = decision.message
            )
            return
        }
        startVoiceCapture()
    }

    fun onMicrophoneAccessLost() {
        if (liveVoiceToken == 0 && voiceManager?.state?.value?.isListening != true) return
        stopVoice()
        _uiState.value = _uiState.value.copy(
            commandInput = _uiState.value.commandInput,
            statusBanner = ClientPermissionPolicy.captureLostMessage()
        )
    }

    fun recordOverlayAccess(granted: Boolean) {
        val decision = ClientPermissionPolicy.overlayDecision(granted)
        _uiState.value = _uiState.value.copy(
            overlayGranted = decision.allowOverlay,
            statusBanner = if (decision.allowOverlay) _uiState.value.statusBanner else decision.message
        )
    }

    internal fun beginVoiceDraft(): Int {
        liveVoiceToken = voiceDraft.begin(_uiState.value.commandInput)
        return liveVoiceToken
    }

    fun applyRecognizedText(token: Int, transcript: String) {
        val next = voiceDraft.applyTranscript(token, _uiState.value.commandInput, transcript)
        if (next != _uiState.value.commandInput) {
            _uiState.value = _uiState.value.copy(commandInput = next, statusBanner = null)
        }
    }

    fun toggleVoiceListening() {
        if (voiceManager?.state?.value?.isListening == true) {
            stopVoice()
            return
        }
        if (!requestVoiceCapture()) return
        startVoiceCapture()
    }

    private fun startVoiceCapture() {
        val manager = voiceManager ?: return
        val token = beginVoiceDraft()
        manager.startListening { transcript ->
            applyRecognizedText(token, transcript)
        }
    }

    fun dispatchCommand(text: String, isVoice: Boolean = false) {
        val mode = _uiState.value.activeMode
        val commandKey = if (pendingCommandText == text && pendingCommandKey != null) {
            pendingCommandKey!!
        } else {
            java.util.UUID.randomUUID().toString()
        }
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true, statusBanner = null)
            val result = repository.submitCommand(
                text = text,
                sessionId = _uiState.value.activeSessionId,
                isVoice = isVoice,
                mode = mode,
                idempotencyKey = commandKey
            )
            if (!repository.paired()) {
                pendingCommandText = null
                pendingCommandKey = null
                _uiState.value = signedOut(ClientRecovery.sessionExpiredMessage()).copy(
                    commandInput = text
                )
                return@launch
            }
            if (ClientRecovery.isUnverified(result)) {
                pendingCommandText = text
                pendingCommandKey = commandKey
                val others = _uiState.value.recentTasks.filter { it.taskId != result.taskId }
                _uiState.value = _uiState.value.copy(
                    isThinking = false,
                    commandInput = text,
                    activeTask = result,
                    recentTasks = (listOf(result) + others).take(25),
                    statusBanner = ClientRecovery.lostReplyMessage()
                )
                return@launch
            }
            // A correction comes back as the task it changed, which may be in the list already.
            pendingCommandText = null
            pendingCommandKey = null
            val others = _uiState.value.recentTasks.filter { it.taskId != result.taskId }
            val updatedFeed = (listOf(result) + others).take(25)
            _uiState.value = _uiState.value.copy(
                isThinking = false,
                commandInput = "",
                activeTask = result,
                recentTasks = updatedFeed
            )
            val reply = result.note ?: result.summary
            if (isVoice && reply.isNotBlank()) {
                voiceManager?.speakCalmConfirmation(reply)
            }
            refreshAuditAndSecurity()
            follow(result)
        }
    }

    /** Work on the PC finishes after the engine has answered, so keep reading until it does. */
    private suspend fun follow(started: TaskFeedItem) {
        var task = started
        while ((task.status == TaskStage.EXECUTING || task.checking) && repository.paired()) {
            delay(1500)
            val shown = _uiState.value.recentTasks.find { it.taskId == started.taskId } ?: return
            if (shown.status != TaskStage.EXECUTING && !shown.checking) return
            task = repository.fetchTask(started.taskId) ?: continue
            replaceTask(task)
        }
        if (task !== started) refreshAuditAndSecurity()
    }

    private fun replaceTask(task: TaskFeedItem) {
        val state = _uiState.value
        val current = state.recentTasks.find { it.taskId == task.taskId }
        if (ClientRecovery.keepExisting(current, task)) return
        _uiState.value = state.copy(
            activeTask = if (state.activeTask?.taskId == task.taskId) task else state.activeTask,
            recentTasks = state.recentTasks.map { if (it.taskId == task.taskId) task else it }
        )
    }

    fun executePlan(taskId: String) {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true)
            val updated = repository.executePlan(taskId)
            val updatedList = _uiState.value.recentTasks.map {
                if (it.taskId == taskId) updated else it
            }
            _uiState.value = _uiState.value.copy(
                isThinking = false,
                activeTask = updated,
                recentTasks = updatedList
            )
            refreshAuditAndSecurity()
            follow(updated)
        }
    }

    fun chooseWindow(taskId: String, window: String) =
        update("That choice is no longer available. Ask again.") { repository.chooseWindow(taskId, window) }

    fun checkTask(taskId: String) {
        val task = _uiState.value.recentTasks.find { it.taskId == taskId } ?: return
        if (!ClientRecovery.canAskPc(task)) return
        update("Couldn’t ask your PC. Try again.") { repository.checkTask(taskId) }
    }

    fun undoTask(taskId: String) =
        update("Couldn’t put the windows back. Check your PC.") { repository.undoTask(taskId) }

    private fun update(failed: String, action: suspend () -> TaskFeedItem?) {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true, statusBanner = null)
            val result = action()
            val state = _uiState.value
            if (result == null) {
                _uiState.value = state.copy(isThinking = false, statusBanner = failed)
                return@launch
            }
            val known = state.recentTasks.any { it.taskId == result.taskId }
            _uiState.value = state.copy(
                isThinking = false,
                activeTask = result,
                recentTasks = if (known) {
                    state.recentTasks.map { if (it.taskId == result.taskId) result else it }
                } else {
                    (listOf(result) + state.recentTasks).take(25)
                }
            )
            refreshAuditAndSecurity()
            follow(result)
        }
    }

    fun cancelTask(taskId: String) {
        viewModelScope.launch {
            val cancelled = repository.cancelTask(taskId)
            if (cancelled != null) replaceTask(cancelled)
            else _uiState.value = _uiState.value.copy(statusBanner = "Couldn’t confirm the stop. Check your PC.")
            refreshAuditAndSecurity()
        }
    }

    fun resolveConfirmation(taskId: String, approved: Boolean) {
        val target = _uiState.value.recentTasks.find { it.taskId == taskId }
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true)
            val updated = repository.resolveConfirmation(
                taskId = taskId,
                approved = approved,
                approvalId = target?.approvalId,
                planVersion = target?.planVersion,
                approvalDigest = target?.approvalDigest
            )
            val updatedList = _uiState.value.recentTasks.map {
                if (it.taskId == taskId) updated else it
            }
            _uiState.value = _uiState.value.copy(
                isThinking = false,
                activeTask = updated,
                recentTasks = updatedList
            )
            voiceManager?.speakCalmConfirmation(updated.summary)
            refreshAuditAndSecurity()
            follow(updated)
        }
    }

    fun reverseAuditAction(entryId: String) {
        viewModelScope.launch {
            val ok = repository.reverseAuditEntry(entryId)
            _uiState.value = _uiState.value.copy(
                statusBanner = if (ok) "Action reversed safely." else "Reversal unavailable for this item."
            )
            refreshAuditAndSecurity()
        }
    }

    fun togglePermission(permissionId: String, granted: Boolean) {
        viewModelScope.launch {
            if (!repository.togglePermission(permissionId, granted)) return@launch
            if (permissionId == ClientPermissionPolicy.MICROPHONE && !granted) stopVoice()
            val updated = _uiState.value.permissions.map {
                if (it.permissionId == permissionId) it.copy(granted = granted) else it
            }
            _uiState.value = _uiState.value.copy(
                permissions = updated,
                statusBanner = if (permissionId == ClientPermissionPolicy.MICROPHONE && !granted) {
                    ClientPermissionPolicy.microphoneDecision(safetyGranted = false, osGranted = false).message
                } else {
                    _uiState.value.statusBanner
                }
            )
        }
    }

    fun wipeAllMemory() {
        viewModelScope.launch {
            if (!repository.wipeAllMemory()) return@launch
            refreshDashboard()
            _uiState.value = _uiState.value.copy(
                memoryItems = emptyList(),
                statusBanner = "All stored memory deleted."
            )
        }
    }

    fun refreshDashboard() {
        viewModelScope.launch {
            val perms = repository.fetchPermissions()
            val routines = repository.fetchRoutines()
            val memory = repository.fetchMemorySummary()
            _uiState.value = _uiState.value.copy(
                permissions = perms,
                routines = routines,
                memoryItems = memory
            )
            refreshAuditAndSecurity()
        }
    }

    private suspend fun refreshAuditAndSecurity() {
        val audit = repository.fetchAuditLog()
        val security = repository.fetchSecurityStatus()
        if (!repository.paired()) {
            val draft = _uiState.value.commandInput
            _uiState.value = signedOut(ClientRecovery.sessionExpiredMessage()).copy(commandInput = draft)
            return
        }
        _uiState.value = _uiState.value.copy(
            auditEntries = audit,
            securityStatus = security
        )
    }

    override fun onCleared() {
        super.onCleared()
        voiceManager?.release()
    }
}
