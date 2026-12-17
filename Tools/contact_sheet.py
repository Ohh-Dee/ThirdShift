"""Put the pictures of Tools/screenshot.sh into one image: Saved/NightShots/sheet.png

Usage: python3 Tools/contact_sheet.py [numbers of the pictures, for example 3 5 6]
"""
import glob
import os
import sys

from PIL import Image

folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "NightShots")
shots = sorted(glob.glob(folder + "/shot*.png"), key=lambda p: int(os.path.basename(p)[4:-4]))
if sys.argv[1:]:
    shots = [folder + "/shot%s.png" % n for n in sys.argv[1:]]
rows = (len(shots) + 1) // 2
sheet = Image.new("RGB", (1600, 450 * rows))
for i, path in enumerate(shots):
    sheet.paste(Image.open(path).convert("RGB").resize((800, 450)), (i % 2 * 800, i // 2 * 450))
sheet.save(folder + "/sheet.png")
