package com.israadev.nuxlauncher.ui.control

import android.os.SystemClock
import android.view.KeyEvent
import android.view.MotionEvent
import android.graphics.Typeface
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.BLFeaturePrefs
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.util.ArrayDeque

/** Receives only physical keyboard and mouse events forwarded by GameActivity. */
object BLFeaturesTelemetry {
    private val mutableKeys = MutableStateFlow<Set<Int>>(emptySet())
    val pressedKeys = mutableKeys.asStateFlow()
    private val leftClicks = ArrayDeque<Long>()
    private val rightClicks = ArrayDeque<Long>()

    fun onKeyEvent(event: KeyEvent, physical: Boolean) {
        if (!physical) return
        val current = mutableKeys.value.toMutableSet()
        when (event.action) {
            KeyEvent.ACTION_DOWN -> current.add(event.keyCode)
            KeyEvent.ACTION_UP -> current.remove(event.keyCode)
        }
        mutableKeys.value = current
    }

    /** Prevents a stuck highlighted key when Android pauses the game while a key is held. */
    fun clearPressedKeys() {
        mutableKeys.value = emptySet()
    }

    fun onMouseEvent(event: MotionEvent) {
        if (event.actionMasked != MotionEvent.ACTION_BUTTON_PRESS) return
        val now = SystemClock.elapsedRealtime()
        synchronized(leftClicks) {
            when (event.actionButton) {
                MotionEvent.BUTTON_PRIMARY -> leftClicks.addLast(now)
                MotionEvent.BUTTON_SECONDARY -> rightClicks.addLast(now)
            }
            trim(leftClicks, now)
            trim(rightClicks, now)
        }
    }

    fun clickRates(now: Long = SystemClock.elapsedRealtime()): Pair<Int, Int> = synchronized(leftClicks) {
        trim(leftClicks, now)
        trim(rightClicks, now)
        leftClicks.size.coerceAtMost(999) to rightClicks.size.coerceAtMost(999)
    }

    private fun trim(queue: ArrayDeque<Long>, now: Long) {
        while (queue.isNotEmpty() && now - queue.peekFirst() > 1_000L) queue.removeFirst()
    }
}

@Composable
fun BLFeaturesOverlay() {
    val context = LocalContext.current
    LaunchedEffect(context) { BLFeaturePrefs.load(context) }
    val prefs by BLFeaturePrefs.settings.collectAsState()
    val keys by BLFeaturesTelemetry.pressedKeys.collectAsState()
    var leftCps by remember { mutableIntStateOf(0) }
    var rightCps by remember { mutableIntStateOf(0) }
    val font = remember(context) {
        runCatching { FontFamily(Typeface.createFromAsset(context.assets, "fonts/Baloo2.ttf")) }
            .getOrElse { FontFamily.Default }
    }

    LaunchedEffect(prefs.cpsCounterEnabled) {
        if (!prefs.cpsCounterEnabled) {
            leftCps = 0
            rightCps = 0
            return@LaunchedEffect
        }
        while (true) {
            val rates = BLFeaturesTelemetry.clickRates()
            leftCps = rates.first
            rightCps = rates.second
            delay(180L)
        }
    }

    if (prefs.photoModeEnabled) return
    if (!prefs.cpsCounterEnabled && !prefs.keystrokesHudEnabled && !prefs.networkHudEnabled) return

    CompositionLocalProviderCompat(font) {
        BoxWithConstraints(Modifier.fillMaxSize()) {
            val alpha = prefs.hudOpacityPercent.coerceIn(25, 100) / 100f
            val scale = prefs.hudScalePercent.coerceIn(60, 160) / 100f
            val cpsX = (maxWidth * (prefs.cpsXPercent / 100f)).coerceAtMost((maxWidth - 118.dp).coerceAtLeast(0.dp))
            val keysX = (maxWidth * (prefs.keysXPercent / 100f)).coerceAtMost((maxWidth - 170.dp).coerceAtLeast(0.dp))
            val networkX = (maxWidth * (prefs.networkXPercent / 100f)).coerceAtMost((maxWidth - 120.dp).coerceAtLeast(0.dp))

            if (prefs.cpsCounterEnabled) {
                Box(
                    Modifier.align(Alignment.TopStart).offset(x = cpsX, y = maxHeight * (prefs.cpsYPercent / 100f))
                        .graphicsLayer { this.alpha = alpha; scaleX = scale; scaleY = scale }
                ) {
                    FeatureGlassCard {
                        Text("CPS", color = Color(0xFFBDBDBD), fontSize = 8.sp)
                        Text("L $leftCps   R $rightCps", color = Color.White, fontSize = 11.sp)
                    }
                }
            }

            if (prefs.keystrokesHudEnabled) {
                Box(
                    Modifier.align(Alignment.TopStart).offset(x = keysX, y = maxHeight * (prefs.keysYPercent / 100f))
                        .graphicsLayer { this.alpha = alpha; scaleX = scale; scaleY = scale }
                ) {
                    FeatureGlassCard {
                        val topKeys = listOf(
                            KeyEvent.KEYCODE_W to "W",
                            KeyEvent.KEYCODE_A to "A",
                            KeyEvent.KEYCODE_S to "S",
                            KeyEvent.KEYCODE_D to "D"
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(3.dp)) {
                            topKeys.forEach { (code, label) -> FeatureKeyCap(label, keys.contains(code)) }
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(3.dp)) {
                            FeatureKeyCap("SPACE", keys.contains(KeyEvent.KEYCODE_SPACE))
                            FeatureKeyCap("SHIFT", keys.contains(KeyEvent.KEYCODE_SHIFT_LEFT) || keys.contains(KeyEvent.KEYCODE_SHIFT_RIGHT))
                            FeatureKeyCap("CTRL", keys.contains(KeyEvent.KEYCODE_CTRL_LEFT) || keys.contains(KeyEvent.KEYCODE_CTRL_RIGHT))
                        }
                    }
                }
            }

            if (prefs.networkHudEnabled) {
                Box(
                    Modifier.align(Alignment.TopStart).offset(x = networkX, y = maxHeight * (prefs.networkYPercent / 100f))
                        .graphicsLayer { this.alpha = alpha; scaleX = scale; scaleY = scale }
                ) {
                    FeatureGlassCard {
                        Text("NETWORK", color = Color(0xFFBDBDBD), fontSize = 8.sp)
                        Text("PING —", color = Color.White, fontSize = 11.sp)
                    }
                }
            }
        }
    }
}

@Composable
private fun CompositionLocalProviderCompat(font: FontFamily, content: @Composable () -> Unit) {
    androidx.compose.runtime.CompositionLocalProvider(
        androidx.compose.material3.LocalTextStyle provides androidx.compose.material3.LocalTextStyle.current.copy(fontFamily = font),
        content = content
    )
}

@Composable
private fun FeatureGlassCard(content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(10.dp)
    Column(
        modifier = Modifier.clip(shape).background(Color(0xEE141414))
            .border(1.dp, Color(0xFFBDBDBD).copy(alpha = 0.26f), shape)
            .padding(horizontal = 8.dp, vertical = 6.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp),
        content = content
    )
}

@Composable
private fun FeatureKeyCap(label: String, active: Boolean) {
    val shape = RoundedCornerShape(5.dp)
    Box(
        modifier = Modifier.clip(shape)
            .background(if (active) Color.White else Color(0xFF292929))
            .border(1.dp, Color(0xFFBDBDBD).copy(alpha = 0.18f), shape)
            .padding(horizontal = 5.dp, vertical = 3.dp)
    ) {
        Text(label, color = if (active) Color(0xFF050505) else Color.White, fontSize = 8.sp)
    }
}
