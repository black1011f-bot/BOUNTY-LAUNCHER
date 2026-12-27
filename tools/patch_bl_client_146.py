#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.43 test patch: keyboard panning, thermal protection and offline session history."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = JAVA / rel
    if not p.is_file():
        raise SystemExit("Missing Android source: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, data):
    p = JAVA / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data, encoding="utf-8")

def ensure_import(src, name):
    line = "import " + name
    if line in src:
        return src
    end = src.find("\n")
    if end < 0:
        raise SystemExit("Package declaration missing while importing " + name)
    return src[:end + 1] + "\n" + line + "\n" + src[end + 1:]

def replace_once(src, old, new, label):
    n = src.count(old)
    if n == 0 and new in src:
        return src
    if n != 1:
        raise SystemExit(f"{label}: expected one anchor, found {n}")
    return src.replace(old, new, 1)

# A. Local-only session history. JSON file lives in app-private storage and works offline.
stats_source = r'''package com.israadev.nuxlauncher.core.settings

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import kotlin.math.max

data class BLSessionRecord(
    val startedAt: Long,
    val endedAt: Long,
    val durationMs: Long,
    val version: String,
    val instance: String,
    val result: String
)

data class BLSessionSummary(
    val totalPlayTimeMs: Long,
    val sessionCount: Int,
    val byVersion: Map<String, Long>,
    val recent: List<BLSessionRecord>,
    val activeSince: Long?
)

object BLSessionStats {
    private const val FILE_NAME = "bl_session_history.json"
    private const val MAX_RECORDS = 100
    private val lock = Any()

    private fun file(context: Context) = File(context.filesDir, FILE_NAME)

    private fun readRoot(context: Context): JSONObject = try {
        val f = file(context)
        if (f.isFile) JSONObject(f.readText()) else JSONObject()
    } catch (_: Throwable) {
        JSONObject()
    }

    private fun writeRoot(context: Context, root: JSONObject) {
        val target = file(context)
        val temp = File(context.filesDir, "$FILE_NAME.tmp")
        temp.writeText(root.toString())
        if (target.exists() && !target.delete()) throw IllegalStateException("Cannot replace session history")
        if (!temp.renameTo(target)) {
            temp.copyTo(target, overwrite = true)
            temp.delete()
        }
    }

    private fun append(root: JSONObject, record: JSONObject) {
        val old = root.optJSONArray("sessions") ?: JSONArray()
        val next = JSONArray()
        next.put(record)
        for (i in 0 until minOf(old.length(), MAX_RECORDS - 1)) next.put(old.getJSONObject(i))
        root.put("sessions", next)
    }

    fun startSession(context: Context, startedAt: Long, instance: String, version: String) {
        synchronized(lock) {
            val root = readRoot(context)
            val previous = root.optJSONObject("active")
            if (previous != null) {
                val start = previous.optLong("startedAt", startedAt)
                val end = max(start, startedAt)
                append(root, JSONObject()
                    .put("startedAt", start).put("endedAt", end)
                    .put("durationMs", max(0L, end - start))
                    .put("version", previous.optString("version", "Unknown"))
                    .put("instance", previous.optString("instance", "Minecraft"))
                    .put("result", "interrupted"))
            }
            root.put("active", JSONObject()
                .put("startedAt", startedAt)
                .put("version", version.ifBlank { "Unknown" })
                .put("instance", instance.ifBlank { "Minecraft" }))
            writeRoot(context, root)
        }
    }

    fun finishSession(context: Context, endedAt: Long, result: String) {
        synchronized(lock) {
            val root = readRoot(context)
            val active = root.optJSONObject("active") ?: return
            val start = active.optLong("startedAt", endedAt)
            val end = max(start, endedAt)
            append(root, JSONObject()
                .put("startedAt", start).put("endedAt", end)
                .put("durationMs", max(0L, end - start))
                .put("version", active.optString("version", "Unknown"))
                .put("instance", active.optString("instance", "Minecraft"))
                .put("result", result))
            root.remove("active")
            writeRoot(context, root)
        }
    }

    fun load(context: Context): BLSessionSummary {
        synchronized(lock) {
            val root = readRoot(context)
            val sessions = root.optJSONArray("sessions") ?: JSONArray()
            val records = ArrayList<BLSessionRecord>(sessions.length())
            val totals = linkedMapOf<String, Long>()
            var total = 0L
            for (i in 0 until sessions.length()) {
                val item = sessions.optJSONObject(i) ?: continue
                val duration = item.optLong("durationMs", 0L).coerceAtLeast(0L)
                val version = item.optString("version", "Unknown").ifBlank { "Unknown" }
                val record = BLSessionRecord(
                    item.optLong("startedAt", 0L),
                    item.optLong("endedAt", 0L),
                    duration,
                    version,
                    item.optString("instance", "Minecraft"),
                    item.optString("result", "unknown")
                )
                records += record
                total += duration
                totals[version] = (totals[version] ?: 0L) + duration
            }
            val active = root.optJSONObject("active")?.optLong("startedAt")
            if (active != null && active > 0L) total += (System.currentTimeMillis() - active).coerceAtLeast(0L)
            return BLSessionSummary(total, records.size, totals.toList().sortedByDescending { it.second }.toMap(), records.take(6), active)
        }
    }

    fun formatDuration(ms: Long): String {
        val minutes = (ms.coerceAtLeast(0L) / 60000L)
        val hours = minutes / 60L
        val days = hours / 24L
        return when {
            days > 0 -> "${days} д ${hours % 24} ч"
            hours > 0 -> "${hours} ч ${minutes % 60} мин"
            else -> "${minutes} мин"
        }
    }
}
'''
write("core/settings/BLSessionStats.kt", stats_source)

# B. A compact history card in the existing BL-Features screen.
screen = read("ui/screens/BLFeaturesScreen.kt")
screen = ensure_import(screen, "com.israadev.nuxlauncher.core.settings.BLSessionStats")
screen = ensure_import(screen, "com.israadev.nuxlauncher.core.settings.BLSessionSummary")
screen = ensure_import(screen, "androidx.compose.runtime.mutableStateOf")
screen = ensure_import(screen, "androidx.compose.runtime.getValue")
screen = ensure_import(screen, "androidx.compose.runtime.setValue")
screen = replace_once(
    screen,
    '    val config by BLFeaturePrefs.settings.collectAsState()\n',
    '    val config by BLFeaturePrefs.settings.collectAsState()\n    var sessionSummary by remember { mutableStateOf(BLSessionStats.load(context)) }\n    LaunchedEffect(context) { sessionSummary = BLSessionStats.load(context) }\n',
    "session stats state"
)
screen = replace_once(
    screen,
    '            FeatureSectionHeader("СИНХРОНИЗАЦИЯ",',
    '            FeatureSectionHeader("ИСТОРИЯ ИГРЫ", "Локальная статистика устройства. Работает без аккаунта и серверов.")\n            SessionStatsCard(sessionSummary)\n\n            FeatureSectionHeader("СИНХРОНИЗАЦИЯ",',
    "session stats screen section"
)
if "private fun SessionStatsCard(" not in screen:
    screen += r'''

@Composable
private fun SessionStatsCard(summary: BLSessionSummary) {
    GlassCard {
        Text("Всего в игре", color = BLFeatureColors.Secondary, fontSize = 10.sp)
        Text(
            BLSessionStats.formatDuration(summary.totalPlayTimeMs),
            color = BLFeatureColors.Primary,
            fontSize = 25.sp,
            fontWeight = FontWeight.ExtraBold
        )
        Text(
            "${summary.sessionCount} завершённых сессий" + if (summary.activeSince != null) " · сейчас идёт игра" else "",
            color = BLFeatureColors.Secondary,
            fontSize = 10.sp
        )
        if (summary.byVersion.isNotEmpty()) {
            Text("ПО ВЕРСИЯМ", color = BLFeatureColors.Secondary, fontSize = 9.sp, fontWeight = FontWeight.Bold)
            summary.byVersion.entries.take(6).forEach { (version, millis) ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("Minecraft $version", color = BLFeatureColors.Primary, fontSize = 10.sp)
                    Text(BLSessionStats.formatDuration(millis), color = BLFeatureColors.Secondary, fontSize = 10.sp)
                }
            }
        }
        if (summary.recent.isNotEmpty()) {
            Text("ПОСЛЕДНИЕ СЕССИИ", color = BLFeatureColors.Secondary, fontSize = 9.sp, fontWeight = FontWeight.Bold)
            summary.recent.take(5).forEach { record ->
                Column(verticalArrangement = Arrangement.spacedBy(1.dp)) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Text("${record.version} · ${record.instance}", color = BLFeatureColors.Primary, fontSize = 10.sp, maxLines = 1)
                        Text(BLSessionStats.formatDuration(record.durationMs), color = BLFeatureColors.Secondary, fontSize = 10.sp)
                    }
                    Text(
                        when (record.result) {
                            "normal" -> "Завершена"
                            "crash" -> "Аварийное завершение"
                            "interrupted" -> "Прерванная сессия"
                            else -> "Завершение: ${record.result}"
                        },
                        color = BLFeatureColors.Secondary.copy(alpha = 0.75f),
                        fontSize = 9.sp
                    )
                }
            }
        } else {
            Text("История появится после первой игровой сессии.", color = BLFeatureColors.Secondary, fontSize = 10.sp)
        }
        Text(
            "Данные хранятся только в памяти приложения. Никакой синхронизации или серверной базы.",
            color = BLFeatureColors.Secondary.copy(alpha = 0.75f),
            fontSize = 9.sp,
            lineHeight = 12.sp
        )
    }
}
'''
write("ui/screens/BLFeaturesScreen.kt", screen)

# C. Keyboard Panning: move only the game render surface upward by half the visible IME height.
game = read("GameActivity.kt")
for imp in (
    "androidx.compose.foundation.layout.WindowInsets",
    "androidx.compose.foundation.layout.ime",
    "androidx.compose.foundation.layout.offset",
    "androidx.compose.ui.unit.IntOffset",
    "android.os.PowerManager",
    "com.israadev.nuxlauncher.core.models.LauncherSettings",
    "com.israadev.nuxlauncher.core.settings.BLSessionStats",
):
    game = ensure_import(game, imp)

game = replace_once(
    game,
    '    var isKeyboardRequested by remember { mutableStateOf(false) }\n',
    '    var isKeyboardRequested by remember { mutableStateOf(false) }\n    val imeBottomPx = WindowInsets.ime.getBottom(LocalDensity.current)\n',
    "IME inset state"
)
game = replace_once(
    game,
    '            modifier = Modifier.fillMaxSize()\n        )\n\n        if (isCustomGuiEditorActive)',
    '            modifier = Modifier.fillMaxSize().offset {\n                IntOffset(0, if (isKeyboardRequested && imeBottomPx > 0) -(imeBottomPx / 2) else 0)\n            }\n        )\n\n        if (isCustomGuiEditorActive)',
    "Keyboard Panning game surface"
)

# D. Offline session tracking hooks in the game process.
game = replace_once(
    game,
    '        mcVersion = intent.getStringExtra(EXTRA_MC_VERSION) ?: "Unknown"\n',
    '        mcVersion = intent.getStringExtra(EXTRA_MC_VERSION) ?: "Unknown"\n        try { BLSessionStats.startSession(this, sessionStartTime, instanceName, mcVersion) } catch (e: Throwable) { LoggerBridge.append("[Session Stats] start failed: ${e.message}") }\n',
    "session start hook"
)
game = replace_once(
    game,
    '        val isNormalExit = isManualExit || (exitCode == 0 && !isSignal)\n',
    '        val isNormalExit = isManualExit || (exitCode == 0 && !isSignal)\n        try { BLSessionStats.finishSession(this, System.currentTimeMillis(), if (isNormalExit) "normal" else "crash") } catch (e: Throwable) { LoggerBridge.append("[Session Stats] finish failed: ${e.message}") }\n',
    "session finish hook"
)

# E. Add transient settings update so thermal protection never overwrites user preferences on disk.
settings_path = JAVA / "core/settings/SettingsManager.kt"
settings = settings_path.read_text(encoding="utf-8")
if "fun updateTransientSettings(" not in settings:
    settings = replace_once(
        settings,
        '    fun updateSettings(context: Context, newSettings: LauncherSettings) {\n',
        '    /** Temporary in-memory override; intentionally does not write settings.json. */\n    fun updateTransientSettings(transform: (LauncherSettings) -> LauncherSettings) {\n        _settings.value = transform(_settings.value)\n    }\n\n    fun updateSettings(context: Context, newSettings: LauncherSettings) {\n',
        "transient settings API"
    )
settings_path.write_text(settings, encoding="utf-8")

# F. Thermal guard: on Android 10+, reduce render resolution at SEVERE/CRITICAL and restore exact baseline.
game = replace_once(
    game,
    '    private var gameLogArchived = false\n',
    '    private var gameLogArchived = false\n    private var thermalPowerManager: PowerManager? = null\n    private var thermalListener: PowerManager.OnThermalStatusChangedListener? = null\n    private var thermalBaselineSettings: LauncherSettings? = null\n    private var thermalAppliedRatio: Int = -1\n',
    "thermal state fields"
)
thermal_methods = r'''
    private fun installThermalProtection() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return
        val manager = getSystemService(Context.POWER_SERVICE) as? PowerManager ?: return
        val listener = PowerManager.OnThermalStatusChangedListener { status ->
            runOnUiThread { applyThermalProtection(status) }
        }
        thermalPowerManager = manager
        thermalListener = listener
        try {
            manager.addThermalStatusListener(mainExecutor, listener)
            applyThermalProtection(manager.currentThermalStatus)
            LoggerBridge.append("[Thermal Guard] Android thermal monitoring enabled")
        } catch (error: Throwable) {
            LoggerBridge.append("[Thermal Guard] unavailable: ${error.message}")
        }
    }

    private fun applyThermalProtection(status: Int) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return
        if (status >= PowerManager.THERMAL_STATUS_SEVERE) {
            val baseline = thermalBaselineSettings ?: SettingsManager.settings.value.also { thermalBaselineSettings = it }
            val target = if (status >= PowerManager.THERMAL_STATUS_CRITICAL) 65 else 75
            val ratio = minOf(baseline.resolutionRatio.coerceIn(40, 125), target)
            if (thermalAppliedRatio == ratio) return
            thermalAppliedRatio = ratio
            SettingsManager.updateTransientSettings {
                it.copy(resolutionRatio = ratio, customResolution = false)
            }
            pushResolutionToSurface("Thermal Guard ${ratio}%")
            LoggerBridge.append("[Thermal Guard] device hot (status=$status), temporary render scale ${ratio}%")
        } else if (status <= PowerManager.THERMAL_STATUS_MODERATE && thermalBaselineSettings != null) {
            val restore = thermalBaselineSettings ?: return
            thermalBaselineSettings = null
            thermalAppliedRatio = -1
            SettingsManager.updateTransientSettings { restore }
            pushResolutionToSurface("Thermal Guard restored")
            LoggerBridge.append("[Thermal Guard] temperature normalized, original graphics settings restored")
        }
    }

    private fun releaseThermalProtection() {
        val manager = thermalPowerManager
        val listener = thermalListener
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q && manager != null && listener != null) {
            try { manager.removeThermalStatusListener(listener) } catch (_: Throwable) {}
        }
        thermalListener = null
        thermalPowerManager = null
        thermalBaselineSettings?.let { baseline ->
            try {
                SettingsManager.updateTransientSettings { baseline }
            } catch (_: Throwable) {}
        }
        thermalBaselineSettings = null
        thermalAppliedRatio = -1
    }

'''
if "private fun installThermalProtection()" not in game:
    anchor = '    /** Skala persen dari menu dalam game.'
    pos = game.find(anchor)
    if pos < 0:
        raise SystemExit("Cannot find GameActivity resolution helper insertion point.")
    game = game[:pos] + thermal_methods + game[pos:]

game = replace_once(
    game,
    '        gameComposeView = composeView\n        setContentView(composeView)\n        applyImmersiveFullscreen()\n        applyDeviceDisplayProfile()\n',
    '        gameComposeView = composeView\n        setContentView(composeView)\n        applyImmersiveFullscreen()\n        applyDeviceDisplayProfile()\n        installThermalProtection()\n',
    "install thermal protection after game surface setup"
)
if "override fun onDestroy()" not in game:
    anchor = '    override fun onCreate(savedInstanceState: Bundle?) {\n'
    game = replace_once(
        game,
        anchor,
        '    override fun onDestroy() {\n        releaseThermalProtection()\n        super.onDestroy()\n    }\n\n' + anchor,
        "thermal listener cleanup"
    )
else:
    pattern = re.compile(r'(?m)^(    override fun onDestroy\(\) \{\n)')
    game, n = pattern.subn(r'\1        releaseThermalProtection()\n', game, count=1)
    if n != 1:
        raise SystemExit("Could not add thermal cleanup to existing onDestroy().")

write("GameActivity.kt", game)

# G. Version metadata for this test build.
version_file = ROOT / "BL_CLIENT_VERSION"
version_file.write_text("1.0.43\n", encoding="utf-8")
gradle_file = APP / "build.gradle.kts"
gradle = gradle_file.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)\d+\s*$", r"\g<1>1000043", gradle)
if count != 1:
    raise SystemExit("Expected exactly one Gradle versionCode assignment.")
gradle = gradle.replace('?: "1.0.42"', '?: "1.0.43"')
if '?: "1.0.43"' not in gradle:
    raise SystemExit("Gradle versionName fallback did not update to 1.0.43.")
gradle_file.write_text(gradle, encoding="utf-8")

# H. Guard checks fail fast rather than silently skipping a feature.
checks = {
    "GameActivity.kt": (
        "WindowInsets.ime.getBottom",
        "imeBottomPx / 2",
        "BLSessionStats.startSession",
        "BLSessionStats.finishSession",
        "installThermalProtection()",
        "THERMAL_STATUS_SEVERE",
        "updateTransientSettings",
    ),
    "core/settings/SettingsManager.kt": ("fun updateTransientSettings(",),
    "core/settings/BLSessionStats.kt": ("bl_session_history.json", "interrupted", "fun load("),
    "ui/screens/BLFeaturesScreen.kt": ("SessionStatsCard(sessionSummary)", "ПОСЛЕДНИЕ СЕССИИ", "без аккаунта и серверов"),
}
for rel, tokens in checks.items():
    data = read(rel)
    for token in tokens:
        if token not in data:
            raise SystemExit("Feature integration validation failed in " + rel + ": " + token)

print("BOUNTY CLIENT 1.0.43 TEST: Keyboard Panning, Android thermal protection with temporary in-memory render scaling, and offline per-version session history integrated.")

# Rebuild trigger: 1.0.43 test signing validation is branch-specific.
