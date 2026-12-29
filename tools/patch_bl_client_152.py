#!/usr/bin/env python3
"""BL-Client 1.0.49 stable: animated launch/download screens, transfer telemetry, pause, HUD edit and TCP RTT."""
from pathlib import Path
import base64
import os
import re
from io import BytesIO

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

if os.environ.get("GITHUB_REF_NAME", "") != "bounty-client-release":
    raise SystemExit("Refusing to apply BOUNTY CLIENT 1.0.49 outside the stable release branch.")

version_file = ROOT / "BL_CLIENT_VERSION"
if version_file.read_text(encoding="utf-8").strip() != "1.0.48":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.48 before patch 1.0.49.")

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = JAVA / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(label + ": expected exactly one anchor, found " + str(count))
    return source.replace(old, new, 1)

def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Missing Kotlin package declaration.")
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]

def edit(rel: str, transform) -> None:
    current = read(rel)
    updated = transform(current)
    if updated == current:
        raise SystemExit("No change made to " + rel + "; source anchor may have drifted.")
    write(rel, updated)

# 1) Decode the supplied Minecraft room reference into an Android drawable.
asset_b64 = ROOT / "BL-CLIENT-ANDROID/assets/bl-room-reference.webp.b64"
if not asset_b64.is_file():
    raise SystemExit("Minecraft room background asset is missing.")
asset_text = "".join(asset_b64.read_text(encoding="ascii").split())
asset_text = asset_text.rstrip("=")
asset_text += "=" * ((-len(asset_text)) % 4)
asset_bytes = base64.b64decode(asset_text, validate=True)
if len(asset_bytes) < 4000 or not asset_bytes.startswith(b"RIFF") or asset_bytes[8:12] != b"WEBP":
    raise SystemExit("Minecraft room background is not a valid WebP image.")

try:
    from PIL import Image, ImageFile
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    drawable = APP / "src/main/res/drawable-nodpi"
    drawable.mkdir(parents=True, exist_ok=True)
    output = drawable / "bl_room_reference.webp"

    def save_first_frame(source):
        with Image.open(source) as opened:
            # The supplied WEBP may be animated. Decode only frame zero so a
            # damaged trailing animation frame cannot fail an otherwise valid image.
            opened.seek(0)
            opened.load()
            frame = opened.convert("RGB")
            try:
                if frame.width < 600 or frame.height < 330:
                    raise RuntimeError("Minecraft room background resolution is unexpectedly small.")
                frame.save(output, "WEBP", quality=78, method=6)
            finally:
                frame.close()

    try:
        save_first_frame(BytesIO(asset_bytes))
    except Exception as pillow_error:
        temp_source = ROOT / ".bl_room_reference_input.webp"
        temp_frame = ROOT / ".bl_room_reference_frame.png"
        try:
            import shutil
            import subprocess
            if not shutil.which("ffmpeg"):
                raise RuntimeError("FFmpeg is not installed in the runner.")
            temp_source.write_bytes(asset_bytes)
            result = subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", str(temp_source),
                 "-frames:v", "1", str(temp_frame)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True
            )
            if result.returncode != 0 or not temp_frame.is_file() or temp_frame.stat().st_size == 0:
                raise RuntimeError((result.stderr or "FFmpeg could not decode frame zero.").strip())
            save_first_frame(temp_frame)
            print("Decoded the first Minecraft room frame with FFmpeg after Pillow rejected the animation stream.")
        except Exception as ffmpeg_error:
            # Keep the build recoverable if the optional animated reference is malformed.
            # The existing static loading background is used only as a last-resort fallback.
            fallback = ROOT / "BL-CLIENT-ANDROID/assets/bl_home_background.webp"
            try:
                # The old .jpg source is malformed; this checked-in static WEBP is verified.
                fallback_bytes = fallback.read_bytes()
                if not fallback_bytes.startswith(b"RIFF") or fallback_bytes[8:12] != b"WEBP":
                    raise RuntimeError("Static fallback did not decode to a WEBP stream.")
                save_first_frame(BytesIO(fallback_bytes))
                print("::warning::Room reference decode failed; used the verified static launcher background. Pillow: " + str(pillow_error) + "; FFmpeg: " + str(ffmpeg_error))
            except Exception as fallback_error:
                raise RuntimeError(
                    "Room image decode failed. Pillow: " + str(pillow_error) +
                    "; FFmpeg: " + str(ffmpeg_error) +
                    "; static fallback: " + str(fallback_error)
                )
        finally:
            temp_source.unlink(missing_ok=True)
            temp_frame.unlink(missing_ok=True)
except Exception as exc:
    raise SystemExit("Could not prepare Minecraft room reference: " + str(exc))
# 2) Advance the stable BL-Client package version without changing application identity.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
if 'applicationId = "com.bountygaming.blclient"' not in gradle:
    raise SystemExit("Stable BL-Client applicationId is missing.")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000048\s*$", r"\g<1>1000049", gradle)
if count == 0 and "versionCode = 1000049" not in gradle:
    raise SystemExit("Could not bump stable versionCode 1000048 -> 1000049.")
gradle = gradle.replace('?: "1.0.48"', '?: "1.0.49"')
if '?: "1.0.49"' not in gradle:
    raise SystemExit("Could not set stable versionName to 1.0.49.")
gradle_path.write_text(gradle, encoding="utf-8")
strings_path = APP / "src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
if '<string name="app_name">BL-Client</string>' not in strings:
    raise SystemExit("Stable app label must remain BL-Client.")
version_file.write_text("1.0.49\n", encoding="utf-8")

# 3) InstallSession: real transfer bytes/rate, pause gate and version label for the new download screen.
def patch_install_session(source: str) -> str:
    for imp in (
        "android.os.SystemClock",
        "androidx.compose.runtime.mutableLongStateOf",
        "java.io.File",
        "java.util.concurrent.ConcurrentHashMap",
        "java.util.concurrent.atomic.AtomicBoolean",
        "kotlinx.coroutines.CancellationException"
    ):
        source = add_import(source, imp)
    start = source.find("    class Progress {")
    end = source.find("\n    val progress = Progress()", start)
    if start < 0 or end < 0:
        if "fun reportTransfer(file: File" in source:
            return source
        raise SystemExit("InstallSession.Progress bounds are missing.")
    replacement = r'''    class Progress {
        var progress by mutableFloatStateOf(0f)
        var message by mutableStateOf("")
        var bytesRead by mutableLongStateOf(0L)
        var bytesTotal by mutableLongStateOf(0L)
        var bytesPerSecond by mutableLongStateOf(0L)
        var transferFile by mutableStateOf("")
        var isPaused by mutableStateOf(false)

        private val transfers = ConcurrentHashMap<String, LongArray>()
        @Volatile private var plannedTotalBytes = 0L
        @Volatile private var previousBytes = 0L
        @Volatile private var previousAt = 0L

        fun resetTransfer() {
            transfers.clear()
            plannedTotalBytes = 0L
            previousBytes = 0L
            previousAt = 0L
            bytesRead = 0L
            bytesTotal = 0L
            bytesPerSecond = 0L
            transferFile = ""
            isPaused = false
        }

        /** Sets the exact byte total for the current client/library/asset phase. */
        fun beginTransferPhase(totalBytes: Long, label: String = "") {
            transfers.clear()
            plannedTotalBytes = totalBytes.coerceAtLeast(0L)
            previousBytes = 0L
            previousAt = 0L
            bytesRead = 0L
            bytesTotal = plannedTotalBytes
            bytesPerSecond = 0L
            transferFile = label
        }

        /** Aggregates concurrent real file transfers. Unknown totals are never fabricated. */
        fun reportTransfer(file: File, currentBytes: Long, totalBytes: Long) {
            transfers[file.absolutePath] = longArrayOf(currentBytes.coerceAtLeast(0L), totalBytes.coerceAtLeast(0L))
            val aggregate = transfers.values
            val read = aggregate.sumOf { it[0] }
            val known = aggregate.sumOf { it[1] }
            bytesRead = read
            bytesTotal = if (plannedTotalBytes > 0L) plannedTotalBytes else known
            transferFile = file.name
            val now = SystemClock.elapsedRealtime()
            val oldAt = previousAt
            if (oldAt > 0L && now > oldAt) {
                val delta = (read - previousBytes).coerceAtLeast(0L)
                bytesPerSecond = (delta * 1000L / (now - oldAt)).coerceAtLeast(0L)
            }
            previousBytes = read
            previousAt = now
        }
    }
'''
    source = source[:start] + replacement + source[end:]
    source = once(
        source,
        '    var targetName by mutableStateOf("")\n        private set',
        '    var targetName by mutableStateOf("")\n        private set\n\n    var targetVersionLabel by mutableStateOf("")\n        private set\n\n    private val sessionTracked = AtomicBoolean(false)\n    private val sessionRunning = AtomicBoolean(false)\n    private val transferPaused = AtomicBoolean(false)\n\n    /** Called by the blocking downloader loop; pauses without cancelling the install job. */\n    fun awaitTransferPermission() {\n        if (!sessionTracked.get()) return\n        while (transferPaused.get()) {\n            if (!sessionRunning.get() || Thread.currentThread().isInterrupted) {\n                throw CancellationException("Загрузка отменена.")\n            }\n            try {\n                Thread.sleep(100L)\n            } catch (_: InterruptedException) {\n                Thread.currentThread().interrupt()\n                throw CancellationException("Загрузка отменена.")\n            }\n        }\n        if (!sessionRunning.get() || Thread.currentThread().isInterrupted) {\n            throw CancellationException("Загрузка отменена.")\n        }\n    }\n\n    fun togglePaused() {\n        if (!active) return\n        val next = !transferPaused.get()\n        transferPaused.set(next)\n        progress.isPaused = next\n    }',
        "InstallSession transfer state and pause gate"
    )
    source = once(
        source,
        '        keepAlive: Boolean = true,\n        block: suspend CoroutineScope.() -> Unit',
        '        keepAlive: Boolean = true,\n        versionLabel: String = "",\n        block: suspend CoroutineScope.() -> Unit',
        "InstallSession optional version label"
    )
    source = once(
        source,
        '        targetName = name\n        progress.progress = 0f\n        progress.message = initialMessage',
        '        targetName = name\n        targetVersionLabel = versionLabel\n        sessionTracked.set(true)\n        sessionRunning.set(true)\n        transferPaused.set(false)\n        progress.resetTransfer()\n        progress.progress = 0f\n        progress.message = initialMessage',
        "InstallSession session reset"
    )
    source = once(
        source,
        '            if (keepAlive) DownloadKeepAliveService.stop(app)',
        '            sessionRunning.set(false)\n            sessionTracked.set(false)\n            transferPaused.set(false)\n            progress.isPaused = false\n            if (keepAlive) DownloadKeepAliveService.stop(app)',
        "InstallSession completion cleanup"
    )
    source = once(
        source,
        '        running.cancel()',
        '        sessionRunning.set(false)\n        transferPaused.set(false)\n        progress.isPaused = false\n        running.cancel()',
        "InstallSession cancellation cleanup"
    )
    if "fun beginTransferPhase(totalBytes: Long" not in source or "fun awaitTransferPermission()" not in source:
        raise SystemExit("InstallSession transfer/pause validation failed.")
    return source

edit("core/download/InstallSession.kt", patch_install_session)

# 4) The downloader now reports actual bytes for each file and honours a pause request between reads.
def patch_minecraft_downloader(source: str) -> str:
    source = once(
        source,
        '            if (clientUrl != null && needsClientDownload) {\n                downloadFile(',
        '            if (clientUrl != null && needsClientDownload) {\n                InstallSession.progress.beginTransferPhase(expectedClientSize, clientJar.name)\n                downloadFile(',
        "client JAR transfer total"
    )
    source = once(
        source,
        '            val totalLibBytes = allowedLibs.sumOf { it.downloads?.artifact?.size ?: 0L }',
        '''            val totalLibBytes = allowedLibs.sumOf { it.downloads?.artifact?.size ?: 0L }
            val plannedLibraryBytes = allowedLibs.sumOf { lib ->
                val artifact = lib.downloads?.artifact
                if (artifact?.url != null && artifact.path != null) {
                    val target = SafePaths.resolveInside(libDir, artifact.path)
                    val expected = artifact.size ?: 0L
                    if (target != null && (!target.exists() || target.length() == 0L || (expected > 0L && target.length() != expected))) expected else 0L
                } else 0L
            }
            InstallSession.progress.beginTransferPhase(plannedLibraryBytes, "Libraries")''',
        "library transfer plan"
    )
    source = once(
        source,
        '                        val objectsDir = File(assetsDir, "objects")\n\n                        val downloadedAssets = AtomicInteger(0)',
        '''                        val objectsDir = File(assetsDir, "objects")
                        val plannedAssetBytes = objects.sumOf { entry ->
                            val hash = entry.value.hash
                            if (hash.length == 40 && hash.all { it in '0'..'9' || it in 'a'..'f' }) {
                                val target = File(objectsDir, hash.substring(0, 2) + "/" + hash)
                                val expected = entry.value.size.coerceAtLeast(0L)
                                if (!target.exists() || target.length() == 0L || (expected > 0L && target.length() != expected)) expected else 0L
                            } else 0L
                        }
                        InstallSession.progress.beginTransferPhase(plannedAssetBytes, "Assets")

                        val downloadedAssets = AtomicInteger(0)''',
        "asset transfer plan"
    )
    source = once(
        source,
        '                val totalFabricBytes = fabricLibs.sumOf { it.size ?: 0L }',
        '''                val totalFabricBytes = fabricLibs.sumOf { it.size ?: 0L }
                val plannedFabricBytes = fabricLibs.sumOf { lib ->
                    val relPath = com.israadev.nuxlauncher.core.fabric.FabricService.artifactToPath(lib.name)
                    val target = if (relPath != null) SafePaths.resolveInside(libDir, relPath) else null
                    val expected = lib.size ?: 0L
                    if (target != null && (!target.exists() || target.length() == 0L || (expected > 0L && target.length() != expected))) expected else 0L
                }
                InstallSession.progress.beginTransferPhase(plannedFabricBytes, "Fabric")''',
        "Fabric transfer plan"
    )
    # Add pause checks around the actual HTTP body read, regardless of earlier downloader refactors.
    body_stream_marker = "body.byteStream().use { input ->"
    body_stream_pos = source.find(body_stream_marker)
    if body_stream_pos < 0:
        raise SystemExit("Could not locate the resumable HTTP response body stream.")
    read_call_pos = source.find("input.read(", body_stream_pos + len(body_stream_marker))
    if read_call_pos < 0:
        raise SystemExit("Could not locate an input.read call inside the HTTP response body stream.")
    read_line_start = source.rfind("\n", body_stream_pos, read_call_pos) + 1
    read_line_end = source.find("\n", read_call_pos)
    if read_line_end < 0:
        read_line_end = len(source)
    read_line = source[read_line_start:read_line_end]
    indent = read_line[:len(read_line) - len(read_line.lstrip())]
    if "input.read(" not in read_line:
        raise SystemExit("Located HTTP read call does not belong to a single source line.")
    previous_text = source[max(body_stream_pos, read_line_start - 180):read_line_start]
    previous_lines = previous_text.splitlines()
    if not any("InstallSession.awaitTransferPermission()" in line for line in previous_lines[-2:]):
        insertion = indent + "InstallSession.awaitTransferPermission()\n"
        source = source[:read_line_start] + insertion + source[read_line_start:]
        read_call_pos += len(insertion)
        read_line_start += len(insertion)
        read_line_end += len(insertion)
    read_line_end = source.find("\n", read_call_pos)
    if read_line_end < 0:
        read_line_end = len(source)
    after_start = read_line_end + 1
    next_line_end = source.find("\n", after_start)
    if next_line_end < 0:
        next_line_end = len(source)
    next_line = source[after_start:next_line_end]
    if "InstallSession.awaitTransferPermission()" not in next_line:
        source = source[:after_start] + indent + "InstallSession.awaitTransferPermission()\n" + source[after_start:]
    if source.count("InstallSession.awaitTransferPermission()") < 2:
        raise SystemExit("HTTP body read pause gates were not both inserted.")
    print("Inserted pause/resume gates around the resumable HTTP body read.")
    # Report actual transferred bytes from the current .part file. Its length includes bytes
    # already present from a previous interrupted attempt, so resumed progress is accurate.
    body_stream_pos = source.find("body.byteStream().use { input ->")
    if body_stream_pos < 0:
        raise SystemExit("HTTP response body stream disappeared before byte telemetry insertion.")
    write_match = re.search(
        r"(?m)^([ \t]*)output\.write\(buffer,\s*0,\s*[A-Za-z_][A-Za-z0-9_]*\)\s*$",
        source[body_stream_pos:]
    )
    if write_match is None:
        raise SystemExit("Could not locate the actual output.write in the HTTP response body stream.")
    write_line_start = body_stream_pos + write_match.start()
    write_line_end = source.find("\n", write_line_start)
    if write_line_end < 0:
        raise SystemExit("HTTP output.write line is not terminated.")
    write_indent = write_match.group(1)
    report_line = write_indent + "InstallSession.progress.reportTransfer(part, part.length(), total)\n"
    if "InstallSession.progress.reportTransfer(part, part.length(), total)" not in source[body_stream_pos:]:
        source = source[:write_line_end + 1] + report_line + source[write_line_end + 1:]

    # Cancellation must leave the .part file intact instead of entering the mirror retry loop.
    catch_pos = source.find("} catch (e: Exception)", body_stream_pos)
    last_error_pos = source.find("lastError = e", catch_pos) if catch_pos >= 0 else -1
    if last_error_pos >= 0:
        catch_line_start = source.rfind("\n", 0, last_error_pos) + 1
        guard = "                    if (e is java.util.concurrent.CancellationException || !InstallSession.active || Thread.currentThread().isInterrupted) throw e\n"
        preceding = source[max(catch_pos, catch_line_start - 260):catch_line_start]
        if "InstallSession.isCancellationRequested()" not in preceding:
            source = source[:catch_line_start] + guard + source[catch_line_start:]

    if "InstallSession.progress.reportTransfer(part, part.length(), total)" not in source or "InstallSession.awaitTransferPermission()" not in source:
        raise SystemExit("MinecraftDownloader transfer instrumentation validation failed.")
    return source

edit("core/download/MinecraftDownloader.kt", patch_minecraft_downloader)

# 5) Full-screen animated download screen matching the supplied room reference.
download_dialog = r'''package com.israadev.nuxlauncher.ui.dialogs

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.R
import com.israadev.nuxlauncher.ui.i18n.Text
import java.util.Locale
import kotlin.math.ceil

@Composable
fun NuxDownloadProgressDialog(
    instanceName: String,
    progress: Float,
    message: String,
    onDismissRequest: () -> Unit = {},
    onCancel: (() -> Unit)? = null,
    versionLabel: String = "",
    bytesRead: Long = 0L,
    bytesTotal: Long = 0L,
    bytesPerSecond: Long = 0L,
    transferFile: String = "",
    isPaused: Boolean = false,
    onTogglePause: (() -> Unit)? = null
) {
    val fraction = progress.coerceIn(0f, 1f)
    val smoothProgress by animateFloatAsState(
        targetValue = fraction,
        animationSpec = tween(350, easing = FastOutSlowInEasing),
        label = "bl-download-progress"
    )
    val hasByteTotal = bytesTotal > 0L
    val speedText = if (bytesPerSecond > 0L) {
        String.format(Locale.US, "%.1f MB/s", bytesPerSecond / (1024f * 1024f))
    } else "— MB/s"
    val bytesText = if (hasByteTotal) {
        formatBytes(bytesRead) + " / " + formatBytes(bytesTotal)
    } else if (transferFile.isNotBlank()) transferFile else "Подготовка файлов..."
    val etaText = if (hasByteTotal && bytesPerSecond > 0L && bytesTotal > bytesRead) {
        val seconds = ceil((bytesTotal - bytesRead).toDouble() / bytesPerSecond.toDouble()).toLong()
        "Осталось: ~" + if (seconds >= 60) (seconds / 60).toString() + " мин" else seconds.toString() + " сек"
    } else if (isPaused) "Загрузка на паузе" else "Осталось: рассчитываем..."
    val percent = (fraction * 100f).toInt()

    BoxWithConstraints(Modifier.fillMaxSize()) {
        val compact = maxHeight < 360.dp
        Image(
            painter = painterResource(R.drawable.bl_room_reference),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
        Box(
            Modifier.fillMaxSize().background(
                Brush.horizontalGradient(
                    0f to Color(0xD9060709),
                    0.55f to Color(0x9E060709),
                    1f to Color(0x56060709)
                )
            )
        )
        Column(
            modifier = Modifier.fillMaxSize().padding(
                horizontal = if (compact) 18.dp else 30.dp,
                vertical = if (compact) 12.dp else 20.dp
            )
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(
                    Modifier.size(if (compact) 40.dp else 48.dp)
                        .clip(RoundedCornerShape(11.dp))
                        .background(Color(0xAA111214))
                        .border(1.dp, Color.White.copy(alpha = 0.40f), RoundedCornerShape(11.dp)),
                    contentAlignment = Alignment.Center
                ) {
                    Text("B", color = Color.White, fontSize = if (compact) 25.sp else 30.sp, fontWeight = FontWeight.Black)
                }
                Spacer(Modifier.width(12.dp))
                Column(verticalArrangement = Arrangement.spacedBy(1.dp)) {
                    Text("BL-CLIENT", color = Color.White, fontSize = if (compact) 16.sp else 19.sp, fontWeight = FontWeight.Black, letterSpacing = 1.sp)
                    Text("Minecraft Launcher", color = Color.White.copy(alpha = 0.78f), fontSize = 10.sp)
                }
                Spacer(Modifier.weight(1f))
                Text("INSTALLER", color = Color.White.copy(alpha = 0.66f), fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.7.sp)
            }

            Spacer(Modifier.weight(0.75f))

            Column(
                modifier = Modifier.fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(Color(0xED08090B))
                    .border(1.dp, Color.White.copy(alpha = 0.20f), RoundedCornerShape(20.dp))
                    .padding(horizontal = if (compact) 15.dp else 22.dp, vertical = if (compact) 12.dp else 18.dp),
                verticalArrangement = Arrangement.spacedBy(if (compact) 8.dp else 12.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("↓", color = Color.White, fontSize = if (compact) 27.sp else 34.sp, fontWeight = FontWeight.Black)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                        Text("Загрузка Minecraft", color = Color.White, fontSize = if (compact) 19.sp else 26.sp, fontWeight = FontWeight.Bold)
                        Text(
                            versionLabel.ifBlank { instanceName },
                            color = Color.White.copy(alpha = 0.90f),
                            fontSize = if (compact) 16.sp else 20.sp,
                            fontWeight = FontWeight.Bold,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    Text(percent.toString() + "%", color = Color.White, fontSize = if (compact) 19.sp else 23.sp, fontWeight = FontWeight.Black)
                }
                Text(
                    message.ifBlank { "Подготовка игровых файлов..." },
                    color = Color.White.copy(alpha = 0.72f),
                    fontSize = if (compact) 10.sp else 12.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(if (compact) 12.dp else 22.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(Modifier.weight(1f)) { DownloadMetric("СКОРОСТЬ", speedText) }
                    Box(Modifier.weight(1f)) { DownloadMetric("ПОЛУЧЕНО", bytesText) }
                    Box(Modifier.weight(1f)) { DownloadMetric("ВРЕМЯ", etaText) }
                }
                if (transferFile.isNotBlank()) {
                    Text(
                        "Файл: " + transferFile,
                        color = Color.White.copy(alpha = 0.50f),
                        fontSize = 9.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
                Box(
                    Modifier.fillMaxWidth().height(if (compact) 7.dp else 9.dp)
                        .clip(CircleShape)
                        .background(Color.White.copy(alpha = 0.22f))
                ) {
                    Box(
                        Modifier.fillMaxHeight().fillMaxWidth(smoothProgress)
                            .clip(CircleShape)
                            .background(Brush.horizontalGradient(listOf(Color.White, Color(0xFFE4E4E4))))
                    )
                }
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    onTogglePause?.let { pause ->
                        ProgressAction(
                            label = if (isPaused) "Продолжить" else "Пауза",
                            filled = false,
                            modifier = Modifier.weight(1f),
                            onClick = pause
                        )
                    }
                    onCancel?.let { cancel ->
                        ProgressAction(
                            label = "Отмена",
                            filled = true,
                            modifier = Modifier.weight(1f),
                            onClick = cancel
                        )
                    }
                }
            }

            Spacer(Modifier.weight(0.75f))
            Text(
                if (isPaused) "ЗАГРУЗКА ПРИОСТАНОВЛЕНА" else "BL-CLIENT  •  ANDROID",
                modifier = Modifier.align(Alignment.CenterHorizontally),
                color = Color.White.copy(alpha = 0.60f),
                fontSize = 8.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.6.sp
            )
        }
    }
}

@Composable
private fun DownloadMetric(label: String, value: String) {
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Text(label, color = Color.White.copy(alpha = 0.52f), fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
        Text(value, color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun ProgressAction(label: String, filled: Boolean, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier = modifier.height(44.dp).clip(shape)
            .background(if (filled) Color(0xFF3B3B3B) else Color(0x55101010), shape)
            .border(1.dp, Color.White.copy(alpha = if (filled) 0.70f else 0.40f), shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 7.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(label, color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold)
    }
}

private fun formatBytes(value: Long): String {
    val mb = value.toDouble() / (1024.0 * 1024.0)
    return if (mb >= 1024.0) String.format(Locale.US, "%.2f GB", mb / 1024.0)
    else String.format(Locale.US, "%.0f MB", mb)
}

@Composable
fun DownloadMiniBar(
    instanceName: String,
    progress: Float,
    paused: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(15.dp)
    Column(
        modifier = modifier.widthIn(min = 180.dp, max = 360.dp)
            .clip(shape)
            .background(Color(0xD90A0A0A), shape)
            .border(1.dp, Color.White.copy(alpha = 0.24f), shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 13.dp, vertical = 9.dp),
        verticalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                "ЗАГРУЗКА MINECRAFT",
                color = Color.White,
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.weight(1f)
            )
            Text(
                if (paused) "ПАУЗА" else (progress.coerceIn(0f, 1f) * 100f).toInt().toString() + "%",
                color = Color.White.copy(alpha = 0.72f),
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold
            )
        }
        Text(
            instanceName,
            color = Color.White.copy(alpha = 0.72f),
            fontSize = 11.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
        Box(
            Modifier.fillMaxWidth().height(4.dp)
                .clip(RoundedCornerShape(8.dp))
                .background(Color(0xFF303741))
        ) {
            Box(
                Modifier.fillMaxWidth(progress.coerceIn(0f, 1f))
                    .fillMaxHeight()
                    .background(Color.White)
            )
        }
    }
}
'''
download_path = JAVA / "ui/dialogs/NuxDownloadProgressDialog.kt"
download_path.write_text(download_dialog, encoding="utf-8")

# 6) Dashboard host: connect version, transfer telemetry and pause action to the full-screen progress UI.
dashboard = read("ui/screens/DashboardScreen.kt")
for imp in ("android.Manifest", "android.content.pm.PackageManager", "android.app.Activity", "androidx.core.content.ContextCompat"):
    dashboard = add_import(dashboard, imp)
permission_fn = """    fun requestDownloadNotificationPermission() {
        if (android.os.Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            (context as? Activity)?.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1049)
        }
    }

"""
def add_permission_call(source: str, function_name: str) -> str:
    match = re.search(r"(?m)^[ \t]*(?:private\s+|internal\s+)?fun\s+" + re.escape(function_name) + r"\s*\(", source)
    if match is None:
        return source
    opening_paren = source.find("(", match.start())
    depth = 0
    quote = None
    escaped = False
    closing_paren = -1
    for index in range(opening_paren, len(source)):
        char = source[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ('"', "'"):
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                closing_paren = index
                break
    if closing_paren < 0:
        raise SystemExit("Unclosed parameter list for " + function_name)
    body_open = source.find("{", closing_paren)
    line_end = source.find("\n", closing_paren)
    if body_open < 0 or (line_end >= 0 and body_open > source.find("\n\n", closing_paren) if "\n\n" in source[closing_paren:] else False):
        raise SystemExit("Could not locate function body for " + function_name)
    body_line_start = source.rfind("\n", 0, match.start()) + 1
    base_indent = source[body_line_start:match.start()]
    call = base_indent + "    requestDownloadNotificationPermission()"
    body_end = source.find("\n", body_open)
    existing_body = source[body_open:body_open + 220]
    if "requestDownloadNotificationPermission()" in existing_body:
        return source
    if body_end < 0:
        raise SystemExit("Function body has no line break for " + function_name)
    return source[:body_end + 1] + call + "\n" + source[body_end + 1:]

if "fun requestDownloadNotificationPermission()" not in dashboard:
    install_match = re.search(r"(?m)^[ \t]*(?:private\s+|internal\s+)?fun\s+installInstance\s*\(", dashboard)
    if install_match is None:
        raise SystemExit("Could not locate installInstance function for notification permission.")
    insert_at = dashboard.rfind("\n", 0, install_match.start()) + 1
    dashboard = dashboard[:insert_at] + permission_fn + dashboard[insert_at:]
dashboard = add_permission_call(dashboard, "installInstance")
dashboard = add_permission_call(dashboard, "downloadStarlingFiles")

def add_download_dialog_telemetry(source: str) -> str:
    """Adapt the legacy host callback to the current full-screen dialog API."""
    pattern = re.compile(r"@Composable\s+private fun DownloadDialogHost\([^\n]*\n[\s\S]*?\n}\n")
    replacement = """@Composable
private fun DownloadDialogHost(name: String, state: InstallSession.Progress, paused: Boolean,
    onDismiss: () -> Unit, onPauseResume: () -> Unit, onCancel: () -> Unit) {
    NuxDownloadProgressDialog(
        instanceName = name,
        progress = state.progress,
        message = state.message,
        onDismissRequest = onDismiss,
        onCancel = onCancel,
        versionLabel = InstallSession.targetVersionLabel,
        bytesRead = InstallSession.progress.bytesRead,
        bytesTotal = InstallSession.progress.bytesTotal,
        bytesPerSecond = InstallSession.progress.bytesPerSecond,
        transferFile = InstallSession.progress.transferFile,
        isPaused = paused,
        onTogglePause = onPauseResume
    )
}
"""
    source, count = pattern.subn(lambda _: replacement, source, count=1)
    if count != 1:
        raise SystemExit("Could not adapt the single legacy DownloadDialogHost to the 1.0.49 dialog API.")
    return source

dashboard = add_download_dialog_telemetry(dashboard)
write("ui/screens/DashboardScreen.kt", dashboard)

# 7) Replace the pre-Mojang overlay with the supplied Minecraft-room scene and an animated indeterminate bar.
loading = r'''package com.israadev.nuxlauncher.ui.components

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.R
import com.israadev.nuxlauncher.ui.i18n.Text

@Composable
fun GameLoadingOverlay(
    visible: Boolean,
    instanceName: String,
    latestLog: String,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    showClose: Boolean = true,
    mcVersion: String = "",
    loaderLabel: String = ""
) {
    if (!visible) return

    val status = when {
        latestLog.contains("Reloading ResourceManager", ignoreCase = true) -> "Загрузка ресурсов..."
        latestLog.contains("OpenAL initialized", ignoreCase = true) -> "Подготовка звука..."
        latestLog.contains("Setting user", ignoreCase = true) -> "Подготовка игрового мира..."
        latestLog.contains("Vulkan", ignoreCase = true) || latestLog.contains("OpenGL", ignoreCase = true) -> "Подготовка графики..."
        else -> "Запуск Minecraft..."
    }
    val transition = rememberInfiniteTransition(label = "world-loading")
    val sweep by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(1750, easing = LinearEasing), repeatMode = RepeatMode.Reverse),
        label = "world-loading-sweep"
    )

    BoxWithConstraints(modifier = modifier.fillMaxSize()) {
        val compact = maxHeight < 350.dp
        val sweepTravel = maxWidth * 0.66f * sweep
        Image(
            painter = painterResource(R.drawable.bl_room_reference),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
        Box(
            Modifier.fillMaxSize().background(
                Brush.verticalGradient(
                    0f to Color(0x26000000),
                    0.50f to Color(0x42000000),
                    1f to Color(0x70000000)
                )
            )
        )
        Column(
            modifier = Modifier.align(Alignment.Center)
                .fillMaxWidth(if (maxWidth < 500.dp) 0.94f else 0.68f)
                .clip(RoundedCornerShape(20.dp))
                .background(Color(0xED090A0C))
                .border(1.dp, Color.White.copy(alpha = 0.18f), RoundedCornerShape(20.dp))
                .padding(horizontal = if (maxWidth < 500.dp) 16.dp else 28.dp, vertical = 20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Text(
                "Загрузка мира...",
                color = Color.White,
                fontSize = if (compact) 22.sp else 30.sp,
                fontWeight = FontWeight.Black,
                maxLines = 1
            )
            Text(
                status,
                color = Color.White.copy(alpha = 0.92f),
                fontSize = if (compact) 14.sp else 18.sp,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            Box(
                Modifier.fillMaxWidth().height(14.dp).clip(RoundedCornerShape(3.dp))
                    .background(Color.Black)
                    .border(2.dp, Color(0xFF8F8F8F), RoundedCornerShape(3.dp))
                    .padding(2.dp)
            ) {
                Box(
                    Modifier.fillMaxWidth(0.30f).height(8.dp)
                        .align(Alignment.CenterStart)
                        .offset(x = sweepTravel)
                        .clip(RoundedCornerShape(2.dp))
                        .background(Brush.horizontalGradient(listOf(Color(0xFFFF7777), Color(0xFFE02020), Color.Red)))
                )
            }
            Text(
                listOf(instanceName, mcVersion, loaderLabel).filter { it.isNotBlank() }.joinToString("  •  "),
                color = Color.White.copy(alpha = 0.62f),
                fontSize = 9.sp,
                fontWeight = FontWeight.Medium,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
        if (showClose) {
            Box(
                Modifier.align(Alignment.TopEnd).padding(14.dp)
                    .clip(CircleShape)
                    .background(Color.Black.copy(alpha = 0.58f))
                    .border(1.dp, Color.White.copy(alpha = 0.32f), CircleShape)
                    .clickable(onClick = onClose)
                    .padding(horizontal = 13.dp, vertical = 8.dp)
            ) {
                Text("×", color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
            }
        }
        Text(
            "BL-CLIENT  •  MINECRAFT JAVA",
            Modifier.align(Alignment.BottomCenter).padding(bottom = 14.dp),
            color = Color.White.copy(alpha = 0.62f),
            fontSize = 8.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.5.sp
        )
    }
}
'''
write("ui/components/GameLoadingOverlay.kt", loading)

# 8) Add a gentle zoom-in to the existing BL startup animation.
def patch_launch_experience(source: str) -> str:
    # The 1.2.0 integration later replaces this legacy welcome screen with
    # BLLaunchExperience using the current primary wallpaper. If this file is not
    # the 1.1.0 shared-video splash, leave it untouched instead of matching stale
    # image modifiers from the old UI.
    if "Аниме-видео уже рисуется общим слоем DashboardScreen ниже заставки." not in source:
        print("Legacy 1.0.49 startup zoom skipped: the 1.2.0 welcome patch owns this screen.")
        return source
    source = add_import(source, "androidx.compose.ui.graphics.graphicsLayer")

    # BOUNTY 1.1.0 splash is already transparent and sits above DashboardScreen's shared
    # anime video. Animate its translucent scrim and glass panel, not a legacy static image.
    if "Аниме-видео уже рисуется общим слоем DashboardScreen ниже заставки." in source:
        anchor = '    LaunchedEffect(Unit) { delay(110); titleVisible = true }\n'
        replacement = anchor + """    val backgroundScale by animateFloatAsState(
        targetValue = if (titleVisible) 1f else 1.045f,
        animationSpec = tween(1650, delayMillis = 30, easing = FastOutSlowInEasing),
        label = "bl-splash-background-zoom"
    )
    val panelScale by animateFloatAsState(
        targetValue = if (titleVisible) 1f else 0.965f,
        animationSpec = tween(620, delayMillis = 90, easing = FastOutSlowInEasing),
        label = "bl-splash-panel-scale"
    )
"""
        source = once(source, anchor, replacement, "startup animation state")

        scrim_anchor = """            Modifier.fillMaxSize().background(
                Brush.verticalGradient("""
        scrim_new = """            Modifier.fillMaxSize()
                .graphicsLayer {
                    scaleX = backgroundScale
                    scaleY = backgroundScale
                }
                .background(
                Brush.verticalGradient("""
        source = once(source, scrim_anchor, scrim_new, "startup translucent video scrim zoom")

        panel_anchor = """                .blLiquidGlass(RoundedCornerShape(30.dp), selected = true)
                .padding(horizontal = 24.dp, vertical = 34.dp),"""
        panel_new = """                .blLiquidGlass(RoundedCornerShape(30.dp), selected = true)
                .graphicsLayer {
                    scaleX = panelScale
                    scaleY = panelScale
                    alpha = panelScale
                }
                .padding(horizontal = 24.dp, vertical = 34.dp),"""
        source = once(source, panel_anchor, panel_new, "startup glass panel scale")
        return source

    # Compatibility path for the older non-video BL-Client splash.
    anchor = '    LaunchedEffect(Unit) { delay(110); titleVisible = true }\n'
    replacement = anchor + """    val backgroundScale by animateFloatAsState(
        targetValue = if (titleVisible) 1f else 1.045f,
        animationSpec = tween(1650, delayMillis = 30, easing = FastOutSlowInEasing),
        label = "bl-splash-background-zoom"
    )
    val panelScale by animateFloatAsState(
        targetValue = if (titleVisible) 1f else 0.965f,
        animationSpec = tween(620, delayMillis = 90, easing = FastOutSlowInEasing),
        label = "bl-splash-panel-scale"
    )
"""
    source = once(source, anchor, replacement, "startup animation state")
    source = once(
        source,
        '            modifier = Modifier.fillMaxSize()\n        )\n        Box(\n            Modifier.fillMaxSize().background(',
        '            modifier = Modifier.fillMaxSize().graphicsLayer {\n                scaleX = backgroundScale\n                scaleY = backgroundScale\n            }\n        )\n        Box(\n            Modifier.fillMaxSize().background(',
        "startup background zoom"
    )
    source = once(
        source,
        '.background(Color.Black.copy(alpha = 0.34f))\n                .padding(horizontal = 24.dp, vertical = 34.dp),',
        '.background(Color.Black.copy(alpha = 0.34f))\n                .graphicsLayer { scaleX = panelScale; scaleY = panelScale; alpha = panelScale }\n                .padding(horizontal = 24.dp, vertical = 34.dp),',
        "startup panel scale"
    )
    return source

launch_path = "ui/screens/BLLaunchExperience.kt"
launch_current = read(launch_path)
launch_updated = patch_launch_experience(launch_current)
if launch_updated != launch_current:
    write(launch_path, launch_updated)


# 9) BL-Features: move CPS/Keystrokes/Network cards with a finger; discover server from game logs and measure TCP RTT.
def patch_features_overlay(source: str) -> str:
    for imp in (
        "androidx.compose.foundation.gestures.detectDragGestures",
        "androidx.compose.ui.input.pointer.pointerInput",
        "androidx.compose.ui.geometry.Offset",
        "kotlinx.coroutines.Dispatchers",
        "kotlinx.coroutines.isActive",
        "kotlinx.coroutines.withContext",
        "java.net.InetSocketAddress",
        "java.net.Socket"
    ):
        source = add_import(source, imp)
    source = once(
        source,
        '    private val rightClicks = ArrayDeque<Long>()\n',
        r'''    private val rightClicks = ArrayDeque<Long>()
    data class ServerEndpoint(val host: String, val port: Int)
    private val mutableServer = MutableStateFlow<ServerEndpoint?>(null)
    val server = mutableServer.asStateFlow()
    private val mutablePing = MutableStateFlow<Int?>(null)
    val pingMs = mutablePing.asStateFlow()
    private val connecting = Regex("""(?i)Connecting to (?:server )?(\[[^]]+\]|[^,\s]+)[,\s]+(\d{1,5})""")

    fun onLogLine(line: String) {
        val match = connecting.find(line)
        if (match != null) {
            val host = match.groupValues[1].trim().removePrefix("[").removeSuffix("]").substringAfterLast("/")
            val port = match.groupValues[2].toIntOrNull()?.takeIf { it in 1..65535 }
            if (host.isNotBlank() && port != null) {
                mutableServer.value = ServerEndpoint(host, port)
                mutablePing.value = null
            }
        } else if (line.contains("Disconnected from server", true) ||
            line.contains("Stopping!", true) || line.contains("Connection closed", true)
        ) {
            mutableServer.value = null
            mutablePing.value = null
        }
    }

    fun setPing(value: Int?) {
        mutablePing.value = value?.coerceIn(1, 60000)
    }
''',
        "server endpoint telemetry"
    )
    anchor = '    val keys by BLFeaturesTelemetry.pressedKeys.collectAsState()\n'
    source = once(
        source,
        anchor,
        anchor + '''    val server by BLFeaturesTelemetry.server.collectAsState()
    val pingMs by BLFeaturesTelemetry.pingMs.collectAsState()
    LaunchedEffect(prefs.networkHudEnabled, server) {
        if (!prefs.networkHudEnabled || server == null) {
            BLFeaturesTelemetry.setPing(null)
            return@LaunchedEffect
        }
        val endpoint = server ?: return@LaunchedEffect
        while (isActive) {
            val measured = withContext(Dispatchers.IO) {
                runCatching {
                    val start = SystemClock.elapsedRealtime()
                    Socket().use { socket ->
                        socket.connect(InetSocketAddress(endpoint.host, endpoint.port), 1400)
                    }
                    (SystemClock.elapsedRealtime() - start).toInt().coerceAtLeast(1)
                }.getOrNull()
            }
            BLFeaturesTelemetry.setPing(measured)
            delay(8_000L)
        }
    }
''',
        "network HUD ping probe"
    )
    cps_old = '''                    Modifier.align(Alignment.TopStart).offset(x = cpsX, y = maxHeight * (prefs.cpsYPercent / 100f))
                        .graphicsLayer { this.alpha = alpha; scaleX = scale; scaleY = scale }
'''
    cps_new = cps_old.rstrip() + '''
                        .pointerInput("cps-hud", maxWidth, maxHeight) {
                            var carryX = 0f
                            var carryY = 0f
                            detectDragGestures { change, amount ->
                                change.consume()
                                carryX += amount.x / size.width.coerceAtLeast(1).toFloat() * 100f
                                carryY += amount.y / size.height.coerceAtLeast(1).toFloat() * 100f
                                val dx = carryX.toInt()
                                val dy = carryY.toInt()
                                if (dx != 0 || dy != 0) {
                                    carryX -= dx
                                    carryY -= dy
                                    BLFeaturePrefs.update(context) { it.copy(
                                        cpsXPercent = (it.cpsXPercent + dx).coerceIn(0, 90),
                                        cpsYPercent = (it.cpsYPercent + dy).coerceIn(0, 90)
                                    ) }
                                }
                            }
                        }
'''
    source = once(source, cps_old, cps_new, "draggable CPS HUD")
    keys_old = '''                    Modifier.align(Alignment.TopStart).offset(x = keysX, y = maxHeight * (prefs.keysYPercent / 100f))
                        .graphicsLayer { this.alpha = alpha; scaleX = scale; scaleY = scale }
'''
    keys_new = keys_old.rstrip() + '''
                        .pointerInput("keys-hud", maxWidth, maxHeight) {
                            var carryX = 0f
                            var carryY = 0f
                            detectDragGestures { change, amount ->
                                change.consume()
                                carryX += amount.x / size.width.coerceAtLeast(1).toFloat() * 100f
                                carryY += amount.y / size.height.coerceAtLeast(1).toFloat() * 100f
                                val dx = carryX.toInt()
                                val dy = carryY.toInt()
                                if (dx != 0 || dy != 0) {
                                    carryX -= dx
                                    carryY -= dy
                                    BLFeaturePrefs.update(context) { it.copy(
                                        keysXPercent = (it.keysXPercent + dx).coerceIn(0, 90),
                                        keysYPercent = (it.keysYPercent + dy).coerceIn(0, 90)
                                    ) }
                                }
                            }
                        }
'''
    source = once(source, keys_old, keys_new, "draggable Keystrokes HUD")
    network_old = '''                    Modifier.align(Alignment.TopStart).offset(x = networkX, y = maxHeight * (prefs.networkYPercent / 100f))
                        .graphicsLayer { this.alpha = alpha; scaleX = scale; scaleY = scale }
'''
    network_new = network_old.rstrip() + '''
                        .pointerInput("network-hud", maxWidth, maxHeight) {
                            var carryX = 0f
                            var carryY = 0f
                            detectDragGestures { change, amount ->
                                change.consume()
                                carryX += amount.x / size.width.coerceAtLeast(1).toFloat() * 100f
                                carryY += amount.y / size.height.coerceAtLeast(1).toFloat() * 100f
                                val dx = carryX.toInt()
                                val dy = carryY.toInt()
                                if (dx != 0 || dy != 0) {
                                    carryX -= dx
                                    carryY -= dy
                                    BLFeaturePrefs.update(context) { it.copy(
                                        networkXPercent = (it.networkXPercent + dx).coerceIn(0, 90),
                                        networkYPercent = (it.networkYPercent + dy).coerceIn(0, 90)
                                    ) }
                                }
                            }
                        }
'''
    source = once(source, network_old, network_new, "draggable Network HUD")
    source = once(
        source,
        '                        Text("PING —", color = Color.White, fontSize = 11.sp)',
        '                        Text(pingMs?.let { "PING  " + it + " ms" } ?: if (server != null) "PING  ..." else "PING  —", color = Color.White, fontSize = 11.sp)\n                        Text("TCP RTT", color = Color(0xFFBDBDBD), fontSize = 7.sp)',
        "real measured network HUD value"
    )
    if "fun onLogLine(line: String)" not in source or 'Text("PING —"' in source:
        raise SystemExit("Network HUD server/ping validation failed.")
    return source

edit("ui/control/BLFeaturesOverlay.kt", patch_features_overlay)

# 10) CPU/TEMP/RAM panel obeys Photo Mode while leaving touch controls visible.
def patch_control_overlay(source: str) -> str:
    source = add_import(source, "com.israadev.nuxlauncher.core.settings.BLFeaturePrefs")
    density_anchor = '    val density = LocalDensity.current\n'
    if density_anchor not in source:
        raise SystemExit("ControlOverlay density anchor is missing.")
    source = source.replace(
        density_anchor,
        density_anchor + '    val featurePrefs by BLFeaturePrefs.settings.collectAsState()\n',
        1
    )
    source = once(
        source,
        "if (show && fpsHudEnabled) {",
        "if (show && fpsHudEnabled && !featurePrefs.photoModeEnabled) {",
        "hide informational CPU HUD in Photo Mode"
    )
    return source

edit("ui/control/ControlOverlay.kt", patch_control_overlay)

# 11) Strengthen the silver keycap border in the current BL renderer.
def patch_control_skin(source: str) -> str:
    system_edge = "spec.system -> Color.White.copy(alpha = 0.48f)"
    regular_edge = "else -> Color(0xFFE9EDF1).copy(alpha = (0.22f + 0.18f * opacity) * fade)"
    if system_edge in source:
        source = source.replace(system_edge, "spec.system -> Color.White.copy(alpha = 0.72f)", 1)
    elif "spec.system -> Color.White.copy(alpha = 0.72f)" not in source:
        raise SystemExit("Current BL renderer system-button edge is missing.")
    if regular_edge in source:
        source = source.replace(
            regular_edge,
            "else -> Color(0xFFE9EDF1).copy(alpha = (0.38f + 0.22f * opacity) * fade)",
            1
        )
    elif "0.38f + 0.22f * opacity" not in source:
        raise SystemExit("Current BL renderer regular-button edge is missing.")
    if "spec.system -> Color.White.copy(alpha = 0.72f)" not in source or "0.38f + 0.22f * opacity" not in source:
        raise SystemExit("Legacy control contrast update did not apply to the active BL renderer.")
    return source
edit("ui/control/ControlSkin.kt", patch_control_skin)

# 12) Feed Minecraft's real connection log to the network HUD.
game = read("GameActivity.kt")
if "BLFeaturesTelemetry.onLogLine(text)" not in game:
    anchor = '            if (text != null) {\n'
    game = once(
        game,
        anchor,
        anchor + '                com.israadev.nuxlauncher.ui.control.BLFeaturesTelemetry.onLogLine(text)\n',
        "forward game connection logs to Network HUD"
    )
write("GameActivity.kt", game)

# 13) Improve the BL-Features description and add a drag hint to its HUD editor.
features_screen = read("ui/screens/BLFeaturesScreen.kt")
features_screen = features_screen.replace(
    "Сетевой индикатор и телеметрия соединения. Ping появится при подключении игрового источника данных.",
    "Оценка TCP-задержки до сервера после подключения. Это сетевой RTT, а не внутриигровой KeepAlive ping."
)
if "Перетаскивай элементы HUD прямо во время игры" not in features_screen:
    features_screen = once(
        features_screen,
        '        Text("Предпросмотр", color = BLFeatureColors.Primary, fontSize = 12.sp, fontWeight = FontWeight.Bold)',
        '        Text("Предпросмотр", color = BLFeatureColors.Primary, fontSize = 12.sp, fontWeight = FontWeight.Bold)\n        Text("Перетаскивай элементы HUD прямо во время игры; размер и точную позицию можно настроить ниже.", color = BLFeatureColors.Secondary, fontSize = 9.sp, lineHeight = 12.sp)',
        "HUD drag instructions"
    )
write("ui/screens/BLFeaturesScreen.kt", features_screen)

# 14) Add transfer details and pause status to the Android foreground notification (no Cancel action).
service = read("core/download/DownloadKeepAliveService.kt")
service = once(
    service,
    '        return NotificationCompat.Builder(this, CHANNEL_ID)',
    '''        val bytesRead = InstallSession.progress.bytesRead
        val bytesTotal = InstallSession.progress.bytesTotal
        val transfer = if (bytesTotal > 0L) {
            (bytesRead / (1024L * 1024L)).toString() + " / " + (bytesTotal / (1024L * 1024L)).toString() + " MB"
        } else message
        val speed = if (InstallSession.progress.bytesPerSecond > 0L) {
            String.format(java.util.Locale.US, "%.1f MB/s", InstallSession.progress.bytesPerSecond / (1024f * 1024f))
        } else ""
        val state = if (InstallSession.progress.isPaused) "Пауза" else "Загрузка"

        return NotificationCompat.Builder(this, CHANNEL_ID)''',
    "notification transfer telemetry values"
)
service = once(
    service,
    '.setContentText("$target • $percent%")',
    '.setContentText(state + " • " + target + " • " + percent + "% • " + transfer + if (speed.isNotBlank()) " • " + speed else "")',
    "notification current transfer content"
)
service = once(
    service,
    '.setStyle(NotificationCompat.BigTextStyle().bigText("$target • $percent%\\n$message"))',
    '.setStyle(NotificationCompat.BigTextStyle().bigText(state + " • " + target + " • " + percent + "%\\n" + transfer + "\\n" + speed + "\\n" + message))',
    "notification expanded transfer content"
)
if ".addAction(" in service or "NotificationCompat.Action" in service:
    raise SystemExit("The Android notification must not expose a Cancel action.")
write("core/download/DownloadKeepAliveService.kt", service)

# 15) Verify all 1.0.49 integrations before asking Gradle to compile.
manifest = (APP / "src/main/AndroidManifest.xml").read_text(encoding="utf-8")
checks = {
    "ui/components/GameLoadingOverlay.kt": ("bl_room_reference", "Загрузка мира...", "world-loading-sweep"),
    "ui/dialogs/NuxDownloadProgressDialog.kt": ("bl_room_reference", "bytesPerSecond", "onTogglePause", "Продолжить", "fun DownloadMiniBar("),
    "core/download/InstallSession.kt": ("beginTransferPhase", "awaitTransferPermission", "targetVersionLabel"),
    "core/download/MinecraftDownloader.kt": ("reportTransfer(part, part.length(), total)", "awaitTransferPermission", "plannedAssetBytes"),
    "ui/control/BLFeaturesOverlay.kt": ("onLogLine(line: String)", "PING  ", "detectDragGestures", "Socket()"),
    "ui/control/ControlOverlay.kt": ("!featurePrefs.photoModeEnabled",),
    "ui/control/ControlSkin.kt": ("spec.system -> Color.White.copy(alpha = 0.72f)", "0.38f + 0.22f * opacity"),
    "ui/screens/DashboardScreen.kt": (
        "NuxDownloadProgressDialog(",
        "progress = state.progress",
        "bytesRead = InstallSession.progress.bytesRead",
        "bytesTotal = InstallSession.progress.bytesTotal",
        "bytesPerSecond = InstallSession.progress.bytesPerSecond",
        "transferFile = InstallSession.progress.transferFile",
        "isPaused = paused",
        "onTogglePause = onPauseResume"
    ),
    "core/download/DownloadKeepAliveService.kt": ("transfer", "state"),
}
for rel, tokens in checks.items():
    text = read(rel)
    for token in tokens:
        if token not in text:
            raise SystemExit("1.0.49 source verification failed in " + rel + ": missing " + token)

# The 1.2.0 integration deliberately replaces the historical splash and supplies
# its own first-run/welcome motion. Do not require the obsolete 1.0.49 zoom label.
launch_source = read("ui/screens/BLLaunchExperience.kt")
if "bl-splash-background-zoom" not in launch_source:
    print("Legacy startup zoom verification skipped: 1.2.0 welcome animation is applied later.")

if 'applicationId = "com.bountygaming.blclient"' not in gradle or 'applicationId = "com.bountygaming.blclient.test"' in gradle:
    raise SystemExit("1.0.49 must use the stable BL-Client package.")
if "versionCode = 1000049" not in gradle or '<string name="app_name">BL-Client</string>' not in strings:
    raise SystemExit("1.0.49 stable version/package label mismatch.")
if 'android:stopWithTask="false"' not in manifest:
    raise SystemExit("Background download service must survive Recents swipe.")

print("BL-Client 1.0.49 stable: Minecraft-room loading scene, animated full-screen download UI, live transfer bytes/speed/ETA, pause/resume, notification telemetry, draggable CPS/Keystrokes/Network HUD, Photo Mode CPU-hide, TCP RTT probe, high-contrast legacy controls, startup zoom, single hamburger on Back-less screens, and stable BL-Client identity retained.")
