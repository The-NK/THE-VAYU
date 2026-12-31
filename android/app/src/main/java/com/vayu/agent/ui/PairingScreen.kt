package com.vayu.agent.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.text.input.PasswordVisualTransformation
import com.vayu.agent.ui.command.CommandViewModel
import com.vayu.agent.ui.command.VayuUiState

/** Any web page can open a pairing link, so nothing changes until the owner agrees to the address. */
@Composable
fun ConfirmEngineDialog(viewModel: CommandViewModel, state: VayuUiState) {
    val offered = state.offeredEngine ?: return
    AlertDialog(
        onDismissRequest = viewModel::declineEngine,
        title = { Text("Connect to this PC?") },
        text = {
            Text(
                "Address: ${offered.address}\nAccount: ${offered.accountId}\n\n" +
                    "Continue only if you just opened this link from Vayu on your own PC " +
                    "and it shows the same address." +
                    if (state.paired) " You’ll be signed out of the current PC." else ""
            )
        },
        confirmButton = { Button(onClick = viewModel::acceptEngine) { Text("Continue") } },
        dismissButton = { TextButton(onClick = viewModel::declineEngine) { Text("Cancel") } }
    )
}

@Composable
fun PairingDialog(viewModel: CommandViewModel, state: VayuUiState) {
    if (state.engine == null && !state.builtInEngine) LinkDialog(viewModel, state)
    else CodeDialog(viewModel, state)
}

@Composable
private fun LinkDialog(viewModel: CommandViewModel, state: VayuUiState) {
    var link by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = {},
        title = { Text("Pair with your PC") },
        text = {
            Column {
                Text(
                    "On your PC, open Vayu, then Settings, Tools & devices, Create pairing challenge. " +
                        "Scan the QR code with this phone, or paste the link here."
                )
                OutlinedTextField(
                    value = link, onValueChange = { link = it }, singleLine = true,
                    label = { Text("Pairing link") },
                    supportingText = { state.statusBanner?.let { Text(it) } }
                )
            }
        },
        confirmButton = {
            Button(enabled = link.isNotBlank(), onClick = { viewModel.offerEngine(link) }) { Text("Continue") }
        }
    )
}

@Composable
private fun CodeDialog(viewModel: CommandViewModel, state: VayuUiState) {
    var secret by remember { mutableStateOf("") }
    var useCode by remember { mutableStateOf(true) }
    var typedAccount by remember { mutableStateOf("") }
    val account = state.engine?.accountId ?: typedAccount
    AlertDialog(
        onDismissRequest = {},
        title = { Text("Pair with your PC") },
        text = {
            Column {
                state.engine?.let { Text("${it.address} · ${it.accountId}") }
                if (useCode && state.engine == null) {
                    OutlinedTextField(
                        value = typedAccount, onValueChange = { typedAccount = it },
                        singleLine = true, label = { Text("Account ID from desktop") }
                    )
                }
                OutlinedTextField(
                    value = secret, onValueChange = { secret = it },
                    visualTransformation = PasswordVisualTransformation(),
                    singleLine = true, label = { Text(if (useCode) "One-time code" else "Pairing key") },
                    supportingText = { state.statusBanner?.let { Text(it) } }
                )
                TextButton(enabled = !state.isThinking, onClick = {
                    secret = ""
                    useCode = !useCode
                }) { Text(if (useCode) "Use pairing key" else "Use one-time code") }
                if (state.engine != null) {
                    TextButton(enabled = !state.isThinking, onClick = viewModel::forgetEngine) {
                        Text("Use a different PC")
                    }
                }
            }
        },
        confirmButton = {
            Button(
                enabled = !state.isThinking && secret.isNotBlank() && (!useCode || account.isNotBlank()),
                onClick = {
                    viewModel.pair(secret.trim(), if (useCode) account.trim() else null)
                    secret = ""
                }
            ) { Text("Connect") }
        }
    )
}