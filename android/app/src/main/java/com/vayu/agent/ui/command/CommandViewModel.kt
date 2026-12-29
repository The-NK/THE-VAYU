package com.vayu.agent.ui.command

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.domain.model.AuditRecord
import com.vayu.agent.domain.model.MemoryItemUi
import com.vayu.agent.domain.model.PermissionItemUi
import com.vayu.agent.domain.model.RoutineUi
import com.vayu.agent.domain.model.SecurityDashboardUi
import com.vayu.agent.domain.model.TaskFeedItem
import com.vayu.agent.domain.model.TaskStage
import com.vayu.agent.voice.VoiceInputManager
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class VayuUiState(
    val paired: Boolean = false,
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
    val statusBanner: String? = null
)

class CommandViewModel(
    private val repository: VayuRepository = VayuRepository(),
    private val voiceManager: VoiceInputManager? = null
) : ViewModel() {

    private val _uiState = MutableStateFlow(VayuUiState())
    val uiState: StateFlow<VayuUiState> = _uiState.asStateFlow()

    val voiceState = voiceManager?.state

    fun pair(key: String) {
        if (_uiState.value.isThinking) return
        _uiState.value = VayuUiState(isThinking = true)
        viewModelScope.launch {
            val ok = repository.pair(key)
            _uiState.value = VayuUiState(paired = ok, statusBanner = if (ok) null else "Pairing failed. Check HTTPS engine and key.")
            if (ok) refreshDashboard()
        }
    }

    fun stopVoice() {
        voiceManager?.cancel()

    }

    fun updateCommandInput(value: String) {
        _uiState.value = _uiState.value.copy(commandInput = value)
    }

    fun submitTextCommand() {
        val text = _uiState.value.commandInput.trim()
        if (_uiState.value.isThinking || text.isEmpty()) return
        _uiState.value = _uiState.value.copy(commandInput = "")
        dispatchCommand(text = text, isVoice = false)
    }

    fun toggleVoiceListening() {
        val manager = voiceManager ?: return
        if (manager.state.value.isListening) {
            manager.stopListening()
        } else {
            manager.startListening { transcript ->
                updateCommandInput(transcript)
            }
        }
    }

    fun dispatchCommand(text: String, isVoice: Boolean = false) {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true, statusBanner = null)
            val result = repository.submitCommand(
                text = text,
                sessionId = _uiState.value.activeSessionId,
                isVoice = isVoice
            )
            val updatedFeed = (listOf(result) + _uiState.value.recentTasks).take(25)
            _uiState.value = _uiState.value.copy(
                isThinking = false,
                activeTask = result,
                recentTasks = updatedFeed
            )
            if (isVoice && result.summary.isNotBlank()) {
                voiceManager?.speakCalmConfirmation(result.summary)
            }
            refreshAuditAndSecurity()
        }
    }

    fun resolveConfirmation(taskId: String, approved: Boolean) {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isThinking = true)
            val updated = repository.resolveConfirmation(taskId, approved)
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
            val updated = _uiState.value.permissions.map {
                if (it.permissionId == permissionId) it.copy(granted = granted) else it
            }
            _uiState.value = _uiState.value.copy(permissions = updated)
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
            _uiState.value = VayuUiState(statusBanner = "Session expired. Pair again.")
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
