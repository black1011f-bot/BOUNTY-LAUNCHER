#!/usr/bin/env python3
"""BL-Client 1.0.53: stable release-only cancellation, ARM devices and 16 KB compatibility."""
from pathlib import Path
import re
import os

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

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

def matching_brace(source: str, opening: int) -> int:
    depth, state, i = 0, "code", opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        elif state == "string":
            if ch == "\\":
                i += 1
            elif ch == '"':
                state = "code"
        elif state == "char":
            if ch == "\\":
                i += 1
            elif ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        i += 1
    raise SystemExit("Could not match Kotlin braces safely.")

# 1) Version metadata: publish a real stable APK, not a DEV/Test build.
version_file = ROOT / "BL_CLIENT_VERSION"
if version_file.read_text(encoding="utf-8").strip() != "1.0.52":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.52 before patch 1.0.53.")

gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000052\s*$", r"\g<1>1000053", gradle)
if count == 0 and "versionCode = 1000053" not in gradle:
    raise SystemExit("Could not bump stable versionCode 1000052 -> 1000053.")
gradle = gradle.replace('?: "1.0.52"', '?: "1.0.53"')
if '?: "1.0.53"' not in gradle:
    raise SystemExit("Could not set stable versionName to 1.0.53.")
if 'applicationId = "com.bountygaming.blclient"' not in gradle or 'applicationId = "com.bountygaming.blclient.test"' in gradle:
    raise SystemExit("Production BL-Client package ID is missing or TEST package is present.")
gradle_path.write_text(gradle, encoding="utf-8")
strings = (APP / "src/main/res/values/strings.xml").read_text(encoding="utf-8")
if '<string name="app_name">BL-Client</string>' not in strings:
    raise SystemExit("Stable application label must remain BL-Client.")
version_file.write_text("1.0.53\n", encoding="utf-8")

# 2) Explicitly enable Android's 16 KB page-size compatibility mode for older bundled
# native libraries. Full 16 KB-native rebuilds of all prebuilts remain a separate upstream task.
manifest_path = APP / "src/main/AndroidManifest.xml"
manifest = manifest_path.read_text(encoding="utf-8")
app_match = re.search(r"<application\b[^>]*>", manifest, re.S)
if not app_match:
    raise SystemExit("Could not locate the Android application manifest element.")
app_tag = app_match.group(0)
if 'android:pageSizeCompat="enabled"' not in app_tag:
    updated = app_tag[:-1].rstrip() + '\n        android:pageSizeCompat="enabled">'
    manifest = manifest[:app_match.start()] + updated + manifest[app_match.end():]
# Let the launcher install even on older GLES devices; the selected game renderer still performs
# its own capability checks before launch.
manifest = manifest.replace(
    'android:glEsVersion="0x00030000" android:required="true"',
    'android:glEsVersion="0x00030000" android:required="false"'
)
if 'android:glEsVersion="0x00030000" android:required="false"' not in manifest:
    raise SystemExit("Could not relax the GLES 3 install-time filter.")
manifest_path.write_text(manifest, encoding="utf-8")

# 3) Keep live network calls cancellable. Closing the active OkHttp Calls makes Cancel
# interrupt connect/read immediately instead of waiting for socket timeouts.
downloader = read("core/download/MinecraftDownloader.kt")
registry = r'''
/** Tracks active Minecraft HTTP calls per install generation, so cancelling an old install
 * can never abort the user's newly started retry. */
internal object MinecraftDownloadCallRegistry {
    private val activeCalls = java.util.concurrent.ConcurrentHashMap<Long, MutableSet<okhttp3.Call>>()

    fun register(sessionId: Long, call: okhttp3.Call) {
        val calls = activeCalls.computeIfAbsent(sessionId) {
            java.util.concurrent.ConcurrentHashMap.newKeySet<okhttp3.Call>()
        }
        calls.add(call)
    }

    fun unregister(sessionId: Long, call: okhttp3.Call) {
        val calls = activeCalls[sessionId] ?: return
        calls.remove(call)
        if (calls.isEmpty()) activeCalls.remove(sessionId, calls)
    }

    fun cancelSession(sessionId: Long) {
        activeCalls.remove(sessionId)?.toList()?.forEach { call ->
            runCatching { call.cancel() }
        }
    }
}

'''
if "internal object MinecraftDownloadCallRegistry" not in downloader:
    class_anchor = "class MinecraftDownloader("
    if class_anchor not in downloader:
        raise SystemExit("Could not locate MinecraftDownloader class declaration.")
    downloader = downloader.replace(class_anchor, registry + class_anchor, 1)

download_start = downloader.find("    internal fun downloadFile(")
if download_start < 0:
    raise SystemExit("Could not locate downloadFile().")

# Replace the complete synchronous downloader with a cancellation-aware implementation.
download_open = downloader.find("{", download_start)
download_close = matching_brace(downloader, download_open)
download_method = r'''    internal fun downloadFile(
        url: String,
        targetFile: File,
        expectedSize: Long = 0L,
        onProgress: ((bytesRead: Long, totalBytes: Long) -> Unit)? = null,
        retries: Int = 3,
        expectedSha1: String? = null,
        sessionId: Long = InstallSession.currentSessionId
    ) {
        val candidateUrls = getMirrorUrls(url).filter { it.startsWith("https://", ignoreCase = true) }
        if (candidateUrls.isEmpty()) {
            throw IOException("Alamat unduhan ditolak karena tidak memakai HTTPS: $url")
        }
        val wantedSha1 = expectedSha1?.trim()?.lowercase()
            ?.takeIf { hash -> hash.length == 40 && hash.all { it in '0'..'9' || it in 'a'..'f' } }
        var lastError: Exception? = null
        val tempFile = File(targetFile.parentFile, "${targetFile.name}.part_${System.nanoTime()}")
        var useHttp1 = false

        try {
            for (candidateUrl in candidateUrls) {
                for (attempt in 1..retries) {
                    var activeCall: okhttp3.Call? = null
                    try {
                        InstallSession.awaitTransferPermission(sessionId)
                        val request = Request.Builder()
                            .url(candidateUrl)
                            .header("User-Agent", "BL-Client/1.0 (Android)")
                            .build()
                        val call = (if (useHttp1) http1Client else client).newCall(request)
                        activeCall = call
                        MinecraftDownloadCallRegistry.register(sessionId, call)
                        InstallSession.awaitTransferPermission(sessionId)
                        val response = call.execute()
                        response.use { res ->
                            if (!res.isSuccessful) {
                                throw IOException("Failed to download $candidateUrl: ${res.code}")
                            }
                            val body = res.body ?: throw IOException("Empty body for $candidateUrl")
                            val totalLength = if (body.contentLength() > 0) body.contentLength() else expectedSize
                            targetFile.parentFile?.mkdirs()
                            val digest = if (wantedSha1 != null) MessageDigest.getInstance("SHA-1") else null
                            var bytesCopied = 0L
                            var lastReportTime = 0L
                            FileOutputStream(tempFile).use { output ->
                                body.byteStream().use { input ->
                                    val buffer = ByteArray(64 * 1024)
                                    while (true) {
                                        InstallSession.awaitTransferPermission(sessionId)
                                        val read = input.read(buffer)
                                        if (read == -1) break
                                        output.write(buffer, 0, read)
                                        InstallSession.progress.reportTransfer(tempFile, tempFile.length(), totalLength)
                                        digest?.update(buffer, 0, read)
                                        bytesCopied += read
                                        if (onProgress != null) {
                                            val now = System.currentTimeMillis()
                                            if (now - lastReportTime >= 100L) {
                                                lastReportTime = now
                                                onProgress.invoke(bytesCopied, totalLength)
                                            }
                                        }
                                    }
                                    output.flush()
                                }
                            }
                            InstallSession.awaitTransferPermission(sessionId)
                            onProgress?.invoke(bytesCopied, totalLength)
                            if (digest != null) {
                                val actual = digest.digest().joinToString("") { "%02x".format(it) }
                                if (actual != wantedSha1) {
                                    throw HashMismatchException("Isi unduhan tidak cocok dengan sidik jari resmi: $candidateUrl")
                                }
                            }
                        }

                        InstallSession.awaitTransferPermission(sessionId)
                        if (tempFile.isFile && tempFile.length() > 0L) {
                            if (targetFile.exists() && !targetFile.delete()) {
                                throw IOException("Tidak dapat mengganti berkas lama: ${targetFile.name}")
                            }
                            if (tempFile.renameTo(targetFile)) {
                                return
                            }
                            tempFile.copyTo(targetFile, overwrite = true)
                            if (!tempFile.delete()) tempFile.deleteOnExit()
                            return
                        }
                        throw IOException("Unduhan kosong: $candidateUrl")
                    } catch (e: Exception) {
                        if (e is java.util.concurrent.CancellationException ||
                            activeCall?.isCanceled() == true ||
                            !InstallSession.isSessionActive(sessionId) ||
                            Thread.currentThread().isInterrupted
                        ) {
                            throw java.util.concurrent.CancellationException("Загрузка отменена.").also { it.initCause(e) }
                        }
                        lastError = e
                        try { tempFile.delete() } catch (_: Exception) {}
                        if (e is HashMismatchException) break
                        useHttp1 = true
                        if (attempt < retries) Thread.sleep(100L * attempt)
                    } finally {
                        activeCall?.let { MinecraftDownloadCallRegistry.unregister(sessionId, it) }
                    }
                }
            }
            throw lastError ?: IOException("Failed to download $url")
        } finally {
            // A cancellation removes only this incomplete temporary file. Completed files already
            // moved to their official destination remain available for the next install attempt.
            try {
                if (tempFile.exists()) tempFile.delete()
            } catch (_: Exception) {
                // Best-effort cleanup.
            }
        }
    }'''
downloader = downloader[:download_start] + download_method + downloader[download_close + 1:]

# Propagate cancellation out of parallel workers instead of counting cancellation as a missing file.
lib_old = '''                                    } catch (e: Exception) {
                                        e.printStackTrace()
                                        failedRequired.incrementAndGet()'''
lib_new = '''                                    } catch (e: Exception) {
                                        if (e is java.util.concurrent.CancellationException) throw e
                                        e.printStackTrace()
                                        failedRequired.incrementAndGet()'''
if lib_old in downloader:
    downloader = once(downloader, lib_old, lib_new, "propagate library cancellation")
elif "if (e is java.util.concurrent.CancellationException) throw e" not in downloader:
    raise SystemExit("Could not locate the library download catch block.")

asset_old = '''                                            } catch (e: Exception) {
                                                if (failedAssets.incrementAndGet() <= MAX_LOGGED_FAILURES) {'''
asset_new = '''                                            } catch (e: Exception) {
                                                if (e is java.util.concurrent.CancellationException) throw e
                                                if (failedAssets.incrementAndGet() <= MAX_LOGGED_FAILURES) {'''
if asset_old in downloader:
    downloader = once(downloader, asset_old, asset_new, "propagate asset cancellation")
elif "if (e is java.util.concurrent.CancellationException) throw e" not in downloader:
    raise SystemExit("Could not locate the asset download catch block.")

fabric_old = '''                                            } catch (_: Exception) {}'''
fabric_new = '''                                            } catch (e: Exception) {
                                                if (e is java.util.concurrent.CancellationException) throw e
                                            }'''
if fabric_old in downloader:
    downloader = once(downloader, fabric_old, fabric_new, "propagate Fabric cancellation")

# downloadInstanceInternal() and repair must not convert structured cancellation into ordinary failure.
internal_start = downloader.find("    private suspend fun downloadInstanceInternal(")
internal_end = downloader.find("\n    private fun isLibraryAllowed", internal_start)
if internal_start < 0 or internal_end < 0:
    raise SystemExit("Could not locate downloadInstanceInternal() bounds.")
internal_body = downloader[internal_start:internal_end]
internal_body = re.sub(
    r"} catch \(e: Exception\) \{\s*Result\.failure\(e\)\s*}",
    "} catch (e: Exception) {\n            if (e is java.util.concurrent.CancellationException) throw e\n            Result.failure(e)\n        }",
    internal_body,
    count=1
)
if "if (e is java.util.concurrent.CancellationException) throw e" not in internal_body:
    raise SystemExit("Could not add cancellation propagation to downloadInstanceInternal().")
downloader = downloader[:internal_start] + internal_body + downloader[internal_end:]

# The restore function wraps a downloader call too; allow cancellation to bubble out of it.
repair_start = downloader.find("    suspend fun verifyAndRepairInstance(")
if repair_start >= 0:
    repair_end = downloader.find("\n    private suspend fun downloadInstanceInternal", repair_start)
    repair_body = downloader[repair_start:repair_end]
    old_repair_catch = '''        } catch (e: Exception) {
            LauncherLog.e("Восстановление", "Проверка/восстановление " + instance.mcVersion + " завершилась ошибкой", e)
            Result.failure(e)
        }
'''
    new_repair_catch = '''        } catch (e: Exception) {
            if (e is java.util.concurrent.CancellationException) throw e
            LauncherLog.e("Восстановление", "Проверка/восстановление " + instance.mcVersion + " завершилась ошибкой", e)
            Result.failure(e)
        }
'''
    if old_repair_catch in repair_body:
        repair_body = once(repair_body, old_repair_catch, new_repair_catch, "propagate repair cancellation")
    elif "if (e is java.util.concurrent.CancellationException) throw e" not in repair_body:
        raise SystemExit("Could not add cancellation propagation to verifyAndRepairInstance().")
    downloader = downloader[:repair_start] + repair_body + downloader[repair_end:]

if "MinecraftDownloadCallRegistry.register(sessionId, call)" not in downloader:
    raise SystemExit("Active OkHttp call registration is missing.")
if "MinecraftDownloadCallRegistry.unregister(sessionId, it)" not in downloader:
    raise SystemExit("Active OkHttp call cleanup is missing.")
if "part_${System.nanoTime()}" not in downloader or "if (tempFile.exists()) tempFile.delete()" not in downloader:
    raise SystemExit("Incomplete temporary-file cleanup is missing.")
write("core/download/MinecraftDownloader.kt", downloader)

# Cancellation propagation and the complete downloader replacement are validated above.

# 5) The Cancel button hides the dialog immediately and aborts all currently open Minecraft
# HTTP calls. Completed verified artifacts remain available for the next download attempt.
session = read("core/download/InstallSession.kt")
session = once(session, "import kotlinx.coroutines.SupervisorJob", "import java.util.concurrent.atomic.AtomicLong\nimport kotlinx.coroutines.SupervisorJob", "AtomicLong import")

# Each install has its own generation. A cancelled old job cannot mistake a newly started
# retry for its own active session or continue retrying a cancelled HTTP call.
session = once(
    session,
    "    private val transferPaused = AtomicBoolean(false)",
    "    private val transferPaused = AtomicBoolean(false)\n    private val sessionSequence = AtomicLong(0L)\n    @Volatile private var sessionId: Long = 0L\n\n    val currentSessionId: Long get() = sessionId\n\n    fun isSessionActive(expectedSessionId: Long): Boolean =\n        sessionTracked.get() && sessionRunning.get() && sessionId == expectedSessionId",
    "install generation state"
)

wait_start = session.find("    fun awaitTransferPermission()")
if wait_start < 0:
    raise SystemExit("Could not locate InstallSession.awaitTransferPermission().")
wait_open = session.find("{", wait_start)
wait_close = matching_brace(session, wait_open)
wait_method = r'''    fun awaitTransferPermission(expectedSessionId: Long) {
        while (transferPaused.get()) {
            if (!isSessionActive(expectedSessionId) || Thread.currentThread().isInterrupted) {
                throw CancellationException("Загрузка отменена.")
            }
            try {
                Thread.sleep(100L)
            } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
                throw CancellationException("Загрузка отменена.")
            }
        }
        if (!isSessionActive(expectedSessionId) || Thread.currentThread().isInterrupted) {
            throw CancellationException("Загрузка отменена.")
        }
    }'''
session = session[:wait_start] + wait_method + session[wait_close + 1:]

# Insert the generation assignment immediately before start() marks the session active;
# earlier patches have changed the order of failure/target-name/progress initialization.
if "val thisSessionId = sessionSequence.incrementAndGet()" not in session:
    start_fn = session.find("    fun start(")
    if start_fn < 0:
        raise SystemExit("Could not locate InstallSession.start().")
    active_line = session.find("        active = true", start_fn)
    if active_line < 0:
        raise SystemExit("Could not locate the active-state assignment in InstallSession.start().")
    generation_lines = "        val thisSessionId = sessionSequence.incrementAndGet()\n        sessionId = thisSessionId\n"
    session = session[:active_line] + generation_lines + session[active_line:]

invoke_start = session.find("        started.invokeOnCompletion {")
if invoke_start < 0:
    raise SystemExit("Could not locate InstallSession completion callback.")
invoke_open = session.find("{", invoke_start)
invoke_close = matching_brace(session, invoke_open)
invoke_replacement = r'''        started.invokeOnCompletion {
            if (job === started && sessionId == thisSessionId) {
                job = null
                active = false
                sessionRunning.set(false)
                sessionTracked.set(false)
                transferPaused.set(false)
                progress.isPaused = false
                if (keepAlive) DownloadKeepAliveService.stop(app)
            }
        }'''
session = session[:invoke_start] + invoke_replacement + session[invoke_close + 1:]

cancel_start = session.find("    fun cancel(): Boolean")
if cancel_start < 0:
    raise SystemExit("Could not locate InstallSession.cancel().")
cancel_open = session.find("{", cancel_start)
cancel_close = matching_brace(session, cancel_open)
cancel_method = r'''    fun cancel(): Boolean {
        val running = job
        if (running == null && !active) return false

        // Hide the dialog immediately. The cancelled job keeps its own generation token until
        // completion, so a new install can start without old workers touching its state.
        active = false
        sessionRunning.set(false)
        transferPaused.set(false)
        progress.isPaused = false
        MinecraftDownloadCallRegistry.cancelSession(sessionId)
        running?.cancel()
        return true
    }'''
session = session[:cancel_start] + cancel_method + session[cancel_close + 1:]

if "fun awaitTransferPermission(expectedSessionId: Long)" not in session:
    raise SystemExit("Session-specific transfer gate missing.")
if "sessionSequence.incrementAndGet()" not in session:
    raise SystemExit("Session generation is not advanced at install start.")
if "MinecraftDownloadCallRegistry.cancelSession(sessionId)" not in session:
    raise SystemExit("Cancel does not close only its own session's HTTP calls.")
if "if (job === started && sessionId == thisSessionId)" not in session:
    raise SystemExit("Old install completion can still reset a newer install's state.")
write("core/download/InstallSession.kt", session)

dashboard = read("ui/screens/DashboardScreen.kt")
old_cancel = '''    fun cancelInstall() {
        if (InstallSession.cancel()) {
            Toast.makeText(context, "Unduhan dibatalkan. Tekan UNDUH untuk melanjutkan.", Toast.LENGTH_SHORT).show()
        }
    }'''
new_cancel = '''    fun cancelInstall() {
        currentTab = "home"
        if (InstallSession.cancel()) {
            Toast.makeText(context, "Загрузка отменена. Её можно начать снова с главного экрана.", Toast.LENGTH_SHORT).show()
        }
    }'''
dashboard = once(dashboard, old_cancel, new_cancel, "return to Home after cancelling Minecraft download")
write("ui/screens/DashboardScreen.kt", dashboard)

# 6) Regression guards for the stable package and cancellation path.
gradle_check = gradle_path.read_text(encoding="utf-8")
if "versionCode = 1000053" not in gradle_check or '?: "1.0.53"' not in gradle_check:
    raise SystemExit("Stable 1.0.53 package metadata is missing.")
if 'android:pageSizeCompat="enabled"' not in manifest_path.read_text(encoding="utf-8"):
    raise SystemExit("Android 16 KB page-size compatibility setting is missing.")
if "MinecraftDownloadCallRegistry.cancelSession(sessionId)" not in read("core/download/InstallSession.kt"):
    raise SystemExit("Cancel callback is not wired to the active HTTP call registry.")
if "finally" not in read("core/download/MinecraftDownloader.kt"):
    raise SystemExit("Download finalization cleanup is missing.")

print(
    "BL-Client 1.0.53 patch ready: stable version bump; Android 16 KB page-size back-compat; "
    "Cancel returns to Home, closes only the old install HTTP requests, and prevents old jobs from resetting a retry; "
    "the old job cannot keep retrying; unfinished .part_ files are removed and verified files are kept."
)
