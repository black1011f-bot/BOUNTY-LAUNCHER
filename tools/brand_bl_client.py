#!/usr/bin/env python3
"""Brand the pinned LeviLaunchroid Android Bedrock client as BL Client."""
from __future__ import annotations

import math
import re
import shutil
import sys
import wave
from pathlib import Path

from PIL import Image

def require_replace(text: str, old: str, new: str, label: str, count: int = 1) -> str:
    hits = text.count(old)
    if hits < count:
        raise RuntimeError(f"{label}: expected at least {count} match(es), found {hits}")
    return text.replace(old, new, count)

def replace_string(path: Path, key: str, value: str, add_if_missing: bool = True) -> None:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(r'(<string\s+name="' + re.escape(key) + r'"\s*>)(.*?)(</string>)', re.S)
    if pattern.search(text):
        text = pattern.sub(lambda m: m.group(1) + value + m.group(3), text, count=1)
    elif add_if_missing:
        closing = text.rfind("</resources>")
        if closing < 0:
            raise RuntimeError(f"Missing </resources> in {path}")
        text = text[:closing] + f'    <string name="{key}">{value}</string>\n' + text[closing:]
    path.write_text(text, encoding="utf-8")

def update_colors(root: Path) -> None:
    # Strict monochrome BL Client palette: black surfaces, white accents, grey borders.
    palette = {
        "primary": "#F5F5F5", "on_primary": "#08090B",
        "secondary": "#D8DCE2", "on_secondary": "#08090B",
        "primary_container": "#30343A", "on_primary_container": "#FFFFFF",
        "tertiary": "#FFFFFF", "on_tertiary": "#08090B",
        "background": "#08090B", "surface": "#111419",
        "surface_variant": "#20242A", "on_background": "#F5F5F5",
        "on_surface": "#F5F5F5", "on_surface_variant": "#C5CAD1",
        "outline": "#555B64", "divider": "#30353D",
        "text_primary": "#F5F5F5", "text_secondary": "#AEB4BD",
        "accent_text": "#FFFFFF", "ui_heading": "#FFFFFF",
        "ui_muted": "#AEB4BD", "ui_segment": "#E8EAED",
        "ui_default": "#1A1E24", "ui_border": "#454B54",
        "ui_input": "#20242A", "ui_strip": "#14181D",
        "ui_card_surface": "#15191F", "ui_card_stroke": "#343A43",
        "ui_inner_card_stroke": "#414751", "glow_green": "#BFC4CC",
        "glow_cyan": "#DDE1E7", "error": "#D0D4DA",
        "ui_danger": "#D0D4DA", "ui_danger_soft": "#292D33",
        "ui_warning_soft": "#292D33", "ui_warning": "#E0E3E8"
    }
    for path in (root / "app/src/main/res").glob("values*/**/*.xml"):
        if "colors" not in path.name:
            continue
        text = path.read_text(encoding="utf-8")
        for key, value in palette.items():
            text = re.sub(
                r'(<color\s+name="' + re.escape(key) + r'"\s*>).*?(</color>)',
                lambda m, v=value: m.group(1) + v + m.group(2),
                text,
                count=1,
                flags=re.S
            )
        path.write_text(text, encoding="utf-8")

def copy_brand_icons(client: Path, repo_root: Path) -> None:
    resources = repo_root / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi"
    app_icon = resources / "bounty_launcher_user.webp"
    overlay_icon = resources / "bl_overlay_user.webp"
    if not app_icon.is_file() or not overlay_icon.is_file():
        raise RuntimeError("The two BL user-provided icon files are missing from the repository.")

    drawable = client / "app/src/main/res/drawable-nodpi"
    drawable.mkdir(parents=True, exist_ok=True)
    shutil.copy2(app_icon, drawable / "bl_launcher_brand.webp")
    shutil.copy2(overlay_icon, drawable / "bl_overlay_user.webp")

    image = Image.open(app_icon).convert("RGBA")
    sizes = {"mipmap-mdpi": 48, "mipmap-hdpi": 72, "mipmap-xhdpi": 96,
             "mipmap-xxhdpi": 144, "mipmap-xxxhdpi": 192}
    for folder, side in sizes.items():
        dest = client / "app/src/main/res" / folder
        dest.mkdir(parents=True, exist_ok=True)
        image.resize((side, side), Image.Resampling.LANCZOS).save(dest / "ic_launcher.png")

    adaptive = client / "app/src/main/res/mipmap-anydpi-v26"
    adaptive.mkdir(parents=True, exist_ok=True)
    for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
        path = adaptive / name
        if path.exists():
            text = path.read_text(encoding="utf-8")
            text = text.replace("@drawable/ic_leaf_logo_mono", "@drawable/bl_launcher_brand")
            text = text.replace("@drawable/ic_leaf_logo", "@drawable/bl_launcher_brand")
            text = text.replace('android:inset="26.0%"', 'android:inset="10.0%"')
            path.write_text(text, encoding="utf-8")

def patch_gradle(client: Path) -> None:
    path = client / "app/build.gradle"
    text = path.read_text(encoding="utf-8")
    text = require_replace(text, 'applicationId "org.levimc.launcher"',
                           'applicationId "com.bountygaming.launchermobile.v2"', "applicationId")
    text = require_replace(text, "versionCode getVersionCodeByTimestamp()", "versionCode 30", "versionCode")
    text = require_replace(text, "versionName getGitTag()", 'versionName "3.0"', "versionName")
    text = require_replace(
        text,
        "android {\n    namespace 'org.levimc.launcher'",
        """android {
    signingConfigs {
        blClientStable {
            storeFile file(System.getProperty('user.home') + '/.android/debug.keystore')
            storePassword 'android'
            keyAlias 'androiddebugkey'
            keyPassword 'android'
        }
    }
    namespace 'org.levimc.launcher'""",
        "stable signing config"
    )
    text = require_replace(
        text,
        "        debug {\n            debuggable false",
        "        debug {\n            debuggable false\n            signingConfig signingConfigs.blClientStable",
        "debug signing assignment"
    )
    path.write_text(text, encoding="utf-8")

def patch_strings(client: Path) -> None:
    en = client / "app/src/main/res/values/strings.xml"
    ru = client / "app/src/main/res/values-ru/strings.xml"
    replacements_en = {
        "app_name": "BL Client",
        "about_title": "About BL Client",
        "about_page_title": "About BL Client",
        "copyright": "© Bounty Gaming.",
        "about_footer_github": "",
        "settings_desc": "BL Client settings",
        "eula_title": "BL Client License Agreement",
        "eula_message": "<b>Welcome to BL Client</b>\\n\\nBL Client is an unofficial Android client for Minecraft Bedrock, built on open-source components.\\n\\n• Use a licensed copy of Minecraft.\\n• Native modules and gameplay modifications are intended for offline worlds or environments where you have permission.\\n• Check mod compatibility with your selected game version.\\n• BL Client is not affiliated with Mojang or Microsoft.",
    }
    replacements_ru = {
        "app_name": "BL Client",
        "about_title": "О BL Client",
        "about_page_title": "О BL Client",
        "copyright": "© Bounty Gaming.",
        "about_footer_github": "",
        "settings_desc": "Настройки BL Client",
        "eula_title": "Лицензионное соглашение BL Client",
        "eula_message": "<b>Добро пожаловать в BL Client</b>\\n\\nBL Client — неофициальный Android-клиент Minecraft Bedrock на базе открытых проектов.\\n\\n• Используй лицензионную копию Minecraft.\\n• Нативные модули и игровые модификации предназначены для одиночных миров или сред, где у тебя есть разрешение.\\n• Проверяй совместимость модов с выбранной версией игры.\\n• BL Client не связан с Mojang или Microsoft.",
    }
    for path, values in ((en, replacements_en), (ru, replacements_ru)):
        for key, value in values.items():
            replace_string(path, key, value)
    # Replace the upstream credits screen with a BL Client-only page.
    about = client / "app/src/main/java/org/levimc/launcher/ui/activities/AboutActivity.java"
    about_text = about.read_text(encoding="utf-8")
    old_about = "        setContentView(R.layout.activity_about);\n        setActiveNavTab(R.id.nav_tab_about);\n        setupLinks();\n        styleActions();\n        loadAvatars();"
    new_about = "        setContentView(R.layout.activity_about);\n        setActiveNavTab(R.id.nav_tab_about);\n        findViewById(R.id.about_overview_panel).setVisibility(View.GONE);\n        findViewById(R.id.about_secondary_columns).setVisibility(View.GONE);\n        android.widget.LinearLayout root = findViewById(R.id.about_root);\n        android.widget.TextView body = new android.widget.TextView(this);\n        body.setText(R.string.bl_client_about_body);\n        body.setTextColor(org.levimc.launcher.ui.widget.UiKit.heading(this));\n        body.setTextSize(15);\n        body.setLineSpacing(0, 1.18f);\n        body.setPadding(0, (int) (18 * getResources().getDisplayMetrics().density), 0, 0);\n        root.addView(body, new android.widget.LinearLayout.LayoutParams(android.widget.LinearLayout.LayoutParams.MATCH_PARENT, android.widget.LinearLayout.LayoutParams.WRAP_CONTENT));"
    about_text = require_replace(about_text, old_about, new_about, "BL-only About screen")
    about.write_text(about_text, encoding="utf-8")

    replace_string(client / "app/src/main/res/values/strings_ui_misc.xml",
                   "misc_about_subtitle",
                   "BL Client — a customized Android launcher for Minecraft Bedrock.")
    replace_string(client / "app/src/main/res/values-ru/strings_updates.xml",
                   "misc_about_subtitle",
                   "BL Client — лаунчер Minecraft Bedrock для Android.")

    added_en = {
        "bl_client_about_body": "BL Client\\n\\nDeveloper: Bounty Gaming\\nMinecraft Bedrock client for Android.\\n\\nLauncher features, settings and game tools in one app.",
        "bl_client_core": "BL CORE",
        "bl_client_packs": "BL PACKS",
        "bl_client_core_title": "BL Client Core",
        "bl_client_core_ready": "BedrockTools is installed in the selected Android profile. Its modules are available in the in-game BL menu.",
        "bl_client_core_error": "Could not prepare BedrockTools: %1$s",
        "bl_client_core_version_unsupported": "BedrockTools 1.5.18 supports Minecraft 1.26.71.* only. Selected: %1$s. Starting without native modules.",
        "bl_client_core_install_unavailable": "Could not prepare the native modules for this game profile.",
        "bl_client_core_installed": "BedrockTools installed. Opening BL module menu...",
        "bl_client_packs_title": "BL Client resource packs",
        "bl_client_pack_hd": "BL HD Voxel Textures 512x",
        "bl_client_pack_skins": "BL Skin Collection",
        "bl_client_pack_success": "Imported: %1$s",
        "bl_client_pack_error": "Pack import failed: %1$s",
        "bl_minecraft_status_checking": "CHECKING MINECRAFT...",
        "bl_minecraft_status_installed": "MINECRAFT FOUND · READY",
        "bl_minecraft_status_missing": "MINECRAFT NOT FOUND · INSTALL NEEDED",
        "bl_minecraft_status_unverified": "GAME FOUND · INSTALL SOURCE NOT SUPPORTED",
    }
    added_ru = {
        "bl_client_about_body": "BL Client\\n\\nРазработчик: Bounty Gaming\\nКлиент Minecraft Bedrock для Android.\\n\\nФункции лаунчера, настройки и игровые инструменты в одном приложении.",
        "bl_client_core": "BL CORE",
        "bl_client_packs": "BL PACKS",
        "bl_client_core_title": "Модуль BL Client",
        "bl_client_core_ready": "BedrockTools установлен в выбранный Android-профиль. Его модули доступны в игровом меню BL.",
        "bl_client_core_error": "Не удалось подготовить BedrockTools: %1$s",
        "bl_client_core_version_unsupported": "BedrockTools 1.5.18 совместим только с Minecraft 1.26.71.*. Выбрана версия: %1$s. Запускаю без нативных модулей.",
        "bl_client_core_install_unavailable": "Не удалось подготовить нативные модули для этого профиля игры.",
        "bl_client_core_installed": "BedrockTools установлен. Открываю меню модулей BL...",
        "bl_client_packs_title": "Наборы ресурсов BL Client",
        "bl_client_pack_hd": "BL HD Voxel Textures 512x",
        "bl_client_pack_skins": "BL Skin Collection",
        "bl_client_pack_success": "Импортировано: %1$s",
        "bl_client_pack_error": "Не удалось импортировать набор: %1$s",
        "bl_minecraft_status_checking": "ПРОВЕРКА MINECRAFT...",
        "bl_minecraft_status_installed": "MINECRAFT НАЙДЕН · ГОТОВО",
        "bl_minecraft_status_missing": "MINECRAFT НЕ НАЙДЕН · НУЖНА УСТАНОВКА",
        "bl_minecraft_status_unverified": "ИГРА НАЙДЕНА · ИСТОЧНИК НЕ ПОДДЕРЖИВАЕТСЯ",
    }
    for path, values in ((en, added_en), (ru, added_ru)):
        for key, value in values.items():
            replace_string(path, key, value)

    download_en = client / "app/src/main/res/values/strings_game_download.xml"
    if download_en.exists():
        replace_string(download_en, "game_download_source_versions", "Cloud versions")
        replace_string(download_en, "game_download_version_source",
                       "Cloud catalogue of Minecraft Bedrock ARM64 versions from 1.21.80 onward.")
    download_ru = client / "app/src/main/res/values-ru/strings_updates.xml"
    if not download_ru.exists():
        download_ru = client / "app/src/main/res/values-ru/strings_game_download.xml"
    download_ru.parent.mkdir(parents=True, exist_ok=True)
    if not download_ru.exists():
        download_ru.write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="game_download_source_versions">Облачные версии</string>
    <string name="game_download_version_source">Облачный каталог версий Minecraft Bedrock ARM64 от 1.21.80.</string>
</resources>
""", encoding="utf-8")
    else:
        replace_string(download_ru, "game_download_source_versions", "Облачные версии")
        replace_string(download_ru, "game_download_version_source",
                       "Облачный каталог версий Minecraft Bedrock ARM64 от 1.21.80.")

def patch_main_layout(client: Path) -> None:
    path = client / "app/src/main/res/layout/activity_main.xml"
    text = path.read_text(encoding="utf-8")
    title_id = 'android:id="@+id/minecraft_title_text"'
    pos = text.find(title_id)
    if pos < 0:
        raise RuntimeError("Could not find the main title in activity_main.xml")
    text_pos = text.find('android:text="@string/minecraft"', pos)
    if text_pos < 0:
        raise RuntimeError("Could not find the Minecraft title text attribute")
    text = text[:text_pos] + text[text_pos:].replace(
        'android:text="@string/minecraft"', 'android:text="@string/app_name"', 1
    )

    if 'android:id="@+id/bl_minecraft_install_status"' not in text:
        title_start = text.find(title_id)
        title_end = text.find("/>", title_start)
        if title_start < 0 or title_end < 0:
            raise RuntimeError("Could not place BL Minecraft install status")
        title_end += 2
        status_view = """
                    <TextView android:id="@+id/bl_minecraft_install_status" android:layout_width="wrap_content" android:layout_height="wrap_content" android:layout_marginTop="3dp" android:background="@drawable/bg_ui_row" android:clickable="true" android:focusable="true" android:fontFamily="@font/misans" android:paddingStart="7dp" android:paddingTop="3dp" android:paddingEnd="7dp" android:paddingBottom="3dp" android:text="@string/bl_minecraft_status_checking" android:textColor="@color/text_secondary" android:textSize="10sp" android:textStyle="bold" />
"""
        text = text[:title_end] + status_view + text[title_end:]

    manage_id = 'android:id="@+id/manage_mods_button"'
    start = text.find(manage_id)
    if start < 0:
        raise RuntimeError("Could not find manage_mods_button")
    end = text.find("/>", start)
    if end < 0:
        raise RuntimeError("Could not find the end of manage_mods_button")
    end += 2
    if 'android:id="@+id/bl_client_core_button"' not in text:
        controls = """
                    <TextView android:id="@+id/bl_client_core_button" android:layout_width="wrap_content" android:layout_height="26dp" android:layout_marginStart="6dp" android:background="@drawable/bg_ui_row" android:fontFamily="@font/misans" android:gravity="center" android:paddingStart="9dp" android:paddingEnd="9dp" android:text="@string/bl_client_core" android:textColor="@color/text_primary" android:textSize="10sp" android:textStyle="bold" android:clickable="true" android:focusable="true" />
                    <TextView android:id="@+id/bl_client_packs_button" android:layout_width="wrap_content" android:layout_height="26dp" android:layout_marginStart="5dp" android:background="@drawable/bg_ui_row" android:fontFamily="@font/misans" android:gravity="center" android:paddingStart="9dp" android:paddingEnd="9dp" android:text="@string/bl_client_packs" android:textColor="@color/text_primary" android:textSize="10sp" android:textStyle="bold" android:clickable="true" android:focusable="true" />
"""
        text = text[:end] + controls + text[end:]
    path.write_text(text, encoding="utf-8")

def patch_java(client: Path) -> None:
    menu_button = client / "app/src/main/java/org/levimc/launcher/core/mods/inbuilt/overlay/ModMenuButton.java"
    text = menu_button.read_text(encoding="utf-8")
    text = require_replace(text, "button.setImageResource(R.drawable.ic_leaf_logo);",
                           "button.setImageResource(R.drawable.bl_overlay_user);", "in-game overlay icon")
    text = text.replace(
        "theme.touch(prefs.buttonShape() == 2 ? android.graphics.Color.TRANSPARENT : android.graphics.Color.WHITE,",
        "theme.touch(prefs.buttonShape() == 2 ? android.graphics.Color.TRANSPARENT : android.graphics.Color.BLACK,"
    )
    menu_button.write_text(text, encoding="utf-8")

    prefs = client / "app/src/main/java/org/levimc/launcher/core/mods/inbuilt/overlay/ModMenuPreferences.java"
    text = prefs.read_text(encoding="utf-8")
    text = require_replace(text, 'int buttonSize() { return number("button_size", 53, 32, 76); }',
                           'int buttonSize() { return number("button_size", 42, 32, 64); }',
                           "overlay button default size")
    prefs.write_text(text, encoding="utf-8")

    overlay_manager = client / "app/src/main/java/org/levimc/launcher/core/mods/inbuilt/overlay/InbuiltOverlayManager.java"
    text = overlay_manager.read_text(encoding="utf-8")
    old = """    private void restorePersistedInbuiltModState(InbuiltModManager manager, String modId) {
        if (manager.resolveInbuiltModEnabled(modId, false)) {
            handleModToggle(modId, true);
        }
    }"""
    new = """    private void restorePersistedInbuiltModState(InbuiltModManager manager, String modId) {
        // FPS starts visible by default; every other native module remains opt-in.
        boolean defaultEnabled = ModIds.FPS_DISPLAY.equals(modId);
        if (manager.resolveInbuiltModEnabled(modId, defaultEnabled)) {
            handleModToggle(modId, true);
        }
    }"""
    text = require_replace(text, old, new, "default FPS display")
    overlay_manager.write_text(text, encoding="utf-8")

    main = client / "app/src/main/java/org/levimc/launcher/ui/activities/MainActivity.java"
    text = main.read_text(encoding="utf-8")
    text = require_replace(text, "    private boolean postEulaFlowRunning;",
                           "    private boolean postEulaFlowRunning;\n    private boolean blCoreInstallRunning;",
                           "BL core install state")
    text = require_replace(text, "import java.util.ArrayList;",
                            "import java.io.File;\nimport java.io.FileOutputStream;\nimport java.io.IOException;\nimport java.io.InputStream;\nimport java.util.ArrayList;",
                            "MainActivity imports")
    marker = "        binding.manageModsButton.setOnClickListener(v -> openModsFullscreen());"
    text = require_replace(text, marker, marker + """
        binding.blClientCoreButton.setOnClickListener(v -> installBundledBedrockTools());
        binding.blClientPacksButton.setOnClickListener(v -> showBundledPackChooser());""",
        "BL Client quick actions")

    insert_before = "    private void openModsFullscreen() {"
    methods = r'''
    private File copyBundledClientAsset(String assetPath, String fileName) throws IOException {
        File folder = new File(getCacheDir(), "bl-client");
        if (!folder.exists() && !folder.mkdirs()) {
            throw new IOException("Cannot create BL Client cache folder");
        }
        File output = new File(folder, fileName);
        try (InputStream input = getAssets().open(assetPath);
             FileOutputStream stream = new FileOutputStream(output, false)) {
            byte[] buffer = new byte[8192];
            int count;
            while ((count = input.read(buffer)) > 0) stream.write(buffer, 0, count);
            stream.flush();
        }
        return output;
    }

    private boolean isBedrockToolsCompatible(GameVersion version) {
        if (version == null || version.versionCode == null) return false;
        String code = version.versionCode.trim();
        return code.equals("1.26.71") || code.startsWith("1.26.71.");
    }

    private boolean hasBundledBedrockTools(GameVersion version) {
        if (version == null || version.modsDir == null) return false;
        File library = new File(version.modsDir, "BedrockTools/libBedrockTools.so");
        return library.isFile() && library.length() > 0;
    }

    private void installBedrockToolsBeforeLaunch(GameVersion version) {
        if (blCoreInstallRunning) return;
        if (version == null || version.modsDir == null || viewModel == null) {
            Toast.makeText(this, R.string.bl_client_core_install_unavailable, Toast.LENGTH_LONG).show();
            performActualLaunch();
            return;
        }
        blCoreInstallRunning = true;
        setLaunchEnabled(false);
        try {
            File archive = copyBundledClientAsset("bl-client/BedrockTools.mcmod", "BedrockTools.mcmod");
            Uri packageUri = androidx.core.content.FileProvider.getUriForFile(
                    this, getPackageName() + ".fileprovider", archive);
            Intent importIntent = new Intent(Intent.ACTION_VIEW);
            importIntent.setData(packageUri);
            importIntent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);

            FileHandler importer = new FileHandler(this, viewModel, versionManager);
            importer.processCatalogModDirectly(importIntent, null, null, null, null,
                    new FileHandler.FileOperationCallback() {
                        @Override public void onSuccess(int processedFiles) {
                            blCoreInstallRunning = false;
                            viewModel.refreshMods();
                            Toast.makeText(MainActivity.this, R.string.bl_client_core_installed,
                                    Toast.LENGTH_SHORT).show();
                            performActualLaunch();
                        }
                        @Override public void onError(String errorMessage) {
                            blCoreInstallRunning = false;
                            Toast.makeText(MainActivity.this,
                                    getString(R.string.bl_client_core_error, errorMessage),
                                    Toast.LENGTH_LONG).show();
                            performActualLaunch();
                        }
                        @Override public void onProgressUpdate(int progress) {
                            if (binding != null) binding.progressLoader.setProgress(progress);
                        }
                    });
        } catch (Exception error) {
            blCoreInstallRunning = false;
            Toast.makeText(this, getString(R.string.bl_client_core_error,
                    error.getMessage() == null ? "unknown error" : error.getMessage()),
                    Toast.LENGTH_LONG).show();
            performActualLaunch();
        }
    }

    private void installBundledBedrockTools() {
        if (!isVersionManagerReady() || versionManager == null || viewModel == null) {
            Toast.makeText(this, R.string.dialog_title_no_version, Toast.LENGTH_SHORT).show();
            return;
        }
        GameVersion current = versionManager.getSelectedVersion();
        if (current == null) {
            Toast.makeText(this, R.string.not_found_version, Toast.LENGTH_SHORT).show();
            return;
        }
        if (!isBedrockToolsCompatible(current)) {
            Toast.makeText(this,
                    getString(R.string.bl_client_core_version_unsupported,
                            current.versionCode == null ? "unknown" : current.versionCode),
                    Toast.LENGTH_LONG).show();
            return;
        }
        try {
            File archive = copyBundledClientAsset("bl-client/BedrockTools.mcmod", "BedrockTools.mcmod");
            List<Uri> files = new ArrayList<>();
            files.add(androidx.core.content.FileProvider.getUriForFile(this, getPackageName() + ".fileprovider", archive));
            FileHandler importer = new FileHandler(this, viewModel, versionManager);
            importer.processIncomingFilesWithConfirmation(files, new FileHandler.FileOperationCallback() {
                @Override public void onSuccess(int processedFiles) {
                    runOnUiThread(() -> Toast.makeText(MainActivity.this,
                            getString(R.string.bl_client_core_ready), Toast.LENGTH_LONG).show());
                }
                @Override public void onError(String errorMessage) {
                    runOnUiThread(() -> Toast.makeText(MainActivity.this,
                            getString(R.string.bl_client_core_error, errorMessage), Toast.LENGTH_LONG).show());
                }
                @Override public void onProgressUpdate(int progress) { }
            }, true);
        } catch (Exception error) {
            Toast.makeText(this, getString(R.string.bl_client_core_error,
                    error.getMessage() == null ? "unknown error" : error.getMessage()), Toast.LENGTH_LONG).show();
        }
    }

    private void showBundledPackChooser() {
        new androidx.appcompat.app.AlertDialog.Builder(this)
                .setTitle(R.string.bl_client_packs_title)
                .setItems(new String[]{getString(R.string.bl_client_pack_hd), getString(R.string.bl_client_pack_skins)},
                        (dialog, which) -> {
                            if (which == 0) importBundledResourcePack(
                                    "bl-client/BL-HD-Voxel-Textures.mcpack", "BL-HD-Voxel-Textures.mcpack");
                            else importBundledResourcePack(
                                    "bl-client/BL-Skin-Collection.mcpack", "BL-Skin-Collection.mcpack");
                        })
                .setNegativeButton(R.string.cancel, null)
                .show();
    }

    private void importBundledResourcePack(String assetPath, String fileName) {
        if (!isVersionManagerReady() || versionManager == null) {
            Toast.makeText(this, R.string.not_found_version, Toast.LENGTH_SHORT).show();
            return;
        }
        GameVersion current = versionManager.getSelectedVersion();
        if (current == null) {
            Toast.makeText(this, R.string.not_found_version, Toast.LENGTH_SHORT).show();
            return;
        }
        try {
            File archive = copyBundledClientAsset(assetPath, fileName);
            ContentManager manager = ContentManager.getInstance(this);
            manager.setCurrentVersion(current);
            manager.importResourcePack(Uri.fromFile(archive),
                    new org.levimc.launcher.core.content.ResourcePackManager.PackOperationCallback() {
                        @Override public void onSuccess(String message) {
                            runOnUiThread(() -> Toast.makeText(MainActivity.this,
                                    getString(R.string.bl_client_pack_success, message), Toast.LENGTH_LONG).show());
                        }
                        @Override public void onError(String error) {
                            runOnUiThread(() -> Toast.makeText(MainActivity.this,
                                    getString(R.string.bl_client_pack_error, error), Toast.LENGTH_LONG).show());
                        }
                        @Override public void onProgress(int progress) { }
                    });
        } catch (Exception error) {
            Toast.makeText(this, getString(R.string.bl_client_pack_error,
                    error.getMessage() == null ? "unknown error" : error.getMessage()), Toast.LENGTH_LONG).show();
        }
    }

'''
    text = require_replace(text, insert_before, methods + insert_before, "BL Client import actions")
    launch_old = """    private void launchGame() {
        if (!isVersionManagerReady()) return;
        performActualLaunch();
    }"""
    launch_new = """    private void launchGame() {
        if (!isVersionManagerReady() || blCoreInstallRunning) return;
        GameVersion selected = versionManager != null ? versionManager.getSelectedVersion() : null;
        if (selected == null) {
            performActualLaunch();
            return;
        }
        versionManager.setInstanceModMenuEnabled(selected, true);
        if (!isBedrockToolsCompatible(selected)) {
            Toast.makeText(this,
                    getString(R.string.bl_client_core_version_unsupported,
                            selected.versionCode == null ? "unknown" : selected.versionCode),
                    Toast.LENGTH_LONG).show();
            performActualLaunch();
            return;
        }
        if (!hasBundledBedrockTools(selected)) {
            installBedrockToolsBeforeLaunch(selected);
            return;
        }
        performActualLaunch();
    }"""
    text = require_replace(text, launch_old, launch_new, "automatic BedrockTools launch gate")
    text = text.replace("binding.getRoot().post(this::performActualLaunch);",
                        "binding.getRoot().post(this::launchGame);")

    install_status_method = r'''
    private void updateBlMinecraftInstallStatus() {
        if (binding == null) return;
        TextView status = findViewById(R.id.bl_minecraft_install_status);
        if (status == null) return;

        boolean installed = org.levimc.launcher.util.PlayStoreValidator.isMinecraftInstalled(this);
        boolean supportedInstall = installed
                && org.levimc.launcher.util.PlayStoreValidator.isMinecraftFromPlayStore(this);

        if (supportedInstall) {
            status.setText(R.string.bl_minecraft_status_installed);
            status.setTextColor(androidx.core.content.ContextCompat.getColor(this, R.color.accent_text));
        } else if (installed) {
            status.setText(R.string.bl_minecraft_status_unverified);
            status.setTextColor(androidx.core.content.ContextCompat.getColor(this, R.color.ui_warning));
        } else {
            status.setText(R.string.bl_minecraft_status_missing);
            status.setTextColor(androidx.core.content.ContextCompat.getColor(this, R.color.ui_warning));
        }

        status.setOnClickListener(v -> {
            String message;
            if (supportedInstall) {
                message = "Minecraft уже установлен. Для запуска этой копии повторно скачивать APK игры не нужно. Дополнительные изолированные версии загружаются отдельно.";
            } else if (installed) {
                message = "Игра обнаружена, но этот источник установки не поддерживается. Используй официальную совместимую версию Minecraft.";
            } else {
                message = "Minecraft не найден. Установи совместимую официальную версию игры, затем вернись в BL Client.";
            }
            android.widget.Toast.makeText(this, message, android.widget.Toast.LENGTH_LONG).show();
        });
    }

'''
    text = require_replace(text,
            "    private void openModsFullscreen() {",
            install_status_method + "    private void openModsFullscreen() {",
            "Minecraft install status method")
    text = require_replace(text,
            "        setupNavBar();",
            "        setupNavBar();\n        updateBlMinecraftInstallStatus();",
            "initial Minecraft install status")
    text = require_replace(text,
            "        super.onResume();\n        tipsVisible = true;",
            "        super.onResume();\n        updateBlMinecraftInstallStatus();\n        tipsVisible = true;",
            "refresh Minecraft install status on resume")

    main.write_text(text, encoding="utf-8")

    # Add page-wide interaction and entrance motion, plus a small SoundPool click sound.
    dynamic_anim = client / "app/src/main/java/org/levimc/launcher/ui/animation/DynamicAnim.java"
    anim = dynamic_anim.read_text(encoding="utf-8")
    anim = require_replace(anim,
            "import android.view.animation.AccelerateInterpolator;",
            "import android.view.animation.AccelerateInterpolator;\nimport android.view.animation.DecelerateInterpolator;\nimport android.media.AudioAttributes;\nimport android.media.SoundPool;\nimport org.levimc.launcher.R;",
            "BL animation and sound imports")
    anim = require_replace(anim,
            "    private static final long DIALOG_DISMISS_DURATION_MS = 160L;",
            """    private static final long DIALOG_DISMISS_DURATION_MS = 160L;
    private static SoundPool blUiSoundPool;
    private static int blUiClickSoundId;
    private static volatile boolean blUiClickLoaded;

    public static synchronized void initializeBlUiSounds(Context context) {
        if (blUiSoundPool != null) return;
        AudioAttributes attributes = new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                .build();
        SoundPool pool = new SoundPool.Builder()
                .setMaxStreams(3)
                .setAudioAttributes(attributes)
                .build();
        pool.setOnLoadCompleteListener((soundPool, sampleId, status) -> {
            if (status == 0 && sampleId == blUiClickSoundId) blUiClickLoaded = true;
        });
        blUiSoundPool = pool;
        blUiClickSoundId = pool.load(context.getApplicationContext(), R.raw.bl_click, 1);
    }

    private static void playBlUiClick(Context context) {
        SoundPool pool = blUiSoundPool;
        if (pool == null || !blUiClickLoaded) return;
        pool.play(blUiClickSoundId, 0.22f, 0.22f, 0, 0, 1f);
    }""",
            "BL UI sound player")
    anim = require_replace(anim,
            "                case MotionEvent.ACTION_UP:\n                case MotionEvent.ACTION_CANCEL: {\n                    springScaleXTo(v, 1f).start();",
            "                case MotionEvent.ACTION_UP:\n                    playBlUiClick(v.getContext());\n                    springScaleXTo(v, 1f).start();\n                    break;\n                case MotionEvent.ACTION_CANCEL: {\n                    springScaleXTo(v, 1f).start();",
            "sound on button release")
    anim = require_replace(anim,
            "    private static float dp(Context ctx, float value) {",
            """    private static ViewGroup pageChildren(View root) {
        if (!(root instanceof ViewGroup)) return null;
        ViewGroup group = (ViewGroup) root;
        if (group.getChildCount() == 1 && group.getChildAt(0) instanceof ViewGroup) {
            group = (ViewGroup) group.getChildAt(0);
        }
        return group;
    }

    public static void preparePageEntrance(View root) {
        ViewGroup group = pageChildren(root);
        if (group == null) return;
        int count = Math.min(group.getChildCount(), 10);
        float offset = dp(root.getContext(), 11f);
        for (int i = 0; i < count; i++) {
            View child = group.getChildAt(i);
            if (child == null || child.getVisibility() != View.VISIBLE) continue;
            child.animate().cancel();
            child.setAlpha(0f);
            child.setTranslationY(offset);
        }
    }

    public static void startPageEntrance(View root) {
        ViewGroup group = pageChildren(root);
        if (group == null) return;
        int count = Math.min(group.getChildCount(), 10);
        for (int i = 0; i < count; i++) {
            View child = group.getChildAt(i);
            if (child == null || child.getVisibility() != View.VISIBLE) continue;
            child.animate().alpha(1f).translationY(0f)
                    .setStartDelay(i * 42L)
                    .setDuration(320L)
                    .setInterpolator(new DecelerateInterpolator())
                    .start();
        }
    }

    private static float dp(Context ctx, float value) {""",
            "staggered page entrance helpers")
    dynamic_anim.write_text(anim, encoding="utf-8")

    # Activate button feedback on all launcher pages while preserving click listeners.
    base = client / "app/src/main/java/org/levimc/launcher/ui/activities/BaseActivity.java"
    baseText = base.read_text(encoding="utf-8")
    baseText = require_replace(baseText,
            "    private void wrapWithNavBar(View contentView) {\n        if (shouldSkipNavBar()) {\n            super.setContentView(contentView);",
            "    private void wrapWithNavBar(View contentView) {\n        DynamicAnim.initializeBlUiSounds(this);\n        if (shouldSkipNavBar()) {\n            DynamicAnim.preparePageEntrance(contentView);\n            super.setContentView(contentView);",
            "initialize interaction experience")
    baseText = require_replace(baseText,
            "            applyPersonalization();\n            return;\n        }",
            "            applyPersonalization();\n            DynamicAnim.applyPressScaleRecursively(contentView);\n            contentView.post(() -> DynamicAnim.startPageEntrance(contentView));\n            return;\n        }",
            "animate pages without nav shell")
    baseText = require_replace(baseText,
            "        contentView.setTranslationY(6f * getResources().getDisplayMetrics().density);\n\n        super.setContentView(shell);",
            "        contentView.setTranslationY(6f * getResources().getDisplayMetrics().density);\n        DynamicAnim.preparePageEntrance(contentView);\n\n        super.setContentView(shell);",
            "prepare shell page entrance")
    baseText = require_replace(baseText,
            "        navBarInjected = true;\n        setupBaseNavBar();",
            "        navBarInjected = true;\n        setupBaseNavBar();\n        DynamicAnim.applyPressScaleRecursively(shell);",
            "animate shell buttons")
    baseText = require_replace(baseText,
            "        contentView.post(() -> {\n            DynamicAnim.springAlphaTo(contentView, 1f).start();",
            "        contentView.post(() -> {\n            DynamicAnim.startPageEntrance(contentView);\n            DynamicAnim.springAlphaTo(contentView, 1f).start();",
            "start shell page entrance")
    base.write_text(baseText, encoding="utf-8")

    minecraft_activity = client / "app/src/main/java/org/levimc/launcher/core/minecraft/MinecraftActivity.kt"
    kt = minecraft_activity.read_text(encoding="utf-8")
    kt = require_replace(kt, "    private var overlayManager: InbuiltOverlayManager? = null",
                         "    private var overlayManager: InbuiltOverlayManager? = null\n    private var blAutoModMenuOpened = false",
                         "auto mod menu state")
    old_start = """    private fun startInbuiltModServices() {
        overlayManager = InbuiltOverlayManager(this)
        overlayManager?.showEnabledOverlays()
    }"""
    new_start = """    private fun startInbuiltModServices() {
        overlayManager = InbuiltOverlayManager(this)
        overlayManager?.showEnabledOverlays()
        if (!blAutoModMenuOpened) {
            blAutoModMenuOpened = true
            window.decorView.postDelayed({
                if (!isFinishing && !isDestroyed) {
                    overlayManager?.showModMenu()
                }
            }, 1400L)
        }
    }"""
    kt = require_replace(kt, old_start, new_start, "auto open BL in-game module menu")
    minecraft_activity.write_text(kt, encoding="utf-8")

def patch_splash(client: Path) -> None:
    raw_dir = client / "app/src/main/res/raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    click_path = raw_dir / "bl_click.wav"
    sample_rate = 44100
    duration = 0.048
    frames = []
    total = int(sample_rate * duration)
    for index in range(total):
        t = index / sample_rate
        envelope = (1.0 - index / total) ** 2
        sample = int(10500 * envelope * math.sin(2.0 * math.pi * 1040.0 * t))
        frames.append(sample.to_bytes(2, byteorder="little", signed=True))
    with wave.open(str(click_path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        audio.writeframes(b"".join(frames))

    layout = client / "app/src/main/res/layout/activity_splash.xml"
    text = layout.read_text(encoding="utf-8").replace("@drawable/ic_leaf_logo", "@drawable/bl_launcher_brand")
    layout.write_text(text, encoding="utf-8")

    splash = client / "app/src/main/java/org/levimc/launcher/ui/activities/SplashActivity.java"
    text = splash.read_text(encoding="utf-8")
    text = require_replace(text, "import android.graphics.Color;",
                           "import android.graphics.Color;\nimport android.media.MediaPlayer;\nimport android.os.SystemClock;",
                           "splash audio imports")
    text = require_replace(text, "    private ActivitySplashBinding binding;",
                           "    private ActivitySplashBinding binding;\n    private MediaPlayer introPlayer;\n    private long splashStartedAt;",
                           "splash audio fields")
    text = require_replace(text, "        setContentView(binding.getRoot());",
                           """        setContentView(binding.getRoot());
        splashStartedAt = SystemClock.elapsedRealtime();
        try {
            introPlayer = MediaPlayer.create(this, R.raw.bl_intro);
            if (introPlayer != null) {
                introPlayer.setVolume(0.35f, 0.35f);
                introPlayer.start();
            }
        } catch (Exception ignored) { }""",
                           "splash audio start")
    text = require_replace(text, "        removeFirstFrameListener();\n        binding.getRoot().removeCallbacks(openLauncher);\n        super.onDestroy();",
                           """        removeFirstFrameListener();
        binding.getRoot().removeCallbacks(openLauncher);
        if (introPlayer != null) {
            try { if (introPlayer.isPlaying()) introPlayer.stop(); } catch (Exception ignored) { }
            try { introPlayer.release(); } catch (Exception ignored) { }
            introPlayer = null;
        }
        super.onDestroy();""",
                           "splash audio release")
    text = require_replace(text, "    private void navigateToMain() {\n        if (!resumed || !ready || navigated || isFinishing() || isDestroyed() || !hasWindowFocus()) return;",
                           """    private void navigateToMain() {
        if (!resumed || !ready || navigated || isFinishing() || isDestroyed() || !hasWindowFocus()) return;
        long remaining = 1800L - (SystemClock.elapsedRealtime() - splashStartedAt);
        if (remaining > 0) {
            binding.getRoot().postDelayed(openLauncher, remaining);
            return;
        }""",
                           "splash timing")
    splash.write_text(text, encoding="utf-8")

def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: brand_bl_client.py CLIENT_DIR REPOSITORY_ROOT")
    client = Path(sys.argv[1]).resolve()
    repo_root = Path(sys.argv[2]).resolve()
    if not (client / "app/build.gradle").is_file():
        raise RuntimeError(f"Not a LeviLaunchroid project: {client}")
    patch_gradle(client)
    patch_strings(client)
    update_colors(client)
    copy_brand_icons(client, repo_root)
    patch_main_layout(client)
    patch_java(client)
    patch_splash(client)
    print("BL Client branding and native Bedrock client integration applied.")

if __name__ == "__main__":
    main()
