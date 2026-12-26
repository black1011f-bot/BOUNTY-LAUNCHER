package com.israadev.nuxlauncher.ui.control

import android.content.Context
import android.os.Build
import android.os.PowerManager
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withContext
import java.io.File
import kotlin.math.roundToInt

private data class BLRawCpuCounters(
    val total: Long,
    val idle: Long,
    val perCore: Map<String, Pair<Long, Long>>,
    val process: Long
)
private data class BLCpuMetrics(
    val totalPercent: Int? = null,
    val processPercent: Int? = null,
    val cores: List<Pair<String, Int>> = emptyList(),
    val frequencyMhz: Int? = null,
    val temperatureC: Float? = null,
    val thermal: String = "—",
    val appRamMb: Int? = null,
    val totalRamMb: Int? = null,
    val availableRamMb: Int? = null,
    val gpuPercent: Int? = null,
    val gpuFrequencyMhz: Int? = null,
    val gpuTemperatureC: Float? = null,
    val coreFrequenciesMhz: List<Pair<String, Int>> = emptyList()
)
private data class BLSystemSample(
    val counters: BLRawCpuCounters,
    val frequencyMhz: Int?,
    val temperatureC: Float?,
    val thermal: String,
    val appRamMb: Int?,
    val totalRamMb: Int?,
    val availableRamMb: Int?,
    val gpuPercent: Int?,
    val gpuFrequencyMhz: Int?,
    val gpuTemperatureC: Float?,
    val coreFrequenciesMhz: List<Pair<String, Int>>
)

/** Live Steam-like monitor. Unavailable device metrics are displayed as —, never estimated. */
@Composable
internal fun BLCpuMonitorOverlay(
    fps: Int,
    modifier: Modifier = Modifier,
    onOpenMenu: () -> Unit
) {
    val context = LocalContext.current
    var expanded by remember { mutableStateOf(false) }
    var metrics by remember { mutableStateOf(BLCpuMetrics()) }

    LaunchedEffect(context) {
        var previous = withContext(Dispatchers.IO) { readBLSystemSample(context) }
        while (isActive) {
            delay(1_000L)
            val current = withContext(Dispatchers.IO) { readBLSystemSample(context) }
            metrics = calculateBLMetrics(previous, current)
            previous = current
        }
    }

    val fpsLabel = if (fps > 0) "$fps FPS" else "FPS —"
    val frameTime = if (fps > 0) "≈" + (1000f / fps).roundToInt().toString() + " ms" else "—"
    val cpuLabel = metrics.totalPercent?.let { it.toString() + "%" } ?: "—"
    val tempLabel = metrics.temperatureC?.let { String.format(java.util.Locale.US, "%.1f°C", it) } ?: "—"
    val ramLabel = metrics.appRamMb?.let { it.toString() + " MB" } ?: "—"

    Surface(
        modifier = modifier.width(226.dp),
        color = Color(0xEE141414),
        contentColor = Color.White,
        shape = RoundedCornerShape(13.dp),
        border = BorderStroke(1.dp, Color(0xFFBDBDBD).copy(alpha = 0.28f)),
        shadowElevation = 10.dp
    ) {
        Column(
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(
                    modifier = Modifier.weight(1f).clip(RoundedCornerShape(6.dp)).clickable(onClick = onOpenMenu),
                    verticalArrangement = Arrangement.spacedBy(2.dp)
                ) {
                    androidx.compose.material3.Text(
                        "BL PERFORMANCE", color = Color(0xFFBDBDBD), fontSize = 9.sp,
                        fontWeight = FontWeight.Bold, letterSpacing = 1.sp, maxLines = 1
                    )
                    androidx.compose.material3.Text(
                        fpsLabel + "  ·  " + frameTime, color = Color.White,
                        fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1
                    )
                }
                Box(
                    modifier = Modifier.clip(RoundedCornerShape(8.dp))
                        .background(Color.White.copy(alpha = 0.10f))
                        .border(1.dp, Color(0xFFBDBDBD).copy(alpha = 0.22f), RoundedCornerShape(8.dp))
                        .clickable { expanded = !expanded }
                        .padding(horizontal = 9.dp, vertical = 7.dp),
                    contentAlignment = Alignment.Center
                ) {
                    androidx.compose.material3.Text(
                        if (expanded) "−" else "+", color = Color.White,
                        fontSize = 15.sp, fontWeight = FontWeight.Bold
                    )
                }
                Spacer(Modifier.width(6.dp))
                Box(
                    modifier = Modifier.clip(RoundedCornerShape(8.dp))
                        .background(Color.White).clickable(onClick = onOpenMenu)
                        .padding(horizontal = 9.dp, vertical = 8.dp),
                    contentAlignment = Alignment.Center
                ) {
                    androidx.compose.material3.Text(
                        "MENU", color = Color(0xFF050505), fontSize = 9.sp, fontWeight = FontWeight.Black
                    )
                }
            }

            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                BLMetricCell("CPU", cpuLabel, Modifier.weight(1f))
                BLMetricCell("TEMP", tempLabel, Modifier.weight(1f))
                BLMetricCell("APP RAM", ramLabel, Modifier.weight(1f))
            }

            if (expanded) {
                Box(Modifier.fillMaxWidth().height(1.dp).background(Color(0xFFBDBDBD).copy(alpha = 0.24f)))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    BLMetricLine("CPU PROCESS", metrics.processPercent?.let { it.toString() + "%" } ?: "—")
                    BLMetricLine("THERMAL", metrics.thermal)
                }
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    BLMetricLine("FREQUENCY", metrics.frequencyMhz?.let { it.toString() + " MHz" } ?: "—")
                    BLMetricLine("FRAME TIME", frameTime)
                }
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    BLMetricLine("DEVICE RAM", metrics.totalRamMb?.let { it.toString() + " MB" } ?: "—")
                    BLMetricLine("AVAILABLE", metrics.availableRamMb?.let { it.toString() + " MB" } ?: "—")
                }
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    BLMetricLine("GPU LOAD", metrics.gpuPercent?.let { "$it%" } ?: "—")
                    BLMetricLine("GPU CLOCK", metrics.gpuFrequencyMhz?.let { "$it MHz" } ?: "—")
                }
                BLMetricLine("GPU TEMP", metrics.gpuTemperatureC?.let { String.format(java.util.Locale.US, "%.1f°C", it) } ?: "—")
                androidx.compose.material3.Text(
                    "CPU CORES", color = Color(0xFFBDBDBD), fontSize = 9.sp,
                    fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp
                )
                if (metrics.cores.isEmpty()) {
                    androidx.compose.material3.Text("Данные ядер недоступны", color = Color(0xFFBDBDBD), fontSize = 10.sp)
                } else {
                    metrics.cores.take(8).forEach { core ->
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(7.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            androidx.compose.material3.Text(
                                core.first.uppercase(), color = Color(0xFFBDBDBD),
                                fontSize = 9.sp, modifier = Modifier.width(34.dp)
                            )
                            Box(
                                modifier = Modifier.weight(1f).height(5.dp)
                                    .clip(RoundedCornerShape(8.dp))
                                    .background(Color.White.copy(alpha = 0.10f))
                            ) {
                                Box(
                                    modifier = Modifier.fillMaxWidth(core.second.coerceIn(0, 100) / 100f)
                                        .height(5.dp).clip(RoundedCornerShape(8.dp))
                                        .background(Color(0xFFD8DEE7))
                                )
                            }
                            androidx.compose.material3.Text(
                                core.second.toString() + "%" + (
                                    metrics.coreFrequenciesMhz.firstOrNull { it.first == core.first }
                                        ?.second?.let { " · \${it}MHz" } ?: ""
                                ), color = Color.White,
                                fontSize = 9.sp, fontWeight = FontWeight.SemiBold
                            )
                        }
                    }
                }
                androidx.compose.material3.Text(
                    "CPU % — доля общей мощности всех ядер. Frame time рассчитан из FPS; температура и частота зависят от доступа прошивки.",
                    color = Color(0xFFBDBDBD), fontSize = 8.sp, lineHeight = 11.sp, maxLines = 3,
                    overflow = TextOverflow.Ellipsis
                )
            }
        }
    }
}

@Composable
private fun BLMetricCell(label: String, value: String, modifier: Modifier = Modifier) {
    Column(
        modifier = modifier.clip(RoundedCornerShape(8.dp))
            .background(Color(0xFF292929).copy(alpha = 0.78f))
            .padding(horizontal = 6.dp, vertical = 6.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        androidx.compose.material3.Text(
            label, color = Color(0xFFBDBDBD), fontSize = 8.sp,
            fontWeight = FontWeight.Bold, maxLines = 1
        )
        androidx.compose.material3.Text(
            value, color = Color.White, fontSize = 11.sp,
            fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis
        )
    }
}
@Composable
private fun BLMetricLine(label: String, value: String) {
    Row(horizontalArrangement = Arrangement.spacedBy(5.dp), verticalAlignment = Alignment.CenterVertically) {
        androidx.compose.material3.Text(label, color = Color(0xFFBDBDBD), fontSize = 8.sp, fontWeight = FontWeight.Bold)
        androidx.compose.material3.Text(value, color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.SemiBold)
    }
}

private fun readBLSystemSample(context: Context): BLSystemSample {
    val counters = readBLCpuCounters()
    val coreFrequencies = File("/sys/devices/system/cpu").listFiles()
        ?.filter { it.name.matches(Regex("cpu[0-9]+")) }
        ?.mapNotNull { dir ->
            readBLLong(File(dir, "cpufreq/scaling_cur_freq"))?.div(1000L)?.toInt()?.let { dir.name to it }
        }
        .orEmpty()
    val frequencies = coreFrequencies.map { it.second }
    val temp = readBLCpuTemperature()
    val thermal = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
        try {
            val power = context.getSystemService(Context.POWER_SERVICE) as? PowerManager
            when (power?.currentThermalStatus) {
                PowerManager.THERMAL_STATUS_NONE -> "NORMAL"
                PowerManager.THERMAL_STATUS_LIGHT -> "LIGHT"
                PowerManager.THERMAL_STATUS_MODERATE -> "MODERATE"
                PowerManager.THERMAL_STATUS_SEVERE -> "SEVERE"
                PowerManager.THERMAL_STATUS_CRITICAL -> "CRITICAL"
                PowerManager.THERMAL_STATUS_EMERGENCY -> "EMERGENCY"
                PowerManager.THERMAL_STATUS_SHUTDOWN -> "SHUTDOWN"
                else -> "—"
            }
        } catch (_: Throwable) { "—" }
    } else "—"
    return BLSystemSample(
        counters = counters,
        frequencyMhz = frequencies.takeIf { it.isNotEmpty() }?.average()?.roundToInt(),
        temperatureC = temp,
        thermal = thermal,
        appRamMb = readBLProcKb("/proc/self/status", "VmRSS")?.div(1024L)?.toInt(),
        totalRamMb = readBLProcKb("/proc/meminfo", "MemTotal")?.div(1024L)?.toInt(),
        availableRamMb = readBLProcKb("/proc/meminfo", "MemAvailable")?.div(1024L)?.toInt(),
        gpuPercent = readBLGpuUsage(),
        gpuFrequencyMhz = readBLGpuFrequencyMhz(),
        gpuTemperatureC = readBLGpuTemperature(),
        coreFrequenciesMhz = coreFrequencies
    )
}

private fun calculateBLMetrics(previous: BLSystemSample, current: BLSystemSample): BLCpuMetrics {
    val totalDelta = (current.counters.total - previous.counters.total).coerceAtLeast(0L)
    val idleDelta = (current.counters.idle - previous.counters.idle).coerceAtLeast(0L)
    val total = if (totalDelta > 0L)
        (((totalDelta - idleDelta).coerceAtLeast(0L) * 100L / totalDelta).toInt()).coerceIn(0, 100)
    else null
    val procDelta = (current.counters.process - previous.counters.process).coerceAtLeast(0L)
    val process = if (totalDelta > 0L) (procDelta * 100L / totalDelta).toInt().coerceIn(0, 100) else null
    val cores = current.counters.perCore.mapNotNull { entry ->
        val before = previous.counters.perCore[entry.key] ?: return@mapNotNull null
        val dt = (entry.value.first - before.first).coerceAtLeast(0L)
        val di = (entry.value.second - before.second).coerceAtLeast(0L)
        if (dt <= 0L) null else entry.key to (((dt - di).coerceAtLeast(0L) * 100L / dt).toInt().coerceIn(0, 100))
    }.sortedBy { it.first.removePrefix("cpu").toIntOrNull() ?: Int.MAX_VALUE }
    return BLCpuMetrics(
        totalPercent = total,
        processPercent = process,
        cores = cores,
        frequencyMhz = current.frequencyMhz,
        temperatureC = current.temperatureC,
        thermal = current.thermal,
        appRamMb = current.appRamMb,
        totalRamMb = current.totalRamMb,
        availableRamMb = current.availableRamMb,
        gpuPercent = current.gpuPercent,
        gpuFrequencyMhz = current.gpuFrequencyMhz,
        gpuTemperatureC = current.gpuTemperatureC,
        coreFrequenciesMhz = current.coreFrequenciesMhz
    )
}

private fun readBLCpuCounters(): BLRawCpuCounters {
    val lines = try { File("/proc/stat").readLines() } catch (_: Throwable) { emptyList() }
    val cores = linkedMapOf<String, Pair<Long, Long>>()
    var total = 0L
    var idle = 0L
    lines.filter { it.startsWith("cpu") }.forEach { line ->
        val parts = line.trim().split(Regex("\\s+"))
        if (parts.size < 5) return@forEach
        val values = parts.drop(1).mapNotNull { it.toLongOrNull() }
        if (values.size < 4) return@forEach
        val sum = values.sum()
        val idleTicks = values[3] + (values.getOrNull(4) ?: 0L)
        if (parts[0] == "cpu") { total = sum; idle = idleTicks }
        else cores[parts[0]] = sum to idleTicks
    }
    return BLRawCpuCounters(total, idle, cores, readBLProcessCpuTicks())
}
private fun readBLProcessCpuTicks(): Long = try {
    val stat = File("/proc/self/stat").readText()
    val end = stat.lastIndexOf(')')
    if (end < 0) 0L else {
        val fields = stat.substring(end + 1).trim().split(Regex("\\s+"))
        (fields.getOrNull(11)?.toLongOrNull() ?: 0L) + (fields.getOrNull(12)?.toLongOrNull() ?: 0L)
    }
} catch (_: Throwable) { 0L }

private fun readBLCpuTemperature(): Float? {
    val zones = File("/sys/class/thermal").listFiles()
        ?.filter { it.name.startsWith("thermal_zone") }.orEmpty()
    for (zone in zones) try {
        val type = File(zone, "type").readText().trim().lowercase()
        if (!type.contains("cpu") && !type.contains("soc") && !type.contains("tsens") && !type.contains("cluster")) continue
        val raw = File(zone, "temp").readText().trim().toFloatOrNull() ?: continue
        val celsius = when { raw > 10_000f -> raw / 1000f; raw > 200f -> raw / 10f; else -> raw }
        if (celsius in 0f..125f) return celsius
    } catch (_: Throwable) { }
    return null
}

/** GPU counters are vendor-specific. Only report values from readable kernel nodes. */
private fun readBLGpuUsage(): Int? {
    val kgsl = File("/sys/class/kgsl/kgsl-3d0/gpubusy")
    try {
        if (kgsl.canRead()) {
            val values = kgsl.readText().trim().split(Regex("\\s+")).mapNotNull { it.toLongOrNull() }
            if (values.size >= 2 && values[1] > 0L) {
                return (values[0] * 100L / values[1]).toInt().coerceIn(0, 100)
            }
        }
    } catch (_: Throwable) { }
    val devfreq = File("/sys/class/devfreq").listFiles().orEmpty()
    for (device in devfreq) {
        val label = (device.name + " " + runCatching { File(device, "name").readText() }.getOrDefault(""))
            .lowercase()
        if (!label.contains("gpu") && !label.contains("mali") && !label.contains("kgsl") && !label.contains("adreno")) continue
        try {
            val raw = File(device, "load").takeIf { it.canRead() }?.readText()?.trim() ?: continue
            val first = raw.substringBefore("@").toIntOrNull()
            if (first != null && first in 0..100) return first
        } catch (_: Throwable) { }
    }
    return null
}

private fun readBLGpuFrequencyMhz(): Int? {
    val candidates = ArrayList<File>()
    candidates.add(File("/sys/class/kgsl/kgsl-3d0/devfreq/cur_freq"))
    File("/sys/class/devfreq").listFiles().orEmpty().forEach { dir ->
        val label = (dir.name + " " + runCatching { File(dir, "name").readText() }.getOrDefault(""))
            .lowercase()
        if (label.contains("gpu") || label.contains("mali") || label.contains("kgsl") || label.contains("adreno")) {
            candidates.add(File(dir, "cur_freq"))
        }
    }
    return candidates.mapNotNull { file ->
        try {
            if (!file.canRead()) return@mapNotNull null
            val raw = file.readText().trim().toLongOrNull() ?: return@mapNotNull null
            when {
                raw >= 100_000_000L -> (raw / 1_000_000L).toInt()
                raw >= 100_000L -> (raw / 1_000L).toInt()
                raw > 0L -> raw.toInt()
                else -> null
            }
        } catch (_: Throwable) { null }
    }.maxOrNull()
}

private fun readBLGpuTemperature(): Float? {
    val zones = File("/sys/class/thermal").listFiles()
        ?.filter { it.name.startsWith("thermal_zone") }.orEmpty()
    for (zone in zones) try {
        val type = File(zone, "type").readText().trim().lowercase()
        if (!type.contains("gpu") && !type.contains("graphics") && !type.contains("g3d")) continue
        val raw = File(zone, "temp").readText().trim().toFloatOrNull() ?: continue
        val celsius = when { raw > 10_000f -> raw / 1000f; raw > 200f -> raw / 10f; else -> raw }
        if (celsius in 0f..125f) return celsius
    } catch (_: Throwable) { }
    return null
}

private fun readBLProcKb(path: String, key: String): Long? = try {
    File(path).useLines { lines ->
        lines.firstOrNull { it.startsWith("$key:") }?.substringAfter(":")?.trim()
            ?.substringBefore(" ")?.toLongOrNull()
    }
} catch (_: Throwable) { null }
private fun readBLLong(file: File): Long? = try { file.readText().trim().toLongOrNull() } catch (_: Throwable) { null }
