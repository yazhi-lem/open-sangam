package dev.yazhi.avai.app.ui.mandapam

import androidx.activity.compose.BackHandler
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.AssistChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SuggestionChip
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import dev.yazhi.avai.app.AppContainer
import dev.yazhi.avai.app.EngineState
import dev.yazhi.avai.app.data.CourtyardRoomEntity
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.app.ui.avaiViewModel
import dev.yazhi.avai.app.ui.components.reducedMotion
import dev.yazhi.avai.core.corpus.Hall
import dev.yazhi.avai.core.corpus.thinai
import dev.yazhi.avai.core.mandapam.MandapamPlan
import dev.yazhi.avai.core.mandapam.MandapamPlan.Target
import dev.yazhi.avai.core.pulavar.Pulavar
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

class MandapamViewModel(private val c: AppContainer) : ViewModel() {
    val engine: StateFlow<EngineState> = c.engineState

    /** Opens a room on [topic] with [p] in the chair and a second voice to answer them. */
    fun convene(p: Pulavar, topic: String, onOpen: (Long) -> Unit) {
        val second = if (p == Pulavar.NAKKEERAR) Pulavar.AVVAIYAR else Pulavar.NAKKEERAR
        val hall = when (p) {
            Pulavar.KABILAR -> Hall.AKAM
            Pulavar.THOLKAPPIYAR -> Hall.MOZHI
            else -> Hall.PURAM
        }
        viewModelScope.launch {
            onOpen(c.db.rooms().insert(CourtyardRoomEntity(
                title = topic, hall = hall.key, seated = listOf(p, second).joinToString(",") { it.id },
                artifactId = null, lastActive = System.currentTimeMillis(),
            )))
        }
    }
}

/**
 * The மண்டபம் tab: the hall from above. The whole-hall view shows the lotus
 * plinth, the 300 pillars and the six திணை grounds; tapping the centre goes up
 * to the அவை மேடை, where each pulavar's seat convenes a room and the lamp
 * leads to the day's verse. Below the drawing the same targets are chips, for
 * TalkBack and for anyone who would rather not aim.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun MandapamScreen(
    onOpenRoom: (Long) -> Unit,
    onOpenStudio: (String) -> Unit,
    onOpenCourtyard: () -> Unit,
    onOpenModels: () -> Unit,
) {
    val vm = avaiViewModel { MandapamViewModel(it) }
    val engine by vm.engine.collectAsStateWithLifecycle()
    var peak by rememberSaveable { mutableStateOf(false) }
    var seat by rememberSaveable { mutableStateOf<String?>(null) }

    BackHandler(enabled = peak) { peak = false }

    val act: (Target) -> Unit = { t ->
        when (t) {
            Target.Peak -> peak = true
            Target.Lamp -> onOpenCourtyard()
            is Target.SeatOf -> seat = t.pulavar.id
            is Target.Ground -> onOpenStudio(t.thinaiKey)
        }
    }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (peak) {
                TextButton(onClick = { peak = false }) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = null)
                    Text(Ta.WHOLE_HALL, modifier = Modifier.padding(start = 6.dp))
                }
            } else {
                Text(Ta.MANDAPAM, style = MaterialTheme.typography.headlineMedium, color = MaterialTheme.colorScheme.primary)
            }
        }
        EngineChip(engine, onOpenModels)
        Text(
            if (peak) Ta.PEAK_HINT else Ta.MANDAPAM_HINT,
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )

        HallPlan(peak = peak, onTarget = act, modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp).aspectRatio(1f).align(Alignment.CenterHorizontally))

        if (peak) {
            Text(Ta.SEATS, style = MaterialTheme.typography.titleMedium)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Pulavar.entries.forEach { p -> SuggestionChip(onClick = { seat = p.id }, label = { Text(p.nameTa) }) }
                SuggestionChip(onClick = onOpenCourtyard, label = { Text(Ta.LAMP) })
            }
        } else {
            Text(Ta.GROUNDS, style = MaterialTheme.typography.titleMedium)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                MandapamPlan.ZONES.forEach { z ->
                    SuggestionChip(onClick = { onOpenStudio(z.thinaiKey) }, label = { Text(thinai(z.thinaiKey)?.nameTa ?: z.thinaiKey) })
                }
                SuggestionChip(onClick = { peak = true }, label = { Text(Ta.PEAK) })
            }
            Text(Ta.pillars(MandapamPlan.pillars().size), style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }

    seat?.let { id ->
        Pulavar.byId(id)?.let { p ->
            ConveneDialog(p, onDismiss = { seat = null }, onConvene = { topic ->
                seat = null
                vm.convene(p, topic, onOpenRoom)
            })
        }
    }
}

@Composable
private fun EngineChip(state: EngineState, onClick: () -> Unit) {
    val label = when (state) {
        EngineState.Off -> Ta.OFF
        is EngineState.Loading -> Ta.LOADING
        is EngineState.Ready -> Ta.onDevice(state.name.removeSuffix(".gguf"))
        is EngineState.Failed -> Ta.error(state.error)
    }
    AssistChip(
        onClick = onClick,
        label = { Text(label, maxLines = 2) },
        leadingIcon = { Icon(Icons.Filled.Settings, contentDescription = Ta.MODELS, modifier = Modifier.padding(2.dp)) },
        colors = if (state is EngineState.Ready) AssistChipDefaults.assistChipColors(
            containerColor = MaterialTheme.colorScheme.secondaryContainer,
            labelColor = MaterialTheme.colorScheme.onSecondaryContainer,
        ) else AssistChipDefaults.assistChipColors(),
    )
}

@Composable
private fun ConveneDialog(p: Pulavar, onDismiss: () -> Unit, onConvene: (String) -> Unit) {
    var topic by rememberSaveable { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(p.nameTa) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(p.field, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                Text(p.voice, style = MaterialTheme.typography.bodyMedium)
                OutlinedTextField(value = topic, onValueChange = { topic = it }, label = { Text(Ta.TOPIC_HINT) },
                    modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = { TextButton(onClick = { onConvene(topic.trim()) }, enabled = topic.isNotBlank()) { Text(Ta.CONVENE) } },
        dismissButton = { TextButton(onClick = onDismiss) { Text(Ta.CANCEL) } },
    )
}

/** Metres from the centre to the edge of the box in the peak view: the seats and their names. */
private const val PEAK_VIEW = 18f

/** The plan drawn to fit the box, zoomed to the whole hall or the peak. */
@Composable
private fun HallPlan(peak: Boolean, onTarget: (Target) -> Unit, modifier: Modifier) {
    val scheme = MaterialTheme.colorScheme
    val measurer = rememberTextMeasurer()
    val labelStyle = MaterialTheme.typography.labelLarge
    val still = reducedMotion()
    val viewRadius by animateFloatAsState(
        targetValue = if (peak) PEAK_VIEW else MandapamPlan.WORLD.toFloat(),
        animationSpec = tween(if (still) 0 else 650),
        label = "zoom",
    )
    val flicker = if (still) 1f else rememberInfiniteTransition(label = "lamp").animateFloat(
        initialValue = 0.75f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(900), RepeatMode.Reverse), label = "flame",
    ).value
    val slopPx = with(LocalDensity.current) { 24.dp.toPx() }
    val pillars = MandapamPlan.pillars()
    val seats = MandapamPlan.seats()
    val plinth = MandapamPlan.lotusOutline(MandapamPlan.PLINTH)
    val groundColors = listOf(
        scheme.secondaryContainer, scheme.tertiaryContainer, scheme.primaryContainer,
        scheme.surfaceContainerHighest, scheme.tertiaryContainer, scheme.secondaryContainer,
    )

    Canvas(
        modifier
            .semantics { contentDescription = if (peak) Ta.PEAK else Ta.MANDAPAM }
            .pointerInput(peak) {
                detectTapGestures { tap ->
                    val scale = min(size.width, size.height) / 2f / (if (peak) PEAK_VIEW else MandapamPlan.WORLD.toFloat())
                    val x = (tap.x - size.width / 2f) / scale
                    val y = (tap.y - size.height / 2f) / scale
                    MandapamPlan.hit(x.toDouble(), y.toDouble(), (slopPx / scale).toDouble(), peak)?.let(onTarget)
                }
            },
    ) {
        val s = min(size.width, size.height) / 2f / viewRadius
        val c = center
        fun at(x: Double, y: Double) = Offset(c.x + x.toFloat() * s, c.y + y.toFloat() * s)

        // The six திணை grounds.
        val gIn = MandapamPlan.GROUND_INNER.toFloat() * s
        val gOut = MandapamPlan.WORLD.toFloat() * s
        MandapamPlan.ZONES.forEachIndexed { i, z ->
            val start = Math.toDegrees(z.start).toFloat()
            val sweep = Math.toDegrees(z.sweep).toFloat() - 1.5f
            val mid = (gIn + gOut) / 2
            drawArc(
                color = groundColors[i % groundColors.size],
                startAngle = start, sweepAngle = sweep, useCenter = false,
                topLeft = Offset(c.x - mid, c.y - mid),
                size = androidx.compose.ui.geometry.Size(mid * 2, mid * 2),
                style = Stroke(width = gOut - gIn),
            )
            if (!peak) {
                val name = thinai(z.thinaiKey)?.nameTa ?: z.thinaiKey
                val layout = measurer.measure(name, labelStyle.copy(color = scheme.onSurface))
                val p = at(cos(z.mid) * (MandapamPlan.GROUND_INNER + MandapamPlan.WORLD) / 2, sin(z.mid) * (MandapamPlan.GROUND_INNER + MandapamPlan.WORLD) / 2)
                drawText(layout, topLeft = Offset(p.x - layout.size.width / 2f, p.y - layout.size.height / 2f))
            }
        }

        // Lotus plinth, steps, and the three decks.
        drawPath(polygon(plinth.map { at(it.x, it.y) }), scheme.surfaceContainerHigh)
        MandapamPlan.STEPS.forEach { r -> drawCircle(scheme.outlineVariant, r.toFloat() * s, c, style = Stroke(1.2f)) }
        MandapamPlan.LAYERS.forEachIndexed { i, layer ->
            drawCircle(if (i % 2 == 0) scheme.surfaceContainer else scheme.surfaceContainerLow, layer.deckRadius.toFloat() * s, c)
            drawCircle(scheme.outlineVariant, layer.deckRadius.toFloat() * s, c, style = Stroke(1f))
        }
        val pillarR = maxOf(0.42f * s, 1.3f)
        pillars.forEach { drawCircle(scheme.outline, pillarR, at(it.x, it.y)) }

        // The debate circle, seats and lamp.
        drawCircle(scheme.primaryContainer, MandapamPlan.DEBATE_CIRCLE.toFloat() * s, c)
        drawCircle(scheme.primary, MandapamPlan.DEBATE_CIRCLE.toFloat() * s, c, style = Stroke(1.5f))
        seats.forEach { seat ->
            val p = at(seat.x, seat.y)
            drawCircle(scheme.primary, 1.6f * s, p)
            if (peak) {
                val layout = measurer.measure(seat.pulavar.nameTa, labelStyle.copy(color = scheme.onPrimaryContainer))
                val out = 1.6f * s + 6f
                val dir = Offset(cos(seat.angle).toFloat(), sin(seat.angle).toFloat())
                val anchor = p + dir * (out + layout.size.width / 2f)
                drawText(layout, topLeft = Offset(anchor.x - layout.size.width / 2f, anchor.y - layout.size.height / 2f))
                val initial = measurer.measure(seat.pulavar.nameTa.take(1), TextStyle(color = scheme.onPrimary, fontSize = labelStyle.fontSize, fontFamily = labelStyle.fontFamily))
                drawText(initial, topLeft = Offset(p.x - initial.size.width / 2f, p.y - initial.size.height / 2f))
            }
        }
        lamp(c, MandapamPlan.LAMP_RADIUS.toFloat() * s, scheme.tertiary, flicker)
    }
}

private fun DrawScope.lamp(at: Offset, radius: Float, flame: Color, glow: Float) {
    drawCircle(
        Brush.radialGradient(listOf(flame.copy(alpha = 0.55f * glow), Color.Transparent), center = at, radius = radius * 3f),
        radius * 3f, at,
    )
    drawCircle(flame, radius * glow, at)
}

private fun polygon(points: List<Offset>): Path = Path().apply {
    points.firstOrNull()?.let { moveTo(it.x, it.y) }
    points.drop(1).forEach { lineTo(it.x, it.y) }
    close()
}
