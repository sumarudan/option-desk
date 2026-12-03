package com.optiondesk.app

import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.optiondesk.app.ui.AppRoot
import com.optiondesk.app.ui.ScannerViewModel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    private val app get() = application as OptionDeskApp

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        applySecure(app.settings.settings.value.blockScreenshots)

        // Security: block screenshots / screen recording / recents preview when enabled.
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                app.settings.settings.map { it.blockScreenshots }.distinctUntilChanged().collect { applySecure(it) }
            }
        }
        // Keep the screen on while stock60 is running.
        val scanner = ViewModelProvider(this)[ScannerViewModel::class.java]
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                scanner.state.map { it.running }.distinctUntilChanged().collect { running ->
                    if (running) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                    else window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                }
            }
        }
        // Security: auto-lock after the configured idle time.
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.RESUMED) {
                while (true) { checkAutoLock(); delay(15_000) }
            }
        }
        setContent { AppRoot(app) }
    }

    override fun onUserInteraction() {
        super.onUserInteraction()
        app.session.touch()
    }

    override fun onResume() {
        super.onResume()
        checkAutoLock()
    }

    private fun checkAutoLock() {
        val minutes = app.settings.settings.value.autoLockMinutes
        val user = app.session.current.value ?: return
        if (minutes > 0 && app.session.idleMillis() > minutes * 60_000L) {
            app.audit.add(user.username, "Auto-locked after $minutes min idle")
            app.session.logout()
        }
    }

    private fun applySecure(on: Boolean) {
        if (on) window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
        else window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
    }
}
