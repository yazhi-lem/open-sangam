package dev.yazhi.avai.app.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import dev.yazhi.avai.app.AvaiApplication
import dev.yazhi.avai.app.BuildConfig
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.core.report.ContentReport
import dev.yazhi.avai.core.report.Filed
import dev.yazhi.avai.core.report.ReportReason
import dev.yazhi.avai.core.report.ReportSurface
import kotlinx.coroutines.launch

private fun ReportReason.ta() = when (this) {
    ReportReason.OFFENSIVE -> Ta.REASON_OFFENSIVE
    ReportReason.FALSE_CLAIM -> Ta.REASON_FALSE
    ReportReason.BAD_CITATION -> Ta.REASON_CITATION
    ReportReason.OTHER -> Ta.REASON_OTHER
}

/**
 * A "report" link under a piece of model output. Opens a short form (reason and
 * an optional note) and files the report without leaving the app, as Google
 * Play's AI-Generated Content policy requires. Only [content], [pulavar] and
 * [citations] are sent with the reader's reason and note.
 */
@Composable
fun ReportAction(
    surface: ReportSurface,
    content: String,
    pulavar: String? = null,
    citations: List<String> = emptyList(),
    modifier: Modifier = Modifier,
) {
    val desk = (LocalContext.current.applicationContext as AvaiApplication).container.reports
    val scope = rememberCoroutineScope()
    var open by rememberSaveable { mutableStateOf(false) }
    var outcome by rememberSaveable(content) { mutableStateOf<String?>(null) }

    Column(modifier) {
        if (outcome == null) {
            TextButton(onClick = { open = true }) {
                Text(Ta.REPORT, style = MaterialTheme.typography.labelMedium)
            }
        } else {
            Text(outcome!!, style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }

    if (open) ReportDialog(
        onDismiss = { open = false },
        onSend = { reason, note ->
            open = false
            scope.launch {
                val filed = desk.file(ContentReport.of(
                    surface = surface, reason = reason, content = content,
                    appVersion = BuildConfig.VERSION_NAME, pulavar = pulavar,
                    citations = citations, note = note,
                ))
                outcome = if (filed == Filed.SENT) Ta.REPORT_SENT else Ta.REPORT_QUEUED
            }
        },
    )
}

@Composable
private fun ReportDialog(onDismiss: () -> Unit, onSend: (ReportReason, String) -> Unit) {
    var reason by remember { mutableStateOf<ReportReason?>(null) }
    var note by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(Ta.REPORT_TITLE) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(Ta.REPORT_WHY, style = MaterialTheme.typography.titleSmall)
                Column(Modifier.selectableGroup()) {
                    ReportReason.entries.forEach { r ->
                        Row(
                            Modifier.fillMaxWidth().selectable(
                                selected = reason == r, onClick = { reason = r }, role = Role.RadioButton,
                            ),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            RadioButton(selected = reason == r, onClick = null)
                            Text(r.ta(), style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
                OutlinedTextField(
                    value = note, onValueChange = { note = it.take(ContentReport.MAX_NOTE) },
                    placeholder = { Text(Ta.REPORT_NOTE_HINT) }, minLines = 2, maxLines = 4,
                    modifier = Modifier.fillMaxWidth(),
                )
                Text(Ta.REPORT_WHAT_GOES, style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        },
        confirmButton = {
            TextButton(onClick = { reason?.let { onSend(it, note) } }, enabled = reason != null) { Text(Ta.SEND) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text(Ta.CANCEL) } },
    )
}
