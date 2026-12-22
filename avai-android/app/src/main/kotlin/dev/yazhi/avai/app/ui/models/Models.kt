package dev.yazhi.avai.app.ui.models

import android.net.Uri
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import dev.yazhi.avai.app.AppContainer
import dev.yazhi.avai.app.EngineState
import dev.yazhi.avai.app.local.LocalModelFile
import dev.yazhi.avai.app.local.LocalModelStore
import dev.yazhi.avai.app.ui.Ta
import dev.yazhi.avai.app.ui.avaiViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.util.Locale

data class ModelsState(
    val files: List<LocalModelFile> = emptyList(),
    /** Fraction copied, or null when no import is running; -1 when the size is unknown. */
    val importing: Float? = null,
    val importError: String? = null,
)

class ModelsViewModel(private val c: AppContainer) : ViewModel() {
    val store: LocalModelStore = c.localModels
    val engine: StateFlow<EngineState> = c.engineState
    private val _state = MutableStateFlow(ModelsState(files = store.models()))
    val state: StateFlow<ModelsState> = _state

    fun refresh() { _state.value = _state.value.copy(files = store.models()) }

    fun import(uri: Uri) {
        if (_state.value.importing != null) return
        _state.value = _state.value.copy(importing = -1f, importError = null)
        viewModelScope.launch {
            val result = runCatching {
                withContext(Dispatchers.IO) {
                    store.import(uri) { done, total ->
                        _state.value = _state.value.copy(importing = if (total > 0) done.toFloat() / total else -1f)
                    }
                }
            }
            _state.value = _state.value.copy(
                importing = null,
                importError = result.exceptionOrNull()?.let { if (it is LocalModelStore.NotGguf) Ta.NOT_GGUF else it.message },
            )
            refresh()
        }
    }

    fun load(m: LocalModelFile) = viewModelScope.launch { c.loadLocal(m) }
    fun unload() = viewModelScope.launch { c.unloadLocal() }

    fun delete(m: LocalModelFile) = viewModelScope.launch {
        val running = c.engineState.value
        if ((running as? EngineState.Ready)?.name == m.name) c.unloadLocal()
        withContext(Dispatchers.IO) { store.delete(m) }
        refresh()
    }
}

private fun gb(bytes: Long): String = String.format(Locale.ROOT, "%.1f", bytes / 1_073_741_824.0)

/**
 * சாதன அறிவு: the model that runs on this phone. Lists the GGUF files in the
 * app's models folder, imports one from storage, and loads or frees it.
 */
@Composable
fun ModelsScreen(onBack: () -> Unit) {
    val vm = avaiViewModel { ModelsViewModel(it) }
    val state by vm.state.collectAsStateWithLifecycle()
    val engine by vm.engine.collectAsStateWithLifecycle()
    val pick = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri -> uri?.let(vm::import) }

    BackHandler(onBack = onBack)
    // Pick up files copied in with adb while the app was open.
    LaunchedEffect(Unit) { vm.refresh() }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = Ta.BACK) }
            Text(Ta.MODELS, style = MaterialTheme.typography.headlineMedium)
        }
        Text(Ta.MODELS_INTRO, style = MaterialTheme.typography.bodyMedium)
        Text(Ta.ram(gb(vm.store.totalRam())), style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant)

        when (val e = engine) {
            is EngineState.Loading -> {
                Text(Ta.LOADING, style = MaterialTheme.typography.labelLarge)
                LinearProgressIndicator(Modifier.fillMaxWidth())
            }
            is EngineState.Failed -> Text(Ta.error(e.error), color = MaterialTheme.colorScheme.error)
            else -> Unit
        }

        if (state.files.isEmpty()) Text(Ta.NO_MODELS, style = MaterialTheme.typography.bodyMedium)
        state.files.forEach { m ->
            val running = (engine as? EngineState.Ready)?.name == m.name
            val loading = (engine as? EngineState.Loading)?.name == m.name
            Card(
                colors = CardDefaults.cardColors(
                    containerColor = if (running) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.surfaceContainer,
                ),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(m.name, style = MaterialTheme.typography.titleMedium)
                    Text(
                        Ta.size(gb(m.bytes)) + if (running) " · ${Ta.ACTIVE}" else "",
                        style = MaterialTheme.typography.bodySmall,
                    )
                    if (!vm.store.fits(m)) Text(Ta.TOO_BIG, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        if (running) OutlinedButton(onClick = { vm.unload() }) { Text(Ta.UNLOAD) }
                        else Button(onClick = { vm.load(m) }, enabled = !loading && engine !is EngineState.Loading) { Text(Ta.LOAD) }
                        TextButton(onClick = { vm.delete(m) }, enabled = !loading) {
                            Icon(Icons.Filled.Delete, contentDescription = null)
                            Text(Ta.DELETE, modifier = Modifier.padding(start = 4.dp))
                        }
                    }
                }
            }
        }

        val importing = state.importing
        if (importing != null) {
            Text(Ta.IMPORTING, style = MaterialTheme.typography.labelLarge)
            if (importing < 0f) LinearProgressIndicator(Modifier.fillMaxWidth())
            else LinearProgressIndicator(progress = { importing }, modifier = Modifier.fillMaxWidth())
        } else {
            Button(onClick = { pick.launch(arrayOf("application/octet-stream", "*/*")) }) {
                Icon(Icons.Filled.Add, contentDescription = null)
                Text(Ta.IMPORT, modifier = Modifier.padding(start = 6.dp))
            }
        }
        state.importError?.let { Text(it, color = MaterialTheme.colorScheme.error) }

        Text(Ta.FOLDER, style = MaterialTheme.typography.titleSmall)
        SelectionContainer {
            Text(vm.store.dir.absolutePath, style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
