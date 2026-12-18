"""Turn the sound files Oscar found into game sounds: trim, cut loops that do not click, and level them.

Run: python3 -I Tools/Audio/prepare_oscar_sounds.py      (needs ffmpeg)
In:  SourceArt/ThirdParty/Freesound/   (licences in LICENSE.txt there, credits in CREDITS.md)
     SourceArt/Private/Audio/Originals/ (licence unknown, git-ignored; skipped when missing)
Out: SourceArt/Audio/SFX_<Name>.wav and SourceArt/Private/Audio/SFX_<Name>.wav (16-bit, 48 kHz)
"""
import os
import subprocess
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FREESOUND = os.path.join(ROOT, "SourceArt", "ThirdParty", "Freesound")
PRIVATE_IN = os.path.join(ROOT, "SourceArt", "Private", "Audio", "Originals")
OUT = os.path.join(ROOT, "SourceArt", "Audio")
PRIVATE_OUT = os.path.join(ROOT, "SourceArt", "Private", "Audio")
RATE = 48000
PEAK = 0.89  # -1 dB, so nothing clips.


def load(path, channels=1):
    """Samples as floats, shape (frames, channels)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", str(channels), "-ar", str(RATE), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, channels).astype(np.float64)


def save(folder, name, x):
    x = x / np.abs(x).max() * PEAK
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "SFX_%s.wav" % name)
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print("%-24s %5.2f s  %d channel(s)" % (name, len(x) / RATE, x.shape[1]))


def seconds(t):
    return int(round(t * RATE))


def envelope(x, window=0.05):
    """Loudness every 10 ms."""
    mono = x.mean(axis=1)
    step, size = seconds(0.01), seconds(window)
    return np.array([np.sqrt(np.mean(mono[i:i + size] ** 2)) for i in range(0, len(mono) - size, step)])


def quietest(x, near, search=0.3):
    """The quietest moment around a time: the place to cut, between two beats or two breaths."""
    env = envelope(x)
    a, b = max(0, int((near - search) * 100)), min(len(env), int((near + search) * 100))
    return (a + int(np.argmin(env[a:b]))) / 100.0


def onset(x, threshold=0.05):
    """Where the sound starts (a few ms before it gets loud)."""
    loud = np.nonzero(np.abs(x).max(axis=1) > threshold * np.abs(x).max())[0]
    return max(0, loud[0] - seconds(0.003)) / RATE


def fade_out(x, start, length):
    x = x.copy()
    a, b = seconds(start), min(len(x), seconds(start + length))
    x[a:b] *= np.linspace(1, 0, b - a)[:, None] ** 2
    return x[:b]


def loop(x, start, end, crossfade):
    """x[start:end], with its beginning blended with what follows the end, so the jump back is seamless."""
    a, b, n = seconds(start), seconds(end), seconds(crossfade)
    out = x[a:b].copy()
    t = np.linspace(0, 1, n)[:, None]
    out[:n] = out[:n] * np.sqrt(t) + x[b:b + n] * np.sqrt(1 - t)
    return out


def freesound(name):
    return os.path.join(FREESOUND, name)


# The supervisor arrives: the boom, and its tail fading over three seconds.
boom = load(freesound("160688__cosmicembers__cinematic-bass-boom.wav"), 2)
save(OUT, "BassBoom", fade_out(boom, 5.5, 3.5))

# Low health: ten heart beats, cut between two beats.
heart = load(freesound("29715__glaneur-de-sons__heart-beat.ogg"))
start = quietest(heart, 0.55)
save(OUT, "Heartbeat_Loop", loop(heart, start, quietest(heart, start + 7.0), 0.06))

# Running: four breaths. The recording is very quiet, save() makes it louder.
breath = load(freesound("235519__ceberation__heavy-breathing.wav"))
start = quietest(breath, 0.1, 0.1)
save(OUT, "HeavyBreath_Loop", loop(breath, start, quietest(breath, start + 4.0), 0.08))

click = load(freesound("431492__lexzachgames__pen-click.wav"))
save(OUT, "PenClickReal", click[seconds(onset(click)):])

if os.path.isdir(PRIVATE_IN):
    for source, name, length in (("Pistol_Shot.wav", "OscarPistolShot", 1.45), ("Shotgun_Fire.wav", "OscarShotgunShot", 1.6)):
        shot = load(os.path.join(PRIVATE_IN, source))
        shot = shot[seconds(onset(shot)):]
        save(PRIVATE_OUT, name, fade_out(shot, length - 0.3, 0.3))
    office = load(os.path.join(PRIVATE_IN, "office_Sound.wav"))
    begin = onset(office, 0.02) + 0.5   # It starts with a second of silence.
    save(PRIVATE_OUT, "Office_Loop", loop(office, begin, len(office) / RATE - 2.5, 2.0))
else:
    print("No SourceArt/Private/Audio/Originals: the game keeps its own pistol, shotgun and SMG shots.")
