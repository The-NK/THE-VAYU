package com.vayu.agent.domain.recovery

import com.vayu.agent.domain.model.TaskFeedItem
import com.vayu.agent.domain.model.TaskStage

/** Client recovery that does not invent a completed result or resend a lost command. */
object ClientRecovery {
    private val terminal = setOf(
        TaskStage.COMPLETED,
        TaskStage.FAILED,
        TaskStage.CANCELLED,
        TaskStage.BLOCKED
    )

    fun isUnverified(task: TaskFeedItem): Boolean = task.taskId.startsWith("offline_")

    fun canAskPc(task: TaskFeedItem): Boolean =
        task.status == TaskStage.UNCERTAIN && !isUnverified(task)

    fun keepExisting(current: TaskFeedItem?, incoming: TaskFeedItem): Boolean {
        if (current == null || current.taskId != incoming.taskId) return false
        return current.status in terminal && incoming.status !in terminal
    }

    fun lostReplyMessage(): String =
        "Command unverified. Check activity before retrying. The typed command is still here."

    fun sessionExpiredMessage(): String = "Session expired. Pair again."

    const val FOLLOW_MISS_LIMIT = 3

    fun shouldLabelFollowDisconnect(missedFetches: Int): Boolean =
        missedFetches >= FOLLOW_MISS_LIMIT

    fun followDisconnectMessage(): String =
        "Can’t reach your PC. The last known task state is still showing. Nothing was marked complete."

    fun isFollowDisconnect(banner: String?): Boolean =
        banner == followDisconnectMessage()

    const val TASK_LIST_RETRY_LIMIT = 3
    const val TASK_LIST_RETRY_DELAY_MS = 400L

    fun shouldRetryTaskListRestore(
        failedAttempts: Int,
        sessionLive: Boolean,
        paired: Boolean
    ): Boolean = sessionLive && paired && failedAttempts < TASK_LIST_RETRY_LIMIT

    fun shouldRetryLiveSessionRead(
        failedAttempts: Int,
        sessionLive: Boolean,
        paired: Boolean
    ): Boolean = shouldRetryTaskListRestore(failedAttempts, sessionLive, paired)
}
