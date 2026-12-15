package dev.yazhi.avai.app.ui.components

import android.provider.Settings
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.app.ui.theme.VerseStyle
import dev.yazhi.avai.core.corpus.Citation
import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.corpus.SangamArtifact
import dev.yazhi.avai.core.corpus.Segment
import dev.yazhi.avai.core.corpus.segments
import dev.yazhi.avai.core.pulavar.Pulavar

/** True when the person has switched animations off (Settings → remove animations). */
@Composable
fun reducedMotion(): Boolean {
    val ctx = LocalContext.current
    return remember {
        Settings.Global.getFloat(ctx.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f
    }
}

/** The pulavar's mark: the first letter of the name in a terracotta disc. */
@Composable
fun PulavarMark(p: Pulavar?, modifier: Modifier = Modifier, size: Int = 40) {
    val bg = if (p == null) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.primaryContainer
    val fg = if (p == null) MaterialTheme.colorScheme.onSecondaryContainer else MaterialTheme.colorScheme.onPrimaryContainer
    Box(
        modifier = modifier.size(size.dp).background(bg, CircleShape),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = (p?.nameTa ?: Ta.YOU).take(1),
            style = MaterialTheme.typography.titleLarge,
            color = fg,
        )
    }
}

/** The oil-lamp cursor shown while a pulavar is still speaking. */
@Composable
fun LampCursor(modifier: Modifier = Modifier) {
    val still = reducedMotion()
    val alpha = if (still) 1f else {
        val t = rememberInfiniteTransition(label = "lamp")
        t.animateFloat(
            initialValue = 0.35f, targetValue = 1f,
            animationSpec = infiniteRepeatable(tween(700), RepeatMode.Reverse), label = "glow",
        ).value
    }
    Box(
        modifier
            .size(10.dp)
            .alpha(alpha)
            .background(MaterialTheme.colorScheme.tertiary, CircleShape),
    )
}

/** Pulavar text with each `[id]` drawn as a citation pill. */
@Composable
fun CitedText(text: String, corpus: Corpus?, modifier: Modifier = Modifier) {
    val parts = if (corpus == null) listOf(Segment.Text(text)) else segments(text, corpus)
    Column(modifier, verticalArrangement = Arrangement.spacedBy(6.dp)) {
        parts.forEach { seg ->
            when (seg) {
                is Segment.Text -> if (seg.text.isNotBlank()) Text(seg.text.trim(), style = MaterialTheme.typography.bodyLarge)
                is Segment.Cite -> CitationPill(seg.citation)
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CitationPill(c: Citation) {
    var open by remember { mutableStateOf(false) }
    val a = c.artifact
    val label = if (a == null) "${Ta.CITATION_MISSING} · ${c.id}" else listOfNotNull(a.label, a.poet).joinToString(" · ")
    Surface(
        shape = RoundedCornerShape(50),
        color = if (a == null) MaterialTheme.colorScheme.errorContainer else MaterialTheme.colorScheme.tertiaryContainer,
        contentColor = if (a == null) MaterialTheme.colorScheme.onErrorContainer else MaterialTheme.colorScheme.onTertiaryContainer,
        modifier = Modifier.clickable(role = Role.Button) { open = true },
    ) {
        Row(Modifier.padding(horizontal = 12.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            LeafGlyph(Modifier.size(14.dp))
            Spacer(Modifier.width(6.dp))
            Text(label, style = MaterialTheme.typography.labelLarge)
        }
    }
    if (open) {
        ModalBottomSheet(onDismissRequest = { open = false }) {
            Column(
                Modifier.padding(horizontal = 24.dp).padding(bottom = 32.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                if (a == null) {
                    Text(Ta.CITATION_MISSING, style = MaterialTheme.typography.titleLarge)
                    Text(Ta.CITATION_MISSING_LONG, style = MaterialTheme.typography.bodyLarge)
                } else {
                    ArtifactBody(a, showUraiInitially = true)
                }
                TextButton(onClick = { open = false }) { Text(Ta.CLOSE) }
            }
        }
    }
}

/** Title line, verse and (optionally) urai of an artifact. */
@Composable
fun ArtifactBody(a: SangamArtifact, showUraiInitially: Boolean = false) {
    var showUrai by remember(a.id) { mutableStateOf(showUraiInitially) }
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(a.label, style = MaterialTheme.typography.headlineSmall)
        Text(
            listOfNotNull(a.tinaiTa, a.poet ?: Ta.NO_POET, a.title).joinToString(" · "),
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Text(a.verse, style = VerseStyle)
        a.urai?.takeIf { it.isNotBlank() }?.let { urai ->
            TextButton(onClick = { showUrai = !showUrai }, contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp)) {
                Text(if (showUrai) Ta.HIDE_URAI else Ta.SHOW_URAI)
            }
            if (showUrai) {
                Text(Ta.URAI, style = MaterialTheme.typography.titleSmall)
                Text(urai, style = MaterialTheme.typography.bodyMedium)
            }
        }
        Text(Ta.SOURCE, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

/** A small palm leaf, drawn: the app's citation glyph. */
@Composable
fun LeafGlyph(modifier: Modifier = Modifier) {
    val c = MaterialTheme.colorScheme.onTertiaryContainer
    Canvas(modifier) {
        drawRoundRect(c, topLeft = Offset(0f, size.height * 0.3f), size = Size(size.width, size.height * 0.4f),
            cornerRadius = CornerRadius(size.height * 0.2f), style = Stroke(width = size.minDimension * 0.12f))
        drawCircle(c, radius = size.minDimension * 0.07f, center = Offset(size.width * 0.25f, size.height / 2))
    }
}

/** Empty state: a palm-leaf manuscript illustration with friendly guidance. */
@Composable
fun EmptyState(message: String, modifier: Modifier = Modifier) {
    val leaf = MaterialTheme.colorScheme.surfaceContainerHigh
    val ink = MaterialTheme.colorScheme.outline
    val hole = MaterialTheme.colorScheme.tertiary
    Column(
        modifier.fillMaxWidth().padding(32.dp).semantics(mergeDescendants = true) {},
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Canvas(Modifier.width(180.dp).height(64.dp)) {
            drawRoundRect(leaf, cornerRadius = CornerRadius(24f, 24f))
            for (i in 1..3) {
                val y = size.height * i / 4f
                drawLine(ink, Offset(size.width * 0.15f, y), Offset(size.width * (0.85f - i * 0.06f), y), strokeWidth = 3f)
            }
            drawCircle(hole, radius = 6f, center = Offset(size.width * 0.3f, size.height * 0.86f))
            drawCircle(hole, radius = 6f, center = Offset(size.width * 0.7f, size.height * 0.86f))
        }
        Text(message, style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

/** A real error message with a retry button. */
@Composable
fun ErrorCard(error: Throwable, onRetry: (() -> Unit)?, modifier: Modifier = Modifier) {
    Card(
        modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.errorContainer,
            contentColor = MaterialTheme.colorScheme.onErrorContainer,
        ),
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(Ta.error(error), style = MaterialTheme.typography.bodyLarge)
            if (onRetry != null) OutlinedButton(onClick = onRetry) { Text(Ta.RETRY) }
        }
    }
}

@Composable
fun SectionTitle(text: String, modifier: Modifier = Modifier) {
    Text(text, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold,
        modifier = modifier.padding(top = 8.dp, bottom = 4.dp))
}
