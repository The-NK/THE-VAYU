package com.vayu.agent.voice

/**
 * One capture generation. A stopped or replaced session must ignore late
 * recognizer callbacks so a cancelled transcript cannot fill a newer draft.
 */
class VoiceCaptureGate {
    @Volatile
    private var generation = 0

    fun begin(): Int = ++generation

    fun cancel() {
        generation += 1
    }

    fun accepts(token: Int): Boolean = token == generation
}
