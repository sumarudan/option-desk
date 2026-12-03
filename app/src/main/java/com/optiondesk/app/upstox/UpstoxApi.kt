package com.optiondesk.app.upstox

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

data class UpstoxProfile(val userId: String, val userName: String, val email: String, val broker: String, val active: Boolean)

class UpstoxException(message: String, val unauthorized: Boolean = false) : Exception(message)

/** The two Upstox calls the app makes itself: token check and live LTP for tracking. */
object UpstoxApi {
    private const val BASE = "https://api.upstox.com"
    private const val MAX_KEYS = 400

    /** Validates the access token: GET /v2/user/profile */
    suspend fun profile(token: String): UpstoxProfile = withContext(Dispatchers.IO) {
        val d = get("/v2/user/profile", token).getJSONObject("data")
        UpstoxProfile(
            userId = d.optString("user_id"), userName = d.optString("user_name"), email = d.optString("email"),
            broker = d.optString("broker"), active = d.optBoolean("is_active", true),
        )
    }

    /** Last traded prices: GET /v2/market-quote/ltp. Returns instrument_key -> price. */
    suspend fun ltp(token: String, keys: Collection<String>): Map<String, Double> = withContext(Dispatchers.IO) {
        val out = HashMap<String, Double>()
        keys.filter { it.isNotBlank() }.distinct().chunked(MAX_KEYS).forEach { chunk ->
            val q = URLEncoder.encode(chunk.joinToString(","), "UTF-8")
            val data = get("/v2/market-quote/ltp?instrument_key=$q", token).optJSONObject("data") ?: return@forEach
            data.keys().forEach { k ->
                val o = data.getJSONObject(k)
                val key = o.optString("instrument_token").ifBlank { k.replaceFirst(':', '|') }
                if (o.has("last_price")) out[key] = o.getDouble("last_price")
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
                    throw UpstoxException("Token rejected by Upstox (HTTP $code) - generate a fresh token", unauthorized = true)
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

    private fun errorMessage(body: String): String = runCatching {
        val errs = JSONObject(body).optJSONArray("errors")
        errs?.optJSONObject(0)?.optString("message")
    }.getOrNull() ?: body.take(160)
}
