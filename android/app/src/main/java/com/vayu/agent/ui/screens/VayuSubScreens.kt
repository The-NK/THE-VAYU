package com.vayu.agent.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.DeleteOutline
import androidx.compose.material.icons.rounded.Lock
import androidx.compose.material.icons.rounded.Shield
import androidx.compose.material.icons.rounded.Undo
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.vayu.agent.ui.command.CommandViewModel
import com.vayu.agent.ui.theme.VayuBlockCrimson
import com.vayu.agent.ui.theme.VayuBorder
import com.vayu.agent.ui.theme.VayuConfirmAmber
import com.vayu.agent.ui.theme.VayuMistAccent
import com.vayu.agent.ui.theme.VayuObsidian
import com.vayu.agent.ui.theme.VayuSurface
import com.vayu.agent.ui.theme.VayuTealSafe
import com.vayu.agent.ui.theme.VayuTextMuted
import com.vayu.agent.ui.DisplayLocale
import com.vayu.agent.ui.displayKnown
import com.vayu.agent.ui.fillUi
import com.vayu.agent.ui.theme.VayuTextSecondary
import com.vayu.agent.ui.uiCopy

@Composable
fun ActiveTaskScreen(viewModel: CommandViewModel, taskId: String?) {
    val state by viewModel.uiState.collectAsState()
    val copy = uiCopy(state.displayLocale)
    val task = state.recentTasks.find { it.taskId == taskId } ?: state.activeTask

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(VayuObsidian)
            .padding(20.dp)
    ) {
        Text(copy.activeTaskPlan, style = MaterialTheme.typography.headlineLarge)
        Spacer(modifier = Modifier.height(6.dp))
        Text(
            text = copy.activeTaskHelp,
            style = MaterialTheme.typography.bodyMedium,
            color = VayuTextSecondary
        )
        Spacer(modifier = Modifier.height(20.dp))

        if (task == null) {
            Text(copy.noActiveTask, color = VayuTextMuted)
            return@Column
        }

        Surface(
            shape = RoundedCornerShape(18.dp),
            color = VayuSurface,
            border = BorderStroke(1.dp, VayuBorder),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(modifier = Modifier.padding(16.dp)) {
                Text(task.userInput, style = MaterialTheme.typography.titleMedium)
                Spacer(modifier = Modifier.height(6.dp))
                com.vayu.agent.ui.AnswerBody(task.summary, copy)
            }
        }

        Spacer(modifier = Modifier.height(16.dp))
        LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            items(task.steps) { step ->
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = VayuSurface,
                    border = BorderStroke(1.dp, VayuBorder),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Text(
                            text = "${step.actionType.uppercase()} · ${step.status.uppercase()}",
                            style = MaterialTheme.typography.labelMedium,
                            color = VayuMistAccent
                        )
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(step.summary, style = MaterialTheme.typography.bodyLarge)
                        if (step.targetApp.isNotBlank()) {
                            Text(text = fillUi(copy.confirmationTarget, "target" to step.targetApp), color = VayuTextMuted)
                        }
                        if (step.payload.isNotBlank()) {
                            Text(text = fillUi(copy.confirmationPayload, "payload" to step.payload), color = VayuTextMuted)
                        }
                        if (step.reason.isNotBlank()) {
                            Text(text = fillUi(copy.confirmationConsequence, "reason" to step.reason), color = VayuTextMuted)
                        }
                        if (step.resultSummary.isNotBlank()) {
                            Text(text = step.resultSummary, style = MaterialTheme.typography.bodyMedium)
                        }
                        Text(
                            text = fillUi(copy.policyRisk, "verdict" to step.verdict, "risk" to step.riskLevel),
                            style = MaterialTheme.typography.bodyMedium,
                            color = VayuTextMuted
                        )
                    }
                }
            }
        }
    }
}

@Composable
fun AuditLogScreen(viewModel: CommandViewModel) {
    val state by viewModel.uiState.collectAsState()
    val copy = uiCopy(state.displayLocale)

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(VayuObsidian)
            .padding(20.dp)
    ) {
        Text(copy.auditLog, style = MaterialTheme.typography.headlineLarge)
        Spacer(modifier = Modifier.height(6.dp))
        Text(
            text = copy.auditHelp,
            style = MaterialTheme.typography.bodyMedium,
            color = VayuTextSecondary
        )
        Spacer(modifier = Modifier.height(16.dp))

        LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            items(state.auditEntries, key = { it.entryId }) { entry ->
                val badgeColor = when (entry.outcome) {
                    "blocked" -> VayuBlockCrimson
                    "awaiting_confirmation" -> VayuConfirmAmber
                    "reversed" -> VayuMistAccent
                    else -> VayuTealSafe
                }
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = VayuSurface,
                    border = BorderStroke(1.dp, VayuBorder),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                text = entry.outcome.uppercase(),
                                style = MaterialTheme.typography.labelMedium,
                                color = badgeColor
                            )
                            Text(
                                text = entry.device.uppercase(),
                                style = MaterialTheme.typography.labelMedium,
                                color = VayuTextMuted
                            )
                        }
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(entry.summary, style = MaterialTheme.typography.bodyLarge)
                        Text(entry.reason, style = MaterialTheme.typography.bodyMedium, color = VayuTextSecondary)
                        if (entry.reversible) {
                            TextButton(onClick = { viewModel.reverseAuditAction(entry.entryId) }) {
                                Icon(Icons.Rounded.Undo, contentDescription = null, modifier = Modifier.size(16.dp))
                                Spacer(modifier = Modifier.width(6.dp))
                                Text(copy.reverseAction)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun MemoryScreen(viewModel: CommandViewModel) {
    val wipe = androidx.compose.runtime.remember { androidx.compose.runtime.mutableStateOf(false) }
    val state by viewModel.uiState.collectAsState()
    val copy = uiCopy(state.displayLocale)
    if (wipe.value) androidx.compose.material3.AlertDialog(
        onDismissRequest = { wipe.value = false },
        title = { Text(copy.eraseMemoryTitle) },
        confirmButton = { Button(onClick = { wipe.value = false; viewModel.wipeAllMemory() }) { Text(copy.erase) } },
        dismissButton = { Button(onClick = { wipe.value = false }) { Text(copy.cancel) } }
    )

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(VayuObsidian)
            .padding(20.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column {
                Text(copy.memory, style = MaterialTheme.typography.headlineLarge)
                Text(
                    text = copy.memoryHelp,
                    style = MaterialTheme.typography.bodyMedium,
                    color = VayuTextSecondary
                )
            }
            Button(
                onClick = { wipe.value = true },
                colors = ButtonDefaults.buttonColors(
                    containerColor = VayuBlockCrimson.copy(alpha = 0.2f),
                    contentColor = VayuBlockCrimson
                ),
                shape = RoundedCornerShape(12.dp)
            ) {
                Icon(Icons.Rounded.DeleteOutline, contentDescription = null, modifier = Modifier.size(16.dp))
                Spacer(modifier = Modifier.width(6.dp))
                Text(copy.wipe)
            }
        }

        Spacer(modifier = Modifier.height(16.dp))

        LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            items(state.memoryItems) { item ->
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = VayuSurface,
                    border = BorderStroke(1.dp, VayuBorder),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                Icons.Rounded.Lock,
                                contentDescription = copy.encrypted,
                                tint = VayuTealSafe,
                                modifier = Modifier.size(14.dp)
                            )
                            Spacer(modifier = Modifier.width(6.dp))
                            Text(
                                text = item.category.uppercase(),
                                style = MaterialTheme.typography.labelMedium,
                                color = VayuMistAccent
                            )
                        }
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(item.title, style = MaterialTheme.typography.titleMedium)
                        Text(item.detail, style = MaterialTheme.typography.bodyMedium, color = VayuTextSecondary)
                    }
                }
            }
        }
    }
}

@Composable
fun RoutinesScreen(viewModel: CommandViewModel) {
    val state by viewModel.uiState.collectAsState()
    val copy = uiCopy(state.displayLocale)

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(VayuObsidian)
            .padding(20.dp)
    ) {
        Text(copy.routines, style = MaterialTheme.typography.headlineLarge)
        Spacer(modifier = Modifier.height(6.dp))
        Text(
            text = copy.routinesHelp,
            style = MaterialTheme.typography.bodyMedium,
            color = VayuTextSecondary
        )
        Spacer(modifier = Modifier.height(16.dp))

        LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            items(state.routines, key = { it.routineId }) { routine ->
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = VayuSurface,
                    border = BorderStroke(1.dp, VayuBorder),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(modifier = Modifier.padding(16.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(routine.name, style = MaterialTheme.typography.titleMedium)
                            Text(
                                text = routine.status.uppercase(),
                                style = MaterialTheme.typography.labelMedium,
                                color = if (routine.status == "active") VayuTealSafe else VayuTextMuted
                            )
                        }
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(
                            text = "${displayKnown(state.displayLocale, "Trigger") ?: "Trigger"}: ${routine.trigger}",
                            style = MaterialTheme.typography.bodyMedium,
                            color = VayuMistAccent
                        )
                        Text(
                            text = routine.commandTemplate,
                            style = MaterialTheme.typography.bodyMedium,
                            color = VayuTextSecondary
                        )
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun SecurityPermissionsScreen(viewModel: CommandViewModel) {
    val state by viewModel.uiState.collectAsState()
    val copy = uiCopy(state.displayLocale)
    val sec = state.securityStatus
    val context = androidx.compose.ui.platform.LocalContext.current

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(VayuObsidian)
            .verticalScroll(rememberScrollState())
            .padding(20.dp)
    ) {
        Text(copy.securityPermissions, style = MaterialTheme.typography.headlineLarge)
        Spacer(modifier = Modifier.height(12.dp))

        Surface(
            shape = RoundedCornerShape(18.dp),
            color = VayuSurface,
            border = BorderStroke(1.dp, VayuTealSafe.copy(alpha = 0.45f)),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(modifier = Modifier.padding(16.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Rounded.Shield, contentDescription = null, tint = VayuTealSafe)
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(if (sec.sandboxActive) copy.sandboxActive else copy.sandboxUnknown, style = MaterialTheme.typography.titleMedium)
                }
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = fillUi(
                        copy.hardBlocks,
                        "count" to sec.hardBlocksActive.toString(),
                        "logged" to sec.blockedAttemptsLogged.toString()
                    ),
                    style = MaterialTheme.typography.bodyMedium,
                    color = VayuTextSecondary
                )
            }
        }

        Spacer(modifier = Modifier.height(18.dp))
        Text(copy.granularPermissions, style = MaterialTheme.typography.labelMedium, color = VayuTextMuted)
        Spacer(modifier = Modifier.height(10.dp))

        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            state.permissions.filter { it.permissionId != "apps.messaging" }.forEach { perm ->
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = VayuSurface,
                    border = BorderStroke(1.dp, VayuBorder),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column {
                    Row(
                        modifier = Modifier.padding(14.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Column(modifier = Modifier.weight(1f).padding(end = 12.dp)) {
                            Text(perm.title, style = MaterialTheme.typography.titleMedium)
                            Spacer(modifier = Modifier.height(2.dp))
                            Text(displayKnown(
                                state.displayLocale,
                                when (perm.permissionId) {
                                    "calendar.events" -> "Save temporary Vayu events or confirm opening the calendar app."
                                    "browser.research" -> "Check allowlisted URLs only."
                                    else -> perm.description
                                }
                            ) ?: perm.description, style = MaterialTheme.typography.bodyMedium, color = VayuTextSecondary)
                        }
                        Switch(
                            checked = perm.granted,
                            onCheckedChange = { granted ->
                                viewModel.togglePermission(perm.permissionId, granted)
                            }
                        )
                    }
                    if (perm.permissionId == "android.accessibility") {
                        Text(
                            text = displayKnown(
                                state.displayLocale,
                                "The optional accessibility bridge lets Vayu hide the overlay on permission prompts. Banking, passwords, and 2FA stay blocked."
                            ) ?: "The optional accessibility bridge lets Vayu hide the overlay on permission prompts. Banking, passwords, and 2FA stay blocked.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = VayuTextSecondary,
                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 8.dp)
                        )
                        TextButton(onClick = {
                            val intent = android.content.Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS)
                            runCatching { context.startActivity(intent) }
                        }) {
                            Text(
                                displayKnown(state.displayLocale, "Open accessibility settings")
                                    ?: "Open accessibility settings"
                            )
                        }
                    }
                    }
                }
            }
        }

        Spacer(modifier = Modifier.height(16.dp))
        val lifecycleOwner = LocalLifecycleOwner.current
        var overlayCheck by remember { mutableIntStateOf(0) }
        DisposableEffect(lifecycleOwner) {
            val observer = LifecycleEventObserver { _, event ->
                if (event == Lifecycle.Event.ON_RESUME) {
                    overlayCheck += 1
                    com.vayu.agent.service.VayuFloatingOrbService.stopIfRevoked(context)
                }
            }
            lifecycleOwner.lifecycle.addObserver(observer)
            onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
        }
        val canDraw = remember(overlayCheck) { android.provider.Settings.canDrawOverlays(context) }
        androidx.compose.runtime.LaunchedEffect(canDraw) {
            viewModel.recordOverlayAccess(canDraw)
            if (!canDraw) com.vayu.agent.service.VayuFloatingOrbService.stopIfRevoked(context)
        }
        val overlay = com.vayu.agent.domain.safety.ClientPermissionPolicy.overlayDecision(canDraw)
        val grantPrompt = com.vayu.agent.domain.safety.ClientPermissionPolicy.overlayGrantPrompt()
        var explainOverlayGrant by remember { androidx.compose.runtime.mutableStateOf(false) }
        if (explainOverlayGrant) androidx.compose.material3.AlertDialog(
            onDismissRequest = { explainOverlayGrant = false },
            title = { Text(displayKnown(state.displayLocale, grantPrompt.title) ?: grantPrompt.title) },
            text = { Text(displayKnown(state.displayLocale, grantPrompt.body) ?: grantPrompt.body) },
            confirmButton = {
                Button(onClick = {
                    explainOverlayGrant = false
                    if (com.vayu.agent.domain.safety.ClientPermissionPolicy.shouldOpenOverlaySettings(
                            confirmed = true,
                            currentlyGranted = canDraw
                        )
                    ) {
                        val intent = android.content.Intent(
                            android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                            android.net.Uri.parse("package:${context.packageName}")
                        )
                        runCatching { context.startActivity(intent) }
                    }
                }) { Text(displayKnown(state.displayLocale, grantPrompt.confirmLabel) ?: grantPrompt.confirmLabel) }
            },
            dismissButton = {
                TextButton(onClick = { explainOverlayGrant = false }) { Text(displayKnown(state.displayLocale, grantPrompt.dismissLabel) ?: grantPrompt.dismissLabel) }
            }
        )
        Surface(
            shape = RoundedCornerShape(16.dp),
            color = VayuSurface,
            border = BorderStroke(1.dp, VayuBorder),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(modifier = Modifier.padding(14.dp)) {
                Text(copy.displayAndOrb, style = MaterialTheme.typography.titleMedium)
                Spacer(modifier = Modifier.height(8.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(copy.darkTheme, style = MaterialTheme.typography.bodyMedium, color = VayuTextSecondary)
                    Switch(checked = state.darkTheme, onCheckedChange = viewModel::setDarkTheme)
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(copy.reducedMotion, style = MaterialTheme.typography.bodyMedium, color = VayuTextSecondary)
                    Switch(checked = state.reducedMotion, onCheckedChange = viewModel::setReducedMotion)
                }
                Spacer(modifier = Modifier.height(8.dp))
                Text(copy.displayLanguage, style = MaterialTheme.typography.bodyMedium, color = VayuTextSecondary)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = { viewModel.setDisplayLocale(DisplayLocale.EN) }) { Text(copy.localeEnglish) }
                    TextButton(onClick = { viewModel.setDisplayLocale(DisplayLocale.EN_XA) }) { Text(copy.localeLongStrings) }
                    TextButton(onClick = { viewModel.setDisplayLocale(DisplayLocale.AR_XA) }) { Text(copy.localeArabicRtl) }
                    TextButton(onClick = { viewModel.setDisplayLocale(DisplayLocale.TE) }) { Text(copy.localeTelugu) }
                }
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = displayKnown(state.displayLocale, overlay.message) ?: overlay.message,
                    style = MaterialTheme.typography.bodyMedium,
                    color = VayuTextSecondary
                )
                Spacer(modifier = Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (canDraw) {
                        Button(onClick = {
                            com.vayu.agent.service.VayuFloatingOrbService.startIfAllowed(context)
                        }) { Text(copy.showOrb) }
                        TextButton(onClick = {
                            com.vayu.agent.service.VayuFloatingOrbService.hideFromApp(context)
                        }) { Text(copy.hideOrb) }
                        TextButton(onClick = {
                            com.vayu.agent.service.VayuFloatingOrbService.stopFromApp(context)
                        }) { Text(copy.stopOrb) }
                    } else {
                        TextButton(onClick = { explainOverlayGrant = true }) { Text(copy.grantOverlay) }
                    }
                }
            }
        }
    }
}
