#!/usr/bin/env python3
"""Apply translucent glass styling and animated navigation to the generated BL-Menu."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MENU = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher/BLClientBMenu.kt"

if not MENU.is_file():
    raise SystemExit(f"Generated BL-Menu source is missing: {MENU}")

text = MENU.read_text(encoding="utf-8")

def ensure_import(value: str) -> None:
    global text
    line = "import " + value
    if line in text:
        return
    package_end = text.find("\n")
    if package_end < 0:
        raise SystemExit("Package declaration is missing while adding " + line)
    text = text[:package_end + 1] + "\n" + line + "\n" + text[package_end + 1:]

for item in (
    "androidx.compose.animation.AnimatedContent",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInHorizontally",
    "androidx.compose.animation.togetherWith",
    "androidx.compose.animation.animateColorAsState",
    "androidx.compose.animation.core.animateFloatAsState",
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.interaction.MutableInteractionSource",
    "androidx.compose.foundation.interaction.collectIsHoveredAsState",
    "androidx.compose.foundation.interaction.collectIsPressedAsState",
    "androidx.compose.foundation.hoverable",
    "androidx.compose.ui.graphics.graphicsLayer",
    "androidx.compose.ui.Alignment",
    "androidx.compose.material3.Switch",
    "androidx.compose.material3.SwitchDefaults",
):
    ensure_import(item)

old_colors = """private val BMenuSurface = Color(0xFF101318)
private val BMenuCard = Color(0xFF191D24)
private val BMenuLine = Color(0xFF303640)
private val BMenuText = Color(0xFFF4F6F8)
private val BMenuMuted = Color(0xFF9BA4B0)
private val BMenuSelected = Color(0xFF303640)"""
new_colors = """// Translucent blue-gray glass. Minecraft remains visible underneath the menu.
private val BMenuSurface = Color(0xB84C687B)
private val BMenuCard = Color(0x784B687A)
private val BMenuLine = Color(0x70FFFFFF)
private val BMenuText = Color(0xFFF5FAFD)
private val BMenuMuted = Color(0xD5DFEAF0)
private val BMenuSelected = Color(0xC05F879A)"""
if old_colors in text:
    text = text.replace(old_colors, new_colors, 1)
elif new_colors not in text:
    raise SystemExit("BL-Menu glass palette anchor mismatch")

# The generated menu itself is relabelled; branding remains consistent with the desktop launcher.
text = text.replace('"BL-CLIENT"', '"BOUNTY LAUNCHER"')
text = text.replace('Tr.t("BL-Client")', 'Tr.t("Bounty Launcher")')

# Animate the page content instead of switching it abruptly.
page_anchor = "                    when (page) {"
page_replacement = """                    AnimatedContent(
                        targetState = page,
                        transitionSpec = {
                            fadeIn(tween(170)) + slideInHorizontally { it / 18 } togetherWith fadeOut(tween(125))
                        },
                        label = "bl-menu-page-transition"
                    ) { activePage ->
                    when (activePage) {"""
if page_anchor in text:
    text = text.replace(page_anchor, page_replacement, 1)
    close_anchor = """                    }
                }

                Spacer(Modifier.height(8.dp))"""
    close_replacement = """                    }
                    }
                }

                Spacer(Modifier.height(8.dp))"""
    if close_anchor not in text:
        raise SystemExit("Could not close AnimatedContent around BL-Menu pages.")
    text = text.replace(close_anchor, close_replacement, 1)
elif "label = \"bl-menu-page-transition\"" not in text:
    raise SystemExit("BL-Menu page switch anchor mismatch")

# Content grows and shrinks smoothly when switching menu pages or expanding controls.
text = text.replace(
    ".padding(horizontal = 12.dp, vertical = 10.dp)\n            ) {",
    ".padding(horizontal = 12.dp, vertical = 10.dp)\n                    .animateContentSize(tween(180))\n            ) {",
    1
)
if "androidx.compose.animation.animateContentSize" not in text:
    ensure_import("androidx.compose.animation.animateContentSize")

start = text.index("@Composable\nprivate fun BMenuAction(")
end = text.index("\n@Composable\nprivate fun BMenuTabBar(", start)
new_action = r'''@Composable
private fun BMenuAction(
    title: String,
    subtitle: String,
    icon: ImageVector,
    active: Boolean = false,
    danger: Boolean = false,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    val interaction = remember { MutableInteractionSource() }
    val hovered by interaction.collectIsHoveredAsState()
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed) 0.965f else if (hovered) 1.018f else 1f,
        animationSpec = tween(130),
        label = "bl-menu-action-scale"
    )
    val tileColor by animateColorAsState(
        targetValue = when {
            active -> BMenuSelected
            hovered -> Color(0x9A7695A6)
            else -> BMenuCard
        },
        animationSpec = tween(150),
        label = "bl-menu-action-color"
    )
    Row(
        modifier = Modifier.fillMaxWidth()
            .graphicsLayer { scaleX = scale; scaleY = scale }
            .hoverable(interaction)
            .clip(shape)
            .background(tileColor)
            .border(1.dp, Color.White.copy(alpha = if (active || hovered) 0.28f else 0.12f), shape)
            .clickable(
                interactionSource = interaction,
                indication = null,
                onClick = onClick
            )
            .padding(horizontal = 10.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(
            modifier = Modifier.size(34.dp).clip(RoundedCornerShape(10.dp))
                .background(Color.White.copy(alpha = 0.14f)),
            contentAlignment = Alignment.Center
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (danger) Color(0xFFFFB8B8) else BMenuText,
                modifier = Modifier.size(17.dp)
            )
        }
        Spacer(Modifier.width(10.dp))
        Column(modifier = Modifier.weight(1f)) {
            Text(
                title,
                color = if (danger) Color(0xFFFFB8B8) else BMenuText,
                fontSize = 11.5.sp,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            Text(
                subtitle,
                color = BMenuMuted,
                fontSize = 9.sp,
                lineHeight = 12.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}
'''
text = text[:start] + new_action + text[end:]

start = text.index("@Composable\nprivate fun BMenuTabBar(")
new_tabs = r'''@Composable
private fun BMenuToggle(
    title: String,
    subtitle: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    val shape = RoundedCornerShape(12.dp)
    Row(
        modifier = Modifier.fillMaxWidth().clip(shape)
            .background(BMenuCard)
            .border(1.dp, BMenuLine.copy(alpha = 0.72f), shape)
            .padding(horizontal = 10.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = BMenuText, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Text(subtitle, color = BMenuMuted, fontSize = 8.5.sp, lineHeight = 11.sp, maxLines = 2)
        }
        Switch(
            checked = checked,
            onCheckedChange = onCheckedChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = Color(0xFF315D75),
                checkedTrackColor = Color(0xDCEBFAFF),
                uncheckedThumbColor = BMenuMuted,
                uncheckedTrackColor = Color(0x557A92A2),
                uncheckedBorderColor = Color.White.copy(alpha = 0.28f)
            )
        )
    }
}

@Composable
private fun BMenuTabBar(selected: BMenuPage, onSelect: (BMenuPage) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp))
            .background(BMenuCard)
            .border(1.dp, Color.White.copy(alpha = 0.12f), RoundedCornerShape(16.dp))
            .padding(4.dp),
        horizontalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        BMenuPage.values().forEach { item ->
            val active = item == selected
            val interaction = remember(item) { MutableInteractionSource() }
            val hovered by interaction.collectIsHoveredAsState()
            val pressed by interaction.collectIsPressedAsState()
            val scale by animateFloatAsState(
                targetValue = if (pressed) 0.94f else if (hovered) 1.045f else 1f,
                animationSpec = tween(130),
                label = "bl-menu-tab-scale"
            )
            val tabColor by animateColorAsState(
                targetValue = when {
                    active -> BMenuSelected
                    hovered -> Color(0x8B7898A9)
                    else -> Color.Transparent
                },
                animationSpec = tween(150),
                label = "bl-menu-tab-color"
            )
            Column(
                modifier = Modifier.weight(1f)
                    .graphicsLayer { scaleX = scale; scaleY = scale }
                    .hoverable(interaction)
                    .clip(RoundedCornerShape(12.dp))
                    .background(tabColor)
                    .clickable(
                        interactionSource = interaction,
                        indication = null
                    ) { onSelect(item) }
                    .padding(vertical = 5.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                Icon(
                    imageVector = item.icon,
                    contentDescription = Tr.t(item.label),
                    tint = if (active || hovered) BMenuText else BMenuMuted,
                    modifier = Modifier.size(17.dp)
                )
                Text(
                    text = item.label,
                    color = if (active) BMenuText else BMenuMuted,
                    fontSize = 8.5.sp,
                    fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            }
        }
    }
}
'''
text = text[:start] + new_tabs + "\n"
if "private val BMenuSurface = Color(0xB84C687B)" not in text:
    raise SystemExit("Glass palette was not applied.")
if "bl-menu-action-scale" not in text or "bl-menu-page-transition" not in text:
    raise SystemExit("Animated BL-Menu components were not applied.")

MENU.write_text(text, encoding="utf-8")
print("BL-Menu translucent glass theme and animated navigation applied.")
