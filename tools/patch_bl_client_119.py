#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.18 functional download lifecycle and dismissible notices."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = APP / rel
    if not p.is_file():
        raise SystemExit("Missing source: " + rel)
    return p.read_text(encoding="utf-8")

def write(rel, data):
    p = APP / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data, encoding="utf-8")

def one(src, old, new, label):
    n = src.count(old)
    if n == 0 and new in src:
        return src
    if n != 1:
        raise SystemExit(label + ": expected one anchor, found " + str(n))
    return src.replace(old, new, 1)

# A. Shared pause gate: close network calls during pause; wait off the UI thread on resume.
write(JAVA + "/core/download/DownloadControl.kt", r'''package com.israadev.nuxlauncher.core.download

import okhttp3.Call
import java.util.concurrent.CancellationException
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.locks.ReentrantLock
import kotlin.concurrent.withLock

object DownloadControl {
    private val lock = ReentrantLock()
    private val resumed = lock.newCondition()
    private val activeCalls = ConcurrentHashMap.newKeySet<Call>()
    @Volatile private var paused = false
    @Volatile private var cancelled = false

    val isPaused: Boolean get() = paused
    val isCancelled: Boolean get() = cancelled

    fun reset() = lock.withLock {
        cancelled = false
        paused = false
        resumed.signalAll()
    }

    fun pause(): Boolean {
        if (cancelled || paused) return false
        lock.withLock { paused = true }
        activeCalls.forEach { it.cancel() }
        return true
    }

    fun resume(): Boolean {
        if (cancelled || !paused) return false
        lock.withLock {
            paused = false
            resumed.signalAll()
        }
        return true
    }

    fun cancel() {
        lock.withLock {
            cancelled = true
            paused = false
            resumed.signalAll()
        }
        activeCalls.forEach { it.cancel() }
    }

    fun register(call: Call) {
        activeCalls.add(call)
        if (paused || cancelled) call.cancel()
    }

    fun unregister(call: Call) { activeCalls.remove(call) }

    fun awaitReady() {
        lock.withLock {
            while (paused && !cancelled) resumed.await()
        }
        if (cancelled) throw CancellationException("Download cancelled by user")
    }
}
''')

# B. Replace the older polling pause implementation with the shared network-call controller.
session_rel = JAVA + "/core/download/InstallSession.kt"
session = read(session_rel)

# 0.8.7 already added the paused state. Remove its old thread-polling flags.
session = session.replace(
    "    @Volatile private var pauseRequested = false\n    @Volatile private var cancelRequested = false\n",
    ""
)
session = session.replace(
    "        pauseRequested = false\n        cancelRequested = false\n        paused = false\n",
    "        DownloadControl.reset()\n        paused = false\n",
    1
)
session = session.replace(
    "                pauseRequested = false\n                cancelRequested = false\n",
    "",
    1
)

# Replace the entire tail of pause/resume/checkpoint/cancel methods, avoiding fragile source anchors.
method_start = session.find("    fun pause(): Boolean {")
object_end = session.rfind("\n}")
if method_start < 0 or object_end < method_start:
    raise SystemExit("InstallSession pause/cancel methods could not be located.")
new_methods = '''    fun pause(): Boolean {
        if (!active || paused) return false
        paused = DownloadControl.pause()
        return paused
    }

    fun resume(): Boolean {
        if (!active || !paused) return false
        val resumedNow = DownloadControl.resume()
        if (resumedNow) paused = false
        return resumedNow
    }

    fun togglePause(): Boolean = if (paused) resume() else pause()

    /** Cancels active HTTP calls; keep the session visible until cleanup completes. */
    fun cancel(): Boolean {
        val running = job ?: return false
        paused = false
        DownloadControl.cancel()
        running.cancel()
        return true
    }
'''
session = session[:method_start] + new_methods + session[object_end:]
if "DownloadControl.reset()" not in session or "DownloadControl.cancel()" not in session:
    raise SystemExit("InstallSession is not connected to DownloadControl.")
if "pauseRequested" in session or "cancelRequested" in session or "checkpointBlocking" in session:
    raise SystemExit("Legacy polling pause code remains in InstallSession.")
write(session_rel, session)

# C. Replace the single-file transfer with stable partials + Range resume + checksum of the whole file.
down_rel = JAVA + "/core/download/MinecraftDownloader.kt"
down = read(down_rel)
start = down.find("    internal fun downloadFile(")
end = down.find("\n    }\n}", start)
if start < 0 or end < 0:
    raise SystemExit("MinecraftDownloader.downloadFile anchors missing")
end += len("\n    }")
new_fun = r'''    internal fun downloadFile(
        url: String,
        targetFile: File,
        expectedSize: Long = 0L,
        onProgress: ((bytesRead: Long, totalBytes: Long) -> Unit)? = null,
        retries: Int = 3,
        expectedSha1: String? = null
    ) {
        val candidates = getMirrorUrls(url).filter { it.startsWith("https://", ignoreCase = true) }
        if (candidates.isEmpty()) throw IOException("Download URL must use HTTPS: " + url)
        val wantedSha1 = expectedSha1?.trim()?.lowercase()
            ?.takeIf { it.length == 40 && it.all { c -> c in '0'..'9' || c in 'a'..'f' } }
        targetFile.parentFile?.mkdirs()
        val part = File(targetFile.parentFile, targetFile.name + ".part")
        var lastError: Exception? = null
        var useHttp1 = false

        for (candidate in candidates) {
            var attempt = 0
            while (attempt < retries) {
                var call: okhttp3.Call? = null
                try {
                    DownloadControl.awaitReady()
                    attempt++
                    var offset = if (part.isFile) part.length() else 0L
                    val builder = Request.Builder()
                        .url(candidate)
                        .header("User-Agent", "BOUNTY-CLIENT/1.0 (Android)")
                    if (offset > 0L) builder.header("Range", "bytes=" + offset + "-")
                    call = (if (useHttp1) http1Client else client).newCall(builder.build())
                    DownloadControl.register(call)

                    call.execute().use { response ->
                        if (response.code == 416 && offset > 0L) {
                            part.delete()
                            throw IOException("Resume range rejected; restarting from zero.")
                        }
                        if (!response.isSuccessful) throw IOException("Download failed: " + response.code)
                        val append = offset > 0L && response.code == 206
                        // A server that ignores Range returns 200; overwrite the partial rather than append.
                        if (offset > 0L && !append) {
                            part.delete()
                            offset = 0L
                        }
                        val body = response.body ?: throw IOException("Empty response body")
                        val responseLength = body.contentLength().coerceAtLeast(0L)
                        val total = when {
                            expectedSize > 0L -> expectedSize
                            responseLength > 0L -> if (append) offset + responseLength else responseLength
                            else -> 0L
                        }
                        val digest = if (wantedSha1 != null) MessageDigest.getInstance("SHA-1") else null
                        if (append && digest != null && part.exists()) {
                            part.inputStream().use { input ->
                                val prefix = ByteArray(64 * 1024)
                                while (true) {
                                    val n = input.read(prefix)
                                    if (n < 0) break
                                    digest.update(prefix, 0, n)
                                }
                            }
                        }
                        var copied = offset
                        var lastReport = 0L
                        FileOutputStream(part, append).use { output ->
                            body.byteStream().use { input ->
                                val buffer = ByteArray(64 * 1024)
                                while (true) {
                                    DownloadControl.awaitReady()
                                    val n = input.read(buffer)
                                    if (n < 0) break
                                    output.write(buffer, 0, n)
                                    digest?.update(buffer, 0, n)
                                    copied += n
                                    val now = System.currentTimeMillis()
                                    if (onProgress != null && now - lastReport >= 100L) {
                                        lastReport = now
                                        onProgress(copied, total)
                                    }
                                }
                                output.flush()
                            }
                        }
                        if (DownloadControl.isPaused) throw IOException("Download paused by user")
                        DownloadControl.awaitReady()
                        if (expectedSize > 0L && part.length() != expectedSize) {
                            throw IOException("Incomplete file: expected " + expectedSize + " bytes, got " + part.length())
                        }
                        if (total > 0L && part.length() != total) {
                            throw IOException("Connection ended early: expected " + total + " bytes, got " + part.length())
                        }
                        onProgress?.invoke(copied, total)
                        if (wantedSha1 != null) {
                            val actual = digest!!.digest().joinToString("") { "%02x".format(it) }
                            if (actual != wantedSha1) {
                                part.delete()
                                throw HashMismatchException("Downloaded file hash mismatch: " + candidate)
                            }
                        }
                        if (!part.isFile || part.length() <= 0L) throw IOException("Downloaded file is empty")
                        if (targetFile.exists() && !targetFile.delete()) {
                            throw IOException("Cannot replace existing file: " + targetFile.name)
                        }
                        if (!part.renameTo(targetFile)) {
                            part.copyTo(targetFile, overwrite = true)
                            part.delete()
                        }
                        return
                    }
                } catch (e: Exception) {
                    lastError = e
                    if (DownloadControl.isCancelled) {
                        part.delete()
                        throw CancellationException("Download cancelled by user")
                    }
                    if (DownloadControl.isPaused) {
                        // Pausing is not a failed retry. Wait, then ask the server only for missing bytes.
                        try {
                            DownloadControl.awaitReady()
                        } catch (cancelled: CancellationException) {
                            part.delete()
                            throw cancelled
                        }
                        attempt--
                        continue
                    }
                    if (e is HashMismatchException) {
                        part.delete()
                        break
                    }
                    // Keep the valid prefix after transient failures and retry with HTTP/1.1 + Range.
                    useHttp1 = true
                    if (attempt < retries) Thread.sleep(100L * attempt)
                } finally {
                    if (call != null) DownloadControl.unregister(call)
                }
            }
        }
        throw lastError ?: IOException("Failed to download " + url)
    }'''
down = down[:start] + new_fun + down[end:]
if "import java.util.concurrent.CancellationException" not in down:
    down = down.replace("import java.util.concurrent.TimeUnit\n",
                        "import java.util.concurrent.TimeUnit\nimport java.util.concurrent.CancellationException\n", 1)
old_clean = '.filter { it.isFile && it.name.contains(".part_") && it.lastModified() < cutoff }'
if old_clean in down:
    down = one(down, old_clean,
        '.filter { it.isFile && (it.name.contains(".part_") || it.name.endsWith(".part")) && it.lastModified() < cutoff }',
        "clean stale partials")
write(down_rel, down)

# D. Pause runtime archive extraction too; the gate only blocks a worker thread.
runtime_rel = JAVA + "/core/runtime/JavaRuntimeManager.kt"
runtime = read(runtime_rel)
if "DownloadControl.awaitReady()" not in runtime:
    runtime = one(runtime,
        '            while (entry != null) {\n                val cleanName = entry.name.removePrefix("./").removePrefix("/")\n',
        '            while (entry != null) {\n                com.israadev.nuxlauncher.core.download.DownloadControl.awaitReady()\n                val cleanName = entry.name.removePrefix("./").removePrefix("/")\n',
        "pause runtime archive extraction")
    runtime = one(runtime,
        '                            while (tarIn.read(buffer).also { len = it } != -1) {\n                                out.write(buffer, 0, len)\n                            }',
        '                            while (tarIn.read(buffer).also { len = it } != -1) {\n                                com.israadev.nuxlauncher.core.download.DownloadControl.awaitReady()\n                                out.write(buffer, 0, len)\n                            }',
        "pause within large runtime archive files")
write(runtime_rel, runtime)

# E. Connect the existing fullscreen dialog host to the real pause state.
dash_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dash = read(dash_rel)
dash = one(
    dash,
    'onPauseResume = { if (downloadPaused) InstallSession.resume() else InstallSession.pause() },',
    'onPauseResume = { InstallSession.togglePause() },',
    "connect full-screen pause/resume button"
)
write(dash_rel, dash)

# F. Replace create callback via block regex: creating normal or Starling instance never downloads.
pattern = r'(?ms)^(\s*)onInstanceCreated = \{ newInst ->.*?^\1\},\n(\s*)onModpackImport ='
m = re.search(pattern, dash)
if not m:
    raise SystemExit("Could not locate create-instance callback.")
indent = m.group(1)
new_block = (
    indent + 'onInstanceCreated = { newInst ->\n'
    + indent + '    InstanceManager.createInstance(context, newInst)\n'
    + indent + '    currentTab = "home"\n'
    + indent + '    val readyNow = newInst.isDownloaded\n'
    + indent + '    val message = if (readyNow) "Instance created. Press PLAY."\n'
    + indent + '        else "Instance created. Press PLAY to download Minecraft."\n'
    + indent + '    Toast.makeText(context, message, Toast.LENGTH_LONG).show()\n'
    + indent + '},\n'
)
dash = dash[:m.start()] + new_block + m.group(2) + 'onModpackImport =' + dash[m.end():]

# Stage imported modpack locally now, but defer the Minecraft download and modpack install until Play.
pattern = r'(?ms)^(\s*)onModpackImport = \{ newInst, packFile, archiveName ->.*?^\1\},\n(\s*)modifier = Modifier\.fillMaxSize\(\)'
m = re.search(pattern, dash)
if not m:
    raise SystemExit("Could not locate modpack import callback.")
i = m.group(1)
modpack_block = (
    i + 'onModpackImport = { newInst, packFile, archiveName ->\n'
    + i + '    InstanceManager.createInstance(context, newInst)\n'
    + i + '    currentTab = "home"\n'
    + i + '    scope.launch {\n'
    + i + '        val result = withContext(Dispatchers.IO) {\n'
    + i + '            runCatching { ModpackStaging.stage(InstanceManager.getInstanceDir(context.applicationContext, newInst), packFile, archiveName) }\n'
    + i + '        }\n'
    + i + '        val message = if (result.isSuccess) "Modpack saved. Press PLAY to download and install."\n'
    + i + '            else "Could not save modpack: " + (result.exceptionOrNull()?.localizedMessage ?: "unknown error")\n'
    + i + '        Toast.makeText(context, message, Toast.LENGTH_LONG).show()\n'
    + i + '    }\n'
    + i + '},\n'
)
dash = dash[:m.start()] + modpack_block + m.group(2) + 'modifier = Modifier.fillMaxSize()' + dash[m.end():]

# G. When Play itself caused installation, start the game after successful install.
dash = one(
    dash,
    '    fun installInstance(inst: Instance, packFile: File? = null, packName: String = "") {',
    '    fun installInstance(inst: Instance, packFile: File? = null, packName: String = "", launchWhenReady: Boolean = false) {',
    "add Play auto-launch flag"
)
install_start = dash.find("fun installInstance(")
if install_start < 0:
    raise SystemExit("Could not locate installInstance function.")
next_function = re.search(r'\n    (?:private\s+)?fun\s+[A-Za-z0-9_]+\s*\(', dash[install_start + 1:])
if next_function is not None:
    install_end = install_start + 1 + next_function.start()
else:
    install_end = dash.find('\n    if (currentTab == "gui_editor")', install_start)
if install_end < 0:
    raise SystemExit("Could not locate the end of installInstance.")
install_block = dash[install_start:install_end]
if "val readyToLaunch = " not in install_block:
    close_at = install_block.rfind("\n        }\n    }")
    if close_at < 0:
        raise SystemExit("Could not locate install completion boundary.")
    launch_block = '''
            val readyToLaunch = res.isSuccess &&
                (packRes == null || (packRes.isSuccess && packReport?.failed == 0))
            if (launchWhenReady && readyToLaunch && isActive) {
                val launchAccount = AccountManager.currentAccount.value
                if (launchAccount != null) {
                    val renderer = NuxRendererRegistry.findRendererById(
                        inst.overrideRenderer?.takeIf { it.isNotBlank() } ?: SettingsManager.settings.value.selectedRenderer
                    )
                    if (!NuxRendererRegistry.isSupportedForVersion(renderer, inst.mcVersion)) {
                        unsupportedRendererInfo = renderer
                        pendingLaunchInstance = inst
                    } else {
                        Toast.makeText(appContext, "Launching " + inst.name + "...", Toast.LENGTH_SHORT).show()
                        GameLauncher.launch(appContext, inst, launchAccount)
                    }
                }
            }
'''
    install_block = install_block[:close_at] + "\n" + launch_block + install_block[close_at:]
    dash = dash[:install_start] + install_block + dash[install_end:]

# The alternate engine varies between pinned source revisions. Patch it only when its path exists.
if "fun downloadStarlingFiles(inst: Instance)" in dash:
    dash = dash.replace(
        "fun downloadStarlingFiles(inst: Instance)",
        "fun downloadStarlingFiles(inst: Instance, launchWhenReady: Boolean = false)",
        1
    )
    if "downloadStarlingFiles(inst, launchWhenReady = true)" not in dash and "downloadStarlingFiles(inst)" in dash:
        dash = dash.replace("downloadStarlingFiles(inst)", "downloadStarlingFiles(inst, launchWhenReady = true)", 1)
    old_starling = '''            if (res.isSuccess) {
                Toast.makeText(
                    appContext,
                    "Unduhan Rust selesai. Tekan PLAY; pertama kali, Rust menyiapkan game di HP sekali saja.",
                    Toast.LENGTH_LONG
                ).show()
            } else {'''
    new_starling = '''            if (res.isSuccess) {
                Toast.makeText(appContext, "Download complete. Starting game setup...", Toast.LENGTH_LONG).show()
                val launchAccount = AccountManager.currentAccount.value
                if (launchWhenReady && launchAccount != null) {
                    StarlingEngine.launch(appContext, inst, launchAccount)
                }
            } else {'''
    if old_starling in dash:
        dash = dash.replace(old_starling, new_starling, 1)
write(dash_rel, dash)

# H. All existing Toast.makeText(...).show() calls become an animated in-app notice.
# Tapping the notice closes it; otherwise it auto-dismisses after 2.6 / 4.2 seconds.
toast_rel = JAVA + "/ui/i18n/Toast.kt"
toast = r'''package com.israadev.nuxlauncher.ui.i18n

import android.content.Context
import android.os.Handler
import android.os.Looper
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.crash.LauncherLog
import kotlinx.coroutines.delay
import java.util.concurrent.atomic.AtomicLong

private data class BountyToastNotice(val id: Long, val text: String, val durationMs: Long)

class BountyToastHandle internal constructor(private val text: String, private val duration: Int) {
    fun show() = Toast.enqueue(text, duration)
}

object Toast {
    const val LENGTH_SHORT = 0
    const val LENGTH_LONG = 1

    private val ids = AtomicLong(0L)
    private val main = Handler(Looper.getMainLooper())
    private var current by mutableStateOf<BountyToastNotice?>(null)

    fun makeText(context: Context, text: CharSequence?, duration: Int): BountyToastHandle {
        val original = text?.toString().orEmpty()
        if (original.isNotBlank()) LauncherLog.event("Toast", original)
        return BountyToastHandle(if (text == null) "" else Tr.t(original), duration)
    }

    fun makeText(context: Context, resId: Int, duration: Int): BountyToastHandle {
        val original = runCatching { context.getString(resId) }.getOrDefault("")
        if (original.isNotBlank()) LauncherLog.event("Toast", original)
        return BountyToastHandle(Tr.t(original), duration)
    }

    internal fun enqueue(text: String, duration: Int) {
        if (text.isBlank()) return
        val notice = BountyToastNotice(
            ids.incrementAndGet(), text,
            if (duration == LENGTH_LONG) 4200L else 2600L
        )
        main.post { current = notice }
    }

    internal fun dismiss(id: Long) {
        main.post { if (current?.id == id) current = null }
    }

    @Composable
    fun Overlay(modifier: Modifier = Modifier) {
        val notice = current
        LaunchedEffect(notice?.id) {
            if (notice != null) {
                delay(notice.durationMs)
                dismiss(notice.id)
            }
        }
        Box(modifier = modifier.fillMaxSize(), contentAlignment = Alignment.TopCenter) {
            AnimatedVisibility(
                visible = notice != null,
                enter = fadeIn() + slideInVertically { -it / 2 },
                exit = fadeOut() + slideOutVertically { -it / 2 }
            ) {
                notice?.let { item ->
                    Surface(
                        modifier = Modifier
                            .padding(top = 18.dp, start = 22.dp, end = 22.dp)
                            .clickable { dismiss(item.id) },
                        shape = RoundedCornerShape(15.dp),
                        color = Color(0xF0181B20),
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.26f)),
                        shadowElevation = 12.dp
                    ) {
                        Column(
                            modifier = Modifier.padding(horizontal = 18.dp, vertical = 13.dp),
                            verticalArrangement = Arrangement.spacedBy(4.dp),
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Text(
                                item.text,
                                color = Color.White,
                                fontSize = 13.sp,
                                lineHeight = 18.sp,
                                fontWeight = FontWeight.SemiBold,
                                textAlign = TextAlign.Center
                            )
                            Text(
                                Tr.t("Tap to dismiss"),
                                color = Color.White.copy(alpha = 0.62f),
                                fontSize = 9.sp,
                                fontWeight = FontWeight.Bold,
                                letterSpacing = 0.7.sp
                            )
                        }
                    }
                }
            }
        }
    }
}
'''
write(toast_rel, toast)

# Translate every new install/notification phrase in both UI dictionaries.
def merge_dictionary(path, entries):
    lines = path.read_text(encoding="utf-8").splitlines()
    for key, value in entries:
        row = key + "\t" + value
        found = [i for i, line in enumerate(lines) if line.partition("\t")[0] == key]
        if found:
            for index in found:
                lines[index] = row
        else:
            lines.append(row)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

en_dict = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
ru_dict = ROOT / "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv"
phrases = [
    ("Tap to dismiss", "Tap to dismiss", "Нажмите, чтобы закрыть"),
    ("Instance created. Press PLAY.", "Instance created. Press PLAY.", "Экземпляр создан. Нажмите PLAY."),
    ("Instance created. Press PLAY to download Minecraft.", "Instance created. Press PLAY to download Minecraft.", "Экземпляр создан. Нажмите PLAY, чтобы скачать Minecraft."),
    ("Modpack saved. Press PLAY to download and install.", "Modpack saved. Press PLAY to download and install.", "Модпак сохранён. Нажмите PLAY, чтобы скачать игру и установить его."),
    ("Could not save modpack: {0}", "Could not save modpack: {0}", "Не удалось сохранить модпак: {0}"),
    ("Installation complete.", "Installation complete.", "Установка завершена."),
    ("Launching {0}...", "Launching {0}...", "Запуск {0}..."),
    ("Download complete. Starting game setup...", "Download complete. Starting game setup...", "Загрузка завершена. Подготовка к запуску игры...")
]
merge_dictionary(en_dict, [(key, en) for key, en, ru in phrases])
merge_dictionary(ru_dict, [(key, ru) for key, en, ru in phrases])
for source, target in [
    (en_dict, APP / "src/main/assets/bl_en_ui.tsv"),
    (ru_dict, APP / "src/main/assets/lang/ru/bl-client.tsv")
]:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

# Mount a single tappable notification layer at the end of DashboardScreen,
# so it remains above all launcher sections and their dialogs.
dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard_for_toast = read(dashboard_rel)
toast_import = "import com.israadev.nuxlauncher.ui.i18n.Toast"
if toast_import not in dashboard_for_toast:
    dashboard_for_toast = dashboard_for_toast.replace(
        "import com.israadev.nuxlauncher.ui.i18n.Text\n",
        "import com.israadev.nuxlauncher.ui.i18n.Text\n" + toast_import + "\n",
        1
    )
if "Toast.Overlay(Modifier.fillMaxSize())" not in dashboard_for_toast:
    start = dashboard_for_toast.find("fun DashboardScreen()")
    if start < 0:
        raise SystemExit("Could not locate DashboardScreen composable.")
    next_top = re.search(r'(?m)^(?:private\s+)?fun\s+[A-Za-z0-9_]+\s*\(', dashboard_for_toast[start + 1:])
    if next_top is None:
        raise SystemExit("Could not locate the end of DashboardScreen.")
    next_index = start + 1 + next_top.start()
    close = dashboard_for_toast.rfind("\n}", start, next_index)
    if close < 0:
        raise SystemExit("Could not locate DashboardScreen closing brace.")
    dashboard_for_toast = (
        dashboard_for_toast[:close]
        + "\n    Toast.Overlay(Modifier.fillMaxSize())\n"
        + dashboard_for_toast[close:]
    )
write(dashboard_rel, dashboard_for_toast)

# I. Enforce horizontal orientation and verify the user's startup wallpaper.
manifest_path = APP / "src/main/AndroidManifest.xml"
manifest = manifest_path.read_text(encoding="utf-8")
manifest, changed = re.subn(
    r'(<activity\s+android:name="\.MainActivity"[\s\S]*?android:screenOrientation=")[^"]+(")',
    r'\1sensorLandscape\2',
    manifest,
    count=1
)
if changed != 1:
    raise SystemExit("Could not enforce landscape orientation in AndroidManifest.")
manifest_path.write_text(manifest, encoding="utf-8")

main_rel = JAVA + "/MainActivity.kt"
main = read(main_rel)
portrait_block = '''        requestedOrientation = if (resources.configuration.smallestScreenWidthDp >= 600) {
            android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
        } else {
            android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT
        }'''
landscape_line = '        requestedOrientation = android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE'
if portrait_block in main:
    main = one(main, portrait_block, landscape_line, "force horizontal phone layout")
elif landscape_line not in main:
    raise SystemExit("Could not set MainActivity horizontal orientation.")
write(main_rel, main)

overlay = read(JAVA + "/ui/components/GameLoadingOverlay.kt")
if 'File(context.filesDir, "home_bg")' not in overlay or "FilterQuality.High" not in overlay:
    raise SystemExit("Game startup does not use the user's wallpaper.")

cstart = dash.find("onInstanceCreated = { newInst ->")
cend = dash.find("onModpackImport =", cstart)
if "installInstance(" in dash[cstart:cend] or "downloadStarlingFiles(" in dash[cstart:cend]:
    raise SystemExit("New instance creation still starts a download.")
mstart = dash.find("onModpackImport =")
mend = dash.find("modifier = Modifier.fillMaxSize()", mstart)
if "installInstance(" in dash[mstart:mend]:
    raise SystemExit("Modpack import still starts the game download.")
if "DownloadControl.register(call)" not in down or 'builder.header("Range", "bytes=" + offset + "-")' not in down:
    raise SystemExit("HTTP Range resume support is missing.")
if "paused = downloadPaused" not in dash or "InstallSession.togglePause()" not in dash:
    raise SystemExit("Fullscreen pause button is not connected.")
print("BOUNTY CLIENT 1.0.18: resumable network pause, cancellation, Play-only downloads, auto-launch and tappable notices.")
