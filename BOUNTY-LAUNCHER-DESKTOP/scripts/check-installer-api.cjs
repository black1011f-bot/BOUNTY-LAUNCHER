const rawInstaller = require("@xmcl/installer");
const installer = {
  ...(rawInstaller.default && typeof rawInstaller.default === "object" ? rawInstaller.default : {}),
  ...rawInstaller,
};
const core = require("@xmcl/core");

const required = [
  "getVersionList",
  "installTask",
  "installDependenciesTask",
  "installFabric",
  "getLoaderArtifactListFor",
  "fetchJavaRuntimeManifest",
];
const report = Object.fromEntries(required.map((name) => [name, typeof installer[name]]));
console.log("BOUNTY XMCL installer API:", JSON.stringify(report));
console.log("BOUNTY XMCL all installer exports:", Object.keys(installer).sort().join(", "));
console.log("BOUNTY XMCL core API:", JSON.stringify({
  VersionParse: typeof core.Version?.parse,
  launch: typeof core.launch,
}));
const undici = require("undici");
console.log("BOUNTY Undici Agent:", typeof undici.Agent);
const missing = required.filter((name) => typeof installer[name] !== "function");
if (missing.length) {
  throw new Error("Missing @xmcl/installer API exports: " + missing.join(", "));
}
if (typeof undici.Agent !== "function") {
  throw new Error("Missing undici.Agent required for bounded, IPv4/IPv6-aware downloads.");
}
if (typeof core.Version?.parse !== "function" || typeof core.launch !== "function") {
  throw new Error("Missing @xmcl/core API exports required by the launcher.");
}
