package com.vayu.agent.domain.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

enum class AgentMode(val wire: String, val label: String) {
    ASK("ask", "Ask"),
    PLAN("plan", "Plan"),
    AGENT("agent", "Agent"),
    RESEARCH("research", "Research")
}

enum class TaskStage {
    IDLE,
    LISTENING,
    THINKING,
    PLANNED,
    AWAITING_CONFIRMATION,
    EXECUTING,
    COMPLETED,
    BLOCKED,
    CANCELLED,
    FAILED,
    UNCERTAIN
}

@Serializable
data class TaskStepUi(
    val stepId: String,
    val actionType: String,
    val summary: String,
    val status: String,
    val verdict: String,
    val riskLevel: String,
    val targetApp: String = "",
    val targetPath: String = "",
    val recipient: String = "",
    val payload: String = "",
    val reason: String = "",
    val resultSummary: String = ""
)

@Serializable
data class WindowChoiceUi(val window: String, val label: String)

@Serializable
data class TaskFeedItem(
    val taskId: String,
    val userInput: String,
    val status: TaskStage,
    val summary: String,
    val mode: AgentMode = AgentMode.AGENT,
    val planVersion: Int = 1,
    val approvalId: String? = null,
    val approvalDigest: String? = null,
    val approvalExpiresAt: String? = null,
    val confirmationPrompt: String? = null,
    val blockReason: String? = null,
    val reversibleEntryId: String? = null,
    val originDevice: String = "android",
    val timestampLabel: String = "Just now",
    val steps: List<TaskStepUi> = emptyList(),
    /** Windows to pick from. Nothing can be approved until one is picked. */
    val choices: List<WindowChoiceUi> = emptyList(),
    val note: String? = null,
    val undoable: Boolean = false,
    /** The PC was asked about a move with no reply and hasn't answered yet. */
    val checking: Boolean = false
)

@Serializable
data class AuditRecord(
    @SerialName("entry_id") val entryId: String,
    val timestamp: String,
    val device: String,
    @SerialName("action_type") val actionType: String,
    val summary: String,
    val verdict: String,
    @SerialName("risk_level") val riskLevel: String,
    val outcome: String,
    val reason: String,
    val reversible: Boolean = false
)

@Serializable
data class MemoryItemUi(
    val id: String,
    val category: String,
    val title: String,
    val detail: String,
    val encryptedAtRest: Boolean = true
)

@Serializable
data class RoutineUi(
    @SerialName("routine_id") val routineId: String,
    val name: String,
    val trigger: String,
    @SerialName("command_template") val commandTemplate: String,
    val status: String = "active"
)

@Serializable
data class PermissionItemUi(
    @SerialName("permission_id") val permissionId: String,
    val title: String,
    val description: String,
    val scope: String,
    val granted: Boolean
)

@Serializable
data class SecurityDashboardUi(
    val sandboxActive: Boolean = false,
    val memoryEncrypted: Boolean = false,
    val hardBlocksActive: Int = 0,
    val blockedAttemptsLogged: Int = 0,
    val accessibilityScoped: Boolean = false
)
