import { createHash } from "node:crypto";
import { Agent, fetch as undiciFetch } from "undici";
import { fetchJavaRuntimeManifest } from "@xmcl/installer";

const signal = AbortSignal.timeout(120000);
const dispatcher = new Agent({
  connections: 4,
  connect: { timeout: 60000, autoSelectFamily: true },
  headersTimeout: 60000,
  bodyTimeout: 120000,
});

try {
  console.log("[java-smoke] Loading official Java 25 runtime manifest...");
  const manifest = await fetchJavaRuntimeManifest({
    target: "java-runtime-epsilon",
    dispatcher,
  });
  const entry = Object.entries(manifest.files || {}).find(([name, value]) =>
    /(^|\/)bin\/javaw?\.exe$/i.test(name) &&
    value?.type === "file" &&
    value.downloads?.raw?.url
  );
  if (!entry) throw new Error("Java 25 manifest does not contain bin/java.exe or bin/javaw.exe.");

  const [relativePath, file] = entry;
  const raw = file.downloads.raw;
  console.log("[java-smoke] Downloading " + relativePath + "...");
  const response = await undiciFetch(raw.url, { dispatcher, signal });
  if (!response.ok) throw new Error("Java runtime download failed with HTTP " + response.status);
  const bytes = Buffer.from(await response.arrayBuffer());
  const sha1 = createHash("sha1").update(bytes).digest("hex");

  if (raw.size && bytes.length !== raw.size) {
    throw new Error("Java runtime file size differs from the official manifest.");
  }
  if (raw.sha1 && sha1.toLowerCase() !== String(raw.sha1).toLowerCase()) {
    throw new Error("Java runtime file SHA-1 differs from the official manifest.");
  }
  console.log("[java-smoke] PASS: official Java 25 manifest and executable verified (" + bytes.length + " bytes).");
} finally {
  await dispatcher.close();
}
