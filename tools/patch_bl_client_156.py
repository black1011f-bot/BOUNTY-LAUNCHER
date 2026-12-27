#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.52 TEST: one live Stretch switch shared by B-Menu and the game surface."""
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

if os.environ.get("GITHUB_REF_NAME", "") != "bl-client-1.0.44-mineutils-test":
    raise SystemExit("Refusing to apply BOUNTY CLIENT 1.0.52 outside the isolated TEST branch.")

version_file = ROOT / "BL_CLIENT_VERSION"
if version_file.read_text(encoding="utf-8").strip() != "1.0.51":
    raise SystemExit("Expected BL_CLIENT_VERSION 1.0.51 before patch 1.0.52.")

def read(rel: str) -> str:
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Android source missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, data: str) -> None:
    path = JAVA / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(label + ": expected exactly one anchor, found " + str(count))
    return source.replace(old, new, 1)

def matching_brace(source: str, opening: int) -> int:
    depth, state, i = 0, "code", opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        elif state == "string":
            if ch == "\\":
                i += 1
            elif ch == '"':
                state = "code"
        elif state == "char":
            if ch == "\\":
                i += 1
            elif ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        i += 1
    raise SystemExit("Could not match Kotlin braces safely.")

def matching_paren(source: str, opening: int) -> int:
    depth, state, i = 0, "code", opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return i
        elif state == "string":
            if ch == "\\":
                i += 1
            elif ch == '"':
                state = "code"
        elif state == "char":
            if ch == "\\":
                i += 1
            elif ch == "'":
                state = "code"
        elif state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        i += 1
    raise SystemExit("Could not match Kotlin parentheses safely.")

# 1) Version the isolated TEST package; keep its app id and signing line unchanged.
gradle_path = APP / "build.gradle.kts"
gradle = gradle_path.read_text(encoding="utf-8")
gradle, count = re.subn(r"(?m)^(\s*versionCode\s*=\s*)1000051\s*$", r"\g<1>1000052", gradle)
if count == 0 and "versionCode = 1000052" not in gradle:
    raise SystemExit("Could not bump TEST versionCode 1000051 -> 1000052.")
gradle = gradle.replace('?: "1.0.51"', '?: "1.0.52"')
if '?: "1.0.52"' not in gradle:
    raise SystemExit("Could not set TEST versionName to 1.0.52.")
if 'applicationId = "com.bountygaming.blclient.test"' not in gradle:
    raise SystemExit("TEST package id is no longer isolated.")
gradle_path.write_text(gradle, encoding="utf-8")

strings_path = APP / "src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
strings, count = re.subn(
    r'(<string\s+name="app_name">).*?(</string>)',
    r'\g<1>BL-CLIENT TEST 1.0.52\g<2>',
    strings,
    count=1
)
if count != 1:
    raise SystemExit("Could not update the unique TEST application label.")
strings_path.write_text(strings, encoding="utf-8")
version_file.write_text("1.0.52\n", encoding="utf-8")

# 2) Rewire the B-Menu switch to the exact live Stretch config used by GameActivity.
# Saving through BLStretchPrefs sends ACTION_STRETCH_CHANGED; GameActivity's receiver
# recalculates both SurfaceView and TextureView buffer dimensions without restarting.
game = read("GameActivity.kt")
if "var stretchConfig by remember(context) { mutableStateOf(BLStretchPrefs.load(context)) }" not in game:
    raise SystemExit("Live Stretch state from patch 1.0.19/1.0.15 is missing.")
if "BLStretchPrefs.ACTION_STRETCH_CHANGED" not in game or "pushResolutionToSurface(\"Растяг\")" not in game:
    raise SystemExit("The live Stretch broadcast receiver/surface resize path is missing.")

# Find the actual B-Menu call and edit only its arguments. GameActivity also
# mounts GameMenuSheet, which legitimately receives the old display setting for other
# compatibility paths; a global replacement would collide with that second call.
bmenu_start = game.find("BLClientBMenu(")
if bmenu_start < 0:
    raise SystemExit("Could not locate the in-game BLClientBMenu call.")
bmenu_open = game.find("(", bmenu_start)
bmenu_close = matching_paren(game, bmenu_open)
bmenu_call = game[bmenu_start:bmenu_close + 1]
if bmenu_call.count("stretchMinecraft = launcherSettings.stretchMinecraft") != 1:
    raise SystemExit("BLClientBMenu no longer has exactly one legacy Stretch argument.")
old_call = '''            stretchMinecraft = launcherSettings.stretchMinecraft,
'''
new_call = '''            stretchEnabled = stretchConfig.enabled,
'''
bmenu_call = once(bmenu_call, old_call, new_call, "use live Stretch state in B-Menu")
old_callback = '''            onStretchMinecraftChange = onStretchMinecraftChange,
'''
new_callback = '''            onStretchEnabledChange = { enabled ->
                val next = stretchConfig.copy(enabled = enabled)
                stretchConfig = next
                BLStretchPrefs.save(context, next)
            },
'''
bmenu_call = once(bmenu_call, old_callback, new_callback, "connect B-Menu switch to live Stretch prefs")
game = game[:bmenu_start] + bmenu_call + game[bmenu_close + 1:]
if "stretchEnabled = stretchConfig.enabled" not in bmenu_call:
    raise SystemExit("B-Menu was not rebound to the live Stretch state.")
if "onStretchEnabledChange = { enabled ->" not in bmenu_call:
    raise SystemExit("B-Menu live Stretch callback was not installed.")
if "onStretchMinecraftChange = onStretchMinecraftChange" in bmenu_call:
    raise SystemExit("The legacy next-launch FOV callback is still connected to B-Menu.")
if "BLStretchPrefs.save(context, next)" not in bmenu_call:
    raise SystemExit("B-Menu does not broadcast the changed Stretch configuration.")
write("GameActivity.kt", game)

# 3) Make the B-Menu page own the single in-game on/off switch.
menu = read("BLClientBMenu.kt")
menu = once(
    menu,
    "    stretchMinecraft: Boolean,\n",
    "    stretchEnabled: Boolean,\n",
    "replace the stale SettingsManager stretch flag"
)
menu = once(
    menu,
    "    onStretchMinecraftChange: (Boolean) -> Unit,\n",
    "    onStretchEnabledChange: (Boolean) -> Unit,\n",
    "replace the next-launch FOV callback"
)
old_action = '''                            BMenuAction(
                                title = if (stretchMinecraft) "Отключить растяжение" else "Включить растяжение",
                                subtitle = if (stretchMinecraft) {
                                    "Сейчас изображение растянуто на весь экран."
                                } else {
                                    "Режим 4:3 растягивает изображение Minecraft на весь экран."
                                },
                                icon = Icons.Outlined.Tune,
                                active = stretchMinecraft,
                                onClick = { onStretchMinecraftChange(!stretchMinecraft) }
                            )
                            BMenuHint("Изменение применяется к игровому изображению, не растягивая элементы системного меню.")
'''
new_action = '''                            BMenuAction(
                                title = if (stretchEnabled) "Отключить растяг" else "Включить растяг",
                                subtitle = if (stretchEnabled) {
                                    "Растяжение Minecraft + HUD сейчас включено."
                                } else {
                                    "Включает растяжение игрового кадра вместе с HUD."
                                },
                                icon = Icons.Outlined.Tune,
                                active = stretchEnabled,
                                onClick = { onStretchEnabledChange(!stretchEnabled) }
                            )
                            BMenuHint("Переключение применяется сразу, без перезапуска игры.")
'''
menu = once(menu, old_action, new_action, "keep one live B-Menu Stretch switch")
if "stretchMinecraft" in menu or "onStretchMinecraftChange" in menu:
    raise SystemExit("B-Menu still contains the legacy FOV Stretch state.")
if menu.count('title = if (stretchEnabled) "Отключить растяг" else "Включить растяг"') != 1:
    raise SystemExit("B-Menu must contain exactly one live Stretch action.")
write("BLClientBMenu.kt", menu)

# 4) The old GameMenuSheet also had a second 'Включить растяг' toggle.
# Keep its axis mode and width/height sliders, but remove only that duplicate switch.
game_menu = read("ui/dialogs/GameMenuSheet.kt")
toggle_marker = 'title = "Включить растяг"'
marker_at = game_menu.find(toggle_marker)
toggle_removed = 0
if marker_at >= 0:
    call_start = game_menu.rfind("MenuToggleRow(", 0, marker_at)
    if call_start < 0:
        raise SystemExit("Found the Stretch label but not its MenuToggleRow call.")
    call_open = game_menu.find("(", call_start)
    call_close = matching_paren(game_menu, call_open)
    call_text = game_menu[call_start:call_close + 1]
    if toggle_marker not in call_text:
        raise SystemExit("Stretch switch label does not belong to the located MenuToggleRow.")
    line_start = game_menu.rfind("\n", 0, call_start) + 1
    line_end = game_menu.find("\n", call_close + 1)
    if line_end < 0:
        line_end = len(game_menu)
    # Remove the switch's following divider too; the existing axis controls remain.
    following = game_menu[line_end + 1:] if line_end < len(game_menu) else ""
    divider = re.match(r"[ \t]*MenuDivider\(\)[ \t]*\r?\n", following)
    if divider:
        line_end = line_end + 1 + divider.end()
    else:
        line_end = line_end + (1 if line_end < len(game_menu) else 0)
    game_menu = game_menu[:line_start] + game_menu[line_end:]
    toggle_removed = 1
elif 'title = "Включить растяг"' not in game_menu:
    # Idempotent only when the duplicate was already removed by a prior application.
    if "Настройки растяжения" not in game_menu:
        raise SystemExit("Expected the old Stretch switch or its already-patched section.")
if "MenuSegmented(" not in game_menu or "label = \"Ширина растяжения\"" not in game_menu:
    raise SystemExit("The live width/height Stretch controls were removed accidentally.")
game_menu = game_menu.replace(
    'MenuSubheader("Stretch Minecraft + HUD")',
    'MenuSubheader("Настройки растяжения")'
)
write("ui/dialogs/GameMenuSheet.kt", game_menu)

# 5) Remove the stale settings toggle that only changed FOV for the next game launch.
settings = read("ui/screens/SettingsScreen.kt")
settings_marker = 'SettingsGroup("Растяг игрового мира")'
if settings_marker in settings:
    marker_start = settings.find(settings_marker)
    opening = settings.find("{", marker_start)
    closing = matching_brace(settings, opening)
    line_start = settings.rfind("\n", 0, marker_start) + 1
    line_end = settings.find("\n", closing + 1)
    if line_end < 0:
        line_end = len(settings)
    settings = settings[:line_start] + settings[line_end + (1 if line_end < len(settings) else 0):]
elif "Расширенный обзор мира" in settings:
    raise SystemExit("Legacy FOV switch could not be located safely.")
if "Расширенный обзор мира" in settings or 'SettingsGroup("Растяг игрового мира")' in settings:
    raise SystemExit("The obsolete next-launch FOV switch remains in Settings.")
write("ui/screens/SettingsScreen.kt", settings)

# Restore a value modified by the old FOV mode once, then stop rewriting FOV on every launch.
fov_start = game.find('                val originalFovFile = File(gameDir, ".bl-world-fov-original")')
if fov_start >= 0:
    apply_start = game.find("                MCOptions.apply {", fov_start)
    if apply_start < 0:
        raise SystemExit("Could not find the options apply boundary after the old FOV block.")
    restore = r'''                val originalFovFile = File(gameDir, ".bl-world-fov-original")
                if (originalFovFile.isFile) {
                    val originalFov = runCatching { originalFovFile.readText().trim() }.getOrNull()
                    if (originalFov?.toFloatOrNull() != null) MCOptions.set("fov", originalFov)
                    originalFovFile.delete()
                }
'''
    game = game[:fov_start] + restore + game[apply_start:]
    write("GameActivity.kt", game)
elif "activeSettings.stretchMinecraft" in game:
    raise SystemExit("An old FOV-based Stretch application path remains in GameActivity.")

# 6) Regression checks: one B-Menu toggle, no duplicate game-menu toggle, shared live config,
# and the surface broadcast path are all required before Gradle can package the TEST APK.
game = read("GameActivity.kt")
menu = read("BLClientBMenu.kt")
game_menu = read("ui/dialogs/GameMenuSheet.kt")
settings = read("ui/screens/SettingsScreen.kt")

if game.count("var stretchConfig by remember(context)") != 1:
    raise SystemExit("Expected one shared Stretch state in GameScreen.")
if game.count("BLStretchPrefs.save(context, next)") < 2:
    raise SystemExit("Both the B-Menu and GameMenuSheet must save through BLStretchPrefs.")
if "BLStretchPrefs.ACTION_STRETCH_CHANGED" not in game:
    raise SystemExit("Live Stretch broadcast receiver is missing.")
if 'title = if (stretchEnabled) "Отключить растяг" else "Включить растяг"' not in menu:
    raise SystemExit("The single B-Menu Stretch toggle is missing.")
if 'title = "Включить растяг"' in game_menu:
    raise SystemExit("Duplicate Stretch enable switch remains in GameMenuSheet.")
if "MenuSegmented(" not in game_menu or "MenuSliderRow(" not in game_menu:
    raise SystemExit("Stretch shape/size controls are missing.")
if "Расширенный обзор мира" in settings:
    raise SystemExit("The obsolete next-launch FOV switch remains visible.")
bmenu_start = game.find("BLClientBMenu(")
if bmenu_start < 0:
    raise SystemExit("B-Menu is missing after Stretch integration.")
bmenu_close = matching_paren(game, game.find("(", bmenu_start))
bmenu_check = game[bmenu_start:bmenu_close + 1]
if 'stretchMinecraft = launcherSettings.stretchMinecraft' in bmenu_check:
    raise SystemExit("B-Menu is still bound to the legacy LauncherSettings flag.")
if "applyMinecraftStretch(" in game:
    # The legacy helper must not be called from the running B-Menu path.
    if "onStretchMinecraftChange = onStretchMinecraftChange" in game:
        raise SystemExit("A stale Stretch callback is still wired into the B-Menu.")

print(
    "BOUNTY CLIENT 1.0.52 TEST: one live in-game Stretch switch in B-Menu; "
    "GameMenuSheet keeps only linked/free axes and width/height controls; "
    "all changes persist via BLStretchPrefs and re-size the active game surface immediately; "
    "legacy next-launch FOV toggle removed."
)
