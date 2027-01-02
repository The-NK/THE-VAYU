package com.vayu.agent.service

import android.app.AppOpsManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.content.res.Configuration
import android.graphics.PixelFormat
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.ViewConfiguration
import android.view.WindowInsets
import android.view.WindowManager
import android.widget.ImageButton
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import com.vayu.agent.MainActivity
import com.vayu.agent.domain.safety.OverlayForegroundTracker
import com.vayu.agent.domain.safety.OverlayLayoutPolicy
import com.vayu.agent.domain.safety.OverlayLifecyclePolicy
import com.vayu.agent.domain.safety.OverlayPermissionPolicy
import com.vayu.agent.ui.DisplayLocaleStore
import com.vayu.agent.ui.displayKnown

/**
 * Optional floating assistant orb service.
 *
 * Security & privacy invariants (R10.01–R10.08, R139.03–R139.04, AT-046..AT-049):
 * - Starts only after explicit user opt-in AND Settings.canDrawOverlays(context).
 * - Immediately stops itself and removes its window if overlay permission is revoked.
 * - Hides the orb while a protected app or permission prompt is in the foreground.
 * - Uses VISIBILITY_PRIVATE on its persistent notification so sensitive content stays off lock screens.
 * - Provides persistent Hide and Stop actions. Hide removes the window and
 *   keeps the service; Stop ends the service.
 */
class VayuFloatingOrbService : Service() {

    private var windowManager: WindowManager? = null
    private var orbView: ImageButton? = null
    private var overlayParams: WindowManager.LayoutParams? = null
    private var placement: OverlayLayoutPolicy.Placement? = null
    private var userHidden = false
    private val main = Handler(Looper.getMainLooper())
    private var overlayWatch: AppOpsManager.OnOpChangedListener? = null
    private val permissionPoll = object : Runnable {
        override fun run() {
            when (currentPresence()) {
                OverlayLifecyclePolicy.Presence.STOPPED -> {
                    stopBecauseRevoked()
                    return
                }
                OverlayLifecyclePolicy.Presence.HIDDEN_PROTECTED,
                OverlayLifecyclePolicy.Presence.HIDDEN_USER -> hideOverlayKeepService()
                OverlayLifecyclePolicy.Presence.SHOWING -> {
                    attachOverlayIfMissing()
                    reclampOverlay()
                }
            }
            if (OverlayLifecyclePolicy.keepsService(currentPresence())) {
                main.postDelayed(this, POLL_MS)
            }
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        watchOverlayPermission()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                stopBecauseRevoked()
                return START_NOT_STICKY
            }
            ACTION_HIDE -> userHidden = true
            ACTION_SHOW, null -> userHidden = false
        }
        if (!OverlayPermissionPolicy.overlayMayStay(Settings.canDrawOverlays(this))) {
            stopBecauseRevoked()
            return START_NOT_STICKY
        }
        promoteToForeground()
        when (currentPresence()) {
            OverlayLifecyclePolicy.Presence.STOPPED -> {
                stopBecauseRevoked()
                return START_NOT_STICKY
            }
            OverlayLifecyclePolicy.Presence.HIDDEN_PROTECTED,
            OverlayLifecyclePolicy.Presence.HIDDEN_USER -> hideOverlayKeepService()
            OverlayLifecyclePolicy.Presence.SHOWING -> attachOverlayIfMissing()
        }
        if (currentPresence() == OverlayLifecyclePolicy.Presence.SHOWING && orbView == null) {
            stopBecauseRevoked()
            return START_NOT_STICKY
        }
        main.removeCallbacks(permissionPoll)
        main.postDelayed(permissionPoll, POLL_MS)
        return START_NOT_STICKY
    }

    private fun promoteToForeground() {
        val notification = buildPrivateNotification()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
    }

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        reclampOverlay()
    }

    override fun onDestroy() {
        main.removeCallbacks(permissionPoll)
        overlayWatch?.let { listener ->
            runCatching { getSystemService(AppOpsManager::class.java).stopWatchingMode(listener) }
        }
        overlayWatch = null
        removeOverlay()
        super.onDestroy()
    }

    private fun currentPresence() = OverlayLifecyclePolicy.presence(
        canDrawOverlays = Settings.canDrawOverlays(this),
        foregroundPackage = OverlayForegroundTracker.packageName,
        userRequestedHide = userHidden
    )

    private fun watchOverlayPermission() {
        if (overlayWatch != null) return
        val listener = AppOpsManager.OnOpChangedListener { op, packageName ->
            if (packageName != null && packageName != this.packageName) return@OnOpChangedListener
            if (op != null && op != AppOpsManager.OPSTR_SYSTEM_ALERT_WINDOW) return@OnOpChangedListener
            main.post {
                if (!OverlayPermissionPolicy.overlayMayStay(Settings.canDrawOverlays(this))) {
                    stopBecauseRevoked()
                }
            }
        }
        overlayWatch = listener
        runCatching {
            getSystemService(AppOpsManager::class.java)
                .startWatchingMode(AppOpsManager.OPSTR_SYSTEM_ALERT_WINDOW, packageName, listener)
        }
    }

    private fun stopBecauseRevoked() {
        main.removeCallbacks(permissionPoll)
        removeOverlay()
        stopSelf()
    }

    private fun hideOverlayKeepService() {
        removeOverlay()
    }

    private fun attachOverlayIfMissing() {
        if (orbView != null || currentPresence() != OverlayLifecyclePolicy.Presence.SHOWING) return
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        val next = currentPlacement()
        placement = next
        val params = WindowManager.LayoutParams(
            next.sizePx,
            next.sizePx,
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            } else {
                @Suppress("DEPRECATION")
                WindowManager.LayoutParams.TYPE_PHONE
            },
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.BOTTOM or Gravity.END
            x = next.xFromEnd
            y = next.yFromBottom
        }
        overlayParams = params
        val slop = ViewConfiguration.get(this).scaledTouchSlop
        val button = ImageButton(this).apply {
            contentDescription = displayKnown(DisplayLocaleStore.current, "Open Vayu assistant")
                ?: "Open Vayu assistant"
            setImageResource(android.R.drawable.ic_btn_speak_now)
            var downX = 0f
            var downY = 0f
            var start = next
            var dragged = false
            setOnTouchListener { _, event ->
                when (event.actionMasked) {
                    MotionEvent.ACTION_DOWN -> {
                        downX = event.rawX
                        downY = event.rawY
                        start = placement ?: next
                        dragged = false
                        true
                    }
                    MotionEvent.ACTION_MOVE -> {
                        val dx = event.rawX - downX
                        val dy = event.rawY - downY
                        if (!dragged && (dx * dx + dy * dy) < slop * slop) return@setOnTouchListener true
                        dragged = true
                        applyPlacement(
                            OverlayLayoutPolicy.drag(
                                start = start,
                                dxPx = dx,
                                dyPx = dy,
                                screenWidth = screenSize().first,
                                screenHeight = screenSize().second,
                                insets = currentInsets(),
                                imeBottom = currentImeBottom()
                            )
                        )
                        true
                    }
                    MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                        if (!dragged && event.actionMasked == MotionEvent.ACTION_UP) {
                            val launch = Intent(this@VayuFloatingOrbService, MainActivity::class.java).apply {
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                            }
                            startActivity(launch)
                        }
                        true
                    }
                    else -> false
                }
            }
        }
        runCatching {
            windowManager?.addView(button, params)
            orbView = button
        }.onFailure {
            stopSelf()
        }
    }

    private fun reclampOverlay() {
        val current = placement ?: return
        if (orbView == null) return
        applyPlacement(
            OverlayLayoutPolicy.clamp(
                screenWidth = screenSize().first,
                screenHeight = screenSize().second,
                sizePx = current.sizePx,
                insets = currentInsets(),
                imeBottom = currentImeBottom(),
                xFromEnd = current.xFromEnd,
                yFromBottom = current.yFromBottom
            )
        )
    }

    private fun applyPlacement(next: OverlayLayoutPolicy.Placement) {
        placement = next
        val params = overlayParams ?: return
        val view = orbView ?: return
        params.width = next.sizePx
        params.height = next.sizePx
        params.x = next.xFromEnd
        params.y = next.yFromBottom
        runCatching { windowManager?.updateViewLayout(view, params) }
    }

    private fun currentPlacement(): OverlayLayoutPolicy.Placement {
        val existing = placement
        val size = OverlayLayoutPolicy.sizePx(resources.displayMetrics.density)
        val (width, height) = screenSize()
        return if (existing == null) {
            OverlayLayoutPolicy.defaultPlacement(width, height, resources.displayMetrics.density, currentInsets(), currentImeBottom())
        } else {
            OverlayLayoutPolicy.clamp(
                screenWidth = width,
                screenHeight = height,
                sizePx = size,
                insets = currentInsets(),
                imeBottom = currentImeBottom(),
                xFromEnd = existing.xFromEnd,
                yFromBottom = existing.yFromBottom
            )
        }
    }

    private fun screenSize(): Pair<Int, Int> {
        val manager = windowManager ?: getSystemService(WINDOW_SERVICE) as WindowManager
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val bounds = manager.currentWindowMetrics.bounds
            bounds.width() to bounds.height()
        } else {
            val metrics = resources.displayMetrics
            metrics.widthPixels to metrics.heightPixels
        }
    }

    private fun currentInsets(): OverlayLayoutPolicy.Insets {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val manager = windowManager ?: getSystemService(WINDOW_SERVICE) as WindowManager
            val bars = manager.currentWindowMetrics.windowInsets.getInsetsIgnoringVisibility(
                WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout()
            )
            return OverlayLayoutPolicy.Insets(bars.left, bars.top, bars.right, bars.bottom)
        }
        return OverlayLayoutPolicy.Insets()
    }

    private fun currentImeBottom(): Int {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val manager = windowManager ?: getSystemService(WINDOW_SERVICE) as WindowManager
            return manager.currentWindowMetrics.windowInsets.getInsets(WindowInsets.Type.ime()).bottom
        }
        return 0
    }

    private fun removeOverlay() {
        orbView?.let { view ->
            runCatching { windowManager?.removeView(view) }
        }
        orbView = null
        overlayParams = null
    }

    private fun buildPrivateNotification(): Notification {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(NotificationManager::class.java)
            val channel = NotificationChannel(
                CHANNEL_ID,
                displayKnown(DisplayLocaleStore.current, "Vayu floating assistant")
                    ?: "Vayu floating assistant",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                lockscreenVisibility = Notification.VISIBILITY_PRIVATE
            }
            nm.createNotificationChannel(channel)
        }
        val stopIntent = Intent(this, VayuFloatingOrbService::class.java).apply { action = ACTION_STOP }
        val stopPending = PendingIntent.getService(
            this,
            0,
            stopIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val hideOrShowAction = if (userHidden) ACTION_SHOW else ACTION_HIDE
        val hideOrShowIntent = Intent(this, VayuFloatingOrbService::class.java).apply { action = hideOrShowAction }
        val hideOrShowPending = PendingIntent.getService(
            this,
            1,
            hideOrShowIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentTitle(displayKnown(DisplayLocaleStore.current, "Vayu assistant ready") ?: "Vayu assistant ready")
            .setContentText(
                displayKnown(
                    DisplayLocaleStore.current,
                    if (userHidden) "Orb hidden. Tap Show to restore it, or Stop to end the service."
                    else "Tap Hide to remove the orb, or Stop to end the service."
                )
            )
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
            .setOngoing(true)
            .addAction(0, displayKnown(DisplayLocaleStore.current, if (userHidden) "Show" else "Hide"), hideOrShowPending)
            .addAction(0, displayKnown(DisplayLocaleStore.current, "Stop"), stopPending)
            .build()
    }

    companion object {
        const val ACTION_STOP = "com.vayu.agent.action.STOP_ORB"
        const val ACTION_HIDE = "com.vayu.agent.action.HIDE_ORB"
        const val ACTION_SHOW = "com.vayu.agent.action.SHOW_ORB"
        private const val CHANNEL_ID = "vayu_orb_channel"
        private const val NOTIFICATION_ID = 4102
        private const val POLL_MS = 1000L

        fun startIfAllowed(context: Context) {
            send(context, ACTION_SHOW)
        }

        fun hideFromApp(context: Context) {
            send(context, ACTION_HIDE)
        }

        fun stopFromApp(context: Context) {
            context.stopService(Intent(context, VayuFloatingOrbService::class.java))
        }

        private fun send(context: Context, action: String) {
            if (!OverlayPermissionPolicy.overlayMayStay(Settings.canDrawOverlays(context))) return
            val intent = Intent(context, VayuFloatingOrbService::class.java).apply { this.action = action }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                ContextCompat.startForegroundService(context, intent)
            } else {
                context.startService(intent)
            }
        }

        fun stopIfRevoked(context: Context) {
            if (OverlayPermissionPolicy.overlayMayStay(Settings.canDrawOverlays(context))) return
            stopFromApp(context)
        }
    }
}
