import test from "node:test";
import assert from "node:assert/strict";
import { recommendPerformanceSettings } from "../src/performance-recommendations.js";

test("recommends high settings for a capable PC", () => {
  const result = recommendPerformanceSettings(
    { ramMb: 32768, logicalCores: 12, cpu: "High-end CPU", gpu: "NVIDIA GeForce RTX" },
    { totalMb: 32768, maxRamMb: 28672 },
  );
  assert.equal(result.tier, "high");
  assert.equal(result.graphicsPreset, "high");
  assert.equal(result.ramMb, 6144);
});

test("recommends balanced settings when GPU cannot be identified", () => {
  const result = recommendPerformanceSettings(
    { ramMb: 16384, logicalCores: 8, gpu: "Не удалось определить" },
    { totalMb: 16384, maxRamMb: 14336 },
  );
  assert.equal(result.graphicsPreset, "balanced");
  assert.equal(result.ramMb, 4096);
});

test("recommends maximum FPS for weak PCs and software graphics", () => {
  const result = recommendPerformanceSettings(
    { ramMb: 4096, logicalCores: 4, gpu: "Microsoft Basic Display Adapter" },
    { totalMb: 4096, maxRamMb: 2048 },
  );
  assert.equal(result.graphicsPreset, "low");
  assert.equal(result.ramMb, 2048);
});

test("does not throw when hardware fields are missing or malformed", () => {
  for (const hardware of [undefined, null, [], "bad", { ramMb: "NaN", logicalCores: {}, cpu: 7, gpu: null }]) {
    const result = recommendPerformanceSettings(hardware, null);
    assert.ok(["low", "balanced", "high"].includes(result.tier));
    assert.ok(["low", "balanced", "high"].includes(result.graphicsPreset));
    assert.ok(Number.isFinite(result.ramMb));
    assert.ok(result.ramMb >= 1024);
  }
});

test("uses detected memory fallback and never exceeds the reported launcher cap", () => {
  const result = recommendPerformanceSettings(
    { logicalCores: 8, gpu: "NVIDIA GeForce RTX" },
    { totalMb: 8192, maxRamMb: 3072 },
  );
  assert.equal(result.ramMb, 3072);
});
