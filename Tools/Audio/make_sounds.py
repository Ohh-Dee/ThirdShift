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
