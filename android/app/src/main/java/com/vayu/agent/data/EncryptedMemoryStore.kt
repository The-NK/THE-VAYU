package com.vayu.agent.data

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

/**
 * Hardware-backed EncryptedSharedPreferences storage for local non-credential
 * preferences and session identifiers. Never stores passwords or payment tokens.
 */
class EncryptedMemoryStore(context: Context) {

    private val masterKey = MasterKey.Builder(context.applicationContext)
        .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
        .build()

    private val prefs = EncryptedSharedPreferences.create(
        context.applicationContext,
        "vayu_secure_local_store",
        masterKey,
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )

    fun saveSessionId(sessionId: String) {
        prefs.edit().putString("active_session_id", sessionId).apply()
    }

    fun getSessionId(): String =
        prefs.getString("active_session_id", "primary_session") ?: "primary_session"

    fun saveEngineLink(link: String?) {
        prefs.edit().putString("engine_link", link).apply()
    }

    fun getEngineLink(): String? = prefs.getString("engine_link", null)

    fun clearAll() {
        prefs.edit().clear().apply()
    }
}
