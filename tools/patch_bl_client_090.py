#!/usr/bin/env python3
"""BOUNTY CLIENT 0.9.0 source patches.

The CI checkout is clean on every run. Every patch is anchor-checked so upstream
changes stop the build instead of silently producing a partly patched APK.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party" / "AmberLauncher" / "app"


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def replace_all(source: str, old: str, new: str, label: str) -> str:
    if old not in source:
        if new in source:
            return source
        raise SystemExit(f"{label}: anchor not found")
    return source.replace(old, new)


def read(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Missing source file: {path}")
    return path.read_text(encoding="utf-8")


def write(path: Path, source: str) -> None:
    path.write_text(source, encoding="utf-8")


# --------------------------------------------------------------------------------------
# 1) Default controls: touch buttons, not a joystick.
#    Keep the 0.8.9 layout as a migration signature so existing untouched defaults are
#    upgraded, while a player's customized layout is preserved.
# --------------------------------------------------------------------------------------
controls = APP / "src/main/java/com/israadev/nuxlauncher/core/controls/ControlLayoutManager.kt"
s = read(controls)
s = replace_once(
    s,
    "    fun getDefaultButtons(): List<CustomControlButton> {",
    "    private fun getDefaultButtons089(): List<CustomControlButton> {",
    "preserve 0.8.9 default layout"
)
old_default_helper = """    private fun previousDefaultButtons(): List<CustomControlButton> =
        getDefaultButtons()
            .filter { it.id != "key_shift_menu" }
            .map { it.copy(showMode = ControlShowMode.ALWAYS) }"""
new_default_helper = """    private fun previousDefaultButtons(): List<CustomControlButton> =
        getDefaultButtons089()
            .filter { it.id != "key_shift_menu" }
            .map { it.copy(showMode = ControlShowMode.ALWAYS) }"""
s = replace_once(s, old_default_helper, new_default_helper, "0.8.9 migration helper")

new_default = r'''    /**
     * BOUNTY CLIENT default layout: direct movement buttons on first launch.
     * The analog joystick remains available from the control editor toolbar.
     */
    fun getDefaultButtons(): List<CustomControlButton> {
        return listOf(
            CustomControlButton(
                id = "sys_fps", name = "FPS",
                xPercent = 7f, yPercent = 8f, widthDp = 84, heightDp = 26,
                opacity = 0.92f, cornerRadiusDp = 13,
                isSystem = true, systemAction = "FPS"
            ),
            CustomControlButton(
                id = "key_esc", name = "ESC", icon = "pause",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_ESCAPE,
                xPercent = 40f, yPercent = 8f, widthDp = 38, heightDp = 34,
                opacity = 0.92f, cornerRadiusDp = 12
            ),
            CustomControlButton(
                id = "key_t", name = "CHAT", icon = "chat",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_T,
                xPercent = 46f, yPercent = 8f, widthDp = 42, heightDp = 34,
                opacity = 0.92f, cornerRadiusDp = 12,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "key_inv", name = "INV", icon = "inventory",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_E,
                xPercent = 52f, yPercent = 8f, widthDp = 42, heightDp = 34,
                opacity = 0.92f, cornerRadiusDp = 12
            ),
            CustomControlButton(
                id = "key_f5", name = "F5",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_F5,
                xPercent = 58f, yPercent = 8f, widthDp = 38, heightDp = 34,
                opacity = 0.92f, cornerRadiusDp = 12,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "sys_keyboard", name = "KEYBOARD",
                xPercent = 87f, yPercent = 8f, widthDp = 32, heightDp = 32,
                opacity = 0.92f, cornerRadiusDp = 16,
                isSystem = true, systemAction = "KEYBOARD"
            ),
            CustomControlButton(
                id = "sys_hide_gui", name = "HIDE GUI",
                xPercent = 92f, yPercent = 8f, widthDp = 32, heightDp = 32,
                opacity = 0.92f, cornerRadiusDp = 16,
                isSystem = true, systemAction = "HIDE_GUI"
            ),
            CustomControlButton(
                id = "sys_close", name = "MENU",
                xPercent = 97f, yPercent = 8f, widthDp = 32, heightDp = 32,
                opacity = 0.92f, cornerRadiusDp = 16,
                isSystem = true, systemAction = "MENU"
            ),

            // Left thumb: four independent movement buttons, no joystick by default.
            CustomControlButton(
                id = "key_w", name = "W",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_W,
                xPercent = 14f, yPercent = 66f, widthDp = 50, heightDp = 50,
                opacity = 0.90f, cornerRadiusDp = 14,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "key_a", name = "A",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_A,
                xPercent = 8f, yPercent = 77f, widthDp = 50, heightDp = 50,
                opacity = 0.90f, cornerRadiusDp = 14,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "key_s", name = "S",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_S,
                xPercent = 14f, yPercent = 88f, widthDp = 50, heightDp = 50,
                opacity = 0.90f, cornerRadiusDp = 14,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "key_d", name = "D",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_D,
                xPercent = 20f, yPercent = 77f, widthDp = 50, heightDp = 50,
                opacity = 0.90f, cornerRadiusDp = 14,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "key_sprint", name = "SPRINT",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_LEFT_CONTROL, isToggle = true,
                xPercent = 27f, yPercent = 66f, widthDp = 52, heightDp = 42,
                opacity = 0.90f, cornerRadiusDp = 13,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "key_sneak", name = "SNEAK", icon = "sneak",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_LEFT_SHIFT, isToggle = true,
                xPercent = 27f, yPercent = 84f, widthDp = 52, heightDp = 52,
                opacity = 0.90f, cornerRadiusDp = 16,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "key_shift_menu", name = "SHIFT",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_LEFT_SHIFT, isToggle = true,
                xPercent = 12f, yPercent = 84f, widthDp = 56, heightDp = 42,
                opacity = 0.90f, cornerRadiusDp = 13,
                showMode = ControlShowMode.MENU
            ),

            // Right thumb: attack / use / jump, plus the vertical hotbar scroller.
            CustomControlButton(
                id = "mouse_attack", name = "ATTACK", icon = "attack",
                isMouseButton = true, mouseButton = LwjglGlfwKeycode.GLFW_MOUSE_BUTTON_LEFT,
                xPercent = 83f, yPercent = 65f, widthDp = 72, heightDp = 72,
                opacity = 0.92f, cornerRadiusDp = 36,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "mouse_use", name = "USE", icon = "use",
                isMouseButton = true, mouseButton = LwjglGlfwKeycode.GLFW_MOUSE_BUTTON_RIGHT,
                xPercent = 74f, yPercent = 84f, widthDp = 60, heightDp = 60,
                opacity = 0.92f, cornerRadiusDp = 30,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "key_jump", name = "JUMP", icon = "jump",
                keyCode = LwjglGlfwKeycode.GLFW_KEY_SPACE,
                xPercent = 93f, yPercent = 84f, widthDp = 68, heightDp = 68,
                opacity = 0.92f, cornerRadiusDp = 34,
                showMode = ControlShowMode.GAME
            ),
            CustomControlButton(
                id = "widget_scroll", name = "HOTBAR", isScroll = true,
                xPercent = 97f, yPercent = 38f, widthDp = 40, heightDp = 92,
                opacity = 0.90f, cornerRadiusDp = 14,
                showMode = ControlShowMode.GAME
            )
        )
    }

'''
migration_anchor = "    /** Layout yang tersimpan masih persis salah satu bawaan versi lama (belum pernah diubah pengguna). */"
if "private fun getDefaultButtons089(): List<CustomControlButton>" not in s:
    raise SystemExit("preserved 0.8.9 default controls method is missing")
if "id = \"key_sprint\"" not in s:
    s = replace_once(s, migration_anchor, new_default + migration_anchor, "insert BOUNTY controls default")
s = replace_once(
    s,
    """    private fun isUntouchedDefault(list: List<CustomControlButton>): Boolean =
        list == legacyDefaultButtons() || list == previousDefaultButtons()""",
    """    private fun isUntouchedDefault(list: List<CustomControlButton>): Boolean =
        list == getDefaultButtons089() || list == legacyDefaultButtons() || list == previousDefaultButtons()""",
    "upgrade untouched 0.8.9 control layouts"
)
if "fun getDefaultButtons(): List<CustomControlButton>" not in s or "private fun getDefaultButtons089()" not in s:
    raise SystemExit("control layout migration verification failed")
default_start = s.index("    fun getDefaultButtons(): List<CustomControlButton>")
default_end = s.index("    /** Layout yang tersimpan masih persis", default_start)
default_region = s[default_start:default_end]
for required in ('id = "key_w"', 'id = "key_a"', 'id = "key_s"', 'id = "key_d"'):
    if required not in default_region:
        raise SystemExit("new default D-pad controls are incomplete")
if 'id = "joy_move"' in default_region:
    raise SystemExit("joystick must not be in the first-launch default layout")
write(controls, s)


# --------------------------------------------------------------------------------------
# 2) Control editor: resize a selected control by dragging its bottom-right handle.
# --------------------------------------------------------------------------------------
editor = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
s = read(editor)
if "import com.israadev.nuxlauncher.core.controls.ControlLimits" not in s:
    s = replace_once(
        s,
        "import com.israadev.nuxlauncher.core.controls.ControlLayoutManager",
        "import com.israadev.nuxlauncher.core.controls.ControlLayoutManager\nimport com.israadev.nuxlauncher.core.controls.ControlLimits",
        "import control size limits"
    )
if "import kotlin.math.roundToInt" not in s:
    s = replace_once(s, "import java.util.UUID", "import java.util.UUID\nimport kotlin.math.roundToInt", "import roundToInt")
resize_anchor = """                                buttonsList = buttonsList.map {
                                    if (it.id == btn.id) it.copy(xPercent = newXPercent, yPercent = newYPercent) else it
                                }
                            }
                        }
                    }
            )"""
resize_replacement = """                                buttonsList = buttonsList.map {
                                    if (it.id == btn.id) it.copy(xPercent = newXPercent, yPercent = newYPercent) else it
                                }
                            }
                        }
                    }
            ) {
                if (isSelected) {
                    Box(
                        modifier = Modifier
                            .align(Alignment.BottomEnd)
                            .size(18.dp)
                            .background(Color.White, RoundedCornerShape(6.dp))
                            .pointerInput(btn.id) {
                                detectDragGestures { change, dragAmount ->
                                    change.consume()
                                    val dx = (dragAmount.x / density.density).roundToInt()
                                    val dy = (dragAmount.y / density.density).roundToInt()
                                    if (dx != 0 || dy != 0) {
                                        buttonsList = buttonsList.map { current ->
                                            if (current.id != btn.id) current else {
                                                val minSize = if (current.isJoystick) ControlLimits.MIN_JOYSTICK_DP else ControlLimits.MIN_SIZE_DP
                                                val maxWidth = if (current.isJoystick) ControlLimits.MAX_JOYSTICK_DP else ControlLimits.MAX_WIDTH_DP
                                                val nextWidth = (current.widthDp + dx).coerceIn(minSize, maxWidth)
                                                val nextHeight = if (current.isJoystick) nextWidth else
                                                    (current.heightDp + dy).coerceIn(ControlLimits.MIN_SIZE_DP, ControlLimits.MAX_HEIGHT_DP)
                                                current.copy(widthDp = nextWidth, heightDp = nextHeight)
                                            }
                                        }
                                    }
                                }
                            },
                        contentAlignment = Alignment.Center
                    ) {
                        Canvas(Modifier.size(9.dp)) {
                            drawLine(
                                color = Color.Black,
                                start = Offset(1.dp.toPx(), size.height - 1.dp.toPx()),
                                end = Offset(size.width - 1.dp.toPx(), 1.dp.toPx()),
                                strokeWidth = 1.5.dp.toPx()
                            )
                        }
                    }
                }
            }"""
if "align(Alignment.BottomEnd)" not in s:
    s = replace_once(s, resize_anchor, resize_replacement, "insert drag resize handle")
if "ControlLimits.MAX_WIDTH_DP" not in s or "align(Alignment.BottomEnd)" not in s:
    raise SystemExit("control resize handle verification failed")
write(editor, s)


# --------------------------------------------------------------------------------------
# 3) No-VPN install path: the version manifest now falls back to the same BMCLAPI mirror
#    already used for version details, libraries and game assets. A malformed mirror payload
#    is rejected before caching.
# --------------------------------------------------------------------------------------
manifest = APP / "src/main/java/com/israadev/nuxlauncher/core/manifest/MojangManifestService.kt"
s = read(manifest)
old_manifest = """            // Manifest memuat alamat dan sidik jari semua versi, jadi hanya diambil dari server resmi (tanpa mirror).
            // Gangguan sesaat (mis. HTTP/2 direset operator) diatasi dengan mengulang lewat HTTP/1.1.
            val bytes = ResilientHttp.getBytes(client, listOf(MANIFEST_URL))
            val manifest = gson.fromJson(String(bytes, Charsets.UTF_8), VersionManifest::class.java)"""
new_manifest = """            // Coba server Mojang lebih dulu, lalu mirror BMCLAPI bila jaringan tidak dapat menjangkaunya.
            // Manifest hanya diterima bila JSON berisi daftar versi yang tidak kosong.
            val manifestUrls = listOf(MANIFEST_URL, "$MIRROR/mc/game/version_manifest_v2.json")
            val bytes = ResilientHttp.getBytes(
                client,
                manifestUrls,
                isValid = { payload ->
                    try {
                        gson.fromJson(String(payload, Charsets.UTF_8), VersionManifest::class.java).versions.isNotEmpty()
                    } catch (_: Throwable) {
                        false
                    }
                }
            )
            val manifest = gson.fromJson(String(bytes, Charsets.UTF_8), VersionManifest::class.java)"""
s = replace_once(s, old_manifest, new_manifest, "add mirrored Minecraft version manifest")
if "version_manifest_v2.json" not in s or "versions.isNotEmpty()" not in s:
    raise SystemExit("manifest mirror verification failed")
write(manifest, s)


# --------------------------------------------------------------------------------------
# 4) Screen recording branding: all user-visible output paths use BOUNTY CLIENT.
#    The in-game menu already provides the stop button and both capture modes.
# --------------------------------------------------------------------------------------
recorder = APP / "src/main/java/com/israadev/nuxlauncher/core/record/ScreenRecorder.kt"
s = read(recorder)
for old, new, label in [
    ('"AmberRecord"', '"BOUNTY_CLIENT_RECORD"', "virtual display name"),
    ('"Amber_$stamp.mp4"', '"BOUNTY_CLIENT_$stamp.mp4"', "recording filename"),
    ('"Movies/AmberLauncher"', '"Movies/BOUNTY CLIENT"', "saved recording folder toast"),
    ('Environment.DIRECTORY_MOVIES + "/AmberLauncher"', 'Environment.DIRECTORY_MOVIES + "/BOUNTY CLIENT"', "MediaStore recording folder"),
    ('File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MOVIES), "AmberLauncher")',
     'File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MOVIES), "BOUNTY CLIENT")',
     "legacy public recording folder"),
    ('File(ctx.getExternalFilesDir(Environment.DIRECTORY_MOVIES) ?: ctx.filesDir, "AmberLauncher")',
     'File(ctx.getExternalFilesDir(Environment.DIRECTORY_MOVIES) ?: ctx.filesDir, "BOUNTY CLIENT")',
     "app-private recording folder"),
    ('"amber-rec-finalize"', '"bounty-client-rec-finalize"', "recording finalizer thread")
]:
    s = replace_once(s, old, new, label)
if "AmberRecord" in s or "Amber_$stamp" in s or "Movies/AmberLauncher" in s:
    raise SystemExit("old recording branding remains")
write(recorder, s)

record_service = APP / "src/main/java/com/israadev/nuxlauncher/core/record/RecordService.kt"
s = read(record_service)
s = replace_once(s, 'private const val CHANNEL_ID = "amber_record"', 'private const val CHANNEL_ID = "bounty_client_record"', "record notification channel")
s = replace_once(s, 'setContentTitle(Tr.t("Merekam layar"))', 'setContentTitle("BOUNTY CLIENT — запись экрана")', "record notification title")
s = replace_once(s, 'setContentText(Tr.t("Ketuk Berhenti untuk menyimpan rekaman."))',
                 'setContentText("Остановить запись можно в игровом меню BOUNTY CLIENT.")',
                 "record notification content")
write(record_service, s)


# --------------------------------------------------------------------------------------
# 5) Unified black / white theme. Backgrounds are black, text and active controls white;
#    remove the tinted surface gradients from the shared launcher palette and game menu.
# --------------------------------------------------------------------------------------
theme = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt"
s = read(theme)
for old, new, label in [
    ("    fun setStyle(id: String?) {\n        style = AmberStyle.fromId(id)\n    }",
     "    fun setStyle(id: String?) {\n        style = AmberStyle.DEFAULT\n    }", "disable liquid glass style"),
    ("    val Accent: Color get() = accentPreset.base", "    val Accent: Color get() = Color.White", "white accent"),
    ("    val AccentBrush: Brush get() = accentPreset.brush", "    val AccentBrush: Brush get() = SolidColor(Color.White)", "solid white accent"),
    ("    val AccentEdge: Color get() = accentPreset.edge", "    val AccentEdge: Color get() = Color.White", "white accent edge"),
    ("    val AccentSoft: Color get() = accentPreset.soft", "    val AccentSoft: Color get() = Color.White", "white soft accent"),
    ("    val AccentDeep: Color get() = accentPreset.deep", "    val AccentDeep: Color get() = Color.Black", "black deep accent"),
    ("    val Surface: Color get() = panelAlpha(if (tintOn) tint.surface else Color(0x85000000))",
     "    val Surface: Color get() = Color.Black", "pure black surface"),
    ("    val SurfaceRaised: Color get() = raised(if (tintOn) tint.surfaceRaised else Color(0x14FFFFFF))",
     "    val SurfaceRaised: Color get() = Color.Black", "pure black raised surface"),
    ("    val GhostFill: Color get() = if (outlineOn) Color.Transparent else SurfaceRaised",
     "    val GhostFill: Color get() = Color.Transparent", "transparent button fill"),
    ("    val Border: Color get() = if (tintOn) tint.border else Color(0x24FFFFFF)",
     "    val Border: Color get() = Color.White.copy(alpha = 0.24f)", "white border"),
    ("    val BorderStrong: Color get() = if (tintOn) tint.borderStrong else Color(0x40FFFFFF)",
     "    val BorderStrong: Color get() = Color.White.copy(alpha = 0.40f)", "strong white border"),
    ("    val Text = Color(0xFFF4F3EE)", "    val Text = Color.White", "white text"),
    ("    val TextDim = Color(0xFFB9B5BC)", "    val TextDim = Color.White", "white secondary text"),
    ("    val ModrinthGreen = Color(0xFF2FDC7A)", "    val ModrinthGreen = Color.White", "remove green accent"),
    ("    val HomeGlass: Color get() = panelAlpha(if (tintOn) tint.homeGlass else Color(0xD11B1720))",
     "    val HomeGlass: Color get() = Color.Black", "black home panel"),
    ("    val HomeGlassEdge: Color get() = outlineOf(if (tintOn) tint.homeGlassEdge else Color(0x3DFFFFFF))",
     "    val HomeGlassEdge: Color get() = Color.White.copy(alpha = 0.24f)", "white home edge"),
    ("    val MenuCard: Color get() = panelAlpha(if (tintOn) tint.menuCard else Color(0xF2121217))",
     "    val MenuCard: Color get() = Color.Black", "black menu card"),
    ("    val Danger = Color(0xFFE5575A)", "    val Danger = Color.White", "monochrome danger action")
]:
    s = replace_once(s, old, new, label)

s = replace_once(
    s,
    """        return if (outlineFollowAccent) {
            accentPreset.soft.copy(alpha = (alpha * 1.8f).coerceAtMost(1f))
        } else {""",
    """        return if (outlineFollowAccent) {
            Color.White.copy(alpha = (alpha * 1.8f).coerceAtMost(1f))
        } else {""",
    "monochrome outline"
)
scrim_pattern = re.compile(r"fun amberScrimBrush\(dim: Float\): Brush \{[\s\S]*?\n\}", re.MULTILINE)
s, n = scrim_pattern.subn(
    "fun amberScrimBrush(dim: Float): Brush = SolidColor(Color.Black)",
    s,
    count=1
)
if n != 1:
    raise SystemExit("black background scrim could not be patched")
write(theme, s)

menu_parts = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuParts.kt"
s = read(menu_parts)
for old, new, label in [
    ("    val surface: Color = lerp(Color(0xFF111116), accent, 0.06f)", "    val surface: Color = Color.Black", "menu black surface"),
    ("    val container: Color = lerp(Color(0xFF1A1A21), accent, 0.08f)", "    val container: Color = Color.Black", "menu black container"),
    ("    val containerHigh: Color = lerp(Color(0xFF24242D), accent, 0.10f)", "    val containerHigh: Color = Color.Black", "menu black high container"),
    ("    val onSurface: Color = AmberUi.Text", "    val onSurface: Color = Color.White", "menu white text"),
    ("    val onSurfaceVariant: Color = AmberUi.TextDim", "    val onSurfaceVariant: Color = Color.White", "menu white secondary text"),
    ("    val outline: Color = Color(0x3DFFFFFF)", "    val outline: Color = Color.White.copy(alpha = 0.24f)", "menu white outline"),
    ("    val outlineVariant: Color = Color(0x1FFFFFFF)", "    val outlineVariant: Color = Color.White.copy(alpha = 0.14f)", "menu white subtle outline"),
    ("    val primary: Color = lerp(accent, accentSoft, 0.2f)", "    val primary: Color = Color.White", "menu white primary"),
    ("    val onPrimary: Color = Color.White", "    val onPrimary: Color = Color.Black", "menu black on primary"),
    ("    val primaryContainer: Color = lerp(containerHigh, accent, 0.42f)", "    val primaryContainer: Color = Color.White", "menu selected white"),
    ("    val onPrimaryContainer: Color = accentSoft", "    val onPrimaryContainer: Color = Color.Black", "menu selected black text"),
    ("    val accentSoft: Color = accentSoft", "    val accentSoft: Color = Color.White", "menu accent white"),
    ("    val errorContainer: Color = Color(0xFF3B1F22)", "    val errorContainer: Color = Color.Black", "menu error black"),
    ("    val onErrorContainer: Color = Color(0xFFFFB4B6)", "    val onErrorContainer: Color = Color.White", "menu error white text")
]:
    s = replace_once(s, old, new, label)
write(menu_parts, s)

toolbar = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlEditorToolbar.kt"
s = read(toolbar)
for old, new, label in [
    ("private val Gold = Color(0xFFFFD60A)", "private val Gold = Color.White", "editor white accent"),
    ("private val Ink = Color(0xFF111111)", "private val Ink = Color.Black", "editor black ink"),
    ("private val BarDark = Color(0xE6171717)", "private val BarDark = Color.Black", "editor black toolbar"),
    ("private val BarLine = Color(0xFF2E2E2E)", "private val BarLine = Color.White.copy(alpha = 0.24f)", "editor white border"),
    ("private val ButtonDark = Color(0xFF2E2E2E)", "private val ButtonDark = Color.Black", "editor black button")
]:
    s = replace_once(s, old, new, label)
s = replace_all(s, "Color(0xFFB8B3A0)", "Color.White", "editor handle icon")
s = replace_all(s, "Color(0xFF381C1C)", "Color.Black", "editor reset background")
s = replace_all(s, "Color(0xFFFF8A80)", "Color.White", "editor reset icon")
write(toolbar, s)

gui_editor = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
s = read(gui_editor)
for old, new, label in [
    ("Color(0xFFFFD60A)", "Color.White", "editor yellow to white"),
    ("Color(0xFFE9E4CC)", "Color.White", "editor cream to white"),
    ("Color(0xFF0E0E0E)", "Color.Black", "editor background black"),
    ("Color(0xFF242424)", "Color.White.copy(alpha = 0.14f)", "editor dots monochrome"),
    ("Color(0xFF171717)", "Color.Black", "editor panels black"),
    ("Color(0xFF2E2E2E)", "Color.White.copy(alpha = 0.18f)", "editor outlines monochrome"),
    ("Color(0xFF381C1C)", "Color.Black", "editor reset black"),
    ("Color(0xFFFF8A80)", "Color.White", "editor reset white")
]:
    s = replace_all(s, old, new, label)
write(gui_editor, s)

guide = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLSpotlightGuide.kt"
s = read(guide)
for old, new, label in [
    ("Color(0xFF11151B)", "Color.Black", "guide black card"),
    ("Color(0xFF9FA7B2)", "Color.White", "guide white label"),
    ("Color(0xFFD4D9E1)", "Color.White", "guide white body text")
]:
    s = replace_all(s, old, new, label)
write(guide, s)


# --------------------------------------------------------------------------------------
# Final source assertions. A failed assertion stops CI before APK upload/release.
# --------------------------------------------------------------------------------------
assert 'id = "joy_move"' not in default_region
assert "key_w" in default_region and "key_d" in default_region
assert "version_manifest_v2.json" in read(manifest)
assert "BOUNTY_CLIENT_$stamp.mp4" in read(recorder)
assert "Movies/BOUNTY CLIENT" in read(recorder)
assert "bounty_client_record" in read(record_service)
assert "align(Alignment.BottomEnd)" in read(editor)
print("BOUNTY CLIENT 0.9.0 patches applied and source assertions passed.")
