#!/usr/bin/env python3
"""BOUNTY CLIENT 1.2.0 welcome overlay and missing legacy BL-Menu settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app/src/main/java/com/israadev/nuxlauncher"

launch = APP / "ui/screens/BLLaunchExperience.kt"
if not launch.is_file():
    raise SystemExit(f"BL launch experience not found: {launch}")
s = launch.read_text(encoding="utf-8")
start = s.find("private fun BLIntroSplash()")
end = s.find("\nprivate data class GuidePage", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate the exact intro splash composable.")
part = s[start:end]
part = part.replace(
    "Box(Modifier.fillMaxSize()) {",
    "Box(Modifier.fillMaxSize().background(Color(0xF207090C))) {",
    1
)
if "background(Color(0xF207090C))" not in part:
    raise SystemExit("Welcome overlay opaque backdrop could not be applied.")
s = s[:start] + part + s[end:]
old_scrim = "background(Color(0x3D0A1420))"
if old_scrim in s:
    s = s.replace(old_scrim, "background(Color(0xE60A1420))", 1)
elif "background(Color(0xE60A1420))" not in s:
    raise SystemExit("Cannot fix the first-run guide overlay transparency.")
launch.write_text(s, encoding="utf-8")

menu = APP / "BLClientBMenu.kt"
if not menu.is_file():
    raise SystemExit(f"Modern BL-Menu source not found: {menu}")
b = menu.read_text(encoding="utf-8")
gyro_anchor = '                            BMenuSectionTitle("Гироскоп")'
gyro_controls = """                            BMenuSettingToggle("Включить гироскоп", "Поворот камеры движением устройства",
                                gyroEnabled) { onGyroEnabledChange(it) }
                            BMenuSettingSlider("Чувствительность гироскопа", "Скорость поворота камеры",
                                gyroSensitivity, 25..400) { newValue ->
                                onGyroSensitivityChange(newValue)
                            }
"""
if "Включить гироскоп" not in b:
    if b.count(gyro_anchor) != 1:
        raise SystemExit("Cannot find the new BL-Menu gyro section to restore its old controls.")
    b = b.replace(gyro_anchor, gyro_anchor + "\n" + gyro_controls.rstrip(), 1)
record_anchor = '                            BMenuSectionTitle("Параметры записи")'
record_controls = """                            BMenuSettingToggle("Записывать микрофон", "Добавлять звук микрофона в запись",
                                settings.recordMic) { enabled ->
                                onUpdateSettings { it.copy(recordMic = enabled) }
                            }
                            BMenuSettingToggle("Защита от перегрева", "Автоматически ограничивать запись при высокой температуре",
                                settings.recordThermalGuard) { enabled ->
                                onUpdateSettings { it.copy(recordThermalGuard = enabled) }
                            }
"""
if "Записывать микрофон" not in b:
    if b.count(record_anchor) != 1:
        raise SystemExit("Cannot find recording settings section to restore microphone/thermal controls.")
    b = b.replace(record_anchor, record_controls + record_anchor, 1)
menu.write_text(b, encoding="utf-8")

# Fail closed: the important legacy settings must appear as persisted controls, not labels.
for required in (
    "gyroEnabled", "gyroSensitivity", "settings.recordMic",
    "settings.recordThermalGuard", "onGyroEnabledChange",
    "onGyroSensitivityChange",
):
    if required not in b:
        raise SystemExit(f"Missing restored legacy BL-Menu setting: {required}")
if "Color(0xF207090C)" not in launch.read_text(encoding="utf-8"):
    raise SystemExit("Welcome screen may still reveal the main page through its transparent overlay.")
print("BOUNTY CLIENT 1.2.0: welcome overlay opacity fixed; gyro enable/sensitivity and recording microphone/thermal settings restored.")
