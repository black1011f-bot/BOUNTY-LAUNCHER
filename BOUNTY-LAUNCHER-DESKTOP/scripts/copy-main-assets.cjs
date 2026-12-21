const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const dist = path.join(root, "dist");
fs.mkdirSync(dist, { recursive: true });
fs.copyFileSync(path.join(root, "preload.cjs"), path.join(dist, "preload.cjs"));

const overlayJarSource = path.join(root, "game-overlay", "build", "libs", "bounty-overlay-1.0.0.jar");
const overlayTarget = path.join(dist, "overlay");
if (!fs.existsSync(overlayJarSource)) {
  throw new Error("The bundled BOUNTY Minecraft overlay jar was not built: " + overlayJarSource);
}
fs.mkdirSync(overlayTarget, { recursive: true });
fs.copyFileSync(overlayJarSource, path.join(overlayTarget, "bounty-overlay-1.0.0.jar"));

const licenseSource = path.join(root, "licenses");
const licenseTarget = path.join(dist, "licenses");
if (fs.existsSync(licenseSource)) {
  fs.mkdirSync(licenseTarget, { recursive: true });
  for (const file of fs.readdirSync(licenseSource)) {
    const source = path.join(licenseSource, file);
    if (fs.statSync(source).isFile()) {
      fs.copyFileSync(source, path.join(licenseTarget, file));
    }
  }
}
