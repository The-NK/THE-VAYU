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
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class VayuUiState(
    val paired: Boolean = false,
    val engine: EngineEndpoint? = null,
    val offeredEngine: EngineEndpoint? = null,
    val builtInEngine: Boolean = false,
    val activeMode: AgentMode = AgentMode.AGENT,
    val darkTheme: Boolean = true,
    val reducedMotion: Boolean = false,
    val displayLocale: com.vayu.agent.ui.DisplayLocale = com.vayu.agent.ui.DisplayLocale.EN,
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
    private val saveLink: (String?) -> Unit = {},
    savedSessionToken: String? = null,
    savedSessionId: String? = null,
    private val saveSessionToken: (String?) -> Unit = {},
    private val saveSessionId: (String?) -> Unit = {}
) : ViewModel() {

    private var generation = 0
    private var sessionId = restoredSessionId(savedSessionToken, savedSessionId)

    private val _uiState = MutableStateFlow(
        VayuUiState(
            engine = savedLink?.let(EngineEndpoint::parse),
            builtInEngine = repository.hasBuiltInEngine,
            activeSessionId = sessionId
        )
    )
    val uiState: StateFlow<VayuUiState> = _uiState.asStateFlow()

    val voiceState = voiceManager?.state
    private val voiceDraft = VoiceDraftSession()
    private var liveVoiceToken = 0
    private var pendingCommandText: String? = null
    private var pendingCommandKey: String? = null
    private val liveFollows = java.util.concurrent.ConcurrentHashMap.newKeySet<String>()

    init {
        _uiState.value.engine?.let(repository::use)
        restorePersistedSession(savedSessionToken)
    }

    private fun newSessionId() = java.util.UUID.randomUUID().toString().replace("-", "")

    private fun restoredSessionId(token: String?, savedId: String?): String {
        val id = savedId?.trim().orEmpty()
        return if (repository.canRestoreSession(token) && id.isNotEmpty()) id else newSessionId()
    }

    private fun restorePersistedSession(token: String?) {
        if (token.isNullOrEmpty()) return
        repository.restoreSession(token)
        if (!repository.paired()) {
            persistClearedSession()
            return
        }
        _uiState.value = _uiState.value.copy(paired = true, activeSessionId = sessionId)
        refreshDashboard()
    }

    private suspend fun restoreEngineTasks(started: Int) {
        var failedAttempts = 0
        while (live(started) && repository.paired()) {
            val tasks = repository.fetchTasks()
            if (!live(started)) return
            if (!repository.paired()) {
                dropExpiredSession(started)
                return
            }
            if (tasks != null) {
                applyRestoredTasks(tasks, started)
                return
            }
            failedAttempts += 1
            if (!ClientRecovery.shouldRetryTaskListRestore(failedAttempts, live(started), repository.paired())) {
                dropExpiredSession(started)
                return
            }
            delay(ClientRecovery.TASK_LIST_RETRY_DELAY_MS)
        }
        dropExpiredSession(started)
    }

    private fun applyRestoredTasks(tasks: List<TaskFeedItem>, started: Int) {
        if (!live(started) || !repository.paired()) return
        var restoredInFlight = emptyList<TaskFeedItem>()
        _uiState.update { state ->
            val current = state.recentTasks
            val fromEngine = tasks.map { incoming ->
                val local = current.find { it.taskId == incoming.taskId }
                if (ClientRecovery.keepExisting(local, incoming)) local!! else incoming
            }
            val localOnly = current.filter { local -> fromEngine.none { it.taskId == local.taskId } }
            val merged = (fromEngine + localOnly).take(25)
            restoredInFlight = merged.filter { it.status == TaskStage.EXECUTING || it.checking }
            state.copy(
                recentTasks = merged,
                activeTask = merged.firstOrNull() ?: state.activeTask
            )
        }
        restoredInFlight.forEach { task ->
            viewModelScope.launch { follow(task, started) }
        }
    }

    private fun persistLiveSession() {
        saveSessionToken(repository.sessionForStore())
        saveSessionId(sessionId)
    }

    private fun persistClearedSession() {
        saveSessionToken(null)
        saveSessionId(null)
    }

    private fun dropExpiredSession(started: Int) {
        if (!live(started) || repository.paired()) return
        val draft = _uiState.value.commandInput
        persistClearedSession()
        _uiState.value = signedOut(ClientRecovery.sessionExpiredMessage()).copy(commandInput = draft)
    }

    private fun beginSession() {
        generation += 1
        sessionId = newSessionId()
        pendingCommandText = null
        pendingCommandKey = null
        persistClearedSession()
    }

    private fun live(started: Int) = started == generation

    /** Signed-out state that still remembers which PC this phone belongs to. */
    private fun signedOut(banner: String? = null) = VayuUiState(
        engine = _uiState.value.engine,
        builtInEngine = repository.hasBuiltInEngine,
        darkTheme = _uiState.value.darkTheme,
        reducedMotion = _uiState.value.reducedMotion,
        displayLocale = _uiState.value.displayLocale,
        activeSessionId = sessionId,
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
        beginSession()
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

    fun setDisplayLocale(locale: com.vayu.agent.ui.DisplayLocale) {
        com.vayu.agent.ui.DisplayLocaleStore.current = locale
        _uiState.value = _uiState.value.copy(displayLocale = locale)
    }

    fun dismissOnboarding() {
        _uiState.value = _uiState.value.copy(onboardingDismissed = true)
    }

    fun pair(key: String, challengeAccount: String? = null) {
        if (_uiState.value.isThinking) return
        val keepLiveSession = repository.paired()
        if (!keepLiveSession) beginSession()
        val started = generation
        _uiState.value = if (keepLiveSession) {
            _uiState.value.copy(isThinking = true, statusBanner = null)
        } else {
            signedOut().copy(isThinking = true)
        }
        viewModelScope.launch {
            val result = repository.pair(key, challengeAccount)
            if (!live(started)) return@launch
            val paired = result == VayuRepository.PairResult.PAIRED
            val banner = when (result) {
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
            if (keepLiveSession && !paired) {
                _uiState.value = _uiState.value.copy(
                    paired = true,
                    isThinking = false,
                    statusBanner = banner
                )
                return@launch
            }
            if (paired && keepLiveSession) beginSession()
            _uiState.value = signedOut(banner).copy(paired = paired, activeSessionId = sessionId)
            if (paired) {
                persistLiveSession()
                refreshDashboard()
            }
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

    fun editTaskDraft(text: String) {
        updateCommandInput(text)
    }

    fun retryReadOnlyTask(taskId: String) {
        val task = _uiState.value.recentTasks.find { it.taskId == taskId } ?: return
        val readOnly = task.mode == com.vayu.agent.domain.model.AgentMode.ASK ||
            task.mode == com.vayu.agent.domain.model.AgentMode.RESEARCH
        val failed = task.status == TaskStage.FAILED || task.status == TaskStage.CANCELLED
        if (!readOnly || !failed || task.userInput.isBlank()) {
            _uiState.value = _uiState.value.copy(
                statusBanner = "Send again only after you review this action."
            )
            return
        }
        dispatchCommand(task.userInput, isVoice = false)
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
        val started = generation
        val session = sessionId
        val commandKey = if (pendingCommandText == text && pendingCommandKey != null) {
            pendingCommandKey!!
        } else {
            java.util.UUID.randomUUID().toString()
        }
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true, statusBanner = null)
            val result = repository.submitCommand(
                text = text,
                sessionId = session,
                isVoice = isVoice,
                mode = mode,
                idempotencyKey = commandKey
            )
            if (!live(started)) return@launch
            if (!repository.paired()) {
                pendingCommandText = null
                pendingCommandKey = null
                persistClearedSession()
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
            // Drop the local unverified stub for this command; the engine result is now known.
            pendingCommandText = null
            pendingCommandKey = null
            val others = _uiState.value.recentTasks.filter {
                it.taskId != result.taskId &&
                    !(ClientRecovery.isUnverified(it) && it.userInput == text)
            }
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
            refreshAuditAndSecurity(started)
            follow(result, started)
        }
    }

    /** Work on the PC finishes after the engine has answered, so keep reading until it does. */
    private suspend fun follow(startedTask: TaskFeedItem, started: Int) {
        val key = "$started:${startedTask.taskId}"
        if (!liveFollows.add(key)) return
        try {
            var task = startedTask
            var missed = 0
            while ((task.status == TaskStage.EXECUTING || task.checking) && repository.paired() && live(started)) {
                delay(1500)
                if (!live(started)) return
                val shown = _uiState.value.recentTasks.find { it.taskId == startedTask.taskId } ?: return
                if (shown.status != TaskStage.EXECUTING && !shown.checking) return
                val next = repository.fetchTask(startedTask.taskId)
                if (!live(started)) return
                if (next == null) {
                    if (!repository.paired()) {
                        dropExpiredSession(started)
                        return
                    }
                    missed += 1
                    if (ClientRecovery.shouldLabelFollowDisconnect(missed)) {
                        _uiState.update { state ->
                            state.copy(statusBanner = ClientRecovery.followDisconnectMessage())
                        }
                    }
                    continue
                }
                missed = 0
                if (ClientRecovery.isFollowDisconnect(_uiState.value.statusBanner)) {
                    _uiState.update { state ->
                        if (ClientRecovery.isFollowDisconnect(state.statusBanner)) {
                            state.copy(statusBanner = null)
                        } else {
                            state
                        }
                    }
                }
                task = next
                replaceTask(task)
            }
            if (task !== startedTask && live(started)) refreshAuditAndSecurity(started)
        } finally {
            liveFollows.remove(key)
        }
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
        val started = generation
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true)
            val updated = repository.executePlan(taskId)
            if (!live(started)) return@launch
            if (!repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
            if (updated == null) {
                keepShownTaskUnverified(taskId, "Plan execution unverified. Check activity.")
                return@launch
            }
            val updatedList = _uiState.value.recentTasks.map {
                if (it.taskId == taskId) updated else it
            }
            _uiState.value = _uiState.value.copy(
                isThinking = false,
                activeTask = updated,
                recentTasks = updatedList
            )
            refreshAuditAndSecurity(started)
            follow(updated, started)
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
        val started = generation
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true, statusBanner = null)
            val result = action()
            if (!live(started)) return@launch
            if (!repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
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
            refreshAuditAndSecurity(started)
            follow(result, started)
        }
    }

    fun cancelTask(taskId: String) {
        val started = generation
        viewModelScope.launch {
            val cancelled = repository.cancelTask(taskId)
            if (!live(started)) return@launch
            if (!repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
            if (cancelled != null) replaceTask(cancelled)
            else _uiState.value = _uiState.value.copy(statusBanner = "Couldn’t confirm the stop. Check your PC.")
            refreshAuditAndSecurity(started)
        }
    }

    fun resolveConfirmation(taskId: String, approved: Boolean) {
        val target = _uiState.value.recentTasks.find { it.taskId == taskId }
        val started = generation
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true)
            val updated = repository.resolveConfirmation(
                taskId = taskId,
                approved = approved,
                approvalId = target?.approvalId,
                planVersion = target?.planVersion,
                approvalDigest = target?.approvalDigest
            )
            if (!live(started)) return@launch
            if (!repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
            if (updated == null) {
                keepShownTaskUnverified(taskId, "Confirmation unverified. Check activity.")
                return@launch
            }
            val updatedList = _uiState.value.recentTasks.map {
                if (it.taskId == taskId) updated else it
            }
            _uiState.value = _uiState.value.copy(
                isThinking = false,
                activeTask = updated,
                recentTasks = updatedList
            )
            voiceManager?.speakCalmConfirmation(updated.summary)
            refreshAuditAndSecurity(started)
            follow(updated, started)
        }
    }

    /** A lost confirmation or plan reply must not replace the card that was already showing. */
    private fun keepShownTaskUnverified(taskId: String, banner: String) {
        _uiState.update { state ->
            val shown = state.recentTasks.find { it.taskId == taskId }
            if (shown == null) {
                state.copy(isThinking = false, statusBanner = banner)
            } else {
                val kept = shown.copy(status = TaskStage.UNCERTAIN)
                state.copy(
                    isThinking = false,
                    activeTask = if (state.activeTask?.taskId == taskId) kept else state.activeTask,
                    recentTasks = state.recentTasks.map { if (it.taskId == taskId) kept else it },
                    statusBanner = banner
                )
            }
        }
    }

    fun reverseAuditAction(entryId: String) {
        val started = generation
        viewModelScope.launch {
            val ok = repository.reverseAuditEntry(entryId)
            if (!live(started)) return@launch
            if (!repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
            _uiState.value = _uiState.value.copy(
                statusBanner = if (ok) "Action reversed safely." else "Reversal unavailable for this item."
            )
            refreshAuditAndSecurity(started)
        }
    }

    fun togglePermission(permissionId: String, granted: Boolean) {
        val started = generation
        viewModelScope.launch {
            val ok = repository.togglePermission(permissionId, granted)
            if (!live(started)) return@launch
            if (!repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
            if (!ok) {
                _uiState.value = _uiState.value.copy(
                    statusBanner = "The permission change did not finish. Check Safety."
                )
                return@launch
            }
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
        val started = generation
        viewModelScope.launch {
            val wiped = repository.wipeAllMemory()
            if (!live(started)) return@launch
            if (!repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
            if (!wiped) {
                _uiState.value = _uiState.value.copy(
                    statusBanner = "Memory wipe did not finish. Stored memory is unchanged."
                )
                return@launch
            }
            refreshDashboard()
            _uiState.value = _uiState.value.copy(
                memoryItems = emptyList(),
                statusBanner = "All stored memory deleted."
            )
        }
    }

    fun refreshDashboard() {
        val started = generation
        viewModelScope.launch {
            restoreSafetyPermissions(started)
            if (!live(started) || !repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
            val routines = repository.readRoutines()
            val memory = repository.readMemorySummary()
            if (!live(started)) return@launch
            if (!repository.paired()) {
                dropExpiredSession(started)
                return@launch
            }
            _uiState.update { state ->
                state.copy(
                    routines = routines ?: state.routines,
                    memoryItems = memory ?: state.memoryItems
                )
            }
            refreshAuditAndSecurity(started)
            restoreEngineTasks(started)
        }
    }

    private suspend fun restoreSafetyPermissions(started: Int) {
        var failedAttempts = 0
        while (live(started) && repository.paired()) {
            val permissions = repository.readPermissions()
            if (!live(started)) return
            if (!repository.paired()) {
                dropExpiredSession(started)
                return
            }
            if (permissions != null) {
                _uiState.update { state -> state.copy(permissions = permissions) }
                return
            }
            failedAttempts += 1
            if (!ClientRecovery.shouldRetryLiveSessionRead(failedAttempts, live(started), repository.paired())) {
                return
            }
            delay(ClientRecovery.TASK_LIST_RETRY_DELAY_MS)
        }
        dropExpiredSession(started)
    }

    private suspend fun refreshAuditAndSecurity(started: Int = generation) {
        val audit = repository.readAuditLog()
        val security = repository.readSecurityStatus()
        if (!live(started)) return
        if (!repository.paired()) {
            val draft = _uiState.value.commandInput
            persistClearedSession()
            _uiState.value = signedOut(ClientRecovery.sessionExpiredMessage()).copy(commandInput = draft)
            return
        }
        _uiState.update { state ->
            state.copy(
                auditEntries = audit ?: state.auditEntries,
                securityStatus = security ?: state.securityStatus
            )
        }
    }

    override fun onCleared() {
        super.onCleared()
        voiceManager?.release()
    }
}
