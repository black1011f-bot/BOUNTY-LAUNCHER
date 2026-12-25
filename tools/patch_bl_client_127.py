#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.27 integration patch."""
from pathlib import Path
import base64, shutil
from PIL import Image, ImageFilter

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

# The 1.0.22 patch has extracted the user's original image pack.
# Copy those images into a staging directory and validate them before Android compiles.
# Motion backgrounds are deliberately not packaged; every screen uses static images.
stage=ROOT/".bounty-bg-127"
if stage.exists(): shutil.rmtree(stage)
stage.mkdir(parents=True)
drawable=APP/"src/main/res/drawable-nodpi"
required_images=(
    "bg_home.webp", "bg_fps.webp", "bg_settings.webp",
    "bg_accounts.webp", "bg_mods.webp", "bg_crosshair.webp",
    "bg_download.webp", "bl_game_entry.webp",
)
for name in required_images:
    source=drawable/name
    if not source.is_file() or source.stat().st_size < 1000:
        raise SystemExit("Required bundled BOUNTY image is missing or too small: "+name)
    try:
        with Image.open(source) as image:
            image.verify()
        with Image.open(source) as image:
            image.load()
            min_edge = 32 if name == "bl_game_entry.webp" else 128
            if image.width < min_edge or image.height < min_edge:
                raise ValueError(
                    f"image dimensions are too small ({image.width}x{image.height}; minimum {min_edge}px)"
                )
    except Exception as exc:
        # The account-specific fragment in the repository is incomplete (its RIFF length
        # declares more data than the uploaded fragments contain). Never package a damaged
        # texture or replace it with an unrelated legacy photo: reuse the supplied full-screen
        # home artwork until the original account image is restored.
        if name != "bg_accounts.webp":
            raise SystemExit("Invalid bundled BOUNTY image "+name+": "+str(exc))
        fallback = drawable / "bg_home.webp"
        try:
            with Image.open(fallback) as image:
                image.verify()
            with Image.open(fallback) as image:
                image.load()
                if image.width < 128 or image.height < 128:
                    raise ValueError("the supplied home background is too small")
            shutil.copy2(fallback, source)
            print("WARNING: incomplete supplied accounts background; using the user's full-screen home image instead.")
        except Exception as fallback_error:
            raise SystemExit("Accounts background is damaged and no valid user home background exists: "+str(fallback_error))
    shutil.copy2(source,stage/name)

# Remove MP4 files left by any earlier video-enabled build.
video_dir=APP/"src/main/assets/bounty-backgrounds"
if video_dir.is_dir():
    for video in video_dir.iterdir():
        if video.is_file() and video.suffix.lower() in {".mp4", ".m4v", ".webm"}:
            video.unlink()
    try:
        video_dir.rmdir()
    except OSError:
        pass

# Decode every provided WebP fully and re-encode it as PNG before Android packages it.
# This prevents the old Compose painterResource crash caused by malformed WEBP assets.
def write_png(source, resource_name):
    if not source.is_file():
        raise SystemExit("Missing image source for " + resource_name + ": " + str(source))
    destination=drawable/(resource_name+".png")
    try:
        with Image.open(source) as image:
            image.load()
            image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
            original_size = image.size

            # Keep photographic backgrounds at QHD-class dimensions on Android.
            # Upscaling is done from the original user asset with Lanczos and a
            # restrained edge sharpen; images are never reduced below source size.
            target_edge = 1024 if resource_name == "bl_game_entry" else 2560
            longest_edge = max(image.size)
            if longest_edge < target_edge:
                scale = target_edge / float(longest_edge)
                new_size = (
                    max(1, int(round(image.width * scale))),
                    max(1, int(round(image.height * scale)))
                )
                resampling = getattr(Image, "Resampling", Image).LANCZOS
                image = image.resize(new_size, resampling)
                if resource_name != "bl_game_entry":
                    image = image.filter(ImageFilter.UnsharpMask(
                        radius=1.1, percent=115, threshold=3
                    ))

            image.save(destination, format="PNG", optimize=False, compress_level=4)
            print(
                "BOUNTY HD image " + resource_name + ": " +
                str(original_size[0]) + "x" + str(original_size[1]) + " -> " +
                str(image.width) + "x" + str(image.height)
            )
        with Image.open(destination) as check:
            check.load()
            if check.width < 1 or check.height < 1:
                raise ValueError("empty decoded PNG")
            if resource_name != "bl_game_entry" and max(check.size) < 2560:
                raise ValueError("background was not normalized to QHD-class dimensions")
    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise SystemExit("Could not decode/upscale " + str(source) + ": " + str(exc))

source_map = {
    "bg_home": stage/"bg_home.webp",
    "bg_fps": stage/"bg_fps.webp",
    "bg_settings": stage/"bg_settings.webp",
    "bg_accounts": stage/"bg_accounts.webp",
    "bg_mods": stage/"bg_mods.webp",
    "bg_crosshair": stage/"bg_crosshair.webp",
    "bg_download": stage/"bg_download.webp",
    "bl_game_entry": stage/"bl_game_entry.webp",
    "bl_home_background": stage/"bg_home.webp",
    "bl_loading_background": stage/"bg_download.webp",
}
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
