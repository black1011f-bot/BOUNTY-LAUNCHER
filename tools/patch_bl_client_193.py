#!/usr/bin/env python3
"""New World Craft 1.2.02: Home-matched white Liquid Glass Mods workspace and safe list loading."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"Required Mods source is missing: {path}")
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Package declaration is missing while adding " + line)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]


def matching_brace(source: str, opening: int) -> int:
    depth = 0
    state = "code"
    escaped = False
    block_depth = 0
    i = opening
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "line":
            if ch == "\n":
                state = "code"
        elif state == "block":
            if ch == "/" and nxt == "*":
                block_depth += 1
                i += 1
            elif ch == "*" and nxt == "/":
                block_depth -= 1
                i += 1
                if block_depth == 0:
                    state = "code"
        elif state == "string":
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                state = "code"
        elif state == "char":
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == "'":
                state = "code"
        else:
            if ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                block_depth = 1
                i += 1
            elif ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise SystemExit("Could not match a Kotlin block safely.")


mods_path = UI / "ModsScreen.kt"
mods = require(mods_path)
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
home = require(UI / "BLHomeScene.kt")

if "private fun Modifier.modsLiquidGlass(" not in mods:
    raise SystemExit("The existing Mods Liquid Glass helper from patch 176 is missing.")
if "internal fun Modifier.blHomeGlass(" not in home:
    raise SystemExit("The Home Liquid Glass helper is missing; Mods cannot share its material.")

# 1. The old Mods helper used opaque blue gradients. Delegate every existing caller
#    to the exact same backdrop-sampling white glass material used by Home.
helper_start = mods.find("private fun Modifier.modsLiquidGlass(")
helper_open = mods.find("{", helper_start)
if helper_start < 0 or helper_open < 0:
    raise SystemExit("Cannot locate the old Mods Liquid Glass helper.")
helper_end = matching_brace(mods, helper_open)
new_helper = """private fun Modifier.modsLiquidGlass(
    shape: androidx.compose.ui.graphics.Shape,
    selected: Boolean = false
): Modifier = this.blHomeGlass(shape, selected)
"""
mods = mods[:helper_start] + new_helper + mods[helper_end + 1:]

# 2. Replace the old blue toolbar/filter shells with the Home glass surface.
toolbar_blue = """.shadow(14.dp, RoundedCornerShape(15.dp), clip = false)
                .clip(RoundedCornerShape(15.dp))
                .background(
                    Brush.linearGradient(
                        listOf(Color(0xB8172A3A), Color(0x912E4A5E), Color(0xB20B1723))
                    )
                )"""
mods = replace_once(
    mods,
    toolbar_blue,
    ".blHomeGlass(RoundedCornerShape(15.dp))",
    "top Mods toolbar white glass"
)
filter_blue = """.shadow(13.dp, RoundedCornerShape(15.dp), clip = false)
                        .clip(RoundedCornerShape(15.dp))
                        .background(
                            Brush.linearGradient(
                                listOf(Color(0xA91A2D3E), Color(0x8B29475A), Color(0xA80A1724))
                            )
                        )"""
mods = replace_once(
    mods,
    filter_blue,
    ".blHomeGlass(RoundedCornerShape(15.dp))",
    "Mods filter panel white glass"
)
mods = mods.replace("Color(0xFF8DDCF7).copy(alpha = 0.105f)", "Color.White.copy(alpha = 0.075f)")
mods = mods.replace("Color(0xFF9BDDF5)", "Color.White")
mods = mods.replace("Color(0xFF94D8F3)", "Color.White")

# 3. Restyle the remaining hand-built controls/cards which are not covered by the helper.
# Icon buttons keep their existing click actions and only receive the shared glass surface.
old_icon_surface = """            .clip(CircleShape)
            .then(
                if (ring) {
                    Modifier
                        .background(NuxColors.SurfaceElevated, CircleShape)
                        .border(NuxSizes.GlassBorder, NuxColors.CardBorder, CircleShape)
                } else {
                    Modifier
                }
            )"""
new_icon_surface = """            .then(
                if (ring) Modifier.blHomeGlass(CircleShape)
                else Modifier
            )"""
if old_icon_surface in mods:
    mods = replace_once(mods, old_icon_surface, new_icon_surface, "Mods icon buttons")
else:
    # The pinned AmberLauncher revision has no separate ring=true icon-button branch;
    # its icon/source chips are styled by the selected-source and shared helper rules below.
    print("Pinned ModsScreen has no ring icon-button branch; shared glass chip styling will be used.")

# Normalize the source selector directly by its stable function name. Older theme
# migrations may already have rewritten its selected-state modifier, so avoid relying
# on one historical expression for this UI control.
source_chip_start = mods.find("private fun ModsSourceChip(")
if source_chip_start < 0:
    raise SystemExit("Cannot locate ModsSourceChip for Liquid Glass normalization.")
source_chip_open = mods.find("{", source_chip_start)
source_chip_end = matching_brace(mods, source_chip_open) if source_chip_open >= 0 else -1
if source_chip_open < 0 or source_chip_end < 0:
    raise SystemExit("Cannot isolate ModsSourceChip safely.")
source_chip = mods[source_chip_start:source_chip_end + 1]
modifier_start = source_chip.find("modifier = Modifier")
click_start = source_chip.find(".clickable", modifier_start)
if modifier_start < 0 or click_start < 0:
    if "modsLiquidGlass(CircleShape, selected = selected)" not in source_chip and "blHomeGlass(CircleShape, selected = selected)" not in source_chip:
        raise SystemExit("Cannot isolate the ModsSourceChip surface without changing its click callback.")
else:
    # Preserve the exact existing .clickable(...) call and all modifiers after it.
    # Only replace the visual/layout chain that precedes the click callback.
    modifier_prefix = (
        "modifier = Modifier\n"
        "            .height(40.dp)\n"
        "            .modsLiquidGlass(CircleShape, selected = selected)\n"
        "            "
    )
    source_chip = (
        source_chip[:modifier_start]
        + modifier_prefix
        + source_chip[click_start:]
    )
    mods = mods[:source_chip_start] + source_chip + mods[source_chip_end + 1:]
if "modsLiquidGlass(CircleShape, selected = selected)" not in mods:
    raise SystemExit("ModsSourceChip was not normalized to the shared white Liquid Glass material.")

# Normalize category tags by composable name so prior theme migrations cannot
# make this small surface depend on an obsolete color/border expression.
tag_start = mods.find("private fun ModsTagChip(")
if tag_start < 0:
    raise SystemExit("Cannot locate ModsTagChip for Liquid Glass normalization.")
tag_open = mods.find("{", tag_start)
tag_end = matching_brace(mods, tag_open) if tag_open >= 0 else -1
if tag_open < 0 or tag_end < 0:
    raise SystemExit("Cannot isolate ModsTagChip safely.")
tag_chip = mods[tag_start:tag_end + 1]
if "modsLiquidGlass(CircleShape)" not in tag_chip and "blHomeGlass(CircleShape)" not in tag_chip:
    modifier_start = tag_chip.find("modifier = Modifier")
    align_start = tag_chip.find("contentAlignment =", modifier_start)
    if modifier_start < 0 or align_start < 0:
        raise SystemExit("Cannot isolate ModsTagChip's visual modifiers.")
    indent = "            "
    normalized = (
        "modifier = Modifier\n"
        + indent + ".height(22.dp)\n"
        + indent + ".modsLiquidGlass(CircleShape)\n"
        + indent + ".padding(horizontal = 10.dp),\n"
        + "        "
    )
    tag_chip = tag_chip[:modifier_start] + normalized + tag_chip[align_start:]
    mods = mods[:tag_start] + tag_chip + mods[tag_end + 1:]
if "modsLiquidGlass(CircleShape)" not in mods:
    raise SystemExit("Mods category tag chips were not normalized to the shared white Liquid Glass material.")
# Normalize RustNotice by composable name and preserve all text/visibility conditions.
rust_start = mods.find("private fun RustNotice(")
if rust_start < 0:
    raise SystemExit("Cannot locate RustNotice for Liquid Glass normalization.")
rust_open = mods.find("{", rust_start)
rust_end = matching_brace(mods, rust_open) if rust_open >= 0 else -1
if rust_open < 0 or rust_end < 0:
    raise SystemExit("Cannot isolate RustNotice safely.")
rust_notice = mods[rust_start:rust_end + 1]
if "modsLiquidGlass(shape)" not in rust_notice and "blHomeGlass(shape)" not in rust_notice:
    modifier_start = rust_notice.find("modifier = Modifier")
    padding_marker = ".padding(horizontal = 14.dp, vertical = 10.dp)"
    padding_end = rust_notice.find(padding_marker, modifier_start)
    if modifier_start < 0 or padding_end < 0:
        raise SystemExit("Cannot isolate RustNotice's visual modifiers.")
    normalized = (
        "modifier = Modifier\n"
        "            .fillMaxWidth()\n"
        "            .padding(bottom = 10.dp)\n"
        "            .modsLiquidGlass(shape)\n"
        "            " + padding_marker
    )
    rust_notice = (
        rust_notice[:modifier_start]
        + normalized
        + rust_notice[padding_end + len(padding_marker):]
    )
    mods = mods[:rust_start] + rust_notice + mods[rust_end + 1:]
if "modsLiquidGlass(shape)" not in mods:
    raise SystemExit("Rust engine notice was not normalized to the shared white Liquid Glass material.")

# Empty/error states become compact glass panels without changing their actions.
# Normalize the empty/error panel inside ModsMessage by the inner Column structure.
message_start = mods.find("private fun ColumnScope.ModsMessage(")
if message_start < 0:
    raise SystemExit("Cannot locate ModsMessage for Liquid Glass normalization.")
message_signature_end = mods.find(") {", message_start)
message_open = message_signature_end + 2 if message_signature_end >= 0 else -1
message_end = matching_brace(mods, message_open) if message_open >= 0 else -1
if message_open < 0 or message_end < 0:
    raise SystemExit("Cannot isolate ModsMessage safely.")
message_block = mods[message_start:message_end + 1]
if "modsLiquidGlass(RoundedCornerShape(16.dp))" not in message_block and "blHomeGlass(RoundedCornerShape(16.dp))" not in message_block:
    box_at = message_block.find("Box(")
    column_at = message_block.find("Column(", box_at)
    modifier_at = message_block.find("modifier = Modifier", column_at)
    alignment_at = message_block.find("horizontalAlignment = Alignment.CenterHorizontally", modifier_at)
    if box_at < 0 or column_at < 0 or modifier_at < 0 or alignment_at < 0:
        raise SystemExit("Cannot isolate ModsMessage's inner centered Column surface.")
    normalized = (
        "modifier = Modifier\n"
        "                .widthIn(max = 340.dp)\n"
        "                .modsLiquidGlass(RoundedCornerShape(16.dp))\n"
        "                .padding(horizontal = 16.dp, vertical = 14.dp),\n"
        "            "
    )
    message_block = message_block[:modifier_at] + normalized + message_block[alignment_at:]
    mods = mods[:message_start] + message_block + mods[message_end + 1:]
if "modsLiquidGlass(RoundedCornerShape(16.dp))" not in mods:
    raise SystemExit("Mods empty/error state panel was not normalized to Liquid Glass.")

# Normalize installed rows by their composable name and preserve all row actions.
installed_start = mods.find("private fun InstalledItemRow(")
if installed_start < 0:
    raise SystemExit("Cannot locate InstalledItemRow for Liquid Glass normalization.")
installed_signature_end = mods.find(") {", installed_start)
installed_open = installed_signature_end + 2 if installed_signature_end >= 0 else -1
installed_end = matching_brace(mods, installed_open) if installed_open >= 0 else -1
if installed_open < 0 or installed_end < 0:
    raise SystemExit("Cannot isolate InstalledItemRow safely.")
installed_block = mods[installed_start:installed_end + 1]
if "modsLiquidGlass(shape, selected = item.isEnabled)" not in installed_block and "blHomeGlass(shape, selected = item.isEnabled)" not in installed_block:
    modifier_at = installed_block.find("modifier = Modifier")
    padding_marker = ".padding(start = 12.dp, end = 8.dp, top = 10.dp, bottom = 10.dp)"
    padding_at = installed_block.find(padding_marker, modifier_at)
    if modifier_at < 0 or padding_at < 0:
        raise SystemExit("Cannot isolate InstalledItemRow's modifier/padding while preserving row actions.")
    normalized = (
        "modifier = Modifier\n"
        "            .fillMaxWidth()\n"
        "            .modsLiquidGlass(shape, selected = item.isEnabled)\n"
        "            " + padding_marker
    )
    installed_block = installed_block[:modifier_at] + normalized + installed_block[padding_at + len(padding_marker):]
    mods = mods[:installed_start] + installed_block + mods[installed_end + 1:]
if "modsLiquidGlass(shape, selected = item.isEnabled)" not in mods:
    raise SystemExit("Installed Mods/resource rows were not normalized to Liquid Glass.")

# Switches use neutral white tracks/thumbs to match Home.
mods = mods.replace(
    """checkedThumbColor = Color.White,
                    checkedTrackColor = AmberUi.Accent,
                    checkedBorderColor = AmberUi.AccentEdge,
                    uncheckedThumbColor = AmberUi.TextDim,
                    uncheckedTrackColor = NuxColors.SurfaceElevated""",
    """checkedThumbColor = Color.White,
                    checkedTrackColor = Color.White.copy(alpha = 0.44f),
                    checkedBorderColor = Color.White.copy(alpha = 0.72f),
                    uncheckedThumbColor = Color.White.copy(alpha = 0.90f),
                    uncheckedTrackColor = Color.White.copy(alpha = 0.14f),
                    uncheckedBorderColor = Color.White.copy(alpha = 0.34f)"""
)

# 4. Dialogs: translucent white edge, neutral text and light progress controls.
# NuxDialog applies the dimensions to its surface; add the Home material there rather than
# drawing an unrelated solid panel inside the window.
dialog_pattern = re.compile(
    r'(modifier = Modifier\s*\.fillMaxWidth\([^\n]*\)\s*\.wrapContentHeight\(\))'
)
mods, dialog_count = dialog_pattern.subn(
    lambda m: m.group(1) + ".blHomeGlass(RoundedCornerShape(18.dp))",
    mods
)
if dialog_count < 2:
    raise SystemExit(f"Expected at least two size-bounded Mods dialogs, found {dialog_count}.")

# Palette references are local to this screen; convert the old Amber blue/black text and
# surfaces to translucent white while retaining the red semantic for destructive actions.
color_map = {
    "AmberUi.TextDim": "Color.White.copy(alpha = 0.74f)",
    "AmberUi.Text": "Color.White",
    "AmberUi.SurfaceRaised": "Color.White.copy(alpha = 0.15f)",
    "AmberUi.OutlineStrong": "Color.White.copy(alpha = 0.48f)",
    "AmberUi.Outline": "Color.White.copy(alpha = 0.30f)",
    "AmberUi.Surface": "Color.White.copy(alpha = 0.09f)",
    "AmberUi.AccentSoft": "Color.White.copy(alpha = 0.88f)",
    "AmberUi.AccentEdge": "Color.White.copy(alpha = 0.52f)",
    "AmberUi.Accent": "Color.White.copy(alpha = 0.17f)",
    "NuxColors.DarkGray": "Color.White",
    "NuxColors.GrayNeutral": "Color.White.copy(alpha = 0.74f)",
    "NuxColors.SurfaceElevated": "Color.White.copy(alpha = 0.12f)",
    "NuxColors.CardBorder": "Color.White.copy(alpha = 0.30f)",
    "NuxColors.YellowPale": "Color.White.copy(alpha = 0.14f)",
    "NuxColors.Yellow": "Color.White",
}
for old, new in color_map.items():
    mods = mods.replace(old, new)

# 5. The source/category menu must not use emoji glyphs; all categories remain readable
#    and use the app's normal text styling.
for old, new in (
    ("⚡ Optimization", "Оптимизация"),
    ("⚙️ Technology", "Технологии"),
    ("🪄 Magic", "Магия"),
    ("🗺️ Adventure", "Приключения"),
    ("🛠️ Utility", "Утилиты"),
    ("🎨 Decoration", "Декор"),
    ("📜 Quests", "Задания"),
    ("✨ Simplistic", "Минимализм"),
    ("🏛️ Traditional", "Классика"),
    ("🏰 Medieval", "Средневековье"),
    ("🌅 Realistic", "Реалистичные"),
    ("🔮 Fantasy", "Фэнтези"),
    ("🌍 Worldgen", "Генерация мира"),
):
    mods = mods.replace(old, new)

# 6. Fix an earlier patch's missing imports for the collapsing header and reflection animation.
# This is required because the legacy patch added these APIs but did not import them itself.
imports = (
    "androidx.compose.animation.AnimatedVisibility",
    "androidx.compose.animation.fadeIn",
    "androidx.compose.animation.fadeOut",
    "androidx.compose.animation.slideInVertically",
    "androidx.compose.animation.slideOutVertically",
    "androidx.compose.animation.core.tween",
    "androidx.compose.animation.core.rememberInfiniteTransition",
    "androidx.compose.animation.core.infiniteRepeatable",
    "androidx.compose.animation.core.animateFloat",
    "androidx.compose.animation.core.RepeatMode",
    "androidx.compose.animation.core.LinearEasing",
    "androidx.compose.ui.input.nestedscroll.nestedScroll",
    "androidx.compose.ui.input.nestedscroll.NestedScrollConnection",
    "androidx.compose.ui.input.nestedscroll.NestedScrollSource",
    "androidx.compose.ui.geometry.Offset",
    "androidx.compose.ui.platform.LocalDensity",
    "androidx.compose.runtime.mutableFloatStateOf",
    "androidx.compose.ui.draw.drawBehind",
    "androidx.compose.ui.draw.shadow",
    "kotlin.math.abs",
    "kotlinx.coroutines.Dispatchers",
    "kotlinx.coroutines.withContext",
)
for name in imports:
    mods = add_import(mods, name)

# 7. Move directory enumeration and installed-file scans off the Compose main thread.
# Discard late results after the user switches instance/type, preventing stale lists.
old_world_reload = """    // Load available worlds for selected instance
    fun reloadWorlds() {
        val inst = selectedInstance ?: return
        val list = NuxModManager.getInstanceWorlds(context, inst)
        worlds = list
        if (list.isNotEmpty()) {
            if (selectedWorld.isBlank() || list.none { it.folderName == selectedWorld }) {
                selectedWorld = list.first().folderName
            }
        } else {
            selectedWorld = ""
        }
    }

    // Reload installed items
    fun reloadInstalled() {
        val inst = selectedInstance ?: return
        isInstalledLoading = true
        scope.launch {
            val targetWorld = if (activeType == "datapacks") selectedWorld else null
            installedItems = NuxModManager.getInstalledItems(context, inst, activeType, targetWorld)
            isInstalledLoading = false
        }
    }
"""
new_world_reload = """    // Load available worlds off the UI thread; ignore a result for a no-longer-selected instance.
    fun reloadWorlds() {
        val inst = selectedInstance ?: return
        scope.launch {
            val list = withContext(Dispatchers.IO) {
                NuxModManager.getInstanceWorlds(context, inst)
            }
            if (selectedInstance?.id != inst.id) return@launch
            worlds = list
            if (list.isNotEmpty()) {
                if (selectedWorld.isBlank() || list.none { it.folderName == selectedWorld }) {
                    selectedWorld = list.first().folderName
                }
            } else {
                selectedWorld = ""
            }
        }
    }

    // Installed file scanning can touch large folders; keep it off the Compose main thread.
    fun reloadInstalled() {
        val inst = selectedInstance
        if (inst == null) {
            installedItems = emptyList()
            isInstalledLoading = false
            return
        }
        val type = activeType
        val targetWorld = if (type == "datapacks") selectedWorld else null
        isInstalledLoading = true
        scope.launch {
            val result = withContext(Dispatchers.IO) {
                NuxModManager.getInstalledItems(context, inst, type, targetWorld)
            }
            if (selectedInstance?.id != inst.id || activeType != type ||
                (type == "datapacks" && selectedWorld != targetWorld)
            ) return@launch
            installedItems = result
            isInstalledLoading = false
        }
    }
"""
mods = replace_once(mods, old_world_reload, new_world_reload, "background installed/world scans")

# 8. Validate the existing file-key collision fix and preserved install/import handlers.
for token in (
    ".nestedScroll(bountyHeaderScrollConnection)",
    "bountyHeaderVisible",
    "bountyHeaderScrollConnection",
    "modsGlassReflection",
    ".blHomeGlass(RoundedCornerShape(15.dp))",
    "this.blHomeGlass(shape, selected)",
    "items(filteredInstalled, key = { it.originalFilename })",
    "onAdd = { onOpenBrowse(activeType) },",
    "onInstall = { quickInstall(hit) }",
    "onToggle = {",
    "onDelete = { itemToDelete = item }",
    "NuxModManager.getInstalledItems(context, inst, type, targetWorld)",
    "withContext(Dispatchers.IO)",
):
    if token not in mods:
        raise SystemExit("Mods Liquid Glass / bug-fix validation failed: " + token)
if ".amberGlass(" in mods or "0xB8172A3A" in mods or "0xA91A2D3E" in mods:
    raise SystemExit("An old opaque/blue Mods surface remains.")
if "Color(0xEE141414)" in mods:
    raise SystemExit("A legacy opaque dark Mods dialog/card remains.")

# 9. Ensure Mods receives the shared blurred user wallpaper and is included in the glass capture.
liquid_match = re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard)
if liquid_match is None:
    raise SystemExit("Dashboard shared Liquid Glass condition is missing.")
liquid_line = liquid_match.group(0)
if 'currentTab == "mods"' not in liquid_line:
    if 'currentTab == "versions" ||' not in liquid_line:
        raise SystemExit("Cannot safely enable the shared blurred wallpaper capture for Mods.")
    liquid_line = liquid_line.replace(
        'currentTab == "versions" ||',
        'currentTab == "versions" || currentTab == "mods" ||',
        1
    )
dashboard = dashboard[:liquid_match.start()] + liquid_line + dashboard[liquid_match.end():]
if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard:
    raise SystemExit("Mods is outside the shared Home backdrop provider.")
if "R.drawable.bounty_background_secondary" not in dashboard:
    raise SystemExit("The secondary user wallpaper is not configured behind Mods.")
if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard or 'currentTab == "mods"' not in liquid_line:
    raise SystemExit("Mods is not using the shared blurred Home wallpaper backdrop.")
if '"mods" -> ModsScreen(' not in dashboard:
    raise SystemExit("Dashboard is missing the Mods screen route.")

mods_path.write_text(mods, encoding="utf-8")
dashboard_path.write_text(dashboard, encoding="utf-8")

print(
    "BOUNTY Launcher 1.2.01: Mods, resource packs, shaders, modpacks, datapacks and worlds "
    "now use the same white backdrop-sampling Liquid Glass as Home. Toolbar, filters, source "
    "chips, installed/search rows, notices, empty states and dialogs are restyled. Scroll-header "
    "imports are repaired; world and installed-file scans run on Dispatchers.IO and stale "
    "instance/type results are discarded. Existing browse, install, import, update, toggle and "
    "delete callbacks are preserved. No APK was built."
)
