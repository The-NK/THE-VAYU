package com.vayu.agent.voice

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.util.Locale

data class VoiceUiState(
    val isListening: Boolean = false,
    val partialTranscript: String = "",
    val normalizedAmplitude: Float = 0f,
    val preferOnDevice: Boolean = true,
    val lastError: String? = null
)

/**
 * Privacy-respecting Android voice pipeline.
 * - Prefers on-device speech recognition when supported by Android 13+.
 * - Surfaces real-time RMS dB amplitude for the calm listening waveform.
 * - Speaks concise confirmations with calm cadence via local TextToSpeech.
 */
class VoiceInputManager(private val context: Context) {

    private val _state = MutableStateFlow(VoiceUiState())
    val state: StateFlow<VoiceUiState> = _state.asStateFlow()

    private var speechRecognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsReady = false
    private val capture = VoiceCaptureGate()

    init {
        tts = TextToSpeech(context.applicationContext) { status ->
            if (status == TextToSpeech.SUCCESS) {
                tts?.language = Locale.US
                tts?.setSpeechRate(0.95f)
                tts?.setPitch(0.95f)
                ttsReady = true
            }
        }
    }

    fun startListening(onFinalTranscript: (String) -> Unit) {
        if (android.os.Build.VERSION.SDK_INT < 31 || !SpeechRecognizer.isOnDeviceRecognitionAvailable(context)) {
            _state.value = _state.value.copy(
                lastError = "Speech recognition unavailable on this device. Use text input."
            )
            return
        }

        val token = capture.begin()
        speechRecognizer?.destroy()
        speechRecognizer = SpeechRecognizer.createOnDeviceSpeechRecognizer(context).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {
                    if (!capture.accepts(token)) return
                    _state.value = _state.value.copy(
                        isListening = true,
                        partialTranscript = "",
                        lastError = null
                    )
                }

                override fun onBeginningOfSpeech() = Unit

                override fun onRmsChanged(rmsdB: Float) {
                    if (!capture.accepts(token)) return
                    val normalized = ((rmsdB + 2f) / 12f).coerceIn(0f, 1f)
                    _state.value = _state.value.copy(normalizedAmplitude = normalized)
                }

                override fun onBufferReceived(buffer: ByteArray?) = Unit

                override fun onEndOfSpeech() {
                    if (!capture.accepts(token)) return
                    ListeningNotice.hide(context)
                    _state.value = _state.value.copy(isListening = false, normalizedAmplitude = 0f)
                }

                override fun onError(error: Int) {
                    if (!capture.accepts(token)) return
                    ListeningNotice.hide(context)
                    _state.value = _state.value.copy(
                        isListening = false,
                        normalizedAmplitude = 0f,
                        lastError = "Didn't catch that cleanly. Tap the orb or type your command."
                    )
                }

                override fun onResults(results: Bundle?) {
                    if (!capture.accepts(token)) return
                    val matches = results
                        ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    val transcript = matches?.firstOrNull().orEmpty().trim()
                    ListeningNotice.hide(context)
                    _state.value = _state.value.copy(
                        isListening = false,
                        partialTranscript = transcript,
                        normalizedAmplitude = 0f
                    )
                    if (transcript.isNotEmpty()) {
                        onFinalTranscript(transcript)
                    }
                }

                override fun onPartialResults(partialResults: Bundle?) {
                    if (!capture.accepts(token)) return
                    val partial = partialResults
                        ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                        ?.firstOrNull()
                        .orEmpty()
                    _state.value = _state.value.copy(partialTranscript = partial)
                }

                override fun onEvent(eventType: Int, params: Bundle?) = Unit
            })
        }

        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
            putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault())
        }
        speechRecognizer?.startListening(intent)
        ListeningNotice.show(context)
    }

    fun cancel() {
        capture.cancel()
        speechRecognizer?.cancel()
        tts?.stop()
        ListeningNotice.hide(context)
        _state.value = VoiceUiState()
    }

    fun stopListening() {
        capture.cancel()
        speechRecognizer?.cancel()
        ListeningNotice.hide(context)
        _state.value = _state.value.copy(isListening = false, normalizedAmplitude = 0f, partialTranscript = "")
    }

    fun speakCalmConfirmation(message: String) {
        if (ttsReady && tts?.voice?.isNetworkConnectionRequired == false && message.isNotBlank()) {
            tts?.speak(message, TextToSpeech.QUEUE_FLUSH, null, "vayu_confirm")
        }
    }

    fun release() {
        ListeningNotice.hide(context)
        speechRecognizer?.destroy()
        speechRecognizer = null
        tts?.shutdown()
        tts = null
    }
}
