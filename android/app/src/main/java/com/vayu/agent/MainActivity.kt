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
        openLink(intent)
    }

    private fun openLink(intent: Intent) {
        if (intent.action == Intent.ACTION_VIEW) intent.dataString?.let(viewModel::offerEngine)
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
                        VayuRepository(),
                        VoiceInputManager(applicationContext),
                        store?.getEngineLink(),
                        { store?.saveEngineLink(it) }
                    ) as T
                }
            }
        )[CommandViewModel::class.java]
        if (savedInstanceState == null) openLink(intent)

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
