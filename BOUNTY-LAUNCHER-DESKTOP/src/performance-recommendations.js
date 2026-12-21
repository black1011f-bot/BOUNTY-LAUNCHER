const UNKNOWN = "Не удалось определить";

function positiveNumber(value) {
  const number = Number(value);
  return Number.isFinite(number) && number > 0 ? Math.floor(number) : 0;
}

function safeText(value) {
  return typeof value === "string" ? value.trim() : "";
}

export function recommendPerformanceSettings(rawHardware, rawMemory = {}) {
  const hardware = rawHardware && typeof rawHardware === "object" ? rawHardware : {};
  const memory = rawMemory && typeof rawMemory === "object" ? rawMemory : {};

  const totalRamMb = positiveNumber(hardware.ramMb) || positiveNumber(memory.totalMb);
  const reportedMaxRamMb = positiveNumber(memory.maxRamMb);
  const logicalCores = positiveNumber(hardware.logicalCores);
  const cpu = safeText(hardware.cpu);
  const gpu = safeText(hardware.gpu);
  const gpuUnknown = !gpu || /не удалось определить|unknown|not detected/i.test(gpu);
  const softwareGpu = /microsoft basic|basic render|swiftshader|llvmpipe|software raster/i.test(gpu);
  const integratedWeakGpu = /intel.*(uhd|hd graphics)|radeon graphics(?!.*rx)|vega/i.test(gpu);

  const safeMaximum = reportedMaxRamMb || (totalRamMb > 2048 ? totalRamMb - 2048 : Math.floor(totalRamMb / 2 / 512) * 512);
  const maxRamMb = Math.max(1024, safeMaximum || 2048);

  let tier = "low";
  let graphicsPreset = "low";
  let explanation = "Часть ресурсов оставлена Windows и фоновым приложениям.";

  if (!totalRamMb && !logicalCores && gpuUnknown) {
    explanation = "Характеристики определить не удалось. Выбраны безопасные настройки с минимальной нагрузкой.";
  } else if (softwareGpu || integratedWeakGpu || (totalRamMb > 0 && totalRamMb < 6144) || (logicalCores > 0 && logicalCores <= 2)) {
    tier = "low";
    graphicsPreset = "low";
    explanation = softwareGpu || integratedWeakGpu
      ? "Обнаружена базовая или встроенная графика. Выбран режим максимального FPS."
      : "Для ограниченных ресурсов выбран режим максимального FPS.";
  } else if ((totalRamMb > 0 && totalRamMb < 12288) || (logicalCores > 0 && logicalCores <= 4) || gpuUnknown) {
    tier = "balanced";
    graphicsPreset = "balanced";
    explanation = gpuUnknown
      ? "Видеокарта не определена, поэтому выбран осторожный сбалансированный режим."
      : "Ресурсы компьютера подходят для сбалансированной графики.";
  } else {
    tier = "high";
    graphicsPreset = "high";
    explanation = "Обнаружен достаточный запас оперативной памяти и процессорных ресурсов.";
  }

  const targetRamMb = tier === "high" ? 6144 : tier === "balanced" ? 4096 : 2048;
  const ramMb = Math.max(1024, Math.min(targetRamMb, maxRamMb));
  const snappedRamMb = Math.max(1024, Math.floor(ramMb / 512) * 512);

  return {
    tier,
    graphicsPreset,
    ramMb: snappedRamMb,
    totalRamMb,
    logicalCores,
    cpu: cpu || UNKNOWN,
    gpu: gpu || UNKNOWN,
    detected: Boolean(totalRamMb || logicalCores || (!gpuUnknown && gpu)),
    explanation,
  };
}
