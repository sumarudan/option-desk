package com.optiondesk.app.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File
import java.time.LocalDate
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter

val IST: ZoneId = ZoneId.of("Asia/Kolkata")
fun todayIst(): LocalDate = LocalDate.now(IST)

val TIMEFRAMES = listOf("15min" to "15 mins", "30min" to "30 mins", "1hour" to "1 hr", "1day" to "1 day")
fun tfLabel(key: String) = TIMEFRAMES.firstOrNull { it.first == key }?.second ?: key

data class Candidate(
    val rank: Int, val symbol: String, val sector: String?, val side: String, val action: String, val state: String,
    val techScore: Double?, val finalScore: Double?, val relStrength: Double?, val price: Double?, val dayChgPct: Double?,
    val setup: String?, val entry: Double?, val stop: Double?, val t1: Double?, val t2: Double?, val t3: Double?,
    val rr: Double?, val holdDays: Int?, val underlyingKey: String?, val lotSize: Int?,
    val option: String?, val optionKey: String?, val strike: Double?, val optionType: String?, val expiry: String?,
    val squareOffBy: String?, val optLtp: Double?, val optEntry: Double?, val optStop: Double?, val optT1: Double?,
    val optT2: Double?, val optT3: Double?, val optRr: Double?, val iv: Double?, val delta: Double?,
    val oiLots: Double?, val volLots: Double?, val spreadPct: Double?, val strikeScore: Double?,
    val derivatives: String?, val lots: Int?, val reasons: List<String>,
) {
    val isLong get() = side == "LONG"
    /** The instrument whose live price is tracked: the chosen option, else the stock itself. */
    val trackKey get() = optionKey ?: underlyingKey

    companion object {
        fun from(o: JSONObject) = Candidate(
            rank = o.optInt("rank"), symbol = o.optString("symbol"), sector = o.str("sector"), side = o.optString("side"),
            action = o.optString("action"), state = o.optString("state"), techScore = o.dbl("tech_score"),
            finalScore = o.dbl("final_score"), relStrength = o.dbl("rel_strength"), price = o.dbl("price"),
            dayChgPct = o.dbl("day_chg_pct"), setup = o.str("setup"), entry = o.dbl("entry"), stop = o.dbl("stop"),
            t1 = o.dbl("t1"), t2 = o.dbl("t2"), t3 = o.dbl("t3"), rr = o.dbl("rr"), holdDays = o.int("hold_days"),
            underlyingKey = o.str("underlying_key"), lotSize = o.int("lot_size"), option = o.str("option"),
            optionKey = o.str("option_key"), strike = o.dbl("strike"), optionType = o.str("option_type"),
            expiry = o.str("expiry"), squareOffBy = o.str("square_off_by"), optLtp = o.dbl("opt_ltp"),
            optEntry = o.dbl("opt_entry"), optStop = o.dbl("opt_stop"), optT1 = o.dbl("opt_t1"), optT2 = o.dbl("opt_t2"),
            optT3 = o.dbl("opt_t3"), optRr = o.dbl("opt_rr"), iv = o.dbl("iv"), delta = o.dbl("delta"),
            oiLots = o.dbl("oi_lots"), volLots = o.dbl("vol_lots"), spreadPct = o.dbl("spread_pct"),
            strikeScore = o.dbl("strike_score"), derivatives = o.str("derivatives"), lots = o.int("lots"),
            reasons = o.optJSONArray("reasons")?.let { a -> (0 until a.length()).map { a.optString(it) } } ?: emptyList(),
        )
    }
}

data class ScanResult(
    val id: String, val timeframe: String, val generated: OffsetDateTime, val date: LocalDate, val seconds: Double,
    val reportTxt: String, val verdict: List<String>, val verdictSub: String?, val regime: String?,
    val regimeWords: List<String>, val funnel: List<Int>, val derivativesChecked: Boolean, val derivProblem: String?,
    val notes: List<String>, val candidates: List<Candidate>, val scriptVersion: String?,
) {
    val tradeFound get() = verdict.firstOrNull() == "TRADE FOUND"

    companion object {
        fun from(id: String, o: JSONObject): ScanResult {
            fun strings(k: String) = o.optJSONArray(k)?.let { a -> (0 until a.length()).map { a.optString(it) } } ?: emptyList()
            val gen = OffsetDateTime.parse(o.getString("generated"))
            return ScanResult(
                id = id, timeframe = o.optString("timeframe"), generated = gen,
                date = gen.atZoneSameInstant(IST).toLocalDate(), seconds = o.optDouble("seconds", 0.0),
                reportTxt = o.optString("report_txt"), verdict = strings("verdict"), verdictSub = o.str("verdict_sub"),
                regime = o.str("regime"), regimeWords = strings("regime_words"),
                funnel = o.optJSONArray("funnel")?.let { a -> (0 until a.length()).map { a.optInt(it) } } ?: emptyList(),
                derivativesChecked = o.optBoolean("derivatives_checked"), derivProblem = o.str("deriv_problem"),
                notes = strings("notes"),
                candidates = o.optJSONArray("candidates")?.let { a -> (0 until a.length()).map { Candidate.from(a.getJSONObject(it)) } }
                    ?: emptyList(),
                scriptVersion = o.str("script_version"),
            )
        }
    }
}

/** Live-tracking state of one instrument for one day (sticky target / stop hits). */
data class TrackState(
    val key: String, val first: Double, val last: Double, val prev: Double, val high: Double, val low: Double,
    val updatedAt: Long, val hitT1At: Long? = null, val hitT2At: Long? = null, val hitSlAt: Long? = null,
) {
    fun toJson(): JSONObject = JSONObject().put("first", first).put("last", last).put("prev", prev).put("high", high)
        .put("low", low).put("updatedAt", updatedAt).put("hitT1At", hitT1At ?: JSONObject.NULL)
        .put("hitT2At", hitT2At ?: JSONObject.NULL).put("hitSlAt", hitSlAt ?: JSONObject.NULL)

    companion object {
        fun from(key: String, o: JSONObject) = TrackState(
            key, o.optDouble("first"), o.optDouble("last"), o.optDouble("prev"), o.optDouble("high"), o.optDouble("low"),
            o.optLong("updatedAt"), o.lng("hitT1At"), o.lng("hitT2At"), o.lng("hitSlAt"),
        )
    }
}

private fun JSONObject.str(k: String): String? = if (!has(k) || isNull(k)) null else optString(k)
private fun JSONObject.dbl(k: String): Double? = if (!has(k) || isNull(k)) null else optDouble(k).takeUnless { it.isNaN() }
private fun JSONObject.int(k: String): Int? = if (!has(k) || isNull(k)) null else optInt(k)
private fun JSONObject.lng(k: String): Long? = if (!has(k) || isNull(k)) null else optLong(k)

/**
 * Scan history on disk, one folder per day:
 *   <folder>/history/2026-12-03/101502_1hour.json   (one scan result)
 *   <folder>/history/2026-12-03/tracking.json       (live prices / hits for that day)
 * stock60's own output stays in <folder>/runs/<timeframe>/<yyyymmdd_hhmm>/ (report.txt, report.html, csv ...).
 */
class ScanStore(private val folder: () -> File) {
    private val _version = MutableStateFlow(0)
    /** Bumped whenever a scan is saved, so screens can reload. */
    val version: StateFlow<Int> = _version.asStateFlow()
    private val dayFmt = DateTimeFormatter.ISO_LOCAL_DATE
    private val idFmt = DateTimeFormatter.ofPattern("HHmmss")

    private fun historyDir() = File(folder(), "history")
    private fun dayDir(d: LocalDate) = File(historyDir(), d.format(dayFmt))

    suspend fun save(result: JSONObject): ScanResult = withContext(Dispatchers.IO) {
        val gen = OffsetDateTime.parse(result.getString("generated")).atZoneSameInstant(IST)
        val dir = dayDir(gen.toLocalDate()).apply { mkdirs() }
        var name = "${gen.format(idFmt)}_${result.getString("timeframe")}"
        var f = File(dir, "$name.json")
        var n = 1
        while (f.exists()) { f = File(dir, "${name}_${n++}.json") }
        name = f.nameWithoutExtension
        writeAtomic(f, result.toString(1))
        _version.value++
        ScanResult.from("${gen.toLocalDate()}/$name", result)
    }

    suspend fun dates(): List<LocalDate> = withContext(Dispatchers.IO) {
        historyDir().listFiles()?.filter { it.isDirectory }
            ?.mapNotNull { runCatching { LocalDate.parse(it.name, dayFmt) }.getOrNull() }
            ?.filter { d -> dayDir(d).listFiles()?.any { it.name.endsWith(".json") && it.name != TRACKING } == true }
            ?.sortedDescending() ?: emptyList()
    }

    suspend fun load(day: LocalDate): List<ScanResult> = withContext(Dispatchers.IO) {
        dayDir(day).listFiles()?.filter { it.name.endsWith(".json") && it.name != TRACKING }
            ?.mapNotNull { f -> runCatching { ScanResult.from("$day/${f.nameWithoutExtension}", JSONObject(f.readText())) }.getOrNull() }
            ?.sortedByDescending { it.generated } ?: emptyList()
    }

    suspend fun readReport(path: String): String = withContext(Dispatchers.IO) {
        val f = File(path)
        val root = folder().canonicalFile
        if (!f.canonicalPath.startsWith(root.path + File.separator)) return@withContext "report.txt is outside the Option Desk folder."
        if (!f.exists()) "report.txt not found:\n$path\n\n(the folder may have been moved or cleaned)" else f.readText()
    }

    suspend fun loadTracking(day: LocalDate): Map<String, TrackState> = withContext(Dispatchers.IO) {
        val f = File(dayDir(day), TRACKING)
        if (!f.exists()) return@withContext emptyMap()
        runCatching {
            val o = JSONObject(f.readText())
            o.keys().asSequence().associateWith { TrackState.from(it, o.getJSONObject(it)) }
        }.getOrDefault(emptyMap())
    }

    suspend fun saveTracking(day: LocalDate, map: Map<String, TrackState>) = withContext(Dispatchers.IO) {
        val o = JSONObject()
        map.forEach { (k, v) -> o.put(k, v.toJson()) }
        dayDir(day).mkdirs()
        writeAtomic(File(dayDir(day), TRACKING), o.toString())
    }

    /** Deletes stock60's cache (instrument master, OHLCV, chain snapshots). History is kept. */
    suspend fun clearEngineCache(): Long = withContext(Dispatchers.IO) {
        val dir = File(folder(), "engine/cache")
        val size = dir.walkBottomUp().filter { it.isFile }.sumOf { it.length() }
        dir.deleteRecursively()
        size
    }

    private fun writeAtomic(f: File, text: String) {
        val tmp = File(f.parentFile, f.name + ".tmp")
        tmp.writeText(text)
        if (!tmp.renameTo(f)) { f.delete(); tmp.renameTo(f) }
    }

    companion object {
        private const val TRACKING = "tracking.json"
    }
}
