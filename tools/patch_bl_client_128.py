#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.30: integrate BL-Aim Lab, its generated local world and quick-play launch."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"

def read(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required BL-Aim Lab integration source is missing: " + str(path))
    return path.read_text(encoding="utf-8")

def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"Could not safely patch {label}: expected one anchor, found {count}.")
    return source.replace(old, new, 1)

# 1. Copy the Compose screen and the version-compatible vanilla Anvil/NBT world writer.
screen_source = ROOT / "BL-CLIENT-ANDROID/BLAimLabScreen.kt"
screen_target = JAVA / "ui/screens/BLAimLabScreen.kt"
screen = read(screen_source)
for token in (
    "fun BLAimLabScreen(",
    "availableMinecraftVersions",
    "instanceGameDirectories",
    "AimGearCatalog",
    "FIVE_MINUTES",
    "INFINITE",
    "Tracking",
    "reactionTotalMs",
    "aimScore",
    "mouseChange.pressed",
    "com.israadev.nuxlauncher.ui.i18n.Text",
    "BLAimLabWorldGenerator.createOrUpdate",
    "Создать и запустить"
):
    if token not in screen:
        raise SystemExit("BL-Aim Lab screen is missing required behavior: " + token)
shutil.copy2(screen_source, screen_target)

world_source = ROOT / "BL-CLIENT-ANDROID/BLAimLabWorldGenerator.kt"
world_target = JAVA / "core/aimlab/BLAimLabWorldGenerator.kt"
world_target.parent.mkdir(parents=True, exist_ok=True)
world = read(world_source)
for token in (
    "object BLAimLabWorldGenerator",
    "createOrUpdate",
    "writeRegion",
    "writePlayerData",
    "WORLD_FOLDER",
    "SOURCE_DATA_VERSION"
):
    if token not in world:
        raise SystemExit("BL-Aim Lab world generator is missing required behavior: " + token)
shutil.copy2(world_source, world_target)

# 2. Add optional extra game arguments to the existing vanilla/Fabric/Forge launch path.
# This is used only for vanilla Quick Play on supported game releases; normal launches pass an empty list.
launcher_path = JAVA / "core/launch/GameLauncher.kt"
launcher = read(launcher_path)
new_launch_methods = """fun launch(context: Context, instance: Instance, account: UserAccount) {
        launch(context, instance, account, emptyList())
    }

    fun launch(context: Context, instance: Instance, account: UserAccount, additionalGameArgs: List<String>) {"""
launcher = replace_once(
    launcher,
    "fun launch(context: Context, instance: Instance, account: UserAccount) {",
    new_launch_methods,
    "GameLauncher.launch signature"
)
launcher = replace_once(
    launcher,
    "launchPreparedOffMain(appContext, instance, launchAccount)",
    "launchPreparedOffMain(appContext, instance, launchAccount, additionalGameArgs)",
    "launchPreparedOffMain call"
)
launcher = replace_once(
    launcher,
    "private suspend fun launchPreparedOffMain(appContext: Context, instance: Instance, account: UserAccount) {",
    "private suspend fun launchPreparedOffMain(appContext: Context, instance: Instance, account: UserAccount, additionalGameArgs: List<String>) {",
    "launchPreparedOffMain signature"
)
launcher = replace_once(
    launcher,
    "launchPrepared(appContext, instance, account)",
    "launchPrepared(appContext, instance, account, additionalGameArgs)",
    "launchPrepared call"
)
launcher = replace_once(
    launcher,
    "private fun launchPrepared(context: Context, instance: Instance, account: UserAccount): Intent {",
    "private fun launchPrepared(context: Context, instance: Instance, account: UserAccount, additionalGameArgs: List<String>): Intent {",
    "launchPrepared signature"
)
old_args = """            if (forgeLaunch != null) {
                putStringArrayListExtra(GameActivity.EXTRA_EXTRA_JVM_ARGS, ArrayList(forgeLaunch.jvmArgs))
                putStringArrayListExtra(GameActivity.EXTRA_EXTRA_GAME_ARGS, ArrayList(forgeLaunch.gameArgs))
            }
"""
new_args = """            if (forgeLaunch != null) {
                putStringArrayListExtra(GameActivity.EXTRA_EXTRA_JVM_ARGS, ArrayList(forgeLaunch.jvmArgs))
            }
            val combinedGameArgs = ArrayList<String>()
            forgeLaunch?.gameArgs?.let { combinedGameArgs.addAll(it) }
            combinedGameArgs.addAll(additionalGameArgs)
            if (combinedGameArgs.isNotEmpty()) {
                putStringArrayListExtra(GameActivity.EXTRA_EXTRA_GAME_ARGS, combinedGameArgs)
            }
"""
launcher = replace_once(launcher, old_args, new_args, "additional game-argument forwarding")
if "additionalGameArgs: List<String>" not in launcher or "combinedGameArgs.addAll(additionalGameArgs)" not in launcher:
    raise SystemExit("Quick Play arguments are not forwarded to GameActivity.")
write(launcher_path, launcher)

# 3. Ensure the shared hamburger contains the Aim Lab item and maps its label to a real route.
chrome_path = JAVA / "ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_path)
item = 'BLQuickNavItem("Aim Lab", "aimlab", Icons.Outlined.GpsFixed)'
if item not in chrome:
    anchor = '    BLQuickNavItem("Прицел", "crosshair", Icons.Outlined.Adjust),\n'
    if chrome.count(anchor) != 1:
        raise SystemExit("Could not locate the Crosshair item in the shared hamburger.")
    chrome = chrome.replace(anchor, anchor + "    " + item + ",\n", 1)

route = '    "Aim Lab" -> "aimlab"\n'
if route not in chrome:
    anchor = '    "Прицел" -> "crosshair"\n'
    if chrome.count(anchor) != 1:
        raise SystemExit("Could not locate the Crosshair route in the hamburger mapper.")
    chrome = chrome.replace(anchor, anchor + route, 1)
write(chrome_path, chrome)

# 4. Connect Aim Lab to DashboardScreen with installed Java instance directories and account identity.
dashboard_path = JAVA / "ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_path)
route_block = """                            "aimlab" -> BLAimLabScreen(
                                onNavigateBack = { currentTab = "home" },
                                currentMinecraftVersion = selectedInstance?.mcVersion,
                                availableMinecraftVersions = instances
                                    .filter { it.isDownloaded && it.loader != "starling" && it.loader != "horizon" }
                                    .map { it.mcVersion }
                                    .distinct(),
                                instanceGameDirectories = instances
                                    .filter { it.isDownloaded && it.loader != "starling" && it.loader != "horizon" }
                                    .distinctBy { it.mcVersion }
                                    .associate { it.mcVersion to InstanceManager.getInstanceGameDir(context, it) },
                                playerUuid = currentAccount?.uuid.orEmpty(),
                                playerName = currentAccount?.username ?: "Player",
                                onLaunchArena = { worldFolder, version ->
                                    val targetInstance = instances.firstOrNull {
                                        it.mcVersion == version && it.isDownloaded && it.loader != "starling" && it.loader != "horizon"
                                    }
                                    val account = currentAccount
                                    if (targetInstance == null || account == null) {
                                        android.widget.Toast.makeText(
                                            context,
                                            "Выбери аккаунт и установленный экземпляр этой версии.",
                                            android.widget.Toast.LENGTH_LONG
                                        ).show()
                                    } else {
                                        val numbers = version.split('.').mapNotNull { it.toIntOrNull() }.take(2)
                                        val quickPlaySupported = numbers.size >= 2 &&
                                            (numbers[0] > 1 || (numbers[0] == 1 && numbers[1] >= 20))
                                        val extraArgs = if (quickPlaySupported) {
                                            listOf("--quickPlaySingleplayer", worldFolder)
                                        } else {
                                            emptyList()
                                        }
                                        if (!quickPlaySupported) {
                                            android.widget.Toast.makeText(
                                                context,
                                                "Арена создана. В меню Minecraft открой «Одиночная игра» и выбери BOUNTY AIM LAB.",
                                                android.widget.Toast.LENGTH_LONG
                                            ).show()
                                        } else {
                                            android.widget.Toast.makeText(
                                                context,
                                                "Запускаю BOUNTY AIM LAB...",
                                                android.widget.Toast.LENGTH_SHORT
                                            ).show()
                                        }
                                        GameLauncher.launch(context, targetInstance, account, extraArgs)
                                    }
                                },
                                modifier = Modifier.fillMaxSize()
                            )
"""
anchor = '                            "mods" -> ModsScreen(\n'
if '"aimlab" -> BLAimLabScreen(' not in dashboard:
    if dashboard.count(anchor) != 1:
        raise SystemExit("Could not safely locate the DashboardScreen route insertion point.")
    dashboard = dashboard.replace(anchor, route_block + anchor, 1)
else:
    start = dashboard.index('                            "aimlab" -> BLAimLabScreen(')
    end = dashboard.index('\n                            "mods" -> ModsScreen(', start)
    dashboard = dashboard[:start] + route_block.rstrip() + dashboard[end:]
if dashboard.count('"aimlab" -> BLAimLabScreen(') != 1:
    raise SystemExit("DashboardScreen must contain exactly one Aim Lab route.")
if "instanceGameDirectories = instances" not in dashboard or "GameLauncher.launch(context, targetInstance, account, extraArgs)" not in dashboard:
    raise SystemExit("Aim Lab is not connected to the selected installed Minecraft instance.")
write(dashboard_path, dashboard)

# 5. Final integration assertions.
chrome = read(chrome_path)
dashboard = read(dashboard_path)
launcher = read(launcher_path)
if item not in chrome or route not in chrome:
    raise SystemExit("Aim Lab is not connected to the shared hamburger navigation.")
if '"aimlab" -> BLAimLabScreen(' not in dashboard:
    raise SystemExit("Aim Lab screen route is missing.")
if "BLAimLabWorldGenerator.createOrUpdate" not in screen_target.read_text(encoding="utf-8"):
    raise SystemExit("Aim Lab cannot create a native local Minecraft save.")
if "combinedGameArgs.addAll(additionalGameArgs)" not in launcher:
    raise SystemExit("Quick Play arguments are not passed to the game.")
print("BOUNTY CLIENT 1.0.30: Aim Lab trainer, local Anvil arena, version-filtered player inventory and Quick Play integration applied.")
