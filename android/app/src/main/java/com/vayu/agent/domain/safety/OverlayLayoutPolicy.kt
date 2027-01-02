package com.vayu.agent.domain.safety

/**
 * Places the floating orb inside the visible work area. Coordinates use
 * [android.view.Gravity.BOTTOM] | [android.view.Gravity.END] offsets so a
 * drag, rotation, inset change, or keyboard can reclamp without a device.
 */
object OverlayLayoutPolicy {
    const val SIZE_DP = 56
    const val MARGIN_DP = 16

    data class Insets(
        val left: Int = 0,
        val top: Int = 0,
        val right: Int = 0,
        val bottom: Int = 0
    )

    data class Placement(
        val xFromEnd: Int,
        val yFromBottom: Int,
        val sizePx: Int
    )

    fun sizePx(density: Float): Int =
        (SIZE_DP * density.coerceAtLeast(0.5f)).toInt().coerceAtLeast(48)

    fun marginPx(density: Float): Int =
        (MARGIN_DP * density.coerceAtLeast(0.5f)).toInt().coerceAtLeast(8)

    fun defaultPlacement(
        screenWidth: Int,
        screenHeight: Int,
        density: Float,
        insets: Insets = Insets(),
        imeBottom: Int = 0
    ): Placement {
        val size = sizePx(density)
        val margin = marginPx(density)
        return clamp(
            screenWidth = screenWidth,
            screenHeight = screenHeight,
            sizePx = size,
            insets = insets,
            imeBottom = imeBottom,
            xFromEnd = insets.right + margin,
            yFromBottom = maxOf(insets.bottom, imeBottom) + margin
        )
    }

    fun clamp(
        screenWidth: Int,
        screenHeight: Int,
        sizePx: Int,
        insets: Insets = Insets(),
        imeBottom: Int = 0,
        xFromEnd: Int,
        yFromBottom: Int
    ): Placement {
        val width = screenWidth.coerceAtLeast(1)
        val height = screenHeight.coerceAtLeast(1)
        val size = sizePx.coerceIn(1, minOf(width, height))
        val minX = insets.right.coerceAtLeast(0)
        val maxX = (width - insets.left - size).coerceAtLeast(minX)
        val minY = maxOf(insets.bottom, imeBottom).coerceAtLeast(0)
        val maxY = (height - insets.top - size).coerceAtLeast(minY)
        return Placement(
            xFromEnd = xFromEnd.coerceIn(minX, maxX),
            yFromBottom = yFromBottom.coerceIn(minY, maxY),
            sizePx = size
        )
    }

    fun drag(
        start: Placement,
        dxPx: Float,
        dyPx: Float,
        screenWidth: Int,
        screenHeight: Int,
        insets: Insets = Insets(),
        imeBottom: Int = 0
    ): Placement = clamp(
        screenWidth = screenWidth,
        screenHeight = screenHeight,
        sizePx = start.sizePx,
        insets = insets,
        imeBottom = imeBottom,
        xFromEnd = start.xFromEnd - dxPx.toInt(),
        yFromBottom = start.yFromBottom - dyPx.toInt()
    )
}
