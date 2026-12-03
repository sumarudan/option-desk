package com.optiondesk.app.upstox

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

data class UpstoxProfile(
    val userId: String, val userName: String, val email: String, val broker: String, val active: Boolean,
    /** true = Analytics (read-only, market-data) token: profile is not readable, market data is. */
    val marketDataOnly: Boolean = false,
)

class UpstoxException(message: String, val unauthorized: Boolean = false) : Exception(message)

/** The Upstox calls the app makes itself: token check and live prices for tracking. */
object UpstoxApi {
    private const val BASE = "https://api.upstox.com"
    private const val MAX_KEYS = 400
    private const val PROBE_KEY = "NSE_INDEX|Nifty 50"

    /**
     * Cleans what was pasted: spaces / line breaks, a leading "Bearer", surrounding quotes, or a whole
     * JSON response such as {"access_token": "eyJ..."} / {"data": {"token": "eyJ..."}}.
     */
    fun cleanToken(raw: String): String {
        var t = raw.trim()
        Regex("\"(?:access_token|extended_token|token)\"\\s*:\\s*\"([^\"]+)\"").find(t)?.let { t = it.groupValues[1] }
        t = t.filterNot { it.isWhitespace() || it == '\u200B' || it == '\uFEFF' }
        if (t.startsWith("Bearer", ignoreCase = true)) t = t.substring(6)
        return t.trim('"', '\'', ':', ' ')
    }

    /**
     * Validates a token. A normal daily access token can read the profile. An Analytics Token (1-year,
     * read-only) cannot read the profile without a static IP, but can read market data - which is all
     * stock60.py and live tracking need - so a market-quote call is used as the fallback check.
     */
    suspend fun validate(token: String): UpstoxProfile = withContext(Dispatchers.IO) {
        try {
            profileBlocking(token)
        } catch (e: UpstoxException) {
            if (!e.unauthorized) throw e
            try {
                get("/v2/market-quote/quotes?instrument_key=" + URLEncoder.encode(PROBE_KEY, "UTF-8"), token)
                UpstoxProfile("", "Analytics / market-data token", "", "UPSTOX", true, marketDataOnly = true)
            } catch (e2: UpstoxException) {
                throw UpstoxException(
                    "Upstox rejected this token for both profile and market data (${e2.message}). " +
                        "Paste the access_token value only (it starts with eyJ). An extended_token does not work for market data.",
                    unauthorized = e2.unauthorized,
                )
            }
        }
    }

    private fun profileBlocking(token: String): UpstoxProfile {
        val d = get("/v2/user/profile", token).getJSONObject("data")
        return UpstoxProfile(
            userId = d.optString("user_id"), userName = d.optString("user_name"), email = d.optString("email"),
            broker = d.optString("broker"), active = d.optBoolean("is_active", true),
        )
    }

    /** Live prices from full market quotes (GET /v2/market-quote/quotes - allowed for Analytics Tokens too). */
    suspend fun ltp(token: String, keys: Collection<String>): Map<String, Double> = withContext(Dispatchers.IO) {
        val out = HashMap<String, Double>()
        keys.filter { it.isNotBlank() }.distinct().chunked(MAX_KEYS).forEach { chunk ->
            val q = URLEncoder.encode(chunk.joinToString(","), "UTF-8")
            val data = get("/v2/market-quote/quotes?instrument_key=$q", token).optJSONObject("data") ?: return@forEach
            data.keys().forEach { k ->
                val o = data.getJSONObject(k)
                val key = o.optString("instrument_token").ifBlank { k.replaceFirst(':', '|') }
                if (o.has("last_price") && !o.isNull("last_price")) out[key] = o.getDouble("last_price")
            }
        }
        out
    }

    private fun get(path: String, token: String): JSONObject {
        if (token.isBlank()) throw UpstoxException("No Upstox token - add it in Settings", unauthorized = true)
        val c = URL(BASE + path).openConnection() as HttpURLConnection
        try {
            c.requestMethod = "GET"
            c.connectTimeout = 15_000
            c.readTimeout = 20_000
            c.setRequestProperty("Accept", "application/json")
            c.setRequestProperty("Authorization", "Bearer $token")
            val code = c.responseCode
            val body = (if (code in 200..299) c.inputStream else c.errorStream)?.bufferedReader()?.use { it.readText() }.orEmpty()
            when {
                code == 401 || code == 403 ->
                    throw UpstoxException("HTTP $code from Upstox: ${errorMessage(body)}", unauthorized = true)
                code == 429 -> throw UpstoxException("Upstox rate limit reached - slow down the refresh interval")
                code !in 200..299 -> throw UpstoxException("Upstox HTTP $code: ${errorMessage(body)}")
            }
            return JSONObject(body)
        } catch (e: UpstoxException) {
            throw e
        } catch (e: Exception) {
            throw UpstoxException("Network error: ${e.message ?: e.javaClass.simpleName}")
        } finally {
            c.disconnect()
        }
    }

    /** Upstox's own error text and code, e.g. "Invalid token used to access API (UDAPI100050)". */
    private fun errorMessage(body: String): String = runCatching {
        val e = JSONObject(body).optJSONArray("errors")?.optJSONObject(0) ?: return@runCatching null
        val msg = e.optString("message").ifBlank { null } ?: return@runCatching null
        val code = e.optString("errorCode").ifBlank { e.optString("error_code") }
        if (code.isNotBlank()) "$msg ($code)" else msg
    }.getOrNull() ?: body.take(160).ifBlank { "no details" }
}
