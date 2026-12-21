package com.israadev.nuxlauncher.ui.screens

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.R

private val BLManrope = FontFamily(Font(R.font.bl_manrope))

@Composable
fun BLBrandFont(content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = BLManrope)) {
        content()
    }
}

@Composable
fun BLSectionHeader(
    title: String,
    subtitle: String,
    modifier: Modifier = Modifier,
    actionLabel: String? = null,
    onAction: (() -> Unit)? = null
) {
    val motion = rememberInfiniteTransition(label = "bl-header")
    val glow by motion.animateFloat(
        0.14f, 0.38f,
        infiniteRepeatable(
            animation = tween(2200, easing = FastOutSlowInEasing),
            repeatMode = androidx.compose.animation.core.RepeatMode.Reverse
        ),
        label = "bl-header-glow"
    )
    Box(
        modifier.fillMaxWidth().height(78.dp).clip(RoundedCornerShape(17.dp))
            .border(1.dp, Color.White.copy(alpha = 0.18f), RoundedCornerShape(17.dp))
    ) {
        Image(
            painterResource(R.drawable.bl_minecraft_world),
            contentDescription = null,
            modifier = Modifier.fillMaxSize(),
            contentScale = ContentScale.Crop
        )
        Box(Modifier.fillMaxSize().background(
            Brush.horizontalGradient(listOf(Color(0xF5080A0D), Color(0xC9080A0D), Color(0x48080A0D)))
        ))
        Box(Modifier.fillMaxSize().background(
            Brush.verticalGradient(listOf(Color(0x22000000), Color(0xAA000000)))
        ))
        Column(
            Modifier.align(Alignment.CenterStart)
                .padding(start = 16.dp, end = if (actionLabel == null) 16.dp else 190.dp)
                .widthIn(max = 480.dp),
            verticalArrangement = Arrangement.spacedBy(2.dp)
        ) {
            Text("BL-CLIENT  /  MINECRAFT JAVA", color = Color.White.copy(alpha = 0.70f),
                fontSize = 8.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.65.sp)
            Text(title, color = Color.White, fontSize = 18.sp,
                fontWeight = FontWeight.ExtraBold, letterSpacing = 0.55.sp, maxLines = 1)
            Text(subtitle, color = Color(0xFFD4D8DE), fontSize = 10.sp,
                fontWeight = FontWeight.Medium, maxLines = 1)
        }
        if (actionLabel != null && onAction != null) {
            OutlinedButton(
                onClick = onAction,
                modifier = Modifier.align(Alignment.CenterEnd).padding(end = 12.dp),
                shape = RoundedCornerShape(11.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.38f + glow * 0.10f)),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = Color(0xA9101216), contentColor = Color.White
                ),
                contentPadding = PaddingValues(horizontal = 11.dp, vertical = 7.dp)
            ) {
                Text(actionLabel, fontSize = 9.sp, fontWeight = FontWeight.Bold, maxLines = 1)
            }
        }
    }
}
