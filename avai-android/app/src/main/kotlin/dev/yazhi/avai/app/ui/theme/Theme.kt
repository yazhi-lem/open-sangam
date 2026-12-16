package dev.yazhi.avai.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import dev.yazhi.avai.app.R

/**
 * Sunlit palm-leaf and terracotta (light) and oil-lamp night (dark).
 * These are the only colour values in the app; components read MaterialTheme.
 */
private val SunlitPalmLeaf: ColorScheme = lightColorScheme(
    primary = Color(0xFFB5442A), onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFFF6DCD2), onPrimaryContainer = Color(0xFF4A1206),
    secondary = Color(0xFF4A6741), onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFFD6E5CC), onSecondaryContainer = Color(0xFF13240E),
    tertiary = Color(0xFFC28824), onTertiary = Color(0xFF291C14),
    tertiaryContainer = Color(0xFFF5E0B5), onTertiaryContainer = Color(0xFF3D2A05),
    background = Color(0xFFF9F3E6), onBackground = Color(0xFF291C14),
    surface = Color(0xFFF9F3E6), onSurface = Color(0xFF291C14),
    surfaceVariant = Color(0xFFF2E6D0), onSurfaceVariant = Color(0xFF635143),
    surfaceContainerLowest = Color(0xFFFFFBF2), surfaceContainerLow = Color(0xFFF6EDDC),
    surfaceContainer = Color(0xFFF2E6D0), surfaceContainerHigh = Color(0xFFE8D8BC),
    surfaceContainerHighest = Color(0xFFE1CFAF),
    outline = Color(0xFF8C7866), outlineVariant = Color(0xFFD5C3A5),
    error = Color(0xFFA3261A), onError = Color(0xFFFFFFFF),
    errorContainer = Color(0xFFFADAD4), onErrorContainer = Color(0xFF410802),
)

private val OilLampNight: ColorScheme = darkColorScheme(
    primary = Color(0xFFE6B86A), onPrimary = Color(0xFF2B1C05),
    primaryContainer = Color(0xFF6B2A18), onPrimaryContainer = Color(0xFFFFDBCF),
    secondary = Color(0xFFA9C79C), onSecondary = Color(0xFF1A2E14),
    secondaryContainer = Color(0xFF334B2C), onSecondaryContainer = Color(0xFFD6E5CC),
    tertiary = Color(0xFFF0A487), onTertiary = Color(0xFF3A0E03),
    tertiaryContainer = Color(0xFF5A3A0C), onTertiaryContainer = Color(0xFFF5E0B5),
    background = Color(0xFF1B1410), onBackground = Color(0xFFEFE3D2),
    surface = Color(0xFF1B1410), onSurface = Color(0xFFEFE3D2),
    surfaceVariant = Color(0xFF30261F), onSurfaceVariant = Color(0xFFCDBBA6),
    surfaceContainerLowest = Color(0xFF140F0C), surfaceContainerLow = Color(0xFF211913),
    surfaceContainer = Color(0xFF261D17), surfaceContainerHigh = Color(0xFF30261F),
    surfaceContainerHighest = Color(0xFF3B3028),
    outline = Color(0xFF9A8775), outlineVariant = Color(0xFF4D4036),
    error = Color(0xFFFFB4A8), onError = Color(0xFF690002),
    errorContainer = Color(0xFF8C1D12), onErrorContainer = Color(0xFFFFDAD4),
)

@OptIn(ExperimentalTextApi::class)
private fun variable(res: Int, weight: Int) = Font(
    resId = res,
    weight = FontWeight(weight),
    variationSettings = FontVariation.Settings(FontVariation.weight(weight)),
)

/** Noto Serif Tamil: headings and verse lines. */
val SerifTamil = FontFamily(
    variable(R.font.noto_serif_tamil, 400),
    variable(R.font.noto_serif_tamil, 500),
    variable(R.font.noto_serif_tamil, 600),
    variable(R.font.noto_serif_tamil, 700),
)

/** Noto Sans Tamil: conversation, buttons and explanation. */
val SansTamil = FontFamily(
    variable(R.font.noto_sans_tamil, 400),
    variable(R.font.noto_sans_tamil, 500),
    variable(R.font.noto_sans_tamil, 600),
)

/**
 * Tamil needs a tall line and no tracking: letter-spacing splits grapheme
 * clusters, so every style sets it to zero (Material's defaults do not).
 */
private fun style(family: FontFamily, size: Int, line: Int, weight: Int) = TextStyle(
    fontFamily = family,
    fontSize = size.sp,
    lineHeight = line.sp,
    fontWeight = FontWeight(weight),
    letterSpacing = 0.sp,
)

private val TamilTypography = Typography(
    displaySmall = style(SerifTamil, 32, 48, 600),
    headlineLarge = style(SerifTamil, 28, 42, 600),
    headlineMedium = style(SerifTamil, 24, 36, 600),
    headlineSmall = style(SerifTamil, 21, 32, 600),
    titleLarge = style(SerifTamil, 19, 30, 600),
    titleMedium = style(SansTamil, 16, 26, 600),
    titleSmall = style(SansTamil, 14, 22, 600),
    bodyLarge = style(SansTamil, 16, 27, 400),
    bodyMedium = style(SansTamil, 14, 24, 400),
    bodySmall = style(SansTamil, 12, 20, 400),
    labelLarge = style(SansTamil, 14, 20, 500),
    labelMedium = style(SansTamil, 12, 18, 500),
    labelSmall = style(SansTamil, 11, 16, 500),
)

/** Verse lines: serif, airy. */
val VerseStyle = style(SerifTamil, 17, 30, 400)

@Composable
fun AvaiTheme(dark: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = if (dark) OilLampNight else SunlitPalmLeaf,
        typography = TamilTypography,
        content = content,
    )
}
