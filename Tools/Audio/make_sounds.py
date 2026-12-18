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


def heavy_door():
    """9.8: a heavier safe door. Lift: a geared motor straining under the weight, then a latch.
    Drop: the brake lets go with a hiss of air and a rattle in the rail. Slam: steel on concrete, a deep boom that rings."""
    t = time(0.95)
    strain = 70 + 40 * np.clip(t / 0.8, 0, 1)                        # The motor speeds up as the slab gets going.
    gears = np.tanh(3 * tone(t, strain)) * 0.5 + 0.35 * np.tanh(2 * tone(t, strain * 4.02))
    grind = noise(0.95, 200, 2200) * (0.6 + 0.4 * (np.sin(2 * np.pi * strain * 0.5 * t) > 0))
    motor = (gears + 0.6 * grind) * np.clip(t / 0.06, 0, 1) * (t < 0.8)
    late = np.maximum(t - 0.8, 0)
    latch = (t > 0.8) * (0.9 * noise(0.95, 700, 6000) * np.exp(-late * 45) + tone(t, 180) * np.exp(-late * 30))
    save("SafeDoorOpen", room(motor + latch, 0.5, 3000, 0.25))

    t = time(0.35)
    hiss = noise(0.35, 1500, 9000) * np.exp(-t * 9) * 0.7
    clunk = (tone(t, 140) * 0.8 + noise(0.35, 300, 3000)) * np.exp(-t * 60)
    rattle = noise(0.35, 900, 5000) * (np.sin(2 * np.pi * 37 * t) > 0.3) * np.clip(t / 0.1, 0, 1) * 0.45
    save("SafeDoorClose", clunk + hiss + rattle)

    t = time(1.8)
    boom = tone(t, 42 + 50 * np.exp(-t * 25)) * np.exp(-t * 3.2) * 1.3     # The weight: you feel it more than hear it.
    body = tone(t, 96) * np.exp(-t * 6) * 0.6
    crack = noise(1.8, 400, 8000) * np.exp(-t * 55)
    ring = sum(a * tone(t, f) * np.exp(-t * d) for f, a, d in ((613, 0.2, 4.5), (1129, 0.13, 6), (1877, 0.08, 8), (2733, 0.05, 11)))
    bounce = (t > 0.15) * (tone(t, 70) * 0.5 + noise(1.8, 500, 4000) * 0.4) * np.exp(-np.maximum(t - 0.15, 0) * 50)
    save("SafeDoorSlam", np.tanh(1.4 * room(boom + body + crack + ring + bounce, 1.2, 2500, 0.45)))


def breaking():
    """9.9: a window shatters (a crack, a burst of bright tinkles, pieces landing), and a monitor bursts (the tube pops
    inward with a thud, then sparks crackle)."""
    t = time(1.6)
    crack = noise(1.6, 1500, 12000) * np.exp(-t * 70)
    tinkles = np.zeros_like(t)
    for _ in range(70):
        start = rng.uniform(0.0, 0.25) + rng.exponential(0.12)
        at = np.maximum(t - start, 0)
        tinkles += (t > start) * rng.uniform(0.2, 1) * tone(t, rng.uniform(2500, 9000)) * np.exp(-at * rng.uniform(25, 60))
    for _ in range(25):                                              # Pieces landing on the floor.
        start = rng.uniform(0.35, 1.0)
        at = np.maximum(t - start, 0)
        tinkles += (t > start) * rng.uniform(0.1, 0.4) * (noise(1.6, 2000, 9000) * np.exp(-at * 90) + tone(t, rng.uniform(3000, 7000)) * np.exp(-at * 50))
    save("GlassShatter", room(crack * 1.3 + tinkles * 0.5, 0.6, 6000, 0.3))

    t = time(1.4)
    pop = (tone(t, 60 + 120 * np.exp(-t * 40)) * 1.2 + noise(1.4, 200, 4000)) * np.exp(-t * 30)
    glass = noise(1.4, 3000, 11000) * np.exp(-t * 18) * 0.5
    sparks = noise(1.4, 2000, 12000) * (rng.random(len(t)) < 0.004 + 0.02 * np.exp(-t * 3)) * 3
    sparks = band(sparks, 1500, 12000) * np.clip(1 - t / 1.3, 0, 1)
    hum = tone(t, 120) * 0.15 * np.exp(-t * 6)
    save("ScreenBurst", room(pop + glass + sparks + hum, 0.5, 4000, 0.25))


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
    save("ElectricBuzz_Loop", np.tanh(0.18 * teeth * contact + 0.5 * hiss + 0.8 * crackle))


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


# --- Voices, guns and the guard. Added 2026-12-17 after Oscar's play test. ---

VOWELS = {"uh": (620, 1150, 2500), "aa": (760, 1250, 2600), "oo": (380, 820, 2350), "ee": (300, 2250, 3000), "eh": (560, 1750, 2550), "hh": (700, 1500, 2700)}


def shape(sound, envelope, frame=1024):
    """Change the color of a sound over time. envelope(seconds, pitches) gives the loudness of every pitch at that moment."""
    hop = frame // 4
    window = np.hanning(frame)
    padded = np.concatenate([np.zeros(frame), sound, np.zeros(frame)])
    out = np.zeros_like(padded)
    weight = np.zeros_like(padded)
    pitches = np.fft.rfftfreq(frame, 1 / RATE)
    for start in range(0, len(padded) - frame, hop):
        spectrum = np.fft.rfft(padded[start:start + frame] * window)
        spectrum *= envelope(max(start - frame + frame / 2, 0) / RATE, pitches)
        out[start:start + frame] += np.fft.irfft(spectrum, frame) * window
        weight[start:start + frame] += window ** 2
    return (out / np.maximum(weight, 1e-3))[frame:frame + len(sound)]


def formants(vowel_at, sharpness=1.0):
    """A throat and mouth: three resonances that glide from vowel to vowel. vowel_at(seconds) gives (vowel, vowel, share)."""
    def envelope(seconds, pitches):
        a, b, share = vowel_at(seconds)
        gain = np.zeros_like(pitches)
        for k, (fa, fb) in enumerate(zip(VOWELS[a], VOWELS[b])):
            center = fa + (fb - fa) * share
            width = (90 + 40 * k) / sharpness
            gain += (1.0, 0.6, 0.3)[k] * np.exp(-((pitches - center) / width) ** 2)
        return gain + 0.004
    return envelope


def glide(*points):
    """Vowels over time: glide((0, "uh"), (1.2, "aa")) goes from uh to aa in 1.2 s."""
    def vowel_at(seconds):
        for (t0, a), (t1, b) in zip(points, points[1:]):
            if seconds <= t1:
                return a, b, np.clip((seconds - t0) / max(t1 - t0, 1e-3), 0, 1)
        return points[-1][1], points[-1][1], 1.0
    return vowel_at


def throat(t, pitch, rough=0.0, fry=0.0):
    """The buzz of vocal cords: a saw wave with a shaky pitch. rough = rasping, fry = the creak of a broken voice."""
    wobble = 1 + 0.025 * np.interp(t, np.linspace(0, t[-1] + 1e-3, 24), rng.normal(size=24))
    phase = np.cumsum(pitch * wobble) / RATE
    buzz = sum(np.sin(2 * np.pi * k * phase) / k for k in range(1, int(5000 / np.max(pitch)) + 1))
    buzz *= 1 + fry * np.sin(np.pi * phase)                                     # Every second pulse weaker: a growl an octave down.
    buzz *= 1 + rough * np.sin(2 * np.pi * 31 * t + 3 * np.sin(2 * np.pi * 7 * t))
    return buzz


def room(sound, seconds=0.7, dull=3500, wet=0.35):
    """A room around the sound: many quick echoes that die away. dull = how much the walls swallow the highs."""
    length = int(seconds * RATE)
    tail = rng.normal(size=length) * np.exp(-np.arange(length) / RATE / (seconds / 6.9))
    tail[:int(0.008 * RATE)] = 0
    tail = np.fft.irfft(np.fft.rfft(tail) / (1 + (np.fft.rfftfreq(length, 1 / RATE) / dull) ** 2), length)
    size = len(sound) + length
    echo = np.fft.irfft(np.fft.rfft(sound, size) * np.fft.rfft(tail, size), size)
    dry = np.concatenate([sound, np.zeros(length)])
    return dry + wet * echo / np.abs(echo).max() * np.abs(sound).max()


def band(sound, low, high):
    count = len(sound)
    pitch = np.fft.rfftfreq(count, 1 / RATE)
    gain = 1 / (1 + (low / np.maximum(pitch, 1e-3)) ** 4) / (1 + (pitch / high) ** 4)
    return np.fft.irfft(np.fft.rfft(sound) * gain, count)


def voice(seconds, pitch, vowels, loud, rough=0.3, fry=0.3, breath=0.25, grit=1.5, sharp=1.0):
    """A voice from a throat: pitch and loud are functions of time (0 to 1 of the length)."""
    t = time(seconds)
    s = t / seconds
    cords = throat(t, pitch(s), rough, fry) + breath * 6 * rng.normal(size=len(t))
    said = shape(cords, formants(vowels, sharp))
    rough_edge = np.tanh(grit * said / np.abs(said).max())
    return band(rough_edge, 60, 4200) * loud(s)          # The distortion makes hiss up high: a throat does not.


def zombie_voices():
    """Moans, growls and gasps. The bosses use the same voices, deeper (see VoicePitch on the enemies)."""
    for i, (length, low, vowels) in enumerate(((2.3, 92, glide((0, "oo"), (0.9, "uh"), (2.0, "aa"))), (1.8, 78, glide((0, "uh"), (1.4, "oo"))),
                                                (2.6, 105, glide((0, "aa"), (1.0, "uh"), (2.3, "oo"))))):
        moan = voice(length, lambda s: low * (1 + 0.18 * np.sin(np.pi * s) - 0.12 * s), vowels,
                     lambda s: np.sin(np.pi * np.clip(s * 1.1, 0, 1)) ** 0.8 * (0.8 + 0.2 * np.sin(17 * s)), rough=0.35, fry=0.5, breath=0.18)
        save("Zombie_Moan_%d" % (i + 1), room(moan, 0.5, 3000, 0.25))
    for i, (length, low) in enumerate(((1.1, 120), (0.9, 140))):
        growl = voice(length, lambda s: low * (0.8 + 0.6 * s - 0.5 * s * s), glide((0, "uh"), (0.4, "aa"), (1.0, "aa")),
                      lambda s: np.clip(s * 8, 0, 1) * (1 - s) ** 0.6, rough=0.8, fry=0.9, breath=0.5, grit=3.0)
        save("Zombie_Alert_%d" % (i + 1), room(growl, 0.5, 3000, 0.2))
    for i, low in enumerate((150, 170)):
        snarl = voice(0.55, lambda s: low * (1.2 - 0.4 * s), glide((0, "eh"), (0.5, "aa")), lambda s: np.clip(s * 12, 0, 1) * (1 - s) ** 1.5,
                      rough=1.0, fry=1.0, breath=0.7, grit=4.0)
        save("Zombie_Attack_%d" % (i + 1), room(snarl, 0.35, 3500, 0.2))
    for i, low in enumerate((130, 115)):
        grunt = voice(0.35, lambda s: low * (1.1 - 0.3 * s), glide((0, "uh"), (0.3, "uh")), lambda s: np.clip(s * 20, 0, 1) * (1 - s) ** 2,
                      rough=0.6, fry=0.6, breath=0.6, grit=3.0)
        save("Zombie_Hurt_%d" % (i + 1), grunt)
    death = voice(1.6, lambda s: 120 * (1 - 0.55 * s), glide((0, "aa"), (0.8, "uh"), (1.6, "oo")), lambda s: np.clip(s * 10, 0, 1) * (1 - s) ** 1.2,
                  rough=0.9, fry=0.8, breath=0.4, grit=2.5)
    gurgle = band(rng.normal(size=len(death)), 200, 900) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * time(1.6)))) * np.linspace(0, 1, len(death)) * 0.4
    save("Zombie_Death", room(death + gurgle * np.abs(death).max(), 0.6, 3000, 0.25))
    roar = voice(2.0, lambda s: 70 * (0.9 + 0.5 * np.sin(np.pi * s)), glide((0, "uh"), (0.5, "aa"), (2.0, "aa")),
                 lambda s: np.clip(s * 6, 0, 1) * (1 - s) ** 0.7, rough=1.2, fry=1.2, breath=0.6, grit=5.0)
    sub = tone(time(2.0), 42) * np.clip(time(2.0) * 4, 0, 1) * np.exp(-time(2.0) * 1.2) * 0.6
    save("Boss_Roar", room(roar + sub, 1.2, 2500, 0.35))
    daze = voice(2.4, lambda s: 85 * (1 - 0.3 * s + 0.08 * np.sin(9 * s)), glide((0, "uh"), (1.2, "oo"), (2.4, "uh")),
                 lambda s: np.sin(np.pi * s) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * s) ** 2), rough=0.4, fry=0.6, breath=0.5, grit=1.8)
    ring = tone(time(2.4), 2900) * np.exp(-time(2.4) * 1.1) * 0.25                           # The ringing in his ears.
    save("Boss_Daze", room(daze + ring * np.abs(daze).max(), 0.8, 3000, 0.3))


def gunshot(length, boom_pitch, boom_time, crack_time, tail, dull, metal):
    """The bang: a crack of air (very short, all pitches), a boom (low and longer), the gun's metal, and the room."""
    t = time(length)
    crack = rng.normal(size=len(t)) * np.exp(-t / crack_time)
    boom = tone(t, boom_pitch * (1 + 1.5 * np.exp(-t / 0.01))) * np.exp(-t / boom_time)
    body = band(rng.normal(size=len(t)), 150, 3000) * np.exp(-t / (boom_time * 0.6))
    clank = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f in metal) * np.exp(-np.maximum(t - 0.02, 0) / 0.03) * (t > 0.02) * 0.15
    shot = np.tanh(2.5 * (0.9 * crack + 1.3 * boom + 0.8 * body + clank))
    return room(shot, tail, dull, 0.5)


def pump(t0, t, sound):
    """A shotgun's pump: back, and forward again. Steel on steel, with a short slide in between."""
    for at, size in ((t0, 1.0), (t0 + 0.17, 1.3)):
        local = np.clip(t - at, 0, None) * (t >= at)
        hit = (sum(np.sin(2 * np.pi * f * local) for f in (1900, 3100, 4700, 6300)) * np.exp(-local / 0.012)
               + band(rng.normal(size=len(t)), 800, 7000) * np.exp(-local / 0.006)) * (t >= at)
        sound += 0.35 * size * hit
    slide = band(rng.normal(size=len(t)), 1500, 6000) * ((t > t0 + 0.02) & (t < t0 + 0.15)) * 0.05
    return sound + slide


def guns():
    pistol = gunshot(1.4, 150, 0.035, 0.0025, 0.9, 4000, (2400, 3800, 5300))
    save("PistolShot", pistol)
    shotgun = gunshot(2.0, 78, 0.09, 0.006, 1.5, 2800, (1700, 2600))
    t = time(len(shotgun) / RATE)
    save("ShotgunShot", pump(0.5, t, shotgun / np.abs(shotgun).max()))
    # 9.10: the SMG. One shot is short and sharp, with the clack of the bolt; at 13 shots a second they run into a rattle.
    smg = gunshot(0.9, 190, 0.022, 0.0018, 0.6, 4800, (2900, 4400, 6100))
    t = time(len(smg) / RATE)
    bolt = band(rng.normal(size=len(t)), 2000, 8000) * np.exp(-np.maximum(t - 0.012, 0) / 0.004) * (t > 0.012) * 0.4
    save("SMGShot", smg / np.abs(smg).max() + bolt)


def guard_sounds():
    # Panting: in through the mouth (thin), out (fuller, with a bit of voice). 8 breaths in 4 s, so it loops.
    seconds = 4
    t = time(seconds)
    beat = (t * 2) % 1.0
    inhale = noise(seconds, 900, 5000) * np.sin(np.pi * np.clip(beat / 0.38, 0, 1)) ** 2 * (beat < 0.38) * 0.45
    out_part = np.clip((beat - 0.42) / 0.5, 0, 1)
    exhale = noise(seconds, 300, 2600) * np.sin(np.pi * out_part) ** 1.5 * (beat > 0.42)
    hum = tone(t, 115) * np.sin(np.pi * out_part) ** 3 * (beat > 0.42) * 0.12
    save("Breathing_Loop", inhale + exhale + hum)
    # A jump: cloth and gear, and a short breath out.
    t = time(0.45)
    rustle = band(rng.normal(size=len(t)), 1500, 8000) * np.exp(-t / 0.12)
    hup = voice(0.3, lambda s: 140 + 0 * s, glide((0, "hh"), (0.3, "uh")), lambda s: np.clip(s * 15, 0, 1) * (1 - s) ** 2, rough=0.1, fry=0.1, breath=1.0, grit=1.0)
    save("Jump", rustle * 0.5 + np.concatenate([hup, np.zeros(len(t) - len(hup))]) * 0.4)
    # Landing: boots on the floor, and everything on his belt rattles.
    t = time(0.5)
    thud = tone(t, 70 * (1 + np.exp(-t / 0.01))) * np.exp(-t / 0.05) + band(rng.normal(size=len(t)), 200, 3000) * np.exp(-t / 0.02)
    rattle = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f in (3300, 4100, 5200, 6100)) * np.exp(-np.maximum(t - 0.03, 0) / 0.06) * (t > 0.03) * 0.08
    save("Land", np.tanh(2 * thud) + rattle)
    # Death: a hit of noise and a scream, over a deep slam.
    t = time(2.2)
    slam = tone(t, 38 * (1 + 2 * np.exp(-t / 0.05))) * np.exp(-t / 0.5) + band(rng.normal(size=len(t)), 40, 2000) * np.exp(-t / 0.08)
    screech = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + 0.3 * t) + 0 * t) / RATE) for f in (1480, 1566, 2093, 2217)) * np.exp(-t / 0.9) * 0.25
    scream = voice(2.2, lambda s: 420 * (1 + 0.4 * s), glide((0, "aa"), (1.0, "ee"), (2.2, "ee")), lambda s: np.clip(s * 20, 0, 1) * (1 - s) ** 0.8,
                   rough=1.0, fry=0.4, breath=0.6, grit=4.0, sharp=0.7)
    save("JumpScare", room(np.tanh(2 * slam) + screech + 0.8 * scream, 1.0, 4000, 0.3))
    # The heart monitor: one long tone.
    t = time(4.0)
    save("Flatline", (tone(t, 980) + 0.15 * tone(t, 1960)) * np.clip((4.0 - t) / 0.8, 0, 1))


def clipboard_sounds():
    """The Supervisor's pen: a sharp double click, plastic on a metal spring. And the clipboard: a slap of board and paper."""
    t = time(0.25)
    click = np.zeros_like(t)
    for at, size, pitch in ((0.0, 1.0, 3900), (0.055, 0.7, 5200)):
        local = np.clip(t - at, 0, None)
        hit = (band(rng.normal(size=len(t)), 1800, 12000) * np.exp(-local / 0.0025)
               + 0.6 * np.sin(2 * np.pi * pitch * local) * np.exp(-local / 0.012)
               + 0.3 * np.sin(2 * np.pi * pitch * 1.71 * local) * np.exp(-local / 0.006)) * (t >= at)
        click += size * hit
    save("PenClick", room(click, 0.25, 6000, 0.12))
    t = time(0.6)
    slap = tone(t, 160 * (1 + np.exp(-t / 0.01))) * np.exp(-t / 0.03) + band(rng.normal(size=len(t)), 300, 6000) * np.exp(-t / 0.02)
    paper = band(rng.normal(size=len(t)), 2000, 9000) * np.exp(-np.maximum(t - 0.03, 0) / 0.12) * (t > 0.03) * 0.35
    save("ClipboardDown", room(slap + paper, 0.4, 4000, 0.2))

def footsteps():
    """Jimbo's boots. Hard: heel then toe on tiles or concrete, a short knock and a scuff, in a small room.
    Soft: snow, soil or forest floor, a dull press and a crunch. Four of each, so steps never sound the same."""
    for i in range(4):
        t = time(0.32)
        heel_at, toe_at = 0.0, 0.035 + 0.01 * i
        sound = np.zeros_like(t)
        for at, size in ((heel_at, 1.0), (toe_at, 0.55)):
            local = np.clip(t - at, 0, None)
            knock = tone(t, (95 + 12 * i) * (1 + 0.8 * np.exp(-local / 0.004))) * np.exp(-local / 0.018)
            click = band(rng.normal(size=len(t)), 1200, 7000 - 500 * i) * np.exp(-local / 0.004)
            sound += size * (knock + 0.7 * click) * (t >= at)
        scuff = band(rng.normal(size=len(t)), 2500, 9000) * np.exp(-np.abs(t - 0.07) / 0.02) * 0.12
        save("Step_Hard_%d" % (i + 1), room(np.tanh(1.5 * sound) + scuff, 0.35, 5000, 0.18))
    for i in range(4):
        t = time(0.4)
        press = tone(t, 60 + 8 * i) * np.exp(-t / 0.04) * 0.5
        grains = band(rng.normal(size=len(t)), 700, 5000 + 600 * i)
        crunch = grains * (rng.uniform(size=len(t)) < 0.25) * np.exp(-np.maximum(t - 0.01, 0) / (0.07 + 0.015 * i)) * (t > 0.01)
        save("Step_Soft_%d" % (i + 1), press + 0.9 * crunch)


def hurt_sounds():
    """Jimbo is hit: a short pushed-out groan, "ugh" or "agh", three of them."""
    for i, (pitch, vowels) in enumerate(((150, ("uh", "uh")), (170, ("aa", "uh")), (135, ("oo", "uh")))):
        groan = voice(0.42, lambda s, p=pitch: p * (1 + 0.25 * np.exp(-s * 6)) * (1 - 0.15 * s), glide((0, vowels[0]), (0.42, vowels[1])),
                      lambda s: np.clip(s * 25, 0, 1) * (1 - s) ** 1.5, rough=0.5, fry=0.35, breath=0.5, grit=2.0)
        save("Hurt_%d" % (i + 1), room(groan, 0.3, 4000, 0.12))


fluorescent_hum()
camera_switch()
power_down()
panel_alarm()
beep("RepairBeep", (1320, 0.09))
beep("RepairDone", (880, 0.1), (1109, 0.1), (1319, 0.22))
morning_chime()
room_shift()
door_thud()
for make in (safe_door, heavy_door, breaking, it_knows, flashlight, ammo_pickup, leave_place, wind, drone, electric_buzz, snow_wind, rain, thunder,
             zombie_voices, guns, guard_sounds, clipboard_sounds, footsteps, hurt_sounds):
    make()

for file in sorted(os.listdir(OUT)):
    if not file.endswith(".wav") or file[4:-4] in ("BassBoom", "Heartbeat_Loop", "HeavyBreath_Loop", "PenClickReal"):
        continue  # Made by prepare_oscar_sounds.py from Oscar's recordings, with their own loudness.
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
