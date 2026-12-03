package com.optiondesk.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.optiondesk.app.data.AppSettings
import com.optiondesk.app.data.TIMEFRAMES
import com.optiondesk.app.data.tfLabel
import kotlinx.coroutines.delay

@Composable
fun ScannerScreen(vm: ScannerViewModel, settings: AppSettings, folder: String, onOpenResults: () -> Unit, onOpenSettings: () -> Unit) {
    val s by vm.state.collectAsState()

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        SectionCard {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Logo(44.dp)
                Column(Modifier.weight(1f)) {
                    Text("Scanner", fontWeight = FontWeight.Bold, fontSize = 18.sp)
                    Text("Runs stock60.py on this phone for every selected timeframe", color = OD.Muted, fontSize = 12.sp)
                }
            }
            val tokenText = when {
                !settings.hasToken -> "Upstox token: not set"
                settings.tokenValidatedAt > 0 -> "Upstox token: valid at ${dateTimeText(settings.tokenValidatedAt)}" +
                    if (settings.tokenOwner.isNotBlank()) " (${settings.tokenOwner})" else ""
                else -> "Upstox token: saved, not tested"
            }
            Text(tokenText, color = if (settings.hasToken) OD.Green else OD.Red, fontSize = 12.sp,
                modifier = Modifier.clickable(onClick = onOpenSettings))
            Text("Folder: $folder", color = OD.Muted, fontSize = 11.sp)
        }

        SectionCard("Timeframes") {
            TIMEFRAMES.chunked(2).forEach { row ->
                Row(Modifier.fillMaxWidth()) {
                    row.forEach { (key, label) ->
                        Row(
                            Modifier.weight(1f).clickable(enabled = !s.running) { vm.toggle(key) },
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Checkbox(checked = key in s.selected, onCheckedChange = { vm.toggle(key) }, enabled = !s.running)
                            Text(label, fontSize = 16.sp, color = OD.timeframe(key), fontWeight = FontWeight.SemiBold)
                        }
                    }
                }
            }
            Text(
                "Top ${settings.top} to option-chain stage · ${settings.workers} worker(s) · " +
                    (if (settings.maxSymbols > 0) "first ${settings.maxSymbols} stocks" else "all F&O stocks") +
                    (if (settings.symbols.isNotBlank()) " · only ${settings.symbols}" else ""),
                color = OD.Muted, fontSize = 11.sp,
            )
            s.error?.let { Text(it, color = OD.Red, fontSize = 13.sp) }
            Button(
                onClick = vm::submit, enabled = !s.running && s.selected.isNotEmpty(),
                modifier = Modifier.fillMaxWidth().height(50.dp),
            ) { Text(if (s.running) "Scanning…" else "Submit", fontSize = 17.sp) }
        }

        if (s.running || s.log.isNotEmpty()) ProgressCard(s, vm::requestStop)

        if (s.outcomes.isNotEmpty()) {
            SectionCard("Last run") {
                s.outcomes.forEach { o ->
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Pill(tfLabel(o.timeframe), OD.timeframe(o.timeframe))
                        Text(
                            if (o.ok) "${o.message}  (${o.candidates} candidates)" else o.message,
                            color = if (o.ok) OD.Text else OD.Red, fontSize = 13.sp,
                        )
                    }
                }
                if (!s.running && s.outcomes.any { it.ok }) {
                    OutlinedButton(onClick = onOpenResults, modifier = Modifier.fillMaxWidth()) { Text("View results") }
                }
            }
        }
    }
}

@Composable
private fun ProgressCard(s: ScannerState, onStop: () -> Unit) {
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(s.running) {
        while (s.running) { now = System.currentTimeMillis(); delay(1000) }
    }
    SectionCard(if (s.running) "Running ${tfLabel(s.current ?: "")}  (${s.step} of ${s.total})" else "Scan log") {
        if (s.running) {
            LinearProgressIndicator(Modifier.fillMaxWidth())
            val secs = ((now - s.startedAt) / 1000).coerceAtLeast(0)
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Elapsed ${secs / 60}m ${secs % 60}s · keep the app open", color = OD.Muted, fontSize = 12.sp,
                    modifier = Modifier.weight(1f))
                if (s.total > 1) {
                    OutlinedButton(onClick = onStop, enabled = !s.stopRequested) {
                        Text(if (s.stopRequested) "Stopping after this one" else "Stop after this", fontSize = 12.sp)
                    }
                }
            }
        }
        val list = rememberLazyListState()
        LaunchedEffect(s.log.size) { if (s.log.isNotEmpty()) list.scrollToItem(s.log.size - 1) }
        LazyColumn(
            state = list,
            modifier = Modifier.fillMaxWidth().height(260.dp)
                .background(OD.Bg, RoundedCornerShape(8.dp)).padding(8.dp)
                .horizontalScroll(rememberScrollState()),
        ) {
            itemsIndexed(s.log) { _, line ->
                Text(
                    line, fontFamily = FontFamily.Monospace, fontSize = 10.sp, softWrap = false,
                    color = when {
                        "ERROR" in line || "FAILED" in line || "Traceback" in line -> OD.Red
                        "WARNING" in line -> OD.Yellow
                        line.startsWith("=====") -> OD.Gold
                        else -> OD.Muted
                    },
                )
            }
        }
    }
}
