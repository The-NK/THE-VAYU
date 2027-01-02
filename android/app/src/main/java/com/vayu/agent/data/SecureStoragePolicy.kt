package com.vayu.agent.data

/**
 * Keys that EncryptedSharedPreferences may persist. Pairing codes and
 * pairing keys are one-time secrets and must never be written.
 */
object SecureStoragePolicy {
    const val ENGINE_LINK = "engine_link"
    const val SESSION_TOKEN = "session_token"
    const val SESSION_ID = "active_session_id"

    val persistableKeys = setOf(ENGINE_LINK, SESSION_TOKEN, SESSION_ID)

    fun mayPersist(key: String): Boolean = key in persistableKeys

    /** Same token rules restore uses: no empty, whitespace, or overlong values. */
    fun usableSessionToken(raw: String?): String? {
        val token = raw ?: return null
        if (token.isEmpty() || token.length > 256 || token.any { it.isWhitespace() }) return null
        return token
    }

    fun isForbiddenSecret(key: String): Boolean {
        val normalized = key.trim().lowercase()
        return normalized.contains("pair") && normalized.contains("key") ||
            normalized.contains("pairing_code") ||
            normalized.contains("one_time") ||
            normalized == "code" ||
            normalized == "secret" ||
            normalized == "password"
    }
}
