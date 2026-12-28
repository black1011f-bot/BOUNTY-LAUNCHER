#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.48 follow-up: fix Compose compile errors from patch 150."""
from pathlib import Path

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
        if rel == "ui/screens/BLLaunchExperience.kt" and "Аниме-видео уже рисуется общим слоем DashboardScreen ниже заставки." in source:
            print("BL-Launch splash already uses the shared transparent video background; legacy static-painter change skipped.")
            return
        if rel == "ui/screens/DashboardScreen.kt" and "showAboutDialog" not in source:
            print("Dashboard About dialog state is already absent; no legacy callback change needed.")
            return
        raise SystemExit("No change made to " + rel + "; source anchor may have drifted.")
    path.write_text(updated, encoding="utf-8")

def fix_splash(source: str) -> str:
    # BOUNTY 1.1.0 already uses a transparent splash above DashboardScreen's shared
    # anime video. The legacy static-painter fix must not overwrite that implementation.
    if "Аниме-видео уже рисуется общим слоем DashboardScreen ниже заставки." in source:
        return source
    start_token = "        val splashBackgroundPainter = try {"
    end_token = "        Box(\n            Modifier.fillMaxSize().background("
    start = source.find(start_token)
    end = source.find(end_token, start)
    if start < 0 or end < 0:
        if "painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background)" in source and "val splashBackgroundPainter = try" not in source:
            return source
        raise SystemExit("Could not locate splash painter try/catch block.")
    replacement = """        Image(
            painter = painterResource(com.israadev.nuxlauncher.R.drawable.bl_home_background),
            contentDescription = "Фон BOUNTY CLIENT",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxSize()
        )
"""
    return source[:start] + replacement + source[end:]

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
