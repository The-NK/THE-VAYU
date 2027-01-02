package com.vayu.agent.data

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

/**
 * Hardware-backed EncryptedSharedPreferences storage for local non-credential
 * preferences and a reconnectable session. Never stores the pairing key,
 * one-time code, passwords, or payment tokens.
 */
class EncryptedMemoryStore(context: Context) : SessionVault {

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

    override fun saveSessionId(sessionId: String?) {
        write(SecureStoragePolicy.SESSION_ID, sessionId)
    }

    override fun getSessionId(): String? =
        prefs.getString(SecureStoragePolicy.SESSION_ID, null)?.takeIf { it.isNotBlank() }

    override fun saveEngineLink(link: String?) {
        write(SecureStoragePolicy.ENGINE_LINK, link)
    }

    override fun getEngineLink(): String? = prefs.getString(SecureStoragePolicy.ENGINE_LINK, null)

    override fun saveSessionToken(token: String?) {
        val usable = SecureStoragePolicy.usableSessionToken(token)
        if (usable == null && !token.isNullOrEmpty()) {
            clearSession()
            return
        }
        write(SecureStoragePolicy.SESSION_TOKEN, usable)
    }

    override fun getSessionToken(): String? {
        val raw = prefs.getString(SecureStoragePolicy.SESSION_TOKEN, null)
        val usable = SecureStoragePolicy.usableSessionToken(raw)
        if (usable == null && raw != null) clearSession()
        return usable
    }

    override fun clearSession() {
        prefs.edit()
            .remove(SecureStoragePolicy.SESSION_TOKEN)
            .remove(SecureStoragePolicy.SESSION_ID)
            .commit()
    }

    fun clearAll() {
        prefs.edit().clear().commit()
    }

    private fun write(key: String, value: String?) {
        require(SecureStoragePolicy.mayPersist(key)) { "Refusing to persist $key" }
        require(!SecureStoragePolicy.isForbiddenSecret(key)) { "Refusing to persist a pairing secret" }
        val editor = prefs.edit()
        if (value.isNullOrBlank()) editor.remove(key) else editor.putString(key, value)
        editor.commit()
    }
}
