package com.vayu.agent

import com.vayu.agent.domain.model.TaskFeedItem
import com.vayu.agent.domain.model.TaskStage
import com.vayu.agent.ui.command.VayuUiState
import com.vayu.agent.ui.command.assistantStatus
import org.junit.Assert.assertEquals
import org.junit.Test

class AssistantStatusTest {
    @Test
    fun reportsTheRequiredAssistantStatesInText() {
        assertEquals("Idle", assistantStatus(VayuUiState(), listening = false))
        assertEquals("Listening", assistantStatus(VayuUiState(), listening = true))
        assertEquals("Thinking", assistantStatus(VayuUiState(isThinking = true), listening = false))
        assertEquals(
            "Waiting for approval",
            assistantStatus(
                VayuUiState(activeTask = task(TaskStage.AWAITING_CONFIRMATION)),
                listening = false
            )
        )
        assertEquals(
            "Applying",
            assistantStatus(VayuUiState(activeTask = task(TaskStage.EXECUTING)), listening = false)
        )
        assertEquals(
            "Stopped",
            assistantStatus(VayuUiState(activeTask = task(TaskStage.CANCELLED)), listening = false)
        )
        assertEquals(
            "Failed",
            assistantStatus(VayuUiState(activeTask = task(TaskStage.FAILED)), listening = false)
        )
        assertEquals(
            "Interrupted",
            assistantStatus(VayuUiState(activeTask = task(TaskStage.UNCERTAIN)), listening = false)
        )
        assertEquals(
            "Offline",
            assistantStatus(
                VayuUiState(statusBanner = "Can’t reach your PC. Use the same network."),
                listening = false
            )
        )
    }

    private fun task(status: TaskStage) = TaskFeedItem(
        taskId = "t1",
        userInput = "study",
        status = status,
        summary = "summary"
    )
}
