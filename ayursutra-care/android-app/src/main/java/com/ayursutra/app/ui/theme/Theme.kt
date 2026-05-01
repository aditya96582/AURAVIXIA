package com.ayursutra.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

// Golden Government Color Scheme
private val GoldenPrimary = Color(0xFFD4AF37)
private val GoldenSecondary = Color(0xFFB8860B)
private val GoldenTertiary = Color(0xFFDAA520)
private val GoldenBackground = Color(0xFFFFFDF5)
private val GoldenSurface = Color(0xFFFAF8F0)
private val GoldenOnPrimary = Color(0xFF1A1A1A)
private val GoldenOnSecondary = Color(0xFFFFFFFF)
private val GoldenOnBackground = Color(0xFF2C2C2C)
private val GoldenOnSurface = Color(0xFF2C2C2C)

private val DarkColorScheme = darkColorScheme(
    primary = GoldenPrimary,
    secondary = GoldenSecondary,
    tertiary = GoldenTertiary,
    background = Color(0xFF1A1A1A),
    surface = Color(0xFF2C2C2C),
    onPrimary = Color(0xFF1A1A1A),
    onSecondary = Color(0xFFFFFFFF),
    onTertiary = Color(0xFF1A1A1A),
    onBackground = Color(0xFFE8E8E8),
    onSurface = Color(0xFFE8E8E8)
)

private val LightColorScheme = lightColorScheme(
    primary = GoldenPrimary,
    secondary = GoldenSecondary,
    tertiary = GoldenTertiary,
    background = GoldenBackground,
    surface = GoldenSurface,
    onPrimary = GoldenOnPrimary,
    onSecondary = GoldenOnSecondary,
    onTertiary = GoldenOnPrimary,
    onBackground = GoldenOnBackground,
    onSurface = GoldenOnSurface
)

@Composable
fun AyurSutraTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    val colorScheme = when {
        darkTheme -> DarkColorScheme
        else -> LightColorScheme
    }

    MaterialTheme(
        colorScheme = colorScheme,
        typography = Typography,
        content = content
    )
}