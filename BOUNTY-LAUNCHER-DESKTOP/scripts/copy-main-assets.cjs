const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const dist = path.join(root, "dist");
fs.mkdirSync(dist, { recursive: true });
fs.copyFileSync(path.join(root, "preload.cjs"), path.join(dist, "preload.cjs"));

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
