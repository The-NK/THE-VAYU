package com.vayu.agent.voice

/**
 * Applies recognizer text to the editable command draft only for the live
 * capture generation. A cancelled session cannot fill a later draft, and a
 * typed edit during capture stays in the field.
 */
class VoiceDraftSession(private val gate: VoiceCaptureGate = VoiceCaptureGate()) {
    @Volatile
    private var liveToken = 0
    @Volatile
    private var draftAtStart = ""
    @Volatile
    private var userEdited = false

    fun begin(currentDraft: String): Int {
        draftAtStart = currentDraft
        userEdited = false
        liveToken = gate.begin()
        return liveToken
    }

    fun cancel() {
        gate.cancel()
        liveToken = 0
        userEdited = false
    }

    fun noteUserEdit() {
        userEdited = true
    }

    fun accepts(token: Int): Boolean = gate.accepts(token)

    fun applyTranscript(token: Int, currentDraft: String, transcript: String): String {
        if (!gate.accepts(token)) return currentDraft
        val text = transcript.trim()
        if (text.isEmpty()) return currentDraft
        if (userEdited && currentDraft != draftAtStart) return currentDraft
        return text
    }
}
