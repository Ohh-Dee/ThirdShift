"""Make all sounds from math: no recordings, no downloads.

Run: python3 Tools/Audio/make_sounds.py        Output: SourceArt/Audio/SFX_<Name>.wav (16-bit, 48 kHz, mono)
Names ending in _Loop repeat without a click.
"""
import os
import wave

import numpy as np

RATE = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "SourceArt", "Audio")
rng = np.random.default_rng(1996)  # A fixed seed: running again gives the same sounds.


def time(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def tone(t, pitch):
    """A sine wave. pitch may change over time, so add up the steps instead of multiplying."""
    return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(pitch, t.shape)) / RATE)


def noise(seconds, low, high):
    """Noise between two pitches. It is made from waves that fit the length exactly, so it loops."""
    count = int(seconds * RATE)
    pitch = np.fft.rfftfreq(count, 1 / RATE)
    waves = np.fft.rfft(rng.normal(size=count))
    gain = 1 / (1 + (low / np.maximum(pitch, 1e-3)) ** 4) / (1 + (pitch / high) ** 4)
    out = np.fft.irfft(waves * gain, count)
    return out / np.abs(out).max()


def fade(sound, start=0.004, end=0.02):
    """Start and end in silence, or the speaker clicks."""
    a, b = int(start * RATE), int(end * RATE)
    sound = sound.copy()
    sound[:a] *= np.linspace(0, 1, a)
    sound[-b:] *= np.linspace(1, 0, b)
    return sound


def save(name, sound):
    sound = sound - sound.mean()
    if not name.endswith("_Loop"):
        sound = fade(sound)
    sound = sound / np.abs(sound).max() * 10 ** (-3 / 20)  # Loudest point at -3 dB.
    with wave.open(os.path.join(OUT, "SFX_%s.wav" % name), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((sound * 32767).astype("<i2").tobytes())


def fluorescent_hum():
    """Lamps hum at twice the mains frequency (60 Hz), plus a thin buzz. Whole waves in 4 s, so it loops."""
    t = time(4)
    hum = sum(a * np.sin(2 * np.pi * 120 * n * t + n) for n, a in ((1, 1), (2, 0.5), (3, 0.3), (5, 0.16), (8, 0.1), (13, 0.06)))
    buzz = noise(4, 3000, 9000) * (0.5 + 0.5 * np.sin(2 * np.pi * 120 * t)) ** 3
    save("FluorescentHum_Loop", hum * (1 + 0.08 * np.sin(2 * np.pi * 0.5 * t)) + 0.25 * buzz)


def camera_switch():
    t = time(0.35)
    static = noise(0.35, 800, 12000) * np.exp(-t * 11)
    click = tone(t, 1800) * np.exp(-t * 300)
    whine = tone(t, 9000 - 6000 * t) * np.exp(-t * 18) * 0.15
    save("CameraSwitch", static + 0.8 * click + whine)


def power_down():
    """Machines lose their speed: the pitch falls, then a heavy relay drops."""
    t = time(3.2)
    pitch = 25 + 215 * np.exp(-t * 1.3)
    machine = sum(tone(t, pitch * n) / n for n in (1, 2, 3, 5)) * np.exp(-t * 0.9)
    air = noise(3.2, 100, 1200) * np.exp(-t * 1.6) * 0.5
    clunk = np.where(t > 0.02, np.exp(-np.maximum(t - 0.02, 0) * 22), 0) * (tone(t, 62) + 0.6 * noise(3.2, 200, 3000))
    save("PowerDown", machine + air + 1.4 * clunk)


def panel_alarm():
    """Two alternating tones with a hard edge. Four rounds."""
    t = time(2.0)
    high = (t * 4).astype(int) % 2 == 0
    raw = np.tanh(3 * tone(t, np.where(high, 880, 660)))
    gate = np.clip(np.minimum((t * 4) % 1, 1 - (t * 4) % 1) * 25, 0, 1)
    save("PanelAlarm", raw * gate)


def beep(name, *notes):
    """A row of short notes as (pitch, seconds)."""
    parts = []
    for pitch, seconds in notes:
        t = time(seconds)
        parts.append(fade(tone(t, pitch) + 0.25 * tone(t, pitch * 2), 0.004, seconds * 0.35))
    save(name, np.concatenate(parts))


def morning_chime():
    """6 AM: an old wall clock. Bells have overtones that do not fit the base tone."""
    total = np.zeros(int(6 * RATE))
    for i, pitch in enumerate((659.3, 523.3, 587.3, 392.0)):
        start = int(i * 0.75 * RATE)
        t = time(6 - i * 0.75)
        bell = sum(a * np.sin(2 * np.pi * pitch * r * t) * np.exp(-t * d)
                   for r, a, d in ((1, 1, 1.1), (2.0, 0.5, 1.8), (2.76, 0.35, 2.8), (5.4, 0.15, 5)))
        total[start:start + len(bell)] += bell[:len(total) - start]
    save("MorningChime", fade(total, 0.004, 1.0))


def room_shift():
    """The building moves. Deep rumble that swells, with grinding stone on top."""
    t = time(2.6)
    swell = np.clip(t / 0.5, 0, 1) * np.clip((2.6 - t) / 1.1, 0, 1)
    rumble = noise(2.6, 25, 110) * 1.2 + tone(t, 38 + 6 * np.sin(2 * np.pi * 1.7 * t))
    grind = noise(2.6, 250, 1400) * (0.5 + 0.5 * noise(2.6, 4, 14)) * 0.6
    save("RoomShift", np.tanh(1.5 * (rumble + grind) * swell))


def door_thud():
    t = time(0.7)
    body = tone(t, 55 + 70 * np.exp(-t * 30)) * np.exp(-t * 11)
    wood = noise(0.7, 150, 1500) * np.exp(-t * 38)
    rattle = noise(0.7, 1800, 6000) * np.exp(-t * 16) * 0.15 * (np.sin(2 * np.pi * 23 * t) > 0)
    save("DoorThud", body + 0.8 * wood + rattle)


def safe_door():
    """A motor pulls the slab along its rail, and it lands with a clank."""
    t = time(0.75)
    motor = np.tanh(2 * tone(t, 95 + 30 * t)) * 0.4 + noise(0.75, 300, 2500) * 0.5
    motor = motor * np.clip(t / 0.04, 0, 1) * (t < 0.46)
    late = np.maximum(t - 0.45, 0)
    clank = (t > 0.45) * (tone(t, 74) * np.exp(-late * 14) + 0.7 * noise(0.75, 600, 5000) * np.exp(-late * 30) + 0.3 * tone(t, 1130) * np.exp(-late * 22))
    save("SafeDoor", motor + 1.6 * clank)


def it_knows():
    """The demi-boss arrives: a low breath that turns into a scream far away."""
    t = time(3.4)
    swell = np.clip(t / 1.4, 0, 1) ** 2 * np.clip((3.4 - t) / 1.4, 0, 1)
    breath = noise(3.4, 60, 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t))
    pitch = 180 + 330 * np.clip((t - 0.8) / 1.2, 0, 1) - 120 * np.clip((t - 2.2) / 1.2, 0, 1) + 14 * np.sin(2 * np.pi * 27 * t)
    scream = np.tanh(2.5 * (tone(t, pitch) + 0.7 * tone(t, pitch * 1.493) + 0.5 * tone(t, pitch * 2.02)))
    save("ItKnows", np.tanh(1.3 * swell * (breath + 0.55 * scream * np.clip((t - 0.6) / 0.8, 0, 1))))


def flashlight():
    t = time(0.09)
    save("Flashlight", tone(t, 2600) * np.exp(-t * 400) + 0.7 * noise(0.09, 1500, 8000) * np.exp(-t * 160) + 0.5 * tone(t, 320) * np.exp(-t * 90))


def ammo_pickup():
    """A handful of rounds and a lid."""
    total = np.zeros(int(0.7 * RATE))
    for start, pitch in ((0.0, 2300), (0.07, 2750), (0.13, 2100), (0.2, 2950), (0.27, 2480)):
        t = time(0.7 - start)
        total[len(total) - len(t):] += (tone(t, pitch) + 0.5 * tone(t, pitch * 2.7)) * np.exp(-t * 45) * 0.5
    late = np.maximum(time(0.7) - 0.4, 0)
    save("AmmoPickup", total + (late > 0) * (noise(0.7, 200, 2200) * np.exp(-late * 40) + tone(time(0.7), 120) * np.exp(-late * 30)))


def leave_place():
    """Out of the lost place: everything is sucked away, then a door."""
    t = time(1.3)
    air = noise(1.3, 200, 5000) * np.clip(t / 0.75, 0, 1) ** 3 * (t < 0.75)
    late = np.maximum(t - 0.75, 0)
    save("LeavePlace", air + (t >= 0.75) * (1.4 * tone(t, 58) * np.exp(-late * 10) + noise(1.3, 150, 1500) * np.exp(-late * 35)))


def wind():
    """Night wind for the forest. It loops, because noise() fits its waves to the length."""
    t = time(8)
    slow = 0.55 + 0.25 * np.sin(2 * np.pi * t / 8) + 0.2 * np.sin(2 * np.pi * 3 * t / 8 + 1)
    save("Wind_Loop", noise(8, 90, 420) * slow + 0.25 * noise(8, 500, 900) * slow ** 2)


def drone():
    """Deep air machines for the maze and the garage. Whole waves in 8 s, so it loops."""
    t = time(8)
    hum = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((36, 1), (54.5, 0.6), (73, 0.4), (110.125, 0.15)))
    save("Drone_Loop", hum * (0.8 + 0.2 * np.sin(2 * np.pi * t / 4)) + 0.5 * noise(8, 60, 260))


def electric_buzz():
    """A broken breaker: the angry hum of 60 Hz power, cut up by crackles and a few fat sparks. Loops after 6 s."""
    seconds = 6
    t = time(seconds)
    teeth = sum(np.sin(2 * np.pi * 60 * n * t + 0.7 * n) / n ** 0.75 for n in range(1, 40))       # Many overtones = sharp.
    teeth = np.tanh(teeth * 1.2)
    # The power comes and goes. Noise made of slow waves fits the length, so the loop stays seamless.
    contact = np.clip(noise(seconds, 0.6, 5) * 2.2 + 0.55, 0.12, 1)
    crackle = np.zeros_like(t)
    for _ in range(170):
        start, length = rng.integers(0, len(t)), int(rng.uniform(0.002, 0.018) * RATE)
        burst = rng.normal(size=length) * np.exp(-np.arange(length) / length * 5) * rng.uniform(0.3, 1)
        crackle[np.arange(start, start + length) % len(t)] += burst                                 # Over the end = on at the start.
    for start in (0.9, 2.35, 2.5, 4.6):                                                             # Sparks.
        length = int(0.16 * RATE)
        late = np.arange(length) / RATE
        crackle[int(start * RATE):int(start * RATE) + length] += 1.8 * rng.normal(size=length) * np.exp(-late * 30) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 120 * late)))
    hiss = noise(seconds, 2500, 9000) * (0.5 + 0.5 * np.sin(2 * np.pi * 120 * t)) ** 4 * contact
    save("ElectricBuzz_Loop", np.tanh(0.55 * teeth * contact + 0.5 * hiss + 0.8 * crackle))


def snow_wind():
    """Wind over open snow: higher and thinner than in the forest, with a whistle that rises and falls."""
    t = time(8)
    slow = 0.5 + 0.3 * np.sin(2 * np.pi * 2 * t / 8) + 0.2 * np.sin(2 * np.pi * 5 * t / 8 + 2)
    pitch = 620 + 130 * np.sin(2 * np.pi * t / 8) + 60 * np.sin(2 * np.pi * 3 * t / 8)
    whistle = np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * noise(8, 1, 9) * slow ** 2
    save("SnowWind_Loop", noise(8, 250, 1300) * slow + 0.10 * whistle + 0.35 * noise(8, 60, 200))


def rain():
    """Steady rain on leaves and mud: a soft roar, with single drops close by."""
    t = time(8)
    drops = np.zeros_like(t)
    for _ in range(900):
        start, length = rng.integers(0, len(t)), int(rng.uniform(0.004, 0.02) * RATE)
        late = np.arange(length) / RATE
        drops[(start + np.arange(length)) % len(t)] += np.sin(2 * np.pi * rng.uniform(900, 3800) * late) * np.exp(-late * 400) * rng.uniform(0.1, 1)
    save("Rain_Loop", 0.8 * noise(8, 900, 8000) + 0.5 * noise(8, 150, 900) + 0.45 * drops)


def thunder():
    """A crack, and then a long rumble that rolls away."""
    t = time(6)
    crack = noise(6, 300, 5000) * np.exp(-t * 14)
    roll = noise(6, 25, 170) * np.exp(-t * 0.75) * (0.55 + 0.45 * noise(6, 0.4, 3)) * np.clip(t / 0.05, 0, 1)
    save("Thunder", fade(np.tanh(1.8 * (0.6 * crack + 2.2 * roll)), 0.002, 1.2))


os.makedirs(OUT, exist_ok=True)
fluorescent_hum()
camera_switch()
power_down()
panel_alarm()
beep("RepairBeep", (1320, 0.09))
beep("RepairDone", (880, 0.1), (1109, 0.1), (1319, 0.22))
morning_chime()
room_shift()
door_thud()
for make in (safe_door, it_knows, flashlight, ammo_pickup, leave_place, wind, drone, electric_buzz, snow_wind, rain, thunder):
    make()

for file in sorted(os.listdir(OUT)):
    if not file.endswith(".wav"):
        continue
    with wave.open(os.path.join(OUT, file)) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        info = (w.getframerate(), w.getsampwidth() * 8, w.getnchannels())
    peak = 20 * np.log10(np.abs(data).max())
    ends = max(abs(data[0]), abs(data[-1]))
    # A loop must not jump from its last sample to its first. Other sounds must end in silence.
    bad = abs(data[0] - data[-1]) > np.abs(np.diff(data)).max() * 1.2 if file.endswith("_Loop.wav") else ends > 0.02
    print("%-28s %.2f s  peak %.1f dB  average %.1f dB" % (file, len(data) / RATE, peak, 20 * np.log10(np.sqrt((data ** 2).mean()))))
    if info != (48000, 16, 1) or abs(peak + 3) > 0.1 or bad:
        raise SystemExit("BAD SOUND " + file)
print("SOUNDS OK")
