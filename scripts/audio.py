"""The sound, all made in code ($0, nothing to license): a tense underscore (drone, heartbeat pulse, minor pluck
ostinato, strings), the sound effects, rain ambience, and the mix with the narrator (music ducks under the voice).

SFX names for "sfx" in a beat: impact, whoosh, splash, splash_small, bubbles, click, tick, motor, pour, skid, crash,
horn, thunder, pop, card, riser, drop, end, beep, alarm, heartbeat, glass, thud, door, wind.
"""
import json, os, subprocess, tempfile
import numpy as np

SR = 44100


def _t(d):
    return np.arange(int(d * SR)) / SR


def _noise(d, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, int(d * SR))


def _lp_fast(x, cutoff):
    """FFT brick-ish low-pass (fast, for long buffers)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def _bp_fast(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (f / hi) ** 4)) * (1 - 1 / (1 + (f / lo) ** 4))
    return np.fft.irfft(X, len(x))


def _env(n, a, d, shape=4.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) * shape / max(d, 1e-3))
    return e


def sfx(name, seed=0):
    r = np.random.default_rng(seed + hash(name) % 1000)
    if name in ('impact', 'drop', 'end', 'thud'):
        d = {'impact': 1.6, 'drop': 2.2, 'end': 2.4, 'thud': 0.5}[name]
        t = _t(d)
        f = 34 + 90 * np.exp(-t * 9)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (2.6 if name != 'thud' else 9))
        x += _lp_fast(_noise(d, seed), 900) * np.exp(-t * 14) * 1.4
        return x * (1.0 if name != 'thud' else 0.7)
    if name == 'whoosh':
        d = 0.55
        n = _noise(d, seed)
        e = np.sin(np.pi * np.linspace(0, 1, len(n))) ** 2
        return _bp_fast(n, 400, 2600) * e * 1.6
    if name in ('splash', 'splash_small'):
        d = 1.6 if name == 'splash' else 0.8
        t = _t(d)
        x = _lp_fast(_noise(d, seed), 2400) * np.exp(-t * (3.5 if name == 'splash' else 6)) * 1.6
        x += _bp_fast(_noise(d, seed + 1), 2000, 7000) * np.exp(-t * 5) * 0.7
        for k in range(26 if name == 'splash' else 10):
            st = int(r.uniform(0.05, d * 0.8) * SR)
            dd = int(0.04 * SR)
            if st + dd < len(x):
                tt = np.arange(dd) / SR
                fq = r.uniform(500, 1400) * (1 + tt * 30)
                x[st:st + dd] += np.sin(2 * np.pi * np.cumsum(fq) / SR) * np.exp(-tt * 70) * 0.25
        if name == 'splash':
            tb = _t(0.9)
            boom = np.sin(2 * np.pi * np.cumsum(60 + 60 * np.exp(-tb * 8)) / SR) * np.exp(-tb * 4)
            x[:len(boom)] += boom * 0.9
        return x * (1.0 if name == 'splash' else 0.6)
    if name == 'bubbles':
        d = 1.4
        x = np.zeros(int(d * SR))
        for k in range(18):
            st = int(r.uniform(0, d - 0.08) * SR)
            dd = int(r.uniform(0.03, 0.07) * SR)
            tt = np.arange(dd) / SR
            f0 = r.uniform(250, 700)
            fq = f0 * (1 + tt * 25)
            x[st:st + dd] += np.sin(2 * np.pi * np.cumsum(fq) / SR) * np.sin(np.pi * tt / tt[-1]) * 0.35
        return x
    if name == 'click':
        x = np.zeros(int(0.25 * SR))
        for st, fq, a in ((0, 3200, 1.0), (0.05, 2200, 0.7)):
            i = int(st * SR)
            tt = np.arange(int(0.02 * SR)) / SR
            x[i:i + len(tt)] += np.sin(2 * np.pi * fq * tt) * np.exp(-tt * 400) * a
            x[i:i + len(tt)] += _noise(0.02, seed)[:len(tt)] * np.exp(-tt * 500) * 0.6 * a
        return x
    if name == 'tick':
        x = np.zeros(int(4.2 * SR))
        for k in range(4):
            i = int(k * 1.0 * SR)
            tt = np.arange(int(0.03 * SR)) / SR
            x[i:i + len(tt)] += np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 300) * 0.7
        return x
    if name == 'beep':
        t = _t(0.35)
        return np.sin(2 * np.pi * 950 * t) * (t < 0.3) * 0.4
    if name == 'alarm':
        t = _t(1.6)
        return np.sign(np.sin(2 * np.pi * (700 + 200 * (np.sin(2 * np.pi * 2.5 * t) > 0)) * t)) * 0.12
    if name == 'motor':
        d = 1.6
        t = _t(d)
        x = np.sign(np.sin(2 * np.pi * (115 + 10 * t) * t)) * 0.5 + np.sin(2 * np.pi * 230 * t) * 0.3
        x = _lp_fast(x, 700) * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.08) * 0.22
        return x
    if name == 'pour':
        d = 2.6
        t = _t(d)
        n = _bp_fast(_noise(d, seed), 300, 4200)
        mod = 0.7 + 0.3 * np.sin(2 * np.pi * 7 * t) * np.sin(2 * np.pi * 1.3 * t)
        return n * mod * np.minimum(1, t / 0.15) * np.minimum(1, (d - t) / 0.6) * 1.1
    if name == 'skid':
        d = 1.2
        t = _t(d)
        f = 1300 + 120 * np.sin(2 * np.pi * 9 * t)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.35 + np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * 0.18
        x += _bp_fast(_noise(d, seed), 800, 4000) * 0.4
        return x * np.minimum(1, t / 0.04) * np.exp(-np.maximum(0, t - 0.7) * 6)
    if name in ('crash', 'glass'):
        d = 1.4
        t = _t(d)
        x = _noise(d, seed) * np.exp(-t * 6) * 0.9
        for fq in (387, 913, 1544, 2280, 3107):
            x += np.sin(2 * np.pi * fq * t + r.uniform(0, 6)) * np.exp(-t * r.uniform(3, 7)) * 0.25
        th = sfx('thud', seed)
        x[:len(th)] += th * 0.8
        return x
    if name == 'horn':
        d = 1.1
        t = _t(d)
        x = np.zeros_like(t)
        for fq in (220, 277):
            x += np.sign(np.sin(2 * np.pi * fq * t * (1 - 0.03 * t))) * 0.22
        return _lp_fast(x, 1800) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.1)
    if name == 'thunder':
        d = 3.2
        t = _t(d)
        return _lp_fast(_noise(d, seed), 220) * np.exp(-t * 1.2) * np.minimum(1, t / 0.08) * 3.0
    if name == 'pop':
        t = _t(0.12)
        return np.sin(2 * np.pi * np.cumsum(900 - 4000 * t) / SR) * np.exp(-t * 40) * 0.5
    if name == 'card':
        d = 0.4
        t = _t(d)
        x = _bp_fast(_noise(d, seed), 1200, 6000) * np.exp(-t * 14) * 0.6
        x += np.sin(2 * np.pi * 140 * t) * np.exp(-t * 25) * 0.6
        return x
    if name == 'riser':
        d = 3.0
        t = _t(d)
        f = 200 * (2 ** (t * 1.6))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.18 + _bp_fast(_noise(d, seed), 1500, 8000) * 0.35
        return x * (t / d) ** 2
    if name == 'heartbeat':
        x = np.zeros(int(2.4 * SR))
        for k in range(3):
            for off, a in ((0, 1), (0.22, 0.7)):
                i = int((k * 0.8 + off) * SR)
                tt = np.arange(int(0.18 * SR)) / SR
                x[i:i + len(tt)] += np.sin(2 * np.pi * 52 * tt) * np.exp(-tt * 22) * a
        return x
    if name == 'door':
        th, cl = sfx('thud', seed), sfx('click', seed)
        th[:len(cl)] += cl * 0.5
        return th
    if name == 'wind':
        d = 3
        t = _t(d)
        return _bp_fast(_noise(d, seed), 200, 1200) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.4 * t)) * 0.6
    raise SystemExit(f'unknown sfx "{name}"')


def rain_bed(d, seed=3):
    n = _noise(d, seed)
    x = _bp_fast(n, 600, 7000) * 0.5
    r = np.random.default_rng(seed)
    for k in range(int(d * 18)):
        i = int(r.uniform(0, d - 0.02) * SR)
        tt = np.arange(int(0.01 * SR)) / SR
        x[i:i + len(tt)] += np.sin(2 * np.pi * r.uniform(2000, 5000) * tt) * np.exp(-tt * 600) * 0.25
    return x


NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}


def music(d, bpm=96, key='D', seed=7, intensity=None):
    """Tense underscore. intensity(t) -> 0..1 shapes the layers."""
    n = int(d * SR)
    t = np.arange(n) / SR
    root = 440 * 2 ** ((NOTE[key] - 9) / 12) / 8  # ~ D2
    I = intensity(t) if intensity else np.ones(n)
    out = np.zeros(n)
    # drone: root + fifth, a few harmonics, slow swell
    dr = np.zeros(n)
    for h, a in ((1, 1.0), (2, 0.5), (3, 0.3), (4, 0.18), (1.5, 0.45), (3.0 * 1.003, 0.15)):
        dr += np.sin(2 * np.pi * root * h * t + h) * a
    dr *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t) ** 2
    out += dr * 0.16 * (0.5 + 0.5 * I)
    # pulse on every beat (low thump), louder with intensity
    beat = 60 / bpm
    for k in range(int(d / beat)):
        i = int(k * beat * SR)
        L = int(0.3 * SR)
        if i + L >= n:
            break
        tt = np.arange(L) / SR
        th = np.sin(2 * np.pi * np.cumsum(48 + 50 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 12)
        out[i:i + L] += th * 0.55 * I[i]
    # ostinato: minor pluck on 8ths (root, minor 3rd, 5th, minor 6th)
    steps = [0, 3, 7, 3, 0, 3, 8, 7]
    eighth = beat / 2
    for k in range(int(d / eighth)):
        i = int(k * eighth * SR)
        L = int(0.32 * SR)
        if i + L >= n:
            break
        fq = root * 4 * 2 ** (steps[k % 8] / 12)
        tt = np.arange(L) / SR
        pl = (np.sin(2 * np.pi * fq * tt) + 0.35 * np.sin(2 * np.pi * fq * 2 * tt) + 0.12 * np.sin(2 * np.pi * fq * 3 * tt)) * np.exp(-tt * 11)
        out[i:i + L] += pl * 0.13 * np.clip(I[i] * 1.3 - 0.25, 0, 1)
    # high strings (detuned, slow), only when intense
    st = np.zeros(n)
    for fq in (root * 8 * 2 ** (7 / 12), root * 8 * 2 ** (8 / 12) * 1.002):
        st += np.sin(2 * np.pi * fq * t + np.sin(2 * np.pi * 5 * t) * 0.6)
    out += st * 0.03 * np.clip(I * 1.6 - 0.7, 0, 1)
    # tick hat on 16ths at high intensity
    six = beat / 4
    hat = _bp_fast(_noise(0.05, seed), 6000, 14000) * np.exp(-np.arange(int(0.05 * SR)) / SR * 90)
    for k in range(int(d / six)):
        i = int(k * six * SR)
        if i + len(hat) >= n:
            break
        out[i:i + len(hat)] += hat * 0.05 * np.clip(I[i] * 2 - 1.1, 0, 1) * (1.0 if k % 4 == 2 else 0.5)
    return out


def load_audio(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).astype(np.float64)


def build(tl, run_dir, out_wav):
    plan = tl['plan']
    total = tl['total']
    n = int(total * SR) + SR
    voice = load_audio(os.path.join(run_dir, 'voice.mp3'))
    # insert the pauses
    if tl.get('shifts'):
        parts, last = [], 0
        for cut, gap in tl['shifts']:
            c = int(cut * SR)
            parts += [voice[last:c], np.zeros(int(gap * SR))]
            last = c
        parts.append(voice[last:])
        voice = np.concatenate(parts)
    v = np.zeros(n)
    v[:min(n, len(voice))] = voice[:n]
    # music with an intensity curve: full in the hook, lower in the set-up, builds through the rules,
    # drops out on "There was just one problem." and stings on the end card
    mp = plan.get('music', {})
    drops = [e['t'] for e in tl['sfx'] if e['name'] == 'drop']
    beats = tl['beats']
    keys = [(0, 1.0), (beats[min(3, len(beats) - 1)]['_s'], 0.55)]
    for b in beats:
        if b.get('card'):
            keys.append((b['_s'], min(1.0, 0.6 + 0.13 * (b['card'].get('n') or 1))))
    for dt in drops:
        keys += [(dt - 0.05, 0.9), (dt + 0.1, 0.08), (dt + 1.6, 0.5), (tl['t_end_card'] - 0.2, 1.0)]
    keys.append((tl['t_end_card'] + 0.05, 0.0))
    keys.sort()
    kt, kv = np.array([k[0] for k in keys]), np.array([k[1] for k in keys])

    def intensity(t):
        return np.interp(t, kt, kv)
    m = music(total + 1, mp.get('bpm', 96), mp.get('key', 'D'), mp.get('seed', 7), intensity) if not mp.get('file') else load_audio(mp['file'])
    mm = np.zeros(n)
    mm[:min(n, len(m))] = m[:n]
    # duck under the voice
    env = np.sqrt(np.maximum(0, _lp_fast(v ** 2, 8)))
    env = np.clip(env / (np.percentile(env, 95) + 1e-9), 0, 1)
    duck = 1 - 0.45 * env
    mm *= duck * mp.get('gain', 0.3)
    fx = np.zeros(n)
    for e in tl['sfx']:
        x = sfx(e['name'], int(e['t'] * 100))
        if e['name'] == 'end':
            x = x * 1.1
        i = int(max(0, e['t']) * SR)
        j = min(n, i + len(x))
        fx[i:j] += x[:j - i] * e.get('gain', 1.0) * 0.36
    for a in plan.get('ambience', []):
        i, j = int(a.get('from', 0) * SR), int(min(total, a.get('to', total)) * SR)
        if j > i:
            bed = rain_bed((j - i) / SR + 0.1) if a['name'] == 'rain' else sfx(a['name'])
            bed = np.resize(bed, j - i)
            ramp = np.minimum(1, np.minimum(np.arange(j - i), np.arange(j - i)[::-1]) / (0.8 * SR))
            fx[i:j] += bed * ramp * a.get('gain', 0.2)
    mix = np.nan_to_num(v * 1.0 + mm + fx)
    # end at the end card + let the sting ring
    mix = mix[:int(total * SR)]
    fade = int(0.4 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    # loudness: voice at about -16 dBFS RMS, peaks soft-limited (phones play it loud and clean)
    vr = np.sqrt(np.mean(v[np.abs(v) > 1e-4] ** 2)) if np.any(np.abs(v) > 1e-4) else 0.05
    mix *= 10 ** (-16 / 20) / max(vr, 1e-6)
    mix = 0.97 * np.tanh(mix / 0.97)
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(out_wav, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return out_wav
