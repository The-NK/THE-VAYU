package com.vayu.agent

import androidx.compose.runtime.collectAsState
import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.core.content.ContextCompat
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import com.vayu.agent.data.EncryptedMemoryStore
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.domain.recovery.PairingRestorePolicy
import com.vayu.agent.ui.ConfirmEngineDialog
import com.vayu.agent.ui.PairingDialog
import com.vayu.agent.ui.VayuNavHost
import com.vayu.agent.ui.command.CommandViewModel
import com.vayu.agent.ui.theme.VayuTheme
import com.vayu.agent.voice.VoiceInputManager

class MainActivity : ComponentActivity() {

    private lateinit var viewModel: CommandViewModel

    override fun onStop() {
        viewModel.stopVoice()
        super.onStop()
    }

    override fun onResume() {
        super.onResume()
        com.vayu.agent.service.VayuFloatingOrbService.stopIfRevoked(this)
        if (::viewModel.isInitialized &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) !=
            PackageManager.PERMISSION_GRANTED
        ) {
            viewModel.onMicrophoneAccessLost()
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        openLink(intent)
        stopListeningFromNotice(intent)
    }

    private fun stopListeningFromNotice(intent: Intent?) {
        if (intent?.action == com.vayu.agent.voice.ListeningNotice.ACTION_STOP && ::viewModel.isInitialized) {
            viewModel.stopVoice()
        }
    }

    private fun openLink(intent: Intent) {
        if (
            PairingRestorePolicy.shouldOfferLaunchLink(
                paired = ::viewModel.isInitialized && viewModel.uiState.value.paired,
                viewAction = intent.action == Intent.ACTION_VIEW,
                data = intent.dataString
            )
        ) {
            intent.dataString?.let(viewModel::offerEngine)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        viewModel = ViewModelProvider(
            this,
            object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T {
                    val store = runCatching { EncryptedMemoryStore(applicationContext) }.getOrNull()
                    return CommandViewModel(
                        repository = VayuRepository(),
                        voiceManager = VoiceInputManager(applicationContext),
                        savedLink = store?.getEngineLink(),
                        saveLink = { store?.saveEngineLink(it) },
                        savedSessionToken = store?.getSessionToken(),
                        savedSessionId = store?.getSessionId(),
                        saveSessionToken = { store?.saveSessionToken(it) },
                        saveSessionId = { store?.saveSessionId(it) }
                    ) as T
                }
            }
        )[CommandViewModel::class.java]
        openLink(intent)
        stopListeningFromNotice(intent)

        setContent {
            val state = viewModel.uiState.collectAsState().value
            VayuTheme(darkTheme = state.darkTheme) {
                if (state.paired) VayuNavHost(viewModel = viewModel)
                else PairingDialog(viewModel, state)
                ConfirmEngineDialog(viewModel, state)
            }
        }
    }
}
