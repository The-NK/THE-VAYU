package com.vayu.agent

import androidx.compose.foundation.layout.Column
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
                    val useCode = remember { mutableStateOf(true) }
                    val account = remember { mutableStateOf("") }
                    AlertDialog(
                        onDismissRequest = {},
                        title = { Text("Pair your device") },
                        text = {
                            Column {
                                if (useCode.value) {
                                    OutlinedTextField(
                                        value = account.value, onValueChange = { account.value = it },
                                        singleLine = true, label = { Text("Account ID from desktop") }
                                    )
                                }
                                OutlinedTextField(
                                    value = key.value, onValueChange = { key.value = it },
                                    visualTransformation = androidx.compose.ui.text.input.PasswordVisualTransformation(),
                                    singleLine = true, label = { Text(if (useCode.value) "One-time code" else "Pairing key") },
                                    supportingText = { Text(state.statusBanner ?: "Private HTTPS engine required") }
                                )
                                TextButton(enabled = !state.isThinking, onClick = {
                                    key.value = ""
                                    useCode.value = !useCode.value
                                }) { Text(if (useCode.value) "Use pairing key" else "Use one-time code") }
                            }
                        },
                        confirmButton = {
                            Button(enabled = !state.isThinking && key.value.isNotBlank() &&
                                (!useCode.value || account.value.isNotBlank()), onClick = {
                                viewModel.pair(key.value.trim(), if (useCode.value) account.value.trim() else null)
                                key.value = ""
                            }) { Text("Connect") }
                        }
                    )
                }
            }
        }
    }
}
