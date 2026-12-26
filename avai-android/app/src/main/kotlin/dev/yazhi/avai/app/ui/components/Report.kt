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
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import dev.yazhi.avai.app.AvaiApplication
import dev.yazhi.avai.app.BuildConfig
import dev.yazhi.avai.app.Filing
import dev.yazhi.avai.app.ReportFilings
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.core.report.ContentReport
import dev.yazhi.avai.core.report.Filed
import dev.yazhi.avai.core.report.ReportReason
import dev.yazhi.avai.core.report.ReportSurface
import dev.yazhi.avai.core.report.takeGraphemes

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
 * Filing and its state live in the app container ([ReportFilings]), not in this
 * composable, so rotating, leaving the screen or scrolling the item away and
 * back always shows where the report really is. One tap files one report.
 */
@Composable
fun ReportAction(
    surface: ReportSurface,
    content: String,
    pulavar: String? = null,
    citations: List<String> = emptyList(),
    modifier: Modifier = Modifier,
) {
    val filings = (LocalContext.current.applicationContext as AvaiApplication).container.filings
    val key = ReportFilings.keyOf(surface.code, content)
    val states by filings.states.collectAsState()
    var open by rememberSaveable { mutableStateOf(false) }

    Column(modifier) {
        when (val f = states[key]) {
            null, Filing.Sending -> TextButton(onClick = { open = true }, enabled = f == null) {
                Text(if (f == null) Ta.REPORT else Ta.REPORTING, style = MaterialTheme.typography.labelMedium)
            }
            else -> Text(
                when (f) {
                    is Filing.Done -> when (f.filed) {
                        Filed.SENT -> Ta.REPORT_SENT
                        Filed.QUEUED -> Ta.REPORT_QUEUED
                        Filed.NOT_CONFIGURED -> Ta.REPORT_NOT_CONFIGURED
                    }
                    else -> Ta.REPORT_FAILED
                },
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }

    if (open) ReportDialog(
        onDismiss = { open = false },
        onSend = { reason, note ->
            open = false
            filings.file(key, ContentReport.of(
                surface = surface, reason = reason, content = content,
                appVersion = BuildConfig.VERSION_NAME, pulavar = pulavar,
                citations = citations, note = note,
            ))
        },
    )
}

@Composable
private fun ReportDialog(onDismiss: () -> Unit, onSend: (ReportReason, String) -> Unit) {
    // Saved across rotation with the dialog itself.
    var reasonCode by rememberSaveable { mutableStateOf<String?>(null) }
    var note by rememberSaveable { mutableStateOf("") }
    var clipped by rememberSaveable { mutableStateOf(false) }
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
                    // Typing past the limit is refused, so an IME composition is never
                    // cut. A paste that overflows keeps whole letters up to the limit,
                    // and the counter turns to an error so the reader sees it.
                    onValueChange = {
                        when {
                            it.length <= ContentReport.MAX_NOTE -> { note = it; clipped = false }
                            it.length - note.length > 1 -> {
                                note = takeGraphemes(it, ContentReport.MAX_NOTE); clipped = true
                            }
                        }
                    },
                    placeholder = { Text(Ta.REPORT_NOTE_HINT) }, minLines = 2, maxLines = 4,
                    isError = clipped,
                    supportingText = {
                        Text(if (clipped) Ta.NOTE_CLIPPED else Ta.noteCount(note.length, ContentReport.MAX_NOTE))
                    },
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
