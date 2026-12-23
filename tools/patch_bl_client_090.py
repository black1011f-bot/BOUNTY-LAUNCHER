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
# --------------------------------------------------------------------------------------
# 2) Control editor: use bounded, direct corner-drag resizing. The 0.8.9 branding pass
#    already inserts the visible grip; update that grip to the shared validated limits.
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

old_grip_size = """                                                val minSize = if (current.isJoystick) 64 else 24
                                                val nextWidth = (current.widthDp + dx).coerceIn(minSize, 720)
                                                val nextHeight = (current.heightDp + dy).coerceIn(minSize, 520)"""
new_grip_size = """                                                val minSize = if (current.isJoystick) ControlLimits.MIN_JOYSTICK_DP else ControlLimits.MIN_SIZE_DP
                                                val maxWidth = if (current.isJoystick) ControlLimits.MAX_JOYSTICK_DP else ControlLimits.MAX_WIDTH_DP
                                                val maxHeight = if (current.isJoystick) ControlLimits.MAX_JOYSTICK_DP else ControlLimits.MAX_HEIGHT_DP
                                                val nextWidth = (current.widthDp + dx).coerceIn(minSize, maxWidth)
                                                val nextHeight = if (current.isJoystick) nextWidth else
                                                    (current.heightDp + dy).coerceIn(ControlLimits.MIN_SIZE_DP, maxHeight)"""
s = replace_once(s, old_grip_size, new_grip_size, "bound direct control resize")
if "BL_OVERLAY_RESIZE_GRIP" not in s or "ControlLimits.MAX_WIDTH_DP" not in s:
    raise SystemExit("direct resize grip is missing or not using shared limits")
write(editor, s)


# 3) No-VPN install path: the version manifest now falls back to the same BMCLAPI mirror
#    already used for version details, libraries and game assets. A malformed mirror payload
#    is rejected before caching.
# --------------------------------------------------------------------------------------
manifest = APP / "src/main/java/com/israadev/nuxlauncher/core/manifest/MojangManifestService.kt"
s = read(manifest)
manifest_anchor = "val bytes = ResilientHttp.getBytes(client, listOf(MANIFEST_URL))"
manifest_replacement = """val manifestUrls = listOf(MANIFEST_URL, "$MIRROR/mc/game/version_manifest_v2.json")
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
            )"""
s = replace_once(s, manifest_anchor, manifest_replacement, "add mirrored Minecraft version manifest")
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
    ('toast("Rekaman disimpan di Movies/AmberLauncher")', 'toast("Rekaman disimpan di Movies/BOUNTY CLIENT")', "saved recording folder toast"),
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
# --------------------------------------------------------------------------------------
# 5) Strict monochrome UI. Earlier branding patches already rewrite several of these
#    declarations, so match property names rather than brittle pre-branding colour values.
# --------------------------------------------------------------------------------------
def force_property(source, name, replacement, label, pattern=None):
    if pattern is None:
        pattern = r"^(\s*val " + re.escape(name) + r"(?:: [^=\n]+)? = ).*$"
    result, count = re.subn(pattern, lambda m: m.group(1) + replacement, source, count=1, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit(f"{label}: property not found exactly once")
    return result

theme = APP / "src/main/java/com/israadev/nuxlauncher/ui/theme/AmberUi.kt"
s = read(theme)
s, n = re.subn(
    r"fun setStyle\(id: String\?\) \{\s*style = AmberStyle\.fromId\(id\)\s*\}",
    "fun setStyle(id: String?) {\\n        style = AmberStyle.DEFAULT\\n    }",
    s, count=1
)
if n != 1 and "style = AmberStyle.DEFAULT" not in s:
    raise SystemExit("force monochrome style failed")
for name, value in [
    ("Accent", "Color.White"),
    ("AccentBrush", "SolidColor(Color.White)"),
    ("AccentEdge", "Color.White"),
    ("AccentSoft", "Color.White"),
    ("AccentDeep", "Color.Black"),
    ("Surface", "Color.Black"),
    ("SurfaceRaised", "Color.Black"),
    ("GhostFill", "Color.Transparent"),
    ("Border", "Color.White.copy(alpha = 0.24f)"),
    ("BorderStrong", "Color.White.copy(alpha = 0.40f)"),
    ("HomeGlass", "Color.Black"),
    ("HomeGlassEdge", "Color.White.copy(alpha = 0.24f)"),
    ("MenuCard", "Color.Black"),
]:
    s = force_property(
        s, name, value, f"monochrome {name}",
        pattern=r"^(\s*val " + re.escape(name) + r": Color(?: get\(\))? =? ?).*$"
        if name in ("Accent","AccentEdge","AccentSoft","AccentDeep","Surface","SurfaceRaised","GhostFill","Border","BorderStrong","HomeGlass","HomeGlassEdge","MenuCard")
        else None
    )
# AccentBrush has a Brush type; force the getter expression separately.
s, n = re.subn(r"^(\s*val AccentBrush: Brush get\(\) = ).*$",
               r"\1SolidColor(Color.White)", s, count=1, flags=re.MULTILINE)
if n != 1:
    raise SystemExit("monochrome AccentBrush property missing")
for name, value in [
    ("Text", "Color.White"),
    ("TextDim", "Color.White"),
    ("ModrinthGreen", "Color.White"),
    ("Danger", "Color.White"),
]:
    s = force_property(s, name, value, f"monochrome {name}")
s = s.replace(
    "accentPreset.soft.copy(alpha = (alpha * 1.8f).coerceAtMost(1f))",
    "Color.White.copy(alpha = (alpha * 1.8f).coerceAtMost(1f))"
)
scrim_pattern = re.compile(r"fun amberScrimBrush\(dim: Float\): Brush \{[\s\S]*?\n\}", re.MULTILINE)
s, n = scrim_pattern.subn(
    "fun amberScrimBrush(dim: Float): Brush = SolidColor(Color.Black)",
    s, count=1
)
if n != 1:
    raise SystemExit("black background scrim could not be patched")
write(theme, s)

menu_parts = APP / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/GameMenuParts.kt"
s = read(menu_parts)
for name, value in [
    ("surface", "Color.Black"),
    ("container", "Color.Black"),
    ("containerHigh", "Color.Black"),
    ("onSurface", "Color.White"),
    ("onSurfaceVariant", "Color.White"),
    ("outline", "Color.White.copy(alpha = 0.24f)"),
    ("outlineVariant", "Color.White.copy(alpha = 0.14f)"),
    ("primary", "Color.White"),
    ("onPrimary", "Color.Black"),
    ("primaryContainer", "Color.White"),
    ("onPrimaryContainer", "Color.Black"),
    ("accentSoft", "Color.White"),
    ("errorContainer", "Color.Black"),
    ("onErrorContainer", "Color.White"),
]:
    pattern = r"^(\s*val " + re.escape(name) + r": Color = ).*$"
    s, n = re.subn(pattern, lambda m, v=value: m.group(1) + v, s, count=1, flags=re.MULTILINE)
    if n != 1:
        raise SystemExit(f"monochrome menu palette: {name} not found")
s = s.replace("Color(0xE806080B)", "Color.Black")
write(menu_parts, s)

toolbar = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/ControlEditorToolbar.kt"
s = read(toolbar)
for name, value in [
    ("Gold", "Color.White"),
    ("Ink", "Color.Black"),
    ("BarDark", "Color.Black"),
    ("BarLine", "Color.White.copy(alpha = 0.24f)"),
    ("ButtonDark", "Color.Black"),
]:
    pattern = r"^(\s*private val " + re.escape(name) + r" = ).*$"
    s, n = re.subn(pattern, lambda m, v=value: m.group(1) + v, s, count=1, flags=re.MULTILINE)
    if n != 1:
        raise SystemExit(f"monochrome control toolbar: {name} not found")
for old, new in [
    ("Color(0xFFB8B3A0)", "Color.White"),
    ("Color(0xFFB8C0CA)", "Color.White"),
    ("Color(0xFF381C1C)", "Color.Black"),
    ("Color(0xFF30363E)", "Color.Black"),
    ("Color(0xFFFF8A80)", "Color.White"),
    ("Color(0xFFE1E5EA)", "Color.White"),
]:
    s = s.replace(old, new)
write(toolbar, s)

gui_editor = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
s = read(gui_editor)
for old, new in [
    ("Color(0xFFFFD60A)", "Color.White"),
    ("Color(0xFFE9EDF1)", "Color.White"),
    ("Color(0xFFE9E4CC)", "Color.White"),
    ("Color(0xFF0E0E0E)", "Color.Black"),
    ("Color(0xFF080A0D)", "Color.Black"),
    ("Color(0xFF242424)", "Color.White.copy(alpha = 0.14f)"),
    ("Color(0xFF303741)", "Color.White.copy(alpha = 0.14f)"),
    ("Color(0xFF171717)", "Color.Black"),
    ("Color(0xFF2E2E2E)", "Color.White.copy(alpha = 0.18f)"),
    ("Color(0xFF111111)", "Color.Black"),
    ("Color(0xFFB8C0CA)", "Color.White"),
]:
    s = s.replace(old, new)
# The editor's own floating header is always black with white text, both in and out of a game.
s = s.replace(
    ".background(if (isIngame) Color.White else Color.Black, RoundedCornerShape(8.dp))",
    ".background(Color.Black, RoundedCornerShape(8.dp))"
)
s = s.replace(
    ".background(if (isIngame) Color(0xFFE9EDF1) else Color(0xFF171717), RoundedCornerShape(8.dp))",
    ".background(Color.Black, RoundedCornerShape(8.dp))"
)
s = s.replace(
    ".border(1.2.dp, if (isIngame) Color(0xFFE9E4CC) else Color.White.copy(alpha = 0.18f), RoundedCornerShape(8.dp))",
    ".border(1.2.dp, Color.White, RoundedCornerShape(8.dp))"
)
s = s.replace("color = if (isIngame) Color.Black else Color.White,", "color = Color.White,")
s = s.replace("tint = if (isIngame) Color.Black else Color.White,", "tint = Color.White,")
write(gui_editor, s)

guide = APP / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLSpotlightGuide.kt"
s = read(guide)
for old, new in [
    ("Color(0xFF11151B)", "Color.Black"),
    ("Color(0xFF9FA7B2)", "Color.White"),
    ("Color(0xFFD4D9E1)", "Color.White"),
]:
    s = s.replace(old, new)
write(guide, s)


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
