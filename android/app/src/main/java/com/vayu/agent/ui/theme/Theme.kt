package com.vayu.agent.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable

private val VayuDarkScheme = darkColorScheme(
    primary = VayuMistAccent,
    secondary = VayuTealSafe,
    tertiary = VayuConfirmAmber,
    error = VayuBlockCrimson,
    background = VayuObsidian,
    surface = VayuSurface,
    surfaceVariant = VayuSurfaceElevated,
    outline = VayuBorder,
    onBackground = VayuTextPrimary,
    onSurface = VayuTextPrimary,
    onSurfaceVariant = VayuTextSecondary
)

private val VayuLightScheme = lightColorScheme(
    primary = VayuLightAccent,
    secondary = VayuTealSafe,
    tertiary = VayuConfirmAmber,
    error = VayuBlockCrimson,
    background = VayuLightBg,
    surface = VayuLightSurface,
    outline = VayuLightBorder,
    onBackground = VayuLightText,
    onSurface = VayuLightText,
    onSurfaceVariant = VayuLightSecondary
)

@Composable
fun VayuTheme(
    darkTheme: Boolean = true,
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) VayuDarkScheme else VayuLightScheme,
        typography = VayuTypography,
        content = content
    )
}
