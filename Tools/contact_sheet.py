"""Put the pictures of Tools/screenshot.sh into one image: Saved/NightShots/sheet.png"""
import glob
import os

from PIL import Image

folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "NightShots")
shots = sorted(glob.glob(folder + "/shot*.png"), key=lambda p: int(os.path.basename(p)[4:-4]))
rows = (len(shots) + 1) // 2
sheet = Image.new("RGB", (1600, 450 * rows))
for i, path in enumerate(shots):
    sheet.paste(Image.open(path).convert("RGB").resize((800, 450)), (i % 2 * 800, i // 2 * 450))
sheet.save(folder + "/sheet.png")
