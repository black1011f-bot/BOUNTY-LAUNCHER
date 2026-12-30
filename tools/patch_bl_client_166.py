#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0: scroll-entry motion for every scrollable section except Controls."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def add_import(path: Path, package: str) -> None:
    if not path.is_file():
        raise SystemExit(f"Missing Kotlin source while adding {package}: {path}")
    text = path.read_text(encoding="utf-8")
    line = "import " + package
    if line not in text:
        first = text.find("\n")
        if first < 0:
            raise SystemExit(f"Invalid Kotlin source: {path}")
        text = text[:first + 1] + "\n" + line + "\n" + text[first + 1:]
        path.write_text(text, encoding="utf-8")

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    if not path.is_file():
        raise SystemExit(f"{label}: missing {path}")
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count == 0 and new in text:
        return
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count} in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

def replace_in_function(path: Path, marker: str, next_marker: str, old: str, new: str, label: str) -> None:
    if not path.is_file():
        raise SystemExit(f"{label}: missing {path}")
    text = path.read_text(encoding="utf-8")
    start = text.find(marker)
    if start < 0:
        raise SystemExit(f"{label}: missing function marker {marker}")
    end = text.find(next_marker, start + len(marker))
    if end < 0:
        end = len(text)
    scope = text[start:end]
    count = scope.count(old)
    if count == 0 and new in scope:
        return
    if count == 0:
        raise SystemExit(f"{label}: no function-local anchor found")
    # Prefer the first (outermost) matching container. Some row composables have
    # a second nested action container with the same shape; animating the wrapper
    # only avoids nested/doubled reveal effects.
    scope = scope.replace(old, new, 1)
    path.write_text(text[:start] + scope + text[end:], encoding="utf-8")

# Shared viewport-aware fade/slide. Cards are hidden only until their bounds first enter
# the visible window; after the first reveal they stay visible while scrolling back up.
component = JAVA / "ui/components/BLScrollReveal.kt"
component.parent.mkdir(parents=True, exist_ok=True)
component.write_text("""package com.israadev.nuxlauncher.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.boundsInWindow
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.dp

/**
 * Reveals each card the first time it enters the visible screen area while scrolling.
 * The state is one-way so scrolling upward never makes already-read content disappear.
 */
@Composable
fun Modifier.blScrollReveal(enabled: Boolean = true): Modifier {
    if (!enabled) return this
    val configuration = LocalConfiguration.current
    val density = LocalDensity.current
    val topLimit = with(density) { 56.dp.toPx() }
    val bottomLimit = with(density) { (configuration.screenHeightDp.dp - 36.dp).toPx() }
    var revealed by remember { mutableStateOf(false) }
    val alpha by animateFloatAsState(
        targetValue = if (revealed) 1f else 0f,
        animationSpec = tween(durationMillis = 300),
        label = "bounty-scroll-reveal-alpha"
    )
    val travel by animateFloatAsState(
        targetValue = if (revealed) 0f else 18f,
        animationSpec = tween(durationMillis = 340),
        label = "bounty-scroll-reveal-offset"
    )
    return this
        .onGloballyPositioned { coordinates ->
            if (!revealed) {
                val bounds = coordinates.boundsInWindow()
                if (bounds.bottom > topLimit && bounds.top < bottomLimit) {
                    revealed = true
                }
            }
        }
        .graphicsLayer {
            this.alpha = alpha
            translationY = travel
            val scale = 0.985f + 0.015f * alpha
            scaleX = scale
            scaleY = scale
        }
}
""", encoding="utf-8")

component_import = "com.israadev.nuxlauncher.ui.components.blScrollReveal"

# Install the BOUNTY Russian-first translator and dictionaries into the actual Android app.
# The upstream Tr.kt defaults to the system language and has no Russian locale.
localization_source = ROOT / "BL-CLIENT-ANDROID/Tr.kt"
localization_target = JAVA / "ui/i18n/Tr.kt"
if not localization_source.is_file():
    raise SystemExit("The BOUNTY Russian translator source is missing.")
localization_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(localization_source, localization_target)

assets = APP / "src/main/assets"
assets.mkdir(parents=True, exist_ok=True)
for source_rel, target_rel in (
    ("BL-CLIENT-ANDROID/assets/bl_ru_ui.tsv", "bl_ru_ui.tsv"),
    ("BL-CLIENT-ANDROID/assets/bl_en_ui.tsv", "bl_en_ui.tsv"),
):
    source = ROOT / source_rel
    if not source.is_file():
        raise SystemExit(f"Required BOUNTY language phrase dictionary is missing: {source_rel}")
    shutil.copy2(source, assets / target_rel)

for source_rel, target_rel in (
    ("BL-CLIENT-ANDROID/assets/lang/ru/01_bl_client_settings.tsv", "lang/ru/01_bl_client_settings.tsv"),
    ("BL-CLIENT-ANDROID/assets/lang/en/02_bl_client_settings.tsv", "lang/en/02_bl_client_settings.tsv"),
):
    source = ROOT / source_rel
    if not source.is_file():
        raise SystemExit(f"Required BOUNTY settings dictionary is missing: {source_rel}")
    target = assets / target_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# Guard the actual default: all fresh installations begin in Russian.
translator = localization_target.read_text(encoding="utf-8")
if 'const val DEFAULT_CHOICE = RU' not in translator:
    raise SystemExit("Bounty translator does not select Russian by default.")
if 'loadFlat(context, "bl_ru_ui.tsv")' not in translator:
    raise SystemExit("English-to-Russian phrase dictionary is not connected.")
print("BOUNTY CLIENT 1.2.0: Russian-first localization and all required dictionaries installed.")

# The version screen now has one scroll container for heading, filters and cards.
# Remove the earlier eager AnimatedVisibility wrapper; reveal each card on viewport entry.
versions = JAVA / "ui/screens/BLVersionsScreen.kt"
add_import(versions, component_import)
old_versions_list = """                else -> Column(
                    modifier = Modifier.fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    filtered.forEach { instance ->
                        AnimatedVisibility(
                            visible = true,
                            enter = fadeIn(tween(240)) + slideInVertically(tween(260)) { it / 12 }
                        ) {
                            BLVVersionCard(
                                instance = instance,
                                selected = instance.id == selectedId,
                                onSelect = { onSelect(instance) },
                                onEdit = { onEdit(instance) },
                                onPlay = { onPlay(instance) },
                                onDelete = { onDelete(instance) }
                            )
                        }
                    }
                }"""
new_versions_list = """                else -> Column(
                    modifier = Modifier.fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    filtered.forEach { instance ->
                        Box(Modifier.fillMaxWidth().blScrollReveal()) {
                            BLVVersionCard(
                                instance = instance,
                                selected = instance.id == selectedId,
                                onSelect = { onSelect(instance) },
                                onEdit = { onEdit(instance) },
                                onPlay = { onPlay(instance) },
                                onDelete = { onDelete(instance) }
                            )
                        }
                    }
                }"""
replace_once(versions, old_versions_list, new_versions_list, "restore real viewport-based versions card entrances")

# Dedicated screen sections: animate cards as they enter the scroll viewport.
fps = JAVA / "ui/screens/BLFpsSettingsScreen.kt"
add_import(fps, component_import)
f = fps.read_text(encoding="utf-8")
f_old = ".blFpsGlass(shape).padding(13.dp)"
f_new = ".blFpsGlass(shape).blScrollReveal().padding(13.dp)"
f_home_old = ".blHomeGlass(shape).padding(13.dp)"
f_home_new = ".blHomeGlass(shape).blScrollReveal().padding(13.dp)"
if f_old in f:
    f = f.replace(f_old, f_new)
    fps.write_text(f, encoding="utf-8")
elif f_home_old in f:
    # Current BOUNTY FPS cards use the shared Home Liquid Glass helper, not legacy blFpsGlass.
    f = f.replace(f_home_old, f_home_new)
    fps.write_text(f, encoding="utf-8")
elif f_new not in f and f_home_new not in f:
    print("FPS scroll-reveal diagnostic: current generated card surface lines:")
    for line_number, line in enumerate(f.splitlines(), 1):
        if any(token in line for token in ("Glass", "glass", "background(", "fillMaxWidth()", "Column(")):
            print(f"{line_number}: {line.strip()}")
    raise SystemExit("Could not attach scroll reveal to FPS settings cards; inspect generated source lines above.")

graphics = JAVA / "ui/screens/BLGraphicsSettingsScreen.kt"
add_import(graphics, component_import)
g = graphics.read_text(encoding="utf-8")
g_old = ".blLiquidGlass(RoundedCornerShape(16.dp)).padding(13.dp)"
g_new = ".blLiquidGlass(RoundedCornerShape(16.dp)).blScrollReveal().padding(13.dp)"
if g_old in g:
    g = g.replace(g_old, g_new)
    graphics.write_text(g, encoding="utf-8")
elif g_new not in g:
    raise SystemExit("Could not attach scroll reveal to graphics settings cards.")

features = JAVA / "ui/screens/BLFeaturesScreen.kt"
add_import(features, component_import)
replace_in_function(
    features,
    "private fun GlassCard(",
    "@Composable\nprivate fun FeatureToggleCard",
    ".padding(13.dp),",
    ".blScrollReveal()\n            .padding(13.dp),",
    "feature cards scroll reveal"
)

textures = JAVA / "ui/screens/BLTexturesScreen.kt"
add_import(textures, component_import)
t = textures.read_text(encoding="utf-8")
t_old = ".blLiquidGlass(shape).padding("
t_new = ".blLiquidGlass(shape).blScrollReveal().padding("
if t_old in t:
    t = t.replace(t_old, t_new)
    textures.write_text(t, encoding="utf-8")
elif t_new not in t:
    raise SystemExit("Could not attach scroll reveal to texture cards.")

themes = JAVA / "ui/screens/BLThemesScreen.kt"
add_import(themes, component_import)
th = themes.read_text(encoding="utf-8")
th_old = ".blLiquidGlass(shape).padding("
th_new = ".blLiquidGlass(shape).blScrollReveal().padding("
if th_old in th:
    th = th.replace(th_old, th_new)
th_old2 = ".border(1.dp, Color(0xFF343C46), shape).padding(13.dp)"
th_new2 = ".border(1.dp, Color(0xFF343C46), shape).blScrollReveal().padding(13.dp)"
if th_old2 in th:
    th = th.replace(th_old2, th_new2, 1)
themes.write_text(th, encoding="utf-8")

crosshair = JAVA / "ui/screens/BLCrosshairSettingsScreen.kt"
add_import(crosshair, component_import)
ch = crosshair.read_text(encoding="utf-8")
ch_old = ".clip(panel).background(Color(0xFF15171B)).padding(14.dp)"
ch_new = ".clip(panel).background(Color(0xFF15171B)).blScrollReveal().padding(14.dp)"
if ch_old in ch:
    ch = ch.replace(ch_old, ch_new)
crosshair.write_text(ch, encoding="utf-8")

# The top-level home version list already uses LazyColumn. Animate each visible row there too.
home = JAVA / "ui/screens/BLHomeScene.kt"
add_import(home, component_import)
h = home.read_text(encoding="utf-8")
h_old = """                            HomeInstalledVersionRow(
                                instance = installed,"""
h_new = """                            Box(Modifier.fillMaxWidth().blScrollReveal()) {
                            HomeInstalledVersionRow(
                                instance = installed,"""
if h_old in h:
    h = h.replace(h_old, h_new, 1)
    h_end = """                                onClick = { onSelectInstance(installed) }
                            )
                        }"""
    h_new_end = """                                onClick = { onSelectInstance(installed) }
                            )
                            }
                        }"""
    if h_end not in h:
        raise SystemExit("Could not close the home version row scroll-reveal wrapper.")
    h = h.replace(h_end, h_new_end, 1)
home.write_text(h, encoding="utf-8")

# Account list and account detail cards.
accounts = JAVA / "ui/screens/AccountsScreen.kt"
add_import(accounts, component_import)
replace_in_function(
    accounts, "private fun AccountListCard(", "/** Kartu detail akun aktif",
    ".fillMaxWidth()\n            .clip(shape)",
    ".fillMaxWidth()\n            .blScrollReveal()\n            .clip(shape)",
    "account list card scroll reveal"
)
replace_in_function(
    accounts, "private fun AccountDetailCard(", "@Composable\nprivate fun AccountInfoRow",
    "modifier = modifier\n            .clip(shape)",
    "modifier = modifier.blScrollReveal()\n            .clip(shape)",
    "account detail card scroll reveal"
)

# Settings pages/groups scroll into view; this does not touch the Control Editor screen.
settings = JAVA / "ui/screens/SettingsScreen.kt"
add_import(settings, component_import)
replace_once(
    settings,
    """    if (LocalSettingsFilter.current != null) {
        Column(content = content)
    } else {
        AmberSectionLabel(label)
        AmberCard(content = content)
    }""",
    """    Box(Modifier.fillMaxWidth().blScrollReveal()) {
        if (LocalSettingsFilter.current != null) {
            Column(content = content)
        } else {
            Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
                AmberSectionLabel(label)
                AmberCard(content = content)
            }
        }
    }""",
    "settings group scroll reveal"
)

# Mod and content rows enter smoothly as the results list is scrolled.
mods = JAVA / "ui/screens/ModsScreen.kt"
add_import(mods, component_import)
replace_in_function(
    mods, "private fun InstalledItemRow(", "/** Kartu hasil pencarian Modrinth",
    ".fillMaxWidth()\n            .clip(shape)",
    ".fillMaxWidth()\n            .blScrollReveal()\n            .clip(shape)",
    "installed content row scroll reveal"
)
replace_in_function(
    mods, "private fun ModrinthHitRow(", "@Composable\nprivate fun",
    ".fillMaxWidth()\n            .clip(shape)",
    ".fillMaxWidth()\n            .blScrollReveal()\n            .clip(shape)",
    "Modrinth result row scroll reveal"
)

# New-instance version choices also reveal as the user scrolls.
create_instance = JAVA / "ui/screens/CreateInstanceScreen.kt"
add_import(create_instance, component_import)
replace_in_function(
    create_instance, "private fun CiVersionCard(", "@Composable\nprivate fun CiLoaderRow",
    ".fillMaxWidth()\n            .clip(shape)",
    ".fillMaxWidth()\n            .blScrollReveal()\n            .clip(shape)",
    "create-instance version card scroll reveal"
)

# Fail closed on the explicit exception: no scroll-reveal was inserted into the control editor.
control_editor = JAVA / "ui/screens/CustomGuiEditorScreen.kt"
if control_editor.is_file() and "blScrollReveal" in control_editor.read_text(encoding="utf-8"):
    raise SystemExit("The Control Editor must remain free of scroll-entry animations.")

print("BOUNTY CLIENT 1.2.0: viewport-based scroll reveal applied to versions, home, FPS, graphics, features, textures, themes, crosshair, accounts, settings, mods and instance creation. Control Editor excluded.")
