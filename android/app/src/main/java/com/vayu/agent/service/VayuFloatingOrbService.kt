package com.vayu.agent.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.PixelFormat
import android.os.Build
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.WindowManager
import android.widget.ImageButton
import androidx.core.app.NotificationCompat
import com.vayu.agent.MainActivity

/**
 * Optional floating assistant orb service.
 *
 * Security & privacy invariants (R10.01–R10.08, AT-046..AT-049):
 * - Starts only after explicit user opt-in AND Settings.canDrawOverlays(context).
 * - Immediately stops itself and removes its window if overlay permission is revoked.
 * - Uses VISIBILITY_PRIVATE on its persistent notification so sensitive content stays off lock screens.
 * - Provides a persistent Stop/Hide action so the user can always dismiss it cleanly.
 */
class VayuFloatingOrbService : Service() {

    private var windowManager: WindowManager? = null
    private var orbView: ImageButton? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            removeOverlay()
            stopSelf()
            return START_NOT_STICKY
        }
        if (!Settings.canDrawOverlays(this)) {
            removeOverlay()
            stopSelf()
            return START_NOT_STICKY
        }
        val notification = buildPrivateNotification()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
        attachOverlayIfMissing()
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        removeOverlay()
        super.onDestroy()
    }

    private fun attachOverlayIfMissing() {
        if (orbView != null || !Settings.canDrawOverlays(this)) return
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        val params = WindowManager.LayoutParams(
            144,
            144,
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
            x = 32
            y = 180
        }
        val button = ImageButton(this).apply {
            contentDescription = "Open Vayu assistant"
            setImageResource(android.R.drawable.ic_btn_speak_now)
            setOnClickListener {
                val launch = Intent(this@VayuFloatingOrbService, MainActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                }
                startActivity(launch)
            }
        }
        runCatching {
            windowManager?.addView(button, params)
            orbView = button
        }.onFailure {
            stopSelf()
        }
    }

    private fun removeOverlay() {
        orbView?.let { view ->
            runCatching { windowManager?.removeView(view) }
        }
        orbView = null
    }

    private fun buildPrivateNotification(): Notification {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(NotificationManager::class.java)
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Vayu floating assistant",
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
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentTitle("Vayu assistant ready")
            .setContentText("Tap Stop to hide the floating orb.")
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
            .setOngoing(true)
            .addAction(0, "Stop", stopPending)
            .build()
    }

    companion object {
        const val ACTION_STOP = "com.vayu.agent.action.STOP_ORB"
        private const val CHANNEL_ID = "vayu_orb_channel"
        private const val NOTIFICATION_ID = 4102
    }
}
