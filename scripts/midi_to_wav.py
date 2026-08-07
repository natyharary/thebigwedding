#!/usr/bin/env python3
"""Minimal Standard MIDI File (format 0/1) parser + 8-bit square-wave
synth renderer. No external deps — stdlib only (struct, wave).

Reads a .mid file, extracts note-on/note-off events (merging all tracks
for format 1), honors tempo meta-events, and renders each active note as
a square wave to a mono WAV file — matching the chiptune style used
elsewhere on this site (see gen_audio.py).

Usage: python3 midi_to_wav.py <input.mid> <output.wav>
"""
import struct
import sys
import wave

SR = 22050
VOLUME = 0.16


def read_varlen(data, i):
    value = 0
    while True:
        byte = data[i]
        i += 1
        value = (value << 7) | (byte & 0x7F)
        if not (byte & 0x80):
            break
    return value, i


def parse_track(data, i):
    """Parse one MTrk chunk starting at i (pointing at 'MTrk'). Returns
    (events, next_i) where events is a list of (abs_tick, type, data)."""
    assert data[i:i + 4] == b"MTrk", f"expected MTrk at {i}, got {data[i:i+4]!r}"
    length = struct.unpack(">I", data[i + 4:i + 8])[0]
    start = i + 8
    end = start + length
    pos = start
    tick = 0
    running_status = None
    events = []
    while pos < end:
        delta, pos = read_varlen(data, pos)
        tick += delta
        status = data[pos]
        if status < 0x80:
            # running status: reuse previous status byte, this byte is data
            status = running_status
        else:
            pos += 1
            running_status = status if status < 0xF0 else running_status

        if status == 0xFF:  # meta event
            meta_type = data[pos]
            pos += 1
            mlen, pos = read_varlen(data, pos)
            payload = data[pos:pos + mlen]
            pos += mlen
            if meta_type == 0x51 and mlen == 3:  # Set Tempo
                microsec_per_beat = (payload[0] << 16) | (payload[1] << 8) | payload[2]
                events.append((tick, "tempo", microsec_per_beat))
            elif meta_type == 0x2F:  # End of Track
                pass
        elif status in (0xF0, 0xF7):  # sysex
            slen, pos = read_varlen(data, pos)
            pos += slen
        else:
            hi = status & 0xF0
            if hi in (0x80, 0x90, 0xA0, 0xB0, 0xE0):
                d1, d2 = data[pos], data[pos + 1]
                pos += 2
                if hi == 0x90 and d2 > 0:
                    events.append((tick, "on", d1))
                elif hi == 0x90 and d2 == 0:
                    events.append((tick, "off", d1))
                elif hi == 0x80:
                    events.append((tick, "off", d1))
                # ignore other channel messages (aftertouch/CC/pitch bend)
            elif hi in (0xC0, 0xD0):
                pos += 1  # program change / channel pressure: 1 data byte
            else:
                pos += 1
    return events, end


def parse_smf(data):
    assert data[0:4] == b"MThd"
    header_len = struct.unpack(">I", data[4:8])[0]
    fmt, ntrks, division = struct.unpack(">HHH", data[8:14])
    if division & 0x8000:
        raise NotImplementedError("SMPTE timecode division not supported")
    ticks_per_beat = division

    i = 8 + header_len
    all_events = []
    for _ in range(ntrks):
        events, i = parse_track(data, i)
        all_events.extend(events)
    all_events.sort(key=lambda e: e[0])
    return ticks_per_beat, all_events


def midi_note_to_freq(n):
    return 440.0 * (2.0 ** ((n - 69) / 12.0))


def render(events, ticks_per_beat, sr=SR, volume=VOLUME):
    """Turn (tick, type, note) events into a mono sample buffer."""
    tempo = 500000  # default 120bpm (microseconds per quarter note)
    last_tick = 0
    last_time = 0.0
    active = {}  # note -> start_time
    segments = []  # (start_time, end_time, note)

    def tick_to_time(tick):
        return last_time + (tick - last_tick) * (tempo / 1_000_000.0) / ticks_per_beat

    for tick, etype, val in events:
        t = tick_to_time(tick)
        if etype == "tempo":
            last_tick, last_time, tempo = tick, t, val
        elif etype == "on":
            active[val] = t
        elif etype == "off":
            if val in active:
                segments.append((active.pop(val), t, val))

    if not segments:
        return []

    total_end = max(seg[1] for seg in segments)
    n_samples = int(total_end * sr) + sr // 4
    buf = [0.0] * n_samples

    for start, end, note in segments:
        freq = midi_note_to_freq(note)
        s0 = int(start * sr)
        s1 = int(end * sr)
        n = s1 - s0
        if n <= 0:
            continue
        period = sr / freq
        env_len = min(80, n // 4) or 1
        for k in range(n):
            phase = (k % period) / period
            val = volume if phase < 0.5 else -volume
            env = min(1.0, k / env_len, (n - k) / env_len)
            idx = s0 + k
            if 0 <= idx < n_samples:
                buf[idx] += val * env

    peak = max((abs(x) for x in buf), default=0)
    if peak > 0.95:
        scale = 0.95 / peak
        buf = [x * scale for x in buf]
    return buf


def write_wav(path, samples, sr=SR):
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        frames = b"".join(
            struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples
        )
        w.writeframes(frames)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: midi_to_wav.py <input.mid> <output.wav>")
        sys.exit(1)
    in_path, out_path = sys.argv[1], sys.argv[2]
    with open(in_path, "rb") as f:
        data = f.read()
    ticks_per_beat, events = parse_smf(data)
    samples = render(events, ticks_per_beat)
    write_wav(out_path, samples)
    print(f"wrote {out_path} ({len(samples)/SR:.1f}s, {len(events)} events)")
