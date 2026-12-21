package com.bountygaming.launchermobile

import android.app.Service
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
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
    private lateinit var windowManager: WindowManager
    private var root: LinearLayout? = null
    private var expanded = false
    private lateinit var params: WindowManager.LayoutParams
    private var startX = 0
    private var startY = 0
    private var touchX = 0f
    private var touchY = 0f

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (root == null) showBubble()
        return START_STICKY
    }

    private fun rounded(color: Int, radius: Float): GradientDrawable =
        GradientDrawable().apply { setColor(color); cornerRadius = radius }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun showBubble() {
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        @Suppress("DEPRECATION")
        val overlayType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        else WindowManager.LayoutParams.TYPE_PHONE
        params = WindowManager.LayoutParams(
            dp(58), dp(58), overlayType,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply { gravity = Gravity.TOP or Gravity.END; x = dp(12); y = dp(180) }

        val bubble = TextView(this).apply {
            text = "BL"
            textSize = 19f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            typeface = android.graphics.Typeface.DEFAULT_BOLD
            background = rounded(Color.rgb(20, 20, 20), dp(30).toFloat())
            elevation = dp(8).toFloat()
        }
        bubble.setOnTouchListener(dragListener { togglePanel() })
        root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            background = rounded(Color.TRANSPARENT, dp(22).toFloat())
            addView(bubble, LinearLayout.LayoutParams(dp(58), dp(58)))
        }
        root?.let { windowManager.addView(it, params) }
    }

    private fun togglePanel() {
        val current = root ?: return
        if (!expanded) {
            val panel = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(dp(16), dp(14), dp(16), dp(14))
                background = rounded(Color.rgb(18, 18, 18), dp(22).toFloat())
                elevation = dp(12).toFloat()
            }
            val header = TextView(this).apply {
                text = "BL  •  OVERLAY"
                textSize = 17f
                setTextColor(Color.WHITE)
                typeface = android.graphics.Typeface.DEFAULT_BOLD
                gravity = Gravity.CENTER_VERTICAL
                setPadding(0, 0, 0, dp(10))
            }
            header.setOnTouchListener(dragListener { })
            panel.addView(header, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(38)))
            val info = TextView(this).apply {
                text = "Панель быстрого доступа\nОкно можно перемещать по экрану."
                textSize = 13f
                setTextColor(Color.LTGRAY)
                setPadding(0, 0, 0, dp(12))
            }
            panel.addView(info)
            val close = TextView(this).apply {
                text = "СВЕРНУТЬ"
                textSize = 12f
                gravity = Gravity.CENTER
                setTextColor(Color.BLACK)
                background = rounded(Color.WHITE, dp(14).toFloat())
                setPadding(dp(16), dp(10), dp(16), dp(10))
                setOnClickListener { collapse() }
            }
            panel.addView(close, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(42)))
            current.removeAllViews()
            current.addView(panel, LinearLayout.LayoutParams(dp(260), ViewGroup.LayoutParams.WRAP_CONTENT))
            params.width = dp(280)
            params.height = WindowManager.LayoutParams.WRAP_CONTENT
            windowManager.updateViewLayout(current, params)
            expanded = true
        } else collapse()
    }

    private fun collapse() {
        val current = root ?: return
        current.removeAllViews()
        val bubble = TextView(this).apply {
            text = "BL"; textSize = 19f; setTextColor(Color.WHITE); gravity = Gravity.CENTER
            typeface = android.graphics.Typeface.DEFAULT_BOLD
            background = rounded(Color.rgb(20, 20, 20), dp(30).toFloat())
        }
        bubble.setOnTouchListener(dragListener { togglePanel() })
        current.addView(bubble, LinearLayout.LayoutParams(dp(58), dp(58)))
        params.width = dp(58); params.height = dp(58)
        windowManager.updateViewLayout(current, params)
        expanded = false
    }

    private fun dragListener(onTap: () -> Unit) = View.OnTouchListener { view, event ->
        when (event.action) {
            MotionEvent.ACTION_DOWN -> {
                startX = params.x; startY = params.y
                touchX = event.rawX; touchY = event.rawY
                true
            }
            MotionEvent.ACTION_MOVE -> {
                params.x = startX - (event.rawX - touchX).toInt()
                params.y = startY + (event.rawY - touchY).toInt()
                root?.let { windowManager.updateViewLayout(it, params) }
                true
            }
            MotionEvent.ACTION_UP -> {
                val moved = kotlin.math.abs(event.rawX - touchX) > dp(8) || kotlin.math.abs(event.rawY - touchY) > dp(8)
                if (!moved) onTap()
                true
            }
            else -> true
        }
    }

    override fun onDestroy() {
        root?.let { try { windowManager.removeView(it) } catch (_: Exception) {} }
        root = null
        super.onDestroy()
    }
}
