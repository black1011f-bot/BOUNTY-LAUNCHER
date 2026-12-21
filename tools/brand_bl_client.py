#!/usr/bin/env python3
"""Brand the pinned LeviLaunchroid Android Bedrock client as BL Client."""
from __future__ import annotations

import re
import shutil
import sys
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
    palette = {
        "primary": "#DDE2E8", "on_primary": "#0B0D10",
        "secondary": "#AEB7C2", "on_secondary": "#0B0D10",
        "primary_container": "#242A32", "on_primary_container": "#F1F3F6",
        "tertiary": "#BFC6CF", "on_tertiary": "#0B0D10",
        "background": "#080A0D", "surface": "#13181E",
        "surface_variant": "#20262E", "on_background": "#F2F4F7",
        "on_surface": "#F2F4F7", "on_surface_variant": "#C2CAD4",
        "outline": "#48515D", "divider": "#2C333C",
        "text_primary": "#F2F4F7", "text_secondary": "#AEB7C2",
        "accent_text": "#F2F4F7", "ui_heading": "#F2F4F7",
        "ui_muted": "#9DA7B3", "ui_segment": "#DDE2E8",
        "ui_default": "#1C2229", "ui_border": "#414A55",
        "ui_input": "#20262E", "ui_strip": "#14191F",
        "ui_card_surface": "#151A20", "ui_card_stroke": "#303842",
        "ui_inner_card_stroke": "#38414C", "glow_green": "#DDE2E8",
        "glow_cyan": "#BFC6CF", "error": "#F47777",
        "ui_danger": "#F47777", "ui_danger_soft": "#3A2025",
        "ui_warning_soft": "#3C321B", "ui_warning": "#F2C46D"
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
        "copyright": "BL Client by Bounty Gaming. Core components by their original authors.",
        "about_footer_github": "GitHub: https://github.com/black1011f-bot/BOUNTY-LAUNCHER",
        "settings_desc": "BL Client settings",
        "eula_title": "BL Client License Agreement",
        "eula_message": "<b>Welcome to BL Client</b>\\n\\nBL Client is an unofficial Android client for Minecraft Bedrock, built on open-source components.\\n\\n• Use a licensed copy of Minecraft.\\n• Native modules and gameplay modifications are intended for offline worlds or environments where you have permission.\\n• Check mod compatibility with your selected game version.\\n• BL Client is not affiliated with Mojang or Microsoft.",
    }
    replacements_ru = {
        "app_name": "BL Client",
        "about_title": "О BL Client",
        "copyright": "BL Client от Bounty Gaming. Компоненты LeviMC сохраняют авторство своих разработчиков.",
        "about_footer_github": "GitHub: https://github.com/black1011f-bot/BOUNTY-LAUNCHER",
        "settings_desc": "Настройки BL Client",
        "eula_title": "Лицензионное соглашение BL Client",
        "eula_message": "<b>Добро пожаловать в BL Client</b>\\n\\nBL Client — неофициальный Android-клиент Minecraft Bedrock на базе открытых проектов.\\n\\n• Используй лицензионную копию Minecraft.\\n• Нативные модули и игровые модификации предназначены для одиночных миров или сред, где у тебя есть разрешение.\\n• Проверяй совместимость модов с выбранной версией игры.\\n• BL Client не связан с Mojang или Microsoft.",
    }
    for path, values in ((en, replacements_en), (ru, replacements_ru)):
        for key, value in values.items():
            replace_string(path, key, value)

    added_en = {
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
    }
    added_ru = {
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
                           "    private boolean postEulaFlowRunning;\\n    private boolean blCoreInstallRunning;",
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
    main.write_text(text, encoding="utf-8")

    minecraft_activity = client / "app/src/main/java/org/levimc/launcher/core/minecraft/MinecraftActivity.kt"
    kt = minecraft_activity.read_text(encoding="utf-8")
    kt = require_replace(kt, "    private var overlayManager: InbuiltOverlayManager? = null",
                         "    private var overlayManager: InbuiltOverlayManager? = null\\n    private var blAutoModMenuOpened = false",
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
                if (!isFinishing && !isDestroyed &&
                    org.levimc.launcher.core.mods.inbuilt.ExternalModBridge.getExternalModCount() > 0) {
                    overlayManager?.showModMenu()
                }
            }, 1400L)
        }
    }"""
    kt = require_replace(kt, old_start, new_start, "auto open BL in-game module menu")
    minecraft_activity.write_text(kt, encoding="utf-8")

def patch_splash(client: Path) -> None:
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
