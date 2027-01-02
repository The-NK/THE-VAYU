package com.vayu.agent

import com.vayu.agent.domain.safety.OverlayLayoutPolicy
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class OverlayLayoutPolicyTest {
    private val insets = OverlayLayoutPolicy.Insets(left = 20, top = 40, right = 20, bottom = 48)

    @Test
    fun defaultPlacementStaysInsideInsets() {
        val placed = OverlayLayoutPolicy.defaultPlacement(
            screenWidth = 1080,
            screenHeight = 1920,
            density = 3f,
            insets = insets
        )
        assertEquals(168, placed.sizePx)
        assertTrue(placed.xFromEnd >= insets.right)
        assertTrue(placed.yFromBottom >= insets.bottom)
        assertTrue(placed.xFromEnd + placed.sizePx <= 1080 - insets.left)
        assertTrue(placed.yFromBottom + placed.sizePx <= 1920 - insets.top)
    }

    @Test
    fun clampPullsAnOffscreenOrbBackIntoTheWorkArea() {
        val clamped = OverlayLayoutPolicy.clamp(
            screenWidth = 800,
            screenHeight = 400,
            sizePx = 56,
            insets = insets,
            xFromEnd = 5000,
            yFromBottom = -20
        )
        assertEquals(800 - insets.left - 56, clamped.xFromEnd)
        assertEquals(insets.bottom, clamped.yFromBottom)
    }

    @Test
    fun keyboardInsetRaisesTheOrbAboveTheIme() {
        val placed = OverlayLayoutPolicy.clamp(
            screenWidth = 1080,
            screenHeight = 1920,
            sizePx = 168,
            insets = insets,
            imeBottom = 720,
            xFromEnd = 24,
            yFromBottom = 24
        )
        assertEquals(720, placed.yFromBottom)
    }

    @Test
    fun dragMovesThenClampsToTheVisibleArea() {
        val start = OverlayLayoutPolicy.Placement(xFromEnd = 40, yFromBottom = 80, sizePx = 56)
        val moved = OverlayLayoutPolicy.drag(
            start = start,
            dxPx = -200f,
            dyPx = -100f,
            screenWidth = 1080,
            screenHeight = 1920,
            insets = insets
        )
        assertEquals(240, moved.xFromEnd)
        assertEquals(180, moved.yFromBottom)

        val flung = OverlayLayoutPolicy.drag(
            start = start,
            dxPx = 4000f,
            dyPx = 4000f,
            screenWidth = 1080,
            screenHeight = 1920,
            insets = insets
        )
        assertEquals(insets.right, flung.xFromEnd)
        assertEquals(insets.bottom, flung.yFromBottom)
    }
}
