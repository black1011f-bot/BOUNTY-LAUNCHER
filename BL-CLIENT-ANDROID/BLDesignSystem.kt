package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.OutlinedButton
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val BLManrope = FontFamily(Font(com.israadev.nuxlauncher.R.font.bl_manrope))

@Composable
fun BLBrandFont(content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = BLManrope)) {
        content()
    }
}

/** Заголовок раздела в матовой чёрно-серой карточке без растрового фона. */
@Composable
fun BLSectionHeader(
    title: String,
    subtitle: String,
    modifier: Modifier = Modifier,
    actionLabel: String? = null,
    onAction: (() -> Unit)? = null
) {
    Column(
        modifier = modifier.fillMaxWidth()
            .clip(RoundedCornerShape(18.dp))
            .background(Color(0xFF14181E))
            .border(1.dp, Color(0xFF343D47), RoundedCornerShape(18.dp))
            .padding(15.dp),
        verticalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        Text("BL-CLIENT  /  MINECRAFT JAVA", color = Color(0xFFADB6C1),
            fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
        Text(title, color = Color(0xFFF4F6F8), fontSize = 20.sp,
            lineHeight = 24.sp, fontWeight = FontWeight.ExtraBold, maxLines = 2)
        Text(subtitle, color = Color(0xFFADB6C1), fontSize = 12.sp,
            lineHeight = 17.sp, fontWeight = FontWeight.Medium, maxLines = 3)
        if (actionLabel != null && onAction != null) {
            OutlinedButton(
                onClick = onAction,
                modifier = Modifier.fillMaxWidth().height(44.dp),
                shape = RoundedCornerShape(11.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF434D59)),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = Color(0xFF20262E), contentColor = Color.White
                )
            ) {
                Text(actionLabel, fontSize = 12.sp, fontWeight = FontWeight.Bold, maxLines = 1)
            }
        }
    }
}
