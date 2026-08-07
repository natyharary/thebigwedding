#!/usr/bin/env python3
"""Generate an 8-bit-style chiptune rendition of the "Bridal Chorus"
("Here Comes the Bride") from Wagner's Lohengrin (1850) as a looping WAV
file. No external deps — stdlib only, square-wave synth.
Wagner died in 1883; the piece has been public domain worldwide for well
over a century. This encodes melody notes only, transposed to C major for
simple note names.
Swap assets/audio/wedding-midi.wav with a real recording later if wanted
(keep the same filename so index.html doesn't need edits)."""
import struct
import wave

SR = 22050  # sample rate, low = extra crunchy/retro

NOTE = {
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00,
    "A4": 440.00, "B4": 493.88, "C5": 523.25, "D5": 587.33, "E5": 659.25,
    "F5": 698.46, "G5": 783.99,
}

# Wagner, "Bridal Chorus" (Lohengrin, Act III) — opening processional
# fanfare figure, transposed to C major, transcribed as note/beat pairs.
MELODY = [
    ("C5", 1.5), ("C5", 0.5), ("F5", 1), ("C5", 1),
    ("C5", 1.5), ("C5", 0.5), ("F5", 1), ("C5", 1),
    (None, 0.5),
    ("C5", 1.5), ("C5", 0.5), ("F5", 1), ("E5", 1),
    ("D5", 1.5), ("C5", 0.5), ("D5", 1), ("E5", 1),
    ("F5", 2), ("A4", 1), ("A4", 1),
    (None, 0.5),
    ("G4", 1.5), ("A4", 0.5), ("B4", 1), ("A4", 1),
    ("G4", 1.5), ("F4", 0.5), ("G4", 1), ("A4", 1),
    ("F4", 3),
    (None, 1),
]

BEAT_SEC = 0.30
VOLUME = 0.18  # keep it quiet, it's background chrome not a foghorn


def square_wave(freq, duration, sr=SR, volume=VOLUME):
    n = int(sr * duration)
    if not freq:
        return [0] * n
    period = sr / freq
    samples = []
    for i in range(n):
        phase = (i % period) / period
        val = volume if phase < 0.5 else -volume
        # quick attack/decay envelope to avoid clicks
        env = min(1.0, i / 80.0, (n - i) / 80.0)
        samples.append(val * env)
    return samples


def render(melody, sr=SR):
    out = []
    for note, beats in melody:
        freq = NOTE.get(note) if note else 0
        out.extend(square_wave(freq, beats * BEAT_SEC, sr))
    return out


def write_wav(path, samples, sr=SR):
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        frames = b"".join(struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples)
        w.writeframes(frames)


if __name__ == "__main__":
    samples = render(MELODY)
    write_wav("assets/audio/wedding-midi.wav", samples)
    print(f"wrote assets/audio/wedding-midi.wav ({len(samples)/SR:.1f}s)")
