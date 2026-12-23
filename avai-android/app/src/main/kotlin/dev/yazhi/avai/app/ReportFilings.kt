package dev.yazhi.avai.app

import android.util.Log
import dev.yazhi.avai.core.report.ContentReport
import dev.yazhi.avai.core.report.Filed
import dev.yazhi.avai.core.report.ReportDesk
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

/** Where one report link stands. */
sealed interface Filing {
    data object Sending : Filing
    data class Done(val filed: Filed) : Filing
    data object Failed : Filing
}

/**
 * The state of every report link, kept in the app container rather than in a
 * composable, so rotating, navigating or scrolling an item away and back shows
 * the filing where it really is. Keyed by [keyOf] the flagged text and where it
 * was shown; nothing here leaves the phone.
 */
class ReportFilings(private val desk: ReportDesk, private val scope: CoroutineScope) {
    private val _states = MutableStateFlow<Map<String, Filing>>(emptyMap())
    val states: StateFlow<Map<String, Filing>> = _states

    /** Files [report] once per [key]; a second tap while one is in flight does nothing. */
    fun file(key: String, report: ContentReport) {
        var started = false
        _states.update { m ->
            if (m[key] == Filing.Sending) m else { started = true; m + (key to Filing.Sending) }
        }
        if (!started) return
        scope.launch {
            val result = try {
                Filing.Done(desk.file(report))
            } catch (e: CancellationException) {
                _states.update { it - key }
                throw e
            } catch (e: Exception) {
                Log.w("Avai", "report could not be filed", e)
                Filing.Failed
            }
            _states.update { it + (key to result) }
            if (result == Filing.Failed) {
                // Offer the link again after the reader has seen the message.
                delay(FAILED_SHOWN_MS)
                _states.update { if (it[key] == Filing.Failed) it - key else it }
            }
        }
    }

    companion object {
        const val FAILED_SHOWN_MS = 4_000L

        fun keyOf(surface: String, content: String) = "$surface:${content.hashCode()}:${content.length}"
    }
}
