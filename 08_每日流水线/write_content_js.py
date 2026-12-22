# -*- coding: utf-8 -*-
"""把 04_画面/content.json 写成页面读取的 04_画面/content.js（window.CONTENT=...）。
用法：python write_content_js.py [--content path] [--out path]
"""
import argparse, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--content", type=Path, default=ROOT / "04_画面" / "content.json")
ap.add_argument("--out", type=Path, default=ROOT / "04_画面" / "content.js")
a = ap.parse_args()

data = json.loads(a.content.read_text(encoding="utf-8-sig"))
a.out.write_text("window.CONTENT=" + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
print("content.js written:", a.out, "bytes", a.out.stat().st_size)
