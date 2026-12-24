#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.19: real Minecraft + HUD stretch, in-game stretch editor, hamburger menu icon."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.19 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, content: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(label + ": expected one source anchor, found " + str(count))
    return source.replace(old, new, 1)

# A. Stretch the actual native Minecraft frame, not just its internal resolution.
# The rendering buffer is deliberately the inverse of the requested display stretch:
# a 125% horizontal stretch uses a narrower virtual buffer, which Android scales across
# the full-size SurfaceView/TextureView. Minecraft draws its world AND its HUD into that
# same buffer, so the complete HUD, crosshair, hotbar, menus and world are stretched together.
game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
method = r'''    private fun getScaledDisplayDimensions(): Pair<Int, Int> {
        val settings = SettingsManager.settings.value
        val (rawWidth, rawHeight) = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val bounds = windowManager.currentWindowMetrics.bounds
            Pair(bounds.width(), bounds.height())
        } else {
            val metrics = android.util.DisplayMetrics()
            @Suppress("DEPRECATION")
            windowManager.defaultDisplay.getRealMetrics(metrics)
            Pair(metrics.widthPixels, metrics.heightPixels)
        }

        // GameActivity is landscape. Keep the requested game buffer landscape as well.
        val screenWidth = maxOf(rawWidth, rawHeight).coerceAtLeast(320)
        val screenHeight = minOf(rawWidth, rawHeight).coerceAtLeast(240)

        // Apply the usual game resolution first. Stretch must also work with Custom resolution,
        // so do not return early from this branch.
        val baseSize = if (settings.customResolution) {
            CustomResolution.gameSize(settings, screenWidth, screenHeight)
        } else {
            val resolutionScale = (settings.resolutionRatio / 100f).coerceIn(0.35f, 1.5f)
            Pair(
                (screenWidth * resolutionScale).roundToInt(),
                (screenHeight * resolutionScale).roundToInt()
            )
        }

        val stretch = stretchOverride ?: BLStretchPrefs.load(this)
        if (!stretch.enabled) return baseSize

        val horizontalPercent = stretch.widthPercent.coerceIn(50f, 150f)
        val verticalPercent = if (stretch.mode == "proportional") {
            horizontalPercent
        } else {
            stretch.heightPercent.coerceIn(50f, 150f)
        }

        // Important: inverse percentages. A 125% display stretch needs a 80% virtual
        // buffer width; otherwise the result is compressed instead of stretched.
        val virtualWidth = (baseSize.first * 100f / horizontalPercent)
            .roundToInt()
            .coerceIn(320, screenWidth * 2)
        val virtualHeight = (baseSize.second * 100f / verticalPercent)
            .roundToInt()
            .coerceIn(240, screenHeight * 2)

        return Pair(virtualWidth, virtualHeight)
    }'''
game, count = re.subn(
    r'(?m)^    private fun getScaledDisplayDimensions\(\): Pair<Int, Int> \{[\s\S]*?^    \}',
    method,
    game,
    count=1
)
if count != 1:
    raise SystemExit("Could not replace the real native Minecraft surface sizing method.")
if "stretchOverride ?: BLStretchPrefs.load(this)" not in game:
    raise SystemExit("Live Stretch override is no longer connected to GameActivity.")
if "surfaceHolderRef?.setFixedSize(targetW, targetH)" not in game:
    raise SystemExit("The game SurfaceView is not receiving updated buffer dimensions.")
if "gameTextureView?.surfaceTexture?.setDefaultBufferSize(targetW, targetH)" not in game:
    raise SystemExit("The game TextureView is not receiving updated buffer dimensions.")
if "BLStretchPrefs.ACTION_STRETCH_CHANGED" not in game or "pushResolutionToSurface(\"Растяг\")" not in game:
    raise SystemExit("Changing Stretch while Minecraft is open will not update the rendered frame.")
write(game_rel, game)

# B. Add an editor to the in-game menu. Saving here uses BLStretchPrefs, which broadcasts
# to GameActivity and reapplies the SurfaceView/TextureView buffer immediately.
menu_rel = JAVA + "/ui/dialogs/GameMenuSheet.kt"
menu = read(menu_rel)
if "import com.israadev.nuxlauncher.core.settings.BLStretchConfig" not in menu:
    menu = once(
        menu,
        "import com.israadev.nuxlauncher.core.models.LauncherSettings\n",
        "import com.israadev.nuxlauncher.core.models.LauncherSettings\nimport com.israadev.nuxlauncher.core.settings.BLStretchConfig\n",
        "import the shared Stretch model into the game menu"
    )

param_anchor = "    leftPanel: (@Composable BoxScope.() -> Unit)? = null\n)"
param_replacement = """    leftPanel: (@Composable BoxScope.() -> Unit)? = null,
    stretchConfig: BLStretchConfig = BLStretchConfig(),
    onStretchConfigChange: (BLStretchConfig) -> Unit = {}
)"""
menu = once(menu, param_anchor, param_replacement, "add Stretch parameters to GameMenuSheet")

stretch_menu_block = '''                                MenuSubheader("Растяг Minecraft + HUD")
                                MenuGroup {
                                    MenuToggleRow(
                                        title = "Включить растяг",
                                        subtitle = "Растягивает игровой кадр целиком, вместе с HUD Minecraft.",
                                        checked = stretchConfig.enabled,
                                        onChange = { enabled ->
                                            onStretchConfigChange(stretchConfig.copy(enabled = enabled))
                                        }
                                    )
                                    MenuDivider()
                                    MenuSegmented(
                                        options = listOf("Свободный", "Связать оси"),
                                        selected = if (stretchConfig.mode == "proportional") 1 else 0,
                                        onSelect = { index ->
                                            val nextMode = if (index == 1) "proportional" else "free"
                                            val next = if (nextMode == "proportional") {
                                                stretchConfig.copy(
                                                    mode = nextMode,
                                                    heightPercent = stretchConfig.widthPercent
                                                )
                                            } else {
                                                stretchConfig.copy(mode = nextMode)
                                            }
                                            onStretchConfigChange(next)
                                        }
                                    )
                                    MenuDivider()
                                    MenuSliderRow(
                                        label = "Ширина растяжения",
                                        value = stretchConfig.widthPercent.toInt(),
                                        min = 50,
                                        max = 150,
                                        step = 5,
                                        onCommit = { value ->
                                            val nextWidth = value.toFloat()
                                            val next = if (stretchConfig.mode == "proportional") {
                                                stretchConfig.copy(
                                                    widthPercent = nextWidth,
                                                    heightPercent = nextWidth
                                                )
                                            } else {
                                                stretchConfig.copy(widthPercent = nextWidth)
                                            }
                                            onStretchConfigChange(next)
                                        }
                                    )
                                    if (stretchConfig.mode == "free") {
                                        MenuDivider()
                                        MenuSliderRow(
                                            label = "Высота растяжения",
                                            value = stretchConfig.heightPercent.toInt(),
                                            min = 50,
                                            max = 150,
                                            step = 5,
                                            onCommit = { value ->
                                                onStretchConfigChange(
                                                    stretchConfig.copy(heightPercent = value.toFloat())
                                                )
                                            }
                                        )
                                    }
                                }
                                MenuHint(
                                    text = if (stretchConfig.mode == "proportional") {
                                        "Связанные оси сохраняют пропорции. Для независимого растяжения выберите «Свободный» режим."
                                    } else {
                                        "Ширина и высота настраиваются отдельно. Изменения применяются сразу, без перезапуска."
                                    },
                                    modifier = Modifier.padding(start = 6.dp, top = 6.dp, end = 6.dp)
                                )
                                SectionGap()
'''
display_anchor = '                                MenuSubheader("Di layar")'
if display_anchor not in menu:
    display_anchor = '                                MenuSubheader("Di layar")'
# The pinned GameMenuSheet uses Indonesian text for the display-page subheading.
menu = once(
    menu,
    display_anchor,
    stretch_menu_block.replace("MenuSubheader(\"Растяг Minecraft + HUD\")", "MenuSubheader(\"Stretch Minecraft + HUD\")")
        + display_anchor,
    "add live Stretch controls to the in-game Display menu"
)
write(menu_rel, menu)

# C. Keep live values in Compose and persist every committed in-game menu change.
game = read(game_rel)
game_screen_start = game.find("@Composable\nfun GameScreen(")
game_screen_end = game.find("\n@Composable", game_screen_start + 20)
if game_screen_start < 0:
    raise SystemExit("Could not locate GameScreen for its live Stretch state.")
if game_screen_end < 0:
    game_screen_end = len(game)
game_screen = game[game_screen_start:game_screen_end]
context_anchor = "    val context = LocalContext.current\n"
if "var stretchConfig by remember(context)" not in game_screen:
    game_screen = once(
        game_screen,
        context_anchor,
        context_anchor + "    var stretchConfig by remember(context) { mutableStateOf(BLStretchPrefs.load(context)) }\n",
        "add live Stretch UI state"
    )
game = game[:game_screen_start] + game_screen + game[game_screen_end:]

menu_call_anchor = "            leftPanel = if (launcherSettings.streamerMode) streamerSidePanel else null\n"
menu_call_new = """            leftPanel = if (launcherSettings.streamerMode) streamerSidePanel else null,
            stretchConfig = stretchConfig,
            onStretchConfigChange = { next ->
                stretchConfig = next
                BLStretchPrefs.save(context, next)
            }
"""
game = once(game, menu_call_anchor, menu_call_new, "connect game menu Stretch sliders to shared preferences")
write(game_rel, game)

# D. Improve the launcher Stretch page and add a visual preview of the same horizontal/vertical
# transform that the actual game surface now uses.
stretch_rel = JAVA + "/ui/screens/BLStretchSettingsScreen.kt"
stretch = read(stretch_rel)
if "import androidx.compose.ui.graphics.graphicsLayer" not in stretch:
    stretch = stretch.replace(
        "import androidx.compose.ui.graphics.Color\n",
        "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.graphicsLayer\n",
        1
    )
stretch = stretch.replace(
    "Text(\"Встроенная функция клиента — работает на Vanilla без модов.\", color = Color.White.copy(alpha = 0.66f), fontSize = 12.sp)",
    "Text(\"Растягивает весь кадр Minecraft вместе с HUD.\", color = Color.White.copy(alpha = 0.66f), fontSize = 12.sp)"
)
stretch = stretch.replace(
    "Text(\"Изменяет размер игрового буфера при запуске Minecraft.\", color = Color.White.copy(alpha = 0.62f), fontSize = 11.sp)",
    "Text(\"Меняет виртуальную ширину и высоту кадра; мир и все элементы HUD растягиваются вместе.\", color = Color.White.copy(alpha = 0.62f), fontSize = 11.sp)"
)
stretch = stretch.replace(
    "Text(\"Применяется автоматически при следующем запуске игры. Fabric, Forge и NeoForge не требуются.\", color = Color.White.copy(alpha = 0.60f), fontSize = 11.sp)",
    "Text(\"При открытой игре изменения применяются сразу, без перезапуска.\", color = Color.White.copy(alpha = 0.60f), fontSize = 11.sp)"
)
stretch = stretch.replace(
    'Text(\"Ширина: \" + cfg.widthPercent.toInt() + \"%\", color = Color.White, fontWeight = FontWeight.SemiBold)',
    'Text(\"Ширина растяжения: \" + cfg.widthPercent.toInt() + \"%\", color = Color.White, fontWeight = FontWeight.SemiBold)'
)
stretch = stretch.replace(
    'Text(\"Высота: \" + cfg.heightPercent.toInt() + \"%\", color = Color.White, fontWeight = FontWeight.SemiBold)',
    'Text(\"Высота растяжения: \" + cfg.heightPercent.toInt() + \"%\", color = Color.White, fontWeight = FontWeight.SemiBold)'
)

preview_anchor = '        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {'
preview_block = '''        Column(
            Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Text("Предпросмотр игрового HUD", color = Color.White, fontWeight = FontWeight.SemiBold)
            Box(
                Modifier.fillMaxWidth().height(116.dp).clip(RoundedCornerShape(12.dp))
                    .background(Color(0xFF080C12)),
                contentAlignment = Alignment.Center
            ) {
                Column(
                    Modifier.width(164.dp).height(88.dp)
                        .graphicsLayer(
                            scaleX = cfg.widthPercent / 100f,
                            scaleY = cfg.heightPercent / 100f
                        )
                        .clip(RoundedCornerShape(7.dp))
                        .background(Color(0xFF25313B))
                        .padding(7.dp),
                    verticalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Text("♥ ♥ ♥", color = Color(0xFFFF7777), fontSize = 9.sp)
                        Text("HUD", color = Color.White, fontSize = 8.sp, fontWeight = FontWeight.Bold)
                    }
                    Box(Modifier.fillMaxWidth().weight(1f).padding(vertical = 5.dp).background(Color(0xFF344A42), RoundedCornerShape(3.dp)))
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Center) {
                        repeat(9) {
                            Box(
                                Modifier.padding(horizontal = 1.dp).size(12.dp)
                                    .border(1.dp, Color.White.copy(alpha = 0.65f), RoundedCornerShape(2.dp))
                                    .background(Color.White.copy(alpha = 0.10f))
                            )
                        }
                    }
                }
            }
            Text(
                "Предпросмотр показывает, как меняются пропорции кадра и HUD.",
                color = Color.White.copy(alpha = 0.58f),
                fontSize = 10.sp
            )
        }

'''
if "Предпросмотр игрового HUD" not in stretch:
    # Insert directly after the header row, before the enable panel.
    header_end = stretch.find("\n        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp),", stretch.find("fun BLStretchSettingsScreen"))
    if header_end < 0:
        raise SystemExit("Could not locate the first Stretch settings card for its preview.")
    stretch = stretch[:header_end] + "\n" + preview_block + stretch[header_end:]
write(stretch_rel, stretch)

# E. Replace the old floating BL logo with a real hamburger menu icon. Its click still
# opens the existing native GameMenuSheet; no duplicate menu is introduced.
button_rel = JAVA + "/BLClientMenuButton.kt"
button = r'''package com.israadev.nuxlauncher

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Menu
import androidx.compose.material3.Icon
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

@Composable
fun BLClientMenuButton(
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier = modifier
            .size(42.dp)
            .clip(shape)
            .background(Color(0xD90C1016))
            .border(1.dp, Color.White.copy(alpha = 0.30f), shape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        Icon(
            imageVector = Icons.Outlined.Menu,
            contentDescription = "Открыть меню",
            tint = Color.White,
            modifier = Modifier.size(22.dp)
        )
    }
}
'''
write(button_rel, button)
if "BLClientMenuButton(" not in game or "onClick = { showInGameSettingsDialog = true }" not in game:
    raise SystemExit("The new hamburger icon no longer opens the actual in-game menu.")

# F. Keep the menu and HUD Stretch controls bilingual.
def merge_dictionary(path: Path, entries: list[tuple[str, str]]) -> None:
    if not path.is_file():
        raise SystemExit("Translation dictionary missing: " + str(path))
    lines = path.read_text(encoding="utf-8").splitlines()
    for key, value in entries:
        replacement = key + "\t" + value
        matches = [i for i, line in enumerate(lines) if line.partition("\t")[0] == key]
        if matches:
            lines[matches[0]] = replacement
            for i in reversed(matches[1:]):
                lines.pop(i)
        else:
            lines.append(replacement)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

en_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_en_ui.tsv"
ru_source = ROOT / "BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv"
translations = [
    ("Растяг Minecraft + HUD", "Minecraft stretch + HUD", "Растяг Minecraft + HUD"),
    ("Включить растяг", "Enable stretch", "Включить растяг"),
    ("Растягивает игровой кадр целиком, вместе с HUD Minecraft.", "Stretches the whole game frame, including the Minecraft HUD.", "Растягивает весь игровой кадр вместе с HUD Minecraft."),
    ("Ширина растяжения", "Horizontal stretch", "Ширина растяжения"),
    ("Высота растяжения", "Vertical stretch", "Высота растяжения"),
    ("Свободный", "Free", "Свободный"),
    ("Связать оси", "Link axes", "Связать оси"),
    ("Связанные оси сохраняют пропорции. Для независимого растяжения выберите «Свободный» режим.", "Linked axes preserve proportions. Choose Free for independent stretching.", "Связанные оси сохраняют пропорции. Для независимого растяжения выберите «Свободный» режим."),
    ("Ширина и высота настраиваются отдельно. Изменения применяются сразу, без перезапуска.", "Width and height are adjusted independently. Changes apply immediately without restarting.", "Ширина и высота настраиваются отдельно. Изменения применяются сразу, без перезапуска."),
    ("Предпросмотр игрового HUD", "Game HUD preview", "Предпросмотр игрового HUD"),
    ("Предпросмотр показывает, как меняются пропорции кадра и HUD.", "Preview shows how the game frame and HUD proportions change.", "Предпросмотр показывает, как меняются пропорции кадра и HUD."),
    ("Растягивает весь кадр Minecraft вместе с HUD.", "Stretches the full Minecraft frame together with its HUD.", "Растягивает весь кадр Minecraft вместе с HUD."),
    ("Меняет виртуальную ширину и высоту кадра; мир и все элементы HUD растягиваются вместе.", "Changes the virtual frame width and height; the world and all HUD elements stretch together.", "Меняет виртуальную ширину и высоту кадра; мир и все элементы HUD растягиваются вместе."),
    ("При открытой игре изменения применяются сразу, без перезапуска.", "Changes apply immediately while the game is open, without restarting.", "При открытой игре изменения применяются сразу, без перезапуска."),
    ("Открыть меню", "Open menu", "Открыть меню")
]
merge_dictionary(en_source, [(ru, en) for ru, en, _ in translations])
merge_dictionary(ru_source, [(en, ru) for ru, en, _ in translations])
for source, target in [
    (en_source, APP / "src/main/assets/bl_en_ui.tsv"),
    (ru_source, APP / "src/main/assets/lang/ru/bl-client.tsv")
]:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

# G. Final integration checks: one surface fills the screen, both native rendering paths
# receive the inverse virtual size, the game menu edits the shared profile, and the BL logo
# is no longer used as the menu button.
game_menu = read(menu_rel)
screen = read(stretch_rel)
button = read(button_rel)
if "100f / horizontalPercent" not in game or "100f / verticalPercent" not in game:
    raise SystemExit("Stretch still scales the buffer in the wrong direction.")
if 'modifier = Modifier.fillMaxSize()' not in game or "SurfaceView(ctx)" not in game or "TextureView(ctx)" not in game:
    raise SystemExit("Minecraft native surface no longer occupies the full display.")
if 'MenuSubheader("Stretch Minecraft + HUD")' not in game_menu:
    raise SystemExit("In-game Display menu does not expose Stretch controls.")
if "onStretchConfigChange(stretchConfig.copy(enabled = enabled))" not in game_menu:
    raise SystemExit("In-game Stretch enable switch is not connected.")
if "BLStretchPrefs.save(context, next)" not in game:
    raise SystemExit("In-game Stretch edits do not persist and broadcast.")
if "graphicsLayer(" not in screen or "Предпросмотр игрового HUD" not in screen:
    raise SystemExit("Stretch preview is missing.")
if "Icons.Outlined.Menu" not in button or 'contentDescription = "Открыть меню"' not in button:
    raise SystemExit("The floating BL logo was not replaced by a menu icon.")
if "painterResource(com.israadev.nuxlauncher.R.drawable.bl_client_icon)" in button:
    raise SystemExit("The old BL logo is still shown as the menu button.")
print("BOUNTY CLIENT 1.0.19: correct inverse Stretch buffer, full Minecraft + HUD scaling, live in-game Stretch editor, preview, hamburger-only menu button, RU/EN copy.")
