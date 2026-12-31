package com.vayu.agent

import com.vayu.agent.voice.VoiceCaptureGate
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class VoiceCaptureGateTest {
    @Test
    fun lateResultFromACancelledCaptureIsIgnored() {
        val gate = VoiceCaptureGate()
        val first = gate.begin()
        gate.cancel()
        assertFalse(gate.accepts(first))
        val second = gate.begin()
        assertFalse(gate.accepts(first))
        assertTrue(gate.accepts(second))
    }

    @Test
    fun aReplacedCaptureIgnoresThePreviousGeneration() {
        val gate = VoiceCaptureGate()
        val first = gate.begin()
        val second = gate.begin()
        assertFalse(gate.accepts(first))
        assertTrue(gate.accepts(second))
        gate.cancel()
        assertFalse(gate.accepts(second))
    }
}
