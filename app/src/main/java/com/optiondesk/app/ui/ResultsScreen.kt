@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.optiondesk.app.ui

import android.app.DatePickerDialog
import android.content.Intent
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.KeyboardArrowLeft
import androidx.compose.material.icons.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.optiondesk.app.data.Candidate
import com.optiondesk.app.data.IST
import com.optiondesk.app.data.ScanResult
import com.optiondesk.app.data.TIMEFRAMES
import com.optiondesk.app.data.TrackState
import com.optiondesk.app.data.tfLabel
import com.optiondesk.app.data.todayIst
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale

private val dayFmt = DateTimeFormatter.ofPattern("EEE, dd MMM yyyy", Locale.US)
private val hmFmt = DateTimeFormatter.ofPattern("HH:mm", Locale.US)

@Composable
fun ResultsScreen(vm: ResultsViewModel, liveTracking: Boolean, refreshSeconds: Int) {
    val s by vm.state.collectAsState()
    DisposableEffect(Unit) {
        vm.setVisible(true)
        onDispose { vm.setVisible(false) }
    }

    Column(Modifier.fillMaxSize()) {
        DateBar(s.date, s.dates, vm)
        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 10.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            FilterChip(selected = s.filter == null, onClick = { vm.setFilter(null) }, label = { Text("All") })
            TIMEFRAMES.forEach { (k, label) ->
                FilterChip(
                    selected = s.filter == k, onClick = { vm.setFilter(if (s.filter == k) null else k) }, label = { Text(label) },
                    colors = FilterChipDefaults.filterChipColors(selectedContainerColor = OD.timeframe(k).copy(alpha = 0.3f)),
                )
            }
        }
        if (s.isToday) TrackingBar(s, liveTracking, refreshSeconds, vm::refreshNow)

        val scans = s.visibleScans
        if (scans.isEmpty()) {
            Box(Modifier.fillMaxSize().padding(24.dp), contentAlignment = Alignment.Center) {
                Text(
                    if (s.loading) "Loading…" else if (s.isToday) "No scans today yet.\nRun one from the Scanner tab."
                    else "No scans on ${s.date.format(dayFmt)}.",
                    color = OD.Muted, fontSize = 15.sp,
                )
            }
        } else {
            LazyColumn(
                Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(12.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                scans.forEach { scan ->
                    item(key = "h-${scan.id}") { ScanHeader(scan) { vm.openReport(scan) } }
                    if (scan.candidates.isEmpty()) {
                        item(key = "e-${scan.id}") {
                            Text("No candidates on this scan.", color = OD.Muted, fontSize = 13.sp, modifier = Modifier.padding(start = 6.dp))
                        }
                    }
                    items(scan.candidates, key = { "c-${scan.id}-${it.rank}" }) { cd ->
                        CandidateCard(cd, scan, s.quotes, s.tracking["${scan.id}#${cd.rank}"], s.isToday)
                    }
                }
            }
        }
    }

    s.report?.let { (title, text) -> ReportDialog(title, text, vm::closeReport) }
}

@Composable
private fun DateBar(date: LocalDate, dates: List<LocalDate>, vm: ResultsViewModel) {
    val ctx = LocalContext.current
    val today = todayIst()
    Row(Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 2.dp), verticalAlignment = Alignment.CenterVertically) {
        IconButton(onClick = vm::previousDay) { Icon(Icons.Filled.KeyboardArrowLeft, "Previous day") }
        Column(
            Modifier.weight(1f).clickable {
                DatePickerDialog(ctx, { _, y, m, d -> vm.goTo(LocalDate.of(y, m + 1, d)) },
                    date.year, date.monthValue - 1, date.dayOfMonth).apply {
                    datePicker.maxDate = System.currentTimeMillis()
                }.show()
            },
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(if (date == today) "Today" else date.format(dayFmt), fontWeight = FontWeight.Bold, fontSize = 16.sp)
            Text(
                if (date == today) date.format(dayFmt) else "${dates.size} day(s) with scans · tap to pick a date",
                color = OD.Muted, fontSize = 11.sp,
            )
        }
        if (date != today) TextButton(onClick = { vm.goTo(today) }) { Text("Today") }
        IconButton(onClick = vm::nextDay, enabled = date.isBefore(today)) { Icon(Icons.Filled.KeyboardArrowRight, "Next day") }
    }
}

@Composable
private fun TrackingBar(s: ResultsState, liveTracking: Boolean, refreshSeconds: Int, onRefresh: () -> Unit) {
    val open = ResultsViewModel.marketOpen()
    Row(
        Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp)
            .background(OD.Surface, RoundedCornerShape(10.dp)).padding(horizontal = 10.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        val dot = when {
            s.trackError != null -> OD.Red
            liveTracking && open -> OD.Green
            else -> OD.Muted
        }
        Text("●", color = dot, fontSize = 12.sp)
        Column(Modifier.weight(1f).padding(start = 6.dp)) {
            Text(
                when {
                    !liveTracking -> "Live tracking off (Settings)"
                    open -> "Live tracking every ${refreshSeconds}s"
                    else -> "Market closed - prices refresh on demand"
                },
                fontSize = 12.sp, color = OD.Text,
            )
            Text(
                s.trackError ?: "Last update: ${timeText(s.lastUpdate)}",
                fontSize = 11.sp, color = if (s.trackError != null) OD.Red else OD.Muted, maxLines = 2,
            )
        }
        IconButton(onClick = onRefresh, enabled = !s.polling) { Icon(Icons.Filled.Refresh, "Refresh prices") }
    }
}

@Composable
private fun ScanHeader(scan: ScanResult, onReport: () -> Unit) {
    Surface(color = OD.Surface2, shape = RoundedCornerShape(12.dp), modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Pill("${tfLabel(scan.timeframe)} scan", OD.timeframe(scan.timeframe), filled = true)
                Text(scan.generated.atZoneSameInstant(IST).format(hmFmt) + " IST", color = OD.Text, fontWeight = FontWeight.SemiBold)
                Text("· ${scan.seconds.toInt()}s", color = OD.Muted, fontSize = 12.sp)
                Box(Modifier.weight(1f))
                OutlinedButton(onClick = onReport, contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 10.dp)) {
                    Text("report.txt", fontSize = 12.sp)
                }
            }
            Text(
                scan.verdict.joinToString("  ·  "),
                color = if (scan.tradeFound) OD.Green else OD.Yellow, fontWeight = FontWeight.Bold, fontSize = 13.sp,
            )
            scan.verdictSub?.takeIf { it.isNotBlank() }?.let { Text(it, color = OD.Muted, fontSize = 12.sp) }
            val reg = scan.regimeWords.firstOrNull() ?: scan.regime ?: "?"
            val regColor = when {
                scan.regime?.contains("BULL") == true -> OD.Green
                scan.regime?.contains("BEAR") == true -> OD.Red
                else -> OD.Yellow
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                Pill("NIFTY: $reg", regColor)
                if (scan.funnel.size == 4) {
                    Text("${scan.funnel[0]} → ${scan.funnel[1]} → ${scan.funnel[2]} → ${scan.funnel[3]} shortlisted",
                        color = OD.Muted, fontSize = 11.sp)
                }
            }
            if (!scan.derivativesChecked) {
                Text(scan.derivProblem ?: "Futures/option checks were skipped.", color = OD.Yellow, fontSize = 11.sp)
            }
        }
    }
}

@Composable
private fun CandidateCard(cd: Candidate, scan: ScanResult, quotes: Map<String, Quote>, t: TrackState?, today: Boolean) {
    var expanded by rememberSaveable("${scan.id}#${cd.rank}") { mutableStateOf(false) }
    val stateColor = OD.state(cd.state)
    val status = ResultsViewModel.status(cd, t)
    val trackKey = cd.trackKey
    val q = trackKey?.let { quotes[it] }
    val live = q?.last ?: t?.last
    val tick = when {
        q == null || q.last == q.prev -> Color.Transparent
        q.last > q.prev -> OD.Green.copy(alpha = 0.18f)
        else -> OD.Red.copy(alpha = 0.18f)
    }
    val flash by animateColorAsState(tick, tween(600), label = "flash")

    Card(
        Modifier.fillMaxWidth().clickable { expanded = !expanded },
        colors = CardDefaults.cardColors(containerColor = OD.Surface),
        shape = RoundedCornerShape(12.dp),
    ) {
        Row(Modifier.height(IntrinsicSize.Min)) {
            Box(Modifier.width(5.dp).fillMaxHeight().background(stateColor))
            Column(Modifier.weight(1f).background(flash).padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                // line 1: rank, stock, action, state, score
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("#${cd.rank}", color = OD.Muted, fontSize = 12.sp)
                    Text(cd.symbol, fontWeight = FontWeight.Bold, fontSize = 17.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Pill(cd.action, OD.side(cd.isLong), filled = true)
                    Pill(cd.state, stateColor)
                    Box(Modifier.weight(1f))
                    Text("Score ${fmt(cd.techScore, 0)}", color = OD.Muted, fontSize = 12.sp)
                }
                // line 2: option + live price
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(cd.option ?: "No option passed the checks", fontFamily = FontFamily.Monospace, fontSize = 13.sp,
                            color = if (cd.option != null) OD.Gold else OD.Muted)
                        Text(cd.setup ?: "", color = OD.Muted, fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                    LivePrice(cd, live, status, today)
                }
                // underlying plan
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    LabeledValue("Price", fmt(cd.price))
                    LabeledValue("Entry", fmt(cd.entry))
                    LabeledValue("Stop", fmt(cd.stop), OD.Red)
                    LabeledValue("T1", fmt(cd.t1), OD.Green)
                    LabeledValue("T2", fmt(cd.t2), OD.Green)
                    LabeledValue("R:R", cd.rr?.let { "1:" + fmt(it, 2).trimEnd('0').trimEnd('.') } ?: "—",
                        if ((cd.rr ?: 0.0) >= 1.995) OD.Text else OD.Red)
                }
                if (cd.option != null) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        LabeledValue("Opt LTP@scan", fmt(cd.optLtp))
                        LabeledValue("Opt entry", fmt(cd.optEntry))
                        LabeledValue("Opt stop", fmt(cd.optStop), OD.Red)
                        LabeledValue("Opt T1", fmt(cd.optT1), OD.Green)
                        LabeledValue("Opt T2", fmt(cd.optT2), OD.Green)
                    }
                }
                if (cd.reasons.isNotEmpty() && cd.state != "TRIGGERED" && cd.state != "READY") {
                    Text("Why not: " + cd.reasons.first(), color = OD.Yellow, fontSize = 12.sp, maxLines = if (expanded) 5 else 1,
                        overflow = TextOverflow.Ellipsis)
                }
                if (expanded) Details(cd, t)
            }
        }
    }
}

@Composable
private fun LivePrice(cd: Candidate, live: Double?, status: TrackStatus, today: Boolean) {
    val lv = ResultsViewModel.levels(cd)
    val color = when (status) {
        TrackStatus.T1_HIT, TrackStatus.T2_HIT, TrackStatus.ABOVE_ENTRY -> OD.Green
        TrackStatus.SL_HIT, TrackStatus.BELOW_ENTRY -> OD.Red
        TrackStatus.NONE -> OD.Muted
    }
    val entry = lv?.entry
    val change = if (live != null && lv != null && entry != null && entry != 0.0) (live - entry) / entry * 100 * (if (lv.up) 1 else -1) else null
    Column(horizontalAlignment = Alignment.End) {
        Text(if (live != null) fmt(live) else if (today) "…" else "—", color = color, fontWeight = FontWeight.Bold,
            fontSize = 17.sp, fontFamily = FontFamily.Monospace)
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.CenterVertically) {
            if (change != null) Text(pct(change), color = color, fontSize = 11.sp)
            when (status) {
                TrackStatus.T2_HIT -> Pill("T2 HIT", OD.Green, filled = true)
                TrackStatus.T1_HIT -> Pill("T1 HIT", OD.Green, filled = true)
                TrackStatus.SL_HIT -> Pill("SL HIT", OD.Red, filled = true)
                else -> {}
            }
        }
    }
}

@Composable
private fun Details(cd: Candidate, t: TrackState?) {
    HorizontalDivider(color = OD.Line)
    Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
        if (cd.option != null) {
            KeyValueRow("Expiry / square off by", "${cd.expiry ?: "—"}  /  ${cd.squareOffBy ?: "—"}")
            KeyValueRow("IV · Delta", "${fmt(cd.iv, 1)}%  ·  ${cd.delta?.let { String.format(Locale.US, "%.2f", it) } ?: "—"}")
            KeyValueRow("OI · Volume (lots)", "${fmt(cd.oiLots, 0)}  ·  ${fmt(cd.volLots, 0)}")
            KeyValueRow("Spread · Strike score", "${fmt(cd.spreadPct)}%  ·  ${fmt(cd.strikeScore, 1)}")
            KeyValueRow("Option R:R (after theta)", cd.optRr?.let { "1:" + fmt(it) } ?: "—")
            KeyValueRow("Lots (Kelly) · lot size", "${cd.lots ?: "—"}  ·  ${cd.lotSize ?: "—"}")
        }
        KeyValueRow("Derivatives", cd.derivatives ?: "not checked",
            when (cd.derivatives) { "CONFIRMS" -> OD.Green; "CONFLICTS" -> OD.Red; else -> OD.Text })
        KeyValueRow("Day change · Rel. strength", "${pct(cd.dayChgPct)}  ·  ${fmt(cd.relStrength, 0)}")
        KeyValueRow("T3 · holding days", "${fmt(cd.t3)}  ·  ${cd.holdDays ?: "—"}")
        KeyValueRow("Sector", cd.sector ?: "—")
        if (t != null) {
            KeyValueRow("Tracked first · high · low", "${fmt(t.first)} · ${fmt(t.high)} · ${fmt(t.low)}")
            t.hitT1At?.let { KeyValueRow("T1 hit at", timeText(it), OD.Green) }
            t.hitT2At?.let { KeyValueRow("T2 hit at", timeText(it), OD.Green) }
            t.hitSlAt?.let { KeyValueRow("Stop hit at", timeText(it), OD.Red) }
        }
        if (cd.reasons.size > 1) {
            Text("All reasons:", color = OD.Muted, fontSize = 11.sp)
            cd.reasons.forEach { Text("• $it", color = OD.Yellow, fontSize = 12.sp) }
        }
        Text("Entry/Stop/Targets of the stock are UNDERLYING prices; option levels are model estimates. Not investment advice.",
            color = OD.Muted, fontSize = 10.sp)
    }
}

@Composable
private fun ReportDialog(title: String, text: String, onClose: () -> Unit) {
    val ctx = LocalContext.current
    Dialog(onDismissRequest = onClose, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Surface(Modifier.fillMaxSize(), color = OD.Bg) {
            Column {
                TopAppBar(
                    title = { Text(title, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                    navigationIcon = { TextButton(onClick = onClose) { Text("Close") } },
                    actions = {
                        TextButton(onClick = {
                            val send = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
                            ctx.startActivity(Intent.createChooser(send, "Share report.txt"))
                        }) { Text("Share") }
                    },
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = OD.Surface),
                )
                Box(
                    Modifier.fillMaxSize().verticalScroll(rememberScrollState()).horizontalScroll(rememberScrollState()).padding(10.dp),
                ) {
                    Text(text, fontFamily = FontFamily.Monospace, fontSize = 10.sp, color = OD.Text, softWrap = false, lineHeight = 13.sp)
                }
            }
        }
    }
}
