package com.bountygaming.launchermobile

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.IBinder
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.TextView
import android.view.ViewGroup

class BLOverlayService : Service() {
    private lateinit var wm: WindowManager
    private var root: LinearLayout? = null
    private var expanded = false
    private lateinit var params: WindowManager.LayoutParams
    private var downX = 0f
    private var downY = 0f
    private var originX = 0
    private var originY = 0
    private var crosshairView: View? = null
    private var crosshairEnabled = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        createNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            disableOverlayPreference()
            stopSelf()
            return START_NOT_STICKY
        }
        val prefs = getSharedPreferences(PREFS, MODE_PRIVATE)
        if (!prefs.getBoolean("overlay_enabled", false)) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (!SettingsCompat.canDraw(this)) {
            prefs.edit().putBoolean("overlay_enabled", false).apply()
            stopSelf()
            return START_NOT_STICKY
        }
        startAsForeground()
        if (root == null) {
            try { showBubble() } catch (_: Exception) {
                prefs.edit().putBoolean("overlay_enabled", false).apply()
                stopForeground(true)
                stopSelf()
                return START_NOT_STICKY
            }
        }
        return START_NOT_STICKY
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            val channel = NotificationChannel(CHANNEL_ID, "BL-Overlay", NotificationManager.IMPORTANCE_LOW).apply {
                description = "Плавающая панель BL поверх Minecraft"
                setShowBadge(false)
            }
            getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        }
    }

    private fun startAsForeground() {
        val notification = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, CHANNEL_ID) else {
            @Suppress("DEPRECATION") Notification.Builder(this)
        }.setSmallIcon(R.drawable.ic_stat_bl)
            .setContentTitle("BL Overlay активен")
            .setContentText("Компактная кнопка доступна поверх Minecraft")
            .setOngoing(true)
            .setCategory(Notification.CATEGORY_SERVICE)
            .addAction(0, "Выключить BL", PendingIntent.getService(
                this, 732, Intent(this, BLOverlayService::class.java).setAction(ACTION_STOP),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            ))
            .build()
        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else startForeground(NOTIFICATION_ID, notification)
    }

    private fun disableOverlayPreference() {
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
            .putBoolean("overlay_enabled", false)
            .putBoolean("overlay_permission_pending", false)
            .apply()
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
    private fun panelBackground(color: Int, radius: Float) = GradientDrawable().apply {
        setColor(color)
        cornerRadius = radius
    }

    @Suppress("DEPRECATION")
    private fun overlayType(): Int = if (Build.VERSION.SDK_INT >= 26)
        WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE

    private fun baseParams(width: Int, height: Int) = WindowManager.LayoutParams(
        width, height, overlayType(),
        WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
        PixelFormat.TRANSLUCENT
    ).apply {
        gravity = Gravity.TOP or Gravity.END
        val prefs = getSharedPreferences(PREFS, MODE_PRIVATE)
        x = prefs.getInt("overlay_x", dp(12))
        y = prefs.getInt("overlay_y", dp(180))
    }

    private fun showBubble() {
        params = baseParams(dp(36), dp(36))
        root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            addView(makeBubble(), LinearLayout.LayoutParams(dp(36), dp(36)))
        }
        root?.let { wm.addView(it, params) }
    }

    private fun makeBubble() = TextView(this).apply {
        text = ""
        gravity = Gravity.CENTER
        background = getDrawable(R.drawable.bl_overlay_user)
        elevation = dp(7).toFloat()
        setOnTouchListener(dragListener { togglePanel() })
        contentDescription = "Открыть BL Overlay"
    }

    private fun togglePanel() {
        val host = root ?: return
        if (expanded) { collapse(); return }
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(10), dp(8), dp(10), dp(8))
            background = panelBackground(Color.rgb(13, 14, 17), dp(14).toFloat())
            elevation = dp(12).toFloat()
        }
        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val title = TextView(this).apply {
            text = "BL  /  OVERLAY"
            textSize = 13f
            setTextColor(Color.WHITE)
            typeface = Typeface.DEFAULT_BOLD
        }
        title.setOnTouchListener(dragListener { })
        top.addView(title, LinearLayout.LayoutParams(0, dp(30), 1f))
        val close = TextView(this).apply {
            text = "×"; textSize = 22f; gravity = Gravity.CENTER
            setTextColor(Color.WHITE)
            setOnClickListener { collapse() }
        }
        top.addView(close, LinearLayout.LayoutParams(dp(30), dp(30)))
        val power = TextView(this).apply {
            text = "⏻"; textSize = 18f; gravity = Gravity.CENTER
            setTextColor(Color.rgb(255, 130, 130))
            contentDescription = "Полностью выключить BL Overlay"
            setOnClickListener { disableOverlayPreference(); stopSelf() }
        }
        top.addView(power, LinearLayout.LayoutParams(dp(30), dp(30)))
        panel.addView(top)
        panel.addView(View(this).apply { setBackgroundColor(Color.rgb(65, 68, 74)) },
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(1)))
        panel.addView(TextView(this).apply {
            text = "ПАНЕЛЬ BL АКТИВНА"
            textSize = 9f; setTextColor(Color.rgb(165, 230, 182)); typeface = Typeface.DEFAULT_BOLD
            setPadding(0, dp(7), 0, dp(5))
        })
        val crosshairButton = TextView(this).apply {
            textSize = 11f; typeface = Typeface.DEFAULT_BOLD; gravity = Gravity.CENTER_VERTICAL
            setTextColor(Color.WHITE)
            setPadding(dp(10), 0, dp(10), 0)
            background = panelBackground(Color.rgb(38, 43, 51), dp(9).toFloat())
            fun updateLabel() { text = if (crosshairEnabled) "Прицел на экране     ВКЛ" else "Прицел на экране     ВЫКЛ" }
            updateLabel()
            setOnClickListener {
                crosshairEnabled = !crosshairEnabled
                setCrosshair(crosshairEnabled)
                updateLabel()
            }
        }
        val crosshairLp = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(38))
        crosshairLp.bottomMargin = dp(6)
        panel.addView(crosshairButton, crosshairLp)

        val openGame = TextView(this).apply {
            text = "ОТКРЫТЬ MINECRAFT"
            textSize = 10f; typeface = Typeface.DEFAULT_BOLD; gravity = Gravity.CENTER
            setTextColor(Color.BLACK)
            background = panelBackground(Color.WHITE, dp(9).toFloat())
            setOnClickListener {
                val launch = packageManager.getLaunchIntentForPackage(MC_PACKAGE)
                if (launch != null) {
                    launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    try { startActivity(launch) } catch (_: Exception) {}
                }
            }
        }
        val gameLp = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(36))
        gameLp.bottomMargin = dp(5)
        panel.addView(openGame, gameLp)

        panel.addView(TextView(this).apply {
            text = "Перемести кнопку или панель за верхнюю строку. Положение сохранится."
            textSize = 9f; setTextColor(Color.LTGRAY)
            setPadding(dp(1), dp(3), dp(1), 0)
        })
        host.removeAllViews()
        host.addView(panel, LinearLayout.LayoutParams(dp(232), ViewGroup.LayoutParams.WRAP_CONTENT))
        params.width = dp(240)
        params.height = WindowManager.LayoutParams.WRAP_CONTENT
        wm.updateViewLayout(host, params)
        expanded = true
    }

    private fun setCrosshair(enabled: Boolean) {
        if (enabled && crosshairView == null) {
            val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.WHITE
                strokeWidth = dp(2).toFloat()
                style = Paint.Style.STROKE
            }
            val view = object : View(this) {
                override fun onDraw(canvas: Canvas) {
                    super.onDraw(canvas)
                    val cx = width / 2f
                    val cy = height / 2f
                    val gap = dp(5).toFloat()
                    val length = dp(12).toFloat()
                    canvas.drawLine(cx - length, cy, cx - gap, cy, paint)
                    canvas.drawLine(cx + gap, cy, cx + length, cy, paint)
                    canvas.drawLine(cx, cy - length, cx, cy - gap, paint)
                    canvas.drawLine(cx, cy + gap, cx, cy + length, paint)
                    canvas.drawCircle(cx, cy, dp(2).toFloat(), paint)
                }
            }
            val cp = WindowManager.LayoutParams(
                dp(46), dp(46), overlayType(),
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                    WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or
                    WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT
            ).apply { gravity = Gravity.CENTER }
            try {
                wm.addView(view, cp)
                crosshairView = view
            } catch (_: Exception) { crosshairEnabled = false }
        } else if (!enabled) {
            crosshairView?.let { try { wm.removeView(it) } catch (_: Exception) {} }
            crosshairView = null
        }
    }

    private fun collapse() {
        val host = root ?: return
        host.removeAllViews()
        host.addView(makeBubble(), LinearLayout.LayoutParams(dp(36), dp(36)))
        params.width = dp(36)
        params.height = dp(36)
        wm.updateViewLayout(host, params)
        expanded = false
    }

    private fun dragListener(onTap: () -> Unit) = View.OnTouchListener { _, event ->
        when (event.action) {
            MotionEvent.ACTION_DOWN -> {
                originX = params.x; originY = params.y
                downX = event.rawX; downY = event.rawY
                true
            }
            MotionEvent.ACTION_MOVE -> {
                params.x = (originX - (event.rawX - downX)).toInt()
                params.y = (originY + (event.rawY - downY)).toInt()
                root?.let { wm.updateViewLayout(it, params) }
                true
            }
            MotionEvent.ACTION_UP -> {
                val moved = kotlin.math.abs(event.rawX - downX) > dp(7) || kotlin.math.abs(event.rawY - downY) > dp(7)
                if (moved) getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                    .putInt("overlay_x", params.x).putInt("overlay_y", params.y).apply()
                else onTap()
                true
            }
            else -> true
        }
    }

    @Suppress("DEPRECATION")
    override fun onDestroy() {
        setCrosshair(false)
        root?.let { try { wm.removeView(it) } catch (_: Exception) {} }
        root = null
        if (Build.VERSION.SDK_INT >= 24) stopForeground(STOP_FOREGROUND_REMOVE) else stopForeground(true)
        super.onDestroy()
    }

    companion object {
        const val ACTION_STOP = "com.bountygaming.launchermobile.action.STOP_OVERLAY"
        private const val PREFS = "bl_launcher"
        private const val MC_PACKAGE = "com.mojang.minecraftpe"
        private const val CHANNEL_ID = "bl_overlay_service"
        private const val NOTIFICATION_ID = 731
    }
}

private object SettingsCompat {
    fun canDraw(service: Service): Boolean =
        if (Build.VERSION.SDK_INT >= 23) android.provider.Settings.canDrawOverlays(service) else true
}
