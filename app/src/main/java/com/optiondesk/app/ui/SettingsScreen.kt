package com.optiondesk.app.ui

import android.os.Build
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.optiondesk.app.BuildConfig
import kotlinx.coroutines.delay

@Composable
fun SettingsScreen(vm: SettingsViewModel, isAdmin: Boolean) {
    val st by vm.settings.collectAsState()
    val ui by vm.ui.collectAsState()
    LaunchedEffect(ui.info) { if (ui.info != null) { delay(2500); vm.clearInfo() } }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        if (!isAdmin) {
            SectionCard {
                Text("Only an administrator can change settings. You can view them here.", color = OD.Yellow, fontSize = 13.sp)
            }
        }
        ui.info?.let { SectionCard { Text(it, color = OD.Green, fontSize = 13.sp) } }

        // ------------------------------------------------------------------ Upstox token
        SectionCard("Upstox API token") {
            var show by remember { mutableStateOf(false) }
            OutlinedTextField(
                value = if (isAdmin) ui.tokenInput else (if (st.hasToken) "••••••••" else ""),
                onValueChange = vm::onToken, enabled = isAdmin,
                label = { Text("Access token (eyJ…)") }, singleLine = true,
                visualTransformation = if (show) VisualTransformation.None else PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, autoCorrectEnabled = false),
                trailingIcon = { if (isAdmin) TextButton(onClick = { show = !show }) { Text(if (show) "Hide" else "Show", fontSize = 12.sp) } },
                modifier = Modifier.fillMaxWidth(),
            )
            if (isAdmin) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    OutlinedButton(onClick = vm::testToken, enabled = !ui.testing) { Text("Test") }
                    Button(onClick = vm::saveToken, enabled = !ui.testing) { Text("Validate & save") }
                    if (ui.testing) CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.dp)
                    if (st.hasToken) TextButton(onClick = vm::deleteToken) { Text("Delete", color = OD.Red) }
                }
            }
            ui.tokenMessage?.let { Text(it, color = if (ui.tokenOk == true) OD.Green else OD.Red, fontSize = 13.sp) }
            KeyValueRow("Stored token", if (st.hasToken) "yes (encrypted)" else "none", if (st.hasToken) OD.Green else OD.Red)
            if (st.hasToken) {
                KeyValueRow("Saved", dateTimeText(st.tokenSavedAt))
                KeyValueRow("Validated as", st.tokenOwner.ifBlank { "—" })
            }
            Text("Upstox access tokens expire every day (around 3:30 AM IST) - paste a fresh one each trading day.",
                color = OD.Muted, fontSize = 11.sp)
        }

        // ------------------------------------------------------------------ folder
        SectionCard("Folder path") {
            var path by remember(st.folderPath) { mutableStateOf(st.folderPath.ifBlank { vm.defaultFolder }) }
            OutlinedTextField(path, { path = it }, label = { Text("Reports, history and cache") }, enabled = isAdmin,
                modifier = Modifier.fillMaxWidth())
            if (isAdmin) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { vm.testFolder(path) }) { Text("Check") }
                    Button(onClick = { vm.saveFolder(path) }) { Text("Save") }
                    TextButton(onClick = { path = vm.defaultFolder; vm.saveFolder(vm.defaultFolder) }) { Text("Default") }
                }
            }
            ui.folderMessage?.let { Text(it, color = if (it.startsWith("Folder OK") || it.startsWith("Folder is writable")) OD.Green else OD.Red, fontSize = 12.sp) }
            Text("history/<date>/ = saved scans · runs/<timeframe>/<time>/ = stock60 report.txt, report.html, CSVs · engine/ = cache. " +
                "Put optional settings.json, ban_list.txt or events.csv for stock60 in engine/.", color = OD.Muted, fontSize = 11.sp)
        }

        // ------------------------------------------------------------------ scanner
        SectionCard("Scanner (stock60.py options)") {
            NumberField("Worker threads (1-8)", st.workers, isAdmin) { v -> vm.update { it.copy(workers = v) } }
            NumberField("Top N to option-chain stage", st.top, isAdmin) { v -> vm.update { it.copy(top = v) } }
            NumberField("Max stocks (0 = all F&O stocks)", st.maxSymbols, isAdmin) { v -> vm.update { it.copy(maxSymbols = v) } }
            TextSetting("Only these symbols (comma separated, empty = all)", st.symbols, isAdmin) { v -> vm.update { it.copy(symbols = v) } }
            TextSetting("Capital in Rs (Kelly lot size)", fmt(st.capital, 0).replace(",", ""), isAdmin, KeyboardType.Number) { v ->
                v.toDoubleOrNull()?.let { c -> vm.update { it.copy(capital = c) } }
            }
            TextSetting("Extra arguments, e.g. --min-one-lot --holding-days 3", st.extraArgs, isAdmin) { v -> vm.update { it.copy(extraArgs = v) } }
            Text("Fewer stocks / threads = faster scans and less data on the phone. --token, --out and --cache are set by the app.",
                color = OD.Muted, fontSize = 11.sp)
        }

        // ------------------------------------------------------------------ tracking
        SectionCard("Live tracking") {
            SwitchRow("Track prices of today's picks", st.liveTracking, isAdmin) { v -> vm.update { it.copy(liveTracking = v) } }
            NumberField("Refresh every (seconds, 5-300)", st.refreshSeconds, isAdmin) { v -> vm.update { it.copy(refreshSeconds = v) } }
            Text("Green = above entry / target hit, red = below entry / stop hit. Hits are remembered for the day.",
                color = OD.Muted, fontSize = 11.sp)
        }

        // ------------------------------------------------------------------ security
        SectionCard("Security") {
            NumberField("Auto-lock after minutes idle (0 = off)", st.autoLockMinutes, isAdmin) { v -> vm.update { it.copy(autoLockMinutes = v) } }
            SwitchRow("Block screenshots & hide in recent apps", st.blockScreenshots, isAdmin) { v -> vm.update { it.copy(blockScreenshots = v) } }
            KeyValueRow("Permissions", "Internet only")
            KeyValueRow("SMS · location · contacts · camera", "not requested", OD.Green)
            KeyValueRow("Storage of users & token", "AES-256 (Android Keystore)")
            KeyValueRow("Passwords", "PBKDF2-SHA256, 120k rounds")
            KeyValueRow("Cloud backup", "disabled")
        }

        // ------------------------------------------------------------------ data
        if (isAdmin) {
            SectionCard("Data") {
                OutlinedButton(onClick = vm::clearCache) { Text("Clear scanner cache") }
                Text("Deletes downloaded candles / instrument master. Saved scans and reports stay.", color = OD.Muted, fontSize = 11.sp)
            }
        }

        // ------------------------------------------------------------------ about / version
        SectionCard("About") {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Logo(40.dp)
                Column {
                    Text("Option Desk", fontSize = 16.sp)
                    Text("Version ${BuildConfig.VERSION_NAME} (build ${BuildConfig.VERSION_CODE})", color = OD.Muted, fontSize = 12.sp)
                }
            }
            KeyValueRow("Git commit", BuildConfig.GIT_SHA)
            KeyValueRow("Build type", BuildConfig.BUILD_TYPE)
            val si = ui.scriptInfo
            KeyValueRow("Scanner script", si?.let { "stock60.py v${it.optString("version")}" } ?: "loading…")
            KeyValueRow("Python · bridge", si?.let { "${it.optString("python")} · ${it.optString("bridge")}" } ?: "…")
            KeyValueRow("Android", "${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})")
            Text("Research tool only - not investment advice.", color = OD.Muted, fontSize = 11.sp)
        }
    }
}

@Composable
private fun NumberField(label: String, value: Int, enabled: Boolean, onSave: (Int) -> Unit) {
    TextSetting(label, value.toString(), enabled, KeyboardType.Number) { v -> v.toIntOrNull()?.let(onSave) }
}

@Composable
private fun TextSetting(label: String, value: String, enabled: Boolean, type: KeyboardType = KeyboardType.Text, onSave: (String) -> Unit) {
    var text by remember(value) { mutableStateOf(value) }
    Row(verticalAlignment = Alignment.CenterVertically) {
        OutlinedTextField(
            text, { text = it }, label = { Text(label, fontSize = 12.sp) }, singleLine = true, enabled = enabled,
            keyboardOptions = KeyboardOptions(keyboardType = type, autoCorrectEnabled = false),
            modifier = Modifier.weight(1f),
        )
        if (enabled && text != value) TextButton(onClick = { onSave(text.trim()) }) { Text("Save") }
    }
}

@Composable
private fun SwitchRow(label: String, checked: Boolean, enabled: Boolean, onChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text(label, Modifier.weight(1f), fontSize = 14.sp)
        Switch(checked = checked, onCheckedChange = onChange, enabled = enabled)
    }
}
