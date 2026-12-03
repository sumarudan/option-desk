package com.optiondesk.app.scanner

import android.content.Context
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject

/** Called from Python (optiondesk_bridge) for every stock60 log line. Kept by ProGuard. */
interface ScanLogListener {
    fun onLog(line: String)
}

/** Runs stock60.py inside the app through the embedded Python (Chaquopy). */
class ScanRunner(private val context: Context) {

    private fun python(): Python {
        if (!Python.isStarted()) Python.start(AndroidPlatform(context))
        return Python.getInstance()
    }

    /** Starts Python in the background at app start so the first scan does not wait for it. */
    fun warmUp() = runCatching { python().getModule("optiondesk_bridge") }

    suspend fun scriptInfo(): JSONObject = withContext(Dispatchers.IO) {
        runCatching { JSONObject(python().getModule("optiondesk_bridge").callAttr("script_info").toString()) }
            .getOrElse { JSONObject().put("title", "Python not available: ${it.message}").put("version", "?") }
    }

    /** One timeframe. Always returns the bridge's JSON ({"ok": true|false, ...}); never throws. */
    suspend fun run(
        token: String, timeframe: String, baseDir: String, optionsJson: String, logSink: (String) -> Unit,
    ): JSONObject = withContext(Dispatchers.IO) {
        try {
            val listener = object : ScanLogListener {
                override fun onLog(line: String) = logSink(line)
            }
            val res = python().getModule("optiondesk_bridge")
                .callAttr("run_scan", token, timeframe, baseDir, optionsJson, listener)
            JSONObject(res.toString())
        } catch (e: Throwable) {
            JSONObject().put("ok", false).put("timeframe", timeframe)
                .put("error", "Python error: ${e.message?.take(400) ?: e.javaClass.simpleName}")
        }
    }
}
