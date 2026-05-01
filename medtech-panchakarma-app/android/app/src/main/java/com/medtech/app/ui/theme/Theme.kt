package com.medtech.app.ui.theme

import android.app.Activity
import android.os.Build
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat

// Golden Government Theme Colors
val PrimaryGold = Color(0xFFFFD700)
val PrimaryDarkGold = Color(0xFFB8860B)
val SecondaryBlue = Color(0xFF1E3A8A)
val SecondaryLightBlue = Color(0xFF3B82F6)

val BackgroundLight = Color(0xFFFFFEF7)
val BackgroundDark = Color(0xFF1A1A1A)
val SurfaceLight = Color(0xFFFFFFFF)
val SurfaceDark = Color(0xFF2D2D2D)

val TextPrimary = Color(0xFF1F2937)
val TextSecondary = Color(0xFF6B7280)
val TextOnPrimary = Color(0xFFFFFFFF)

val SuccessGreen = Color(0xFF10B981)
val WarningOrange = Color(0xFFF59E0B)
val ErrorRed = Color(0xFFEF4444)

// Vitals Colors
val HeartRateRed = Color(0xFFDC2626)
val SpO2Blue = Color(0xFF2563EB)
val ECGGreen = Color(0xFF059669)

// Therapy Colors
val LightTherapyYellow = Color(0xFFFBBF24)
val SoundTherapyPurple = Color(0xFF8B5CF6)
val ARVRTherapyCyan = Color(0xFF06B6D4)

private val DarkColorScheme = darkColorScheme(
    primary = PrimaryGold,
    secondary = SecondaryLightBlue,
    tertiary = SoundTherapyPurple,
    background = BackgroundDark,
    surface = SurfaceDark,
    onPrimary = TextPrimary,
    onSecondary = TextOnPrimary,
    onTertiary = TextOnPrimary,
    onBackground = Color.White,
    onSurface = Color.White,
    error = ErrorRed,
    onError = TextOnPrimary
)

private val LightColorScheme = lightColorScheme(
    primary = PrimaryGold,
    secondary = SecondaryBlue,
    tertiary = SoundTherapyPurple,
    background = BackgroundLight,
    surface = SurfaceLight,
    onPrimary = TextPrimary,
    onSecondary = TextOnPrimary,
    onTertiary = TextOnPrimary,
    onBackground = TextPrimary,
    onSurface = TextPrimary,
    error = ErrorRed,
    onError = TextOnPrimary
)

@Composable
fun AyurSutraTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    dynamicColor: Boolean = false, // Disabled for consistent branding
    content: @Composable () -> Unit
) {
    val colorScheme = when {
        dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S -> {
            val context = LocalContext.current
            if (darkTheme) dynamicDarkColorScheme(context) else dynamicLightColorScheme(context)
        }
        darkTheme -> DarkColorScheme
        else -> LightColorScheme
    }
    
    val view = LocalView.current
    if (!view.isInEditMode) {
        SideEffect {
            val window = (view.context as Activity).window
            window.statusBarColor = colorScheme.primary.toArgb()
            WindowCompat.getInsetsController(window, view).isAppearanceLightStatusBars = !darkTheme
        }
    }

    MaterialTheme(
        colorScheme = colorScheme,
        typography = Typography,
        content = content
    )
}