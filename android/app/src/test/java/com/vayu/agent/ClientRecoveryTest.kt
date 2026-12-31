package com.vayu.agent

import com.vayu.agent.domain.model.TaskFeedItem
import com.vayu.agent.domain.model.TaskStage
import com.vayu.agent.domain.recovery.ClientRecovery
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ClientRecoveryTest {
    @Test
    fun unverifiedLocalCardsAreNotAskedOfThePc() {
        val local = task("offline_abcd", TaskStage.UNCERTAIN)
        assertTrue(ClientRecovery.isUnverified(local))
        assertFalse(ClientRecovery.canAskPc(local))
        assertTrue(ClientRecovery.canAskPc(task("t1", TaskStage.UNCERTAIN)))
    }

    @Test
    fun aLateExecutingUpdateCannotReplaceACompletedTask() {
        val completed = task("t1", TaskStage.COMPLETED)
        assertTrue(ClientRecovery.keepExisting(completed, task("t1", TaskStage.EXECUTING)))
        assertFalse(ClientRecovery.keepExisting(completed, task("t1", TaskStage.COMPLETED)))
        assertFalse(ClientRecovery.keepExisting(task("t1", TaskStage.UNCERTAIN), task("t1", TaskStage.COMPLETED)))
    }

    @Test
    fun prolongedFollowMissesAreLabeledWithoutInventingCompletion() {
        assertFalse(ClientRecovery.shouldLabelFollowDisconnect(2))
        assertTrue(ClientRecovery.shouldLabelFollowDisconnect(3))
        val message = ClientRecovery.followDisconnectMessage()
        assertTrue(message.contains("last known", ignoreCase = true))
        assertTrue(message.contains("Nothing was marked complete"))
        assertTrue(ClientRecovery.isFollowDisconnect(message))
        assertFalse(ClientRecovery.isFollowDisconnect("Opened Notepad."))
    }

    @Test
    fun taskListRestoreRetriesOnlyWhileTheSameSessionStaysLive() {
        assertTrue(ClientRecovery.shouldRetryTaskListRestore(1, sessionLive = true, paired = true))
        assertTrue(ClientRecovery.shouldRetryTaskListRestore(2, sessionLive = true, paired = true))
        assertFalse(ClientRecovery.shouldRetryTaskListRestore(3, sessionLive = true, paired = true))
        assertFalse(ClientRecovery.shouldRetryTaskListRestore(1, sessionLive = false, paired = true))
        assertFalse(ClientRecovery.shouldRetryTaskListRestore(1, sessionLive = true, paired = false))
        assertTrue(ClientRecovery.shouldRetryLiveSessionRead(1, sessionLive = true, paired = true))
        assertFalse(ClientRecovery.shouldRetryLiveSessionRead(3, sessionLive = true, paired = true))
        assertFalse(ClientRecovery.shouldRetryLiveSessionRead(1, sessionLive = false, paired = true))
    }

    private fun task(id: String, status: TaskStage) = TaskFeedItem(
        taskId = id,
        userInput = "study",
        status = status,
        summary = "summary"
    )
}
