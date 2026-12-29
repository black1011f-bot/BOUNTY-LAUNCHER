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
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val BLOnest = FontFamily(Font(com.israadev.nuxlauncher.R.font.bl_onest))

/** Reusable translucent glass surface for BOUNTY controls and cards. */
fun Modifier.blLiquidGlass(shape: Shape, selected: Boolean = false): Modifier {
    val top = if (selected) 0.19f else 0.12f
    val edge = if (selected) 0.48f else 0.34f
    return this
        .shadow(if (selected) 18.dp else 12.dp, shape, clip = false)
        .clip(shape)
        .background(
            Brush.verticalGradient(
                listOf(
                    Color.White.copy(alpha = if (selected) 0.23f else 0.16f),
                    Color.White.copy(alpha = 0.055f),
                    Color(0xFF536B86).copy(alpha = 0.19f)
                )
            ),
            shape
        )
        // Soft diagonal reflection gives the glass a visible polished highlight.
        .background(
            Brush.linearGradient(
                colors = listOf(
                    Color.White.copy(alpha = 0.12f),
                    Color.Transparent,
                    Color.White.copy(alpha = 0.025f),
                    Color.Transparent
                )
            ),
            shape
        )
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = edge),
                    Color.White.copy(alpha = 0.10f),
                    Color.White.copy(alpha = 0.24f)
                )
            ),
            shape
        )
}

@Composable
fun BLBrandFont(content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = BLOnest)) {
        content()
    }
}

/** Заголовок раздела в полупрозрачной стеклянной карточке без растрового фона. */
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
            .blLiquidGlass(RoundedCornerShape(18.dp), selected = true)
            .padding(15.dp),
        verticalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        Text("BOUNTY LAUNCHER  /  MINECRAFT JAVA", color = Color(0xFFADB6C1),
            fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
        Text(title, color = Color(0xFFF4F6F8), fontSize = 20.sp,
            lineHeight = 24.sp, fontWeight = FontWeight.ExtraBold, maxLines = 2)
        Text(subtitle, color = Color(0xFFADB6C1), fontSize = 12.sp,
            lineHeight = 17.sp, fontWeight = FontWeight.Medium, maxLines = 3)
        if (actionLabel != null && onAction != null) {
            OutlinedButton(
                onClick = onAction,
                modifier = Modifier.fillMaxWidth().height(44.dp).blLiquidGlass(RoundedCornerShape(11.dp)),
                shape = RoundedCornerShape(11.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.22f)),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = Color.Transparent, contentColor = Color.White
                )
            ) {
                Text(actionLabel, fontSize = 12.sp, fontWeight = FontWeight.Bold, maxLines = 1)
            }
        }
    }
}
