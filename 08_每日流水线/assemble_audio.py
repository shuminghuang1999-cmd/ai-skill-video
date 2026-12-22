# -*- coding: utf-8 -*-
"""把逐句克隆配音拼成整条口播，并按真实音频时长生成画面时间线 timeline.js 与 SRT。

用法（系统 python 即可，仅用标准库 + ffmpeg/ffprobe）：
  python assemble_audio.py
"""
import json, re, subprocess, wave, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # ai-skill-video/
SCRIPT = ROOT / "02_脚本" / "script.json"
LINES_DIR = ROOT / "03_配音" / "lines"
TRIM_DIR = ROOT / "03_配音" / "lines_trim"
OUT_DIR = ROOT / "03_配音"
STAGE_DIR = ROOT / "04_画面"

START_LEAD = 0.45      # 片头留白
GAP = 0.34             # 句间停顿
END_TAIL = 1.10        # 片尾停留
FPS = 30


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if r.returncode != 0:
        raise RuntimeError(f"cmd failed: {' '.join(cmd)}\n{r.stderr[-800:]}")
    return r


def ffprobe_dur(p: Path) -> float:
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)])
    return float(r.stdout.strip())


def trim_silence(src: Path, dst: Path):
    """裁掉首尾静音 / TTS 低噪底：按 50ms 窗相对峰值 9% 判定语音起止，前后各留 120ms 余量。"""
    import array, math
    dst.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(src), "rb") as w:
        sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    a = array.array("h"); a.frombytes(raw)
    total = len(a)
    win = max(1, int(sr * 0.05)) * ch
    rms = []
    for k in range(0, total, win):
        seg = a[k:k + win]
        if not seg:
            break
        rms.append((k, math.sqrt(sum(v * v for v in seg) / len(seg))))
    peak = max((r for _, r in rms), default=0)
    if not rms or peak <= 0:
        start, end = 0, total
    else:
        thr = peak * 0.09
        on = [k for k, r in rms if r > thr]
        pad = int(sr * 0.12) * ch
        if on:
            start = max(0, on[0] - pad)
            end = min(total, on[-1] + win + pad)
        else:
            start, end = 0, total
    with wave.open(str(dst), "wb") as o:
        o.setnchannels(ch); o.setsampwidth(sw); o.setframerate(sr); o.writeframes(a[start:end].tobytes())


def beat_weights(beats):
    ws = []
    for b in beats:
        plain = re.sub(r"[^\w\u4e00-\u9fff]", "", b["text"])
        ws.append(max(1, len(plain)))
    return ws


def main():
    script = json.loads(SCRIPT.read_text(encoding="utf-8"))
    lines = script["lines"]

    # 1) trim + duration
    durs, trim_files = {}, []
    for l in lines:
        src = LINES_DIR / f"{l['id']}.wav"
        dst = TRIM_DIR / f"{l['id']}.wav"
        trim_silence(src, dst)
        durs[l["id"]] = ffprobe_dur(dst)
        trim_files.append((l["id"], dst))

    # 2) timeline
    t = START_LEAD
    out_lines, beats_flat = [], []
    for l in lines:
        d = durs[l["id"]]
        st, en = t, t + d
        ws = beat_weights(l["beats"]); tot = sum(ws); acc = 0
        beats = []
        for b, w in zip(l["beats"], ws):
            bs = round(st + d * acc / tot, 3)
            acc += w
            be = round(st + d * acc / tot, 3)
            beats.append({"start": bs, "end": be, "text": b["text"], "hl": b.get("hl", [])})
            beats_flat.append({"start": bs, "end": be, "text": b["text"]})
        out_lines.append({"id": l["id"], "scene": l["scene"], "start": round(st, 3), "end": round(en, 3), "beats": beats})
        t = en + GAP
    duration = round(t - GAP + END_TAIL, 3)
    tl = {"fps": FPS, "duration": duration, "lines": out_lines}
    (STAGE_DIR / "timeline.js").write_text("window.TL=" + json.dumps(tl, ensure_ascii=False) + ";\n", encoding="utf-8")
    (OUT_DIR / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")

    # 3) concat narration with gaps (24k mono 16-bit)
    with wave.open(str(trim_files[0][1]), "rb") as w0:
        sr, sw, ch = w0.getframerate(), w0.getsampwidth(), w0.getnchannels()
    assert ch == 1 and sw == 2, (ch, sw)
    buf = bytearray(b"\x00\x00" * int(sr * START_LEAD))
    for i, (lid, f) in enumerate(trim_files):
        with wave.open(str(f), "rb") as w:
            assert w.getframerate() == sr
            buf += w.readframes(w.getnframes())
        if i < len(trim_files) - 1:
            buf += b"\x00\x00" * int(sr * GAP)
    buf += b"\x00\x00" * int(sr * END_TAIL)
    raw = OUT_DIR / "narration_raw_24k.wav"
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(buf))
    # 响度归一 + 48k 立体声（-15 LUFS / -1.5 dBTP，适合短视频人声）
    run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af",
         "loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000", "-ac", "2", "-c:a", "pcm_s16le", str(OUT_DIR / "narration.wav")])

    # 4) SRT
    def ts(x):
        h = int(x // 3600); m = int((x % 3600) // 60); s = int(x % 60); ms = int(round((x - int(x)) * 1000))
        if ms == 1000: s += 1; ms = 0
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    srt = []
    for i, b in enumerate(beats_flat, 1):
        srt.append(f"{i}\n{ts(b['start'])} --> {ts(b['end'])}\n{b['text'].replace('|', '')}\n")
    (OUT_DIR / "字幕.srt").write_text("\n".join(srt), encoding="utf-8")

    print(json.dumps({"duration": duration, "lines": {k: round(v, 2) for k, v in durs.items()},
                      "narration_wav": str(OUT_DIR / "narration.wav")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
