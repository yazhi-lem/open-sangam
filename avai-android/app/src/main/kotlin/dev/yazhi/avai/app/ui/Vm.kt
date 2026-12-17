package dev.yazhi.avai.app.ui

import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import dev.yazhi.avai.app.AppContainer
import dev.yazhi.avai.app.AvaiApplication

/** A ViewModel built from the app container. [key] separates instances (e.g. one per room). */
@Composable
inline fun <reified VM : ViewModel> avaiViewModel(key: String? = null, crossinline make: (AppContainer) -> VM): VM {
    val container = (LocalContext.current.applicationContext as AvaiApplication).container
    return viewModel(key = key, factory = viewModelFactory { initializer { make(container) } })
}
