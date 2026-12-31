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
        sessionToken = token?.takeIf { it.isNotBlank() }
    }

    override fun getSessionToken(): String? = sessionToken

    override fun saveSessionId(sessionId: String?) {
        this.sessionId = sessionId?.takeIf { it.isNotBlank() }
    }

    override fun getSessionId(): String? = sessionId

    override fun clearSession() {
        sessionToken = null
        sessionId = null
    }
}
