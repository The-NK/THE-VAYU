package com.vayu.agent.ui.command

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.ArrowUpward
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.GraphicEq
import androidx.compose.material.icons.rounded.Mic
import androidx.compose.material.icons.rounded.Shield
import androidx.compose.material.icons.rounded.Undo
import androidx.compose.material.icons.rounded.WarningAmber
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import com.vayu.agent.domain.model.TaskFeedItem
import com.vayu.agent.domain.model.TaskStage
import com.vayu.agent.ui.theme.VayuBlockCrimson
import com.vayu.agent.ui.theme.VayuBorder
import com.vayu.agent.ui.theme.VayuConfirmAmber
import com.vayu.agent.ui.theme.VayuMistAccent
import com.vayu.agent.ui.theme.VayuObsidian
import com.vayu.agent.ui.theme.VayuSurface
import com.vayu.agent.ui.theme.VayuSurfaceElevated
import com.vayu.agent.ui.theme.VayuTealSafe
import com.vayu.agent.ui.theme.VayuTextMuted
import com.vayu.agent.ui.displayKnown
import com.vayu.agent.ui.displayStatus
import com.vayu.agent.ui.fillUi
import com.vayu.agent.ui.theme.VayuTextSecondary
import com.vayu.agent.ui.uiCopy

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun CommandScreen(
    viewModel: CommandViewModel,
    onOpenSecurityDashboard: () -> Unit,
    onOpenTaskDetail: (String) -> Unit
) {
    val uiState by viewModel.uiState.collectAsState()
    val copy = uiCopy(uiState.displayLocale)
    val voiceState = viewModel.voiceState?.collectAsState()?.value

    val context = androidx.compose.ui.platform.LocalContext.current
    val showCalendar = androidx.compose.runtime.remember { androidx.compose.runtime.mutableStateOf(false) }
    val calendarGranted = uiState.permissions.any { it.permissionId == "calendar.events" && it.granted }
    // This branch only consumes editable local input. Server results never drive intents.
    val submit: () -> Unit = {
        if (uiState.commandInput.trim().equals("open calendar", ignoreCase = true)) {
            showCalendar.value = true
        } else viewModel.submitTextCommand()
    }
    if (showCalendar.value) androidx.compose.material3.AlertDialog(
        onDismissRequest = { showCalendar.value = false },
        title = { Text(if (calendarGranted) copy.openCalendarGranted else copy.openCalendarDenied) },
        confirmButton = {
            Button(onClick = {
                showCalendar.value = false
                if (calendarGranted) {
                    val intent = android.content.Intent.makeMainSelectorActivity(
                        android.content.Intent.ACTION_MAIN, android.content.Intent.CATEGORY_APP_CALENDAR
                    )
                    runCatching { context.startActivity(intent) }
                        .onSuccess { viewModel.updateCommandInput("") }
                        .onFailure { android.widget.Toast.makeText(context, copy.calendarUnavailable, android.widget.Toast.LENGTH_SHORT).show() }
                }
            }) { Text(if (calendarGranted) copy.open else copy.ok) }
        },
        dismissButton = { TextButton(onClick = { showCalendar.value = false }) { Text(copy.cancel) } }
    )

    val isListening = voiceState?.isListening == true
    val amplitude = voiceState?.normalizedAmplitude ?: 0f
    val permission = androidx.activity.compose.rememberLauncherForActivityResult(
        androidx.activity.result.contract.ActivityResultContracts.RequestPermission()
    ) { allowed -> viewModel.onOsMicrophonePermission(allowed) }
    val noticePermission = androidx.activity.compose.rememberLauncherForActivityResult(
        androidx.activity.result.contract.ActivityResultContracts.RequestPermission()
    ) { }
    val voiceEnabled = uiState.permissions.any { it.permissionId == "voice.microphone" && it.granted }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(VayuObsidian)
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 20.dp, vertical = 16.dp)
    ) {
        // 1. Minimalist Header + Live Security Status Pill
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f).padding(end = 8.dp)) {
                Text(
                    text = copy.appName,
                    style = MaterialTheme.typography.titleLarge,
                    color = MaterialTheme.colorScheme.onBackground,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = copy.tagline,
                    style = MaterialTheme.typography.bodyMedium,
                    color = VayuTextMuted
                )
            }

            SecurityStatusPill(
                sandboxActive = uiState.securityStatus.sandboxActive,
                copy = copy,
                onClick = onOpenSecurityDashboard
            )
        }

        Spacer(modifier = Modifier.height(14.dp))

        if (!uiState.onboardingDismissed) {
            Surface(
                shape = RoundedCornerShape(16.dp),
                color = VayuSurfaceElevated,
                border = BorderStroke(1.dp, VayuMistAccent.copy(alpha = 0.5f)),
                modifier = Modifier.fillMaxWidth()
            ) {
                Row(
                    modifier = Modifier.padding(12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text(
                        text = copy.onboardingHelp,
                        style = MaterialTheme.typography.bodyMedium,
                        color = VayuTextSecondary,
                        modifier = Modifier.weight(1f)
                    )
                    TextButton(onClick = viewModel::dismissOnboarding) { Text(copy.skip) }
                }
            }
            Spacer(modifier = Modifier.height(12.dp))
        }

        // Mode selector (Ask / Plan / Agent)
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            com.vayu.agent.domain.model.AgentMode.entries.forEach { mode ->
                val selected = uiState.activeMode == mode
                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = if (selected) VayuMistAccent else VayuSurface,
                    border = BorderStroke(1.dp, if (selected) VayuMistAccent else VayuBorder),
                    modifier = Modifier
                        .weight(1f)
                        .clickable { viewModel.setMode(mode) }
                ) {
                    Box(
                        modifier = Modifier.padding(vertical = 8.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            text = when (mode) {
                                com.vayu.agent.domain.model.AgentMode.ASK -> copy.modeAsk
                                com.vayu.agent.domain.model.AgentMode.PLAN -> copy.modePlan
                                com.vayu.agent.domain.model.AgentMode.RESEARCH -> copy.modeResearch
                                else -> copy.modeAgent
                            },
                            style = MaterialTheme.typography.labelMedium,
                            color = if (selected) VayuObsidian else VayuTextSecondary,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                }
            }
        }

        Spacer(modifier = Modifier.height(14.dp))

        // 2. Central Voice Orb + Live Transcript / Thinking Indicator
        VoiceCommandHero(
            isListening = isListening,
            isThinking = uiState.isThinking,
            reducedMotion = uiState.reducedMotion,
            amplitude = amplitude,
            partialTranscript = voiceState?.partialTranscript.orEmpty(),
            copy = copy,
            onOrbClick = {
                if (isListening) viewModel.stopVoice()
                else if (viewModel.requestVoiceCapture()) {
                    if (android.os.Build.VERSION.SDK_INT >= 33) {
                        noticePermission.launch(android.Manifest.permission.POST_NOTIFICATIONS)
                    }
                    permission.launch(android.Manifest.permission.RECORD_AUDIO)
                }
            }
        )
        val micBanner = "Enable microphone access in Safety to dictate. You can still type a command."
        if (!voiceEnabled && uiState.statusBanner != micBanner) Text(copy.enableMicToDictate)
        uiState.statusBanner?.let { Text(displayKnown(uiState.displayLocale, it) ?: it) }
        voiceState?.lastError?.let { Text(displayKnown(uiState.displayLocale, it) ?: it) }
        Text(
            text = displayStatus(copy, assistantStatus(uiState, isListening)),
            style = MaterialTheme.typography.labelLarge,
            color = VayuTextSecondary
        )

        Spacer(modifier = Modifier.height(16.dp))

        // 3. Minimalist Text Input Bar (Equally powerful for silent precision)
        OutlinedTextField(
            value = uiState.commandInput,
            onValueChange = viewModel::updateCommandInput,
            modifier = Modifier.fillMaxWidth(),
            placeholder = {
                Text(
                    text = copy.commandPlaceholder,
                    color = VayuTextMuted
                )
            },
            singleLine = true,
            shape = RoundedCornerShape(20.dp),
            colors = OutlinedTextFieldDefaults.colors(
                focusedContainerColor = VayuSurface,
                unfocusedContainerColor = VayuSurface,
                focusedBorderColor = VayuMistAccent,
                unfocusedBorderColor = VayuBorder,
                focusedTextColor = MaterialTheme.colorScheme.onSurface,
                unfocusedTextColor = MaterialTheme.colorScheme.onSurface
            ),
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send),
            keyboardActions = KeyboardActions(onSend = { submit() }),
            trailingIcon = {
                IconButton(
                    onClick = submit,
                    enabled = uiState.commandInput.isNotBlank() && !uiState.isThinking
                ) {
                    Icon(
                        imageVector = Icons.Rounded.ArrowUpward,
                        contentDescription = copy.sendCommand,
                        tint = if (uiState.commandInput.isNotBlank()) VayuMistAccent else VayuTextMuted
                    )
                }
            }
        )

        Spacer(modifier = Modifier.height(12.dp))

        // 4. Calm Quick Intent Suggestions (Zero clutter)
        val quickPrompts = listOf(
            "Schedule Design Review tomorrow at 10am",
            "Open calendar",
            "List events"
        )
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
            modifier = Modifier.fillMaxWidth().padding(vertical = 2.dp)
        ) {
            quickPrompts.forEach { prompt ->
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = VayuSurface,
                    border = BorderStroke(1.dp, VayuBorder),
                    modifier = Modifier.clickable { viewModel.updateCommandInput(prompt) }
                ) {
                    Text(
                        text = displayKnown(uiState.displayLocale, prompt) ?: prompt,
                        style = MaterialTheme.typography.bodyMedium,
                        color = VayuTextSecondary,
                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp)
                    )
                }
            }
        }

        Spacer(modifier = Modifier.height(18.dp))

        // 5. Recent Activity & Action Confirmation Feed
        Text(
            text = copy.recentActivity,
            style = MaterialTheme.typography.labelMedium,
            color = VayuTextMuted
        )

        Spacer(modifier = Modifier.height(10.dp))

        if (uiState.recentTasks.isEmpty()) {
            Surface(
                shape = RoundedCornerShape(18.dp),
                color = VayuSurface,
                border = BorderStroke(1.dp, VayuBorder),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text(
                    text = copy.emptyFeed,
                    style = MaterialTheme.typography.bodyLarge,
                    color = VayuTextSecondary,
                    modifier = Modifier.padding(20.dp)
                )
            }
        } else {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                uiState.recentTasks.forEach { task ->
                    TaskActivityCard(
                        task = task,
                        copy = copy,
                        onApprove = { viewModel.resolveConfirmation(task.taskId, true) },
                        onDecline = { viewModel.resolveConfirmation(task.taskId, false) },
                        onExecutePlan = { viewModel.executePlan(task.taskId) },
                        onCancel = { viewModel.cancelTask(task.taskId) },
                        onChooseWindow = { window -> viewModel.chooseWindow(task.taskId, window) },
                        onCheck = { viewModel.checkTask(task.taskId) },
                        onUndoTask = { viewModel.undoTask(task.taskId) },
                        onUndo = { revId -> viewModel.reverseAuditAction(revId) },
                        onInspect = { onOpenTaskDetail(task.taskId) },
                        isLatest = task.taskId == uiState.recentTasks.firstOrNull()?.taskId,
                        onEdit = { viewModel.editTaskDraft(task.userInput) },
                        onRetry = { viewModel.retryReadOnlyTask(task.taskId) },
                        onBranch = { viewModel.editTaskDraft(task.userInput) }
                    )
                }
            }
        }
    }
}

@Composable
private fun SecurityStatusPill(
    sandboxActive: Boolean,
    copy: com.vayu.agent.ui.UiCopy,
    onClick: () -> Unit
) {
    Surface(
        shape = RoundedCornerShape(50),
        color = VayuSurfaceElevated,
        border = BorderStroke(1.dp, if (sandboxActive) VayuTealSafe.copy(alpha = 0.45f) else VayuConfirmAmber),
        modifier = Modifier.clickable(onClick = onClick)
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 7.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = Icons.Rounded.Shield,
                contentDescription = copy.securityDashboard,
                tint = if (sandboxActive) VayuTealSafe else VayuConfirmAmber,
                modifier = Modifier.size(15.dp)
            )
            Spacer(modifier = Modifier.width(6.dp))
            Text(
                text = if (sandboxActive) copy.sandboxArmed else copy.checkSafety,
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.onSurface,
                maxLines = 1,
                softWrap = false
            )
        }
    }
}

@Composable
private fun VoiceCommandHero(
    reducedMotion: Boolean,
    isListening: Boolean,
    isThinking: Boolean,
    amplitude: Float,
    partialTranscript: String,
    copy: com.vayu.agent.ui.UiCopy,
    onOrbClick: () -> Unit
) {
    val activeScale = if (reducedMotion) {
        1f
    } else {
        val transition = rememberInfiniteTransition(label = "vayu_orb_pulse")
        val idleBreath by transition.animateFloat(
            initialValue = 1f,
            targetValue = 1.05f,
            animationSpec = infiniteRepeatable(
                animation = tween(2200, easing = FastOutSlowInEasing),
                repeatMode = RepeatMode.Reverse
            ),
            label = "breath"
        )
        animateFloatAsState(
            targetValue = if (isListening) 1.08f + amplitude * 0.14f else idleBreath,
            label = "orb_scale"
        ).value
    }

    Column(
        modifier = Modifier.fillMaxWidth(),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Box(
            contentAlignment = Alignment.Center,
            modifier = Modifier
                .size(132.dp)
                .scale(activeScale)
                .clip(CircleShape)
                .background(
                    Brush.radialGradient(
                        colors = if (isListening) {
                            listOf(VayuTealSafe.copy(alpha = 0.28f), Color.Transparent)
                        } else {
                            listOf(VayuMistAccent.copy(alpha = 0.20f), Color.Transparent)
                        }
                    )
                )
        ) {
            Surface(
                shape = CircleShape,
                color = if (isListening) VayuTealSafe else VayuSurfaceElevated,
                border = BorderStroke(
                    width = 1.5.dp,
                    color = if (isListening) VayuTealSafe else VayuMistAccent.copy(alpha = 0.65f)
                ),
                modifier = Modifier
                    .size(92.dp)
                    .semantics { contentDescription = copy.voiceCommandButton }
                    .clickable(onClick = onOrbClick)
            ) {
                Box(contentAlignment = Alignment.Center) {
                    when {
                        isThinking && reducedMotion -> Icon(
                            imageVector = Icons.Rounded.Shield,
                            contentDescription = copy.checkingSafety,
                            tint = VayuMistAccent
                        )
                        isThinking -> CircularProgressIndicator(
                            color = VayuMistAccent,
                            strokeWidth = 2.5.dp,
                            modifier = Modifier.size(30.dp)
                        )
                        isListening -> Icon(
                            imageVector = Icons.Rounded.GraphicEq,
                            contentDescription = copy.listening,
                            tint = VayuObsidian,
                            modifier = Modifier.size(36.dp)
                        )
                        else -> Icon(
                            imageVector = Icons.Rounded.Mic,
                            contentDescription = copy.speakToVayu,
                            tint = VayuMistAccent,
                            modifier = Modifier.size(34.dp)
                        )
                    }
                }
            }
        }

        Spacer(modifier = Modifier.height(10.dp))

        if (isListening || isThinking || partialTranscript.isNotBlank()) {
            Text(
                text = when {
                    isListening && partialTranscript.isNotBlank() -> "\"$partialTranscript\""
                    isListening -> copy.listeningQuiet
                    isThinking -> copy.planningSafety
                    else -> partialTranscript
                },
                style = MaterialTheme.typography.bodyMedium,
                color = if (isListening) VayuTealSafe else VayuMistAccent
            )
        }
    }
}

@Composable
private fun TaskActivityCard(
    task: TaskFeedItem,
    copy: com.vayu.agent.ui.UiCopy,
    onApprove: () -> Unit,
    onDecline: () -> Unit,
    onExecutePlan: () -> Unit,
    onCancel: () -> Unit,
    onChooseWindow: (String) -> Unit,
    onCheck: () -> Unit,
    onUndoTask: () -> Unit,
    onUndo: (String) -> Unit,
    onInspect: () -> Unit,
    isLatest: Boolean,
    onEdit: () -> Unit,
    onRetry: () -> Unit,
    onBranch: () -> Unit
) {
    val borderColor = when (task.status) {
        TaskStage.BLOCKED -> VayuBlockCrimson.copy(alpha = 0.55f)
        TaskStage.AWAITING_CONFIRMATION -> VayuConfirmAmber.copy(alpha = 0.65f)
        TaskStage.PLANNED -> VayuMistAccent.copy(alpha = 0.55f)
        TaskStage.COMPLETED -> VayuTealSafe.copy(alpha = 0.35f)
        else -> VayuBorder
    }

    Surface(
        shape = RoundedCornerShape(18.dp),
        color = VayuSurface,
        border = BorderStroke(1.dp, borderColor),
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onInspect)
    ) {
        Column(modifier = Modifier.padding(16.dp)) {
            if (task.userInput.isNotBlank()) {
                Text(
                    text = fillUi(
                        copy.youDeviceMode,
                        "device" to task.originDevice.uppercase(),
                        "mode" to when (task.mode) {
                            com.vayu.agent.domain.model.AgentMode.ASK -> copy.modeAsk
                            com.vayu.agent.domain.model.AgentMode.PLAN -> copy.modePlan
                            com.vayu.agent.domain.model.AgentMode.RESEARCH -> copy.modeResearch
                            else -> copy.modeAgent
                        }.uppercase()
                    ),
                    style = MaterialTheme.typography.labelMedium,
                    color = VayuTextMuted
                )
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = task.userInput,
                    style = MaterialTheme.typography.bodyLarge,
                    color = MaterialTheme.colorScheme.onSurface
                )
                Spacer(modifier = Modifier.height(10.dp))
            }

            Row(verticalAlignment = Alignment.CenterVertically) {
                val (icon, tint, label) = when (task.status) {
                    TaskStage.BLOCKED -> Triple(Icons.Rounded.WarningAmber, VayuBlockCrimson, copy.safetyBlocked)
                    TaskStage.AWAITING_CONFIRMATION -> Triple(Icons.Rounded.WarningAmber, VayuConfirmAmber, copy.confirmationRequired)
                    TaskStage.PLANNED -> Triple(Icons.Rounded.Shield, VayuMistAccent, copy.plannedNotExecuted)
                    TaskStage.COMPLETED -> Triple(Icons.Rounded.CheckCircle, VayuTealSafe, copy.completed)
                    else -> Triple(Icons.Rounded.Shield, VayuMistAccent, task.status.name)
                }
                Icon(imageVector = icon, contentDescription = label, tint = tint, modifier = Modifier.size(16.dp))
                Spacer(modifier = Modifier.width(6.dp))
                Text(text = label, style = MaterialTheme.typography.labelMedium, color = tint)
            }

            Spacer(modifier = Modifier.height(6.dp))

            com.vayu.agent.ui.AnswerBody(task.summary, copy)

            task.note?.let {
                Spacer(modifier = Modifier.height(6.dp))
                Text(text = it, style = MaterialTheme.typography.bodyMedium, color = VayuTextMuted)
            }

            task.choices.forEach { choice ->
                Spacer(modifier = Modifier.height(8.dp))
                OutlinedButton(
                    onClick = { onChooseWindow(choice.window) },
                    border = BorderStroke(1.dp, VayuBorder),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(choice.label)
                }
            }

            if (task.status == TaskStage.UNCERTAIN && !task.taskId.startsWith("offline_")) {
                Spacer(modifier = Modifier.height(12.dp))
                OutlinedButton(
                    onClick = onCheck,
                    border = BorderStroke(1.dp, VayuBorder),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Text(copy.checkWhatHappened)
                }
            }

            if (task.undoable) {
                Spacer(modifier = Modifier.height(8.dp))
                TextButton(onClick = onUndoTask) {
                    Text(copy.putWindowsBack, color = VayuMistAccent)
                }
            }

            if (task.status == TaskStage.EXECUTING) {
                Spacer(modifier = Modifier.height(12.dp))
                OutlinedButton(
                    onClick = onCancel,
                    border = BorderStroke(1.dp, VayuBorder),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Text(copy.stop, color = VayuTextSecondary)
                }
            }

            if (task.status == TaskStage.PLANNED) {
                Spacer(modifier = Modifier.height(12.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = onExecutePlan,
                        colors = ButtonDefaults.buttonColors(
                            containerColor = VayuMistAccent,
                            contentColor = VayuObsidian
                        ),
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text(copy.runInAgentMode)
                    }
                    OutlinedButton(
                        onClick = onCancel,
                        border = BorderStroke(1.dp, VayuBorder),
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text(copy.cancel, color = VayuTextSecondary)
                    }
                }
            }

            if (task.status == TaskStage.AWAITING_CONFIRMATION) {
                task.steps.forEach { step ->
                    Spacer(modifier = Modifier.height(8.dp))
                    Text(text = step.summary.ifBlank { step.actionType }, style = MaterialTheme.typography.bodyMedium)
                    if (step.targetApp.isNotBlank()) {
                        Text(text = fillUi(copy.confirmationTarget, "target" to step.targetApp), color = VayuTextMuted)
                    }
                    if (step.targetPath.isNotBlank()) {
                        Text(text = fillUi(copy.confirmationTarget, "target" to step.targetPath), color = VayuTextMuted)
                    }
                    if (step.recipient.isNotBlank()) {
                        Text(text = fillUi(copy.confirmationTarget, "target" to step.recipient), color = VayuTextMuted)
                    }
                    if (step.payload.isNotBlank()) {
                        Text(text = fillUi(copy.confirmationPayload, "payload" to step.payload), color = VayuTextMuted)
                    }
                    if (step.reason.isNotBlank()) {
                        Text(text = fillUi(copy.confirmationConsequence, "reason" to step.reason), color = VayuTextMuted)
                    }
                    if (step.actionType == "send_message") {
                        Text(text = copy.confirmationExternal, color = VayuConfirmAmber)
                    }
                }
                Spacer(modifier = Modifier.height(12.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    if (task.choices.isEmpty()) {
                        Button(
                            onClick = onApprove,
                            colors = ButtonDefaults.buttonColors(
                                containerColor = VayuTealSafe,
                                contentColor = VayuObsidian
                            ),
                            shape = RoundedCornerShape(12.dp)
                        ) {
                            Text(copy.approveAndExecute)
                        }
                    }
                    OutlinedButton(
                        onClick = onDecline,
                        border = BorderStroke(1.dp, VayuBorder),
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text(copy.cancel, color = VayuTextSecondary)
                    }
                }
            }

            Spacer(modifier = Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(onClick = onEdit) { Text(copy.editRequest) }
                TextButton(onClick = onBranch) { Text(copy.branchRequest) }
                val readOnly = task.mode == com.vayu.agent.domain.model.AgentMode.ASK ||
                    task.mode == com.vayu.agent.domain.model.AgentMode.RESEARCH
                val failed = task.status == TaskStage.FAILED || task.status == TaskStage.CANCELLED
                if (isLatest && failed && readOnly) {
                    TextButton(onClick = onRetry) { Text(copy.retryRequest) }
                } else if (isLatest && failed) {
                    Text(copy.retryNeedsReview, color = VayuTextMuted, style = MaterialTheme.typography.bodySmall)
                }
            }

            task.reversibleEntryId?.let { revId ->
                Spacer(modifier = Modifier.height(8.dp))
                TextButton(onClick = { onUndo(revId) }) {
                    Icon(
                        imageVector = Icons.Rounded.Undo,
                        contentDescription = copy.undoAction,
                        tint = VayuMistAccent,
                        modifier = Modifier.size(16.dp)
                    )
                    Spacer(modifier = Modifier.width(6.dp))
                    Text(copy.reverseAction, color = VayuMistAccent)
                }
            }
        }
    }
}

internal fun assistantStatus(uiState: VayuUiState, listening: Boolean): String {
    if (listening) return "Listening"
    if (uiState.isThinking) return "Thinking"
    return when (uiState.activeTask?.status) {
        TaskStage.AWAITING_CONFIRMATION -> "Waiting for approval"
        TaskStage.EXECUTING -> "Applying"
        TaskStage.CANCELLED -> "Stopped"
        TaskStage.FAILED, TaskStage.BLOCKED -> "Failed"
        TaskStage.UNCERTAIN -> "Interrupted"
        else ->
            if (uiState.statusBanner?.contains("reach", ignoreCase = true) == true) "Offline"
            else "Idle"
    }
}
