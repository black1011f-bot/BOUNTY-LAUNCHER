#!/usr/bin/env python3
"""Apply deterministic BL-Client 0.0.1 branding and first-run improvements."""
from __future__ import annotations

import re
import shutil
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


def set_string(path: Path, name: str, value: str, required: bool = False) -> None:
    """Replace an Android string resource or add it when a locale lacks it."""
    if not path.is_file():
        if required:
            raise FileNotFoundError(path)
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
    if count == 0:
        if required and "</resources>" not in original:
            raise RuntimeError(f"Cannot add required string {name!r} to {path}")
        if "</resources>" not in original:
            return
        updated = original.replace(
            "</resources>",
            f'    <string name="{name}">{escaped}</string>\n</resources>',
            1,
        )
    path.write_text(updated, encoding="utf-8")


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
    replace_once(gradle, r"versionCode\s*=\s*1353", "versionCode = 2", "Android version code")
    replace_once(gradle, r'versionName\s*=\s*"1\.3\.5\.3"',
                 'versionName = "0.0.1"', "Android version name")

    settings = repo / "settings.gradle.kts"
    replace_once(settings, r'rootProject\.name\s*=\s*"Fold Craft Launcher"',
                 'rootProject.name = "BL-Client"', "Gradle project name")

    # Use the exact Bounty Launcher icon already supplied by the user.
    source_icon = Path(__file__).resolve().parents[1] / "branding" / "bounty_launcher_user.webp"
    if not source_icon.is_file():
        raise FileNotFoundError(f"BL-Client source icon is missing: {source_icon}")
    icon_resources = app / "src" / "main" / "res"
    icon_targets = [
        icon_resources / "mipmap" / "ic_launcher.webp",
        icon_resources / "mipmap-mdpi" / "ic_launcher_foreground.webp",
        icon_resources / "mipmap-hdpi" / "ic_launcher_foreground.webp",
        icon_resources / "mipmap-xhdpi" / "ic_launcher_foreground.webp",
        icon_resources / "mipmap-xxhdpi" / "ic_launcher_foreground.webp",
        icon_resources / "mipmap-xxxhdpi" / "ic_launcher_foreground.webp",
    ]
    for target in icon_targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_icon, target)
    print(f"Applied user-supplied Bounty Launcher icon from {source_icon.name}.")

    resources = app / "src" / "main" / "res"
    values_files = list(resources.glob("values*/strings.xml"))
    if not values_files:
        raise SystemExit("FCL string resources were not found.")
    for strings in values_files:
        set_string(strings, "app_name", "BL-Client", required=(strings.parent.name == "values"))
        set_string(strings, "about_launcher", "BL-Client")
        set_string(strings, "about_developer", "Bounty Gaming")
        set_string(strings, "splash_title", "Welcome to BL-Client")
        set_string(strings, "splash_permission_msg",
                   "BL-Client needs storage access to install and manage Minecraft Java Edition files.")
        set_string(strings, "about_desc",
                   "BL-Client is an unofficial Android launcher for Minecraft: Java Edition, developed by Bounty Gaming. Third-party components retain their original licenses and notices in the source distribution.")

    # Localized first-run walkthrough and controller setup help.
    ru = resources / "values-ru" / "strings.xml"
    ru_guides = {
        "splash_title": "Добро пожаловать в BL-Client",
        "guide_account": "Здесь можно добавить аккаунт для входа в Minecraft Java Edition.",
        "guide_version_card": "Нажми на карточку версии, чтобы выбрать или установить нужную версию Minecraft.",
        "guide_start": "Когда версия установлена и выбрана, нажми «Играть».",
        "guide_manage": "Здесь находятся настройки игры, моды, сохранения и ресурсы.",
        "guide_download": "Здесь можно загружать версии игры и совместимые дополнения.",
        "guide_controller": "Настраивай экранные кнопки: перемещай их, меняй размер и прозрачность. Во время игры панель управления открывается свайпом от левого края.",
        "guide_multiplayer": "Здесь находятся функции сетевой игры.",
    }
    for key, value in ru_guides.items():
        set_string(ru, key, value)

    # Keep a one-time, in-game hint so the left-edge drawer is discoverable.
    jvm_activity = app / "src" / "main" / "java" / "com" / "tungsten" / "fcl" / "activity" / "JVMActivity.java"
    replacement = (
        "        setContentView(R.layout.activity_jvm);\n"
        "\n"
        "        if (menuType == MenuType.GAME && !getSharedPreferences(\"BLClient\", Context.MODE_PRIVATE)\n"
        "                .getBoolean(\"left_overlay_tip_shown\", false)) {\n"
        "            getWindow().getDecorView().postDelayed(() -> {\n"
        "                if (isFinishing() || isDestroyed()) return;\n"
        "                android.widget.Toast.makeText(\n"
        "                        JVMActivity.this,\n"
        "                        \"BL-Client: проведи пальцем от левого края экрана к центру, чтобы открыть меню. Свайп обратно влево — закрыть. Управление можно редактировать внутри меню.\",\n"
        "                        android.widget.Toast.LENGTH_LONG\n"
        "                ).show();\n"
        "                getSharedPreferences(\"BLClient\", Context.MODE_PRIVATE).edit()\n"
        "                        .putBoolean(\"left_overlay_tip_shown\", true)\n"
        "                        .apply();\n"
        "            }, 2500L);\n"
        "        }"
    )
    replace_once(
        jvm_activity,
        r'(?m)^        setContentView\(R\.layout\.activity_jvm\);$',
        replacement,
        "one-time left-edge overlay tip",
    )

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

    print("BL-Client 0.0.1 branding and first-run improvements applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
