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
  python 08_每日流水线/build_all.py [--date 2026-12-22] [--skip-tts] [--skip-cover] [--cover-backend codex|pillow]
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def skill_stamp():
    """当日所用 skill 版本（SKILL.md metadata.version + skill 仓库 HEAD commit）。"""
    parts = []
    for p in (Path.home() / ".workbuddy" / "skills" / "ai-skill-video" / "SKILL.md",
              ROOT.parent / "ai-skill-video-skill" / "SKILL.md",
              ROOT / "SKILL.md"):
        if p.exists():
            m = re.search(r'version:\s*"?([0-9A-Za-z.\-]+)"?', p.read_text(encoding="utf-8", errors="ignore"))
            if m:
                parts.append("v" + m.group(1))
                break
    repo = ROOT.parent / "ai-skill-video-skill"
    if (repo / ".git").exists():
        try:
            h = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
                               capture_output=True, text=True, timeout=10).stdout.strip()
            if h:
                parts.append("@" + h)
        except Exception:
            pass
    return " ".join(parts) or "未知"

PIPE = ROOT / "08_每日流水线"


def _local_py():
    """可选：本机 TTS 解释器路径写进 08_每日流水线/.python_path（一行路径，已 gitignore，不入库）。"""
    p = PIPE / ".python_path"
    try:
        s = p.read_text(encoding="utf-8").strip().splitlines()[0].strip().strip('"')
        return s if s and Path(s).exists() else ""
    except Exception:
        return ""


# 解释器优先级：环境变量 MINO_PY / VOICE_PYTHON → 本机 08_每日流水线/.python_path → 当前解释器
PY = os.environ.get("MINO_PY") or os.environ.get("VOICE_PYTHON") or _local_py() or sys.executable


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
    ap.add_argument("--cover-backend", choices=["codex", "pillow"], default="codex", help="封面默认交 Codex；pillow 为降级备用")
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
    content = json.loads(content_p.read_text(encoding="utf-8-sig"))
    json.loads(cover_p.read_text(encoding="utf-8-sig"))
    # 色系 / 动效：未指定则按日期自动轮换（只化色系与动效，不改场景逻辑）
    try:
        ordinal = datetime.date.fromisoformat(date).toordinal()
    except Exception:
        ordinal = datetime.date.today().toordinal()
    themes = ["purple", "ocean", "emerald", "sunset", "rose", "ice"]
    motions = ["default", "pulse", "glide", "kinetic"]
    changed = False
    if not content.get("theme"):
        content["theme"] = themes[ordinal % len(themes)]; changed = True
    if not content.get("motion"):
        content["motion"] = motions[ordinal % len(motions)]; changed = True
    if changed:
        content_p.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[build] theme={content.get('theme')} motion={content.get('motion')} date={date}")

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

    # 8) 封面：默认交给 Codex；失败才降级 make_cover_ref.py（Pillow）
    cover = ROOT / "06_封面" / "封面_同款霓虹_1080x1440.png"
    cover_backend = "沿用已有封面（未重出）"
    if not a.skip_cover:
        cdata = json.loads(cover_p.read_text(encoding="utf-8-sig"))
        used_codex = False
        if a.cover_backend == "codex":
            try:
                run("生成封面（Codex）", [PY, str(PIPE / "make_cover_codex.py"), "--date", date, "--cover", str(cover_p), "--out", str(cover)], log, timeout=1500)
                used_codex = True
                cover_backend = "codex"
            except Exception as e:
                log.write(f"\n[cover] Codex 封面失败，降级 make_cover_ref.py：{str(e)[:400]}\n")
                log.flush()
                print("[build] warn: Codex 封面失败，降级 Pillow 备用方案", flush=True)
        if not used_codex:
            cmd = [PY, str(ROOT / "06_封面" / "make_cover_ref.py"), "--cover", str(cover_p), "--out", str(cover)]
            if cdata.get("base"):
                bp = Path(cdata["base"])
                bp = bp if bp.is_absolute() else (ROOT / "06_封面" / bp)
                if bp.exists():
                    cmd += ["--base", str(bp)]
                else:
                    print(f"[build] warn: cover.json base 不存在，改用默认底图：{bp}")
            run("生成封面（Pillow 备用）", cmd, log)
            cover_backend = "pillow-fallback"

    # 9) 归档
    arch = [mp4, mp4_voice, cover, ROOT / "07_发布文案" / "发布文案.md", script_p, content_p, cover_p,
            ROOT / "03_配音" / "timeline.json", ROOT / "03_配音" / "字幕.srt",
            ROOT / "06_封面" / f"codex_cover_prompt_{date}.txt", ROOT / "06_封面" / f"封面_{date}_1080x1440.png"]
    for f in arch:
        if f.exists():
            shutil.copy2(f, out_dir / f.name)
    # 画中画素材一并入库（pips 数组多段；旧单个 pip 兼容）
    pip_list = []
    if isinstance(content, dict):
        if isinstance(content.get("pips"), list):
            pip_list += [x for x in content["pips"] if isinstance(x, dict) and x.get("src")]
        if isinstance(content.get("pip"), dict) and content["pip"].get("src"):
            pip_list.append(content["pip"])
    for pp in pip_list:
        psrc = ROOT / "04_画面" / pp["src"]
        if psrc.exists():
            pdst = out_dir / "pips"
            pdst.mkdir(parents=True, exist_ok=True)
            if psrc.resolve() != (pdst / psrc.name).resolve():
                shutil.copy2(psrc, pdst / psrc.name)
    tl = json.loads((ROOT / "03_配音" / "timeline.json").read_text(encoding="utf-8"))
    pip_desc = "无"
    if pip_list:
        pip_desc = "；".join(f"{pp.get('label') or '演示画面'}（{pp.get('scene')} beat {pp.get('beat', 0)}，{pp.get('src')}）" for pp in pip_list)
    rep = [f"# 每日产出 · {date}", "", f"- 标题：{script.get('title', '')}", f"- 时长：{tl['duration']}s（{tl['fps']}fps，1080×1920）",
           f"- skill 版本：{skill_stamp()}",
           f"- 成片（含配乐）：{mp4.name}", f"- 成片（纯人声）：{mp4_voice.name}", f"- 封面：{cover.name}（{cover_backend}）",
           f"- 色系 / 动效：{content.get('theme')} / {content.get('motion')}",
           f"- 画中画：{pip_desc}",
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
