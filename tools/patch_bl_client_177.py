#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: Liquid Glass Accounts, auth dialogs and Wardrobe."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required Android source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def write(path: Path, source: str) -> None:
    path.write_text(source, encoding="utf-8")


def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def add_import(source: str, package: str) -> str:
    line = "import " + package
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Missing Kotlin package declaration while adding " + package)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


# ---------------------------------------------------------------------------
# 1. Opt-in backdrop blur for full-screen account pages (Add Account / Wardrobe).
page_path = JAVA / "ui/components/AmberPage.kt"
page = require(page_path)
for package in (
    "android.os.Build",
    "android.view.WindowManager",
    "androidx.compose.ui.window.DialogWindowProvider",
    "androidx.compose.ui.platform.LocalView",
    "androidx.compose.runtime.SideEffect",
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.graphics.Brush",
):
    page = add_import(page, package)

page = once(
    page,
    """    scrimAlpha: Float = 0.82f,
    content: @Composable BoxScope.() -> Unit
) {
    val inScaledScreen = LocalNuxScaled.current
    val dismiss by rememberUpdatedState(onDismiss)

    Dialog(""",
    """    scrimAlpha: Float = 0.82f,
    liquidGlassBackdrop: Boolean = false,
    content: @Composable BoxScope.() -> Unit
) {
    val inScaledScreen = LocalNuxScaled.current
    val dismiss by rememberUpdatedState(onDismiss)
    val effectiveScrimAlpha = if (liquidGlassBackdrop) scrimAlpha.coerceAtMost(0.56f) else scrimAlpha
    val dialogView = LocalView.current
    if (liquidGlassBackdrop) {
        SideEffect {
            val window = (dialogView.parent as? DialogWindowProvider)?.window
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && window != null) {
                window.addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND)
                window.setBackgroundBlurRadius(32)
                window.setDimAmount(effectiveScrimAlpha)
            }
        }
    }

    Dialog(""",
    "account page backdrop blur option"
)
page = once(
    page,
    """.background(Color(0xFF121115).copy(alpha = scrimAlpha))""",
    """.background(Color(0xFF101A25).copy(alpha = effectiveScrimAlpha))""",
    "account page translucent scrim"
)

page = once(
    page,
    "CompositionLocalProvider(LocalGlassBackdrop provides null)",
    "CompositionLocalProvider(LocalGlassBackdrop provides if (liquidGlassBackdrop) LocalGlassBackdrop.current else null)",
    "inherit shared glass backdrop only for account dialogs"
)
page = once(
    page,
    """                    // Isinya (bukan tabir gelapnya) muncul pelan seperti jendela
                    Box(modifier = Modifier.fillMaxSize().amberPop(), content = content)
                }
            }
        }
    }
}""",
    """                    // Isinya (bukan tabir gelapnya) muncul pelan seperti jendela.
                    // Keep the shared wallpaper layer for account-only Liquid Glass pages.
                    if (liquidGlassBackdrop) {
                        Box(modifier = Modifier.fillMaxSize().amberPop(), content = content)
                    } else {
                        CompositionLocalProvider(LocalGlassBackdrop provides null) {
                            Box(modifier = Modifier.fillMaxSize().amberPop(), content = content)
                        }
                    }
                }
            }
        }
    }
}""",
    "preserve shared backdrop for account dialogs"
)
page = once(
    page,
    """    scrimAlpha: Float = 0.82f,
    actions: @Composable RowScope.(PageInfo) -> Unit = {},
    content: @Composable BoxScope.(PageInfo) -> Unit
) {
    AmberOverlay(
        onDismiss = onDismiss,
        dismissOnScrimTap = dismissOnScrimTap,
        scrimAlpha = scrimAlpha
    ) {""",
    """    scrimAlpha: Float = 0.82f,
    liquidGlassBackdrop: Boolean = false,
    actions: @Composable RowScope.(PageInfo) -> Unit = {},
    content: @Composable BoxScope.(PageInfo) -> Unit
) {
    AmberOverlay(
        onDismiss = onDismiss,
        dismissOnScrimTap = dismissOnScrimTap,
        scrimAlpha = scrimAlpha,
        liquidGlassBackdrop = liquidGlassBackdrop
    ) {""",
    "AmberPage opt-in Liquid Glass argument"
)
page = once(
    page,
    """                    subtitle = if (info.narrow) null else subtitle,
                    onDismiss = onDismiss,
                    info = info,
                    actions = actions""",
    """                    subtitle = if (info.narrow) null else subtitle,
                    onDismiss = onDismiss,
                    info = info,
                    liquidGlassBackdrop = liquidGlassBackdrop,
                    actions = actions""",
    "pass Liquid Glass state into page toolbar"
)
page = once(
    page,
    """    onDismiss: () -> Unit,
    info: PageInfo,
    actions: @Composable RowScope.(PageInfo) -> Unit
) {
    Row(""",
    """    onDismiss: () -> Unit,
    info: PageInfo,
    liquidGlassBackdrop: Boolean,
    actions: @Composable RowScope.(PageInfo) -> Unit
) {
    val glassTransition = rememberInfiniteTransition(label = "account-page-glass")
    val glassReflection by glassTransition.animateFloat(
        initialValue = -0.45f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(6400, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "account-page-reflection"
    )
    Row(""",
    "account page toolbar reflection state"
)
page = once(
    page,
    """.amberGlass(CircleShape)
                    .padding(horizontal = 4.dp),""",
    """.amberGlass(CircleShape)
                    .then(
                        if (liquidGlassBackdrop) Modifier.drawBehind {
                            val x = size.width * glassReflection
                            drawRect(
                                Brush.linearGradient(
                                    colors = listOf(
                                        Color.Transparent,
                                        Color.White.copy(alpha = 0.06f),
                                        Color(0xFF9BDDF5).copy(alpha = 0.12f),
                                        Color.Transparent
                                    ),
                                    start = Offset(x - size.width * 0.28f, 0f),
                                    end = Offset(x + size.width * 0.20f, size.height)
                                )
                            )
                        } else Modifier
                    )
                    .padding(horizontal = 4.dp), """,
    "account toolbar moving reflection"
)
page = once(
    page,
    """.background(AmberUi.SurfaceRaised, CircleShape)
                        .border(1.dp, AmberUi.OutlineStrong, CircleShape)""",
    """.background(
                            if (liquidGlassBackdrop) Color(0x77344E63) else AmberUi.SurfaceRaised,
                            CircleShape
                        )
                        .border(
                            1.dp,
                            if (liquidGlassBackdrop) Color(0xB9DDF2FF) else AmberUi.OutlineStrong,
                            CircleShape
                        )""",
    "account page title chip glass fill"
)
write(page_path, page)


# ---------------------------------------------------------------------------
# 2. Give NuxDialog an opt-in frosted backdrop, used only by account dialogs.
dialog_path = JAVA / "ui/components/NuxComponents.kt"
dialogs = require(dialog_path)
dialogs = add_import(dialogs, "android.os.Build")
dialogs = once(
    dialogs,
    """    overlay: @Composable BoxScope.() -> Unit = {},
    content: @Composable () -> Unit
) {
    val inScaledScreen = LocalNuxScaled.current""",
    """    overlay: @Composable BoxScope.() -> Unit = {},
    liquidGlassBackdrop: Boolean = false,
    content: @Composable () -> Unit
) {
    val inScaledScreen = LocalNuxScaled.current""",
    "NuxDialog opt-in Liquid Glass argument"
)
# NuxDialog already imports LocalView, DialogWindowProvider, WindowManager and SideEffect.
dialogs = once(
    dialogs,
    """    val inScaledScreen = LocalNuxScaled.current
    val isTablet = LocalNuxScale.current.isTablet
    val defaultWidthFraction = if (isTablet) 0.82f else 0.96f""",
    """    val inScaledScreen = LocalNuxScaled.current
    val isTablet = LocalNuxScale.current.isTablet
    val defaultWidthFraction = if (isTablet) 0.82f else 0.96f
    if (liquidGlassBackdrop) {
        val dialogView = LocalView.current
        SideEffect {
            val window = (dialogView.parent as? DialogWindowProvider)?.window
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && window != null) {
                window.addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND)
                window.setBackgroundBlurRadius(30)
            }
        }
    }""",
    "NuxDialog Android backdrop blur"
)
dialogs = once(
    dialogs,
    """.background(Color.Black.copy(alpha = 0.62f))""",
    """.background(Color(0xFF101A25).copy(alpha = if (liquidGlassBackdrop) 0.48f else 0.62f))""",
    "NuxDialog glass scrim"
)
dialogs = once(
    dialogs,
    """                    backgroundColor = NuxColors.Panel,
                    borderBrush = dialogEdge,""",
    """                    backgroundColor = if (liquidGlassBackdrop) Color(0xC0182B3B) else NuxColors.Panel,
                    borderBrush = if (liquidGlassBackdrop) {
                        Brush.linearGradient(
                            listOf(
                                Color.White.copy(alpha = 0.62f),
                                Color(0xFF9BDDF5).copy(alpha = 0.46f),
                                Color.White.copy(alpha = 0.12f)
                            )
                        )
                    } else dialogEdge,""",
    "NuxDialog frosted glass card"
)
write(dialog_path, dialogs)


# ---------------------------------------------------------------------------
# 3. Liquid Glass account home: list, details, buttons, provider chooser and forms.
accounts_path = JAVA / "ui/screens/AccountsScreen.kt"
accounts = require(accounts_path)
for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.interaction.MutableInteractionSource",
    "androidx.compose.foundation.interaction.collectIsPressedAsState",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.graphics.Brush",
    "androidx.compose.ui.graphics.Shape",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.unit.Dp",
):
    accounts = add_import(accounts, package)

account_helpers = r'''
private fun Modifier.accountLiquidGlass(
    shape: Shape,
    selected: Boolean = false,
    reflection: Float = 0f
): Modifier {
    val fill = if (selected) {
        listOf(Color(0xA83A5C75), Color(0x92314D64), Color(0xB2162938))
    } else {
        listOf(Color(0x8F263D50), Color(0x7C1D3042), Color(0xA90E1B28))
    }
    return this
        .shadow(if (selected) 18.dp else 12.dp, shape, clip = false)
        .clip(shape)
        .background(Brush.verticalGradient(fill), shape)
        .amberGlass(shape)
        .drawBehind {
            val x = size.width * reflection
            drawRect(
                brush = Brush.linearGradient(
                    colors = listOf(
                        Color.Transparent,
                        Color.White.copy(alpha = 0.045f),
                        Color(0xFF9DDEF5).copy(alpha = 0.12f),
                        Color.White.copy(alpha = 0.035f),
                        Color.Transparent
                    ),
                    start = Offset(x - size.width * 0.30f, 0f),
                    end = Offset(x + size.width * 0.22f, size.height)
                )
            )
            drawLine(
                color = Color.White.copy(alpha = if (selected) 0.38f else 0.25f),
                start = Offset(16.dp.toPx(), 1.dp.toPx()),
                end = Offset((size.width - 16.dp.toPx()).coerceAtLeast(16.dp.toPx()), 1.dp.toPx()),
                strokeWidth = 1.dp.toPx()
            )
        }
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(
                    Color.White.copy(alpha = if (selected) 0.66f else 0.46f),
                    Color(0xFF9BDDF5).copy(alpha = 0.42f),
                    Color.White.copy(alpha = 0.12f)
                )
            ),
            shape
        )
}

@Composable
private fun AccountGlassButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    icon: androidx.compose.ui.graphics.vector.ImageVector? = null,
    loading: Boolean = false,
    enabled: Boolean = true,
    filled: Boolean = true,
    danger: Boolean = false,
    height: Dp = 44.dp
) {
    val shape = RoundedCornerShape(14.dp)
    val transition = rememberInfiniteTransition(label = "account-button-glass")
    val reflection by transition.animateFloat(
        initialValue = -0.55f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(5700, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "account-button-reflection"
    )
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val base = when {
        danger -> Color(0x774A2933)
        filled -> Color(0x704D7896)
        else -> Color(0x442C455A)
    }
    Row(
        modifier = modifier
            .height(height)
            .accountLiquidGlass(shape, selected = filled && !danger, reflection = reflection)
            .background(base.copy(alpha = if (pressed) 0.34f else 0.18f), shape)
            .clickable(
                enabled = enabled && !loading,
                interactionSource = interaction,
                indication = null
            ) { onClick() }
            .padding(horizontal = 14.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (loading) {
            AmberSpinner(
                modifier = Modifier.size(16.dp),
                color = Color.White,
                strokeWidth = 2.dp
            )
            Spacer(Modifier.width(8.dp))
        } else if (icon != null) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (danger) Color(0xFFFFC5CD) else Color.White,
                modifier = Modifier.size(17.dp)
            )
            Spacer(Modifier.width(7.dp))
        }
        Text(
            text = text,
            color = if (enabled) Color.White else Color.White.copy(alpha = 0.45f),
            fontWeight = FontWeight.Bold,
            fontSize = 12.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }
}

@Composable
private fun AccountGlassChoicePill(
    text: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(12.dp)
    val transition = rememberInfiniteTransition(label = "account-choice-glass")
    val reflection by transition.animateFloat(
        initialValue = -0.6f,
        targetValue = 1.4f,
        animationSpec = infiniteRepeatable(
            animation = tween(6200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "account-choice-reflection"
    )
    Box(
        modifier = modifier
            .height(38.dp)
            .accountLiquidGlass(shape, selected, reflection)
            .background(
                if (selected) Color(0x554D7896) else Color(0x22283E52),
                shape
            )
            .clickable { onClick() }
            .padding(horizontal = 13.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = text,
            color = Color.White,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,
            fontSize = 12.sp,
            maxLines = 1
        )
    }
}

@Composable
private fun AccountGlassRailItem(
    title: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    icon: androidx.compose.ui.graphics.vector.ImageVector? = null,
    description: String? = null,
    tint: Color = Color(0xFFBDEBFF)
) {
    val shape = RoundedCornerShape(14.dp)
    val transition = rememberInfiniteTransition(label = "account-rail-glass")
    val reflection by transition.animateFloat(
        initialValue = -0.55f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(6500, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "account-rail-reflection"
    )
    Row(
        modifier = modifier
            .fillMaxWidth()
            .defaultMinSize(minHeight = if (description != null) 56.dp else 46.dp)
            .accountLiquidGlass(shape, selected, reflection)
            .background(if (selected) Color(0x554A718D) else Color(0x22273D50), shape)
            .clickable { onClick() }
            .padding(horizontal = 10.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(9.dp)
    ) {
        if (icon != null) {
            Box(
                modifier = Modifier.size(34.dp).clip(CircleShape)
                    .background(tint.copy(alpha = if (selected) 0.27f else 0.16f))
                    .border(1.dp, Color.White.copy(alpha = 0.22f), CircleShape),
                contentAlignment = Alignment.Center
            ) {
                Icon(icon, contentDescription = null, tint = tint, modifier = Modifier.size(19.dp))
            }
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
            Text(
                text = title,
                color = Color.White,
                fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,
                fontSize = 13.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            if (description != null) {
                Text(description, color = Color(0xFFD0DDE7), fontSize = 10.sp, maxLines = 1)
            }
        }
    }
}

@Composable
private fun AccountGlassPanel(
    modifier: Modifier = Modifier,
    padding: Dp = 16.dp,
    content: @Composable ColumnScope.() -> Unit
) {
    val shape = RoundedCornerShape(23.dp)
    val transition = rememberInfiniteTransition(label = "account-panel-glass")
    val reflection by transition.animateFloat(
        initialValue = -0.45f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(6500, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "account-panel-reflection"
    )
    Column(
        modifier = modifier.fillMaxWidth()
            .accountLiquidGlass(shape, selected = false, reflection = reflection)
            .padding(padding),
        content = content
    )
}
'''
if "private fun Modifier.accountLiquidGlass(" not in accounts:
    marker = "/**\n * Layar Akun gaya baru:"
    if accounts.count(marker) != 1:
        raise SystemExit("Cannot locate the AccountsScreen helper insertion point.")
    accounts = accounts.replace(marker, account_helpers + "\n\n" + marker, 1)

# Screen-level moving glass highlight and a transparent root over the shared wallpaper.
accounts = once(
    accounts,
    """    val context = LocalContext.current
    val coroutineScope = rememberCoroutineScope()""",
    """    val context = LocalContext.current
    val coroutineScope = rememberCoroutineScope()
    val accountGlassTransition = rememberInfiniteTransition(label = "accounts-screen-glass")
    val accountGlassReflection by accountGlassTransition.animateFloat(
        initialValue = -0.5f,
        targetValue = 1.5f,
        animationSpec = infiniteRepeatable(
            animation = tween(7200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "accounts-screen-reflection"
    )""",
    "Accounts screen reflection state"
)
accounts = once(
    accounts,
    """        modifier = modifier
            .fillMaxSize()
            .padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)""",
    """        modifier = modifier
            .fillMaxSize()
            .background(Color.Transparent)
            .padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)""",
    "transparent Accounts root"
)
accounts = once(
    accounts,
    """            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {""",
    """            modifier = Modifier
                .fillMaxWidth()
                .accountLiquidGlass(RoundedCornerShape(16.dp), reflection = accountGlassReflection)
                .padding(horizontal = 5.dp, vertical = 4.dp)
                .padding(bottom = 8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {""",
    "Accounts glass navigation toolbar"
)
accounts = accounts.replace("            AmberPillButton(\n                text = \"Tambah akun\",", "            AccountGlassButton(\n                text = \"Tambah akun\",", 1)
accounts = once(
    accounts,
    """                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(""",
    """                    Column(
                        modifier = Modifier.fillMaxWidth()
                            .accountLiquidGlass(RoundedCornerShape(22.dp), reflection = accountGlassReflection)
                            .padding(22.dp),
                        horizontalAlignment = Alignment.CenterHorizontally
                    ) {
                        Icon(""",
    "empty Accounts glass state"
)
accounts = once(
    accounts,
    """                            account = acc,
                            isCurrent = acc.id == currentAccount?.id,
                            onClick = { AccountManager.selectAccount(acc) }""",
    """                            account = acc,
                            isCurrent = acc.id == currentAccount?.id,
                            reflection = accountGlassReflection,
                            onClick = { AccountManager.selectAccount(acc) }""",
    "account list reflection binding"
)
accounts = once(
    accounts,
    """                        onDelete = { accountToDelete = acc },
                        modifier = Modifier
                            .weight(1.7f)
                            .fillMaxHeight()""",
    """                        onDelete = { accountToDelete = acc },
                        modifier = Modifier
                            .weight(1.7f)
                            .fillMaxHeight(),
                        reflection = accountGlassReflection""",
    "account detail reflection binding"
)

# List card and detail card become glass even in Default mode, with real wallpaper blur in Liquid mode.
accounts = once(
    accounts,
    """    isCurrent: Boolean,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(26.dp)
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(shape)
            .then(
                if (isCurrent) {
                    Modifier
                        .background(AmberUi.SurfaceRaised, shape)
                        .border(1.5.dp, AmberUi.OutlineStrong, shape)
                } else {
                    Modifier.amberGlass(shape)
                }
            )
            .clickable { onClick() }""",
    """    isCurrent: Boolean,
    reflection: Float = 0f,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(23.dp)
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .accountLiquidGlass(shape, selected = isCurrent, reflection = reflection)
            .background(if (isCurrent) Color(0x3E78BFE8) else Color(0x172C4A61), shape)
            .clickable { onClick() }""",
    "AccountListCard Liquid Glass surface"
)
accounts = once(
    accounts,
    """                    .height(30.dp)
                    .clip(CircleShape)
                    .background(AmberUi.AccentBrush, CircleShape)
                    .border(1.dp, AmberUi.AccentEdge, CircleShape)""",
    """                    .height(30.dp)
                    .accountLiquidGlass(CircleShape, selected = true, reflection = reflection)
                    .background(Color(0x554D87A8), CircleShape)""",
    "Active account glass badge"
)
accounts = once(
    accounts,
    """    onRefresh: () -> Unit,
    onDelete: () -> Unit,
    modifier: Modifier = Modifier
) {""",
    """    onRefresh: () -> Unit,
    onDelete: () -> Unit,
    modifier: Modifier = Modifier,
    reflection: Float = 0f
) {""",
    "AccountDetailCard reflection parameter"
)
accounts = once(
    accounts,
    """        modifier = modifier
            .clip(shape)
            .amberGlass(shape)
            .padding(horizontal = 18.dp, vertical = 16.dp),""",
    """        modifier = modifier
            .accountLiquidGlass(shape, selected = true, reflection = reflection)
            .padding(horizontal = 18.dp, vertical = 16.dp),""",
    "AccountDetailCard Liquid Glass surface"
)
accounts = accounts.replace("                AmberPillButton(\n                    text = if (refreshing)", "                AccountGlassButton(\n                    text = if (refreshing)", 1)
accounts = accounts.replace("                AmberPillButton(\n                    text = \"Hapus akun\",", "                AccountGlassButton(\n                    text = \"Hapus akun\",", 1)

# Add Account page and its provider-specific surfaces/buttons.
accounts = accounts.replace("        AmberPanel {", "        AccountGlassPanel {", 1)
accounts = accounts.replace("                    AmberActionButton(", "                    AccountGlassButton(", 3)
accounts = accounts.replace("                    AmberChoicePill(", "                    AccountGlassChoicePill(", 3)
accounts = accounts.replace("                    AmberRailItem(", "                    AccountGlassRailItem(", 3)
accounts = once(
    accounts,
    """        subtitle = "Pilih cara masuk ke Minecraft"
    ) { info ->""",
    """        subtitle = "Pilih cara masuk ke Minecraft",
        liquidGlassBackdrop = true
    ) { info ->""",
    "Add Account modal Liquid Glass backdrop"
)

# Delete confirmation is also a frosted account window; buttons remain explicit and readable.
accounts = once(
    accounts,
    """    NuxDialog(
        onDismissRequest = onDismiss,
        modifier = Modifier
            .fillMaxWidth(0.55f)""",
    """    NuxDialog(
        onDismissRequest = onDismiss,
        liquidGlassBackdrop = true,
        modifier = Modifier
            .fillMaxWidth(0.55f)""",
    "Delete Account dialog backdrop blur"
)
accounts = once(
    accounts,
    """            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp, vertical = 16.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Box(""",
    """            modifier = Modifier
                .fillMaxWidth()
                .accountLiquidGlass(RoundedCornerShape(21.dp), reflection = 0.55f)
                .padding(horizontal = 20.dp, vertical = 16.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Box(""",
    "Delete Account inner glass surface"
)
# Give Delete dialog's legacy NuxButtons translucent surfaces and explicit white text.
accounts = accounts.replace(
    """                    backgroundColor = Color.Transparent,
                    cornerRadius = 20.dp,""",
    """                    backgroundColor = Color(0x553A5D76),
                    contentColor = Color.White,
                    borderColor = Color(0xA9DCEEFF),
                    cornerRadius = 14.dp,""",
    1
)
accounts = accounts.replace(
    """                    backgroundColor = NuxColors.ErrorRed,
                    contentColor = NuxColors.DarkGray,
                    cornerRadius = 20.dp,""",
    """                    backgroundColor = Color(0x805B3440),
                    contentColor = Color.White,
                    borderColor = Color(0xB7F0CDD4),
                    cornerRadius = 14.dp,""",
    1
)

# Ensure all the intended account composables use the new local glass surfaces.
for token in (
    "private fun Modifier.accountLiquidGlass(",
    "private fun AccountGlassButton(",
    "private fun AccountGlassChoicePill(",
    "private fun AccountGlassRailItem(",
    "private fun AccountGlassPanel(",
    "AccountListCard Liquid Glass",
    "accountGlassReflection",
    "liquidGlassBackdrop = true",
    "AccountGlassButton(",
    "AccountGlassChoicePill(",
    "AccountGlassRailItem(",
):
    if token not in accounts:
        raise SystemExit("Accounts Liquid Glass integration missing: " + token)
if ".amberGlass(shape)" in accounts[accounts.find("private fun AccountListCard("):accounts.find("private fun AccountDetailCard(")]:
    raise SystemExit("Account list card retained its old non-reflective surface.")
write(accounts_path, accounts)


# ---------------------------------------------------------------------------
# 4. Wardrobe / skin & cape editor: frosted panels, controls, tabs and preview.
wardrobe_path = JAVA / "ui/dialogs/NuxWardrobeDialog.kt"
wardrobe = require(wardrobe_path)
for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.foundation.interaction.MutableInteractionSource",
    "androidx.compose.foundation.interaction.collectIsPressedAsState",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.graphics.Brush",
    "androidx.compose.ui.graphics.Shape",
    "androidx.compose.ui.unit.Dp",
):
    wardrobe = add_import(wardrobe, package)

wardrobe_helpers = r'''
private fun Modifier.wardrobeLiquidGlass(
    shape: Shape,
    selected: Boolean = false,
    reflection: Float = 0f,
    tint: Color = Color(0xFF9BDDF5)
): Modifier {
    return this
        .shadow(if (selected) 16.dp else 10.dp, shape, clip = false)
        .clip(shape)
        .background(
            Brush.verticalGradient(
                if (selected) {
                    listOf(Color(0xB63A5F78), Color(0x97304B62), Color(0xB80D1C2A))
                } else {
                    listOf(Color(0x95283E50), Color(0x801C3042), Color(0xA80B1825))
                }
            ),
            shape
        )
        .amberGlass(shape)
        .drawBehind {
            val x = size.width * reflection
            drawRect(
                brush = Brush.linearGradient(
                    colors = listOf(
                        Color.Transparent,
                        Color.White.copy(alpha = 0.045f),
                        tint.copy(alpha = 0.12f),
                        Color.White.copy(alpha = 0.035f),
                        Color.Transparent
                    ),
                    start = Offset(x - size.width * 0.30f, 0f),
                    end = Offset(x + size.width * 0.20f, size.height)
                )
            )
            drawLine(
                color = Color.White.copy(alpha = if (selected) 0.38f else 0.22f),
                start = Offset(13.dp.toPx(), 1.dp.toPx()),
                end = Offset((size.width - 13.dp.toPx()).coerceAtLeast(13.dp.toPx()), 1.dp.toPx()),
                strokeWidth = 1.dp.toPx()
            )
        }
        .border(
            1.dp,
            Brush.linearGradient(
                listOf(Color.White.copy(alpha = 0.54f), tint.copy(alpha = 0.43f), Color.White.copy(alpha = 0.13f))
            ),
            shape
        )
}

@Composable
private fun rememberWardrobeReflection(label: String): Float {
    val transition = rememberInfiniteTransition(label = label)
    val reflection by transition.animateFloat(
        initialValue = -0.50f,
        targetValue = 1.50f,
        animationSpec = infiniteRepeatable(
            animation = tween(6500, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "$label-reflection"
    )
    return reflection
}

@Composable
private fun WardrobeGlassPanel(
    modifier: Modifier = Modifier,
    padding: Dp = 16.dp,
    content: @Composable ColumnScope.() -> Unit
) {
    val shape = RoundedCornerShape(22.dp)
    val reflection = rememberWardrobeReflection("wardrobe-panel")
    Column(
        modifier = modifier.fillMaxWidth()
            .wardrobeLiquidGlass(shape, reflection = reflection)
            .padding(padding),
        content = content
    )
}

@Composable
private fun WardrobeGlassButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    icon: ImageVector? = null,
    loading: Boolean = false,
    enabled: Boolean = true,
    filled: Boolean = true,
    height: Dp = 44.dp
) {
    val shape = RoundedCornerShape(14.dp)
    val reflection = rememberWardrobeReflection("wardrobe-button")
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    Row(
        modifier = modifier.height(height)
            .wardrobeLiquidGlass(shape, selected = filled, reflection = reflection)
            .background(
                if (filled) Color(0x4C4D7896) else Color(0x242C455A),
                shape
            )
            .clickable(
                enabled = enabled && !loading,
                interactionSource = interaction,
                indication = null
            ) { onClick() }
            .padding(horizontal = 15.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (loading) {
            AmberSpinner(Modifier.size(16.dp), color = Color.White, strokeWidth = 2.dp)
            Spacer(Modifier.width(8.dp))
        } else if (icon != null) {
            Icon(icon, contentDescription = null, tint = Color.White, modifier = Modifier.size(17.dp))
            Spacer(Modifier.width(7.dp))
        }
        Text(
            text = text,
            color = Color.White.copy(alpha = if (enabled) 1f else 0.48f),
            fontWeight = FontWeight.Bold,
            fontSize = 12.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }
}

@Composable
private fun WardrobeGlassChoicePill(
    text: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(12.dp)
    val reflection = rememberWardrobeReflection("wardrobe-choice")
    Box(
        modifier = modifier.height(36.dp)
            .wardrobeLiquidGlass(shape, selected = selected, reflection = reflection)
            .clickable { onClick() }
            .padding(horizontal = 13.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(text, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp, maxLines = 1)
    }
}
'''
if "private fun Modifier.wardrobeLiquidGlass(" not in wardrobe:
    marker = "@Composable\nfun NuxWardrobeDialog("
    if wardrobe.count(marker) != 1:
        raise SystemExit("Cannot locate Wardrobe composable helper insertion point.")
    wardrobe = wardrobe.replace(marker, wardrobe_helpers + "\n\n" + marker, 1)
wardrobe = wardrobe.replace("AmberPanel {", "WardrobeGlassPanel {")
wardrobe = wardrobe.replace("AmberActionButton(", "WardrobeGlassButton(")
wardrobe = wardrobe.replace("AmberChoicePill(", "WardrobeGlassChoicePill(")
wardrobe = once(
    wardrobe,
    """        subtitle = account.username,
        actions = { info ->""",
    """        subtitle = account.username,
        liquidGlassBackdrop = true,
        actions = { info ->""",
    "Wardrobe page Liquid Glass backdrop"
)
wardrobe = once(
    wardrobe,
    """        val vpShape = RoundedCornerShape(26.dp)
        Box(
            modifier = vpModifier
                .clip(vpShape)
                .background(AmberUi.SurfaceRaised, vpShape)
                .border(1.dp, AmberUi.OutlineStrong, vpShape)
        ) {""",
    """        val vpShape = RoundedCornerShape(26.dp)
        val previewReflection = rememberWardrobeReflection("wardrobe-3d-preview")
        Box(
            modifier = vpModifier
                .wardrobeLiquidGlass(vpShape, selected = true, reflection = previewReflection)
        ) {""",
    "Wardrobe 3D preview glass surface"
)
wardrobe = once(
    wardrobe,
    """                modifier = Modifier
                    .size(36.dp)
                    .clip(CircleShape)
                    .background(if (active) AmberUi.AccentBrush else SolidColor(Color.Black.copy(alpha = 0.55f)), CircleShape)
                    .border(1.dp, if (active) AmberUi.AccentEdge else AmberUi.Outline, CircleShape)
                    .clickable { onClick() },""",
    """                modifier = Modifier
                    .size(36.dp)
                    .wardrobeLiquidGlass(
                        CircleShape,
                        selected = active,
                        reflection = rememberWardrobeReflection("wardrobe-preview-control")
                    )
                    .clickable { onClick() },""",
    "Wardrobe preview buttons"
)
# The option cards now use the same frosted glass whether selected or not.
wardrobe = once(
    wardrobe,
    """    Row(
        modifier = Modifier
            .fillMaxWidth()
            .defaultMinSize(minHeight = 44.dp)
            .clip(CircleShape)
            .then(
                if (selected) {
                    Modifier
                        .background(tint.copy(alpha = 0.20f), CircleShape)
                        .border(1.dp, tint, CircleShape)
                } else {
                    Modifier.amberGlass(CircleShape)
                }
            )
            .clickable { onClick() }""",
    """    val reflection = rememberWardrobeReflection("wardrobe-option")
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .defaultMinSize(minHeight = 44.dp)
            .wardrobeLiquidGlass(CircleShape, selected, reflection, tint)
            .clickable { onClick() }""",
    "Wardrobe cape option glass surface"
)
wardrobe = once(
    wardrobe,
    """    val shape = RoundedCornerShape(20.dp)
    Column(
        modifier = modifier
            .clip(shape)
            .then(
                if (selected) {
                    Modifier
                        .background(AmberUi.AccentBrush, shape)
                        .border(1.dp, AmberUi.AccentEdge, shape)
                } else {
                    Modifier.amberGlass(shape)
                }
            )
            .clickable { onClick() }""",
    """    val shape = RoundedCornerShape(18.dp)
    val reflection = rememberWardrobeReflection("wardrobe-model-option")
    Column(
        modifier = modifier
            .wardrobeLiquidGlass(shape, selected, reflection)
            .clickable { onClick() }""",
    "Wardrobe model option glass surface"
)
wardrobe = wardrobe.replace("private val CapeAccent = Color(0xFFC084FC)", "private val CapeAccent = Color(0xFF9BDDF5)")
wardrobe = wardrobe.replace("private val ElyByAccent = Color(0xFFB79CFF)", "private val ElyByAccent = Color(0xFFAFCFE4)")
# All former amberGlass calls inside the screen should now have a dedicated wardrobe glass implementation.
if wardrobe.count(".amberGlass(") != 1:
    raise SystemExit("Wardrobe should use its shared Liquid Glass helper for all legacy surfaces.")
for token in (
    "private fun Modifier.wardrobeLiquidGlass(",
    "WardrobeGlassPanel {",
    "WardrobeGlassButton(",
    "WardrobeGlassChoicePill(",
    "liquidGlassBackdrop = true",
    "wardrobeLiquidGlass(vpShape",
):
    if token not in wardrobe:
        raise SystemExit("Wardrobe Liquid Glass integration missing: " + token)
write(wardrobe_path, wardrobe)


# ---------------------------------------------------------------------------
# 5. Microsoft device-code login: blurred window and translucent status/code/actions.
ms_path = JAVA / "ui/dialogs/NuxMicrosoftAuthDialog.kt"
ms = require(ms_path)
for package in (
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.tween",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.graphics.Brush",
):
    ms = add_import(ms, package)
ms = once(
    ms,
    """    var statusText by remember { mutableStateOf("Menunggu login di browser...") }

    val linkUrl""",
    """    var statusText by remember { mutableStateOf("Menunggu login di browser...") }
    val authGlassTransition = rememberInfiniteTransition(label = "microsoft-auth-glass")
    val authGlassReflection by authGlassTransition.animateFloat(
        initialValue = -0.5f,
        targetValue = 1.5f,
        animationSpec = infiniteRepeatable(
            animation = tween(6200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "microsoft-auth-reflection"
    )

    val linkUrl""",
    "Microsoft auth dialog reflection"
)
ms = once(
    ms,
    """    NuxDialog(
        onDismissRequest = {""",
    """    NuxDialog(
        onDismissRequest = {""",
    "Microsoft NuxDialog anchor"
)
ms = once(
    ms,
    """        modifier = Modifier.fillMaxWidth(0.9f)
    ) {""",
    """        modifier = Modifier.fillMaxWidth(0.9f),
        liquidGlassBackdrop = true
    ) {""",
    "Microsoft auth Liquid Glass backdrop"
)
ms = once(
    ms,
    """            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 14.dp),""",
    """            modifier = Modifier
                .fillMaxWidth()
                .drawBehind {
                    val x = size.width * authGlassReflection
                    drawRect(
                        brush = Brush.linearGradient(
                            colors = listOf(
                                Color.Transparent,
                                Color.White.copy(alpha = 0.035f),
                                Color(0xFF9BDDF5).copy(alpha = 0.085f),
                                Color.Transparent
                            ),
                            start = Offset(x - size.width * 0.28f, 0f),
                            end = Offset(x + size.width * 0.18f, size.height)
                        )
                    )
                }
                .padding(horizontal = 16.dp, vertical = 14.dp), """,
    "Microsoft auth moving reflection layer"
)
ms = ms.replace(
    ".background(NuxColors.SurfaceInput, RoundedCornerShape(8.dp))",
    ".background(Color(0x7A294255), RoundedCornerShape(11.dp))",
    2
)
ms = ms.replace(
    ".border(1.dp, Color(0xFF0078D4).copy(alpha = 0.5f), RoundedCornerShape(8.dp))",
    ".border(1.dp, Color(0xB7BDEBFF), RoundedCornerShape(11.dp))",
    1
)
ms = ms.replace(
    "backgroundColor = NuxColors.Yellow,\n                cornerRadius = 20.dp,",
    "backgroundColor = Color(0x80507895),\n                contentColor = Color.White,\n                borderColor = Color(0xB8DDF2FF),\n                cornerRadius = 14.dp,",
    1
)
if "liquidGlassBackdrop = true" not in ms or "authGlassReflection" not in ms:
    raise SystemExit("Microsoft authorization dialog Liquid Glass integration is incomplete.")
write(ms_path, ms)


# ---------------------------------------------------------------------------
# 6. Blur the already shared secondary user wallpaper behind Accounts, without
# drawing a duplicate image. This is the single source used by all dashboard tabs.
dashboard_path = JAVA / "ui/screens/DashboardScreen.kt"
dashboard = require(dashboard_path)
dashboard = once(
    dashboard,
    'modifier = if (currentTab == "features" || currentTab == "mods") {',
    'modifier = if (currentTab == "features" || currentTab == "mods" || currentTab == "accounts") {',
    "blur the shared wallpaper behind Accounts"
)
if 'currentTab == "accounts"' not in dashboard or ".blur(9.dp)" not in dashboard:
    raise SystemExit("The user's shared wallpaper is not blurred behind the Accounts screen.")
write(dashboard_path, dashboard)


# ---------------------------------------------------------------------------
# 7. Structural validation: preserve all authentication, management and wardrobe callbacks.
for path, tokens in (
    (accounts_path, (
        "AccountManager.selectAccount(acc)",
        "AccountManager.addAccount(context, newAcc)",
        "AccountManager.removeAccount(context, target)",
        "MicrosoftAuthService.startDeviceCodeFlow()",
        "ElyByAuthService.loginWithCredentials(",
        "ElyByTwoFactorRequiredException",
        "accountGlassReflection",
        "liquidGlassBackdrop = true",
    )),
    (wardrobe_path, (
        "MicrosoftWardrobeService.uploadSkin(",
        "MicrosoftWardrobeService.changeCape(",
        "SkinUtils.importSkinFromUri(",
        "SkinUtils.importCapeFromUri(",
        "WardrobeGlassPanel {",
        "WardrobeGlassButton(",
        "wardrobeLiquidGlass(vpShape",
    )),
    (ms_path, (
        "MicrosoftAuthService.pollForToken(",
        "MicrosoftAuthService.completeMinecraftAuth(",
        "onSuccess(account)",
        "isCancelled = true",
        "liquidGlassBackdrop = true",
    )),
    (page_path, (
        "liquidGlassBackdrop: Boolean = false",
        "LocalGlassBackdrop provides if (liquidGlassBackdrop) LocalGlassBackdrop.current else null",
        "window.setBackgroundBlurRadius(32)",
    )),
    (dialog_path, (
        "liquidGlassBackdrop: Boolean = false",
        "window.setBackgroundBlurRadius(30)",
        "Color(0xC0182B3B)",
    )),
):
    source = require(path)
    for token in tokens:
        if token not in source:
            raise SystemExit(f"Accounts Liquid Glass verification failed in {path.name}: {token}")

print("BOUNTY CLIENT 1.2.0: Accounts, Add Account, delete confirmation, Microsoft login and Wardrobe use Liquid Glass.")
print("Account pages keep the shared user wallpaper; account-only modal windows now preserve its blurred backdrop.")
print("Account selection, token refresh, Microsoft/Ely.by sign-in, 2FA, skin/cape upload and delete callbacks are retained.")
