package com.bountygaming.bountylauncher

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsHoveredAsState
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.hoverable
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button as MaterialButton
import androidx.compose.material3.ButtonColors
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton as MaterialOutlinedButton
import androidx.compose.material3.TextButton as MaterialTextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.boundsInWindow
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalWindowInfo
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.unit.dp

@Composable
private fun Modifier.bountyButtonMotion(source: MutableInteractionSource): Modifier {
    val hovered by source.collectIsHoveredAsState()
    val pressed by source.collectIsPressedAsState()
    val target = when {
        !LocalUiAnimations.current -> 1f
        pressed -> 0.965f
        hovered -> 1.025f
        else -> 1f
    }
    val scale by animateFloatAsState(
        targetValue = target,
        animationSpec = tween(durationMillis = 135),
        label = "bounty-button-scale"
    )
    return this
        .hoverable(interactionSource = source, enabled = LocalUiAnimations.current)
        .graphicsLayer {
            scaleX = scale
            scaleY = scale
        }
}

@Composable
internal fun Button(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    colors: ButtonColors = ButtonDefaults.buttonColors(),
    contentPadding: PaddingValues = ButtonDefaults.ContentPadding,
    content: @Composable RowScope.() -> Unit
) {
    val source = remember { MutableInteractionSource() }
    MaterialButton(
        onClick = onClick,
        modifier = modifier.bountyButtonMotion(source),
        enabled = enabled,
        shape = RoundedCornerShape(12.dp),
        colors = colors,
        contentPadding = contentPadding,
        interactionSource = source,
        content = content
    )
}

@Composable
internal fun OutlinedButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    border: BorderStroke? = BorderStroke(1.dp, MaterialTheme.colorScheme.outline.copy(alpha = 0.55f)),
    contentPadding: PaddingValues = ButtonDefaults.ContentPadding,
    content: @Composable RowScope.() -> Unit
) {
    val source = remember { MutableInteractionSource() }
    MaterialOutlinedButton(
        onClick = onClick,
        modifier = modifier.bountyButtonMotion(source),
        enabled = enabled,
        shape = RoundedCornerShape(12.dp),
        border = border,
        contentPadding = contentPadding,
        interactionSource = source,
        content = content
    )
}

@Composable
internal fun TextButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    content: @Composable RowScope.() -> Unit
) {
    val source = remember { MutableInteractionSource() }
    MaterialTextButton(
        onClick = onClick,
        modifier = modifier.clip(RoundedCornerShape(8.dp)).bountyButtonMotion(source),
        enabled = enabled,
        interactionSource = source,
        content = content
    )
}


@Composable
internal fun Modifier.revealOnScroll(): Modifier {
    val windowInfo = androidx.compose.ui.platform.LocalWindowInfo.current
    var inViewport by remember { mutableStateOf(false) }
    val alpha by animateFloatAsState(
        targetValue = if (inViewport) 1f else 0.88f,
        animationSpec = tween(190),
        label = "bounty-scroll-reveal-alpha"
    )
    val scale by animateFloatAsState(
        targetValue = if (inViewport) 1f else 0.985f,
        animationSpec = tween(190),
        label = "bounty-scroll-reveal-scale"
    )
    return this
        .onGloballyPositioned { coordinates ->
            val bounds = coordinates.boundsInWindow()
            val viewportHeight = windowInfo.containerSize.height.toFloat()
            inViewport = bounds.bottom > 0f && bounds.top < viewportHeight
        }
        .graphicsLayer {
            this.alpha = alpha
            scaleX = scale
            scaleY = scale
        }
}
