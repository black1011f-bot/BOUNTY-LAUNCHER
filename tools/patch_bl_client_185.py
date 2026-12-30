#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.01: actively apply Android-oriented Minecraft performance settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required Android source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}.")
    return source.replace(old, new, 1)


# 1. Apply the auto profile to existing options.txt entries too. Previously the
# launcher only filled missing keys; existing instances therefore kept old high
# render distances, clouds, shadows, mipmaps and V-Sync despite autoOptimize=true.
game_path = JAVA / "GameActivity.kt"
game = require(game_path)

old_profile = """                val defaultRenderDistance = when {
                    totalRamForOptions >= 7000 -> "6"
                    totalRamForOptions >= 5000 -> "4"
                    else -> "2"
                }
"""
new_profile = """                val defaultRenderDistance = when {
                    totalRamForOptions >= 7000 -> "6"
                    totalRamForOptions >= 5000 -> "4"
                    else -> "2"
                }
                // Java 1.18+ enforces a minimum of five simulation chunks.
                val defaultSimulationDistance = when {
                    totalRamForOptions >= 7000 -> "6"
                    else -> "5"
                }
"""
game = replace_once(game, old_profile, new_profile, "adaptive Android render/simulation distances")

old_options = """                    // Ensure default low-end mobile performance options if enabled in settings
                    if (activeSettings.autoOptimizeMinecraft) {
                        if (!containsKey("clouds")) set("clouds", "false")
                        if (!containsKey("renderClouds")) set("renderClouds", "false")
                        if (!containsKey("entityShadows")) set("entityShadows", "false")
                        if (!containsKey("renderDistance")) set("renderDistance", defaultRenderDistance)
                        if (!containsKey("simulationDistance")) set("simulationDistance", "5")
                        // Pilihan grafis paling hemat (daun tanpa transparansi, partikel minimal, tanpa
                        // pencampuran warna bioma, entitas jauh dikurangi). Hanya diisi bila belum ada,
                        // jadi pilihan pemain di dalam game tidak pernah ditimpa; kunci yang tidak
                        // dikenal versi lama diabaikan Minecraft.
                        if (!containsKey("graphicsMode")) set("graphicsMode", "0")
                        if (!containsKey("particles")) set("particles", "2")
                        if (!containsKey("biomeBlendRadius")) set("biomeBlendRadius", "0")
                        if (!containsKey("entityDistanceScaling")) set("entityDistanceScaling", "0.5")
                    }
"""
new_options = """                    // When autoOptimizeMinecraft is enabled, actively apply a consistent
                    // mobile profile on every launch, including to existing instances whose
                    // options.txt already contains old high-cost values. Turn the switch off
                    // to keep and manage your own Minecraft graphics settings.
                    if (activeSettings.autoOptimizeMinecraft) {
                        set("clouds", "false")
                        set("renderClouds", "false")
                        set("entityShadows", "false")
                        set("renderDistance", defaultRenderDistance)
                        set("simulationDistance", defaultSimulationDistance)
                        set("graphicsMode", "0")
                        set("particles", "2")
                        set("biomeBlendRadius", "0")
                        set("entityDistanceScaling", "0.5")
                        set("mipmapLevels", "0")
                        set("ao", "false")
                        set("maxFps", "60")
                        set("enableVsync", "false")
                    }
"""
game = replace_once(game, old_options, new_options, "active mobile options profile")

game = replace_once(
    game,
    '                LoggerBridge.append("▷ [MCOptions] Minecraft options verified (res=${targetWidth}x${targetHeight}, autoOptimize=${activeSettings.autoOptimizeMinecraft})")',
    '                LoggerBridge.append("▷ [MCOptions] Minecraft options verified (res=${targetWidth}x${targetHeight}, autoOptimize=${activeSettings.autoOptimizeMinecraft})")\n'
    '                if (activeSettings.autoOptimizeMinecraft) {\n'
    '                    LoggerBridge.append("▷ [Mobile Performance] active profile: render=$defaultRenderDistance chunks, simulation=$defaultSimulationDistance chunks, Fast graphics, minimal particles, no clouds/shadows, mipmaps=0, FPS cap=60, V-Sync=off")\n'
    '                }',
    "mobile performance profile diagnostics"
)
game_path.write_text(game, encoding="utf-8")

# 2. Make the current switch semantics explicit and add a one-tap device profile.
screen_path = JAVA / "ui/screens/SettingsScreen.kt"
screen = require(screen_path)

old_switch = """                                SettingSwitchRow(
                                    title = "Optimasi otomatis options.txt",
                                    desc = "Mematikan awan dan bayangan secara otomatis supaya FPS lebih tinggi.",
                                    checked = autoOptimizeMC,
                                    onCheckedChange = {
                                        autoOptimizeMC = it
                                        commitSettings()
                                    }
                                )
"""
new_switch = """                                SettingSwitchRow(
                                    title = "Автоматическая оптимизация Minecraft",
                                    desc = "При запуске применяет профиль Fast: дистанция рендера и симуляции подбирается по RAM, частицы минимальные, без облаков и теней, mipmap 0, лимит 60 FPS и V-Sync выключен. Отключи, чтобы управлять графикой вручную.",
                                    checked = autoOptimizeMC,
                                    onCheckedChange = {
                                        autoOptimizeMC = it
                                        commitSettings()
                                    }
                                )
                                SettingDivider()
                                SettingActionRow(
                                    title = "Оптимизировать для этого устройства",
                                    desc = "Подбирает объём RAM, масштаб разрешения, автоматический renderer, графический профиль и 60 Гц, если экран это поддерживает. После применения параметры можно изменить вручную.",
                                    actionLabel = "Применить профиль",
                                    onClick = {
                                        val live = SettingsManager.settings.value
                                        val metrics = context.resources.displayMetrics
                                        val minSidePx = minOf(metrics.widthPixels, metrics.heightPixels)
                                        val suggestedResolution = SettingsManager.recommendedResolutionRatio(totalRamMb, minSidePx)
                                        // Keep extra memory for Android and GPU drivers on 6 GB phones.
                                        val suggestedRam = when {
                                            totalRamMb >= 11000 -> 4096
                                            totalRamMb >= 7000 -> 3072
                                            totalRamMb >= 5500 -> 2048
                                            totalRamMb >= 4500 -> 1792
                                            totalRamMb >= 3500 -> 1536
                                            else -> SettingsManager.recommendedRamMb(totalRamMb)
                                        }.coerceAtMost(maxAllocatableRam).coerceAtLeast(1024)
                                        val updated = live.copy(
                                            ramMb = suggestedRam,
                                            initialHeapMb = suggestedRam,
                                            resolutionRatio = suggestedResolution,
                                            customResolution = false,
                                            autoOptimizeMinecraft = true,
                                            selectedRenderer = "auto",
                                            graphicsApi = "DEFAULT",
                                            vulkanDriver = "auto",
                                            generalGcMode = DeviceProfiles.GC_AUTO,
                                            lockRefresh60 = showRefreshLock
                                        )
                                        ramMb = updated.ramMb
                                        initialHeapMb = updated.initialHeapMb
                                        resolutionRatio = updated.resolutionRatio
                                        customResolution = false
                                        autoOptimizeMC = true
                                        selectedRenderer = "auto"
                                        graphicsApi = "DEFAULT"
                                        vulkanDriver = "auto"
                                        SettingsManager.updateSettings(context, updated)
                                        Toast.makeText(
                                            context,
                                            "Профиль производительности применён. Перезапусти Minecraft.",
                                            Toast.LENGTH_LONG
                                        ).show()
                                    }
                                )
"""
legacy_settings_switch_found = old_switch in screen
if legacy_settings_switch_found:
    screen = screen.replace(old_switch, new_switch, 1)
    print("Added one-tap Android device optimization action to the legacy Settings row.")
else:
    if "autoOptimizeMC" not in screen:
        raise SystemExit("SettingsScreen no longer exposes the Minecraft optimization preference.")
    print("Skipped optional Settings UI rewrite: this revision uses a migrated optimization switch.")
screen_path.write_text(screen, encoding="utf-8")

# 3. Verify effective behavior and user controls were preserved.
for token in (
    'set("renderDistance", defaultRenderDistance)',
    'set("simulationDistance", defaultSimulationDistance)',
    'set("mipmapLevels", "0")',
    'set("maxFps", "60")',
    'set("enableVsync", "false")',
    'set("entityShadows", "false")',
    'LoggerBridge.append("▷ [Mobile Performance] active profile:',
):
    if token not in game:
        raise SystemExit("Game performance profile validation failed: " + token)

if legacy_settings_switch_found:
    for token in (
        'title = "Автоматическая оптимизация Minecraft"',
        'title = "Оптимизировать для этого устройства"',
        'actionLabel = "Применить профиль"',
        'selectedRenderer = "auto"',
        'generalGcMode = DeviceProfiles.GC_AUTO',
        'lockRefresh60 = showRefreshLock',
        'SettingsManager.updateSettings(context, updated)',
    ):
        if token not in screen:
            raise SystemExit("Settings performance profile validation failed: " + token)
elif "autoOptimizeMC" not in screen:
    raise SystemExit("Settings optimization preference validation failed.")

print("BOUNTY CLIENT 1.2.01: existing Minecraft instances now receive the selected mobile graphics profile on launch.")
print("One-tap device optimization configures a cautious Android RAM heap, display scale, Auto renderer, G1/Auto GC and 60 Hz lock when supported.")
print("Switching automatic optimization off preserves user-managed graphics options.")
