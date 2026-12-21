import { Agent, fetch as undiciFetch } from "undici";
import { ModrinthV2Client } from "@xmcl/modrinth";
import { getNetworkRetryDelay, isRetryableNetworkError } from "../src/network-retry.js";

const dispatcher = new Agent({
  connections: 3,
  connect: { timeout: 30000, autoSelectFamily: true },
  headersTimeout: 30000,
  bodyTimeout: 45000,
});
const signal = AbortSignal.timeout(90000);

async function catalogFetch(input, init = {}) {
  const headers = new Headers(init.headers || {});
  headers.set("user-agent", "BOUNTY-LAUNCHER-CI/3.1.3 (catalog smoke test)");
  let lastError;
  for (let attempt = 1; attempt <= 4; attempt += 1) {
    try {
      const response = await undiciFetch(input, { ...init, headers, dispatcher, signal });
      if (![408, 425, 429, 500, 502, 503, 504].includes(response.status)) return response;
      const error = new Error("Temporary HTTP " + response.status);
      error.status = response.status;
      lastError = error;
      await response.body?.cancel();
    } catch (error) {
      if (signal.aborted) throw error;
      lastError = error;
      if (!isRetryableNetworkError(error)) throw error;
    }
    if (attempt < 4) await new Promise(resolve => setTimeout(resolve, getNetworkRetryDelay(attempt)));
  }
  throw lastError || new Error("Modrinth request failed after retries.");
}

try {
  const client = new ModrinthV2Client({ fetch: catalogFetch });
  console.log("[catalog] Searching Modrinth for Fabric API...");
  const search = await client.searchProjects({
    query: "Fabric API",
    facets: JSON.stringify([["project_type:mod"]]),
    index: "relevance",
    limit: 10,
  });
  const project = (search.hits || []).find(item => item.project_id === "P7dR8mSH");
  if (!project?.project_id) throw new Error("Modrinth search returned no Fabric API project.");

  console.log("[catalog] Resolving compatible Fabric files for Minecraft 1.20.4...");
  const versions = await client.getProjectVersions(project.project_id, {
    loaders: ["fabric"],
    gameVersions: ["1.20.4"],
  }, signal);
  const file = (versions || []).flatMap(version => version.files || []).find(item => item?.url && item?.filename);
  if (!file) throw new Error("Modrinth returned no Fabric API file for Minecraft 1.20.4.");

  console.log("[catalog] Checking the file CDN with a one-byte range request...");
  const response = await catalogFetch(file.url, { headers: { Range: "bytes=0-0" } });
  if (!response.ok) {
    const message = await response.text().catch(() => "");
    throw new Error("Modrinth file CDN returned HTTP " + response.status + " " + message.slice(0, 180));
  }
  await response.body?.cancel();
  console.log("[catalog] PASS: search, compatible version lookup and file CDN are reachable.");
} finally {
  await dispatcher.close();
}
