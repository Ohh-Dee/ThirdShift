"""Make all textures from math: no photos, no downloads. They repeat without visible seams.

Run: python3 Tools/Textures/make_textures.py        Output: SourceArt/Generated/Textures/

T_TS_<Name>.png    color, almost grey on purpose: the material instance adds the color (tint)
T_TS_<Name>_N.png  normal map: fake bumps that react to light
T_TS_<Name>_H.png  height map: white = high. The material uses it for real depth (POM)
T_TS_Grime.png     mask: white = dirty
"""
import os

import numpy as np
from PIL import Image

SIZE = 1024
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "SourceArt", "Generated", "Textures")
rng = np.random.default_rng(1996)  # A fixed seed: running again gives the same pictures.
Y, X = np.mgrid[0:SIZE, 0:SIZE] / SIZE  # 0 to 1 across the picture


def unit(a):
    """Stretch values to 0..1."""
    return (a - a.min()) / (a.max() - a.min())


def noise(detail, power=2.0, stretch=(1, 1)):
    """Cloudy noise that repeats. It is made from waves that fit the picture exactly, so the edges always match.

    detail: size of the largest blobs (low = big). power: higher = smoother. stretch=(small, 1) makes streaks along Y.
    """
    fx = np.fft.fftfreq(SIZE) * SIZE * stretch[0]
    fy = np.fft.fftfreq(SIZE)[:, None] * SIZE * stretch[1]
    distance = np.sqrt(fx ** 2 + fy ** 2)
    strength = np.where(distance >= detail, 1.0 / np.maximum(distance, 1e-6) ** power, 0)
    waves = np.fft.fft2(rng.normal(size=(SIZE, SIZE))) * strength
    return unit(np.real(np.fft.ifft2(waves)))


def save(name, grey, warm=(1, 1, 1)):
    rgb = np.clip(grey[..., None] * np.array(warm), 0, 1)
    Image.fromarray((rgb * 255).astype(np.uint8)).save(os.path.join(OUT, "T_TS_%s.png" % name))


def save_normal(name, height, strength):
    """Turn a height map into a normal map. np.roll looks at the neighbour pixel and wraps around the edge."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, -dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_TS_%s_N.png" % name))


def save_height(name, height):
    Image.fromarray((np.clip(height, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_TS_%s_H.png" % name))


def lines(value, count, width):
    """1 on thin lines, repeated count times, else 0. Width is a part of one repeat."""
    position = (value * count) % 1.0
    return ((position < width / 2) | (position > 1 - width / 2)).astype(float)


def paint():
    """Old wall paint: nearly smooth, with roller texture."""
    fine = noise(60, 1.0)
    save("Paint", 0.80 + 0.10 * noise(2) + 0.06 * fine)
    save_normal("Paint", fine, 3)


def concrete():
    base = 0.5 * noise(2, 1.6) + 0.35 * noise(20, 1.2) + 0.15 * rng.random((SIZE, SIZE))
    pits = noise(50, 1.0) > 0.74
    save("Concrete", 0.45 + 0.4 * base - 0.15 * pits, (1, 0.99, 0.96))
    save_normal("Concrete", base - 0.3 * pits, 5)


def carpet():
    """Office carpet tiles, 50 cm each. Every other tile is turned, so its threads run the other way."""
    threads = rng.random((SIZE, SIZE))
    across = unit(threads + np.roll(threads, 1, 1) + np.roll(threads, 2, 1) + np.roll(threads, 3, 1))
    along = unit(threads + np.roll(threads, 1, 0) + np.roll(threads, 2, 0) + np.roll(threads, 3, 0))
    turned = (np.floor(X * 4) + np.floor(Y * 4)) % 2 == 0
    fiber = np.where(turned, across, along)
    seams = np.maximum(lines(X, 4, 0.012), lines(Y, 4, 0.012))
    save("Carpet", 0.42 + 0.42 * fiber + 0.05 * turned + 0.08 * noise(3) - 0.2 * seams)
    save_normal("Carpet", fiber - 0.6 * seams, 4)


def ceiling():
    """Hanging ceiling: tiles of 100 x 50 cm with small holes, in a metal grid."""
    holes = np.zeros((SIZE, SIZE))
    for x, y, r in zip(rng.integers(0, SIZE, 3500), rng.integers(0, SIZE, 3500), rng.integers(1, 4, 3500)):
        ys, xs = np.ogrid[-r:r + 1, -r:r + 1]
        dot = xs ** 2 + ys ** 2 <= r * r
        rows, cols = (np.arange(y - r, y + r + 1) % SIZE), (np.arange(x - r, x + r + 1) % SIZE)
        holes[np.ix_(rows, cols)] = np.maximum(holes[np.ix_(rows, cols)], dot)
    grid = np.maximum(lines(X, 2, 0.024), lines(Y, 4, 0.048))
    stain = np.clip((noise(2, 2.2) - 0.72) * 5, 0, 1)  # A few water stains.
    tile = (0.84 + 0.05 * noise(8)) - 0.35 * holes - 0.22 * stain
    save("Ceiling", np.where(grid > 0, 0.72, tile), (1, 0.985, 0.94))
    save_normal("Ceiling", np.where(grid > 0, 1.3, 1 - holes), 2.5)


def metal():
    """Painted sheet metal with long fine scratches."""
    brushed = noise(6, 0.9, stretch=(0.06, 1.0))
    scratches = np.clip((noise(40, 0.8, stretch=(0.03, 1.0)) - 0.78) * 6, 0, 1)
    save("Metal", 0.74 + 0.12 * brushed + 0.10 * scratches + 0.05 * noise(2))
    save_normal("Metal", brushed - scratches * 0.5, 1.2)


def wood():
    """Cheap office veneer: grain along Y."""
    wobble = noise(2, 2.4) * 0.9
    rings = 0.5 + 0.5 * np.sin(2 * np.pi * (X * 14 + wobble))
    grain = noise(30, 0.8, stretch=(0.05, 1.0))
    save("Wood", 0.58 + 0.09 * rings + 0.25 * grain, (1.0, 0.86, 0.68))
    save_normal("Wood", grain, 1.5)


def fabric():
    weave = 0.5 + 0.25 * np.sin(X * 2 * np.pi * 128) * np.cos(Y * 2 * np.pi * 64) + 0.25 * np.sin(Y * 2 * np.pi * 128)
    save("Fabric", 0.5 + 0.28 * weave + 0.12 * noise(40, 1.0))
    save_normal("Fabric", weave, 2)


def hazard():
    """Yellow and black warning stripes, with worn paint."""
    stripe = ((X + Y) * 16) % 1.0 < 0.5
    worn = np.clip((noise(12, 1.2) - 0.62) * 6, 0, 1)
    rgb = np.where(stripe[..., None], np.array([0.85, 0.62, 0.06]), np.array([0.05, 0.05, 0.05]))
    rgb = rgb * (1 - 0.6 * worn[..., None]) + 0.25 * 0.6 * worn[..., None]
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_TS_Hazard.png"))


def grime():
    """Where dirt gathers: big soft patches, small spots and streaks that run down."""
    patches = np.clip((noise(1, 1.5) - 0.34) * 1.8, 0, 1)
    spots = np.clip((noise(25, 1.1) - 0.66) * 5, 0, 1)
    streaks = np.clip((noise(8, 1.2, stretch=(0.07, 1.0)) - 0.55) * 3, 0, 1)
    save("Grime", np.clip(0.6 * patches * (0.5 + 0.5 * noise(6, 1.2)) + 0.25 * spots + 0.35 * streaks * patches, 0, 1))


def bricks(across, down, gap, round_edge):
    """Height of a brick wall, 0 (joint) to 1 (brick), and a random number per brick. down must be even."""
    row = np.floor(Y * down)
    x = X * across + 0.5 * (row % 2)
    inside_x, inside_y = x % 1.0, (Y * down) % 1.0
    wide, high = SIZE / across, SIZE / down                    # One brick, in pixels.
    edge = np.minimum(np.minimum(inside_x, 1 - inside_x) * wide, np.minimum(inside_y, 1 - inside_y) * high)
    height = np.clip((edge - gap) / round_edge, 0, 1)
    number = rng.random((down, across))[row.astype(int), np.floor(x).astype(int) % across]
    return height, number


def block():
    """Painted concrete blocks of 40 x 20 cm."""
    height, number = bricks(5, 10, 3, 7)
    rough = noise(30, 1.1)
    save("Block", 0.50 + 0.30 * height + 0.05 * number + 0.10 * rough)
    height = 0.86 * height + 0.10 * rough * height + 0.04 * number
    save_normal("Block", height, 4)
    save_height("Block", height)


def brick():
    """Old bricks of 20 x 6.7 cm. Some stick out, some have sunk in."""
    height, number = bricks(10, 30, 3, 5)
    rough = noise(40, 1.0)
    save("Brick", (0.40 + 0.35 * number + 0.15 * rough) * (0.45 + 0.55 * height), (1, 0.9, 0.84))
    height = height * (0.55 + 0.3 * number + 0.15 * rough)
    save_normal("Brick", height, 4)
    save_height("Brick", height)


def bark():
    """Long ridges along Y with deep cracks between them."""
    wave = X + 0.05 * (noise(2, 2.0) - 0.5) + 0.02 * (noise(8, 1.5) - 0.5)
    ridge = np.abs(np.sin(np.pi * 22 * wave)) ** 0.6
    broken = np.clip((noise(14, 1.2, stretch=(1.0, 1.0)) - 0.45) * 4, 0, 1)
    height = unit(ridge * (0.55 + 0.45 * broken) + 0.25 * noise(40, 1.0, stretch=(0.3, 1.0)))
    save("Bark", 0.25 + 0.55 * height + 0.1 * noise(3), (1, 0.93, 0.84))
    save_normal("Bark", height, 5)
    save_height("Bark", height)


def ground():
    """Forest floor: soil, pebbles and a layer of old leaves and needles."""
    height, color = 0.35 * noise(4, 1.6) + 0.1 * noise(50, 0.9), 0.30 + 0.15 * noise(3)
    for _ in range(2600):
        cx, cy, angle = rng.integers(0, SIZE), rng.integers(0, SIZE), rng.uniform(0, np.pi)
        kind = rng.random()
        long, thin = (rng.integers(7, 15), rng.integers(3, 6)) if kind < 0.6 else ((rng.integers(14, 26), 1.3) if kind < 0.9 else (rng.integers(6, 14),) * 2)
        r = int(long) + 1
        ys, xs = np.mgrid[-r:r + 1, -r:r + 1]
        u, v = xs * np.cos(angle) + ys * np.sin(angle), -xs * np.sin(angle) + ys * np.cos(angle)
        shape = 1 - (u / long) ** 2 - (v / thin) ** 2
        spot = np.ix_(np.arange(cy - r, cy + r + 1) % SIZE, np.arange(cx - r, cx + r + 1) % SIZE)
        on = shape > 0
        top = height[spot] * 0.75 + 0.22 + (0.35 * np.sqrt(np.maximum(shape, 0)) if kind >= 0.9 else 0.05 * shape)
        height[spot] = np.where(on, top, height[spot])
        color[spot] = np.where(on, rng.uniform(0.35, 0.85), color[spot])
    height = unit(height)
    save("Ground", color * (0.5 + 0.5 * height), (1, 0.86, 0.66))
    save_normal("Ground", height, 5)
    save_height("Ground", height)


def asphalt():
    base = 0.5 * noise(3, 1.5) + 0.5 * rng.random((SIZE, SIZE))
    cracks = np.clip(1 - np.abs(noise(3, 1.7) - 0.5) * 90, 0, 1) * (noise(2, 2) > 0.45)
    save("Asphalt", 0.40 + 0.30 * base - 0.3 * cracks)
    save_normal("Asphalt", base - 1.5 * cracks, 2.5)
    save_height("Asphalt", np.clip(0.9 + 0.1 * base - 0.9 * cracks, 0, 1))


os.makedirs(OUT, exist_ok=True)
# New ones go at the end, or the random numbers of all the others change.
for make in (paint, concrete, carpet, ceiling, metal, wood, fabric, hazard, grime, block, brick, bark, ground, asphalt):
    make()

# Check that they really repeat: the jump across the edge must be like the jumps inside.
for name in sorted(os.listdir(OUT)):
    if not name.endswith(".png") or name.startswith("T_TS_Eye"):  # The eye comes from convert_downloads.py and does not repeat.
        continue
    a = np.asarray(Image.open(os.path.join(OUT, name)).convert("L")).astype(float)
    for axis in (0, 1):
        steps = np.abs(np.diff(a, axis=axis)).mean(axis=1 - axis)
        edge = np.abs(np.take(a, 0, axis) - np.take(a, -1, axis)).mean()
        if edge > steps.max() * 1.5 + 1:
            raise SystemExit("SEAM in %s: %.1f against %.1f" % (name, edge, steps.max()))
print("TEXTURES OK:", len(os.listdir(OUT)))
