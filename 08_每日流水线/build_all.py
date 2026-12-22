# -*- coding: utf-8 -*-
"""一键产出每日同款视频：口播脚本 + 画面文案 + 封面文案 -> 配音 -> 时间线 -> BGM -> 成片 -> 封面 -> 归档。

输入（都在 ai-skill-video/ 下：
  02_脚本/script.json     口播脚本（id/scene/tts/beats）
  04_画面/content.json    画面上的静态与动态文案
  06_封面/cover.json      封面文字（small/big/pill）
  06_封面/素材/封面底图_霓虹紫.png  封面插画底图（可复用的无文字底图）
输出：
  05_成片/每日成片_<date>.mp4            带配乐成片
  05_成片/每日成片_<date>_纯人声.mp4     无配乐成片（自己加音乐用）
  06_封面/封面_同款霓虹_1080x1440.png    封面
  每日产出/<date>/                       全部成品与素材脚本归档

用法：
  python 08_每日流水线/build_all.py [--date 2026-12-22] [--skip-tts] [--skip-cover]
"""
import argparse, datetime, json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = os.environ.get("MINO_PY") or os.environ.get("VOICE_PYTHON") or sys.executable
PIPE = ROOT / "08_每日流水线"


def run(step, cmd, log, cwd=ROOT, timeout=3600):
    log.write(f"\n=== [{time.strftime('%H:%M:%S')}] {step} ===\n$ {' '.join(str(c) for c in cmd)}\n")
    log.flush()
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=timeout)
    log.write((p.stdout or "")[-3000:] + (("\n[stderr]\n" + p.stderr[-3000:]) if p.stderr else "") + f"\n[exit {p.returncode}] {step} {time.time() - t0:.1f}s\n")
    log.flush()
    if p.returncode != 0:
        raise RuntimeError(f"{step} 失败（exit {p.returncode}）：{(p.stderr or p.stdout)[-500:]}")
    print(f"[build] ok  {step}  {time.time() - t0:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--skip-tts", action="store_true", help="跳过配音（复用 03_配音/lines 里已有 wav，仅调了文案时用）")
    ap.add_argument("--skip-cover", action="store_true")
    a = ap.parse_args()
    date = a.date

    script_p = ROOT / "02_脚本" / "script.json"
    content_p = ROOT / "04_画面" / "content.json"
    cover_p = ROOT / "06_封面" / "cover.json"
    for p in (script_p, content_p, cover_p):
        if not p.exists():
            raise SystemExit(f"缺少输入文件：{p}")
    script = json.loads(script_p.read_text(encoding="utf-8-sig"))
    lines = script["lines"]
    for l in lines:
        for k in ("id", "scene", "tts", "beats"):
            if k not in l:
                raise SystemExit(f"script.json 行 {l.get('id')} 缺少字段 {k}")
    json.loads(content_p.read_text(encoding="utf-8-sig"))
    json.loads(cover_p.read_text(encoding="utf-8-sig"))

    out_dir = ROOT / "每日产出" / date
    out_dir.mkdir(parents=True, exist_ok=True)
    log = open(out_dir / "build.log", "w", encoding="utf-8")
    log.write(f"build date={date} script_title={script.get('title', '')}\n")

    # 1) 口播 TTS 输入
    (ROOT / "03_配音").mkdir(exist_ok=True)
    tts_in = [{"id": l["id"], "text": l["tts"]} for l in lines]
    (ROOT / "03_配音" / "tts_input.json").write_text(json.dumps(tts_in, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[build] lines={len(lines)} title={script.get('title', '')}")

    # 2) 克隆音色配音（CPU，约 5 句 8~10 分钟）
    if not a.skip_tts:
        run("TTS 克隆配音", [PY, str(PIPE / "tts_clone.py"), "--input", str(ROOT / "03_配音" / "tts_input.json"),
                           "--out-dir", str(ROOT / "03_配音" / "lines"), "--batch-size", "2"], log)
    else:
        print("[build] skip TTS")

    # 3) 时间线 + 口播拼接
    run("时间线与口播拼接", [PY, str(PIPE / "assemble_audio.py")], log)

    # 4) BGM（124 BPM 鼓点电子）
    run("合成 BGM", [PY, str(PIPE / "make_bgm.py")], log)

    # 5) 画面文案 -> content.js
    run("写入画面文案 content.js", [PY, str(PIPE / "write_content_js.py")], log)

    # 6) 逐帧渲染 + 合成
    mp4 = ROOT / "05_成片" / f"每日成片_{date}.mp4"
    run("渲染成片（含配乐）", ["node", str(PIPE / "render_video.mjs"), "--out", str(mp4), "--bgm", str(ROOT / "03_配音" / "bgm.wav")], log, timeout=2400)

    # 7) 纯人声版（复用帧，秒出）
    mp4_voice = ROOT / "05_成片" / f"每日成片_{date}_纯人声.mp4"
    run("合成纯人声版", ["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-i", str(ROOT / "04_画面" / "frames" / "f_%05d.jpg"),
                      "-i", str(ROOT / "03_配音" / "narration.wav"), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "medium",
                      "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2", "-r", "30", "-g", "60", "-movflags", "+faststart",
                      "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4_voice)], log)

    # 8) 封面（cover.json 里写了 base 就用当日底图，否则用 make_cover_ref.py 默认底图）
    cover = ROOT / "06_封面" / "封面_同款霓虹_1080x1440.png"
    if not a.skip_cover:
        cdata = json.loads(cover_p.read_text(encoding="utf-8-sig"))
        cmd = [PY, str(ROOT / "06_封面" / "make_cover_ref.py"), "--cover", str(cover_p), "--out", str(cover)]
        if cdata.get("base"):
            bp = Path(cdata["base"])
            bp = bp if bp.is_absolute() else (ROOT / "06_封面" / bp)
            if bp.exists():
                cmd += ["--base", str(bp)]
            else:
                print(f"[build] warn: cover.json base 不存在，改用默认底图：{bp}")
        run("生成封面", cmd, log)

    # 9) 归档
    arch = [mp4, mp4_voice, cover, ROOT / "07_发布文案" / "发布文案.md", script_p, content_p, cover_p,
            ROOT / "03_配音" / "timeline.json", ROOT / "03_配音" / "字幕.srt"]
    for f in arch:
        if f.exists():
            shutil.copy2(f, out_dir / f.name)
    tl = json.loads((ROOT / "03_配音" / "timeline.json").read_text(encoding="utf-8"))
    rep = [f"# 每日产出 · {date}", "", f"- 标题：{script.get('title', '')}", f"- 时长：{tl['duration']}s（{tl['fps']}fps，1080×1920）",
           f"- 成片（含配乐）：{mp4.name}", f"- 成片（纯人声）：{mp4_voice.name}", f"- 封面：{cover.name}",
           f"- 发布文案：发布文案.md", "", "## 场次时间线"]
    for l in tl["lines"]:
        rep.append(f"- {l['scene']}  {l['start']:.2f}s → {l['end']:.2f}s")
    if script.get("ref"):
        rep += ["", f"参考视频：{script['ref']}"]
    (out_dir / "日报.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    log.close()
    print(json.dumps({"ok": True, "out_dir": str(out_dir), "mp4": str(mp4), "duration": tl["duration"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
