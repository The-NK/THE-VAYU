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
    val copy = uiCopy(state.displayLocale)
    AlertDialog(
        onDismissRequest = viewModel::declineEngine,
        title = { Text(copy.confirmEngineTitle) },
        text = {
            Text(
                fillUi(
                    copy.confirmEngineBody,
                    "address" to offered.address,
                    "account" to offered.accountId
                ) + if (state.paired) copy.signedOutCurrentPc else ""
            )
        },
        confirmButton = { Button(onClick = viewModel::acceptEngine) { Text(copy.continueLabel) } },
        dismissButton = { TextButton(onClick = viewModel::declineEngine) { Text(copy.cancel) } }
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
    val copy = uiCopy(state.displayLocale)
    AlertDialog(
        onDismissRequest = {},
        title = { Text(copy.pairTitle) },
        text = {
            Column {
                Text(copy.pairHelp)
                OutlinedTextField(
                    value = link, onValueChange = { link = it }, singleLine = true,
                    label = { Text(copy.pairingLink) },
                    supportingText = { state.statusBanner?.let { Text(displayKnown(state.displayLocale, it) ?: it) } }
                )
            }
        },
        confirmButton = {
            Button(enabled = link.isNotBlank(), onClick = { viewModel.offerEngine(link) }) { Text(copy.continueLabel) }
        }
    )
}

@Composable
private fun CodeDialog(viewModel: CommandViewModel, state: VayuUiState) {
    var secret by remember { mutableStateOf("") }
    var useCode by remember { mutableStateOf(true) }
    var typedAccount by remember { mutableStateOf("") }
    val account = state.engine?.accountId ?: typedAccount
    val copy = uiCopy(state.displayLocale)
    AlertDialog(
        onDismissRequest = {},
        title = { Text(copy.pairTitle) },
        text = {
            Column {
                state.engine?.let { Text("${it.address} · ${it.accountId}") }
                if (useCode && state.engine == null) {
                    OutlinedTextField(
                        value = typedAccount, onValueChange = { typedAccount = it },
                        singleLine = true, label = { Text(copy.accountIdFromDesktop) }
                    )
                }
                OutlinedTextField(
                    value = secret, onValueChange = { secret = it },
                    visualTransformation = PasswordVisualTransformation(),
                    singleLine = true, label = { Text(if (useCode) copy.oneTimeCode else copy.pairingKey) },
                    supportingText = { state.statusBanner?.let { Text(displayKnown(state.displayLocale, it) ?: it) } }
                )
                TextButton(enabled = !state.isThinking, onClick = {
                    secret = ""
                    useCode = !useCode
                }) { Text(if (useCode) copy.usePairingKey else copy.useOneTimeCode) }
                if (state.engine != null) {
                    TextButton(enabled = !state.isThinking, onClick = viewModel::forgetEngine) {
                        Text(copy.useDifferentPc)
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
            ) { Text(copy.connect) }
        }
    )
}
