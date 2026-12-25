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
if not (drawable/"bg_accounts.webp").is_file() and not (stage/"bg_accounts.webp").is_file():
    raise SystemExit("Account wallpaper and fallback resource are both missing.")
if not (drawable/"bg_mods.webp").is_file() and not (stage/"bg_mods.webp").is_file():
    raise SystemExit("Mods wallpaper and fallback resource are both missing.")

# Decode every background fully and re-encode it as PNG before Android packages it.
# The previous build copied WEBP bytes unchanged; a malformed/unsupported bitmap could
# make Compose painterResource throw while the splash screen is composed.
def write_png(source, resource_name):
    if not source.is_file():
        raise SystemExit("Missing image source for " + resource_name + ": " + str(source))
    destination=drawable/(resource_name+".png")
    try:
        with Image.open(source) as image:
            image.load()
            image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
            image.save(destination, format="PNG", optimize=True)
        with Image.open(destination) as check:
            check.load()
            if check.width < 1 or check.height < 1:
                raise ValueError("empty decoded PNG")
    except Exception as exc:
        destination.unlink(missing_ok=True)
        # Some user wallpaper payloads in the current branch are structurally
        # complete WebP files but contain an undecodable VP8 bitstream. Keep the
        # app buildable by using the already bundled BOUNTY wallpaper fallback;
        # never ship the broken bytes into Android resources.
        if resource_name in ("bg_home", "bl_home_background", "bg_crosshair", "bg_download"):
            fallback_candidates = (
                CUSTOM / "bl_home_background.webp",
                CUSTOM / "bl_minecraft_world.webp",
            )
            for fallback in fallback_candidates:
                if not fallback.is_file() or fallback.resolve() == source.resolve():
                    continue
                try:
                    with Image.open(fallback) as image:
                        image.load()
                        image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
                        image.save(destination, format="PNG", optimize=True)
                    with Image.open(destination) as check:
                        check.load()
                    print("Main wallpaper decode failed; retained bundled BOUNTY fallback for " + resource_name + ": " + str(exc))
                    return
                except Exception:
                    destination.unlink(missing_ok=True)
        raise SystemExit("Could not decode/re-encode " + str(source) + ": " + str(exc))

source_map = {
    "bg_home": stage/"bg_home.webp",
    "bg_fps": stage/"bg_fps.webp",
    "bg_settings": stage/"bg_settings.webp",
    "bg_accounts": stage/"bg_accounts.webp" if (stage/"bg_accounts.webp").is_file() else drawable/"bg_accounts.webp",
    "bg_mods": stage/"bg_mods.webp" if (stage/"bg_mods.webp").is_file() else drawable/"bg_mods.webp",
    "bg_crosshair": stage/"bg_crosshair.webp",
    "bg_download": stage/"bg_download.webp",
    "bl_game_entry": stage/"bl_game_entry.webp",
    "bl_home_background": stage/"bg_home.webp",
    "bl_loading_background": stage/"bg_download.webp",
}
# Aliases retain the original drawable IDs used by the Kotlin screens.
shutil.copy2(stage/"bg_home.webp",stage/"bg_crosshair.webp")
shutil.copy2(stage/"bg_home.webp",stage/"bg_download.webp")
for resource_name, source in source_map.items():
    write_png(source,resource_name)
    (drawable/(resource_name+".webp")).unlink(missing_ok=True)
shutil.rmtree(stage,ignore_errors=True)

# Keep the stable upstream settings navigation unchanged in 1.0.27.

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
s=read(JAVA/"ui/screens/SettingsScreen.kt")
if "UpdateSettingsSection()" not in s: raise SystemExit("In-app updater missing")
loc=read(JAVA/"core/storage/DataLocation.kt")
if 'File(Environment.getExternalStorageDirectory(), "BL-Client")' not in loc: raise SystemExit("Persistent BL-Client folder missing")
print("BOUNTY CLIENT 1.0.27 patch applied")
