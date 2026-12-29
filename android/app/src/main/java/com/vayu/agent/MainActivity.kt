package com.vayu.agent

import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.material3.*
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import com.vayu.agent.data.VayuRepository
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

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)


        viewModel = ViewModelProvider(
            this,
            object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T {
                    return CommandViewModel(VayuRepository(), VoiceInputManager(applicationContext)) as T
                }
            }
        )[CommandViewModel::class.java]

        setContent {
            val state = viewModel.uiState.collectAsState().value
            VayuTheme(darkTheme = state.darkTheme) {
                if (state.paired) VayuNavHost(viewModel = viewModel)
                else {
                    val key = remember { mutableStateOf("") }
                    AlertDialog(
                        onDismissRequest = {},
                        title = { Text("Pair your device") },
                        text = {
                            OutlinedTextField(
                                value = key.value, onValueChange = { key.value = it },
                                visualTransformation = androidx.compose.ui.text.input.PasswordVisualTransformation(),
                                singleLine = true, label = { Text("Pairing key") },
                                supportingText = { Text(state.statusBanner ?: "Private HTTPS engine required") }
                            )
                        },
                        confirmButton = {
                            Button(enabled = !state.isThinking, onClick = {
                                viewModel.pair(key.value.trim())
                                key.value = ""
                            }) { Text("Connect") }
                        }
                    )
                }
            }
        }
    }
}
