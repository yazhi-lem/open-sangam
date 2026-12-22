package dev.yazhi.avai.app.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Create
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Place
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.VerticalDivider
import androidx.compose.material3.adaptive.navigationsuite.NavigationSuiteScaffold
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import dev.yazhi.avai.app.ui.archive.ArchiveScreen
import dev.yazhi.avai.app.ui.components.EmptyState
import dev.yazhi.avai.app.ui.courtyard.CourtyardScreen
import dev.yazhi.avai.app.ui.mandapam.MandapamScreen
import dev.yazhi.avai.app.ui.models.ModelsScreen
import dev.yazhi.avai.app.ui.rooms.RoomList
import dev.yazhi.avai.app.ui.rooms.RoomScreen
import dev.yazhi.avai.app.ui.studio.StudioScreen

enum class Tab(val label: String, val icon: ImageVector) {
    MANDAPAM(Ta.TAB_MANDAPAM, Icons.Filled.Place),
    COURTYARD(Ta.TAB_COURTYARD, Icons.Filled.Home),
    ROOMS(Ta.TAB_ROOMS, Icons.Filled.Person),
    STUDIO(Ta.TAB_STUDIO, Icons.Filled.Create),
    ARCHIVE(Ta.TAB_ARCHIVE, Icons.Filled.Star),
}

/**
 * The five tabs, opening on the மண்டபம். NavigationSuiteScaffold switches
 * between a bottom bar on phones and a NavigationRail on wider windows; the
 * rooms tab becomes list + detail side by side from 840 dp. The on-device
 * model screen opens over the மண்டபம் tab.
 */
@Composable
fun AvaiApp() {
    var tab by rememberSaveable { mutableStateOf(Tab.MANDAPAM) }
    var openRoom by rememberSaveable { mutableStateOf<Long?>(null) }
    var studioThinai by rememberSaveable { mutableStateOf<String?>(null) }
    var models by rememberSaveable { mutableStateOf(false) }
    val goToRoom: (Long) -> Unit = { id -> openRoom = id; tab = Tab.ROOMS }

    BackHandler(enabled = tab == Tab.ROOMS && openRoom != null) { openRoom = null }
    BackHandler(enabled = tab != Tab.MANDAPAM && !(tab == Tab.ROOMS && openRoom != null)) { tab = Tab.MANDAPAM }

    NavigationSuiteScaffold(
        navigationSuiteItems = {
            Tab.entries.forEach { t ->
                item(
                    selected = t == tab,
                    onClick = { tab = t },
                    icon = { Icon(t.icon, contentDescription = null) },
                    label = { Text(t.label, maxLines = 1) },
                )
            }
        },
    ) {
        Surface(Modifier.fillMaxSize().statusBarsPadding(), color = MaterialTheme.colorScheme.background) {
            when (tab) {
                Tab.MANDAPAM -> if (models) ModelsScreen(onBack = { models = false }) else MandapamScreen(
                    onOpenRoom = goToRoom,
                    onOpenStudio = { key -> studioThinai = key; tab = Tab.STUDIO },
                    onOpenCourtyard = { tab = Tab.COURTYARD },
                    onOpenModels = { models = true },
                )
                Tab.COURTYARD -> CourtyardScreen(onOpenRoom = goToRoom)
                Tab.ROOMS -> RoomsPane(openRoom, onOpen = { openRoom = it }, onClose = { openRoom = null })
                Tab.STUDIO -> StudioScreen(openThinai = studioThinai, onThinaiOpened = { studioThinai = null })
                Tab.ARCHIVE -> ArchiveScreen(onOpenRoom = goToRoom)
            }
        }
    }
}

@Composable
private fun RoomsPane(openRoom: Long?, onOpen: (Long) -> Unit, onClose: () -> Unit) {
    BoxWithConstraints(Modifier.fillMaxSize()) {
        if (maxWidth >= 840.dp) {
            Row(Modifier.fillMaxSize()) {
                RoomList(selected = openRoom, onOpen = onOpen, modifier = Modifier.width(380.dp).fillMaxHeight())
                VerticalDivider()
                if (openRoom != null) RoomScreen(openRoom, onBack = null) else EmptyState(Ta.PICK_ROOM)
            }
        } else if (openRoom != null) {
            RoomScreen(openRoom, onBack = onClose)
        } else {
            RoomList(selected = null, onOpen = onOpen)
        }
    }
}
