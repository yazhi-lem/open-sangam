package dev.yazhi.avai.app.ui.studio

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.PrimaryTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import dev.yazhi.avai.app.AppContainer
import dev.yazhi.avai.app.data.SavedPoemEntity
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.app.ui.avaiViewModel
import dev.yazhi.avai.app.ui.components.ReportAction
import dev.yazhi.avai.core.report.ReportSurface
import dev.yazhi.avai.app.ui.components.ErrorCard
import dev.yazhi.avai.app.ui.components.SectionTitle
import dev.yazhi.avai.app.ui.theme.VerseStyle
import dev.yazhi.avai.core.corpus.THINAI_CATALOG
import dev.yazhi.avai.core.corpus.Thinai
import dev.yazhi.avai.core.corpus.thinai
import dev.yazhi.avai.core.studio.Composition
import dev.yazhi.avai.core.studio.CritiqueCard
import dev.yazhi.avai.core.studio.PoetryStudio
import dev.yazhi.avai.core.yaappu.PaForm
import dev.yazhi.avai.core.yaappu.YaappuReport
import dev.yazhi.avai.core.yaappu.analyse
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import kotlinx.serialization.Serializable
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

/** What is saved with a poem in SavedPoemEntity.critiqueJson. */
@Serializable
data class SavedCritique(val faults: List<String>, val cards: List<CritiqueCard>)

data class StudioState(
    val busy: Boolean = false,
    val composition: Composition? = null,
    val report: YaappuReport? = null,
    val cards: List<CritiqueCard> = emptyList(),
    val error: Throwable? = null,
    val saved: Boolean = false,
)

class StudioViewModel(private val c: AppContainer) : ViewModel() {
    private val _state = MutableStateFlow(StudioState())
    val state: StateFlow<StudioState> = _state
    private var retry: (() -> Unit)? = null
    val retryAction: (() -> Unit)? get() = retry

    fun compose(t: Thinai, form: PaForm, feeling: String) {
        retry = { compose(t, form, feeling) }
        launchBusy {
            val (poem, report) = c.studio().compose(t, form, feeling)
            _state.value = StudioState(composition = poem, report = report)
        }
    }

    /** Local meter only: instant, offline. */
    fun measure(poem: String, form: PaForm) {
        _state.value = _state.value.copy(report = analyse(poem, form), cards = emptyList(), error = null, saved = false)
    }

    fun critique(poem: String, form: PaForm, t: Thinai?) {
        retry = { critique(poem, form, t) }
        launchBusy {
            val (report, cards) = c.studio().critique(poem, form, t)
            _state.value = _state.value.copy(busy = false, report = report, cards = cards)
        }
    }

    fun save(title: String, t: Thinai?, form: PaForm, lines: String, porul: String) {
        val s = _state.value
        viewModelScope.launch {
            c.db.poems().insert(SavedPoemEntity(
                title = title.ifBlank { lines.lineSequence().first().take(24) },
                thinai = t?.key, form = form.name, lines = lines, porul = porul,
                critiqueJson = s.report?.let { r ->
                    Json.encodeToString(SavedCritique(r.faults, s.cards))
                },
                createdAt = System.currentTimeMillis(),
            ))
            _state.value = _state.value.copy(saved = true)
        }
    }

    private fun launchBusy(block: suspend () -> Unit) {
        _state.value = _state.value.copy(busy = true, error = null, saved = false)
        viewModelScope.launch {
            try {
                block()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.value = _state.value.copy(busy = false, error = e)
            }
        }
    }
}

@Composable
fun StudioScreen(openThinai: String? = null, onThinaiOpened: () -> Unit = {}) {
    val vm = avaiViewModel { StudioViewModel(it) }
    val state by vm.state.collectAsStateWithLifecycle()
    var tab by rememberSaveable { mutableStateOf(0) }
    var thinaiKey by rememberSaveable { mutableStateOf("kurinji") }
    // Arriving from a திணை ground in the மண்டபம்: open the composer on that thinai.
    LaunchedEffect(openThinai) {
        if (openThinai != null && thinai(openThinai) != null) {
            thinaiKey = openThinai
            tab = 0
        }
        if (openThinai != null) onThinaiOpened()
    }
    var form by rememberSaveable { mutableStateOf(PaForm.AASIRIYAPPA) }
    var feeling by rememberSaveable { mutableStateOf("") }
    var ownPoem by rememberSaveable { mutableStateOf("") }
    val t = thinai(thinaiKey)!!

    Column(Modifier.fillMaxSize()) {
        PrimaryTabRow(selectedTabIndex = tab) {
            Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text(Ta.COMPOSER) })
            Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text(Ta.WORKBENCH) })
        }
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            ThinaiPicker(thinaiKey) { thinaiKey = it }
            FormPicker(form) { form = it }
            if (tab == 0) {
                ThinaiGuide(t)
                OutlinedTextField(
                    value = feeling, onValueChange = { feeling = it },
                    placeholder = { Text(Ta.FEELING_HINT) }, minLines = 2, modifier = Modifier.fillMaxWidth(),
                )
                Button(onClick = { vm.compose(t, form, feeling) }, enabled = !state.busy && feeling.isNotBlank()) {
                    Text(if (state.busy) Ta.COMPOSING else Ta.COMPOSE)
                }
            } else {
                OutlinedTextField(
                    value = ownPoem, onValueChange = { ownPoem = it },
                    placeholder = { Text(Ta.POEM_HINT) }, minLines = 4,
                    textStyle = VerseStyle, modifier = Modifier.fillMaxWidth(),
                )
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    FilledTonalButton(onClick = { vm.measure(ownPoem, form) }, enabled = ownPoem.isNotBlank()) { Text(Ta.MEASURE) }
                    Button(onClick = { vm.critique(ownPoem, form, t) }, enabled = !state.busy && ownPoem.isNotBlank()) {
                        Text(Ta.ASK_PULAVARS)
                    }
                }
            }
            if (state.busy) Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                CircularProgressIndicator()
                Text(if (tab == 0) Ta.COMPOSING else Ta.AUDITING)
            }
            state.error?.let { ErrorCard(it, onRetry = vm.retryAction) }
            if (tab == 0) state.composition?.let { poem ->
                PoemCard(poem)
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    FilledTonalButton(onClick = { vm.save(poem.title, t, form, poem.text, poem.porul) }, enabled = !state.saved) {
                        Text(if (state.saved) Ta.SAVED else Ta.SAVE_POEM)
                    }
                    OutlinedButton(onClick = { ownPoem = poem.text; tab = 1; vm.measure(poem.text, form) }) { Text(Ta.SEND_TO_AUDIT) }
                }
            }
            state.report?.let { ReportCards(it) }
            if (tab == 1) {
                state.cards.forEach { CritiqueCardView(it) }
                if (state.report != null) FilledTonalButton(
                    onClick = { vm.save("", t, form, ownPoem, "") }, enabled = !state.saved,
                ) { Text(if (state.saved) Ta.SAVED else Ta.SAVE_POEM) }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ThinaiPicker(selected: String, onPick: (String) -> Unit) {
    Text(Ta.CHOOSE_THINAI, style = MaterialTheme.typography.labelLarge)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        THINAI_CATALOG.forEach { t ->
            FilterChip(selected = t.key == selected, onClick = { onPick(t.key) }, label = { Text(t.nameTa) })
        }
    }
}

@Composable
private fun FormPicker(selected: PaForm, onPick: (PaForm) -> Unit) {
    Text(Ta.FORM, style = MaterialTheme.typography.labelLarge)
    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        PaForm.entries.forEach { f ->
            FilterChip(selected = f == selected, onClick = { onPick(f) }, label = { Text(f.ta) })
        }
    }
}

@Composable
private fun ThinaiGuide(t: Thinai) {
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(t.nameTa, style = MaterialTheme.typography.headlineSmall, color = MaterialTheme.colorScheme.secondary)
            Text(Ta.MUDHAL, style = MaterialTheme.typography.titleSmall)
            Text("${Ta.NILAM}: ${t.nilam}\n${Ta.POZHUTHU}: ${t.pozhuthu}", style = MaterialTheme.typography.bodyMedium)
            Text(Ta.KARU, style = MaterialTheme.typography.titleSmall)
            Text(t.karu.joinToString("\n") { "${it.first}: ${it.second}" }, style = MaterialTheme.typography.bodyMedium)
            Text(Ta.URI, style = MaterialTheme.typography.titleSmall)
            Text(t.uri, style = MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable
private fun PoemCard(p: Composition) {
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerHigh)) {
        Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(p.title, style = MaterialTheme.typography.headlineSmall)
            Text(p.text, style = VerseStyle)
            Text(Ta.PORUL, style = MaterialTheme.typography.titleSmall)
            Text(p.porul, style = MaterialTheme.typography.bodyMedium)
            Text(Ta.GENERATED_NOTE, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            ReportAction(
                ReportSurface.STUDIO_POEM,
                content = listOf(p.title, p.text, p.porul).filter { it.isNotBlank() }.joinToString("\n"),
            )
        }
    }
}

@Composable
fun ReportCards(r: YaappuReport) {
    SectionTitle(Ta.ASAI_SEER)
    r.lines.forEachIndexed { i, line ->
        Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow)) {
            Column(Modifier.padding(12.dp).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(Ta.lineN(i + 1), style = MaterialTheme.typography.titleSmall)
                line.seers.forEach { s ->
                    Text("${s.word} — ${s.asai.joinToString(" + ") { it.ta }} — ${s.vaaypaadu}",
                        style = MaterialTheme.typography.bodyMedium)
                }
                Text("${Ta.MONAI}: " + if (line.monaiWith.isEmpty()) Ta.NONE else Ta.monaiWith(line.monaiWith),
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
    }
    Text("${Ta.ETUKAI}: " + if (r.etukai.isEmpty()) Ta.NONE else r.etukai.joinToString(", ") { Ta.etukaiLines(it.first + 1, it.second + 1) },
        style = MaterialTheme.typography.bodyMedium)
    if (r.thalai.isNotEmpty()) {
        Text(Ta.THALAI, style = MaterialTheme.typography.titleSmall)
        Text(r.thalai.joinToString("\n") { "${it.from + 1}–${it.to + 1}: ${it.name}" }, style = MaterialTheme.typography.bodySmall)
    }
    Card(colors = CardDefaults.cardColors(
        containerColor = if (r.holds) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.errorContainer,
    )) {
        Column(Modifier.padding(14.dp).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(if (r.holds) Ta.FORM_HOLDS else Ta.FAULTS, style = MaterialTheme.typography.titleSmall)
            r.faults.forEach { Text("• $it", style = MaterialTheme.typography.bodyMedium) }
        }
    }
    Text(Ta.METER_NOTE, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
}

@Composable
fun CritiqueCardView(c: CritiqueCard) {
    val name = dev.yazhi.avai.core.pulavar.Pulavar.byId(c.pulavar)?.nameTa ?: c.pulavar
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer)) {
        Column(Modifier.padding(16.dp).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(name, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
            Text(c.heading, style = MaterialTheme.typography.titleMedium)
            Text(c.body, style = MaterialTheme.typography.bodyMedium)
            if (c.suggestion.isNotBlank()) {
                Text(Ta.SUGGESTION, style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.secondary)
                Text(c.suggestion, style = VerseStyle)
            }
            ReportAction(
                ReportSurface.STUDIO_CRITIQUE,
                content = listOf(c.heading, c.body, c.suggestion).filter { it.isNotBlank() }.joinToString("\n"),
                pulavar = c.pulavar,
            )
        }
    }
}
