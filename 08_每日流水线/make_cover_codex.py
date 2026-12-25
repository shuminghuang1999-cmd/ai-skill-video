# -*- coding: utf-8 -*-
"""用本机 Codex CLI 生成当日封面（1080×1440，3:4 成品 PNG）。

封面交给 Codex 设计/出图：人物用本人照片，风格对齐参考封面（紫色霓虹 3D 插画 + 底部大字 + 胶囊副标），
画面结构与道具按当期主题变化；不再用固定字体描边的 Pillow 方案作为默认（make_cover_ref.py 仅作降级备用）。

用法：
  python make_cover_codex.py [--date 2026-12-22] [--cover 06_封面/cover.json]
                             [--out 06_封面/封面_同款霓虹_1080x1440.png] [--timeout 900]

依赖：Codex CLI（Codex 桌面版自带 resources/codex.exe；或 PATH 里的 codex），环境变量 CODEX_BIN 可覆盖。
"""
import argparse, datetime, json, os, shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
COVER_DIR = ROOT / "06_封面"
ASSETS = COVER_DIR / "素材"


def find_codex():
    cands = [os.environ.get("CODEX_BIN", ""), shutil.which("codex") or ""]
    # Codex 桌面版（WindowsApps）
    for base in (Path("C:/Program Files/WindowsApps"), Path.home() / "AppData" / "Local" / "Microsoft" / "WindowsApps"):
        try:
            for d in base.glob("OpenAI.Codex_*"):
                cands.append(str(d / "app" / "resources" / "codex.exe"))
        except Exception:
            pass
    cands += [
        str(Path.home() / ".codex" / ".sandbox-bin" / "codex.exe"),
        str(Path.home() / "AppData" / "Roaming" / "npm" / "codex.cmd"),
    ]
    for c in cands:
        if c and Path(c).exists():
            return c
    return None


def build_prompt(cover, out_path, date):
    small = cover.get("small", "")
    big = cover.get("big", "")
    pill = cover.get("pill", "")
    brief = (cover.get("scene") or "").strip()
    if not brief:
        brief = "通用 AI 科技 / 自媒体主题，自由选择 2~3 个最贴合本期的道具与场景元素"
    return f"""你在为小红书 / 视频号制作一张 1080×1440（3:4）竖版封面成品。今天是 {date}。请直接产出最终 PNG 到：
{out_path}

【参考图（按顺序）】
- 图1：本人照片 —— 人物五官、脸型、气质、黑色长卷发的唯一原型；每张封面的人物都必须神似图1，不能换成无关模板脸。
- 图2：参考封面（原版）—— 风格锚点：紫色霓虹 3D 插画、紫色针织毛衣女孩、右侧人物 + 左侧悬浮发光屏、霓虹轮廓光、底部两行大字 + 胶囊副标。学它的配色、质感、光影和标题排版气质，但**不要照搬构图**。
- 图3：同风格无文字底图 —— 可参考其人物/场景/质感（紫色霓虹 3D、淡紫针织毛衣、黑长卷发）；画面结构每次按本期主题重新设计。

【本期主题与画面变化】
{brief}

【封面文案（必须逐字正确）】
- 小字：{small}
- 大字：{big}
- 胶囊副标：{pill}

【固定要求】
1. 风格保持不变：紫色霓虹 3D 插画、深紫蓝科技感、霓虹轮廓光；人物保持图2/图3 的那种 3D 插画质感与穿搭气质（淡紫针织毛衣、黑色长卷发、微笑）。
2. 画面结构、道具、人物动作按上面「本期主题」变化，不要每期都是同一个抱电脑/同款平板构图。
3. 标题由你按 Codex 的审美重新设计排版：小字 + 大字 + 底部胶囊副标；字距、字体选择、描边/渐变/光效用精致封面级的处理，**避免生硬粗描边和廉价渐变**（这次就是因为 Pillow 字体不好看才交给你）。人物在右侧或中右，底部为标题留出干净空间，标题不压脸、不裁切。
4. 画面里不要出现除上述文案之外的任何文字、字母、水印、logo、乱码；不要出现真人明星或其他博主的形象。
5. 必须输出一张 1080×1440 的 PNG 成品（不是草图、不是 HTML）；你可以用图像生成工具，或自行设计并用脚本/浏览器渲染导出。导出时请直接把 PNG 写到上面的目标路径并从磁盘读回校验（优先用脚本/命令写文件，不要依赖浏览器「另存为」对话框，也不要只停在预览窗口）。只在本目录读写，不要改其他目录，不要调用 make_cover_ref.py。
6. 导出后请自己检查：文字是否有错字/缺字、是否被裁切、人物是否神似图1、尺寸是否为 1080×1440。完成后回复最终文件路径。"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--cover", type=Path, default=COVER_DIR / "cover.json")
    ap.add_argument("--out", type=Path, default=COVER_DIR / "封面_同款霓虹_1080x1440.png")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--keep-log", action="store_true")
    a = ap.parse_args()
    codex = find_codex()
    if not codex:
        raise SystemExit("找不到 Codex CLI（请安装 Codex 桌面版，或设置环境变量 CODEX_BIN）")
    cover = json.loads(a.cover.read_text(encoding="utf-8-sig"))
    out_path = a.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        backup = out_path.with_suffix(".prev.png")
        try:
            shutil.copy2(out_path, backup)
        except Exception:
            pass

    def pick(*names, required=False):
        for n in names:
            p = ASSETS / n
            if p.exists():
                return p
        if required:
            raise SystemExit("缺少封面参考图：" + " / ".join(names))
        return None

    refs = [
        pick("portrait_ref.jpg", "portrait_ref.png", required=True),  # 图1 本人照片（必需）
        pick("参考封面.jpg", "参考封面_原版.jpg"),                      # 图2 风格锚点（可选）
        pick("封面底图_霓虹紫.jpg", "封面底图_霓虹紫.png"),             # 图3 同风格底图（可选）
    ]
    refs = [p for p in refs if p is not None]
    # >5MB 的参考图压小，避免附件失败
    use_refs = []
    for i, p in enumerate(refs):
        if p.stat().st_size > 4_800_000:
            small = ASSETS / f"_codex_ref_{i}.jpg"
            im = Image.open(p).convert("RGB")
            im.thumbnail((1400, 1900), Image.LANCZOS)
            im.save(small, quality=88)
            use_refs.append(small)
        else:
            use_refs.append(p)

    prompt = build_prompt(cover, str(out_path).replace("\\", "/"), a.date)
    (COVER_DIR / f"codex_cover_prompt_{a.date}.txt").write_text(prompt, encoding="utf-8")
    log_p = COVER_DIR / f"codex_cover_{a.date}.log"
    cmd = [codex, "exec", "--skip-git-repo-check", "--sandbox", "workspace-write", "-C", str(COVER_DIR)]
    for r in use_refs:
        cmd += ["-i", str(r)]
    cmd += ["--output-last-message", str(COVER_DIR / f"codex_cover_last_{a.date}.txt"), prompt]
    print("[cover-codex] running:", " ".join(cmd[:8]), "...", flush=True)
    t0 = time.time()
    with open(log_p, "w", encoding="utf-8", errors="ignore") as lf:
        lf.write("CMD: " + " ".join(str(c) for c in cmd[:-1]) + " <prompt>\n\n")
        lf.flush()
        try:
            p = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT, timeout=a.timeout,
                               cwd=str(COVER_DIR), text=True, encoding="utf-8", errors="ignore")
            rc = p.returncode
        except subprocess.TimeoutExpired:
            rc = 124
    dt = time.time() - t0
    print(f"[cover-codex] finished rc={rc} in {dt:.0f}s log={log_p}", flush=True)
    if not out_path.exists():
        raise SystemExit(f"Codex 没有生成封面文件：{out_path}（详见 {log_p}）")
    # 校验并规整到 1080×1440
    try:
        im = Image.open(out_path).convert("RGB")
    except Exception as e:
        raise SystemExit(f"封面文件无法读取：{out_path}（{e}）")
    w, h = im.size
    if abs(w / h - 0.75) > 0.02:
        raise SystemExit(f"封面比例不是 3:4：{w}×{h}（需要 1080×1440）")
    if (w, h) != (1080, 1440):
        im = im.resize((1080, 1440), Image.LANCZOS)
        im.save(out_path, "PNG")
    dated = COVER_DIR / f"封面_{a.date}_1080x1440.png"
    shutil.copy2(out_path, dated)
    print(json.dumps({"ok": rc == 0 or out_path.exists(), "cover": str(out_path), "dated": str(dated), "size": [1080, 1440], "seconds": round(dt)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
