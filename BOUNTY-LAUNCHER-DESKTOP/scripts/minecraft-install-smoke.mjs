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
const versionId = "26.4.1";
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
  console.log("[smoke] Loading official Minecraft version catalog...");
  const manifest = await getVersionList({ signal });
  const entry = manifest?.versions?.find((item) => item.id === versionId);
  if (!entry) throw new Error("Official catalog does not contain Minecraft " + versionId);

  console.log("[smoke] Downloading and installing official Minecraft " + versionId + "...");
  const install = installTask(entry, tempRoot, installOptions);
  await install.startAndWait({
    onStart: () => console.log("[smoke] Installation task started."),
    onFailed: (_task, error) => console.error("[smoke] Install task failed:", error?.message || error),
  });

  console.log("[smoke] Parsing the installed version metadata...");
  const installed = await Version.parse(tempRoot, versionId);
  if (!installed) throw new Error("Installed Minecraft metadata could not be parsed.");

  const clientJar = path.join(tempRoot, "versions", versionId, versionId + ".jar");
  const jarStat = await stat(clientJar);
  if (!jarStat.isFile() || jarStat.size < 1000000) {
    throw new Error("Minecraft client JAR is missing or unexpectedly small.");
  }

  console.log("[smoke] Verifying required game libraries...");
  const dependencies = installDependenciesTask(installed, installOptions);
  await dependencies.startAndWait({
    onFailed: (_task, error) => console.error("[smoke] Dependency task failed:", error?.message || error),
  });

  const parsedAgain = await Version.parse(tempRoot, versionId);
  if (!parsedAgain) throw new Error("Minecraft profile became unreadable after dependency installation.");

  console.log("[smoke] PASS: official Minecraft " + versionId +
    " installed; client JAR " + jarStat.size + " bytes; metadata and dependencies verified.");
} finally {
  await rm(tempRoot, { recursive: true, force: true });
  await dispatcher.close();
  console.log("[smoke] Temporary game files removed.");
}
