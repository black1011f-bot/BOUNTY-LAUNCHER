package com.israadev.nuxlauncher.ui.screens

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
    CompositionLocalProvider(
        LocalTextStyle provides LocalTextStyle.current.copy(fontFamily = BLManrope)
    ) {
        content()
    }
}

/** Static shared header: one local image, no blur, no perpetual animation. */
@Composable
fun BLSectionHeader(
    title: String,
    subtitle: String,
    modifier: Modifier = Modifier,
    actionLabel: String? = null,
    onAction: (() -> Unit)? = null
) {
    Box(
        modifier = modifier.fillMaxWidth().height(92.dp)
            .clip(RoundedCornerShape(18.dp))
            .border(1.dp, Color.White.copy(alpha = 0.18f), RoundedCornerShape(18.dp))
    ) {
        Image(
            painter = painterResource(R.drawable.bl_minecraft_world),
            contentDescription = null,
            modifier = Modifier.fillMaxSize(),
            contentScale = ContentScale.Crop
        )
        Box(
            Modifier.fillMaxSize().background(
                Brush.horizontalGradient(
                    listOf(Color(0xF5080A0D), Color(0xD9080A0D), Color(0x65080A0D))
                )
            )
        )
        Column(
            Modifier.align(Alignment.CenterStart)
                .padding(start = 15.dp, end = if (actionLabel == null) 15.dp else 175.dp)
                .widthIn(max = 480.dp),
            verticalArrangement = Arrangement.spacedBy(2.dp)
        ) {
            Text(
                "BL-CLIENT  /  MINECRAFT JAVA",
                color = Color.White.copy(alpha = 0.68f),
                fontSize = 8.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.45.sp
            )
            Text(
                title,
                color = Color.White,
                fontSize = 18.sp,
                fontWeight = FontWeight.ExtraBold,
                letterSpacing = 0.35.sp,
                maxLines = 1
            )
            Text(
                subtitle,
                color = Color(0xFFD4D8DE),
                fontSize = 10.sp,
                fontWeight = FontWeight.Medium,
                maxLines = 1
            )
        }
        if (actionLabel != null && onAction != null) {
            OutlinedButton(
                onClick = onAction,
                modifier = Modifier.align(Alignment.CenterEnd).padding(end = 10.dp),
                shape = RoundedCornerShape(10.dp),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = 0.34f)),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = Color(0xA9101216),
                    contentColor = Color.White
                ),
                contentPadding = PaddingValues(horizontal = 9.dp, vertical = 6.dp)
            ) {
                Text(
                    actionLabel,
                    fontSize = 8.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1
                )
            }
        }
    }
}
