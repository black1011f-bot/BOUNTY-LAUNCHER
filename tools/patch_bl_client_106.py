#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.5: native Vanilla stretch, independent of Fabric/Forge mods."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.5 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

prefs = r"""package com.israadev.nuxlauncher.core.settings

import android.content.Context

data class BLStretchConfig(
    val enabled: Boolean = false,
    val widthPercent: Float = 100f,
    val heightPercent: Float = 100f,
    val mode: String = "free"
)

object BLStretchPrefs {
    private const val PREFS = "bl_client_stretch"

    fun load(context: Context): BLStretchConfig {
        val p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val oldAspect = p.getFloat("target_aspect", 4f / 3f)
        val oldScale = (oldAspect / (16f / 9f)).coerceIn(0.5f, 1.5f) * 100f
        return BLStretchConfig(
            enabled = p.getBoolean("enabled", false),
            widthPercent = p.getFloat("width_percent", oldScale).coerceIn(50f, 150f),
            heightPercent = p.getFloat("height_percent", 100f).coerceIn(50f, 150f),
            mode = p.getString("mode", "free")?.takeIf { it == "free" || it == "proportional" } ?: "free"
        )
    }

    fun save(context: Context, config: BLStretchConfig) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putBoolean("enabled", config.enabled)
            .putFloat("width_percent", config.widthPercent.coerceIn(50f, 150f))
            .putFloat("height_percent", config.heightPercent.coerceIn(50f, 150f))
            .putString("mode", if (config.mode == "proportional") "proportional" else "free")
            .apply()
    }
}
"""
write(JAVA + "/core/settings/BLStretchPrefs.kt", prefs)

screen = r"""package com.israadev.nuxlauncher.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import com.israadev.nuxlauncher.ui.i18n.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.israadev.nuxlauncher.core.settings.BLStretchConfig
import com.israadev.nuxlauncher.core.settings.BLStretchPrefs
import com.israadev.nuxlauncher.ui.theme.amberGlass

@Composable
fun BLStretchSettingsScreen(onNavigateBack: () -> Unit, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    var cfg by remember(context) { mutableStateOf(BLStretchPrefs.load(context)) }
    fun update(next: BLStretchConfig) {
        cfg = next
        BLStretchPrefs.save(context, next)
    }
    val shape = RoundedCornerShape(18.dp)

    Column(
        modifier.fillMaxSize().background(Color.Black).verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Настройка растяга", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 21.sp)
                Text("Встроенная функция клиента — работает на Vanilla без модов.", color = Color.White.copy(alpha = 0.66f), fontSize = 12.sp)
            }
            Box(
                Modifier.clip(RoundedCornerShape(12.dp)).background(Color.White)
                    .clickable(onClick = onNavigateBack).padding(horizontal = 16.dp, vertical = 9.dp)
            ) {
                Text("Назад", color = Color.Black, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
        }

        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Включить растяг", color = Color.White, fontWeight = FontWeight.SemiBold)
                    Text("Изменяет размер игрового буфера при запуске Minecraft.", color = Color.White.copy(alpha = 0.62f), fontSize = 11.sp)
                }
                Switch(checked = cfg.enabled, onCheckedChange = { update(cfg.copy(enabled = it)) })
            }
            Text("Применяется автоматически при следующем запуске игры. Fabric, Forge и NeoForge не требуются.", color = Color.White.copy(alpha = 0.60f), fontSize = 11.sp)
        }

        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Вид растяжения", color = Color.White, fontWeight = FontWeight.Bold)
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("free" to "Свободное", "proportional" to "Сохранять пропорции").forEach { (id, label) ->
                    val active = cfg.mode == id
                    Box(
                        Modifier.weight(1f).clip(RoundedCornerShape(11.dp))
                            .background(if (active) Color.White else Color.Black.copy(alpha = 0.30f))
                            .border(1.dp, Color.White.copy(alpha = if (active) 0.95f else 0.22f), RoundedCornerShape(11.dp))
                            .clickable {
                                update(if (id == "proportional") cfg.copy(mode = id, heightPercent = cfg.widthPercent) else cfg.copy(mode = id))
                            }.padding(horizontal = 10.dp, vertical = 11.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(label, color = if (active) Color.Black else Color.White, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
        }

        Column(Modifier.fillMaxWidth().clip(shape).amberGlass(shape).padding(14.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Text("Ширина: \${cfg.widthPercent.toInt()}%", color = Color.White, fontWeight = FontWeight.SemiBold)
            Slider(
                value = cfg.widthPercent,
                onValueChange = { value ->
                    update(cfg.copy(widthPercent = value, heightPercent = if (cfg.mode == "proportional") value else cfg.heightPercent))
                },
                valueRange = 50f..150f
            )
            Text("Высота: \${cfg.heightPercent.toInt()}%", color = Color.White, fontWeight = FontWeight.SemiBold)
            Slider(
                value = cfg.heightPercent,
                onValueChange = { update(cfg.copy(heightPercent = it)) },
                valueRange = 50f..150f,
                enabled = cfg.mode == "free"
            )
            if (cfg.mode == "proportional") {
                Text("Высота меняется вместе с шириной, чтобы сохранить пропорции.", color = Color.White.copy(alpha = 0.60f), fontSize = 11.sp)
            } else {
                Text("Ширину и высоту можно настраивать независимо.", color = Color.White.copy(alpha = 0.60f), fontSize = 11.sp)
            }
        }

        Box(
            Modifier.clip(RoundedCornerShape(12.dp)).border(1.dp, Color.White.copy(alpha = 0.30f), RoundedCornerShape(12.dp))
                .clickable { update(BLStretchConfig(enabled = cfg.enabled)) }
                .padding(horizontal = 16.dp, vertical = 10.dp)
        ) {
            Text("Сбросить настройки", color = Color.White, fontWeight = FontWeight.SemiBold, fontSize = 12.sp)
        }
    }
}
"""
screen = screen.replace(r"\${", "${")
write(JAVA + "/ui/screens/BLStretchSettingsScreen.kt", screen)

game_rel = JAVA + "/GameActivity.kt"
game = read(game_rel)
game = game.replace("import com.israadev.nuxlauncher.core.settings.BountyStretchInstaller\n", "")
if "import com.israadev.nuxlauncher.core.settings.BLStretchPrefs" not in game:
    game = game.replace(
        "import com.israadev.nuxlauncher.core.controls.ControlLayoutManager\n",
        "import com.israadev.nuxlauncher.core.controls.ControlLayoutManager\nimport com.israadev.nuxlauncher.core.settings.BLStretchPrefs\n",
        1
    )

start = game.find("    private fun getScaledDisplayDimensions(): Pair<Int, Int> {")
if start < 0:
    raise SystemExit("native game surface sizing method was not found")
end = game.find("\n    /**", start)
if end < 0:
    raise SystemExit("end of game surface sizing method was not found")
method = r"""    private fun getScaledDisplayDimensions(): Pair<Int, Int> {
        val settings = SettingsManager.settings.value
        val (rawW, rawH) = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val bounds = windowManager.currentWindowMetrics.bounds
            Pair(bounds.width(), bounds.height())
        } else {
            val dm = android.util.DisplayMetrics()
            @Suppress("DEPRECATION")
            windowManager.defaultDisplay.getRealMetrics(dm)
            Pair(dm.widthPixels, dm.heightPixels)
        }
        val screenW = maxOf(rawW, rawH)
        val screenH = minOf(rawW, rawH)

        val baseSize = if (settings.customResolution) {
            CustomResolution.gameSize(settings, screenW, screenH)
        } else {
            val ratio = (settings.resolutionRatio / 100f).coerceIn(0.35f, 1.5f)
            Pair((screenW * ratio).roundToInt(), (screenH * ratio).roundToInt())
        }

        val stretch = BLStretchPrefs.load(this)
        if (!stretch.enabled) return baseSize

        val widthScale = (stretch.widthPercent / 100f).coerceIn(0.5f, 1.5f)
        val heightScale = if (stretch.mode == "proportional") {
            widthScale
        } else {
            (stretch.heightPercent / 100f).coerceIn(0.5f, 1.5f)
        }

        val outputWidth = (baseSize.first * widthScale).roundToInt().coerceAtLeast(320)
        val outputHeight = (baseSize.second * heightScale).roundToInt().coerceAtLeast(240)
        return Pair(outputWidth, outputHeight)
    }"""
game = game[:start] + method + game[end:]
if "BountyStretchInstaller" in game:
    raise SystemExit("old Stretch installer reference remains in GameActivity")
write(game_rel, game)

dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
dashboard, count = re.subn(
    r'\n\s*val stretchConfig = BLStretchPrefs\.load\(context\)\s*'
    r'val stretchGameDir = InstanceManager\.getInstanceDir\(context, inst\)\s*'
    r'val stretchInstalled = BountyStretchInstaller\.prepare\([\s\S]*?\)\s*'
    r'if \(stretchConfig\.enabled && !stretchInstalled\) \{\s*'
    r'Toast\.makeText\(context,[\s\S]*?Toast\.LENGTH_LONG\s*\)\.show\(\)\s*'
    r'\}\s*(?=val targetRuntime =)',
    "\n            ",
    dashboard,
    count=1
)
if count != 1 and "BountyStretchInstaller" in dashboard:
    raise SystemExit("could not safely remove the old Fabric-only Stretch installer")
dashboard = dashboard.replace("import com.israadev.nuxlauncher.core.settings.BountyStretchInstaller\n", "")
dashboard = dashboard.replace("import com.israadev.nuxlauncher.core.settings.BLStretchPrefs\n", "")
if "BountyStretchInstaller" in dashboard:
    raise SystemExit("old Stretch installer reference remains in DashboardScreen")
write(dashboard_rel, dashboard)

chrome_rel = JAVA + "/ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_rel)
chrome = chrome.replace('MobileNavItem("Растяг", "stretch", Icons.Outlined.Tune)',
                        'MobileNavItem("Настройка растяга", "stretch", Icons.Outlined.Tune)')
if 'MobileNavItem("Настройка растяга", "stretch"' not in chrome:
    raise SystemExit("Stretch menu entry was not renamed")
write(chrome_rel, chrome)

old_asset = APP / "src/main/assets/bl_client_stretch_fabric_1.21.jar"
if old_asset.exists():
    old_asset.unlink()

prefs_text = read("src/main/java/com/israadev/nuxlauncher/core/settings/BLStretchPrefs.kt")
screen_text = read("src/main/java/com/israadev/nuxlauncher/ui/screens/BLStretchSettingsScreen.kt")
game_text = read(game_rel)
dashboard_text = read(dashboard_rel)
if "BountyStretchInstaller" in prefs_text + screen_text + game_text + dashboard_text:
    raise SystemExit("legacy Stretch mod installer remains in the built client")
if "BLStretchPrefs.load(this)" not in game_text:
    raise SystemExit("native game surface is not connected to Stretch preferences")
if "Настройка растяга" not in screen_text or "Настройка растяга" not in chrome:
    raise SystemExit("native Stretch screen/menu title is missing")

print("BOUNTY CLIENT 1.0.5: Vanilla stretch is built into the native game surface; no Fabric/Forge mod or Stretch JAR is required.")
