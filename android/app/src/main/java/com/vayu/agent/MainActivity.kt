package com.vayu.agent

import android.Manifest
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.ui.VayuNavHost
import com.vayu.agent.ui.command.CommandViewModel
import com.vayu.agent.ui.theme.VayuTheme
import com.vayu.agent.voice.VoiceInputManager

class MainActivity : ComponentActivity() {

    private val requestAudioPermission =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { _ -> }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        requestAudioPermission.launch(Manifest.permission.RECORD_AUDIO)

        val voiceManager = VoiceInputManager(applicationContext)
        val repository = VayuRepository()
        val viewModel = ViewModelProvider(
            this,
            object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T {
                    return CommandViewModel(repository, voiceManager) as T
                }
            }
        )[CommandViewModel::class.java]

        setContent {
            VayuTheme(darkTheme = true) {
                VayuNavHost(viewModel = viewModel)
            }
        }
    }
}
