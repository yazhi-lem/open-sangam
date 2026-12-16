package dev.yazhi.avai.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import dev.yazhi.avai.app.ui.AvaiApp
import dev.yazhi.avai.app.ui.theme.AvaiTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        setContent { AvaiTheme { AvaiApp() } }
    }
}
