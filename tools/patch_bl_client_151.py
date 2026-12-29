#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.48 follow-up: fix Compose compile errors from patch 150."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"

if __import__("os").environ.get("GITHUB_REF_NAME", "") != "bounty-client-release":
    raise SystemExit("Refusing to apply compile fix outside stable BL-Client release branch.")

def edit(rel: str, transform):
    path = JAVA / rel
    if not path.is_file():
        raise SystemExit("Required Kotlin source missing: " + rel)
    source = path.read_text(encoding="utf-8")
    updated = transform(source)
    if updated == source:
        if rel == "ui/screens/BLLaunchExperience.kt" and (
            "Аниме-видео уже рисуется общим слоем DashboardScreen ниже заставки." in source
            or re.search(r"(?m)^\s*val\s+splashBackgroundPainter\s*=\s*try\s*\{", source) is None
        ):
            print("BL-Launch splash no longer contains the legacy try/catch painter; legacy static-painter change skipped.")
            return
        raise SystemExit("No change made to " + rel + "; source anchor may have drifted.")
    path.write_text(updated, encoding="utf-8")

def fix_splash(source: str) -> str:
    # The 1.1.0 and newer shells use a shared transparent splash. Do not inject a
    # legacy still image if the old try/catch painter is no longer present.
    if "Аниме-видео уже рисуется общим слоем DashboardScreen ниже заставки." in source:
        return source

    start_match = re.search(
        r"(?m)^[ \t]*val\s+splashBackgroundPainter\s*=\s*try\s*\{",
        source
    )
    if start_match is None:
        # This compile fix only exists for the old painter variable. An already
        # simplified splash has nothing for this migration to repair.
        return source

    # Find the first full-screen root Box following the painter setup. Older edits
    # changed its modifier formatting, so do not depend on one exact whitespace form.
    box_start = -1
    for candidate in re.finditer(r"(?m)^\s{8}Box\s*\(", source[start_match.end():]):
        absolute = start_match.end() + candidate.start()
        header_end = source.find("{", absolute)
        if header_end < 0:
            continue
        header = source[absolute:header_end]
        if "Modifier.fillMaxSize()" in header or ".fillMaxSize()" in header:
            box_start = absolute
            break
    if box_start < 0:
        raise SystemExit("Found the legacy splash painter but could not locate its full-screen root Box.")

    replacement = """        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background),
            contentDescription = "Фон BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
"""
    return source[:start_match.start()] + replacement + source[box_start:]

def fix_about_callback(source: str) -> str:
    bad = "onOpenAbout = { showAboutDialog = true }"
    count = source.count(bad)
    if count == 0:
        if "showAboutDialog" not in source:
            return source
        raise SystemExit("Unexpected showAboutDialog reference remains in DashboardScreen.")
    return source.replace(bad, "onOpenAbout = {}")

edit("ui/screens/BLLaunchExperience.kt", fix_splash)
edit("ui/screens/DashboardScreen.kt", fix_about_callback)

splash = (JAVA / "ui/screens/BLLaunchExperience.kt").read_text(encoding="utf-8")
dashboard = (JAVA / "ui/screens/DashboardScreen.kt").read_text(encoding="utf-8")
if "val splashBackgroundPainter = try" in splash or "Try catch is not supported around composable" in splash:
    raise SystemExit("Composable painter still wrapped in try/catch.")
if "showAboutDialog" in dashboard:
    raise SystemExit("Unresolved showAboutDialog reference remains.")
if "onOpenAbout = {}" not in dashboard:
    raise SystemExit("Hamburger About callback was not safely initialized.")
print("BOUNTY CLIENT 1.0.48 compile follow-up: Compose painter invocation is direct; undefined About dialog state removed from hamburger callbacks.")
