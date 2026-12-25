#!/usr/bin/env python3
"""BL-Client 1.0.38 Dark Glass 5 Accounts + local photo cape."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def read(rel):
    p = JAVA / rel
    if not p.is_file():
        raise SystemExit("Missing source: " + str(p))
    return p.read_text(encoding="utf-8")

def write(rel, data):
    p = JAVA / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data, encoding="utf-8")

def replace_once(src, old, new, label):
    n = src.count(old)
    if n == 0 and new in src:
        return src
    if n != 1:
        raise SystemExit(label + ": expected 1 anchor, found " + str(n))
    return src.replace(old, new, 1)

version_file = ROOT / "BL_CLIENT_VERSION"
version = version_file.read_text(encoding="utf-8").strip()
if version == "1.0.38":
    if "BLAccountTheme" in read("ui/screens/AccountsScreen.kt"):
        print("1.0.38 account patch already applied.")
        raise SystemExit(0)
if version != "1.0.37":
    raise SystemExit("Expected version 1.0.37 after patch 138, got " + version)

# Account-only Dark Glass 5 theme.
theme = r'''package com.israadev.nuxlauncher.ui.screens

import android.graphics.Typeface
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

internal object BLAccountColors {
    val Background = Color(0xFF050505)
    val Card = Color(0xFF141414)
    val Nested = Color(0xFF292929)
    val Border = Color(0xFFBDBDBD)
    val Primary = Color(0xFFFFFFFF)
    val Secondary = Color(0xFFBDBDBD)
    val Button = Color(0xFFFFFFFF)
    val ButtonText = Color(0xFF050505)
    val ButtonBrush = Brush.verticalGradient(listOf(Color.White, Color(0xFFF4F4F4)))
}
internal val LocalBLAccountDarkGlass = staticCompositionLocalOf { false }

@Composable
internal fun BLAccountTheme(content: @Composable () -> Unit) {
    val context = LocalContext.current
    val typeface = remember(context) {
        runCatching { Typeface.createFromAsset(context.assets, "fonts/Baloo2.ttf") }
            .getOrDefault(Typeface.DEFAULT)
    }
    val family = remember(typeface) { FontFamily(typeface) }
    val style = LocalTextStyle.current.copy(fontFamily = family, color = BLAccountColors.Primary)
    CompositionLocalProvider(
        LocalBLAccountDarkGlass provides true,
        LocalTextStyle provides style
    ) { content() }
}

fun Modifier.blAccountGlass(shape: Shape, nested: Boolean = false): Modifier {
    val fill = if (nested) BLAccountColors.Nested else BLAccountColors.Card
    return clip(shape)
        .background(Brush.verticalGradient(listOf(Color.White.copy(alpha = 0.055f), fill.copy(alpha = 0.98f), fill)), shape)
        .border(1.dp, BLAccountColors.Border.copy(alpha = 0.28f), shape)
}

@Composable
internal fun BLAccountButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    primary: Boolean = false,
    danger: Boolean = false,
    enabled: Boolean = true,
    icon: ImageVector? = null,
    compact: Boolean = false
) {
    val shape = RoundedCornerShape(if (compact) 12.dp else 15.dp)
    val fill = if (primary) BLAccountColors.Button else BLAccountColors.Nested
    val label = if (primary) BLAccountColors.ButtonText else BLAccountColors.Primary
    Row(
        modifier = modifier.height(if (compact) 38.dp else 44.dp)
            .clip(shape).background(fill.copy(alpha = if (enabled) 1f else 0.45f), shape)
            .border(1.dp, BLAccountColors.Border.copy(alpha = if (primary) 0.58f else 0.26f), shape)
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = if (compact) 11.dp else 14.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (icon != null) {
            Icon(icon, contentDescription = null, tint = label.copy(alpha = if (enabled) 1f else 0.58f), modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
        }
        Text(text, color = label.copy(alpha = if (enabled) 1f else 0.58f), fontSize = if (compact) 11.sp else 12.sp, fontWeight = FontWeight.Bold, maxLines = 1)
    }
}

@Composable
internal fun BLAccountIconButton(
    icon: ImageVector,
    description: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier = modifier.size(42.dp).clip(shape).background(BLAccountColors.Nested)
            .border(1.dp, BLAccountColors.Border.copy(alpha = 0.28f), shape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) { Icon(icon, contentDescription = description, tint = BLAccountColors.Primary) }
}
'''
write("ui/screens/BLAccountDarkGlass.kt", theme)
if not (APP / "src/main/assets/fonts/Baloo2.ttf").is_file():
    raise SystemExit("Baloo 2 font is missing.")

# Main Accounts screen.
rel = "ui/screens/AccountsScreen.kt"
s = read(rel)
# The Accounts header may have been localized/reshaped by earlier client patches.
# Replace the first top navigation row directly before the empty-account state.
marker = s.find("if (accounts.isEmpty()) {")
if marker < 0:
    raise SystemExit("Accounts empty-state anchor not found")
row_start = s.rfind("        Row(", 0, marker)
row_end = s.find("\n        }\n\n        if (accounts.isEmpty()) {", row_start)
if row_start < 0 or row_end < 0:
    raise SystemExit("Accounts top navigation row boundaries not found")
row_end += len("\n        }")
new_header = """        Row(
            modifier = Modifier.fillMaxWidth().padding(bottom = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            BLAccountIconButton(Icons.Outlined.ChevronLeft, "Назад", onNavigateBack)
            Column(modifier = Modifier.weight(1f)) {
                Text("АККАУНТ", color = BLAccountColors.Primary, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                Text("Профили Minecraft", color = BLAccountColors.Secondary, fontSize = 10.sp)
            }
            BLAccountButton("Моды", onOpenMods, compact = true)
            BLAccountButton("Настройки", onOpenSettings, compact = true)
            BLAccountButton("Добавить", { showAddAccountDialog = true }, icon = Icons.Outlined.Add, primary = true)
        }"""
s = s[:row_start] + new_header + s[row_end:]

# The 1.0.7 account screen is a 3D skin viewer; replace its bottom action rail.
detail_start = s.find("private fun AccountDetailCard(")
row_start = s.find("        Row(\n            modifier = Modifier\n                .align(Alignment.BottomCenter)", detail_start)
row_end_marker = "\n        }\n    }\n}\n\n"
row_end = s.find(row_end_marker, row_start)
if detail_start < 0 or row_start < 0 or row_end < 0:
    raise SystemExit("3D account viewer action rail not found")
row_end += len("\n        }")
new_row = """        Row(
            modifier = Modifier.align(Alignment.BottomCenter).fillMaxWidth().padding(9.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            BLAccountButton(
                "UUID",
                onClick = { clipboardManager.setText(AnnotatedString(account.uuid)) },
                compact = true,
                icon = Icons.Outlined.ContentCopy,
                modifier = Modifier.weight(0.7f)
            )
            BLAccountButton(
                "Плащ",
                onClick = onEdit,
                compact = true,
                icon = Icons.Outlined.Checkroom,
                modifier = Modifier.weight(0.85f)
            )
            BLAccountButton(
                if (refreshing) "Обновление..." else "Обновить",
                onClick = onRefresh,
                compact = true,
                enabled = (type == "microsoft" || type == "elyby") && !refreshing,
                icon = Icons.Outlined.Refresh,
                modifier = Modifier.weight(1.05f)
            )
            BLAccountButton(
                "Удалить",
                onClick = onDelete,
                compact = true,
                icon = Icons.Outlined.Delete,
                modifier = Modifier.weight(0.9f)
            )
        }"""
s = s[:row_start] + new_row + s[row_end:]
s = replace_once(
    s,
    "    val shape = RoundedCornerShape(20.dp)\n    val type = account.safeAccountType",
    "    val clipboardManager = LocalClipboardManager.current\n    val shape = RoundedCornerShape(20.dp)\n    val type = account.safeAccountType",
    "capture clipboard manager in account detail card"
)

# Drop obsolete info-row/action replacements from the pre-1.0.7 account card.
skin_start = s.find("skin_row = '''")
delete_marker = s.find("# Restyle delete-confirmation buttons", skin_start)
if skin_start < 0 or delete_marker < 0:
    raise SystemExit("Obsolete AccountDetailCard replacement block not found")
s = s[:skin_start] + s[delete_marker:]

s = replace_once(
    s,
    '''    Column(
        modifier = modifier
            .fillMaxSize()
            .padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)
    ) {''',
    '''    BLAccountTheme {
    Column(
        modifier = modifier.fillMaxSize()
            .background(BLAccountColors.Background)
            .padding(start = 14.dp, end = 14.dp, top = 12.dp, bottom = 10.dp)
    ) {''',
    "Account local theme start"
)
s = replace_once(
    s,
    '''    if (accountToDelete != null) {
        DeleteAccountDialog(
            target = accountToDelete!!,
            onDismiss = { accountToDelete = null }
        )
    }
}

/** Kartu satu akun''',
    '''    if (accountToDelete != null) {
        DeleteAccountDialog(
            target = accountToDelete!!,
            onDismiss = { accountToDelete = null }
        )
    }
    }
}

/** Kartu satu akun''',
    "Account local theme end"
)
for a, b in (
    ("AmberUi.TextDim", "BLAccountColors.Secondary"),
    ("AmberUi.Text", "BLAccountColors.Primary"),
    ("AmberUi.SurfaceRaised", "BLAccountColors.Card"),
    ("AmberUi.OutlineStrong", "BLAccountColors.Border.copy(alpha = 0.34f)"),
    ("AmberUi.AccentSoft", "BLAccountColors.Primary"),
    ("AmberUi.AccentEdge", "BLAccountColors.Border.copy(alpha = 0.42f)"),
    ("AmberUi.Border", "BLAccountColors.Border.copy(alpha = 0.22f)"),
    ("AmberUi.Danger", "BLAccountColors.Secondary"),
    ("NuxColors.Amber", "BLAccountColors.Secondary"),
    (".amberGlass(", ".blAccountGlass("),
    (".background(AmberUi.AccentBrush, CircleShape)", ".background(BLAccountColors.Button, CircleShape)"),
):
    s = s.replace(a, b)
a0 = s.find("private fun acctAccent(type: String): Color = when (type) {")
a1 = s.find("\n}\n", a0)
if a0 < 0 or a1 < 0:
    raise SystemExit("Provider accent function not found")
s = s[:a0] + "private fun acctAccent(type: String): Color = BLAccountColors.Secondary" + s[a1 + 2:]

skin_row = '''            AccountInfoRow(label = "Skin", onClick = onOpenSkin) {
                Text(
                    text = if (account.safeSkinModel == "slim") "Slim" else "Klasik",
                    color = BLAccountColors.Primary,
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 15.sp
                )
                Spacer(modifier = Modifier.width(6.dp))
                Icon(
                    imageVector = Icons.Outlined.ChevronRight,
                    contentDescription = null,
                    tint = BLAccountColors.Secondary,
                    modifier = Modifier.size(18.dp)
                )
            }'''
cape_row = skin_row + '''
            AccountInfoRow(label = "Плащ", onClick = onEdit) {
                Text(
                    text = when {
                        type == "offline" && account.hasCustomCape -> "Мой · локально"
                        type == "microsoft" -> "Официальный"
                        type == "elyby" -> "Ely.by"
                        else -> "Не выбран"
                    },
                    color = BLAccountColors.Primary,
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 13.sp
                )
                Spacer(modifier = Modifier.width(6.dp))
                Icon(Icons.Outlined.ChevronRight, null, tint = BLAccountColors.Secondary, modifier = Modifier.size(18.dp))
            }'''
s = replace_once(s, skin_row, cape_row, "Add cape status row")

actions_old = '''            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                AmberPillButton(
                    text = if (refreshing) "Menyegarkan..." else "Segarkan login",
                    icon = Icons.Outlined.Refresh,
                    filled = false,
                    enabled = (type == "microsoft" || type == "elyby") && !refreshing,
                    onClick = onRefresh
                )
                AmberPillButton(
                    text = "Hapus akun",
                    icon = Icons.Outlined.Delete,
                    filled = false,
                    danger = true,
                    onClick = onDelete
                )
            }'''
actions_new = '''            val clipboardManager = LocalClipboardManager.current
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                BLAccountButton(
                    text = "UUID",
                    icon = Icons.Outlined.ContentCopy,
                    compact = true,
                    onClick = { clipboardManager.setText(AnnotatedString(account.uuid)) }
                )
                BLAccountButton(
                    text = if (refreshing) "Обновление..." else "Обновить",
                    icon = Icons.Outlined.Refresh,
                    compact = true,
                    enabled = (type == "microsoft" || type == "elyby") && !refreshing,
                    onClick = onRefresh
                )
                BLAccountButton("Удалить", onDelete, icon = Icons.Outlined.Delete, compact = true)
            }'''
s = replace_once(s, actions_old, actions_new, "Replace active account action buttons")

# Restyle delete-confirmation buttons, preserving the existing delete action.
start = s.find("                NuxButton(\n                    onClick = onDismiss,")
end = s.find("\n            }\n        }\n    }\n}", start)
if start < 0 or end < 0:
    raise SystemExit("Delete dialog button section not found")
buttons = '''                BLAccountButton("Отмена", onDismiss, modifier = Modifier.weight(1f))
                BLAccountButton(
                    "Удалить",
                    onClick = {
                        AccountManager.removeAccount(context, target)
                        Toast.makeText(context, "Профиль '" + target.username + "' удалён", Toast.LENGTH_SHORT).show()
                        onDismiss()
                    },
                    icon = Icons.Outlined.Delete,
                    primary = true,
                    modifier = Modifier.weight(1f)
                )'''
s = s[:start] + buttons + s[end:]
for a, b in (
    ("NuxColors.ErrorRed", "BLAccountColors.Secondary"),
    ("NuxColors.DarkGray", "BLAccountColors.ButtonText"),
    ("NuxColors.GrayNeutral", "BLAccountColors.Secondary"),
):
    s = s.replace(a, b)
if "BLAccountTheme {" not in s or "Мой · локально" not in s or "clipboardManager.setText" not in s:
    raise SystemExit("Accounts page validation did not pass")
write(rel, s)

# Wardrobe: Dark Glass + arbitrary image picker for local Offline capes.
rel = "ui/dialogs/NuxWardrobeDialog.kt"
s = read(rel)
s = s.replace("import com.israadev.nuxlauncher.ui.theme.amberGlass\n", "")
if "import com.israadev.nuxlauncher.ui.screens.BLAccountColors" not in s:
    s = s.replace(
        "import com.israadev.nuxlauncher.ui.components.AmberSpinner\n",
        "import com.israadev.nuxlauncher.ui.components.AmberSpinner\nimport com.israadev.nuxlauncher.ui.screens.BLAccountColors\nimport com.israadev.nuxlauncher.ui.screens.blAccountGlass\n",
        1
    )
for a, b in (
    ("AmberUi.TextDim", "BLAccountColors.Secondary"),
    ("AmberUi.Text", "BLAccountColors.Primary"),
    ("AmberUi.AccentSoft", "BLAccountColors.Primary"),
    ("AmberUi.AccentEdge", "BLAccountColors.Border.copy(alpha = 0.36f)"),
    ("AmberUi.OutlineStrong", "BLAccountColors.Border.copy(alpha = 0.30f)"),
    ("AmberUi.SurfaceRaised", "BLAccountColors.Card"),
    ("AmberUi.Border", "BLAccountColors.Border.copy(alpha = 0.24f)"),
    ("AmberUi.Danger", "BLAccountColors.Secondary"),
    ("AmberUi.AccentBrush", "SolidColor(BLAccountColors.Nested)"),
    (".amberGlass(", ".blAccountGlass("),
    ("private val CapeAccent = Color(0xFFC084FC)", "private val CapeAccent = BLAccountColors.Primary"),
    ("private val ElyByAccent = Color(0xFFB79CFF)", "private val ElyByAccent = BLAccountColors.Secondary"),
):
    s = s.replace(a, b)
s = replace_once(
    s,
    '''                statusMessage = "Memvalidasi cape..."
                SkinUtils.importCapeFromUri(context, account.id, uri).fold(''',
    '''                statusMessage = "Создаём локальный плащ из изображения..."
                SkinUtils.importCapeFromUri(context, account.id, uri).fold(''',
    "Photo cape status message"
)
s = s.replace(
    '''                statusMessage = "Cape kustom dimuat di preview — Klik Simpan untuk menerapkan"''',
    '''                statusMessage = "Фото превращено в плащ. Он сохранится только на этом устройстве."'''
)
s = replace_once(
    s,
    '''                        text = "PILIH FILE CAPE KUSTOM (.PNG)",
                        onClick = { capePickerLauncher.launch("image/png") },''',
    '''                        text = "ДОБАВИТЬ ФОТО ДЛЯ ПЛАЩА",
                        onClick = { capePickerLauncher.launch("image/*") },''',
    "Use photo/image picker for cape"
)
s = replace_once(
    s,
    '''                    Spacer(modifier = Modifier.height(14.dp))
                    AmberPageLabel("ATAU PILIH PRESET JUBAH:")''',
    '''                    Spacer(modifier = Modifier.height(8.dp))
                    Text(
                        text = "Локальный плащ: его видишь только ты. Доступен для Offline-профиля; на сервера он не загружается.",
                        color = BLAccountColors.Secondary,
                        fontSize = 11.sp,
                        lineHeight = 15.sp
                    )
                    Spacer(modifier = Modifier.height(14.dp))
                    AmberPageLabel("ИЛИ ВЫБЕРИ ГОТОВЫЙ ПЛАЩ:")''',
    "Add local-only cape note"
)
s = s.replace('title = "Wardrobe",', 'title = "Внешний вид",')
if "ДОБАВИТЬ ФОТО ДЛЯ ПЛАЩА" not in s or "image/*" not in s or ".blAccountGlass(" not in s:
    raise SystemExit("Wardrobe changes missing")
write(rel, s)

# Account-aware variations of shared page, modal and button primitives.
rel = "ui/components/AmberPage.kt"
s = read(rel)
if "LocalBLAccountDarkGlass" not in s:
    s = s.replace(
        "import com.israadev.nuxlauncher.ui.theme.amberGlass\n",
        "import com.israadev.nuxlauncher.ui.theme.amberGlass\nimport com.israadev.nuxlauncher.ui.screens.BLAccountColors\nimport com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass\nimport com.israadev.nuxlauncher.ui.screens.blAccountGlass\n",
        1
    )
    helper = '''
@Composable
private fun accountColor(normal: Color, account: Color): Color =
    if (LocalBLAccountDarkGlass.current) account else normal

@Composable
private fun accountBrush(normal: androidx.compose.ui.graphics.Brush, account: androidx.compose.ui.graphics.Brush): androidx.compose.ui.graphics.Brush =
    if (LocalBLAccountDarkGlass.current) account else normal

@Composable
private fun Modifier.accountGlass(shape: androidx.compose.ui.graphics.Shape): Modifier =
    if (LocalBLAccountDarkGlass.current) blAccountGlass(shape) else amberGlass(shape)

'''
    pos = s.find("/** Judul kecil huruf renggang")
    if pos < 0:
        raise SystemExit("AmberPage helper anchor missing")
    s = s[:pos] + helper + s[pos:]
s = s.replace(".amberGlass(", ".accountGlass(")
for a, b in (
    ("AmberUi.TextDim", "accountColor(AmberUi.TextDim, BLAccountColors.Secondary)"),
    ("AmberUi.Text", "accountColor(AmberUi.Text, BLAccountColors.Primary)"),
    ("AmberUi.SurfaceRaised", "accountColor(AmberUi.SurfaceRaised, BLAccountColors.Card)"),
    ("AmberUi.OutlineStrong", "accountColor(AmberUi.OutlineStrong, BLAccountColors.Border.copy(alpha = 0.30f))"),
    ("AmberUi.AccentSoft", "accountColor(AmberUi.AccentSoft, BLAccountColors.Primary)"),
    ("AmberUi.AccentEdge", "accountColor(AmberUi.AccentEdge, BLAccountColors.Border.copy(alpha = 0.38f))"),
    ("AmberUi.Border", "accountColor(AmberUi.Border, BLAccountColors.Border.copy(alpha = 0.24f))"),
    ("AmberUi.Danger", "accountColor(AmberUi.Danger, BLAccountColors.Secondary)"),
):
    s = s.replace(a, b)
s = s.replace("AmberUi.AccentBrush", "accountBrush(AmberUi.AccentBrush, BLAccountColors.ButtonBrush)")
s = s.replace(
    "color = accountColor(AmberUi.Text, BLAccountColors.Primary),\n            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,",
    "color = accountColor(AmberUi.Text, if (selected) BLAccountColors.ButtonText else BLAccountColors.Primary),\n            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,"
)
s = s.replace(
    "color = accountColor(AmberUi.Text, BLAccountColors.Primary),\n            fontWeight = FontWeight.SemiBold,\n            fontSize = 14.sp,",
    "color = accountColor(AmberUi.Text, if (filled) BLAccountColors.ButtonText else BLAccountColors.Primary),\n            fontWeight = FontWeight.SemiBold,\n            fontSize = 14.sp,"
)
# Tag chips follow the neutral monochrome palette in the Account section.
t0 = s.find("fun AmberTag(")
t1 = s.find("\n}\n", t0)
if t0 >= 0 and t1 > t0:
    block = s[t0:t1]
    block = block.replace("    Box(\n", "    val tagColor = accountColor(color, BLAccountColors.Primary)\n    Box(\n", 1)
    block = block.replace("color.copy(alpha = 0.16f)", "tagColor.copy(alpha = 0.16f)")
    block = block.replace("color = color,", "color = tagColor,")
    s = s[:t0] + block + s[t1:]
if "private fun Modifier.accountGlass" not in s:
    raise SystemExit("Account-aware component style helper missing")
write(rel, s)

# Account-scoped dialog card palette.
rel = "ui/components/NuxComponents.kt"
s = read(rel)
if "LocalBLAccountDarkGlass" not in s:
    s = s.replace(
        "import com.israadev.nuxlauncher.ui.theme.resp\n",
        "import com.israadev.nuxlauncher.ui.theme.resp\nimport com.israadev.nuxlauncher.ui.screens.BLAccountColors\nimport com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass\n",
        1
    )
s = s.replace(
    "    val dialogEdge = remember {",
    "    val accountDarkGlass = LocalBLAccountDarkGlass.current\n    val dialogEdge = remember(accountDarkGlass) {",
    1
)
s = replace_once(
    s,
    '''        Brush.linearGradient(
            listOf(
                Color.White.copy(alpha = 0.42f),
                Color.White.copy(alpha = 0.08f),
                Color.White.copy(alpha = 0.22f)
            )
        )''',
    '''        Brush.linearGradient(
            if (accountDarkGlass) {
                listOf(
                    BLAccountColors.Border.copy(alpha = 0.38f),
                    BLAccountColors.Border.copy(alpha = 0.08f),
                    BLAccountColors.Border.copy(alpha = 0.22f)
                )
            } else {
                listOf(
                    Color.White.copy(alpha = 0.42f),
                    Color.White.copy(alpha = 0.08f),
                    Color.White.copy(alpha = 0.22f)
                )
            }
        )''',
    "Account-scoped delete dialog edge"
)
s = s.replace("backgroundColor = NuxColors.Panel,", "backgroundColor = if (accountDarkGlass) BLAccountColors.Card else NuxColors.Panel,")
write(rel, s)

# Convert any regular photo to a 128x64 HD cape PNG. Existing valid cape textures are preserved.
rel = "core/skin/SkinUtils.kt"
s = read(rel)
photo_helper = r'''
    /**
     * Turns an ordinary image into the 20x32 HD back/front panels of a Minecraft cape.
     * The texture is local; it is later served only by the app's loopback Yggdrasil session.
     */
    private fun photoToCapeTexture(photo: Bitmap): Bitmap {
        val panel = Bitmap.createBitmap(20, 32, Bitmap.Config.ARGB_8888)
        val cropRatio = 20f / 32f
        val ratio = photo.width.toFloat() / photo.height.toFloat()
        val src = if (ratio > cropRatio) {
            val w = (photo.height * cropRatio).toInt().coerceAtLeast(1)
            val left = ((photo.width - w) / 2).coerceAtLeast(0)
            Rect(left, 0, (left + w).coerceAtMost(photo.width), photo.height)
        } else {
            val h = (photo.width / cropRatio).toInt().coerceAtLeast(1)
            val top = ((photo.height - h) / 2).coerceAtLeast(0)
            Rect(0, top, photo.width, (top + h).coerceAtMost(photo.height))
        }
        val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
        Canvas(panel).drawBitmap(photo, src, Rect(0, 0, 20, 32), paint)

        val texture = Bitmap.createBitmap(128, 64, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(texture)
        canvas.drawBitmap(panel, null, Rect(2, 2, 22, 34), paint)
        canvas.drawBitmap(panel, null, Rect(24, 2, 44, 34), paint)
        canvas.drawBitmap(panel, Rect(0, 0, 2, 32), Rect(0, 2, 2, 34), paint)
        canvas.drawBitmap(panel, Rect(18, 0, 20, 32), Rect(22, 2, 24, 34), paint)
        canvas.drawBitmap(panel, Rect(0, 0, 20, 2), Rect(2, 0, 22, 2), paint)
        canvas.drawBitmap(panel, Rect(0, 30, 20, 32), Rect(2, 34, 22, 36), paint)
        canvas.drawBitmap(panel, Rect(0, 0, 2, 32), Rect(42, 2, 44, 34), paint)
        canvas.drawBitmap(panel, Rect(18, 0, 20, 32), Rect(44, 2, 46, 34), paint)
        panel.recycle()
        return texture
    }

'''
s = replace_once(
    s,
    "    suspend fun importCapeFromUri(context: Context, accountId: String, uri: Uri): Result<File> = withContext(Dispatchers.IO) {",
    photo_helper + "    suspend fun importCapeFromUri(context: Context, accountId: String, uri: Uri): Result<File> = withContext(Dispatchers.IO) {",
    "Insert local image-to-cape converter"
)
a = s.find("    suspend fun importCapeFromUri(")
b = s.find("\n    fun createPresetCape(", a)
if a < 0 or b < 0:
    raise SystemExit("Cape import method range not found")
new_import = r'''    suspend fun importCapeFromUri(context: Context, accountId: String, uri: Uri): Result<File> = withContext(Dispatchers.IO) {
        runCatching {
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
                ?: throw Exception("Не удалось прочитать изображение.")
            if (bounds.outWidth <= 0 || bounds.outHeight <= 0) {
                throw Exception("Файл не является поддерживаемым изображением.")
            }
            val opts = BitmapFactory.Options().apply {
                inSampleSize = 1
                while (bounds.outWidth / inSampleSize > 2048 || bounds.outHeight / inSampleSize > 2048) inSampleSize *= 2
                inPreferredConfig = Bitmap.Config.ARGB_8888
            }
            val decoded = context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, opts) }
                ?: throw Exception("Не удалось декодировать изображение.")
            val validCapeTexture = (decoded.width == 64 && decoded.height == 32) ||
                (decoded.width == 128 && decoded.height == 64)
            val output = if (validCapeTexture) decoded else photoToCapeTexture(decoded)
            val target = getCapeFileForAccount(context, accountId)
            val temp = File(getCapesDir(context), accountId + "_cape.png.tmp")
            try {
                if (temp.exists()) temp.delete()
                FileOutputStream(temp).use { stream ->
                    if (!output.compress(Bitmap.CompressFormat.PNG, 100, stream)) {
                        throw Exception("Не удалось сохранить текстуру плаща.")
                    }
                    stream.fd.sync()
                }
                if (!validateCapeFile(temp)) throw Exception("Не удалось создать корректную текстуру Minecraft.")
                if (target.exists() && !target.delete()) throw Exception("Не удалось заменить предыдущий плащ.")
                if (!temp.renameTo(target)) {
                    temp.copyTo(target, overwrite = true)
                    temp.delete()
                }
                target
            } finally {
                if (temp.exists()) temp.delete()
                if (output !== decoded) output.recycle()
                if (!decoded.isRecycled) decoded.recycle()
            }
        }
    }
'''
s = s[:a] + new_import + s[b:]
if "photoToCapeTexture(decoded)" not in s:
    raise SystemExit("Photo cape conversion verification missing")
write(rel, s)

# Verify the pre-existing in-game injection remains enabled only for Offline accounts.
game = read("core/launch/GameLauncher.kt")
for token in (
    'val isOffline = account.safeAccountType == "offline"',
    'val capeFile = account.getCapeFile()',
    'capeFile = capeFile',
    'OfflineYggdrasilServer(0)',
    'authlibUrl = "http://127.0.0.1:$port"',
):
    if token not in game:
        raise SystemExit("Existing Offline cape-to-game bridge missing: " + token)
offline = read("core/account/offline/OfflineYggdrasilServer.kt")
if "capeBytes = capeBytes" not in offline or "capeHash = capeHash" not in offline:
    raise SystemExit("Offline cape texture response missing")

# Version 1.0.38.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000037\s*$", r"\g<1>1000038", gradle)
if count != 1:
    raise SystemExit("Expected exactly one Gradle versionCode 1000037")
lines = gradle.splitlines()
idx = next((i for i, line in enumerate(lines) if 'versionName = System.getenv("AMBER_VERSION_NAME")' in line), -1)
if idx < 0 or idx + 1 >= len(lines) or not lines[idx + 1].strip().startswith("?:"):
    raise SystemExit("Gradle versionName fallback not found")
indent = lines[idx + 1][:len(lines[idx + 1]) - len(lines[idx + 1].lstrip())]
lines[idx + 1] = indent + '?: "1.0.38"'
gradle_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
version_file.write_text("1.0.38\n", encoding="utf-8")

# Static checks.
account = read("ui/screens/AccountsScreen.kt")
wardrobe = read("ui/dialogs/NuxWardrobeDialog.kt")
page = read("ui/components/AmberPage.kt")
for token in ("BLAccountTheme", "BLAccountButton", "BLAccountColors", "Мой · локально", "clipboardManager.setText"):
    if token not in account: raise SystemExit("Accounts check failed: " + token)
for token in ("image/*", "ДОБАВИТЬ ФОТО ДЛЯ ПЛАЩА", "Локальный плащ"):
    if token not in wardrobe: raise SystemExit("Wardrobe check failed: " + token)
for token in ("LocalBLAccountDarkGlass", "accountColor", "accountGlass"):
    if token not in page: raise SystemExit("Account dialogs check failed: " + token)
print("BL-Client 1.0.38 account patch validated: Dark Glass 5, Baloo 2, local photo-to-HD-cape conversion and Offline-only in-game injection.")
