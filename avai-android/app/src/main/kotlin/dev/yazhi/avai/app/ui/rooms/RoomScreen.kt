package dev.yazhi.avai.app.ui.rooms

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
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
import dev.yazhi.avai.app.data.CourtyardMessageEntity
import dev.yazhi.avai.app.data.CourtyardRoomEntity
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.app.ui.avaiViewModel
import dev.yazhi.avai.app.ui.components.CitedText
import dev.yazhi.avai.app.ui.components.ErrorCard
import dev.yazhi.avai.app.ui.components.LampCursor
import dev.yazhi.avai.app.ui.components.PulavarMark
import dev.yazhi.avai.app.ui.components.ReportAction
import dev.yazhi.avai.core.report.ReportSurface
import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.debate.DebateEvent
import dev.yazhi.avai.core.debate.Turn
import dev.yazhi.avai.core.pulavar.Pulavar
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

/** What the room shows besides saved messages. */
data class LiveState(
    val speaking: Pulavar? = null,
    val partial: String = "",
    val error: Throwable? = null,
    val running: Boolean = false,
)

class DebateRoomViewModel(private val c: AppContainer, private val roomId: Long) : ViewModel() {
    val room: StateFlow<CourtyardRoomEntity?> = c.db.rooms().room(roomId)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)
    val messages: StateFlow<List<CourtyardMessageEntity>> = c.db.rooms().messages(roomId)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    private val _live = MutableStateFlow(LiveState())
    val live: StateFlow<LiveState> = _live

    private val _corpus = MutableStateFlow<Corpus?>(null)
    val corpus: StateFlow<Corpus?> = _corpus

    private var job: Job? = null
    private var lastSpeakers: List<Pulavar> = emptyList()

    init {
        viewModelScope.launch { _corpus.value = c.corpus.await() }
    }

    /** The reader speaks; every seated pulavar answers in turn. */
    fun send(text: String) {
        val r = room.value ?: return
        viewModelScope.launch {
            c.db.rooms().insert(CourtyardMessageEntity(
                roomId = roomId, speaker = "user", text = text.trim(), citations = "",
                createdAt = System.currentTimeMillis(),
            ))
            run(seatedOf(r.seated))
        }
    }

    /** Another round among the pulavars, without a new word from the reader. */
    fun nextRound() { room.value?.let { run(seatedOf(it.seated)) } }

    /** Only [p] answers. */
    fun askOnly(p: Pulavar) = run(listOf(p))

    fun retry() = run(lastSpeakers)

    private fun run(speakers: List<Pulavar>) {
        val r = room.value ?: return
        if (_live.value.running || speakers.isEmpty()) return
        lastSpeakers = speakers
        job = viewModelScope.launch {
            _live.value = LiveState(running = true)
            val corpus = c.corpus.await()
            val history = c.db.rooms().messagesNow(roomId).map {
                Turn(Pulavar.byId(it.speaker), it.text)
            }
            val remaining = speakers.toMutableList()
            c.debate().round(
                topic = r.title,
                anchor = r.artifactId?.let { corpus[it] },
                speakers = speakers,
                seated = seatedOf(r.seated),
                history = history,
            ).collect { e ->
                when (e) {
                    is DebateEvent.TurnStarted -> _live.value = LiveState(speaking = e.pulavar, running = true)
                    is DebateEvent.Delta -> _live.value = _live.value.copy(partial = _live.value.partial + e.text)
                    is DebateEvent.TurnFinished -> {
                        c.db.rooms().insert(CourtyardMessageEntity(
                            roomId = roomId, speaker = e.pulavar.id, text = e.text,
                            citations = e.citations.joinToString(",") { it.id },
                            createdAt = System.currentTimeMillis(),
                        ))
                        c.db.rooms().touch(roomId, System.currentTimeMillis())
                        remaining.remove(e.pulavar)
                        _live.value = LiveState(running = true)
                    }
                    is DebateEvent.Failed -> {
                        // Retry resumes with whoever had not spoken yet.
                        lastSpeakers = remaining.toList()
                        _live.value = LiveState(error = e.error)
                    }
                }
            }
            if (_live.value.error == null) _live.value = LiveState()
        }
    }

    override fun onCleared() { job?.cancel() }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun RoomScreen(roomId: Long, onBack: (() -> Unit)?) {
    val vm = avaiViewModel(key = "room:$roomId") { DebateRoomViewModel(it, roomId) }
    val room by vm.room.collectAsStateWithLifecycle()
    val messages by vm.messages.collectAsStateWithLifecycle()
    val live by vm.live.collectAsStateWithLifecycle()
    val corpus by vm.corpus.collectAsStateWithLifecycle()
    val seated = room?.let { seatedOf(it.seated) }.orEmpty()
    var draft by rememberSaveable(roomId) { mutableStateOf("") }
    val list = rememberLazyListState()

    LaunchedEffect(messages.size, live.partial.length / 80, live.error) {
        val count = list.layoutInfo.totalItemsCount
        if (count > 0) list.animateScrollToItem(count - 1)
    }

    Column(Modifier.fillMaxSize().imePadding()) {
        TopAppBar(
            windowInsets = WindowInsets(0, 0, 0, 0), // the app shell already pads the status bar
            title = {
                Column {
                    Text(room?.title.orEmpty(), style = MaterialTheme.typography.titleLarge, maxLines = 2)
                    Text(seated.joinToString(" · ") { it.nameTa }, style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            },
            navigationIcon = {
                if (onBack != null) IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = Ta.BACK)
                }
            },
        )
        LazyColumn(
            state = list,
            modifier = Modifier.weight(1f).fillMaxWidth(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            room?.artifactId?.let { id ->
                corpus?.get(id)?.let { a ->
                    item(key = "anchor") {
                        dev.yazhi.avai.app.ui.components.CitationPill(dev.yazhi.avai.core.corpus.Citation(a.id, a))
                    }
                }
            }
            if (messages.isEmpty() && !live.running) item(key = "empty") {
                Text(Ta.ROOM_EMPTY, style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            items(messages, key = { it.id }) { m ->
                MessageBubble(Pulavar.byId(m.speaker), m.speaker == "user", m.text, corpus, streaming = false,
                    citations = m.citations.split(',').map { it.trim() }.filter { it.isNotEmpty() },
                    modifier = Modifier.animateItem())
            }
            live.speaking?.let { p ->
                item(key = "live") {
                    MessageBubble(p, false, live.partial, corpus, streaming = true)
                }
            }
            live.error?.let { e -> item(key = "error") { ErrorCard(e, onRetry = vm::retry) } }
        }
        Composer(
            draft = draft,
            onDraft = { draft = it },
            enabled = !live.running && room != null,
            seated = seated,
            onSend = { vm.send(draft); draft = "" },
            onNextRound = vm::nextRound,
            onAskOnly = vm::askOnly,
            hasTurns = messages.isNotEmpty(),
        )
    }
}

@Composable
private fun MessageBubble(
    p: Pulavar?, isUser: Boolean, text: String, corpus: Corpus?, streaming: Boolean,
    citations: List<String> = emptyList(), modifier: Modifier = Modifier,
) {
    Row(modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        PulavarMark(if (isUser) null else p, size = 36)
        Card(
            colors = CardDefaults.cardColors(
                containerColor = if (isUser) MaterialTheme.colorScheme.secondaryContainer
                else MaterialTheme.colorScheme.surfaceContainer,
            ),
            modifier = Modifier.weight(1f),
        ) {
            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(
                    if (isUser) Ta.YOU else p?.nameTa.orEmpty(),
                    style = MaterialTheme.typography.titleSmall,
                    color = if (isUser) MaterialTheme.colorScheme.secondary else MaterialTheme.colorScheme.primary,
                )
                if (streaming && text.isEmpty()) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(Ta.speaking(p?.nameTa.orEmpty()), style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Spacer(Modifier.width(8.dp)); LampCursor()
                    }
                } else if (isUser) {
                    Text(text, style = MaterialTheme.typography.bodyLarge)
                } else {
                    CitedText(text, corpus)
                    if (streaming) LampCursor()
                    else ReportAction(ReportSurface.ROOM_TURN, content = text, pulavar = p?.id, citations = citations)
                }
            }
        }
    }
}

@Composable
private fun Composer(
    draft: String,
    onDraft: (String) -> Unit,
    enabled: Boolean,
    seated: List<Pulavar>,
    onSend: () -> Unit,
    onNextRound: () -> Unit,
    onAskOnly: (Pulavar) -> Unit,
    hasTurns: Boolean,
) {
    var menu by rememberSaveable { mutableStateOf(false) }
    Surface(color = MaterialTheme.colorScheme.surfaceContainerLow, tonalElevation = 2.dp) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = onNextRound, enabled = enabled && hasTurns) { Text(Ta.NEXT_ROUND) }
                androidx.compose.foundation.layout.Box {
                    OutlinedButton(onClick = { menu = true }, enabled = enabled) { Text(Ta.ASK_ONLY) }
                    DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                        seated.forEach { p ->
                            DropdownMenuItem(text = { Text(p.nameTa) }, onClick = { menu = false; onAskOnly(p) })
                        }
                    }
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = draft, onValueChange = onDraft,
                    placeholder = { Text(Ta.MESSAGE_HINT) },
                    modifier = Modifier.weight(1f), maxLines = 5,
                )
                FilledIconButton(onClick = onSend, enabled = enabled && draft.isNotBlank()) {
                    Icon(Icons.AutoMirrored.Filled.Send, contentDescription = Ta.SEND)
                }
            }
        }
    }
}
