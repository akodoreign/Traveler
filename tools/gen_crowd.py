"""The sumai crowd (user 2026-12-23: "lets kill the music as well in these matches get the voice acting going as well as crowd
noise"). Real recorded people, many at once: the game's own voice lines overlap into a murmur nobody can follow, and shouts
recorded for this (scratch/voice/crowd/*.ogg, any number: yell_*, ooh_*, laugh_*, name_*) become the cheers. A little of the
hall round them, never clipped, beds fade in and out so that two laid over each other never have a seam.
    python tools/gen_crowd.py E:/TravelerStage/scratch/voice/out_final [E:/TravelerStage/scratch/voice/crowd]
  SE302 crowd_murmur 18 s · SE303 crowd_busy 18 s · SE304, SE305 cheers · SE306 roar · SE307 ooh · SE308 laugh · SE309 the name"""
import glob
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_music import find_ffmpeg, write_wav  # noqa: E402

SR = 44100
RES = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "resource"))
FF = find_ffmpeg()
rng = np.random.default_rng(1223)


def load(path):
    raw = subprocess.run([FF, "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, "f4").astype(float)
    loud = np.flatnonzero(np.abs(x) > .02)
    return x[loud[0]:loud[-1]] / (np.sqrt(np.mean(x[loud[0]:loud[-1]] ** 2)) + 1e-9) * .1 if len(loud) > 2000 else None


def pitch(x, f):
    return np.interp(np.arange(0, len(x) - 1, f), np.arange(len(x)), x)


def hall(st):
    """a few early walls and a soft tail"""
    n = int(1.1 * SR)
    out = []
    for c in range(2):
        ir = rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR / .22)
        ir = np.convolve(ir, np.ones(9) / 9, "same")
        ir /= np.sqrt((ir ** 2).sum())
        m = len(st[c]) + n
        size = 1 << int(np.ceil(np.log2(m)))
        out.append(st[c] * .72 + .6 * np.fft.irfft(np.fft.rfft(st[c], size) * np.fft.rfft(ir, size), size)[:len(st[c])])
    return np.array(out)


def crowd(pool, secs, count, when, spread=.06):
    out = np.zeros((2, int(secs * SR)))
    for i in range(count):
        x = pitch(pool[rng.integers(len(pool))], rng.uniform(1 - spread, 1 + spread) if i % 7 else rng.uniform(.88, 1.16))
        far = rng.uniform(.25, 1.)
        k = int(5 + 26 * (1 - far))                                           # (further off, duller)
        x = np.convolve(x, np.ones(k) / k, "same") * far
        at = int(when(i) * SR)
        if at < 0:
            x, at = x[-at:], 0
        x = x[:out.shape[1] - at]
        pan = rng.uniform(.12, .88)
        out[0, at:at + len(x)] += x * np.cos(pan * np.pi / 2)
        out[1, at:at + len(x)] += x * np.sin(pan * np.pi / 2)
    return out


def shape(x, fin, fout, peak=.86):
    n = x.shape[1]
    t = np.arange(n) / SR
    x = x * np.sin(np.clip(t / fin, 0, 1) * np.pi / 2) * np.sin(np.clip((n / SR - t) / fout, 0, 1) * np.pi / 2)
    x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * .14
    return np.tanh(x * 1.1) * min(1., peak / np.abs(np.tanh(x * 1.1)).max())


def save(sid, name, title, x, gain):
    wav = os.path.join(RES, "snd", name + ".wav")
    ogg = os.path.join(RES, "snd", name + ".ogg")
    pcm = (np.clip(x.T, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run([FF, "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libvorbis", "-q:a", "4", ogg], input=pcm, check=True)
    p = os.path.join(RES, "snd.json")
    s = open(p, encoding="utf8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    row = ['"%s":{' % sid, '\t"detune":0.0,', '\t"gain":%.2f,' % gain, '\t"info":{"ch":2,"format":"ogg","freq":%d,"length":%d},' % (SR, x.shape[1]), '\t"memcache":2,', '\t"muteg":0,',
           '\t"name":{"en":"%s","ja":"%s"},' % (title, title), '\t"src3d":"3D_OFF",', '\t"tags":1,', '\t"wav":"/resource/snd/%s.ogg"' % name, '},']
    block = nl.join("\t" + r for r in row) + nl
    s = re.sub(r'\t"%s":\{.*?\r?\n\t\},\r?\n' % sid, "", s, flags=re.S)
    last = re.search(r'\t"SE%d":\{.*?\r?\n\t\},\r?\n' % (int(sid[2:]) - 1), s, flags=re.S)
    s = s[:last.end()] + block + s[last.end():]
    json.loads(s)
    open(p, "w", encoding="utf8", newline="").write(s)
    print(sid, name, "%.1f s" % (x.shape[1] / SR), os.path.getsize(ogg) // 1024, "KB")


def main():
    files = sorted(glob.glob(os.path.join(sys.argv[1], "*.ogg")))
    talk = [x for x in (load(files[i]) for i in rng.choice(len(files), 170, replace=False)) if x is not None and len(x) > SR]
    more = sys.argv[2] if len(sys.argv) > 2 else None
    get = lambda k: [x for x in (load(f) for f in sorted(glob.glob(os.path.join(more, k + "_*.*")))) if x is not None] if more else []
    yell, ooh, laugh, name = get("yell"), get("ooh"), get("laugh"), get("name")
    save("SE302", "crowd_murmur", "Crowd murmur", shape(hall(crowd(talk, 18, 95, lambda i: rng.uniform(-3, 17))), 2.5, 2.5), .55)
    if not yell:
        print("no shouts yet: only the murmur")
        return
    busy = crowd(talk, 18, 90, lambda i: rng.uniform(-3, 17)) + 1.25 * crowd(yell + name, 18, 150, lambda i: rng.uniform(-1, 17.4))
    save("SE303", "crowd_busy", "Crowd excited", shape(hall(busy), 2.5, 2.5), .65)
    burst = lambda pool, n, secs, tight: shape(hall(crowd(pool, secs, n, lambda i: .05 + rng.exponential(tight) % (secs - .8), .10)), .05, secs * .55)
    save("SE304", "crowd_cheer1", "Crowd cheer", burst(yell, 80, 3.2, .35), .8)
    save("SE305", "crowd_cheer2", "Crowd cheer 2", burst(yell, 80, 3.4, .4), .8)
    save("SE306", "crowd_roar", "Crowd roar", burst(yell + ooh, 260, 6.5, 1.3), .95)
    save("SE307", "crowd_ooh", "Crowd ooh", burst(ooh, 70, 2.8, .16), .8)
    save("SE308", "crowd_laugh", "Crowd laugh", burst(laugh, 60, 3.2, .4), .75)
    beat = lambda i: .1 + (i % 4) * 1.15 + rng.normal(0, .035)               # everybody on the beat
    save("SE309", "crowd_name", "Crowd chant", shape(hall(crowd(name, 5.6, 150, beat, .10)), .05, .9), .85)


if __name__ == "__main__":
    main()
