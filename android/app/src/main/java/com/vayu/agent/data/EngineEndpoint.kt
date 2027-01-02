package com.vayu.agent.data

import java.net.URI
import java.net.URLDecoder
import java.security.KeyStore
import java.security.MessageDigest
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import java.util.Base64
import javax.net.ssl.TrustManagerFactory
import javax.net.ssl.X509TrustManager

/** The engine a pairing link points to. It holds no secret; the one-time code is typed separately. */
class EngineEndpoint internal constructor(
    val host: String,
    val port: Int,
    val accountId: String,
    val link: String,
    internal val caSha256: ByteArray
) {
    val address = "$host:$port"
    val url = "https://$address"

    companion object {
        /** Returns null unless the link names one private address and carries a full fingerprint. */
        fun parse(text: String): EngineEndpoint? = runCatching {
            val link = text.trim()
            require(link.length <= 512)
            val uri = URI(link)
            require(uri.scheme == "vayu" && uri.rawAuthority == "pair")
            val fields = uri.rawQuery.split("&").map { it.split("=", limit = 2) }
            require(fields.map { it[0] }.toSet().size == fields.size)
            val query = fields.associate { (name, value) -> name to URLDecoder.decode(value, "UTF-8") }
            require(query.keys == setOf("engine", "ca", "account"))
            val (host, port) = query.getValue("engine").split(":").also { require(it.size == 2) }
            require(isPrivate(host) && port.toInt() in 1..65535)
            val pin = Base64.getUrlDecoder().decode(query.getValue("ca"))
            require(pin.size == 32)
            val account = query.getValue("account")
            require(account.isNotBlank() && account.length <= 64 && account.none(Char::isISOControl))
            EngineEndpoint(host, port.toInt(), account, link, pin)
        }.getOrNull()

        private fun isPrivate(host: String): Boolean {
            val parts = host.split(".").map { part ->
                part.toIntOrNull()?.takeIf { it in 0..255 && it.toString() == part } ?: return false
            }
            if (parts.size != 4) return false
            val (a, b) = parts
            return a == 10 || (a == 172 && b in 16..31) || (a == 192 && b == 168) || (a == 100 && b in 64..127)
        }
    }
}

/**
 * Trusts only the private CA whose SHA-256 came with the pairing link. The platform still checks
 * signatures, dates and key usage against that CA, and OkHttp still checks the address.
 */
internal class PairedCaTrustManager(private val caSha256: ByteArray) : X509TrustManager {
    override fun checkServerTrusted(chain: Array<X509Certificate>, authType: String) {
        val ca = chain.firstOrNull {
            MessageDigest.isEqual(MessageDigest.getInstance("SHA-256").digest(it.encoded), caSha256)
        } ?: throw CertificateException("Not the paired engine")
        val store = KeyStore.getInstance(KeyStore.getDefaultType()).apply {
            load(null, null)
            setCertificateEntry("engine", ca)
        }
        val platform = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm())
        platform.init(store)
        platform.trustManagers.filterIsInstance<X509TrustManager>().first()
            .checkServerTrusted(chain, authType)
    }

    override fun checkClientTrusted(chain: Array<X509Certificate>, authType: String): Unit =
        throw CertificateException("Client certificates are not used")

    override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
}