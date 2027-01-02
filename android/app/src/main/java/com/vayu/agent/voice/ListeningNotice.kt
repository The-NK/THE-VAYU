package com.vayu.agent.voice

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.core.app.NotificationCompat
import com.vayu.agent.MainActivity
import com.vayu.agent.ui.DisplayLocaleStore
import com.vayu.agent.ui.displayKnown

/** Listening notice with Stop. Separate from the optional overlay notice. */
object ListeningNotice {
    const val ACTION_STOP = "com.vayu.agent.STOP_LISTENING"
    private const val CHANNEL_ID = "vayu_listening_channel"
    private const val NOTIFICATION_ID = 4108

    fun show(context: Context) {
        val app = context.applicationContext
        val nm = app.getSystemService(NotificationManager::class.java) ?: return
        if (Build.VERSION.SDK_INT >= 26) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                displayKnown(DisplayLocaleStore.current, "Vayu listening") ?: "Vayu listening",
                NotificationManager.IMPORTANCE_DEFAULT
            ).apply {
                lockscreenVisibility = Notification.VISIBILITY_PRIVATE
            }
            nm.createNotificationChannel(channel)
        }
        val stopIntent = Intent(app, MainActivity::class.java).apply {
            action = ACTION_STOP
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val stopPending = PendingIntent.getActivity(
            app,
            0,
            stopIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val notice = NotificationCompat.Builder(app, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentTitle(displayKnown(DisplayLocaleStore.current, "Vayu is listening") ?: "Vayu is listening")
            .setContentText(
                displayKnown(DisplayLocaleStore.current, "Tap Stop to end listening.")
                    ?: "Tap Stop to end listening."
            )
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .addAction(0, displayKnown(DisplayLocaleStore.current, "Stop") ?: "Stop", stopPending)
            .setContentIntent(stopPending)
            .build()
        nm.notify(NOTIFICATION_ID, notice)
    }

    fun hide(context: Context) {
        val nm = context.applicationContext.getSystemService(NotificationManager::class.java) ?: return
        nm.cancel(NOTIFICATION_ID)
    }
}
