package dev.yazhi.avai.app.ui.archive

import android.content.Context
import android.content.Intent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Share
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.PrimaryTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import dev.yazhi.avai.app.AppContainer
import dev.yazhi.avai.app.data.ArtifactReflectionEntity
import dev.yazhi.avai.app.data.CourtyardRoomEntity
import dev.yazhi.avai.app.data.SavedPoemEntity
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.app.ui.avaiViewModel
import dev.yazhi.avai.app.ui.components.EmptyState
import dev.yazhi.avai.app.ui.rooms.seatedOf
import dev.yazhi.avai.app.ui.studio.SavedCritique
import dev.yazhi.avai.app.ui.theme.VerseStyle
import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.corpus.thinai
import dev.yazhi.avai.core.yaappu.PaForm
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.serialization.json.Json

class ArchiveViewModel(private val c: AppContainer) : ViewModel() {
    val poems: StateFlow<List<SavedPoemEntity>> = c.db.poems().poems()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    val reflections: StateFlow<List<ArtifactReflectionEntity>> = c.db.reflections().reflections()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    val rooms: StateFlow<List<CourtyardRoomEntity>> = c.db.rooms().rooms()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    private val _corpus = MutableStateFlow<Corpus?>(null)
    val corpus: StateFlow<Corpus?> = _corpus

    init { viewModelScope.launch { _corpus.value = c.corpus.await() } }

    fun deletePoem(id: Long) = viewModelScope.launch { c.db.poems().delete(id) }
    fun deleteReflection(id: Long) = viewModelScope.launch { c.db.reflections().delete(id) }
}

private fun share(ctx: Context, text: String) {
    val send = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
    ctx.startActivity(Intent.createChooser(send, Ta.SHARE))
}

private val json = Json { ignoreUnknownKeys = true }

@Composable
fun ArchiveScreen(onOpenRoom: (Long) -> Unit) {
    val vm = avaiViewModel { ArchiveViewModel(it) }
    val poems by vm.poems.collectAsStateWithLifecycle()
    val reflections by vm.reflections.collectAsStateWithLifecycle()
    val rooms by vm.rooms.collectAsStateWithLifecycle()
    val corpus by vm.corpus.collectAsStateWithLifecycle()
    var tab by rememberSaveable { mutableStateOf(0) }
    val ctx = LocalContext.current

    Column(Modifier.fillMaxSize()) {
        PrimaryTabRow(selectedTabIndex = tab) {
            listOf(Ta.POEMS, Ta.REFLECTIONS, Ta.DEBATES).forEachIndexed { i, label ->
                Tab(selected = tab == i, onClick = { tab = i }, text = { Text(label) })
            }
        }
        LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            when (tab) {
                0 -> {
                    if (poems.isEmpty()) item { EmptyState(Ta.EMPTY_POEMS) }
                    items(poems, key = { it.id }) { p ->
                        val critique = p.critiqueJson?.let { runCatching { json.decodeFromString<SavedCritique>(it) }.getOrNull() }
                        ArchiveCard(
                            title = p.title,
                            meta = listOfNotNull(p.thinai?.let { thinai(it)?.nameTa },
                                PaForm.entries.firstOrNull { it.name == p.form }?.ta).joinToString(" · "),
                            body = p.lines, extra = p.porul.ifBlank { null },
                            note = critique?.let { if (it.faults.isEmpty()) Ta.FORM_HOLDS else "${Ta.FAULTS}: ${it.faults.size}" },
                            onShare = { share(ctx, "${p.title}\n\n${p.lines}\n\n${p.porul}".trim()) },
                            onDelete = { vm.deletePoem(p.id) },
                            modifier = Modifier.animateItem(),
                        )
                    }
                }
                1 -> {
                    if (reflections.isEmpty()) item { EmptyState(Ta.EMPTY_REFLECTIONS) }
                    items(reflections, key = { it.id }) { r ->
                        val a = corpus?.get(r.artifactId)
                        ArchiveCard(
                            title = a?.label ?: r.artifactId,
                            meta = r.date + if (r.bookmarked) " ★" else "",
                            body = a?.verse ?: "", extra = r.note.ifBlank { null }, note = null,
                            onShare = { share(ctx, "${a?.label.orEmpty()}\n${a?.verse.orEmpty()}\n\n${r.note}".trim()) },
                            onDelete = { vm.deleteReflection(r.id) },
                            modifier = Modifier.animateItem(),
                        )
                    }
                }
                else -> {
                    if (rooms.isEmpty()) item { EmptyState(Ta.EMPTY_DEBATES) }
                    items(rooms, key = { it.id }) { r ->
                        Card(
                            onClick = { onOpenRoom(r.id) },
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
                            modifier = Modifier.fillMaxWidth().animateItem(),
                        ) {
                            Column(Modifier.padding(16.dp)) {
                                Text(r.title, style = MaterialTheme.typography.titleMedium)
                                Text(seatedOf(r.seated).joinToString(" · ") { it.nameTa },
                                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ArchiveCard(
    title: String, meta: String, body: String, extra: String?, note: String?,
    onShare: () -> Unit, onDelete: () -> Unit, modifier: Modifier = Modifier,
) {
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer), modifier = modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row {
                Column(Modifier.weight(1f)) {
                    Text(title, style = MaterialTheme.typography.titleLarge)
                    if (meta.isNotBlank()) Text(meta, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.secondary)
                }
                IconButton(onClick = onShare) { Icon(Icons.Filled.Share, contentDescription = Ta.SHARE) }
                IconButton(onClick = onDelete) { Icon(Icons.Filled.Delete, contentDescription = Ta.DELETE) }
            }
            if (body.isNotBlank()) Text(body, style = VerseStyle, maxLines = 8)
            extra?.let { Text(it, style = MaterialTheme.typography.bodyMedium) }
            note?.let { Text(it, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant) }
        }
    }
}
