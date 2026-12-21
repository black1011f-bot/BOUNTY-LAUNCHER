#!/usr/bin/env python3
"""Apply deterministic BL-Client branding to the pinned Fold Craft Launcher source."""
from __future__ import annotations

import re
import sys
from pathlib import Path


def replace_once(path: Path, pattern: str, replacement: str, description: str) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Required upstream file is missing: {path}")
    original = path.read_text(encoding="utf-8")
    updated, count = re.subn(pattern, replacement, original, count=1, flags=re.MULTILINE | re.DOTALL)
    if count == 0:
        if replacement in original:
            return
        raise RuntimeError(f"Could not find expected upstream text for {description} in {path}")
    path.write_text(updated, encoding="utf-8")


def replace_string(path: Path, name: str, value: str, required: bool = False) -> None:
    if not path.is_file():
        return
    escaped = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    pattern = rf'(<string\s+name="{re.escape(name)}"[^>]*>).*?(</string>)'
    original = path.read_text(encoding="utf-8")
    updated, count = re.subn(
        pattern,
        lambda match: match.group(1) + escaped + match.group(2),
        original,
        count=1,
        flags=re.DOTALL,
    )
    if count:
        path.write_text(updated, encoding="utf-8")
    elif required:
        raise RuntimeError(f"Required string {name!r} was not found in {path}")


def main() -> int:
    if len(sys.argv) > 2:
        print("Usage: brand_fcl.py [path-to-FoldCraftLauncher]", file=sys.stderr)
        return 2

    repo = Path(sys.argv[1] if len(sys.argv) == 2 else "third_party/FoldCraftLauncher").resolve()
    app = repo / "FCL"
    if not (app / "build.gradle.kts").is_file():
        raise SystemExit(f"Not a Fold Craft Launcher source tree: {repo}")

    gradle = app / "build.gradle.kts"
    replace_once(gradle, r'applicationId\s*=\s*"com\.tungsten\.fcl"',
                 'applicationId = "com.bountygaming.blclient"', "Android application ID")
    replace_once(gradle, r"versionCode\s*=\s*1353", "versionCode = 1", "Android version code")
    replace_once(gradle, r'versionName\s*=\s*"1\.3\.5\.3"',
                 'versionName = "0.0.0"', "Android version name")

    settings = repo / "settings.gradle.kts"
    replace_once(settings, r'rootProject\.name\s*=\s*"Fold Craft Launcher"',
                 'rootProject.name = "BL-Client"', "Gradle project name")

    resources = app / "src" / "main" / "res"
    values_files = list(resources.glob("values*/strings.xml"))
    if not values_files:
        raise SystemExit("FCL string resources were not found.")
    for strings in values_files:
        replace_string(strings, "app_name", "BL-Client", required=(strings.parent.name == "values"))
        replace_string(strings, "about_launcher", "BL-Client")
        replace_string(strings, "about_developer", "Bounty Gaming")
        replace_string(strings, "splash_title", "Welcome to BL-Client")
        replace_string(strings, "splash_permission_msg",
                       "BL-Client needs storage access to install and manage Minecraft Java Edition files.")
        replace_string(strings, "about_desc",
                       "BL-Client is an unofficial Android launcher for Minecraft: Java Edition, developed by Bounty Gaming. Third-party components retain their original licenses and notices in the source distribution.")

    colors = resources / "values" / "colors.xml"
    replace_once(colors, r'<color\s+name="default_theme_color">.*?</color>',
                 '<color name="default_theme_color">#202020</color>', "default theme color")
    replace_once(colors, r'<color\s+name="default_theme_color_dark">.*?</color>',
                 '<color name="default_theme_color_dark">#000000</color>', "dark theme color")
    replace_once(colors, r'<color\s+name="ui_bg_color">.*?</color>',
                 '<color name="ui_bg_color">#40FFFFFF</color>', "overlay background")
    night_colors = resources / "values-night" / "colors.xml"
    replace_once(night_colors, r'<color\s+name="dialog_background">.*?</color>',
                 '<color name="dialog_background">#181818</color>', "night dialog background")

    game_menu = app / "src" / "main" / "java" / "com" / "tungsten" / "fcl" / "control" / "GameMenu.java"
    replace_once(
        game_menu,
        r'drawerLayout\.setDrawerLockMode\(DrawerLayout\.LOCK_MODE_LOCKED_CLOSED\);',
        'drawerLayout.setDrawerLockMode(DrawerLayout.LOCK_MODE_LOCKED_CLOSED);\n'
        '            drawerLayout.setDrawerLockMode(DrawerLayout.LOCK_MODE_UNLOCKED, GravityCompat.START);',
        "left-edge in-game drawer",
    )

    print("BL-Client branding applied. The pinned upstream source remains in its own submodule.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
