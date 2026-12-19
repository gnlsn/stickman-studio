"""Zero-dependency procedural SFX & pulse synthesizer for StickMan Studio.

Generates clean, license-free sound effects and subtle background pulses
using pure Python math and the standard `wave` / `struct` modules.
"""

import math
import random
import struct
import wave

SAMPLE_RATE = 44100


def read_wav_mono(path):
    """Read a 16-bit PCM mono WAV file and return (samples_float_list, sample_rate)."""
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sampwidth != 2:
        raise ValueError(f"Expected 16-bit PCM WAV, got {sampwidth * 8}-bit: {path}")
    count = len(raw) // 2
    values = struct.unpack(f"<{count}h", raw)
    if n_channels > 1:
        values = values[::n_channels]
    return [s / 32768.0 for s in values], sr


def write_wav_mono(path, samples, sr=SAMPLE_RATE):
    """Write normalized float samples (-1.0..1.0) to a 16-bit PCM mono WAV file."""
    clamped = [max(-0.98, min(0.98, s)) for s in samples]
    data = struct.pack(f"<{len(clamped)}h", *[int(s * 32767) for s in clamped])
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(data)


def add_tone(buf, start_s, dur_s, freq_fn, amp=0.14, env_fn=None, sr=SAMPLE_RATE):
    i0 = int(start_s * sr)
    n = int(dur_s * sr)
    phase = 0.0
    for k in range(n):
        idx = i0 + k
        if 0 <= idx < len(buf):
            t = k / sr
            u = k / max(1, n - 1)
            f = freq_fn(t, u)
            phase += 2.0 * math.pi * f / sr
            env = env_fn(u) if env_fn else math.sin(math.pi * u) ** 0.5
            buf[idx] += amp * env * math.sin(phase)


def add_noise(buf, start_s, dur_s, amp=0.10, lp_coeff=0.82, seed=42, sr=SAMPLE_RATE):
    rng = random.Random(seed)
    i0 = int(start_s * sr)
    n = int(dur_s * sr)
    lp = 0.0
    for k in range(n):
        idx = i0 + k
        if 0 <= idx < len(buf):
            u = k / max(1, n - 1)
            lp = lp_coeff * lp + (1.0 - lp_coeff) * rng.uniform(-1.0, 1.0)
            env = math.sin(math.pi * u) ** 1.2 if lp_coeff > 0.7 else math.exp(-u * 13.0)
            buf[idx] += amp * env * lp * 2.2


def add_cash_ding(buf, t0, amp=0.10, sr=SAMPLE_RATE):
    add_tone(buf, t0, 0.30, lambda t, u: 1318.5, amp=amp, env_fn=lambda u: math.exp(-u * 6.5), sr=sr)
    add_tone(buf, t0 + 0.08, 0.55, lambda t, u: 1975.5, amp=amp * 1.15, env_fn=lambda u: math.exp(-u * 4.8), sr=sr)


def add_whoosh(buf, t0, amp=0.075, sr=SAMPLE_RATE):
    add_noise(buf, t0, 0.22, amp=amp, lp_coeff=0.86, seed=101, sr=sr)


def add_crash(buf, t0, amp=0.12, sr=SAMPLE_RATE):
    add_noise(buf, t0, 0.35, amp=amp, lp_coeff=0.55, seed=77, sr=sr)
    add_tone(buf, t0, 0.22, lambda t, u: 145.0 - 85.0 * u, amp=amp * 0.9, env_fn=lambda u: math.exp(-u * 8.0), sr=sr)


def add_key_click(buf, t0, amp=0.22, sr=SAMPLE_RATE):
    add_noise(buf, t0, 0.04, amp=amp, lp_coeff=0.25, seed=9, sr=sr)
    add_tone(buf, t0, 0.05, lambda t, u: 1700.0 - 1050.0 * u, amp=amp * 0.45, env_fn=lambda u: math.exp(-u * 16.0), sr=sr)


def add_chime(buf, t0, amp=0.085, sr=SAMPLE_RATE):
    add_tone(buf, t0, 0.35, lambda t, u: 523.25, amp=amp, env_fn=lambda u: math.exp(-u * 5.0), sr=sr)
    add_tone(buf, t0 + 0.11, 0.55, lambda t, u: 659.25, amp=amp * 1.05, env_fn=lambda u: math.exp(-u * 4.0), sr=sr)


def add_end_chord(buf, t0, dur_s=2.4, amp=0.095, sr=SAMPLE_RATE):
    for i, f in enumerate([261.63, 329.63, 392.00, 493.88, 587.33]):
        add_tone(
            buf,
            t0 + i * 0.05,
            max(0.2, dur_s - i * 0.045),
            lambda t, u, fr=f: fr,
            amp=amp * (0.85 if i > 0 else 1.0),
            env_fn=lambda u: min(1.0, u * 18.0) * math.exp(-u * 2.2),
            sr=sr,
        )


def add_cinematic_pulse(buf, start_s, end_s, shift_at_s=None, step_s=0.34, sr=SAMPLE_RATE):
    """Add a subtle rhythmic pulse under narration; lifts one octave after `shift_at_s`."""
    beat_notes = [130.81, 164.81, 196.00, 164.81, 146.83, 174.61, 220.00, 196.00]
    bt = start_s + 0.06
    idx = 0
    while bt < end_s - 0.12:
        f = beat_notes[idx % len(beat_notes)]
        if shift_at_s is not None and bt >= shift_at_s:
            add_tone(buf, bt, 0.25, lambda t, u, fr=f * 2.0: fr, amp=0.026, env_fn=lambda u: math.exp(-u * 7.5), sr=sr)
        else:
            add_tone(buf, bt, 0.18, lambda t, u, fr=f: fr, amp=0.022, env_fn=lambda u: math.exp(-u * 9.0), sr=sr)
        bt += step_s
        idx += 1


SFX_REGISTRY = {
    "cash_ding": add_cash_ding,
    "whoosh": add_whoosh,
    "crash": add_crash,
    "key_click": add_key_click,
    "chime": add_chime,
}


def apply_sfx(buf, name, t0, amp=None, sr=SAMPLE_RATE):
    """Trigger a named SFX cue from SFX_REGISTRY."""
    fn = SFX_REGISTRY.get(name)
    if fn is None:
        return False
    if amp is not None:
        fn(buf, t0, amp=amp, sr=sr)
    else:
        fn(buf, t0, sr=sr)
    return True
