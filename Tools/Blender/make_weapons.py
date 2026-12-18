"""The guard's pistol and shotgun.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/make_weapons.py

The barrel points along +X. The pivot is in the middle of the grip, where the hand closes around it.
Socket "Muzzle" is the end of the barrel: the flash and the sound come from there.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_blender import Model, start


def pistol():
    """A .45 service pistol, 22 cm long."""
    m = Model("SM_Pistol")
    lean = (0, 17, 0)  # The grip leans back.
    m.box((-0.5, 0, -0.5), (4.8, 2.4, 10), "GunMetal", turn=lean, bevel=0.35)
    for side in (-1, 1):
        m.box((-0.5, side * 1.35, -0.8), (3.8, 0.5, 7.5), "Wood", turn=lean, bevel=0.15)
    m.box((-2, 0, -5.8), (5, 2.6, 0.8), "GunMetal", turn=lean)                  # Magazine base
    m.box((7, 0, 5.2), (17, 2.3, 1.8), "GunMetal", bevel=0.2)                   # Frame
    m.box((7.3, 0, 7.5), (20.5, 2.6, 2.9), "GunMetal", bevel=0.4)               # Slide
    for i in range(6):
        for side in (-1, 1):
            m.box((-1.8 + i * 0.6, side * 1.32, 7.5), (0.25, 0.12, 2.2), "Plastic")
    m.box((8.5, 1.28, 8.3), (4, 0.15, 1.1), "Plastic")                          # Ejection port
    m.cylinder((17.7, 0, 7.6), 0.75, 0.6, "Plastic", axis="x", sides=12)        # Barrel hole
    m.box((-1.5, 0, 9.2), (0.9, 1.6, 0.7), "Plastic")                           # Rear sight
    m.box((16.3, 0, 9.2), (1.1, 0.4, 0.7), "Plastic")                           # Front sight
    m.box((-3.6, 0, 7.2), (1.4, 0.8, 1.8), "GunMetal", turn=(0, 25, 0))         # Hammer
    m.box((5.4, 0, 1.4), (5.6, 0.9, 0.5), "GunMetal")                           # Trigger guard
    m.box((8, 0, 2.9), (0.5, 0.9, 3.3), "GunMetal")
    m.box((4.4, 0, 3.2), (0.6, 0.7, 2.4), "Plastic", turn=(0, -12, 0))          # Trigger
    m.socket("Muzzle", (18.5, 0, 7.6))
    m.export()


def shotgun():
    """A pump-action shotgun, about one metre long."""
    m = Model("SM_Shotgun")
    m.box((0, 0, 0.5), (4.5, 3, 9), "Wood", turn=(0, 28, 0), bevel=0.7)         # Grip of the stock
    m.box((-18, 0, 0.5), (30, 3.6, 9), "Wood", turn=(0, 7, 0), bevel=0.9)       # Stock
    m.box((-33.5, 0, -1.6), (1.8, 3.8, 12), "Plastic", turn=(0, 7, 0), bevel=0.3)  # Rubber plate at the shoulder
    m.box((12, 0, 6.2), (22, 3.6, 6), "GunMetal", bevel=0.5)                    # Receiver
    m.box((14, 1.82, 7), (7, 0.2, 2.4), "Plastic")                              # Ejection port
    m.cylinder((45, 0, 8), 1.25, 46, "GunMetal", axis="x", sides=14)            # Barrel
    m.cylinder((68.1, 0, 8), 0.9, 0.4, "Plastic", axis="x", sides=14)
    m.cylinder((41, 0, 5), 1.3, 38, "GunMetal", axis="x", sides=14)             # Magazine tube
    m.cylinder((60.5, 0, 5), 1.5, 2, "GunMetal", axis="x", sides=14)
    m.box((61, 0, 6.5), (1.6, 1.2, 4), "GunMetal")
    m.cylinder((38, 0, 5), 2.4, 15, "Wood", axis="x", sides=10)                 # Pump
    for i in range(6):
        m.cylinder((32.5 + i * 2.2, 0, 5), 2.6, 0.7, "Wood", axis="x", sides=10)
    m.cylinder((66.5, 0, 9.5), 0.35, 0.9, "Paper", sides=8)                     # Bead sight
    m.box((8.5, 0, 0.4), (7, 1, 0.5), "GunMetal")                               # Trigger guard
    m.box((11.8, 0, 1.8), (0.5, 1, 3), "GunMetal")
    m.box((7.6, 0, 1.9), (0.6, 0.7, 2.6), "Plastic", turn=(0, -12, 0))          # Trigger
    m.socket("Muzzle", (68.5, 0, 8))
    m.export()


start()
pistol()
shotgun()
print("WEAPONS OK")  # The SMG is made from Oscar's Firearms kit now: make_kit_guns.py
