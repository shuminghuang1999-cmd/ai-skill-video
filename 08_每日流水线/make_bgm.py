# -*- coding: utf-8 -*-
"""合成一条有推进感的科技电子风口播 BGM（纯 numpy 合成，无版权素材，全部原创）。
风格对标 AI 技能口播爆款的常见配乐：124 BPM、C 小调、四四拍底鼓 + 拍手 + 反拍镲、
侧链贝斯与合成器拨弦琶音、场景切换处有上升噪音与重音。

用法：python make_bgm.py -> 03_配音/bgm.wav（48k 立体声，时长取 03_配音/timeline.json）
"""
import json, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TL = json.loads((ROOT / "03_配音" / "timeline.json").read_text(encoding="utf-8"))
DUR = float(TL["duration"])
SR = 48000
N = int(DUR * SR)
rng = np.random.default_rng(20261221)

BPM = 124.0
BEAT = 60.0 / BPM
BAR = 4 * BEAT
SIX = BEAT / 4

def midi(m): return 440.0 * 2 ** ((m - 69) / 12)

# 每小节一个和弦：Cm - Ab - Eb - Bb
PROG = [
    (36, [60, 63, 67, 72]),   # Cm
    (32, [56, 60, 63, 68]),   # Ab
    (39, [63, 67, 70, 75]),   # Eb
    (34, [58, 62, 65, 70]),   # Bb
]

L = np.zeros(N); R = np.zeros(N)

def add(sig, at, pan=0.5, gain=1.0):
    a = int(round(at * SR))
    if a >= N or a < 0: return
    b = min(N, a + len(sig))
    s = sig[: b - a] * gain
    L[a:b] += s * (1 - pan)
    R[a:b] += s * pan

# ---------- 场景边界（来自真实配音时间线） ----------
scene_starts = [l["start"] for l in TL["lines"]]
SCENE_NAMES = [l["scene"] for l in TL["lines"]]
CTA_START = next((l["start"] for l in TL["lines"] if l["scene"] == "cta"), DUR - 6)
HOOK_START = TL["lines"][0]["start"]

# ---------- 鼓：四拍底鼓 ----------
def kick(vel=1.0):
    tt = np.arange(int(0.30 * SR)) / SR
    f = 46 + 120 * np.exp(-tt * 34)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-tt * 11)
    click = rng.normal(0, 1, len(tt)) * np.exp(-tt * 380) * 0.22
    return np.tanh((body + click) * 1.7) * vel

def clap():
    tt = np.arange(int(0.20 * SR)) / SR
    n = rng.normal(0, 1, len(tt))
    # 三次短促拍击 + 尾巴
    env = np.exp(-tt * 95) + 0.6 * np.exp(-((tt - 0.024) ** 2) / 2e-5) + 0.45 * np.exp(-((tt - 0.052) ** 2) / 2.5e-5)
    body = np.sin(2 * np.pi * 185 * tt) * np.exp(-tt * 46) * 0.45
    return (n * env * 0.55 + body) * 0.75

def hat(open_=False):
    d = 0.085 if open_ else 0.035
    tt = np.arange(int(d * 2.2 * SR)) / SR
    n = rng.normal(0, 1, len(tt))
    hp = np.diff(n, prepend=0)            # 一阶高通，变“嘶”
    hp = np.diff(hp, prepend=0)
    return hp * np.exp(-tt * (38 if open_ else 95)) * 0.5

KICKS = []   # (time) 供侧链用
beat_t = 0.0
while beat_t < DUR - 0.15:
    bi = int(round(beat_t / BEAT))
    in_cta = beat_t >= CTA_START - 0.05
    vel = 1.0 if bi % 4 == 0 else 0.86
    add(kick(vel), beat_t, pan=0.5, gain=0.95)
    KICKS.append(beat_t)
    # 拍手：2、4 拍
    if bi % 4 in (1, 3):
        add(clap(), beat_t, pan=0.5, gain=0.62)
    # 反拍镲
    add(hat(open_=(bi % 8 == 7)), beat_t + BEAT / 2, pan=0.62, gain=0.55 if not in_cta else 0.4)
    # 十六分弱镲
    for k in (1, 3):
        add(hat(False), beat_t + k * SIX, pan=0.38, gain=0.2)
    beat_t += BEAT

# ---------- 侧链包络（被底鼓压一下的泵感） ----------
duck = np.ones(N)
for kt in KICKS:
    a = int(kt * SR); ln = int(min(0.30, DUR - kt) * SR)
    if ln <= 0: continue
    tt = np.arange(ln) / SR
    duck[a:a + ln] = np.minimum(duck[a:a + ln], 1 - 0.62 * np.exp(-tt * 15))
duck = np.clip(duck, 0, 1)

# ---------- 贝斯：八分音符律动（受侧链） ----------
bass_env = np.zeros(N)
def env8(pos):  # 每个八分音符的包络
    tt = np.arange(int(0.26 * SR)) / SR
    return np.exp(-tt * 9.5) * np.minimum(tt / 0.006, 1.0)
bL = np.zeros(N); bR = np.zeros(N)
steps = [1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1, 1]   # 16 分网格上的根音击打
e8 = np.arange(N) / SR
bar_i = 0
while bar_i * BAR < DUR:
    root, chord = PROG[bar_i % 4]
    a0 = bar_i * BAR
    for s in range(16):
        if not steps[s]: continue
        at = a0 + s * SIX
        if at >= DUR - 0.05: break
        ln = min(N - int(at * SR), int(0.26 * SR))
        tt = np.arange(ln) / SR
        f = midi(root + (12 if (s in (6, 14)) else 0))
        sig = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 14)
               + 0.12 * np.sin(2 * np.pi * 3 * f * tt) * np.exp(-tt * 22))
        env = np.exp(-tt * 9.5) * np.minimum(tt / 0.006, 1.0)
        bL[int(at * SR):int(at * SR) + ln] += sig[:ln] * env * 0.5
        bR[int(at * SR):int(at * SR) + ln] += sig[:ln] * env * 0.5
    bar_i += 1
L += bL * duck * 0.50; R += bR * duck * 0.50

# ---------- 合成器拨弦琶音（16 分，带乒乓延迟） ----------
plL = np.zeros(N); plR = np.zeros(N)
def pluck(m, dur=0.24, bright=0.66, vel=1.0):
    tt = np.arange(int(dur * SR)) / SR
    f = midi(m)
    sig = np.zeros(len(tt))
    # 类锯齿：叠 6 个谐波，高次快速衰减
    for h in range(1, 7):
        sig += np.sin(2 * np.pi * f * h * tt + h * 0.3) * np.exp(-tt * (7 + h * 5)) / h ** (1.15 - bright * 0.3)
    return sig * np.minimum(tt / 0.004, 1.0) * vel

PAT = [0, 2, 1, 2, 3, 2, 1, 2, 0, 2, 1, 2, 3, 2, 1, 3]   # chord 音下标
bar_i = 0
while bar_i * BAR < DUR - 0.05:
    root, chord = PROG[bar_i % 4]
    a0 = bar_i * BAR
    for s in range(16):
        at = a0 + s * SIX
        if at >= DUR - 0.08: break
        note = chord[PAT[s]] + (12 if (s % 8) in (3, 7) else 0)
        in_cta = at >= CTA_START - 0.05
        vel = 0.55 if s % 4 else 0.82
        if in_cta: vel *= 0.8
        sig = pluck(note, vel=vel)
        pan = 0.30 if s % 2 == 0 else 0.70
        a = int(at * SR); ln = min(N - a, len(sig))
        plL[a:a + ln] += sig[:ln] * (1 - pan)
        plR[a:a + ln] += sig[:ln] * pan
    bar_i += 1
# 乒乓延迟（附点八分）
dl = int(0.75 * BEAT * SR)
dL = np.zeros(N); dR = np.zeros(N)
dL[dl:] += plR[:-dl] * 0.30
dR[dl:] += plL[:-dl] * 0.30
plL += dL; plR += dR
plL *= 0.34 * (0.55 + 0.45 * duck); plR *= 0.34 * (0.55 + 0.45 * duck)
L += plL; R += plR

# ---------- 底垫：三角波和弦，缓慢起伏（受侧链） ----------
padL = np.zeros(N); padR = np.zeros(N)
bar_i = 0
while bar_i * BAR < DUR:
    root, chord = PROG[bar_i % 4]
    a = int(bar_i * BAR * SR); b = min(N, int((bar_i + 1.15) * BAR * SR))
    if a >= N: break
    tt = np.arange(b - a) / SR
    env = np.minimum(tt / 0.25, 1.0) * np.minimum((tt[-1] - tt) / 0.35, 1.0).clip(0, 1)
    for k, m in enumerate(chord):
        f = midi(m - 12) * (1 + (k - 1.5) * 0.0022)
        ph = 2 * np.pi * f * tt
        sig = np.sin(ph) + 0.22 * np.sin(3 * ph) + 0.1 * np.sin(5 * ph)
        pan = 0.2 + 0.2 * k
        padL[a:b] += sig * env * 0.09 * (1 - pan)
        padR[a:b] += sig * env * 0.09 * pan
    bar_i += 1
L += padL * (0.5 + 0.5 * duck); R += padR * (0.5 + 0.5 * duck)

# ---------- 上升噪音（场景切换前 0.9s）+ 落点镲 ----------
def riser(dur=0.9):
    n = int(dur * SR); tt = np.arange(n) / SR
    nz = rng.normal(0, 1, n)
    # 逐渐变亮：低频平滑量随进程减少
    sm = np.convolve(nz, np.ones(24) / 24, mode="same")
    bright = tt / dur
    sig = (sm * (1 - bright) + nz * bright) * (bright ** 2.2)
    return sig * 0.5

def crash():
    tt = np.arange(int(1.1 * SR)) / SR
    nz = rng.normal(0, 1, len(tt))
    hp = np.diff(nz, prepend=0); hp = np.diff(hp, prepend=0)
    return hp * np.exp(-tt * 7.5) * 0.42

def boom():
    tt = np.arange(int(0.8 * SR)) / SR
    f = 42 + 70 * np.exp(-tt * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.tanh(np.sin(ph) * np.exp(-tt * 6.5) * 1.8) * 0.6 + rng.normal(0, 1, len(tt)) * np.exp(-tt * 30) * 0.12

for i, st in enumerate(scene_starts):
    if i == 0:
        add(boom(), max(0.0, st - 0.15), pan=0.5, gain=0.55)
        add(crash(), st, pan=0.5, gain=0.42)
        continue
    r0 = max(0.0, st - 1.05)
    # 只在 CTA 前收敛一点，其余都用上升
    add(riser(1.0), r0, pan=0.5, gain=0.42 if SCENE_NAMES[i] != "cta" else 0.3)
    add(crash(), st, pan=0.5, gain=0.34)
    add(boom(), st, pan=0.5, gain=0.36)

# 收尾重音
add(boom(), max(0.0, DUR - 1.45), pan=0.5, gain=0.5)
add(crash(), max(0.0, DUR - 1.45), pan=0.5, gain=0.32)

# ---------- 总线：轻饱和 + 淡入淡出 + 归一 ----------
mix = np.stack([L, R], axis=1)
mix = np.tanh(mix * 1.12) / 1.12
tt = np.arange(N) / SR
fade = np.minimum(tt / 0.04, 1.0) * np.minimum((DUR - tt) / 0.9, 1.0).clip(0, 1)
mix *= fade[:, None]
peak = float(np.abs(mix).max())
mix = mix / peak * 0.72
rms = float(np.sqrt((mix ** 2).mean()))
pcm = (mix * 32767).astype(np.int16)
out = ROOT / "03_配音" / "bgm.wav"
with wave.open(str(out), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("bgm written", out, "dur", round(DUR, 2), "bpm", BPM, "peak", round(peak, 3), "out_rms_dB", round(20 * np.log10(rms + 1e-9), 1))
