package com.israadev.nuxlauncher.ui.control

import android.graphics.BitmapFactory
import android.graphics.ImageDecoder
import android.graphics.drawable.Animatable
import android.graphics.drawable.BitmapDrawable
import android.graphics.drawable.Drawable
import android.os.Build
import android.widget.ImageView
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.viewinterop.AndroidView
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

/**
 * Renders a custom image across the complete virtual-control surface.
 * FIT_XY is intentional: wide images and GIFs fill the entire button without letterboxing.
 */
@Composable
fun BLControlButtonArtwork(
    path: String,
    modifier: Modifier = Modifier,
    cornerRadiusDp: Int = 8
) {
    val context = LocalContext.current
    val drawable by produceState<Drawable?>(initialValue = null, key1 = path) {
        value = withContext(Dispatchers.IO) {
            runCatching {
                val file = File(path)
                if (!file.isFile || file.length() <= 0L) return@runCatching null
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P && file.extension.equals("gif", true)) {
                    (ImageDecoder.decodeDrawable(ImageDecoder.createSource(file)) as? android.graphics.drawable.AnimatedImageDrawable)
                        ?.apply { repeatCount = android.graphics.drawable.AnimatedImageDrawable.REPEAT_INFINITE }
                } else {
                    val bitmap = BitmapFactory.decodeFile(file.absolutePath) ?: return@runCatching null
                    BitmapDrawable(context.resources, bitmap)
                }
            }.getOrNull()
        }
    }

    AndroidView(
        modifier = modifier.fillMaxSize().clip(RoundedCornerShape(cornerRadiusDp.dp)),
        factory = { viewContext ->
            ImageView(viewContext).apply {
                scaleType = ImageView.ScaleType.FIT_XY
                isClickable = false
                isFocusable = false
                isLongClickable = false
                importantForAccessibility = android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO
                setPadding(0, 0, 0, 0)
            }
        },
        update = { imageView ->
            if (imageView.drawable !== drawable) imageView.setImageDrawable(drawable)
            (drawable as? Animatable)?.start()
        }
    )
}
