#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: FPS Liquid Glass section and reliable cross-process settings sync."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required source is missing: {path}")
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def find_kotlin_call_bounds(source: str, marker: str):
    """Return (open_paren, close_paren) for a Kotlin call, ignoring comments and literals."""
    start = source.find(marker)
    if start < 0:
        return None
    opening = source.find("(", start + len(marker) - 1)
    if opening < 0:
        return None
    depth = 0
    i = opening
    state = "code"
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if source.startswith('"""', i):
                state = "raw"
                i += 3
                continue
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 2
                continue
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 2
                continue
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return opening, i
        elif state == "string":
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                state = "code"
        elif state == "raw":
            if source.startswith('"""', i):
                state = "code"
                i += 3
                continue
        elif state == "char":
            if ch == "\\":
                i += 2
                continue
            if ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 2
                continue
        i += 1
    return None


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Cannot add import to malformed Kotlin source.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


# ---------------------------------------------------------------------------
# 1) Separate the stretch/resolution controls from the FPS/performance controls.
# Both sections get one of the user's photos as a distinct blurred backdrop.
settings_path = JAVA / "ui/screens/SettingsScreen.kt"
s = require(settings_path)
if "FpsLiquidGlassSettingsGroup" not in s:
    s = replace_once(
        s,
        'AmberSectionLabel("Resolusi dan FPS")',
        'AmberSectionLabel("Растягивание и разрешение")',
        "stretch-section title"
    )
    s = replace_once(
        s,
        """                                // Kunci 60 Hz untuk layar 90/120 Hz.""",
        """                            }

                            FpsLiquidGlassSettingsGroup {
                                // Kunci 60 Hz untuk layar 90/120 Hz.""",
        "split FPS controls out of the stretch section"
    )

    helper_anchor = """/** Satu kelompok pengaturan: judul kecil + kartu panjang. Saat mencari, baris tampil sendiri-sendiri. */"""
    fps_helper = r'''
/**
 * FPS / performance controls. Uses the user's secondary wallpaper as a single blurred backdrop,
 * with a dark translucent glass surface and a slow moving reflection. Values and callbacks remain untouched.
 */
@Composable
private fun FpsLiquidGlassSettingsGroup(content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(20.dp)
    val shineTransition = rememberInfiniteTransition(label = "bounty-fps-glass")
    val shinePosition by shineTransition.animateFloat(
        initialValue = -0.45f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(6500, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "bounty-fps-glass-reflection"
    )

    Column(modifier = Modifier.fillMaxWidth()) {
        AmberSectionLabel("FPS и производительность")
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .shadow(22.dp, shape, clip = false)
                .clip(shape)
        ) {
            Image(
                painter = painterResource(R.drawable.bounty_background_secondary),
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier
                    .matchParentSize()
                    .blur(10.dp)
            )
            Box(
                modifier = Modifier
                    .matchParentSize()
                    .background(
                        Brush.verticalGradient(
                            listOf(
                                Color(0x71445D72),
                                Color(0xA0101D29),
                                Color(0xC70A121C)
                            )
                        )
                    )
            )
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(
                        Brush.verticalGradient(
                            listOf(
                                Color(0x711B3041),
                                Color(0x74111F2C),
                                Color(0x89101A25)
                            )
                        ),
                        shape
                    )
                    .drawBehind {
                        val x = size.width * shinePosition
                        drawRect(
                            brush = Brush.linearGradient(
                                colors = listOf(
                                    Color.Transparent,
                                    Color.White.copy(alpha = 0.082f),
                                    Color(0x387CC7E8),
                                    Color.Transparent
                                ),
                                start = androidx.compose.ui.geometry.Offset(x - size.width * 0.30f, 0f),
                                end = androidx.compose.ui.geometry.Offset(x + size.width * 0.18f, size.height)
                            )
                        )
                        drawLine(
                            color = Color.White.copy(alpha = 0.24f),
                            start = androidx.compose.ui.geometry.Offset(18.dp.toPx(), 1.dp.toPx()),
                            end = androidx.compose.ui.geometry.Offset(
                                (size.width - 18.dp.toPx()).coerceAtLeast(18.dp.toPx()),
                                1.dp.toPx()
                            ),
                            strokeWidth = 1.dp.toPx()
                        )
                    }
                    .border(
                        1.dp,
                        Brush.linearGradient(
                            listOf(
                                Color.White.copy(alpha = 0.52f),
                                Color(0xB28ED6F2),
                                Color.White.copy(alpha = 0.14f)
                            )
                        ),
                        shape
                    )
                    .padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(0.dp),
                content = content
            )
        }
    }
}

'''
    if s.count(helper_anchor) != 1:
        raise SystemExit("Cannot locate settings helper insertion point.")
    s = s.replace(helper_anchor, fps_helper + helper_anchor, 1)
    settings_path.write_text(s, encoding="utf-8")

s = require(settings_path)
for token in (
    'AmberSectionLabel("Растягивание и разрешение")',
    "FpsLiquidGlassSettingsGroup {",
    'AmberSectionLabel("FPS и производительность")',
    "R.drawable.bounty_background_secondary",
    'label = "bounty-fps-glass-reflection"',
):
    if token not in s:
        raise SystemExit(f"FPS Liquid Glass screen patch is incomplete: {token}")


# ---------------------------------------------------------------------------
# 2) Fix cross-process write scheduling. The old delayed write survived flush(),
# so an old launcher-process snapshot could run after the game process had
# written a newer settings.json. Keep a generation token and cancel the task
# while holding the same lock used by sync and disk writes.
manager_path = JAVA / "core/settings/SettingsManager.kt"
m = require(manager_path)
m = add_import(m, "java.util.concurrent.ScheduledFuture")
m = replace_once(
    m,
    """    private val writeScheduled = AtomicBoolean(false)
    @Volatile private var settingsFile: File? = null""",
    """    private val writeScheduled = AtomicBoolean(false)
    private var pendingWrite: ScheduledFuture<*>? = null
    private var writeGeneration = 0L
    @Volatile private var settingsFile: File? = null""",
    "settings writer generation fields"
)
m = replace_once(
    m,
    """    fun flush() {
        if (!initialized) return
        writeNow()
    }""",
    """    fun flush() {
        if (!initialized) return
        synchronized(writeLock) {
            // Invalidate and cancel any delayed task before flushing. Otherwise that old task can
            // write this process's stale in-memory snapshot after another process has updated the file.
            writeGeneration++
            pendingWrite?.cancel(false)
            pendingWrite = null
            writeScheduled.set(false)
            val file = settingsFile ?: return@synchronized
            writeNowLocked(file)
        }
    }""",
    "flush delayed-write cancellation"
)

# A shared helper applies per-instance overrides to freshly loaded global settings.
old_override = """    fun applyInstanceOverrides(ramMb: Int?, renderer: String?, resolutionRatio: Int?, jvmArgs: String?) {
        val cur = _settings.value
        if (ramMb == null && renderer == null && resolutionRatio == null && jvmArgs == null) {
            overrides = null
            baseline = null
            return
        }
        baseline = cur
        overrides = Overrides(ramMb, renderer, resolutionRatio, jvmArgs)
        _settings.value = cur.copy(
            ramMb = ramMb?.coerceAtLeast(512) ?: cur.ramMb,
            selectedRenderer = renderer?.takeIf { it.isNotBlank() } ?: cur.selectedRenderer,
            // Mode Hemat membatasi resolusi untuk semua game; resolusi khusus instance tidak boleh menembus batas itu.
            resolutionRatio = resolutionRatio?.coerceIn(40, 125)?.let { if (cur.powerSaverMode) PowerSaver.cappedResolution(it) else it }
                ?: cur.resolutionRatio,
            // Skala khusus instance menang atas ukuran kustom global (hanya untuk sesi ini).
            customResolution = if (resolutionRatio != null) false else cur.customResolution,
            customJvmArgs = jvmArgs ?: cur.customJvmArgs
        )
    }"""
new_override = """    private fun applyOverrides(s: LauncherSettings, o: Overrides): LauncherSettings = s.copy(
        ramMb = o.ramMb?.coerceAtLeast(512) ?: s.ramMb,
        selectedRenderer = o.renderer?.takeIf { it.isNotBlank() } ?: s.selectedRenderer,
        // Mode Hemat membatasi resolusi untuk semua game; resolusi khusus instance tidak boleh menembus batas itu.
        resolutionRatio = o.resolutionRatio?.coerceIn(40, 125)?.let {
            if (s.powerSaverMode) PowerSaver.cappedResolution(it) else it
        } ?: s.resolutionRatio,
        // Skala khusus instance menang atas ukuran kustom global (hanya untuk sesi ini).
        customResolution = if (o.resolutionRatio != null) false else s.customResolution,
        customJvmArgs = o.jvmArgs ?: s.customJvmArgs
    )

    fun applyInstanceOverrides(ramMb: Int?, renderer: String?, resolutionRatio: Int?, jvmArgs: String?) {
        val cur = _settings.value
        if (ramMb == null && renderer == null && resolutionRatio == null && jvmArgs == null) {
            overrides = null
            baseline = null
            return
        }
        val selected = Overrides(ramMb, renderer, resolutionRatio, jvmArgs)
        baseline = cur
        overrides = selected
        _settings.value = applyOverrides(cur, selected)
    }"""
m = replace_once(m, old_override, new_override, "per-instance override application")
old_sync = """    fun syncFromDisk() {
        if (!initialized) return
        val file = settingsFile ?: return
        // Ada perubahan pengguna yang baru menunggu ditulis: itu yang terbaru, jangan ditimpa isi berkas.
        if (writeScheduled.get()) return
        try {
            if (!file.exists()) return
            val json = file.readText()
            synchronized(writeLock) {
                if (json == lastWrittenJson) return
                val loaded = gson.fromJson(json, LauncherSettings::class.java) ?: return
                _settings.value = migrateTheme(applyPerfDefaults(loaded))
                lastWrittenJson = json
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }"""
new_sync = """    fun syncFromDisk() {
        if (!initialized) return
        val file = settingsFile ?: return
        try {
            synchronized(writeLock) {
                // A local delayed write is newer than an external snapshot until it is flushed.
                if (writeScheduled.get() || !file.exists()) return@synchronized
                val json = file.readText()
                if (json == lastWrittenJson) return@synchronized
                val loaded = gson.fromJson(json, LauncherSettings::class.java) ?: return@synchronized
                val global = migrateTheme(applyPerfDefaults(loaded))
                val selectedOverrides = overrides
                if (selectedOverrides != null) {
                    // Keep the game instance's temporary RAM / renderer / resolution choices, while
                    // refreshing the global baseline so all other settings follow the launcher.
                    baseline = global
                    _settings.value = applyOverrides(global, selectedOverrides)
                } else {
                    _settings.value = global
                }
                lastWrittenJson = json
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }"""
m = replace_once(m, old_sync, new_sync, "cross-process settings reload")
old_save_write = """    private fun save(context: Context) {
        if (settingsFile == null) settingsFile = getSettingsFile(context)
        if (!deferWrites) {
            writeNow()
            return
        }
        // Gabungkan: selama satu jadwal menunggu, perubahan berikutnya cukup memperbarui nilai di memori;
        // yang ditulis nanti selalu nilai terbaru.
        if (writeScheduled.compareAndSet(false, true)) {
            try {
                writer.schedule(Runnable {
                    writeScheduled.set(false)
                    writeNow()
                }, WRITE_DELAY_MS, TimeUnit.MILLISECONDS)
            } catch (e: Exception) {
                writeScheduled.set(false)
                writeNow()
            }
        }
    }

    /** Menulis nilai terbaru bila berbeda dari yang terakhir ditulis. Aman dipanggil dari thread mana pun. */
    private fun writeNow() {
        val file = settingsFile ?: return
        synchronized(writeLock) {
            try {
                val json = gson.toJson(persistable(_settings.value))
                if (json == lastWrittenJson) return
                com.israadev.nuxlauncher.core.utils.AtomicFiles.writeText(file, json)
                lastWrittenJson = json
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }"""
new_save_write = """    private fun save(context: Context) {
        if (settingsFile == null) settingsFile = getSettingsFile(context)
        if (!deferWrites) {
            writeNow()
            return
        }
        // Coalesce rapid slider / toggle updates into one delayed write. The generation protects
        // against a task that was already queued before flush() or an external-process sync.
        synchronized(writeLock) {
            if (writeScheduled.get()) return@synchronized
            writeScheduled.set(true)
            val generation = ++writeGeneration
            try {
                pendingWrite = writer.schedule(Runnable {
                    synchronized(writeLock) {
                        if (generation != writeGeneration) return@synchronized
                        writeScheduled.set(false)
                        pendingWrite = null
                        val file = settingsFile ?: return@synchronized
                        writeNowLocked(file)
                    }
                }, WRITE_DELAY_MS, TimeUnit.MILLISECONDS)
            } catch (e: Exception) {
                pendingWrite = null
                writeScheduled.set(false)
                settingsFile?.let { writeNowLocked(it) }
            }
        }
    }

    /** Menulis nilai terbaru bila berbeda dari yang terakhir ditulis. Aman dipanggil dari thread mana pun. */
    private fun writeNow() {
        val file = settingsFile ?: return
        synchronized(writeLock) {
            writeNowLocked(file)
        }
    }

    /** Caller holds [writeLock], so delayed writes, flushes and disk reloads are serialized. */
    private fun writeNowLocked(file: File) {
        try {
            val json = gson.toJson(persistable(_settings.value))
            if (json == lastWrittenJson) return
            com.israadev.nuxlauncher.core.utils.AtomicFiles.writeText(file, json)
            lastWrittenJson = json
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }"""
m = replace_once(m, old_save_write, new_save_write, "serialized delayed settings writer")
manager_path.write_text(m, encoding="utf-8")


# ---------------------------------------------------------------------------
# 3) Make every in-game menu mutation copy the newest StateFlow value, not the
# Locate the composable call by Kotlin structure rather than formatting/indentation.
#    potentially stale Compose snapshot captured by the menu composition.
game_path = JAVA / "GameActivity.kt"
g = require(game_path)
g = add_import(g, "kotlin.concurrent.thread")
# patch161 replaces legacy GameMenuSheet with BLClientBMenu. patch163 wires every
# modern callback; update only the generated BL-Menu call so all mutations use
# the latest StateFlow snapshot instead of the captured Compose parameter.
bounds = find_kotlin_call_bounds(g, "BLClientBMenu(")
if bounds is None:
    raise SystemExit("Cannot find the modern BLClientBMenu invocation.")
menu_open, menu_close = bounds
menu_block = g[menu_open + 1:menu_close]
old_count = menu_block.count("launcherSettings.copy(")
if old_count < 5:
    raise SystemExit(
        "Expected the modern BL-Menu persisted-setting callbacks, found "
        + str(old_count)
    )
menu_block = menu_block.replace(
    "launcherSettings.copy(",
    "SettingsManager.settings.value.copy("
)
g = g[:menu_open + 1] + menu_block + g[menu_close:]

# The game runs in :game, with its own SettingsManager StateFlow. Reload shared settings when
# returning from Android background / launcher, preserving the per-instance overrides above.
lifecycle_anchor = """    // Keluar dari layar game (Home, aplikasi lain): jeda rekaman supaya layar lain tidak ikut
    // terekam dan encoder tidak bekerja sia-sia. Kembali ke game: lanjut.
    override fun onStart() {"""
lifecycle_replacement = """    // Launcher and game live in separate Android processes. Reload shared settings whenever
    // the game returns to the foreground so changes made in launcher settings are reflected here.
    override fun onResume() {
        super.onResume()
        thread(name = "bounty-settings-sync", isDaemon = true) {
            try {
                SettingsManager.syncFromDisk()
            } catch (_: Throwable) {
            }
        }
    }

    // Keluar dari layar game (Home, aplikasi lain): jeda rekaman supaya layar lain tidak ikut
    // terekam dan encoder tidak bekerja sia-sia. Kembali ke game: lanjut.
    override fun onStart() {"""
g = replace_once(g, lifecycle_anchor, lifecycle_replacement, "game foreground settings sync")
game_path.write_text(g, encoding="utf-8")

# Fail closed on the key regression points.
m = require(manager_path)
g = require(game_path)
s = require(settings_path)
checks = {
    "scheduled task is cancellable": "pendingWrite?.cancel(false)" in m,
    "flush invalidates old generation": "writeGeneration++" in m,
    "sync keeps instance overrides": "_settings.value = applyOverrides(global, selectedOverrides)" in m,
    "in-game settings use live state": (lambda b: b is not None and "launcherSettings.copy(" not in g[b[0] + 1:b[1]])(find_kotlin_call_bounds(g, "BLClientBMenu(")),
    "game reloads settings on resume": 'override fun onResume()' in g and "SettingsManager.syncFromDisk()" in g,
    "dedicated FPS section": 'AmberSectionLabel("FPS и производительность")' in s,
    "user wallpaper on FPS section": "R.drawable.bounty_background_secondary" in s and "bounty-fps-glass-reflection" in s,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("BOUNTY CLIENT 1.2.0 sync/FPS patch validation failed: " + ", ".join(failed))

print("BOUNTY CLIENT 1.2.0: separated the stretch and FPS sections; the FPS panel uses the user's wallpaper and Liquid Glass.")
print("Settings sync: delayed launcher writes are cancellable/serialized; the game reloads shared settings on resume.")
print("In-game menu mutations now start from the latest SettingsManager value; per-instance overrides stay session-only.")
