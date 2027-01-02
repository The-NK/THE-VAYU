package com.vayu.agent.data

/** Durable non-pairing secrets for reconnect. Implementations must not store the pairing code. */
interface SessionVault {
    fun saveEngineLink(link: String?)
    fun getEngineLink(): String?
    fun saveSessionToken(token: String?)
    fun getSessionToken(): String?
    fun saveSessionId(sessionId: String?)
    fun getSessionId(): String?
    fun clearSession()
}

class MemorySessionVault : SessionVault {
    private var engineLink: String? = null
    private var sessionToken: String? = null
    private var sessionId: String? = null

    override fun saveEngineLink(link: String?) {
        engineLink = link
    }

    override fun getEngineLink(): String? = engineLink

    override fun saveSessionToken(token: String?) {
        val usable = SecureStoragePolicy.usableSessionToken(token)
        if (usable == null && !token.isNullOrEmpty()) {
            clearSession()
            return
        }
        sessionToken = usable
    }

    override fun getSessionToken(): String? {
        val usable = SecureStoragePolicy.usableSessionToken(sessionToken)
        if (usable == null && sessionToken != null) clearSession()
        return usable
    }

    override fun saveSessionId(sessionId: String?) {
        this.sessionId = sessionId?.takeIf { it.isNotBlank() }
    }

    override fun getSessionId(): String? = sessionId

    override fun clearSession() {
        sessionToken = null
        sessionId = null
    }
}
