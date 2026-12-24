#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.27 integration patch."""
from pathlib import Path
import base64, shutil
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
CUSTOM = ROOT / "BL-CLIENT-ANDROID/assets"

def read(p):
    if not p.is_file(): raise SystemExit(f"1.0.27 source missing: {p}")
    return p.read_text(encoding="utf-8")
def write(p,s): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(s,encoding="utf-8")
def once(s,a,b,label):
    n=s.count(a)
    if n==0 and b in s: return s
    if n!=1: raise SystemExit(f"{label}: expected 1 anchor, found {n}")
    return s.replace(a,b,1)
def add_import(s,line):
    if line not in s:
        lines=s.splitlines(); i=1
        while i<len(lines) and (lines[i].startswith("import ") or not lines[i].strip()): i+=1
        lines.insert(i,line); s="\n".join(lines)+"\n"
    return s

# Fullscreen user wallpapers, all still images and therefore silent.
stage=ROOT/".bounty-bg-127"
if stage.exists(): shutil.rmtree(stage)
stage.mkdir(parents=True)
groups={
 "bg_home.webp":"user-bg-home-",
 "bg_fps.webp":"user-bg-fps-",
 "bg_settings.webp":"user-bg-settings-",
 "bg_accounts.webp":"user-bg-accounts-",
}
for target,prefix in groups.items():
    files=sorted(CUSTOM.glob(prefix+"*.b64"))
    if not files: raise SystemExit("Missing user background parts: "+prefix)
    raw=b"".join(base64.b64decode(x.read_text(encoding="ascii").strip(),validate=True) for x in files)
    out=stage/target; out.write_bytes(raw)
    try:
        with Image.open(out) as im:
            im.verify()
        with Image.open(out) as im:
            if im.format!="WEBP" or im.width<320 or im.height<180:
                raise ValueError("invalid WEBP dimensions or format")
    except Exception as exc:
        # The account wallpaper is currently incomplete in the repository
        # (its RIFF length header exceeds the decoded data). Keep the known-good
        # account/mods fallback installed by the preceding 1.0.22 patch.
        if target=="bg_accounts.webp":
            out.unlink(missing_ok=True)
            print("Account wallpaper incomplete; preserving existing bundled fallback:", exc)
            continue
        raise SystemExit("Invalid background "+target+": "+str(exc))
logo_source=CUSTOM/"bl_client_icon.webp"
if not logo_source.is_file(): raise SystemExit("Missing bundled BOUNTY logo")
if (stage/"bg_accounts.webp").is_file():
    shutil.copy2(stage/"bg_accounts.webp",stage/"bg_mods.webp")
shutil.copy2(logo_source,stage/"bl_game_entry.webp")
shutil.copy2(stage/"bg_home.webp",stage/"bg_crosshair.webp")
shutil.copy2(stage/"bg_home.webp",stage/"bg_download.webp")
drawable=APP/"src/main/res/drawable-nodpi"; drawable.mkdir(parents=True,exist_ok=True)
for name in (*groups.keys(),"bg_mods.webp","bg_crosshair.webp","bg_download.webp","bl_game_entry.webp"):
    source=stage/name
    if source.is_file():
        shutil.copy2(source,drawable/name)
if not (drawable/"bg_accounts.webp").is_file() or not (drawable/"bg_mods.webp").is_file():
    raise SystemExit("Account/mods fallback resources are missing; refusing to build with broken backgrounds.")
shutil.copy2(stage/"bg_home.webp",drawable/"bl_home_background.webp")
shutil.copy2(stage/"bg_download.webp",drawable/"bl_loading_background.webp")
shutil.rmtree(stage,ignore_errors=True)

# Separate Recording & Streaming route in the three-line menu.
chrome=JAVA/"ui/screens/BLLauncherChrome.kt"; s=read(chrome)
item='    BLQuickNavItem("Запись и стрим", "recording_stream", Icons.Outlined.Videocam),\n'
if item.strip() not in s:
    s=once(s,'    BLQuickNavItem("Настройки", "settings", Icons.Outlined.Settings),',
           item+'    BLQuickNavItem("Настройки", "settings", Icons.Outlined.Settings),',"recording menu item")
route='    "Запись и стрим" -> "recording_stream"\n'
if route.strip() not in s:
    s=once(s,'    "Настройки" -> "settings"\n',route+'    "Настройки" -> "settings"\n',"recording menu route")
s=add_import(s,"import com.israadev.nuxlauncher.ui.i18n.Tr")
s=s.replace('text = item.label,','text = Tr.t(item.label),')
if 'text = Tr.t(item.label),' not in s: raise SystemExit("Menu translation hook failed")
write(chrome,s)

# Route Dashboard to the recording screen instead of the general settings screen.
dash=JAVA/"ui/screens/DashboardScreen.kt"; s=read(dash)
a='''                            "accounts" -> AccountsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenSettings = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            else -> SettingsScreen('''
b='''                            "accounts" -> AccountsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenSettings = { currentTab = "settings" },
                                modifier = Modifier.fillMaxSize()
                            )
                            "recording_stream" -> SettingsScreen(
                                onNavigateBack = { currentTab = "home" },
                                onOpenMods = openMods,
                                onOpenAccounts = { currentTab = "accounts" },
                                onOpenGuiEditor = { currentTab = "gui_editor" },
                                onChangeBackground = { showBgDialog = true },
                                recordingStandalone = true,
                                modifier = Modifier.fillMaxSize()
                            )
                            else -> SettingsScreen('''
s=once(s,a,b,"recording route screen")
# Keep the already-installed fullscreen wallpaper layer; the route gets the settings wallpaper.
write(dash,s)

# General Settings no longer exposes legacy Game, Graphics or Advanced categories.
settings=JAVA/"ui/screens/SettingsScreen.kt"; s=read(settings)
# Upstream SettingsScreen has gained optional parameters since this patch was authored.
# Insert our flag inside this composable signature without relying on unrelated params.
signature_start=s.find("fun SettingsScreen(")
if signature_start < 0: raise SystemExit("SettingsScreen declaration missing")
signature_end=s.find(") {", signature_start)
if signature_end < 0: raise SystemExit("SettingsScreen signature end missing")
signature=s[signature_start:signature_end]
if "recordingStandalone:" not in signature:
    anchor="    modifier: Modifier = Modifier"
    if signature.count(anchor) != 1:
        raise SystemExit("SettingsScreen modifier parameter anchor missing or ambiguous")
    signature=signature.replace(anchor,"    recordingStandalone: Boolean = false,\n"+anchor,1)
    s=s[:signature_start]+signature+s[signature_end:]
# The upstream settings state initializer has changed across source revisions.
# Locate the unique section state declaration and adapt it without assuming its old initializer.
section_lines=[line for line in s.splitlines() if line.strip().startswith("var section by remember")]
if len(section_lines) != 1:
    raise SystemExit(f"settings section state: expected 1 declaration, found {len(section_lines)}")
section_target="    var section by remember(recordingStandalone) { mutableIntStateOf(if (recordingStandalone) 5 else 1) }"
if section_lines[0] != section_target:
    s=s.replace(section_lines[0],section_target,1)
# Category declarations vary slightly between upstream revisions. Replace only
# the categories expression, preserving the surrounding navigation implementation.
categories_start=s.find("    val categories =", signature_start)
chip_nav=s.find("    val chipNav =", categories_start)
if categories_start < 0 or chip_nav < 0:
    raise SystemExit("SettingsScreen category/navigation declarations missing")
categories_code='''    val categories = if (recordingStandalone) {
        listOf(Triple(5, "Запись и стрим", Icons.Outlined.Videocam))
    } else {
        listOf(
            Triple(4, "Rust", Icons.Outlined.Memory),
            Triple(1, "Kontrol", Icons.Outlined.SportsEsports),
            Triple(2, "Tampilan", Icons.Outlined.Image),
            Triple(3, "Tentang", Icons.Outlined.Info)
        )
    }
'''
s=s[:categories_start]+categories_code+s[chip_nav:]
for title in ('Game › Performa','Game › Grafis','Game › Lanjutan'):
    needle=f'SettingsPage("{title}", searching || (section == 0 && gameTab == '
    idx=s.find(needle)
    if idx < 0:
        continue
    end=s.find(' {',idx)
    if end >= 0:
        s=s[:idx]+s[idx:end].replace('searching || (section == 0 && gameTab == ','false && (section == 0 && gameTab == ',1)+s[end:]
recording_old='SettingsPage("Game › Rekam & Streamer", searching || (section == 0 && gameTab == 2)) {'
recording_new='SettingsPage("Game › Rekam & Streamer", recordingStandalone && section == 5) {'
if recording_old in s:
    s=s.replace(recording_old,recording_new,1)
s=s.replace('text = label,\n                        selected = !searching && section == index,',
            'text = Tr.t(label),\n                        selected = !searching && section == index,')
s=s.replace('label = label,\n                        selected = !searching && section == index,',
            'label = Tr.t(label),\n                        selected = !searching && section == index,')
write(settings,s)

# The 2/3/4-finger presets and draggable toolbar from the 1.0.21 patch remain connected.
toolbar=read(JAVA/"ui/screens/ControlEditorToolbar.kt")
editor=read(JAVA/"ui/screens/CustomGuiEditorScreen.kt")
if "onFingerPresets" not in toolbar or "detectDragGesturesAfterLongPress" not in toolbar or "onFingerPresets = { showFingerPresets = true }" not in editor:
    raise SystemExit("Editor toolbar / finger presets integration missing")
if "Movie.decodeByteArray" not in read(JAVA/"ui/control/ControlSkin.kt"):
    raise SystemExit("GIF button renderer is missing")

# Conservative 6 GB profile: 60 FPS target, lower render distance and particles.
gp=JAVA/"core/settings/BLGraphicsPrefs.kt"; g=read(gp)
old='''                totalRamMb < 7000 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 5, simulationDistance = 5, fpsLimit = 60,
                    graphicsPreset = "fast", clouds = "off", particles = 2,
                    smoothLighting = false, entityShadows = false,
                    mipmapLevels = 0, entityDistancePercent = 70,
                    biomeBlendRadius = 0, vsync = false
                )'''
new='''                totalRamMb < 7000 -> BLGraphicsConfig(
                    preset = "auto", renderDistance = 5, simulationDistance = 4, fpsLimit = 60,
                    graphicsPreset = "fast", clouds = "off", particles = 1,
                    smoothLighting = false, entityShadows = false,
                    mipmapLevels = 0, entityDistancePercent = 65,
                    biomeBlendRadius = 0, vsync = false
                )'''
if old in g: g=g.replace(old,new,1)
elif new not in g: raise SystemExit("6 GB profile anchor changed")
write(gp,g)

# Localization in the standard Russian and English dictionaries.
for p,line in [
 (APP/"src/main/assets/bl_en_ui.tsv","Запись и стрим\tRecording & streaming"),
 (APP/"src/main/assets/bl_ru_ui.tsv","Recording & streaming\tЗапись и стрим"),
 (APP/"src/main/assets/lang/ru/01_bl_client_settings.tsv","Recording & streaming\tЗапись и стрим"),
 (APP/"src/main/assets/lang/en/02_bl_client_settings.tsv","Запись и стрим\tRecording & streaming")]:
    if not p.is_file():
        continue
    data=read(p)
    if line not in data.splitlines(): write(p,data.rstrip("\n")+"\n"+line+"\n")

# Preserve the uninstall prompt, shared BL-Client storage and in-app updater already added in 1.0.22.
manifest=read(APP/"src/main/AndroidManifest.xml")
if 'android:hasFragileUserData="true"' not in manifest: raise SystemExit("Android keep-app-data option missing")
if "UpdateSettingsSection()" not in s: raise SystemExit("In-app updater missing")
loc=read(JAVA/"core/storage/DataLocation.kt")
if 'File(Environment.getExternalStorageDirectory(), "BL-Client")' not in loc: raise SystemExit("Persistent BL-Client folder missing")
print("BOUNTY CLIENT 1.0.27 patch applied")
