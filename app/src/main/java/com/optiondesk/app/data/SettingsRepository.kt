package com.optiondesk.app.data

import android.content.Context
import com.optiondesk.app.security.SecurePrefs
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import org.json.JSONObject
import java.io.File

data class AppSettings(
    val upstoxToken: String = "",
    val tokenSavedAt: Long = 0,
    val tokenValidatedAt: Long = 0,
    val tokenOwner: String = "",
    val folderPath: String = "",
    val liveTracking: Boolean = true,
    val refreshSeconds: Int = 15,
    val workers: Int = 3,
    val top: Int = 15,
    val maxSymbols: Int = 0,
    val symbols: String = "",
    val capital: Double = 500000.0,
    val extraArgs: String = "",
    val autoLockMinutes: Int = 15,
    val blockScreenshots: Boolean = true,
    val lastTimeframes: Set<String> = setOf("1hour"),
) {
    val hasToken get() = upstoxToken.isNotBlank()

    fun scanOptionsJson(): String = JSONObject()
        .put("workers", workers).put("top", top).put("max_symbols", maxSymbols)
        .put("symbols", symbols).put("capital", capital).put("extra_args", extraArgs).toString()
}

/** All settings are stored encrypted (the Upstox token above all). */
class SettingsRepository(private val context: Context, private val store: SecurePrefs) {
    private val _settings = MutableStateFlow(load())
    val settings: StateFlow<AppSettings> = _settings.asStateFlow()

    val defaultFolder: String
        get() = File(context.getExternalFilesDir(null) ?: context.filesDir, "OptionDesk").absolutePath

    /** The folder actually used (falls back to the default when the configured one is empty). */
    fun folder(): File = File(_settings.value.folderPath.ifBlank { defaultFolder })

    fun update(change: (AppSettings) -> AppSettings) {
        val s = change(_settings.value)
        store.putAll(
            mapOf(
                "token" to s.upstoxToken.ifBlank { null },
                "tokenSavedAt" to s.tokenSavedAt.toString(),
                "tokenValidatedAt" to s.tokenValidatedAt.toString(),
                "tokenOwner" to s.tokenOwner,
                "folderPath" to s.folderPath,
                "liveTracking" to s.liveTracking.toString(),
                "refreshSeconds" to s.refreshSeconds.coerceIn(5, 300).toString(),
                "workers" to s.workers.coerceIn(1, 8).toString(),
                "top" to s.top.coerceIn(1, 40).toString(),
                "maxSymbols" to s.maxSymbols.coerceIn(0, 1000).toString(),
                "symbols" to s.symbols,
                "capital" to s.capital.toString(),
                "extraArgs" to s.extraArgs,
                "autoLockMinutes" to s.autoLockMinutes.coerceIn(0, 240).toString(),
                "blockScreenshots" to s.blockScreenshots.toString(),
                "lastTimeframes" to s.lastTimeframes.joinToString(","),
            )
        )
        _settings.value = load()
    }

    private fun load() = AppSettings(
        upstoxToken = store.getString("token").orEmpty(),
        tokenSavedAt = store.getLong("tokenSavedAt", 0),
        tokenValidatedAt = store.getLong("tokenValidatedAt", 0),
        tokenOwner = store.getString("tokenOwner").orEmpty(),
        folderPath = store.getString("folderPath").orEmpty(),
        liveTracking = store.getBoolean("liveTracking", true),
        refreshSeconds = store.getInt("refreshSeconds", 15),
        workers = store.getInt("workers", 3),
        top = store.getInt("top", 15),
        maxSymbols = store.getInt("maxSymbols", 0),
        symbols = store.getString("symbols").orEmpty(),
        capital = store.getDouble("capital", 500000.0),
        extraArgs = store.getString("extraArgs").orEmpty(),
        autoLockMinutes = store.getInt("autoLockMinutes", 15),
        blockScreenshots = store.getBoolean("blockScreenshots", true),
        lastTimeframes = (store.getString("lastTimeframes") ?: "1hour").split(",").filter { it.isNotBlank() }.toSet(),
    )
}

/** Logged-in user, "remember me" credentials and inactivity auto-lock. */
class SessionManager(private val store: SecurePrefs) {
    private val _current = MutableStateFlow<User?>(null)
    val current: StateFlow<User?> = _current.asStateFlow()
    @Volatile private var lastActivity = System.currentTimeMillis()

    val rememberMe get() = store.getBoolean("remember", false)
    val savedUsername get() = store.getString("rememberUser").orEmpty()
    val savedPassword get() = store.getString("rememberPass").orEmpty()

    fun login(user: User, username: String, password: String?, remember: Boolean) {
        store.putBoolean("remember", remember)
        if (remember) {
            store.putString("rememberUser", username)
            if (password != null) store.putString("rememberPass", password)
        } else {
            store.putString("rememberUser", null)
            store.putString("rememberPass", null)
        }
        touch()
        _current.value = user
    }

    /** Google login: does not touch the remembered username / password. */
    fun loginWithoutRemember(user: User) {
        touch()
        _current.value = user
    }

    /** Called after a password change so a remembered password does not go stale. */
    fun updateRememberedPassword(username: String, newPassword: String) {
        if (rememberMe && savedUsername.equals(username, true)) store.putString("rememberPass", newPassword)
    }

    fun refreshUser(user: User?) { if (user != null && user.id == _current.value?.id) _current.value = user }
    fun logout() { _current.value = null }
    fun touch() { lastActivity = System.currentTimeMillis() }
    fun idleMillis() = System.currentTimeMillis() - lastActivity
}
