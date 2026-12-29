#!/usr/bin/env python3
"""Apply the actual BOUNTY CLIENT 1.2.0 patch chain and validate the resulting source tree.

This is a compile-only CI check. The exact user video is intentionally skipped here;
the dedicated APK build downloads and hashes it before packaging.
"""
from pathlib import Path
import os
import subprocess
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/build-bounty-client-android-1.2.0.yml"
VERSION_FILE = ROOT / "BL_CLIENT_VERSION"

PREFIXES = ("Validate ", "Apply ", "Replace ", "Decode ", "Rebuild ", "Finalize ", "Fix ", "Remove ")
SKIP_EXACT = {
    "Download the exact user video with original audio",
    "Build isolated BOUNTY Launcher 1.2.0 feature-test APK",
    "Verify isolated feature-test ARM64 APK",
    "Stage isolated ARM64 test APK",
    "Upload BOUNTY Launcher 1.2.0 ARM64 test APK",
}

def run_step(name: str, command: str) -> None:
    print(f"\n===== {name} =====", flush=True)
    env = os.environ.copy()
    env["GITHUB_REF_NAME"] = "bounty-client-release"
    subprocess.run(
        ["bash", "-e", "-o", "pipefail", "-c", command],
        cwd=ROOT,
        env=env,
        check=True,
    )

def main() -> None:
    if not WORKFLOW.is_file():
        raise SystemExit(f"Build workflow not found: {WORKFLOW}")
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build"]["steps"]

    selected = []
    for step in steps:
        name = step.get("name", "")
        command = step.get("run")
        if not command or name in SKIP_EXACT:
            continue
        if name.startswith(PREFIXES):
            selected.append((name, command))

    if not selected:
        raise SystemExit("No patch steps found in the 1.2.0 build workflow.")

    print(f"Applying {len(selected)} build-workflow steps; user video download is skipped for this compile-only check.", flush=True)
    for name, command in selected:
        run_step(name, command)

    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if version != "1.2.0":
        raise SystemExit(f"Patch chain finished at version {version}, expected 1.2.0.")

    app = ROOT / "third_party/AmberLauncher/app"
    required = [
        app / "src/main/java/com/israadev/nuxlauncher/ui/components/BLScrollReveal.kt",
        app / "src/main/java/com/israadev/nuxlauncher/BLClientBMenu.kt",
        app / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLVersionsScreen.kt",
        app / "src/main/java/com/israadev/nuxlauncher/ui/control/BLFeaturesOverlay.kt",
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
    if missing:
        raise SystemExit("Patched Android sources are missing:\n" + "\n".join(missing))

    # Verify the exact user-supplied icon and both user wallpapers are present in Android resources.
    required_resources = [
        app / "src/main/res/drawable-nodpi/bounty_background_primary.webp",
        app / "src/main/res/drawable-nodpi/bounty_background_secondary.webp",
        app / "src/main/res/mipmap-xxxhdpi/bl_client_launcher_icon.png",
    ]
    absent_resources = [str(p.relative_to(ROOT)) for p in required_resources if not p.is_file() or p.stat().st_size == 0]
    if absent_resources:
        raise SystemExit("User artwork missing after final patch: " + ", ".join(absent_resources))
    menu = app / "src/main/java/com/israadev/nuxlauncher/BLClientBMenu.kt"
    menu_source = menu.read_text(encoding="utf-8")
    menu_required = (
        "WindowManager.LayoutParams.FLAG_BLUR_BEHIND",
        "menuWindow.setBackgroundBlurRadius(16)",
        "attrs.dimAmount = 0.06f",
        "ColorDrawable(android.graphics.Color.TRANSPARENT)",
        "private fun Modifier.bMenuGlassSurface(",
        ".bMenuGlassSurface(",
        "toggleable(",
        "Switch(checked = checked, onCheckedChange = null)",
        "Назначить клавишу меню",
        "Быстрые клавиши Minecraft",
        "settings.recordQuality",
        "settings.recordFps",
        "settings.recordMic",
        "settings.recordThermalGuard",
        "gyroSmoothing",
        "settings.physicalMouseCursorSpeed",
        "settings.physicalMouseCameraSpeed",
        "settings.cursorSensitivity",
        "settings.captureSensitivity",
        "stretchEnabled",
        "onStretchEnabledChange",
        "Отключить растяг",
        "Включить растяг",
    )
    missing_menu_features = [token for token in menu_required if token not in menu_source]
    if missing_menu_features:
        raise SystemExit("Repaired BL-Menu is missing: " + ", ".join(missing_menu_features))
    if (
        "HomeVideoLayer(" in menu_source
        or "sharedVideoFile" in menu_source
        or "R.drawable.bounty_background_secondary" in menu_source
    ):
        raise SystemExit("BL-Menu incorrectly covers Minecraft with a launcher wallpaper/video.")
    if "R.drawable.bl_client_icon" not in menu_source:
        raise SystemExit("BL-Menu header lost the BOUNTY CLIENT icon.")

    # Every vertical collection in the main UI and the remaining scrollable dialogs
    # must reveal its item smoothly when it enters the viewport.
    reveal_component = app / "src/main/java/com/israadev/nuxlauncher/ui/components/BLScrollReveal.kt"
    reveal_source = reveal_component.read_text(encoding="utf-8")
    for required in ("boundsInWindow()", "animateFloatAsState", "tween(durationMillis = 300)", "graphicsLayer"):
        if required not in reveal_source:
            raise SystemExit("Shared scroll reveal animation is incomplete: " + required)

    reveal_targets = {
        "BL-Menu": app / "src/main/java/com/israadev/nuxlauncher/BLClientBMenu.kt",
        "control presets": app / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxControlPresetsDialog.kt",
        "gamepad mapping": app / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxGamepadMapDialog.kt",
        "instance settings": app / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxInstanceSettingsDialog.kt",
        "streamer overlay list": app / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/StreamerManagerDialog.kt",
        "installed mods grid": app / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxInstalledModsDialog.kt",
        "macro builder": app / "src/main/java/com/israadev/nuxlauncher/ui/screens/MacroBuilderDialog.kt",
        "desktop lists": app / "src/main/java/com/israadev/nuxlauncher/ui/screens/DesktopScreen.kt",
        "renderer picker": app / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt",
    }
    missing_reveal = []
    for label, file_path in reveal_targets.items():
        if not file_path.is_file() or ".blScrollReveal()" not in file_path.read_text(encoding="utf-8"):
            missing_reveal.append(label)
    if missing_reveal:
        raise SystemExit("Missing scroll reveal integration: " + ", ".join(missing_reveal))

    if "blScrollReveal" in (app / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt").read_text(encoding="utf-8"):
        raise SystemExit("Scroll reveal must not alter draggable controls in the Control Editor.")

    game_activity = app / "src/main/java/com/israadev/nuxlauncher/GameActivity.kt"
    game_activity_source = game_activity.read_text(encoding="utf-8")
    game_required = (
        "onResolutionRatioChange = { ratio -> onResolutionChange(ratio) }",
        "MenuMouse.overlayOpen = overlayCoversGame",
        "LaunchedEffect(overlayCoversGame)",
        "onSendKeycode",
        "onToggleRecord",
        "SettingsManager.settings.value.copy(gyroSensitivity = value)",
        "BLStretchPrefs.save(context, next)",
        "BLStretchPrefs.ACTION_STRETCH_CHANGED",
    )
    missing_game_features = [token for token in game_required if token not in game_activity_source]
    if missing_game_features:
        raise SystemExit("GameActivity BL-Menu integration is missing: " + ", ".join(missing_game_features))
    if not re.search(r"val overlayCoversGame = .*showBLClientBMenu", game_activity_source):
        raise SystemExit("The open BL-Menu does not block mouse/touch input from reaching Minecraft.")
    dashboard = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/DashboardScreen.kt"
    dashboard_source = dashboard.read_text(encoding="utf-8")
    if "R.drawable.bounty_background_primary" not in dashboard_source:
        raise SystemExit("The primary user background is not wired into the shared launcher background.")
    versions = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLVersionsScreen.kt"
    versions_source = versions.read_text(encoding="utf-8")
    if "R.drawable.bounty_background_secondary" not in versions_source:
        raise SystemExit("The secondary user background is not wired into the Versions screen.")
    if ".verticalScroll(pageScrollState)" not in versions_source or "compactHeaderVisible" not in versions_source:
        raise SystemExit("The Versions header/filters are not scroll-aware.")
    selected_card_start = versions_source.find("private fun BLVSelectedVersionCard(")
    search_field_start = versions_source.find("private fun BLVSearchField(", selected_card_start)
    if selected_card_start < 0 or search_field_start < 0 or ".blScrollReveal()" not in versions_source[selected_card_start:search_field_start]:
        raise SystemExit("The selected-version card is missing its viewport reveal.")
    search_field_end = versions_source.find("private fun BLVFilterChip(", search_field_start)
    if search_field_end < 0 or ".blScrollReveal()" not in versions_source[search_field_start:search_field_end]:
        raise SystemExit("The Versions search field is missing its viewport reveal.")
    if ".blScrollReveal().horizontalScroll(rememberScrollState())" not in versions_source:
        raise SystemExit("The vertically scrolling Versions page category row is missing its viewport reveal.")

    # Ensure the main screen is scrollable and its primary actions use the shared glass material.
    home_scene = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLHomeScene.kt"
    home_source = home_scene.read_text(encoding="utf-8")
    if ".verticalScroll(homeScrollState)" not in home_source or ".blLiquidGlass(shape, selected = primary)" not in home_source:
        raise SystemExit("The redesigned Home screen is missing its scroll-aware Liquid Glass controls.")
    if ".blLiquidGlass(heroShape, selected = true)\\n                    .blScrollReveal()" not in home_source:
        raise SystemExit("The Home hero card is missing its viewport reveal.")
    if ".blLiquidGlass(versionsShape, selected = false)\\n                    .blScrollReveal()" not in home_source:
        raise SystemExit("The Home versions section is missing its viewport reveal.")
    if ".blScrollReveal()\\n                    .onGloballyPositioned { guideController?.capture(\"play\"" not in home_source:
        raise SystemExit("The Home Play action row is missing its viewport reveal.")

    # Ensure Mods uses the user's shared blurred wallpaper and hides its oversized controls on scroll.
    mods_screen = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/ModsScreen.kt"
    mods_source = mods_screen.read_text(encoding="utf-8")
    for required in (
        "compactHeaderVisible",
        "headerScrollConnection",
        "NestedScrollSource.UserInput",
        "mods-liquid-glass-reflection",
        ".nestedScroll(headerScrollConnection)",
        "AnimatedVisibility(",
        ".modsLiquidGlass(shape)",
        ".background(Color.Transparent)",
    ):
        if required not in mods_source:
            raise SystemExit("Mods Liquid Glass / collapsing header integration is missing: " + required)
    if 'currentTab == "features" || currentTab == "mods"' not in dashboard_source:
        raise SystemExit("The shared user wallpaper is not blurred behind the Mods workspace.")

    # Ensure Accounts and Wardrobe use the shared Liquid Glass theme, wallpaper and frosted modal windows.
    accounts_theme = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLAccountDarkGlass.kt"
    theme_source = accounts_theme.read_text(encoding="utf-8")
    for required in (
        "LocalBLAccountGlassReflection",
        "rememberInfiniteTransition",
        "drawLayer(backdrop)",
        "Color(0x9C1D3447)",
        "val ButtonText = Color(0xFFFFFFFF)",
    ):
        if required not in theme_source:
            raise SystemExit("Account Liquid Glass material is missing: " + required)

    accounts_screen = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/AccountsScreen.kt"
    accounts_source = accounts_screen.read_text(encoding="utf-8")
    for required in (
        "BLAccountTheme {",
        "Color.Transparent",
        "BLAccountButton(",
        "Добавить аккаунт",
        "blAccountGlass(shape, nested = isCurrent)",
        "AccountManager.selectAccount(acc)",
        "AccountManager.removeAccount(context, target)",
        "liquidGlassBackdrop = true",
    ):
        if required not in accounts_source:
            raise SystemExit("Accounts Liquid Glass integration is missing: " + required)

    wardrobe_screen = app / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxWardrobeDialog.kt"
    wardrobe_source = wardrobe_screen.read_text(encoding="utf-8")
    for required in (
        ".blAccountGlass(",
        "liquidGlassBackdrop = true",
        "MicrosoftWardrobeService.uploadSkin(",
        "MicrosoftWardrobeService.changeCape(",
    ):
        if required not in wardrobe_source:
            raise SystemExit("Wardrobe Liquid Glass integration is missing: " + required)

    auth_dialog = app / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxMicrosoftAuthDialog.kt"
    auth_source = auth_dialog.read_text(encoding="utf-8")
    if "authGlassReflection" not in auth_source or "liquidGlassBackdrop = true" not in auth_source:
        raise SystemExit("Microsoft authorization dialog is missing Liquid Glass.")

    account_page = app / "src/main/java/com/israadev/nuxlauncher/ui/components/AmberPage.kt"
    account_page_source = account_page.read_text(encoding="utf-8")
    if "window.setBackgroundBlurRadius(32)" not in account_page_source or "sharedBackdrop" not in account_page_source:
        raise SystemExit("Add Account / Wardrobe windows are missing the inherited blurred wallpaper.")

    dialog_components = app / "src/main/java/com/israadev/nuxlauncher/ui/components/NuxComponents.kt"
    dialog_source = dialog_components.read_text(encoding="utf-8")
    if (
        "accountDialogReflection" not in dialog_source
        or "window.setBackgroundBlurRadius(30)" not in dialog_source
        or "finalDialogModifier" not in dialog_source
    ):
        raise SystemExit("Account confirmation / Microsoft dialogs are missing Liquid Glass depth and reflection.")

    if 'currentTab == "features" || currentTab == "mods" || currentTab == "accounts"' not in dashboard_source:
        raise SystemExit("The shared user wallpaper is not blurred behind Accounts.")

    # Ensure Crosshair uses the shared Liquid Glass material and keeps the live overlay/prefs intact.
    crosshair_screen = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLCrosshairSettingsScreen.kt"
    crosshair_source = crosshair_screen.read_text(encoding="utf-8")
    for required in (
        "BLAccountTheme {",
        ".background(Color.Transparent).verticalScroll",
        ".blAccountGlass(panel)",
        "BLAccountButton(",
        "OutlinedTextFieldDefaults.colors(",
        "BLCrosshairPrefs.save(context, next)",
        "BLCrosshairOverlay(config = cfg.copy(enabled = true), visible = true)",
        "Быстрые пресеты",
    ):
        if required not in crosshair_source:
            raise SystemExit("Crosshair Liquid Glass integration is missing: " + required)

    if 'currentTab == "features" || currentTab == "mods" || currentTab == "accounts" || currentTab == "crosshair"' not in dashboard_source:
        raise SystemExit("The user's blurred wallpaper is not assigned to the Crosshair tab.")

    # Ensure the complete Settings workspace uses the user's shared Liquid Glass material.
    settings_screen = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/SettingsScreen.kt"
    settings_source = settings_screen.read_text(encoding="utf-8")
    for required in (
        "BLAccountTheme {",
        ".background(Color.Transparent)",
        "SettingsManager.settings.collectAsState()",
        "fun commitSettings()",
        "NuxRendererV2ConfigDialog(",
        "window.setBackgroundBlurRadius(30)",
    ):
        if required not in settings_source:
            raise SystemExit("Settings Liquid Glass integration is missing: " + required)

    settings_controls = app / "src/main/java/com/israadev/nuxlauncher/ui/components/NuxSettingParts.kt"
    settings_controls_source = settings_controls.read_text(encoding="utf-8")
    for required in (
        "blAccountGlass(shape, nested = !selected)",
        "SettingSwitchRow",
        "SettingSliderRow",
        "NuxIconButton(",
        "fun NuxPickRow(",
        "blAccountGlass(shape, nested = !selected)",
        "checkedTrackColor",
        "activeTrackColor",
    ):
        if required not in settings_controls_source:
            raise SystemExit("Settings controls Liquid Glass integration is missing: " + required)

    settings_shell = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/AmberScreenParts.kt"
    settings_shell_source = settings_shell.read_text(encoding="utf-8")
    for required in (
        "Modifier.blAccountGlass(shape)",
        "internal fun AmberSectionLabel(",
        "internal fun AmberSideItem(",
        "BLAccountColors.ButtonBrush",
    ):
        if required not in settings_shell_source:
            raise SystemExit("Settings navigation / section glass is missing: " + required)

    settings_pages = app / "src/main/java/com/israadev/nuxlauncher/ui/components/AmberPage.kt"
    settings_pages_source = settings_pages.read_text(encoding="utf-8")
    for required in (
        "useLiquidGlassBackdrop",
        "LocalGlassBackdrop provides if (useLiquidGlassBackdrop) sharedBackdrop else null",
        "window.setBackgroundBlurRadius(32)",
        "Modifier.blAccountGlass",
    ):
        if required not in settings_pages_source:
            raise SystemExit("Settings page-window Liquid Glass is missing: " + required)

    settings_alerts = app / "src/main/java/com/israadev/nuxlauncher/ui/components/AmberDialogs.kt"
    settings_alerts_source = settings_alerts.read_text(encoding="utf-8")
    for required in (
        "Modifier.blAccountGlass(shape, nested = true)",
        "LocalBLAccountDarkGlass.current",
    ):
        if required not in settings_alerts_source:
            raise SystemExit("Settings alert-window Liquid Glass is missing: " + required)

    dialog_components = app / "src/main/java/com/israadev/nuxlauncher/ui/components/NuxComponents.kt"
    settings_dialog_source = dialog_components.read_text(encoding="utf-8")
    for required in (
        "val useLiquidGlassBackdrop = liquidGlassBackdrop || accountDarkGlass",
        "window.setBackgroundBlurRadius(30)",
        "LocalGlassBackdrop provides if (accountGlass) sharedBackdrop else null",
    ):
        if required not in settings_dialog_source:
            raise SystemExit("Settings standard / renderer dialog blur is missing: " + required)

    renderer_config = app / "src/main/java/com/israadev/nuxlauncher/ui/dialogs/NuxRendererV2ConfigDialog.kt"
    renderer_config_source = renderer_config.read_text(encoding="utf-8")
    if "LocalBLAccountDarkGlass.current" not in renderer_config_source or "blAccountGlass" not in renderer_config_source:
        raise SystemExit("Renderer V2 settings window is missing the Liquid Glass theme.")

    if 'currentTab == "features" || currentTab == "mods" || currentTab == "accounts" || currentTab == "crosshair" || currentTab == "settings"' not in dashboard_source:
        raise SystemExit("The user's blurred wallpaper is not assigned to the Settings tab.")

    # Ensure the startup welcome and first-run tutorial use the user's primary wallpaper and Liquid Glass.
    welcome = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLLaunchExperience.kt"
    welcome_source = welcome.read_text(encoding="utf-8")
    for required in (
        "private fun BLIntroSplash() = BLAccountTheme {",
        "fun BLGuideDialog(onDismiss: () -> Unit) = BLAccountTheme {",
        "R.drawable.bounty_background_primary",
        ".scale(1.06f).blur(22.dp)",
        ".blAccountGlass(RoundedCornerShape(30.dp))",
        ".blAccountGlass(RoundedCornerShape(28.dp))",
        "window.setBackgroundBlurRadius(34)",
        "LocalGlassBackdrop provides sharedBackdrop",
        "modifier = Modifier.blAccountGlass(RoundedCornerShape(12.dp), nested = true)",
        "BLSoundEffects.playStartup()",
        "delay(1500)",
        "first_spotlight_guide_091_done",
    ):
        if required not in welcome_source:
            raise SystemExit("Welcome Liquid Glass integration is missing: " + required)
    if "R.drawable.bounty_background_secondary" in welcome_source:
        raise SystemExit("The welcome screen must use only the primary user wallpaper.")
    if "onClick = { if (pageIndex < pages.lastIndex) pageIndex++ else complete() }" not in welcome_source:
        raise SystemExit("First-run greeting continue action was changed.")
    if "onClick = complete" not in welcome_source or "onClick = { pageIndex-- }" not in welcome_source:
        raise SystemExit("First-run greeting skip/back actions were changed.")

    # Ensure the second photo is used as a separate page backdrop, not blended over the Home image.
    if 'currentTab != "home" && currentTab != "gui_editor"' not in dashboard_source:
        raise SystemExit("The second user wallpaper is not assigned to non-home sections.")
    splash = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/BLLaunchExperience.kt"
    splash_source = splash.read_text(encoding="utf-8")
    if "R.drawable.bounty_background_secondary" in splash_source or "secondaryWallpaperAlpha" in splash_source:
        raise SystemExit("The welcome animation combines both wallpapers instead of using one image at a time.")
    if "R.drawable.bounty_background_primary" not in splash_source:
        raise SystemExit("The primary user wallpaper is missing from the welcome animation.")

    # Assert that the Control Editor has not been given scroll-entry motion.
    editor = app / "src/main/java/com/israadev/nuxlauncher/ui/screens/CustomGuiEditorScreen.kt"
    if editor.is_file() and "blScrollReveal" in editor.read_text(encoding="utf-8"):
        raise SystemExit("Control Editor unexpectedly contains scroll-entry animation.")

    print("\nBOUNTY CLIENT 1.2.0 patch chain applied. Starting Android compilation.", flush=True)

if __name__ == "__main__":
    main()
