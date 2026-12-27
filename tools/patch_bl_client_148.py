#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.46: keep Minecraft downloads alive after recents swipe and show live notification progress."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

service_rel = JAVA / "core/download/DownloadKeepAliveService.kt"
manifest_rel = APP / "src/main/AndroidManifest.xml"
if not service_rel.is_file():
    raise SystemExit("DownloadKeepAliveService.kt is missing.")
if not manifest_rel.is_file():
    raise SystemExit("AndroidManifest.xml is missing.")

service = r'''package com.israadev.nuxlauncher.core.download

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat

/**
 * Owns the foreground lifetime of an active Minecraft installation.
 *
 * Removing the launcher task from Android Recents does not stop this service:
 * stopWithTask is explicitly false in the manifest. The service and its process
 * therefore keep InstallSession's coroutine alive while the user is in another app.
 * A notification tap opens the launcher again; DashboardScreen observes the same
 * InstallSession and restores its active download dialog.
 *
 * This service does not start a second download and never exposes a Cancel action.
 */
class DownloadKeepAliveService : Service() {

    companion object {
        private const val CHANNEL_ID = "bounty_client_download"
        private const val NOTIFICATION_ID = 4109
        private const val WAKE_LOCK_TIMEOUT_MS = 6L * 60L * 60L * 1000L

        // Older download call sites pass optional progress metadata; this service now reads the shared InstallSession.
        // Keep accepting those positional values for source compatibility while intentionally ignoring them.
        fun start(context: Context, vararg legacyArgs: Any?) {
            try {
                ContextCompat.startForegroundService(
                    context.applicationContext,
                    Intent(context.applicationContext, DownloadKeepAliveService::class.java)
                )
            } catch (_: Throwable) {
                // Starting while the launcher is visible should be allowed. If Android
                // rejects it, do not crash the launcher or pretend background work is protected.
            }
        }

        fun stop(context: Context) {
            try {
                context.applicationContext.stopService(
                    Intent(context.applicationContext, DownloadKeepAliveService::class.java)
                )
            } catch (_: Throwable) {
            }
        }
    }

    private val handler = Handler(Looper.getMainLooper())
    private var wakeLock: PowerManager.WakeLock? = null
    private var lastPercent = -1
    private var lastMessage = ""
    private var lastUpdateAt = 0L

    private val refreshProgress = object : Runnable {
        override fun run() {
            if (!InstallSession.active) return
            updateProgressNotification(force = false)
            handler.postDelayed(this, 800L)
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        // Foreground notification must be posted immediately after startForegroundService().
        startAsForeground()
        acquireWakeLock()
        handler.removeCallbacks(refreshProgress)
        handler.post(refreshProgress)
        // The running task is intentionally not restarted after a process crash: a new
        // service without the original InstallSession must never show fake progress.
        return START_NOT_STICKY
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        // A Recents swipe removes the Activity task, not this foreground service.
        // Keep polling and do not call stopSelf()/stopForeground() here.
        if (InstallSession.active) {
            handler.removeCallbacks(refreshProgress)
            handler.post(refreshProgress)
        }
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        handler.removeCallbacks(refreshProgress)
        releaseWakeLock()
        super.onDestroy()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (nm.getNotificationChannel(CHANNEL_ID) == null) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "BOUNTY CLIENT — загрузка",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Прогресс установки Minecraft в фоновом режиме"
                setShowBadge(false)
                setSound(null, null)
                enableVibration(false)
            }
            nm.createNotificationChannel(channel)
        }
    }

    private fun launcherPendingIntent(): PendingIntent? {
        val launchIntent = packageManager.getLaunchIntentForPackage(packageName) ?: return null
        launchIntent.addFlags(
            Intent.FLAG_ACTIVITY_NEW_TASK or
                Intent.FLAG_ACTIVITY_CLEAR_TOP or
                Intent.FLAG_ACTIVITY_SINGLE_TOP
        )
        return PendingIntent.getActivity(
            this,
            NOTIFICATION_ID,
            launchIntent,
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
    }

    private fun buildNotification(): Notification {
        val progress = InstallSession.progress.progress.coerceIn(0f, 1f)
        val percent = (progress * 100f).toInt().coerceIn(0, 100)
        val target = InstallSession.targetName.ifBlank { "Minecraft" }
        val message = InstallSession.progress.message
            .replace('\n', ' ')
            .trim()
            .take(180)
            .ifBlank { "Загрузка продолжается в фоне" }

        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.stat_sys_download)
            .setContentTitle("BOUNTY CLIENT — установка Minecraft")
            .setContentText("$target • $percent%")
            .setSubText(message)
            .setStyle(NotificationCompat.BigTextStyle().bigText("$target • $percent%\n$message"))
            .setProgress(100, percent, progress <= 0f)
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
            .setContentIntent(launcherPendingIntent())
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setAutoCancel(false)
            .build()
    }

    private fun startAsForeground() {
        val notification = buildNotification()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(
                NOTIFICATION_ID,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
            )
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
        rememberDisplayedProgress()
    }

    private fun updateProgressNotification(force: Boolean) {
        val progress = InstallSession.progress.progress.coerceIn(0f, 1f)
        val percent = (progress * 100f).toInt().coerceIn(0, 100)
        val message = InstallSession.progress.message
        val now = SystemClock.elapsedRealtime()

        // Avoid hammering NotificationManager with every small file callback. Always
        // refresh when the percentage changes, and otherwise at most about once/second.
        if (!force && percent == lastPercent && message == lastMessage && now - lastUpdateAt < 1000L) {
            return
        }
        if (!force && percent == lastPercent && now - lastUpdateAt < 1000L) {
            return
        }

        try {
            val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            nm.notify(NOTIFICATION_ID, buildNotification())
            rememberDisplayedProgress()
        } catch (_: Throwable) {
            // Notification permission/channel failures must not terminate the download.
        }
    }

    private fun rememberDisplayedProgress() {
        lastPercent = (InstallSession.progress.progress.coerceIn(0f, 1f) * 100f).toInt()
        lastMessage = InstallSession.progress.message
        lastUpdateAt = SystemClock.elapsedRealtime()
    }

    private fun acquireWakeLock() {
        try {
            if (wakeLock?.isHeld == true) return
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            wakeLock = pm.newWakeLock(
                PowerManager.PARTIAL_WAKE_LOCK,
                "BOUNTY CLIENT:download"
            ).apply {
                setReferenceCounted(false)
                acquire(WAKE_LOCK_TIMEOUT_MS)
            }
        } catch (_: Throwable) {
        }
    }

    private fun releaseWakeLock() {
        try {
            if (wakeLock?.isHeld == true) wakeLock?.release()
        } catch (_: Throwable) {
        }
        wakeLock = null
    }
}
'''

manifest = manifest_rel.read_text(encoding="utf-8")
needle = '''        <service
            android:name=".core.download.DownloadKeepAliveService"
            android:exported="false"
            android:foregroundServiceType="dataSync" />'''
replacement = '''        <service
            android:name=".core.download.DownloadKeepAliveService"
            android:exported="false"
            android:stopWithTask="false"
            android:foregroundServiceType="dataSync" />'''
count = manifest.count(needle)
if count == 0 and replacement in manifest:
    pass
elif count != 1:
    raise SystemExit(f"DownloadKeepAliveService manifest entry: expected one anchor, found {count}")
else:
    manifest = manifest.replace(needle, replacement, 1)

service_rel.write_text(service, encoding="utf-8")
manifest_rel.write_text(manifest, encoding="utf-8")

# Isolated test build version. The stable release branch is never touched.
version_file = ROOT / "BL_CLIENT_VERSION"
current_version = version_file.read_text(encoding="utf-8").strip()
if current_version not in {"1.0.45", "1.0.46"}:
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.45 before 1.0.46 patch, found " + repr(current_version))
version_file.write_text("1.0.46\n", encoding="utf-8")

gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(
    r"(?m)^(\s*versionCode\s*=\s*)1000045\s*$",
    r"\g<1>1000046",
    gradle
)
if count == 0 and "versionCode = 1000046" in gradle:
    pass
elif count != 1:
    raise SystemExit(f"Expected one test versionCode 1000045, found {count}")
gradle = gradle.replace('?: "1.0.45"', '?: "1.0.46"')
if '?: "1.0.46"' not in gradle:
    raise SystemExit("Could not update Gradle versionName to 1.0.46")
gradle_path.write_text(gradle, encoding="utf-8")

# Structural checks keep the foreground download behavior from silently regressing.
for token in (
    "override fun onTaskRemoved",
    "START_NOT_STICKY",
    "setProgress(100, percent",
    ".setContentIntent(launcherPendingIntent())",
    ".setOngoing(true)",
    "handler.postDelayed(this, 800L)"
):
    if token not in service:
        raise SystemExit("Foreground download service validation failed: " + token)
if ".addAction(" in service or "NotificationCompat.Action" in service:
    raise SystemExit("System download notification must not expose a Cancel action.")
if 'android:stopWithTask="false"' not in manifest:
    raise SystemExit("Download service must remain active after Recents task removal.")

print("BOUNTY CLIENT 1.0.46: live system download progress, tap-to-reopen launcher, and foreground service retained after Recents swipe.")
