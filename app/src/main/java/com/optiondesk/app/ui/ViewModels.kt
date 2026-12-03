package com.optiondesk.app.ui

import android.app.Activity
import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.optiondesk.app.OptionDeskApp
import com.optiondesk.app.auth.GoogleAccount
import com.optiondesk.app.auth.GoogleAuth
import com.optiondesk.app.data.AuthResult
import com.optiondesk.app.data.Candidate
import com.optiondesk.app.data.IST
import com.optiondesk.app.data.Role
import com.optiondesk.app.data.ScanResult
import com.optiondesk.app.data.TIMEFRAMES
import com.optiondesk.app.data.TrackState
import com.optiondesk.app.data.User
import com.optiondesk.app.data.UserException
import com.optiondesk.app.data.todayIst
import com.optiondesk.app.data.tfLabel
import com.optiondesk.app.upstox.UpstoxApi
import com.optiondesk.app.upstox.UpstoxException
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import org.json.JSONObject
import java.io.File
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalTime
import java.time.ZonedDateTime

val Application.od get() = this as OptionDeskApp

// =====================================================================================  LOGIN
data class LoginState(
    val username: String = "",
    val password: String = "",
    val remember: Boolean = false,
    val busy: Boolean = false,
    val error: String? = null,
    val googleAccount: GoogleAccount? = null,      // set -> show the "complete registration" dialog
    val registerError: String? = null,
)

class AuthViewModel(app: Application) : AndroidViewModel(app) {
    private val c = app.od
    private val _state = MutableStateFlow(LoginState())
    val state: StateFlow<LoginState> = _state.asStateFlow()

    init {
        if (c.session.rememberMe) {
            _state.value = LoginState(username = c.session.savedUsername, password = c.session.savedPassword, remember = true)
        }
    }

    fun onUsername(v: String) = _state.update { it.copy(username = v, error = null) }
    fun onPassword(v: String) = _state.update { it.copy(password = v, error = null) }
    fun onRemember(v: Boolean) = _state.update { it.copy(remember = v) }

    fun login() {
        val s = _state.value
        if (s.username.isBlank() || s.password.isEmpty()) { _state.update { it.copy(error = "Enter username and password.") }; return }
        _state.update { it.copy(busy = true, error = null) }
        viewModelScope.launch {
            when (val r = c.users.authenticate(s.username, s.password)) {
                is AuthResult.Success -> {
                    c.session.login(r.user, r.user.username, s.password, s.remember)
                    _state.update { it.copy(busy = false, password = if (s.remember) s.password else "") }
                }
                is AuthResult.Invalid -> _state.update {
                    it.copy(busy = false, error = "Wrong username or password." +
                        if (r.attemptsLeft in 1..3) " ${r.attemptsLeft} attempt(s) left before a temporary lock." else "")
                }
                is AuthResult.Locked -> _state.update {
                    val secs = ((r.untilMillis - System.currentTimeMillis()) / 1000).coerceAtLeast(1)
                    it.copy(busy = false, error = "Too many failed attempts. Try again in ${secs}s.")
                }
            }
        }
    }

    fun google(activity: Activity) {
        _state.update { it.copy(busy = true, error = null) }
        viewModelScope.launch {
            GoogleAuth.pickAccount(activity).onSuccess { acc ->
                val existing = c.users.loginWithGoogle(acc.email)
                if (existing != null) {
                    c.session.loginWithoutRemember(existing)
                    _state.update { it.copy(busy = false) }
                } else {
                    _state.update { it.copy(busy = false, googleAccount = acc, registerError = null) }
                }
            }.onFailure { e ->
                _state.update { it.copy(busy = false, error = if (e.message == "Cancelled") null else e.message) }
            }
        }
    }

    fun dismissRegister() = _state.update { it.copy(googleAccount = null, registerError = null) }

    fun completeRegistration(username: String, password: String, confirm: String) {
        val acc = _state.value.googleAccount ?: return
        if (password != confirm) { _state.update { it.copy(registerError = "Passwords do not match.") }; return }
        _state.update { it.copy(busy = true, registerError = null) }
        viewModelScope.launch {
            try {
                val u = c.users.addUser("google:${acc.email}", username, password, Role.USER, acc.email, acc.name)
                c.session.login(u, u.username, password, _state.value.remember)
                _state.update { it.copy(busy = false, googleAccount = null) }
            } catch (e: UserException) {
                _state.update { it.copy(busy = false, registerError = e.message) }
            }
        }
    }
}

// =====================================================================================  SCANNER
data class TfOutcome(val timeframe: String, val ok: Boolean, val message: String, val candidates: Int = 0)

data class ScannerState(
    val selected: Set<String> = setOf("1hour"),
    val running: Boolean = false,
    val current: String? = null,
    val step: Int = 0,
    val total: Int = 0,
    val startedAt: Long = 0,
    val log: List<String> = emptyList(),
    val outcomes: List<TfOutcome> = emptyList(),
    val stopRequested: Boolean = false,
    val error: String? = null,
)

class ScannerViewModel(app: Application) : AndroidViewModel(app) {
    private val c = app.od
    private val _state = MutableStateFlow(ScannerState(selected = c.settings.settings.value.lastTimeframes))
    val state: StateFlow<ScannerState> = _state.asStateFlow()
    private val logLock = Any()

    fun toggle(tf: String) = _state.update {
        if (it.running) it else it.copy(selected = if (tf in it.selected) it.selected - tf else it.selected + tf, error = null)
    }

    fun requestStop() = _state.update { it.copy(stopRequested = true) }

    fun submit() {
        val s = _state.value
        val settings = c.settings.settings.value
        if (s.running) return
        if (s.selected.isEmpty()) { _state.update { it.copy(error = "Select at least one timeframe.") }; return }
        if (!settings.hasToken) { _state.update { it.copy(error = "No Upstox token. Add and test it in Settings first.") }; return }
        val base = c.settings.folder()
        if (!base.exists() && !base.mkdirs() || !base.canWrite()) {
            _state.update { it.copy(error = "Cannot write to the folder ${base.absolutePath}. Fix the folder path in Settings.") }
            return
        }
        c.settings.update { it.copy(lastTimeframes = s.selected) }
        val order = TIMEFRAMES.map { it.first }.filter { it in s.selected }
        _state.update {
            it.copy(running = true, step = 0, total = order.size, startedAt = System.currentTimeMillis(), log = emptyList(),
                outcomes = emptyList(), stopRequested = false, error = null)
        }
        viewModelScope.launch {
            for ((i, tf) in order.withIndex()) {
                if (_state.value.stopRequested) break
                _state.update { it.copy(current = tf, step = i + 1) }
                appendLog("===== ${tfLabel(tf)} scan started =====")
                val res = c.runner.run(settings.upstoxToken, tf, base.absolutePath, settings.scanOptionsJson(), ::appendLog)
                val outcome = if (res.optBoolean("ok")) {
                    runCatching { c.scans.save(res) }.fold(
                        onSuccess = { r -> TfOutcome(tf, true, r.verdict.joinToString(" - "), r.candidates.size) },
                        onFailure = { e -> TfOutcome(tf, false, "Scan finished but could not be saved: ${e.message}") },
                    )
                } else {
                    TfOutcome(tf, false, res.optString("error", "Scan failed"))
                }
                appendLog("===== ${tfLabel(tf)}: ${if (outcome.ok) "done" else "FAILED"} - ${outcome.message}")
                _state.update { it.copy(outcomes = it.outcomes + outcome) }
            }
            _state.update { it.copy(running = false, current = null) }
        }
    }

    private fun appendLog(line: String) = synchronized(logLock) {
        _state.update { st -> st.copy(log = (st.log + line.lines()).takeLast(400)) }
    }
}

// =====================================================================================  RESULTS
data class Quote(val last: Double, val prev: Double, val at: Long)

enum class TrackStatus { NONE, ABOVE_ENTRY, BELOW_ENTRY, T1_HIT, T2_HIT, SL_HIT }

data class ResultsState(
    val date: LocalDate = todayIst(),
    val dates: List<LocalDate> = emptyList(),
    val scans: List<ScanResult> = emptyList(),
    val filter: String? = null,                    // null = all timeframes
    val quotes: Map<String, Quote> = emptyMap(),   // instrument_key -> live price
    val tracking: Map<String, TrackState> = emptyMap(), // "<scanId>#<rank>" -> state
    val lastUpdate: Long = 0,
    val polling: Boolean = false,
    val trackError: String? = null,
    val loading: Boolean = false,
    val report: Pair<String, String>? = null,      // title, text
) {
    val isToday get() = date == todayIst()
    val visibleScans get() = if (filter == null) scans else scans.filter { it.timeframe == filter }
}

class ResultsViewModel(app: Application) : AndroidViewModel(app) {
    private val c = app.od
    private val _state = MutableStateFlow(ResultsState())
    val state: StateFlow<ResultsState> = _state.asStateFlow()
    private var trackJob: Job? = null
    private var visible = false

    init {
        viewModelScope.launch { c.scans.version.collect { reload() } }
    }

    fun setVisible(v: Boolean) {
        visible = v
        if (v) { reload(); startTracking() } else stopTracking()
    }

    fun goTo(d: LocalDate) {
        if (d.isAfter(todayIst())) return
        _state.update { it.copy(date = d, quotes = emptyMap(), tracking = emptyMap(), trackError = null) }
        reload()
        startTracking()
    }

    fun previousDay() {
        val s = _state.value
        val prev = s.dates.firstOrNull { it.isBefore(s.date) } ?: s.date.minusDays(1)
        goTo(prev)
    }

    fun nextDay() {
        val s = _state.value
        val next = s.dates.lastOrNull { it.isAfter(s.date) } ?: s.date.plusDays(1)
        goTo(if (next.isAfter(todayIst())) todayIst() else next)
    }

    fun setFilter(tf: String?) = _state.update { it.copy(filter = tf) }

    fun openReport(scan: ScanResult) = viewModelScope.launch {
        val text = c.scans.readReport(scan.reportTxt)
        _state.update { it.copy(report = "report.txt - ${tfLabel(scan.timeframe)} - ${scan.generated.atZoneSameInstant(IST).toLocalTime().withNano(0)}" to text) }
    }

    fun closeReport() = _state.update { it.copy(report = null) }

    private fun reload() = viewModelScope.launch {
        _state.update { it.copy(loading = true) }
        val d = _state.value.date
        val dates = c.scans.dates()
        val scans = c.scans.load(d)
        val tracking = c.scans.loadTracking(d)
        _state.update { it.copy(dates = dates, scans = scans, tracking = tracking, loading = false) }
    }

    fun refreshNow() = viewModelScope.launch { poll() }

    private fun startTracking() {
        stopTracking()
        if (!visible) return
        trackJob = viewModelScope.launch {
            delay(300)
            poll()                                   // one fetch so the latest price is shown even after hours
            while (isActive) {
                val s = c.settings.settings.value
                delay(s.refreshSeconds.coerceIn(5, 300) * 1000L)
                if (s.liveTracking && _state.value.isToday && marketOpen()) poll()
            }
        }
    }

    private fun stopTracking() { trackJob?.cancel(); trackJob = null }

    private suspend fun poll() {
        val st = _state.value
        if (!st.isToday) return
        val token = c.settings.settings.value.upstoxToken
        val cands = st.scans.flatMap { s -> s.candidates.map { s to it } }
        val keys = cands.flatMap { (_, cd) -> listOfNotNull(cd.optionKey, cd.underlyingKey) }.toSet()
        if (keys.isEmpty() || token.isBlank()) return
        _state.update { it.copy(polling = true) }
        try {
            val px = UpstoxApi.ltp(token, keys)
            val now = System.currentTimeMillis()
            val quotes = _state.value.quotes.toMutableMap()
            px.forEach { (k, v) -> quotes[k] = Quote(v, quotes[k]?.last ?: v, now) }
            val tracking = _state.value.tracking.toMutableMap()
            for ((scan, cd) in cands) {
                val key = cd.trackKey ?: continue
                val p = px[key] ?: continue
                val id = "${scan.id}#${cd.rank}"
                val old = tracking[id]
                var t = old?.copy(prev = old.last, last = p, high = maxOf(old.high, p), low = minOf(old.low, p), updatedAt = now)
                    ?: TrackState(key, p, p, p, p, p, now)
                val lv = levels(cd)
                if (lv != null) {
                    val up = lv.up
                    val t1 = lv.t1
                    val t2 = lv.t2
                    val sl = lv.stop
                    if (t.hitT1At == null && t1 != null && (if (up) p >= t1 else p <= t1)) t = t.copy(hitT1At = now)
                    if (t.hitT2At == null && t2 != null && (if (up) p >= t2 else p <= t2)) t = t.copy(hitT2At = now)
                    if (t.hitSlAt == null && t.hitT2At == null && sl != null && (if (up) p <= sl else p >= sl)) t = t.copy(hitSlAt = now)
                }
                tracking[id] = t
            }
            _state.update { it.copy(quotes = quotes, tracking = tracking, lastUpdate = now, trackError = null, polling = false) }
            c.scans.saveTracking(st.date, tracking)
        } catch (e: UpstoxException) {
            _state.update { it.copy(trackError = e.message, polling = false) }
        }
    }

    override fun onCleared() { stopTracking() }

    companion object {
        data class Levels(val entry: Double?, val stop: Double?, val t1: Double?, val t2: Double?, val up: Boolean)

        /** Option bought (CE or PE) -> its premium must rise. No option -> the stock, in the trade's direction. */
        fun levels(cd: Candidate): Levels? = when {
            cd.optionKey != null -> Levels(cd.optEntry ?: cd.optLtp, cd.optStop, cd.optT1, cd.optT2, up = true)
            cd.underlyingKey != null -> Levels(cd.entry, cd.stop, cd.t1, cd.t2, up = cd.isLong)
            else -> null
        }

        fun status(cd: Candidate, t: TrackState?): TrackStatus {
            if (t == null) return TrackStatus.NONE
            val lv = levels(cd) ?: return TrackStatus.NONE
            if (t.hitT2At != null) return TrackStatus.T2_HIT
            if (t.hitSlAt != null) return TrackStatus.SL_HIT
            if (t.hitT1At != null) return TrackStatus.T1_HIT
            val entry = lv.entry ?: return TrackStatus.NONE
            return if ((t.last >= entry) == lv.up) TrackStatus.ABOVE_ENTRY else TrackStatus.BELOW_ENTRY
        }

        fun marketOpen(now: ZonedDateTime = ZonedDateTime.now(IST)): Boolean {
            if (now.dayOfWeek == DayOfWeek.SATURDAY || now.dayOfWeek == DayOfWeek.SUNDAY) return false
            val t = now.toLocalTime()
            return !t.isBefore(LocalTime.of(9, 15)) && !t.isAfter(LocalTime.of(15, 30))
        }
    }
}

// =====================================================================================  SETTINGS
data class SettingsUiState(
    val tokenInput: String = "",
    val testing: Boolean = false,
    val tokenMessage: String? = null,
    val tokenOk: Boolean? = null,
    val folderMessage: String? = null,
    val info: String? = null,
    val scriptInfo: JSONObject? = null,
)

class SettingsViewModel(app: Application) : AndroidViewModel(app) {
    private val c = app.od
    val settings = c.settings.settings
    private val _ui = MutableStateFlow(SettingsUiState(tokenInput = c.settings.settings.value.upstoxToken))
    val ui: StateFlow<SettingsUiState> = _ui.asStateFlow()

    init { viewModelScope.launch { _ui.update { it.copy(scriptInfo = c.runner.scriptInfo()) } } }

    val defaultFolder get() = c.settings.defaultFolder
    fun onToken(v: String) = _ui.update { it.copy(tokenInput = UpstoxApi.cleanToken(v), tokenMessage = null, tokenOk = null) }

    /** Test only (does not save). */
    fun testToken() = validate(save = false)

    /** Test, then store encrypted. */
    fun saveToken() = validate(save = true)

    private fun validate(save: Boolean) {
        val tok = _ui.value.tokenInput
        if (tok.isBlank()) { _ui.update { it.copy(tokenMessage = "Paste the Upstox access token first.", tokenOk = false) }; return }
        _ui.update { it.copy(testing = true, tokenMessage = null) }
        viewModelScope.launch {
            try {
                val p = UpstoxApi.validate(tok)
                val who = listOf(p.userName, p.userId).filter { it.isNotBlank() }.joinToString(" - ")
                if (save) {
                    c.settings.update { it.copy(upstoxToken = tok, tokenSavedAt = System.currentTimeMillis(),
                        tokenValidatedAt = System.currentTimeMillis(), tokenOwner = who) }
                    c.audit.add(c.session.current.value?.username ?: "?", "Saved Upstox token (valid for $who)")
                }
                _ui.update { it.copy(testing = false, tokenOk = true,
                    tokenMessage = (if (p.marketDataOnly) "Token is valid for market data (scans and live tracking work; " +
                        "Upstox does not allow reading the profile with this token)" else
                        "Token is valid - $who${if (p.email.isNotBlank()) " (${p.email})" else ""}") +
                        if (save) ". Saved (encrypted)." else ". Not saved yet - tap Save.") }
            } catch (e: UpstoxException) {
                _ui.update { it.copy(testing = false, tokenOk = false, tokenMessage = e.message +
                    if (save) ". Token NOT saved." else "") }
            }
        }
    }

    fun deleteToken() {
        c.settings.update { it.copy(upstoxToken = "", tokenSavedAt = 0, tokenValidatedAt = 0, tokenOwner = "") }
        c.audit.add(c.session.current.value?.username ?: "?", "Deleted Upstox token")
        _ui.update { it.copy(tokenInput = "", tokenMessage = "Token deleted.", tokenOk = null) }
    }

    fun saveFolder(path: String) {
        val p = path.trim()
        val msg = checkFolder(if (p.isBlank()) defaultFolder else p)
        if (msg == null) {
            c.settings.update { it.copy(folderPath = if (p == defaultFolder) "" else p) }
            _ui.update { it.copy(folderMessage = "Folder OK and saved: ${c.settings.folder().absolutePath}") }
        } else {
            _ui.update { it.copy(folderMessage = msg) }
        }
    }

    fun testFolder(path: String) = _ui.update {
        it.copy(folderMessage = checkFolder(path.ifBlank { defaultFolder }) ?: "Folder is writable: ${path.ifBlank { defaultFolder }}")
    }

    /** null = OK */
    private fun checkFolder(path: String): String? {
        val f = File(path)
        if (!f.isAbsolute) return "Use a full path, e.g. $defaultFolder"
        return try {
            if (!f.exists() && !f.mkdirs()) {
                "Cannot create $path - Android only lets the app write to its own folders " +
                    "(the default folder is visible in Files > Android > data > ${getApplication<Application>().packageName})."
            } else {
                val probe = File(f, ".od_write_test")
                probe.writeText("ok")
                probe.delete()
                null
            }
        } catch (e: Exception) {
            "Folder is not writable: ${e.message}"
        }
    }

    fun update(change: (com.optiondesk.app.data.AppSettings) -> com.optiondesk.app.data.AppSettings) {
        c.settings.update(change)
        _ui.update { it.copy(info = "Saved.") }
    }

    fun clearCache() = viewModelScope.launch {
        val bytes = c.scans.clearEngineCache()
        _ui.update { it.copy(info = "Cache cleared (${bytes / 1_048_576} MB). History and reports are kept.") }
    }

    fun clearInfo() = _ui.update { it.copy(info = null) }
}

// =====================================================================================  USERS
class UsersViewModel(app: Application) : AndroidViewModel(app) {
    private val c = app.od
    val users = c.users.users
    val audit = c.audit.entries
    val current = c.session.current
    /** (success, text) */
    private val _message = MutableStateFlow<Pair<Boolean, String>?>(null)
    val message: StateFlow<Pair<Boolean, String>?> = _message.asStateFlow()

    fun clearMessage() { _message.value = null }

    private fun act(success: String, block: suspend (User) -> Unit) {
        val me = c.session.current.value ?: return
        viewModelScope.launch {
            _message.value = try {
                block(me)
                c.session.refreshUser(c.users.byId(me.id))
                true to success
            } catch (e: UserException) {
                false to (e.message ?: "Failed")
            }
        }
    }

    fun addUser(username: String, password: String, confirm: String, admin: Boolean) {
        if (password != confirm) { _message.value = false to "Passwords do not match."; return }
        act("User $username created.") { me ->
            if (!me.isAdmin) throw UserException("Only an administrator can add users.")
            c.users.addUser(me.username, username, password, if (admin) Role.ADMIN else Role.USER)
        }
    }

    fun changePassword(target: User, current: String?, newPassword: String, confirm: String) {
        if (newPassword != confirm) { _message.value = false to "Passwords do not match."; return }
        act("Password changed for ${target.username}.") { me ->
            c.users.changePassword(me, target.id, newPassword, current)
            c.session.updateRememberedPassword(target.username, newPassword)
        }
    }

    fun delete(target: User) = act("User ${target.username} deleted.") { me -> c.users.deleteUser(me, target.id) }
    fun setAdmin(target: User, admin: Boolean) =
        act("${target.username} is now ${if (admin) "an administrator" else "a standard user"}.") { me ->
            c.users.setRole(me, target.id, if (admin) Role.ADMIN else Role.USER)
        }
    fun unlock(target: User) = act("${target.username} unlocked.") { me -> c.users.unlock(me, target.id) }
}
