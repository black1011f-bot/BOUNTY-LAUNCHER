import os from "node:os";
import path from "node:path";
import { Agent } from "undici";
import { mkdtemp, rm, stat } from "node:fs/promises";
import { Version } from "@xmcl/core";
import * as installerModule from "@xmcl/installer";

const installerApi = {
  ...(installerModule.default && typeof installerModule.default === "object" ? installerModule.default : {}),
  ...installerModule,
};
const { getVersionList, installTask, installDependenciesTask } = installerApi;
const requestedVersions = ["a1.2.6", "b1.7.3", "1.8.9", "1.12.2", "1.16.5", "1.20.1"];
const signal = AbortSignal.timeout(25 * 60 * 1000);
const dispatcher = new Agent({
  connections: 4,
  connect: { timeout: 60000, autoSelectFamily: true },
  headersTimeout: 60000,
  bodyTimeout: 120000,
});
const installOptions = {
  signal,
  agent: { dispatcher },
  dispatcher,
  assetsDownloadConcurrency: 4,
  librariesDownloadConcurrency: 4,
};
const tempRoot = await mkdtemp(path.join(os.tmpdir(), "bounty-minecraft-smoke-"));

try {
  console.log("[smoke] Loading the complete official Minecraft version catalog...");
  const manifestResponse = await fetch("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json", { signal });
  if (!manifestResponse.ok) throw new Error("Official version manifest returned HTTP " + manifestResponse.status);
  const manifest = await manifestResponse.json();
  if (!Array.isArray(manifest?.versions)) throw new Error("Official version manifest is malformed.");
  for (const requiredType of ["release", "snapshot", "old_beta", "old_alpha"]) {
    if (!manifest.versions.some((entry) => entry.type === requiredType)) {
      throw new Error("Official manifest does not contain required version category: " + requiredType);
    }
  }
  const latestRelease = manifest.latest?.release;
  const targets = [...new Set([...requestedVersions, latestRelease])];
  for (const versionId of targets) {
    const entry = manifest.versions.find((item) => item.id === versionId);
    if (!entry) throw new Error("Official catalog does not contain Minecraft " + versionId);
    console.log("[smoke] Installing official Minecraft " + versionId + " (" + entry.type + ")...");
    const install = installTask(entry, tempRoot, installOptions);
    await install.startAndWait({
      onStart: () => console.log("[smoke] Install task started: " + versionId),
      onFailed: (_task, error) => console.error("[smoke] Install task failed:", error?.message || error),
    });
    const installed = await Version.parse(tempRoot, versionId);
    if (!installed) throw new Error("Installed metadata could not be parsed for " + versionId);
    const clientJar = path.join(tempRoot, "versions", versionId, versionId + ".jar");
    const jarStat = await stat(clientJar);
    if (!jarStat.isFile() || jarStat.size < 100000) throw new Error("Minecraft client JAR is missing or unexpectedly small: " + versionId);
    const dependencies = installDependenciesTask(installed, installOptions);
    await dependencies.startAndWait({
      onFailed: (_task, error) => console.error("[smoke] Dependency task failed:", error?.message || error),
    });
    if (!(await Version.parse(tempRoot, versionId))) throw new Error("Metadata invalid after dependencies for " + versionId);
    console.log("[smoke] PASS: " + versionId + " · " + jarStat.size + " bytes · metadata and dependencies verified.");
  }
  console.log("[smoke] PASS: complete manifest includes release, snapshot, old_beta and old_alpha; installed " + targets.join(", ") + ".");

} finally {
  await rm(tempRoot, { recursive: true, force: true });
  await dispatcher.close();
  console.log("[smoke] Temporary game files removed.");
}
