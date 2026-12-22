# -*- coding: utf-8 -*-
"""把一段演示视频（技能的实际输出，比如生成的动画片段）切成雪碧图，供 04_画面 的画中画逐帧播放。

用法：
  python make_pip_sprite.py --video demo.mp4 --out 04_画面/pips/xxx.jpg
        [--start 0] [--duration 4] [--fps 12] [--cols 8] [--rows 6]
        [--crop 54:160:1306:720] [--w 420] [--h 232] [--quality 3]

说明：
- 输出是一张 cols*rows 帧的横向网格图；content.json 的 pip 字段引用它：
  {"src":"pips/xxx.jpg","cols":8,"rows":6,"fps":12,"scene":"teardown","beat":2,"show":2.75,...}
- --crop 为 ffmpeg 的 w:h:x:y（宽:高:左:上），不填则整帧缩放；自动按 w/h 比例裁掉多余边缘。
- 帧数 = cols*rows，片段时长应约等于 cols*rows/fps 秒；content.json 的 show 不要超过它。
"""
import argparse, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--duration", type=float, default=4.0)
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--rows", type=int, default=6)
    ap.add_argument("--w", type=int, default=420)
    ap.add_argument("--h", type=int, default=232)
    ap.add_argument("--crop", default="", help="w:h:x:y（ffmpeg crop 顺序），留空则整帧")
    ap.add_argument("--quality", type=int, default=3, help="ffmpeg -q:v，2 最好 5 较小")
    a = ap.parse_args()
    frames = a.cols * a.rows
    vf = []
    if a.crop:
        vf.append(f"crop={a.crop}")
    vf += [f"fps={a.fps}", f"scale={a.w}:{a.h}:force_original_aspect_ratio=increase", f"crop={a.w}:{a.h}",
           f"tile={a.cols}x{a.rows}"]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(a.start), "-t", str(a.duration), "-i", str(a.video),
           "-vf", ",".join(vf), "-frames:v", "1", "-q:v", str(a.quality), str(a.out)]
    subprocess.run(cmd, check=True)
    if not a.out.exists() or a.out.stat().st_size == 0:
        raise SystemExit("雪碧图生成失败：输出为空")
    print(f"pip sprite ok: {a.out} ({a.out.stat().st_size} bytes, {frames} frames, {a.fps} fps, clip≈{frames / a.fps:.2f}s)")


if __name__ == "__main__":
    main()
