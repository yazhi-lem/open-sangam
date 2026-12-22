package dev.yazhi.avai.app.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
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
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.async
import kotlinx.coroutines.delay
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
 * Play's AI-Generated Content policy requires.
 *
 * Filing runs on the app container's scope, not this composable's, so scrolling
 * the item away, leaving the screen or rotating mid-send cannot cut a report in
 * half. The link is disabled while a report is in flight, so one tap files one
 * report.
 */
@Composable
fun ReportAction(
    surface: ReportSurface,
    content: String,
    pulavar: String? = null,
    citations: List<String> = emptyList(),
    modifier: Modifier = Modifier,
) {
    val container = (LocalContext.current.applicationContext as AvaiApplication).container
    val uiScope = rememberCoroutineScope()
    var open by rememberSaveable { mutableStateOf(false) }
    var sending by rememberSaveable(content) { mutableStateOf(false) }
    var outcome by rememberSaveable(content) { mutableStateOf<String?>(null) }

    Column(modifier) {
        val shown = outcome
        if (shown == null) {
            TextButton(onClick = { open = true }, enabled = !sending) {
                Text(if (sending) Ta.REPORTING else Ta.REPORT, style = MaterialTheme.typography.labelMedium)
            }
        } else {
            Text(shown, style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }

    if (open) ReportDialog(
        onDismiss = { open = false },
        onSend = { reason, note ->
            open = false
            sending = true
            val report = ContentReport.of(
                surface = surface, reason = reason, content = content,
                appVersion = BuildConfig.VERSION_NAME, pulavar = pulavar,
                citations = citations, note = note,
            )
            val job = container.scope.async { container.reports.file(report) }
            uiScope.launch {
                outcome = try {
                    when (job.await()) {
                        Filed.SENT -> Ta.REPORT_SENT
                        Filed.QUEUED -> Ta.REPORT_QUEUED
                        Filed.NOT_CONFIGURED -> Ta.REPORT_NOT_CONFIGURED
                    }
                } catch (e: CancellationException) {
                    throw e // the screen went away; the report keeps going on the app scope
                } catch (e: Exception) {
                    Ta.REPORT_FAILED
                } finally {
                    sending = false
                }
                if (outcome == Ta.REPORT_FAILED) {
                    // Let the reader try again rather than hide the link.
                    delay(4_000)
                    outcome = null
                }
            }
        },
    )
}

@Composable
private fun ReportDialog(onDismiss: () -> Unit, onSend: (ReportReason, String) -> Unit) {
    // Saved across rotation with the dialog itself.
    var reasonCode by rememberSaveable { mutableStateOf<String?>(null) }
    var note by rememberSaveable { mutableStateOf("") }
    val reason = reasonCode?.let { ReportReason.byCode(it) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(Ta.REPORT_TITLE) },
        text = {
            Column(
                Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Text(Ta.REPORT_WHY, style = MaterialTheme.typography.titleSmall)
                Column(Modifier.selectableGroup()) {
                    ReportReason.entries.forEach { r ->
                        Row(
                            Modifier.fillMaxWidth().selectable(
                                selected = reason == r, onClick = { reasonCode = r.code }, role = Role.RadioButton,
                            ),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            RadioButton(selected = reason == r, onClick = null)
                            Text(r.ta(), style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
                OutlinedTextField(
                    value = note,
                    // Refuse input past the limit rather than cut it, so an IME
                    // composition or a Tamil letter is never split.
                    onValueChange = { if (it.length <= ContentReport.MAX_NOTE) note = it },
                    placeholder = { Text(Ta.REPORT_NOTE_HINT) }, minLines = 2, maxLines = 4,
                    supportingText = { Text(Ta.noteCount(note.length, ContentReport.MAX_NOTE)) },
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
