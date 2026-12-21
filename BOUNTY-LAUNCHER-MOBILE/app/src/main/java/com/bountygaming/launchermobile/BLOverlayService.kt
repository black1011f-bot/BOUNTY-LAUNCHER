package com.bountygaming.launchermobile

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Color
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
    private val enabled = linkedSetOf<String>()
    private val items = listOf("FPS", "КООРДИНАТЫ", "ЗДОРОВЬЕ", "БРОНЯ")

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
        val prefs = getSharedPreferences("bl_launcher", MODE_PRIVATE)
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
            try {
                showBubble()
            } catch (_: Exception) {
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
            val channel = NotificationChannel(
                CHANNEL_ID, "BL-Overlay", NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Показывает, что плавающая кнопка BL работает поверх Minecraft"
                setShowBadge(false)
            }
            getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        }
    }

    private fun startAsForeground() {
        val notification = if (Build.VERSION.SDK_INT >= 26) {
            Notification.Builder(this, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }.setSmallIcon(R.drawable.ic_stat_bl)
            .setContentTitle("BL-Overlay активен")
            .setContentText("Кнопка BL доступна поверх Minecraft")
            .setOngoing(true)
            .setCategory(Notification.CATEGORY_SERVICE)
            .addAction(0, "Выключить BL", PendingIntent.getService(
                this, 732,
                Intent(this, BLOverlayService::class.java).setAction(ACTION_STOP),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            ))
            .build()

        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(
                NOTIFICATION_ID, notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE
            )
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
    }

    private fun disableOverlayPreference() {
        getSharedPreferences("bl_launcher", MODE_PRIVATE).edit()
            .putBoolean("overlay_enabled", false)
            .putBoolean("overlay_permission_pending", false)
            .apply()
    }

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
    private fun bg(color: Int, radius: Float) = GradientDrawable().apply {
        setColor(color); cornerRadius = radius
    }
    @Suppress("DEPRECATION")
    private fun overlayType(): Int {
        return if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        else WindowManager.LayoutParams.TYPE_PHONE
    }

    private fun baseParams(width: Int, height: Int) = WindowManager.LayoutParams(
        width, height, overlayType(),
        WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
        PixelFormat.TRANSLUCENT
    ).apply { gravity = Gravity.TOP or Gravity.END; x = dp(12); y = dp(180) }

    private fun showBubble() {
        params = baseParams(dp(58), dp(58))
        val bubble = makeBubble()
        root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            addView(bubble, LinearLayout.LayoutParams(dp(58), dp(58)))
        }
        root?.let { wm.addView(it, params) }
    }

    private fun makeBubble() = TextView(this).apply {
        text = ""
        gravity = Gravity.CENTER
        background = getDrawable(R.drawable.ic_overlay)
        elevation = dp(9).toFloat()
        setOnTouchListener(dragListener { togglePanel() })
        contentDescription = "Открыть BL-Overlay"
    }

    private fun togglePanel() {
        val host = root ?: return
        if (expanded) { collapse(); return }
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(14), dp(16), dp(14))
            background = bg(Color.rgb(17, 17, 17), dp(20).toFloat())
            elevation = dp(14).toFloat()
        }
        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val title = TextView(this).apply {
            text = "BL  /  OVERLAY"
            textSize = 16f; setTextColor(Color.WHITE); typeface = Typeface.DEFAULT_BOLD
        }
        title.setOnTouchListener(dragListener { })
        top.addView(title, LinearLayout.LayoutParams(0, dp(36), 1f))
        val close = TextView(this).apply {
            text = "×"; textSize = 25f; gravity = Gravity.CENTER
            setTextColor(Color.WHITE); setPadding(dp(10), 0, dp(4), 0)
            setOnClickListener { collapse() }
        }
        top.addView(close, LinearLayout.LayoutParams(dp(38), dp(36)))
        val powerOff = TextView(this).apply {
            text = "⏻"; textSize = 20f; gravity = Gravity.CENTER
            setTextColor(Color.rgb(255, 125, 125))
            setPadding(dp(6), 0, dp(4), 0)
            contentDescription = "Выключить BL-Overlay"
            setOnClickListener { disableOverlayPreference(); stopSelf() }
        }
        top.addView(powerOff, LinearLayout.LayoutParams(dp(38), dp(36)))
        panel.addView(top)
        panel.addView(View(this).apply { setBackgroundColor(Color.rgb(55, 55, 55)) },
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(1)))
        panel.addView(TextView(this).apply {
            text = "ПЛАВАЮЩАЯ ПАНЕЛЬ АКТИВНА"
            textSize = 10f; setTextColor(Color.rgb(145, 210, 160))
            setPadding(0, dp(10), 0, dp(5))
        })
        panel.addView(TextView(this).apply {
            text = "Внешний HUD BL. Игровые данные подключаются отдельно, если функция этого требует."
            textSize = 11f; setTextColor(Color.LTGRAY)
            setPadding(0, 0, 0, dp(8))
        })
        items.forEach { item -> panel.addView(makeToggle(item)) }
        panel.addView(TextView(this).apply {
            text = "Перетащи панель за верхнюю строку"
            textSize = 10f; setTextColor(Color.GRAY)
            setPadding(0, dp(8), 0, 0)
        })
        host.removeAllViews()
        host.addView(panel, LinearLayout.LayoutParams(dp(292), ViewGroup.LayoutParams.WRAP_CONTENT))
        params.width = dp(300)
        params.height = WindowManager.LayoutParams.WRAP_CONTENT
        wm.updateViewLayout(host, params)
        expanded = true
    }

    private fun makeToggle(name: String): View {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(10), 0, dp(10), 0)
            background = bg(Color.rgb(34, 34, 34), dp(12).toFloat())
        }
        val label = TextView(this).apply {
            val glyph = when (name) {
                "FPS" -> "◷"
                "КООРДИНАТЫ" -> "⌖"
                "ЗДОРОВЬЕ" -> "♡"
                else -> "◇"
            }
            text = "$glyph   $name"; textSize = 12f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE)
        }
        row.addView(label, LinearLayout.LayoutParams(0, dp(42), 1f))
        val state = TextView(this).apply {
            textSize = 10f; gravity = Gravity.CENTER
            setPadding(dp(10), dp(6), dp(10), dp(6))
        }
        fun refresh() {
            val on = enabled.contains(name)
            state.text = if (on) "ВКЛ" else "ВЫКЛ"
            state.setTextColor(if (on) Color.BLACK else Color.LTGRAY)
            state.background = bg(if (on) Color.WHITE else Color.rgb(65, 65, 65), dp(9).toFloat())
        }
        refresh()
        row.addView(state)
        row.setOnClickListener {
            if (!enabled.add(name)) enabled.remove(name)
            refresh()
        }
        val lp = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44))
        lp.bottomMargin = dp(6)
        row.layoutParams = lp
        return row
    }

    private fun collapse() {
        val host = root ?: return
        host.removeAllViews()
        host.addView(makeBubble(), LinearLayout.LayoutParams(dp(58), dp(58)))
        params.width = dp(58); params.height = dp(58)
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
                val moved = kotlin.math.abs(event.rawX - downX) > dp(8) ||
                    kotlin.math.abs(event.rawY - downY) > dp(8)
                if (!moved) onTap()
                true
            }
            else -> true
        }
    }

    @Suppress("DEPRECATION")
    override fun onDestroy() {
        root?.let { try { wm.removeView(it) } catch (_: Exception) {} }
        root = null
        if (Build.VERSION.SDK_INT >= 24) stopForeground(STOP_FOREGROUND_REMOVE)
        else stopForeground(true)
        super.onDestroy()
    }

    companion object {
        const val ACTION_STOP = "com.bountygaming.launchermobile.action.STOP_OVERLAY"
        private const val CHANNEL_ID = "bl_overlay_service"
        private const val NOTIFICATION_ID = 731
    }
}

private object SettingsCompat {
    fun canDraw(service: Service): Boolean =
        if (Build.VERSION.SDK_INT >= 23) android.provider.Settings.canDrawOverlays(service) else true
}
