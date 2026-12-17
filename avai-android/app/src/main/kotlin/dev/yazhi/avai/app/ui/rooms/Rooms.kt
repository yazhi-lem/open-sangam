package dev.yazhi.avai.app.ui.rooms

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ListItem
import androidx.compose.material3.ListItemDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import dev.yazhi.avai.app.AppContainer
import dev.yazhi.avai.app.data.CourtyardRoomEntity
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.app.ui.avaiViewModel
import dev.yazhi.avai.app.ui.components.EmptyState
import dev.yazhi.avai.app.ui.components.SectionTitle
import dev.yazhi.avai.core.corpus.Hall
import dev.yazhi.avai.core.corpus.ROOM_PRESETS
import dev.yazhi.avai.core.corpus.RoomPreset
import dev.yazhi.avai.core.pulavar.Pulavar
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

class RoomsViewModel(private val c: AppContainer) : ViewModel() {
    val rooms: StateFlow<List<CourtyardRoomEntity>> = c.db.rooms().rooms()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    fun create(p: RoomPreset, onOpen: (Long) -> Unit) {
        viewModelScope.launch {
            onOpen(c.db.rooms().insert(CourtyardRoomEntity(
                title = p.title, hall = p.hall.key, seated = p.seated.joinToString(",") { it.id },
                artifactId = null, lastActive = System.currentTimeMillis(),
            )))
        }
    }

    fun delete(id: Long) = viewModelScope.launch { c.db.rooms().delete(id) }
}

fun hallOf(key: String): Hall = Hall.entries.firstOrNull { it.key == key } ?: Hall.PURAM
fun seatedOf(csv: String): List<Pulavar> = csv.split(',').mapNotNull { Pulavar.byId(it) }

@Composable
fun RoomList(selected: Long?, onOpen: (Long) -> Unit, modifier: Modifier = Modifier) {
    val vm = avaiViewModel { RoomsViewModel(it) }
    val rooms by vm.rooms.collectAsStateWithLifecycle()
    var hall by rememberSaveable { mutableStateOf(Hall.AKAM) }
    var creating by rememberSaveable { mutableStateOf(false) }

    androidx.compose.foundation.layout.Box(modifier.fillMaxSize()) {
        LazyColumn(
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 96.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            item { Text(Ta.TAB_ROOMS, style = MaterialTheme.typography.headlineMedium) }
            item {
                SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                    Hall.entries.forEachIndexed { i, h ->
                        SegmentedButton(
                            selected = hall == h,
                            onClick = { hall = h },
                            shape = SegmentedButtonDefaults.itemShape(i, Hall.entries.size),
                        ) { Text(h.nameTa) }
                    }
                }
                Text(hall.gloss, style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(top = 6.dp))
            }
            item { SectionTitle(Ta.READY_ROOMS) }
            items(ROOM_PRESETS.filter { it.hall == hall }, key = { "preset:" + it.title }) { p ->
                Card(
                    onClick = { vm.create(p, onOpen) },
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Column(Modifier.padding(16.dp)) {
                        Text(p.title, style = MaterialTheme.typography.titleMedium)
                        Text(p.seated.joinToString(" · ") { it.nameTa }, style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
            item { SectionTitle(Ta.YOUR_ROOMS) }
            val mine = rooms.filter { it.hall == hall.key }
            if (mine.isEmpty()) item { EmptyState(Ta.EMPTY_DEBATES) }
            items(mine, key = { "room:" + it.id }) { r ->
                ListItem(
                    headlineContent = { Text(r.title) },
                    supportingContent = { Text(seatedOf(r.seated).joinToString(" · ") { it.nameTa }) },
                    trailingContent = {
                        IconButton(onClick = { vm.delete(r.id) }) { Icon(Icons.Filled.Delete, contentDescription = Ta.DELETE) }
                    },
                    colors = ListItemDefaults.colors(
                        containerColor = if (r.id == selected) MaterialTheme.colorScheme.secondaryContainer
                        else MaterialTheme.colorScheme.surface,
                    ),
                    modifier = Modifier.animateItem().clickableRow { onOpen(r.id) },
                )
            }
        }
        ExtendedFloatingActionButton(
            onClick = { creating = true },
            icon = { Icon(Icons.Filled.Add, contentDescription = null) },
            text = { Text(Ta.NEW_ROOM) },
            modifier = Modifier.align(androidx.compose.ui.Alignment.BottomEnd).padding(16.dp),
        )
    }
    if (creating) NewRoomDialog(hall, onDismiss = { creating = false }, onCreate = { p ->
        creating = false
        vm.create(p, onOpen)
    })
}

private fun Modifier.clickableRow(onClick: () -> Unit) =
    this.then(Modifier.clickable(role = androidx.compose.ui.semantics.Role.Button, onClick = onClick))

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun NewRoomDialog(hall: Hall, onDismiss: () -> Unit, onCreate: (RoomPreset) -> Unit) {
    var title by rememberSaveable { mutableStateOf("") }
    val seated = remember { mutableStateListOf(Pulavar.KABILAR, Pulavar.AVVAIYAR, Pulavar.NAKKEERAR) }
    val ok = title.isNotBlank() && seated.size in 2..4
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("${Ta.NEW_ROOM} · ${hall.nameTa}") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                OutlinedTextField(value = title, onValueChange = { title = it }, label = { Text(Ta.ROOM_TITLE_HINT) },
                    modifier = Modifier.fillMaxWidth())
                Text(Ta.CHOOSE_PULAVARS, style = MaterialTheme.typography.labelLarge)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Pulavar.entries.forEach { p ->
                        FilterChip(
                            selected = p in seated,
                            onClick = { if (p in seated) seated.remove(p) else if (seated.size < 4) seated.add(p) },
                            label = { Text(p.nameTa) },
                        )
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = { onCreate(RoomPreset(title.trim(), hall, seated.toList())) }, enabled = ok) { Text(Ta.CREATE) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text(Ta.CANCEL) } },
    )
}
