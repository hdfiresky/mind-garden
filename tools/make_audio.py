"""Mind Garden -- procedural audio build script.

Usage (from the project root):

    python tools/make_audio.py            # rebuild every file in audio/
    python tools/make_audio.py --verify   # inspect audio/ against the contract

Renders every sound in the game from scratch with the Python standard library
(wave, math, struct, random).  No external samples, no pip dependencies.

Output format: 22050 Hz, mono, 16-bit signed PCM, written to audio/.

  music (seamless loops, whole bars, peak <= 0.75, RMS -22..-16 dBFS)
    bgm_garden.wav     48.0 s   70 BPM   14 bars 4/4   Dm7 | BbMaj7 | Gm7 | A7sus
    bgm_practice.wav   40.0 s   66 BPM   11 bars 4/4   same cycle, soft pulse

  sfx (soft 2-10 ms attack, clean decay, peak <= 0.85)
    ui_move, ui_confirm, orb_1..4 (C5 E5 G5 B5), flip, match, correct, miss,
    round_start, round_end, growth, streak, pause

How the loops stay seamless
---------------------------
Every musical note is summed into the loop buffer *modulo the loop length*:
a note whose tail runs past the final sample wraps around and continues at
sample 0, which is exactly what a looping player does with the event stream.
So there is no fade, no gap and no seam -- sample N-1 flows into sample 0
like any other pair of neighbouring samples.  The noise bed is filtered with a
circular one-pole (run around the ring) and modulated by LFOs whose period is
an exact integer fraction of the loop, so it is periodic too.

Tempo note: 48.0 s and 40.0 s only divide into whole 4/4 bars at certain
tempos, so the brief's approximate 72 / 64 BPM resolve to 70 / 66 BPM (14 and
11 bars).  Whole bars matter for the harmonic grid; tempo is approximate.

Determinism: every random draw uses a fixed seed and nothing depends on the
clock, environment or platform, so re-running this script produces
byte-identical WAV files.

Layout of this file:
    dsp helpers -> instruments -> envelopes -> music builders -> sfx builders
    -> format / normalise / write -> main
"""

import math
import os
import random
import struct
import sys
import wave

SAMPLE_RATE = 22050
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT_ROOT, "audio")

TWO_PI = 2.0 * math.pi

# --------------------------------------------------------------------------
# dsp helpers
# --------------------------------------------------------------------------

_TABLE = 4096
_SIN = [math.sin(TWO_PI * i / _TABLE) for i in range(_TABLE + 1)]


def sine(phase):
    """Sine from a wavetable with linear interpolation; phase in cycles."""
    x = (phase - math.floor(phase)) * _TABLE
    i = int(x)
    f = x - i
    a = _SIN[i]
    return a + (_SIN[i + 1] - a) * f


class Buffer:
    """A mono float sample buffer."""

    __slots__ = ("n", "d")

    def __init__(self, seconds):
        self.n = int(round(seconds * SAMPLE_RATE))
        self.d = [0.0] * self.n


def tone(buf, t0, dur, partials, env, gain=1.0, phase=0.0, wrap=True):
    """Add a set of sine partials sharing one amplitude envelope.

    partials : sequence of (frequency_hz, relative_gain)
    env      : callable(t_seconds) -> 0..1
    wrap     : when True the tail folds back to sample 0 (loop-safe);
               when False it is clipped at the end of the buffer (sfx).
    """
    n = int(round(dur * SAMPLE_RATE))
    if n <= 0:
        return
    length = buf.n
    d = buf.d
    osc = []
    for k, (freq, g) in enumerate(partials):
        if freq <= 0.0 or freq >= SAMPLE_RATE * 0.5:
            continue
        osc.append([phase + 0.13731 * k, freq / SAMPLE_RATE, g * gain])
    if not osc:
        return
    idx = int(round(t0 * SAMPLE_RATE))
    if wrap:
        idx %= length
    elif idx < 0 or idx >= length:
        return
    for i in range(n):
        e = env(i / SAMPLE_RATE)
        if e:
            s = 0.0
            for o in osc:
                s += o[2] * sine(o[0])
                p = o[0] + o[1]
                if p >= 1.0:
                    p -= 1.0
                o[0] = p
            d[idx] += s * e
        idx += 1
        if idx >= length:
            if wrap:
                idx = 0
            else:
                break


def tone_sweep(buf, t0, dur, f_start, f_end, glide, env, gain=1.0, wrap=True):
    """One sine whose pitch glides exponentially from f_start to f_end."""
    n = int(round(dur * SAMPLE_RATE))
    if n <= 0:
        return
    length = buf.n
    d = buf.d
    idx = int(round(t0 * SAMPLE_RATE))
    idx = idx % length if wrap else idx
    if not wrap and (idx < 0 or idx >= length):
        return
    ph = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        f = f_end + (f_start - f_end) * math.exp(-t / glide)
        e = env(t)
        if e:
            d[idx] += sine(ph) * e * gain
        ph += f / SAMPLE_RATE
        if ph >= 1.0:
            ph -= 1.0
        idx += 1
        if idx >= length:
            if wrap:
                idx = 0
            else:
                break


def noise_burst(buf, rng, gain, attack, tau, lp_a=0.5, hp_a=0.0):
    """White noise through a one-pole lowpass (and optional highpass).

    Works in place on the whole buffer: the filter starts from silence, so the
    first sample is exactly zero and the burst has no start click.
    """
    d = buf.d
    l1 = 0.0
    l2 = 0.0
    for i in range(buf.n):
        t = i / SAMPLE_RATE
        x = rng.uniform(-1.0, 1.0)
        l1 += lp_a * (x - l1)
        if hp_a:
            l2 += hp_a * (l1 - l2)
            y = l1 - l2
        else:
            y = l1
        if t < attack:
            s = t / attack
            e = 0.5 - 0.5 * math.cos(math.pi * s)
        else:
            e = math.exp(-(t - attack) / tau)
        d[i] += y * e * gain


def one_pole(sig, a):
    """Causal one-pole lowpass, starting from rest (safe: signal starts at 0)."""
    out = [0.0] * len(sig)
    prev = 0.0
    for i, x in enumerate(sig):
        prev += a * (x - prev)
        out[i] = prev
    return out


def one_pole_circular(sig, a, stages=1):
    """One-pole lowpass as a circular convolution (periodic by construction).

    The recursion is warmed up on the tail of the signal so that the filter
    state entering sample 0 is the steady state of the ring; the result is
    then periodic to within exp(-10), i.e. ~5e-5 of full scale.
    """
    y = list(sig)
    n = len(y)
    warm = min(n, int(10.0 / a) + 8)
    for _ in range(stages):
        state = 0.0
        for i in range(n - warm, n):
            state += a * (y[i] - state)
        out = [0.0] * n
        for i in range(n):
            state += a * (y[i] - state)
            out[i] = state
        y = out
    return y


# --------------------------------------------------------------------------
# envelopes
# --------------------------------------------------------------------------


def env_attack_decay(attack, tau):
    """Raised-cosine attack, then exponential decay."""

    def f(t):
        if t < attack:
            s = t / attack
            return 0.5 - 0.5 * math.cos(math.pi * s)
        return math.exp(-(t - attack) / tau)

    return f


def env_sustain(attack, release, total):
    """Smooth rise to 1, hold, smooth fall to 0 at `total` seconds."""

    start_r = total - release

    def f(t):
        if t <= 0.0 or t >= total:
            return 0.0
        if t < attack:
            s = t / attack
            return s * s * (3.0 - 2.0 * s)
        if t >= start_r:
            s = (t - start_r) / release
            return 1.0 - s * s * (3.0 - 2.0 * s)
        return 1.0

    return f


# --------------------------------------------------------------------------
# instruments
# --------------------------------------------------------------------------

# (frequency ratio, relative gain, decay time scale)
BELL_PARTIALS = (
    (1.0, 1.0, 1.0),
    (2.0, 0.20, 0.55),
    (3.0, 0.085, 0.40),
    (4.18, 0.045, 0.28),
)


def bell(buf, t0, freq, gain, tau, dur=None, attack=0.005, wrap=True):
    """Soft-mallet bell: inharmonic-ish overtones, higher ones die faster."""
    if dur is None:
        dur = min(6.0 * tau, 2.5)
    for ratio, pg, ds in BELL_PARTIALS:
        f = freq * ratio
        if f >= SAMPLE_RATE * 0.45:
            continue
        tone(buf, t0, dur, ((f, 1.0),), env_attack_decay(attack, tau * ds),
             gain * pg, phase=0.31 * ratio, wrap=wrap)


def pad_note(buf, t0, freq, gain, env, total, wrap=True):
    """Two slightly detuned copies, one smooth and one with a touch of odd
    harmonics.  The detune produces a slow, gentle chorus beat."""
    tone(buf, t0, total,
         ((freq * 0.9984, 1.0), (freq * 1.9968, 0.15), (freq * 2.9952, 0.06)),
         env, gain, phase=0.17, wrap=wrap)
    tone(buf, t0, total,
         ((freq * 1.0021, 1.0), (freq * 2.0042, 0.10)),
         env, gain * 0.9, phase=0.63, wrap=wrap)


def add_air(buf, rng, gain, cycles, phase0, lp_a=0.20, band_a=0.015):
    """Periodic filtered-noise air bed with a slow breathing LFO."""
    n = buf.n
    x = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    x = one_pole_circular(x, lp_a, 2)          # take the fizz off
    low = one_pole_circular(x, band_a, 1)
    band = [a - b for a, b in zip(x, low)]     # remove the rumble
    energy = math.sqrt(sum(v * v for v in band) / n)
    if energy <= 0.0:
        return
    scale = gain / energy
    d = buf.d
    step = float(cycles) / n
    ph = phase0
    for i in range(n):
        m = 0.5 + 0.5 * sine(ph)               # 0..1, period = loop / cycles
        d[i] += band[i] * (0.55 + 0.45 * m) * scale
        ph += step
        if ph >= 1.0:
            ph -= 1.0


# --------------------------------------------------------------------------
# music
# --------------------------------------------------------------------------

# Pad voicing [Hz] and sub frequency [Hz] for each chord.
CHORDS = {
    "Dm7":    ((146.83, 174.61, 220.00, 261.63), 73.42),
    "BbMaj7": ((116.54, 146.83, 174.61, 220.00), 58.27),
    "Gm7":    ((98.00, 116.54, 146.83, 174.61), 49.00),
    "A7sus":  ((110.00, 146.83, 164.81, 196.00), 55.00),
}


def add_pads(buf, bar, schedule, gain, sub_gain, attack, release):
    for start_bar, bars, name in schedule:
        t0 = start_bar * bar
        dur = bars * bar
        tones, sub = CHORDS[name]
        total = dur + release
        env = env_sustain(attack, release, total)
        for freq in tones:
            pad_note(buf, t0, freq, gain, env, total)
        # A soft halo an octave above the third of the chord: it moves with
        # the harmony and adds presence without crowding the orb register.
        pad_note(buf, t0, tones[2] * 2.0, gain * 0.55, env, total)
        tone(buf, t0, total, ((sub, 1.0),), env, sub_gain, phase=0.25)


def build_garden():
    """48.0 s, 70 BPM, 14 bars.  Night garden: pad, sparse bells, air."""
    loop = 48.0
    buf = Buffer(loop)
    bar = loop / 14.0  # 3.42857 s
    rng = random.Random(2001)

    schedule = ((0, 4, "Dm7"), (4, 3, "BbMaj7"), (7, 4, "Gm7"), (11, 3, "A7sus"))
    add_pads(buf, bar, schedule, gain=0.055, sub_gain=0.075,
             attack=2.4, release=3.0)

    # Sparse plucked bell motif over the chord tones, never on the downbeat.
    plucks = (
        (1.70, 587.33, 0.050),   # D5
        (5.50, 440.00, 0.038),   # A4
        (9.20, 698.46, 0.044),   # F5
        (13.90, 587.33, 0.050),  # D5  (BbMaj7)
        (17.60, 523.25, 0.040),  # C5
        (21.90, 783.99, 0.036),  # G5
        (26.10, 392.00, 0.044),  # G4  (Gm7)
        (30.30, 587.33, 0.038),  # D5
        (34.60, 466.16, 0.044),  # Bb4
        (38.90, 659.25, 0.036),  # E5  (A7sus)
        (43.20, 880.00, 0.032),  # A5
        (46.60, 587.33, 0.026),  # D5, leads back into the top
    )
    for t0, freq, gain in plucks:
        bell(buf, t0, freq, gain * 1.5, tau=0.42, dur=2.8, attack=0.013)

    # Filtered air: two slow, loop-periodic modulation cycles.
    add_air(buf, rng, 0.042, 3, 0.00)
    add_air(buf, rng, 0.024, 7, 0.37)
    return buf


def build_practice():
    """40.0 s, 66 BPM, 11 bars.  Same world, a touch more pulse."""
    loop = 40.0
    buf = Buffer(loop)
    bar = loop / 11.0  # 3.63636 s
    rng = random.Random(3001)

    schedule = ((0, 3, "Dm7"), (3, 3, "BbMaj7"), (6, 3, "Gm7"), (9, 2, "A7sus"))
    add_pads(buf, bar, schedule, gain=0.046, sub_gain=0.060,
             attack=2.0, release=2.8)

    # Heart-beat: two soft low thumps at the top of every bar.  The quiet
    # octave above carries the pulse on small speakers.
    for b in range(11):
        t0 = b * bar
        tone_sweep(buf, t0, 0.40, 74.0, 44.0, 0.055,
                   env_attack_decay(0.008, 0.055), 0.15)
        tone_sweep(buf, t0, 0.40, 148.0, 88.0, 0.040,
                   env_attack_decay(0.008, 0.035), 0.045)
        tone_sweep(buf, t0 + 0.30, 0.28, 66.0, 42.0, 0.05,
                   env_attack_decay(0.008, 0.045), 0.075)
        tone_sweep(buf, t0 + 0.30, 0.28, 132.0, 84.0, 0.040,
                   env_attack_decay(0.008, 0.030), 0.022)

    # Brushed noise every two bars, wide and quiet.
    brush_env = env_sustain(0.16, 0.30, 0.5)
    for b in range(0, 11, 2):
        t0 = b * bar + 1.4
        n = int(round(0.5 * SAMPLE_RATE))
        start = int(round(t0 * SAMPLE_RATE)) % buf.n
        d = buf.d
        l1 = 0.0
        l2 = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            x = rng.uniform(-1.0, 1.0)
            l1 += 0.35 * (x - l1)
            l2 += 0.02 * (l1 - l2)
            y = l1 - l2
            e = brush_env(t)
            idx = (start + i) % buf.n
            d[idx] += y * e * 0.05

    # Low plucks (below the orb register, so orb tones stay clear).
    plucks = (
        (bar * 2.60, 392.00, 0.048),
        (bar * 4.70, 293.66, 0.042),
        (bar * 6.40, 233.08, 0.045),
        (bar * 8.80, 349.23, 0.039),
        (bar * 10.30, 220.00, 0.042),
    )
    for t0, freq, gain in plucks:
        bell(buf, t0, freq, gain, tau=0.34, dur=2.2, attack=0.014)

    add_air(buf, rng, 0.032, 2, 0.00)
    add_air(buf, rng, 0.018, 5, 0.61)
    return buf


# --------------------------------------------------------------------------
# sfx
# --------------------------------------------------------------------------


def finalize(buf, peak, fade_in=0.0, fade_out=0.01):
    """Fade the edges (raised cosine, so no slope discontinuity) and peak-normalise."""
    n = buf.n
    d = buf.d
    fi = int(round(fade_in * SAMPLE_RATE))
    for i in range(min(fi, n)):
        s = i / fi
        d[i] *= s * s * (3.0 - 2.0 * s)
    fo = int(round(fade_out * SAMPLE_RATE))
    if fo > 0:
        for i in range(max(0, n - fo), n):
            s = (n - i) / fo
            d[i] *= s * s * (3.0 - 2.0 * s)
    pk = max(max(d), -min(d))
    if pk > 0.0:
        g = peak / pk
        buf.d = [v * g for v in d]
    return buf


def sfx_ui_move():
    buf = Buffer(0.06)
    rng = random.Random(1001)
    noise_burst(buf, rng, 0.55, attack=0.002, tau=0.011, lp_a=0.55)
    tone(buf, 0.0, 0.06, ((1900.0, 1.0),), env_attack_decay(0.002, 0.008), 0.16)
    return finalize(buf, 0.42, fade_out=0.005)


def sfx_ui_confirm():
    buf = Buffer(0.12)
    for t0, freq, gain in ((0.0, 392.00, 0.50), (0.048, 523.25, 0.62)):
        tone(buf, t0, 0.12 - t0,
             ((freq, 1.0), (freq * 2.0, 0.22), (freq * 3.0, 0.06)),
             env_attack_decay(0.004, 0.035), gain)
    return finalize(buf, 0.62, fade_in=0.001, fade_out=0.012)


def sfx_orb(freq, index):
    buf = Buffer(0.45)
    bell(buf, 0.0, freq, 0.85, tau=0.150, dur=0.45, attack=0.004, wrap=False)
    rng = random.Random(4100 + index)
    noise_burst(buf, rng, 0.05, attack=0.001, tau=0.006, lp_a=0.32)
    return finalize(buf, 0.72, fade_out=0.055)


def sfx_flip():
    buf = Buffer(0.09)
    rng = random.Random(1005)
    d = buf.d
    lo = 0.0
    hi = 0.0
    env = env_sustain(0.018, 0.068, 0.09)   # quick paper swish, gentle tail
    for i in range(buf.n):
        t = i / SAMPLE_RATE
        x = rng.uniform(-1.0, 1.0)
        a = 0.10 + 0.55 * (t / 0.09)   # opening filter = upward "swish"
        lo += a * (x - lo)
        hi += 0.04 * (lo - hi)
        y = lo - hi
        d[i] += y * env(t) * 0.70
    tone_sweep(buf, 0.0, 0.09, 900.0, 1500.0, 0.05, env, 0.08, wrap=False)
    return finalize(buf, 0.50, fade_in=0.002, fade_out=0.012)


def sfx_match():
    buf = Buffer(0.50)
    for t0, freq, gain in ((0.0, 587.33, 0.55), (0.10, 880.00, 0.50),
                           (0.20, 1174.66, 0.30)):
        bell(buf, t0, freq, gain, tau=0.26, dur=0.50 - t0, attack=0.006,
             wrap=False)
    return finalize(buf, 0.72, fade_out=0.08)


def sfx_correct():
    buf = Buffer(0.40)
    for k, freq in enumerate((587.33, 698.46, 880.00)):
        t0 = 0.075 * k
        bell(buf, t0, freq, 0.55 - 0.05 * k, tau=0.13, dur=0.40 - t0,
             attack=0.005, wrap=False)
    return finalize(buf, 0.70, fade_out=0.07)


def sfx_miss():
    buf = Buffer(0.35)
    for t0, freq, gain in ((0.0, 440.00, 0.50), (0.09, 349.23, 0.55)):
        tone(buf, t0, 0.35 - t0, ((freq, 1.0), (freq * 2.0, 0.12)),
             env_attack_decay(0.008, 0.10), gain, wrap=False)
    buf.d = one_pole(buf.d, 0.35)   # muted, no edge
    return finalize(buf, 0.55, fade_out=0.06)


def sfx_round_start():
    buf = Buffer(0.90)
    rng = random.Random(1011)
    total = 0.90
    env = env_sustain(0.42, 0.40, total)
    for k, freq in enumerate((146.83, 220.00, 293.66, 440.00)):
        pad_note(buf, 0.0, freq, 0.16, env, total, wrap=False)
        tone(buf, 0.0, total, ((freq * 1.0019, 1.0),), env, 0.06,
             phase=0.5 + 0.13 * k, wrap=False)
    tone(buf, 0.10, 0.80, ((1174.66, 1.0),), env_sustain(0.45, 0.30, 0.80),
         0.05, wrap=False)
    # Airy high band whose cutoff opens with the swell.
    d = buf.d
    lp = 0.0
    for i in range(buf.n):
        t = i / SAMPLE_RATE
        x = rng.uniform(-1.0, 1.0)
        a = 0.03 + 0.25 * (t / total)
        lp += a * (x - lp)
        d[i] += (x - lp) * env(t) * 0.055
    return finalize(buf, 0.62, fade_in=0.004, fade_out=0.06)


def sfx_round_end():
    buf = Buffer(1.40)
    env = env_attack_decay(0.10, 0.50)
    for k, freq in enumerate((146.83, 220.00, 293.66, 349.23)):
        pad_note(buf, 0.0, freq, 0.13, env, 1.40, wrap=False)
    bell(buf, 0.02, 587.33, 0.30, tau=0.22, dur=1.30, attack=0.006, wrap=False)
    return finalize(buf, 0.70, fade_in=0.002, fade_out=0.12)


def sfx_growth():
    buf = Buffer(1.60)
    total = 1.60
    env = env_attack_decay(0.35, 0.55)
    # Warm sus2 chord (D-A-D-E): blooms in, never clashes with the garden.
    for freq in (146.83, 220.00, 293.66, 329.63):
        pad_note(buf, 0.0, freq, 0.13, env, total, wrap=False)
    # Rising sparkle: D6 E6 A6 D7, each a soft bell.
    sparkle = ((0.05, 1174.66, 0.26), (0.135, 1318.51, 0.22),
               (0.22, 1760.00, 0.17), (0.305, 2349.32, 0.11))
    for t0, freq, gain in sparkle:
        bell(buf, t0, freq, gain, tau=0.16, dur=total - t0, attack=0.004,
             wrap=False)
    return finalize(buf, 0.75, fade_in=0.002, fade_out=0.14)


def sfx_streak():
    buf = Buffer(0.70)
    bell(buf, 0.0, 587.33, 0.50, tau=0.16, dur=0.70, attack=0.005, wrap=False)
    bell(buf, 0.14, 880.00, 0.55, tau=0.22, dur=0.56, attack=0.005, wrap=False)
    tone(buf, 0.14, 0.56, ((220.00, 1.0), (440.00, 0.15)),
         env_sustain(0.05, 0.50, 0.56), 0.10, wrap=False)
    return finalize(buf, 0.68, fade_out=0.10)


def sfx_pause():
    buf = Buffer(0.20)
    tone(buf, 0.0, 0.20, ((520.0, 1.0), (1040.0, 0.15)),
         env_attack_decay(0.003, 0.045), 0.50)
    rng = random.Random(1014)
    noise_burst(buf, rng, 0.16, attack=0.002, tau=0.020, lp_a=0.40)
    buf.d = one_pole(buf.d, 0.45)   # muted thud, no edge
    return finalize(buf, 0.40, fade_in=0.002, fade_out=0.05)


# --------------------------------------------------------------------------
# output
# --------------------------------------------------------------------------


def normalize_music(buf, target_db=-19.5, peak_limit=0.75):
    d = buf.d
    pk = max(max(d), -min(d))
    rms = math.sqrt(sum(v * v for v in d) / len(d))
    gain = 1.0
    if rms > 0.0:
        gain = (10.0 ** (target_db / 20.0)) / rms
    if pk * gain > peak_limit:
        gain = peak_limit / pk
    buf.d = [v * gain for v in d]
    return buf


def quantize(d):
    out = []
    for v in d:
        iv = int(round(v * 32767.0))
        if iv > 32767:
            iv = 32767
        elif iv < -32768:
            iv = -32768
        out.append(iv)
    return out


def write_wav(path, ints):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(struct.pack("<%dh" % len(ints), *ints))


def stats(ints):
    pk = max(max(ints), -min(ints)) / 32768.0
    rms = math.sqrt(sum(v * v for v in ints) / len(ints)) / 32768.0
    return pk, rms


def db(x):
    return 20.0 * math.log10(x) if x > 0.0 else float("-inf")


def seam_report(ints, window=2048):
    """Loop-seam evidence.

    step      absolute last->first sample difference (0..1)
    pct       where that step ranks among all adjacent steps in the file
    head/tail RMS over a ~93 ms window either side of the seam
    """
    step = abs(ints[-1] - ints[0]) / 32768.0
    lim = abs(ints[-1] - ints[0])
    diffs = [abs(a - b) for a, b in zip(ints[1:], ints[:-1])]
    below = sum(1 for v in diffs if v < lim)
    mean_step = (sum(diffs) / len(diffs)) / 32768.0
    pct = 100.0 * below / len(diffs)
    head = math.sqrt(sum(v * v for v in ints[:window]) / window) / 32768.0
    tail = math.sqrt(sum(v * v for v in ints[-window:]) / window) / 32768.0
    return step, mean_step, head, tail, pct


EXPECTED = (
    ("bgm_garden.wav", 48.0, "music"),
    ("bgm_practice.wav", 40.0, "music"),
    ("ui_move.wav", 0.06, "sfx"),
    ("ui_confirm.wav", 0.12, "sfx"),
    ("orb_1.wav", 0.45, "sfx"),
    ("orb_2.wav", 0.45, "sfx"),
    ("orb_3.wav", 0.45, "sfx"),
    ("orb_4.wav", 0.45, "sfx"),
    ("flip.wav", 0.09, "sfx"),
    ("match.wav", 0.50, "sfx"),
    ("correct.wav", 0.40, "sfx"),
    ("miss.wav", 0.35, "sfx"),
    ("round_start.wav", 0.90, "sfx"),
    ("round_end.wav", 1.40, "sfx"),
    ("growth.wav", 1.60, "sfx"),
    ("streak.wav", 0.70, "sfx"),
    ("pause.wav", 0.20, "sfx"),
)


def read_wav(path):
    with wave.open(path, "rb") as w:
        channels = w.getnchannels()
        width = w.getsampwidth()
        rate = w.getframerate()
        frames = w.getnframes()
        raw = w.readframes(frames)
    return channels, rate, width, frames, struct.unpack("<%dh" % frames, raw)


def verify():
    """Inspect the files this script writes and assert the audio contract."""
    bad = 0
    print("%-16s %8s %8s %8s %9s %9s %8s"
          % ("file", "ch/rate", "frames", "dur(s)", "peak", "rms dB", "edges"))
    for name, target, kind in EXPECTED:
        path = os.path.join(OUT_DIR, name)
        if not os.path.exists(path):
            print("%-16s MISSING" % name)
            bad += 1
            continue
        ch, rate, width, frames, ints = read_wav(path)
        pk, rms = stats(ints)
        dur = frames / float(rate)
        edges = max(abs(ints[0]), abs(ints[-1])) / 32768.0
        print("%-16s %4d/%-5d %8d %8.3f %9.3f %9.1f %8.4f"
              % (name, ch, rate, frames, dur, pk, db(rms), edges))
        if ch != 1 or rate != SAMPLE_RATE or width != 2:
            print("  !! format is not 22050 Hz mono 16-bit")
            bad += 1
        if abs(dur - target) > 1.0 / SAMPLE_RATE + 1e-9:
            print("  !! duration %.4f != %.4f" % (dur, target))
            bad += 1
        limit = 0.75 if kind == "music" else 0.85
        if pk > limit:
            print("  !! peak %.3f over %.2f" % (pk, limit))
            bad += 1
        if abs(ints[0]) > 327 or abs(ints[-1]) > 327:
            if kind == "sfx":
                print("  !! edge sample not near zero (click)")
                bad += 1
        if kind == "music":
            if not (-22.0 <= db(rms) <= -16.0):
                print("  !! music rms %.1f outside -22..-16 dBFS" % db(rms))
                bad += 1
            step, mean_step, head, tail, pct = seam_report(ints)
            print("     seam: last->first %.5f, %.1f percentile of "
                  "all steps (mean %.5f), head/tail rms %+.1f dB"
                  % (step, pct, mean_step, db(tail / head)))

    print()
    print("orb fundamentals (Goertzel, strongest local peak)")
    checks = ((523.25, "orb_1.wav"), (659.25, "orb_2.wav"),
              (783.99, "orb_3.wav"), (987.77, "orb_4.wav"))
    for freq, name in checks:
        _c, _r, _w, _n, ints = read_wav(os.path.join(OUT_DIR, name))
        best = 0.0
        best_f = 0.0
        f = freq - 40.0
        while f <= freq + 40.0:
            mag = goertzel(ints, f)
            if mag > best:
                best = mag
                best_f = f
            f += 1.0
        cents = 1200.0 * math.log2(best_f / freq)
        print("  %-12s target %7.2f Hz  measured %7.2f Hz  (%+.1f cents)"
              % (name, freq, best_f, cents))

    print()
    print("VERIFY: %s" % ("OK" if bad == 0 else "%d problem(s)" % bad))
    return 1 if bad else 0


def goertzel(ints, freq, seconds=0.12):
    """Magnitude of one frequency over the first `seconds` of a buffer."""
    n = min(len(ints), int(seconds * SAMPLE_RATE))
    k = 2.0 * math.pi * freq / SAMPLE_RATE
    coeff = 2.0 * math.cos(k)
    s0 = s1 = s2 = 0.0
    for i in range(n):
        s0 = ints[i] / 32768.0 + coeff * s1 - s2
        s2 = s1
        s1 = s0
    return math.sqrt(s1 * s1 + s2 * s2 - coeff * s1 * s2) / n


def main():
    if "--verify" in sys.argv[1:]:
        return verify()
    os.makedirs(OUT_DIR, exist_ok=True)

    music = (
        ("bgm_garden.wav", build_garden()),
        ("bgm_practice.wav", build_practice()),
    )
    files = []
    for name, buf in music:
        normalize_music(buf)
        ints = quantize(buf.d)
        write_wav(os.path.join(OUT_DIR, name), ints)
        files.append((name, ints, True))

    sfx = (
        ("ui_move.wav", sfx_ui_move()),
        ("ui_confirm.wav", sfx_ui_confirm()),
        ("orb_1.wav", sfx_orb(523.25, 1)),
        ("orb_2.wav", sfx_orb(659.25, 2)),
        ("orb_3.wav", sfx_orb(783.99, 3)),
        ("orb_4.wav", sfx_orb(987.77, 4)),
        ("flip.wav", sfx_flip()),
        ("match.wav", sfx_match()),
        ("correct.wav", sfx_correct()),
        ("miss.wav", sfx_miss()),
        ("round_start.wav", sfx_round_start()),
        ("round_end.wav", sfx_round_end()),
        ("growth.wav", sfx_growth()),
        ("streak.wav", sfx_streak()),
        ("pause.wav", sfx_pause()),
    )
    for name, buf in sfx:
        ints = quantize(buf.d)
        write_wav(os.path.join(OUT_DIR, name), ints)
        files.append((name, ints, False))

    print("%-18s %8s %8s %9s %9s" % ("file", "dur(s)", "peak", "peak dB", "rms dB"))
    for name, ints, _is_music in files:
        pk, rms = stats(ints)
        print("%-18s %8.3f %8.3f %9.1f %9.1f"
              % (name, len(ints) / SAMPLE_RATE, pk, db(pk), db(rms)))

    print()
    print("music loop seams (last sample -> first sample)")
    for name, ints, is_music in files:
        if not is_music:
            continue
        step, mean_step, head, tail, pct = seam_report(ints)
        print("%-18s step %.5f  mean |diff| %.5f  step percentile %5.1f%%  "
              "head rms %.4f  tail rms %.4f  delta %+.1f dB"
              % (name, step, mean_step, pct, head, tail, db(tail / head)))


if __name__ == "__main__":
    sys.exit(main())
