const fs = require("node:fs");
const path = require("node:path");
const sharp = require("sharp");

async function main() {
  const root = path.resolve(__dirname, "..");
  const sourcePath = path.join(root, "assets", "source-icon.b64");
  const outputPath = path.join(root, "assets", "BOUNTY-LAUNCHER.ico");

  const encoded = fs.readFileSync(sourcePath, "utf8").replace(/\s+/g, "");
  const source = Buffer.from(encoded, "base64");
  if (source.length < 16) {
    throw new Error("The original BOUNTY avatar source is empty or damaged.");
  }

  const metadata = await sharp(source).metadata();
  if (!metadata.width || !metadata.height) {
    throw new Error("Cannot read the original BOUNTY avatar dimensions.");
  }

  const png = await sharp(source)
    .rotate()
    .resize(256, 256, {
      fit: "contain",
      background: { r: 0, g: 0, b: 0, alpha: 0 },
      kernel: "lanczos3",
    })
    .png({ compressionLevel: 9 })
    .toBuffer();

  const header = Buffer.alloc(22);
  header.writeUInt16LE(0, 0);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(1, 4);
  header.writeUInt8(0, 6);
  header.writeUInt8(0, 7);
  header.writeUInt8(0, 8);
  header.writeUInt8(0, 9);
  header.writeUInt16LE(1, 10);
  header.writeUInt16LE(32, 12);
  header.writeUInt32LE(png.length, 14);
  header.writeUInt32LE(22, 18);

  fs.writeFileSync(outputPath, Buffer.concat([header, png]));
  console.log("Prepared BOUNTY avatar " + metadata.width + "x" + metadata.height + " -> 256x256.");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
