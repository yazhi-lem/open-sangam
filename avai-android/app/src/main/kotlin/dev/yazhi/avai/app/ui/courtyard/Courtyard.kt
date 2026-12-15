package dev.yazhi.avai.app.ui.courtyard

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.outlined.Star
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ElevatedCard
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SuggestionChip
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import dev.yazhi.avai.app.AppContainer
import dev.yazhi.avai.app.data.ArtifactReflectionEntity
import dev.yazhi.avai.app.data.CourtyardRoomEntity
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.app.ui.avaiViewModel
import dev.yazhi.avai.app.ui.components.ArtifactBody
import dev.yazhi.avai.app.ui.components.PulavarMark
import dev.yazhi.avai.app.ui.components.SectionTitle
import dev.yazhi.avai.core.corpus.Hall
import dev.yazhi.avai.core.corpus.ROOM_PRESETS
import dev.yazhi.avai.core.corpus.RoomPreset
import dev.yazhi.avai.core.corpus.SangamArtifact
import dev.yazhi.avai.core.corpus.TINAI_TA
import dev.yazhi.avai.core.corpus.reflectionPrompt
import dev.yazhi.avai.core.pulavar.Pulavar
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.filterNotNull
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.time.LocalDate

class CourtyardViewModel(private val c: AppContainer) : ViewModel() {
    private val today = LocalDate.now()

    private val _artifact = MutableStateFlow<SangamArtifact?>(null)
    val artifact: StateFlow<SangamArtifact?> = _artifact

    @OptIn(ExperimentalCoroutinesApi::class)
    val reflection: StateFlow<ArtifactReflectionEntity?> = _artifact.filterNotNull()
        .flatMapLatest { c.db.reflections().forDay(it.id, today.toString()) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    init {
        viewModelScope.launch { _artifact.value = c.corpus.await().daily(today) }
    }

    fun save(note: String, bookmarked: Boolean? = null) {
        val a = _artifact.value ?: return
        viewModelScope.launch {
            val dao = c.db.reflections()
            val existing = dao.forDayNow(a.id, today.toString())
            if (existing == null) {
                dao.insert(ArtifactReflectionEntity(
                    artifactId = a.id, note = note, bookmarked = bookmarked ?: false,
                    date = today.toString(), createdAt = System.currentTimeMillis(),
                ))
            } else {
                dao.update(existing.copy(note = note, bookmarked = bookmarked ?: existing.bookmarked))
            }
        }
    }

    /** Opens a room on today's artifact; [onOpen] gets the new room id. */
    fun debate(onOpen: (Long) -> Unit) {
        val a = _artifact.value ?: return
        val hall = if (a.tinai in TINAI_TA) Hall.AKAM else Hall.PURAM
        openRoom(RoomPreset("${a.label} — அவையில் விவாதம்", hall,
            listOf(Pulavar.KABILAR, Pulavar.AVVAIYAR, Pulavar.NAKKEERAR)), a.id, onOpen)
    }

    fun openPreset(p: RoomPreset, onOpen: (Long) -> Unit) = openRoom(p, null, onOpen)

    private fun openRoom(p: RoomPreset, artifactId: String?, onOpen: (Long) -> Unit) {
        viewModelScope.launch {
            val id = c.db.rooms().insert(CourtyardRoomEntity(
                title = p.title, hall = p.hall.key, seated = p.seated.joinToString(",") { it.id },
                artifactId = artifactId, lastActive = System.currentTimeMillis(),
            ))
            onOpen(id)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun CourtyardScreen(onOpenRoom: (Long) -> Unit) {
    val vm = avaiViewModel { CourtyardViewModel(it) }
    val artifact by vm.artifact.collectAsStateWithLifecycle()
    val reflection by vm.reflection.collectAsStateWithLifecycle()

    LazyColumn(
        Modifier.fillMaxSize(),
        contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        item {
            Text(Ta.APP, style = MaterialTheme.typography.displaySmall, color = MaterialTheme.colorScheme.primary)
            Text(Ta.TODAY, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        item {
            val a = artifact
            if (a == null) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    CircularProgressIndicator()
                    Text(Ta.LOADING_CORPUS)
                }
            } else {
                ArtifactCard(a, reflection, onSave = vm::save, onDebate = { vm.debate(onOpenRoom) })
            }
        }
        item { SectionTitle(Ta.COUNCIL) }
        item {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                items(Pulavar.entries) { p -> PulavarCard(p) }
            }
        }
        item { SectionTitle(Ta.QUICK_TOPICS) }
        item {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                ROOM_PRESETS.forEach { p ->
                    SuggestionChip(onClick = { vm.openPreset(p, onOpenRoom) }, label = { Text(p.title) })
                }
            }
        }
    }
}

@Composable
private fun ArtifactCard(
    a: SangamArtifact,
    reflection: ArtifactReflectionEntity?,
    onSave: (String, Boolean?) -> Unit,
    onDebate: () -> Unit,
) {
    var note by rememberSaveable(a.id, reflection?.id) { mutableStateOf(reflection?.note.orEmpty()) }
    var justSaved by remember { mutableStateOf(false) }
    val bookmarked = reflection?.bookmarked == true
    ElevatedCard(
        colors = CardDefaults.elevatedCardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Box(Modifier.fillMaxWidth()) {
                ArtifactBody(a)
                IconButton(onClick = { onSave(note, !bookmarked) }, modifier = Modifier.align(Alignment.TopEnd)) {
                    Icon(
                        if (bookmarked) Icons.Filled.Star else Icons.Outlined.Star,
                        contentDescription = if (bookmarked) Ta.UNBOOKMARK else Ta.BOOKMARK,
                        tint = MaterialTheme.colorScheme.tertiary,
                    )
                }
            }
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.tertiaryContainer)) {
                Text(reflectionPrompt(a), style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(14.dp))
            }
            OutlinedTextField(
                value = note,
                onValueChange = { note = it; justSaved = false },
                placeholder = { Text(Ta.REFLECT_HINT) },
                minLines = 3,
                modifier = Modifier.fillMaxWidth(),
            )
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                FilledTonalButton(onClick = { onSave(note, null); justSaved = true }, enabled = note.isNotBlank()) {
                    Text(if (justSaved) Ta.SAVED else Ta.SAVE_REFLECTION)
                }
                Button(onClick = onDebate) { Text(Ta.DEBATE_THIS) }
            }
        }
    }
}

@Composable
private fun PulavarCard(p: Pulavar) {
    Card(
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow),
        modifier = Modifier.widthIn(max = 240.dp),
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                PulavarMark(p)
                Column {
                    Text(p.nameTa, style = MaterialTheme.typography.titleLarge)
                    Text(p.field, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.secondary)
                }
            }
            Text(p.voice, style = MaterialTheme.typography.bodyMedium, maxLines = 5)
        }
    }
}
