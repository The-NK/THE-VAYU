package com.vayu.agent.ui

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp

@Composable
fun AnswerBody(text: String, copy: UiCopy) {
    val blocks = formatAnswer(text)
    val clipboard = LocalClipboardManager.current
    Column(modifier = Modifier.fillMaxWidth()) {
        blocks.forEach { block ->
            when (block) {
                is AnswerBlock.Heading -> Text(block.text, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                is AnswerBlock.Prose -> Text(block.text, style = MaterialTheme.typography.bodyLarge)
                is AnswerBlock.Equation -> Text(block.text, fontFamily = FontFamily.Monospace)
                is AnswerBlock.AnswerList -> block.items.forEachIndexed { index, item ->
                    Text(if (block.ordered) "${index + 1}. $item" else "• $item")
                }
                is AnswerBlock.Code -> {
                    Text(block.text, fontFamily = FontFamily.Monospace)
                    TextButton(onClick = { clipboard.setText(AnnotatedString(block.text)) }) {
                        Text(copy.copyCode)
                    }
                }
                is AnswerBlock.Table -> {
                    Text(copy.answerTable, style = MaterialTheme.typography.labelMedium)
                    Row(modifier = Modifier.horizontalScroll(rememberScrollState()).padding(vertical = 4.dp)) {
                        Column {
                            Text(block.headers.joinToString(" · "), fontWeight = FontWeight.SemiBold)
                            block.rows.forEach { row -> Text(row.joinToString(" · ")) }
                        }
                    }
                }
            }
        }
    }
}
