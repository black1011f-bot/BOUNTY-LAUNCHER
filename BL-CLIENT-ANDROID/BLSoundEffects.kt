package com.israadev.nuxlauncher.ui.components

import android.content.Context
import android.media.AudioAttributes
import android.media.SoundPool
import android.view.MotionEvent
import android.view.View
import kotlin.math.abs
import com.israadev.nuxlauncher.R

/** Subtle original tap sound. Events are observed, never consumed. */
object BLSoundEffects {
    private var pool: SoundPool? = null
    private var clickId = 0
    private var loaded = false
    @Volatile private var enabled = true

    @Synchronized
    fun initialize(context: Context) {
        enabled = context.getSharedPreferences("bl_client_ui", Context.MODE_PRIVATE)
            .getBoolean("ui_sound_enabled", true)
        if (pool != null) return
        val attrs = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()
        val soundPool = SoundPool.Builder().setMaxStreams(3).setAudioAttributes(attrs).build()
        soundPool.setOnLoadCompleteListener { _, sampleId, status ->
            if (sampleId == clickId && status == 0) loaded = true
        }
        pool = soundPool
        clickId = soundPool.load(context.applicationContext, R.raw.bl_ui_click, 1)
    }

    fun attach(root: View) {
        var downX = 0f
        var downY = 0f
        var downAt = 0L
        root.setOnTouchListener { _, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    downX = event.x
                    downY = event.y
                    downAt = event.eventTime
                }
                MotionEvent.ACTION_UP -> {
                    val moved = abs(event.x - downX) + abs(event.y - downY)
                    val elapsed = event.eventTime - downAt
                    if (moved < 28f && elapsed in 1L..650L) playClick()
                }
            }
            false
        }
    }

    fun isEnabled(): Boolean = enabled

    fun setEnabled(context: Context, value: Boolean) {
        enabled = value
        context.getSharedPreferences("bl_client_ui", Context.MODE_PRIVATE)
            .edit().putBoolean("ui_sound_enabled", value).apply()
    }

    fun playClick() {
        if (!enabled) return
        val sound = pool ?: return
        if (!loaded || clickId == 0) return
        sound.play(clickId, 0.22f, 0.22f, 1, 0, 1.04f)
    }

    fun playStartup() {
        if (!enabled) return
        val sound = pool ?: return
        if (!loaded || clickId == 0) return
        sound.play(clickId, 0.30f, 0.30f, 1, 0, 0.78f)
    }

    @Synchronized
    fun release() {
        loaded = false
        clickId = 0
        pool?.release()
        pool = null
    }
}
