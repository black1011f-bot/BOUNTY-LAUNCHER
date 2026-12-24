package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import com.israadev.nuxlauncher.core.controls.ControlLayoutManager
import com.israadev.nuxlauncher.core.controls.models.CustomControlButton

/**
 * Ready-to-edit Java Edition touch layouts. Core buttons are repositioned while the user's
 * extra buttons, icons, sizes, macros and visibility settings are retained.
 */
internal fun bountyFingerPreset(current: List<CustomControlButton>, fingers: Int): List<CustomControlButton> {
    val defaults = ControlLayoutManager.getDefaultButtons()
    val defaultIds = defaults.map { it.id }.toSet()
    val saved = current.associateBy { it.id }
    val merged = defaults.map { saved[it.id] ?: it } + current.filter { it.id !in defaultIds }

    val positions = when (fingers) {
        2 -> mapOf(
            "joy_move" to (15f to 70f),
            "mouse_attack" to (84f to 62f),
            "mouse_use" to (75.5f to 84f),
            "key_jump" to (92f to 80f),
            "key_sneak" to (29.5f to 82f)
        )
        3 -> mapOf(
            "joy_move" to (15f to 70f),
            "mouse_attack" to (88f to 23f),
            "mouse_use" to (75.5f to 84f),
            "key_jump" to (92f to 80f),
            "key_sneak" to (29.5f to 82f)
        )
        else -> mapOf(
            "joy_move" to (15f to 70f),
            "mouse_attack" to (86f to 20f),
            "mouse_use" to (96f to 20f),
            "key_jump" to (29f to 20f),
            "key_sneak" to (29.5f to 82f)
        )
    }

    return merged.map { button ->
        when (button.id) {
            "key_esc" -> button.copy(xPercent = 4.5f, yPercent = 8f)
            "sys_close" -> button.copy(xPercent = 96f, yPercent = 8f)
            else -> positions[button.id]?.let { (x, y) ->
                button.copy(xPercent = x, yPercent = y)
            } ?: button
        }
    }
}

@Composable
internal fun BLFingerControlPresetDialog(
    onDismiss: () -> Unit,
    onApply: (Int) -> Unit
) {
    Dialog(onDismissRequest = onDismiss) {
        Surface(
            modifier = Modifier.width(340.dp),
            color = Color(0xFF10141A),
            shape = RoundedCornerShape(20.dp),
            border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.26f)),
            shadowElevation = 18.dp
        ) {
            Column(
                Modifier.fillMaxWidth().padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    "РАСКЛАДКА УПРАВЛЕНИЯ",
                    color = Color.White,
                    fontWeight = FontWeight.Black,
                    fontSize = 13.sp
                )
                Text(
                    "Выбери количество пальцев. После применения кнопки можно свободно передвигать и менять их размер.",
                    color = Color(0xFFADB6C1),
                    fontSize = 10.sp,
                    lineHeight = 14.sp
                )
                PresetRow("2 пальца", "Оба больших пальца: движение, камера и действия.", onClick = { onApply(2) })
                PresetRow("3 пальца", "Большие пальцы + правый указательный для атаки.", onClick = { onApply(3) })
                PresetRow("4 пальца", "Движение и камера большими; атака, использование и прыжок указательными.", onClick = { onApply(4) })
                Spacer(Modifier.height(2.dp))
                Text(
                    "Кнопка игрового меню отмечена значком меню. Перетащи её в редакторе туда, где она не мешает пальцам.",
                    color = Color(0xFFADB6C1),
                    fontSize = 10.sp,
                    lineHeight = 14.sp
                )
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                    Text(
                        "ЗАКРЫТЬ",
                        color = Color.White,
                        fontSize = 10.sp,
                        fontWeight = FontWeight.Bold,
                        modifier = Modifier
                            .background(Color(0xFF242B34), RoundedCornerShape(10.dp))
                            .clickable(onClick = onDismiss)
                            .padding(horizontal = 16.dp, vertical = 10.dp)
                    )
                }
            }
        }
    }
}

@Composable
private fun PresetRow(title: String, description: String, onClick: () -> Unit) {
    Column(
        Modifier.fillMaxWidth()
            .background(Color(0xFF1A2028), RoundedCornerShape(12.dp))
            .border(1.dp, Color.White.copy(alpha = 0.13f), RoundedCornerShape(12.dp))
            .clickable(onClick = onClick)
            .padding(11.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Text(title, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp)
        Text(description, color = Color(0xFFADB6C1), fontSize = 10.sp, lineHeight = 13.sp)
    }
}
