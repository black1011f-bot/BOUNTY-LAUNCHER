const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..", "..");
const iconSource = path.join(root, "BountyLauncher", "Resources", "BOUNTY-LAUNCHER.ico");
const publicDir = path.join(__dirname, "..", "public");
const licenseSource = path.join(__dirname, "..", "licenses");
const licenseTarget = path.join(publicDir, "licenses");

fs.mkdirSync(publicDir, { recursive: true });
if (!fs.existsSync(iconSource)) {
  throw new Error("The BOUNTY app icon was not found at " + iconSource);
}
fs.copyFileSync(iconSource, path.join(publicDir, "bounty.ico"));

if (fs.existsSync(licenseSource)) {
  fs.mkdirSync(licenseTarget, { recursive: true });
  for (const file of fs.readdirSync(licenseSource)) {
    const source = path.join(licenseSource, file);
    if (fs.statSync(source).isFile()) {
      fs.copyFileSync(source, path.join(licenseTarget, file));
    }
  }
}
console.log("BOUNTY icon and license notices copied.");
