package com.optiondesk.app

import android.app.Application
import com.optiondesk.app.data.AuditLog
import com.optiondesk.app.data.ScanStore
import com.optiondesk.app.data.SessionManager
import com.optiondesk.app.data.SettingsRepository
import com.optiondesk.app.data.UserRepository
import com.optiondesk.app.scanner.ScanRunner
import com.optiondesk.app.security.SecurePrefs
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

/** Tiny manual dependency container. */
class OptionDeskApp : Application() {
    val appScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    lateinit var audit: AuditLog
    lateinit var users: UserRepository
    lateinit var settings: SettingsRepository
    lateinit var session: SessionManager
    lateinit var scans: ScanStore
    lateinit var runner: ScanRunner

    private val _ready = MutableStateFlow(false)
    val ready: StateFlow<Boolean> = _ready.asStateFlow()

    override fun onCreate() {
        super.onCreate()
        val secure = SecurePrefs(this, "od_secure")
        audit = AuditLog(SecurePrefs(this, "od_audit"))
        users = UserRepository(SecurePrefs(this, "od_users"), audit)
        settings = SettingsRepository(this, secure)
        session = SessionManager(SecurePrefs(this, "od_session"))
        scans = ScanStore { settings.folder() }
        runner = ScanRunner(this)
        appScope.launch {
            users.init()
            _ready.value = true
        }
        appScope.launch(Dispatchers.IO) { runner.warmUp() }
    }
}
