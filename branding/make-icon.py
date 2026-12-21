from pathlib import Path
from PIL import Image, ImageDraw

out = Path("program_info")
out.mkdir(parents=True, exist_ok=True)

image = Image.new("RGBA", (256, 256), (10, 10, 10, 255))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((4, 4, 252, 252), radius=48, fill=(10, 10, 10, 255), outline=(72, 72, 72, 255), width=5)
white = (245, 245, 245, 255)
draw.line([(128, 38), (204, 82), (204, 170), (128, 214), (52, 170), (52, 82), (128, 38)], fill=white, width=13, joint="curve")
draw.line([(52, 82), (128, 126), (204, 82)], fill=white, width=13, joint="curve")
draw.line([(128, 126), (128, 214)], fill=white, width=13)
draw.line([(90, 102), (90, 184)], fill=white, width=9)
draw.line([(90, 102), (139, 102), (157, 115), (157, 132), (139, 144), (90, 144)], fill=white, width=9, joint="curve")
draw.line([(90, 144), (142, 144), (160, 158), (160, 171), (142, 184), (90, 184)], fill=white, width=9, joint="curve")
image.save(out / "bountylauncher.ico", format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
image.resize((256, 256), Image.Resampling.LANCZOS).save(out / "com.bountygaming.BountyLauncher_256.png")
print("Generated BOUNTY icon assets.")
