package com.vayu.agent

import com.vayu.agent.ui.theme.VayuLightBg
import com.vayu.agent.ui.theme.VayuLightSecondary
import com.vayu.agent.ui.theme.VayuLightSurface
import com.vayu.agent.ui.theme.VayuLightText
import com.vayu.agent.ui.theme.VayuObsidian
import com.vayu.agent.ui.theme.VayuSurface
import com.vayu.agent.ui.theme.VayuTextMuted
import com.vayu.agent.ui.theme.VayuTextPrimary
import com.vayu.agent.ui.theme.VayuTextSecondary
import org.junit.Assert.assertTrue
import org.junit.Test

class ContrastTokenTest {
    @Test
    fun darkAndLightTextTokensKeepContrast() {
        assertTrue(ratio(VayuTextPrimary, VayuSurface) >= 4.5)
        assertTrue(ratio(VayuTextSecondary, VayuSurface) >= 4.5)
        assertTrue(ratio(VayuTextMuted, VayuSurface) >= 4.5)
        assertTrue(ratio(VayuTextMuted, VayuObsidian) >= 4.5)
        assertTrue(ratio(VayuLightText, VayuLightBg) >= 4.5)
        assertTrue(ratio(VayuLightSecondary, VayuLightSurface) >= 4.5)
    }

    private fun ratio(foreground: androidx.compose.ui.graphics.Color, background: androidx.compose.ui.graphics.Color): Double {
        val lighter = maxOf(luminance(foreground), luminance(background))
        val darker = minOf(luminance(foreground), luminance(background))
        return (lighter + 0.05) / (darker + 0.05)
    }

    private fun luminance(color: androidx.compose.ui.graphics.Color): Double {
        val channels = listOf(color.red, color.green, color.blue).map { channel ->
            val scaled = channel.toDouble()
            if (scaled <= 0.03928) scaled / 12.92 else Math.pow((scaled + 0.055) / 1.055, 2.4)
        }
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    }
}
