package com.vayu.agent

import com.vayu.agent.voice.VoiceDraftSession
import org.junit.Assert.assertEquals
import org.junit.Test

class VoiceDraftSessionTest {
    @Test
    fun lateTranscriptFromACancelledCaptureDoesNotFillTheDraft() {
        val session = VoiceDraftSession()
        val first = session.begin("")
        session.cancel()
        assertEquals("typed later", session.applyTranscript(first, "typed later", "cancelled speech"))
        val second = session.begin("typed later")
        assertEquals("typed later", session.applyTranscript(first, "typed later", "old speech"))
        assertEquals("new speech", session.applyTranscript(second, "typed later", "new speech"))
    }

    @Test
    fun typedEditDuringCaptureIsKeptWhenTheTranscriptArrives() {
        val session = VoiceDraftSession()
        val token = session.begin("draft")
        session.noteUserEdit()
        assertEquals("user edit", session.applyTranscript(token, "user edit", "spoken words"))
    }

    @Test
    fun emptyOrBlankTranscriptLeavesTheDraftUnchanged() {
        val session = VoiceDraftSession()
        val token = session.begin("keep me")
        assertEquals("keep me", session.applyTranscript(token, "keep me", "   "))
    }
}
