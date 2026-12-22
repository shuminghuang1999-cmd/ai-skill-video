# -*- coding: utf-8 -*-
"""参考参考视频封面（紫色霓虹 3D 插画 + 底部大字标题 + 胶囊副标）生成的同款封面。
底图：素材/封面底图_霓虹紫.png（ImageGen 依参考封面风格重绘，无文字）
输出：封面_同款霓虹_1080x1440.png
"""
import argparse, json, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = Path(__file__).resolve().parent
BASE_CANDIDATES = [HERE / "素材" / "封面底图_霓虹紫.png", HERE / "素材" / "封面底图_霓虹紫.jpg"]
BASE = next((p for p in BASE_CANDIDATES if p.exists()), BASE_CANDIDATES[0])
OUT = HERE / "封面_同款霓虹_1080x1440.png"
FONT_CANDIDATES = [
    os.environ.get("COVER_FONT", ""),
    "C:/Windows/Fonts/Noto Sans SC Bold (TrueType).otf",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    str(HERE / "素材" / "NotoSansSC-Bold.otf"),
]
FONT_B = next((Path(p) for p in FONT_CANDIDATES if p and Path(p).exists()), None)
if FONT_B is None:
    raise SystemExit("找不到中文粗体字体：请安装 Noto Sans SC Bold，或用环境变量 COVER_FONT 指定字体文件路径")

W, H = 1080, 1440
S = 2  # 文字层 2x 超采样
TW, TH = W * S, H * S


def font(px):
    return ImageFont.truetype(str(FONT_B), px * S)


def text_layer(draw_fn, size=(TW, TH), blur=0):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_fn(d)
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return layer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cover", type=Path, default=HERE / "cover.json", help="封面文案 JSON（small/big/pill）")
    ap.add_argument("--force-defaults", action="store_true")
    ap.add_argument("--base", type=Path, default=BASE, help="无文字插画底图")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    txt = {"small": "自媒体人", "big": "开挂了！", "pill": "- Agent Reach  ·  WorkBuddy 免费技能"}
    if a.cover.exists() and not a.force_defaults:
        txt.update({k: v for k, v in json.loads(a.cover.read_text(encoding="utf-8")).items() if k in txt and v})
    out_path = a.out or OUT

    # ---------- 底图：裁成 3:4 并放大到 1080x1440 ----------
    im = Image.open(a.base).convert("RGB")
    w, h = im.size
    th = int(round(w / 0.75))
    if th <= h:
        im = im.crop((0, (h - th) // 2, w, (h - th) // 2 + th))
    else:
        tw = int(round(h * 0.75))
        im = im.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
    base = im.resize((TW, TH), Image.LANCZOS).convert("RGBA")

    # ---------- 底部压暗渐变 + 紫色氛围光 ----------
    scrim = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    ds = ImageDraw.Draw(scrim)
    y0, y1 = int(TH * 0.60), int(TH * 0.86)
    for y in range(y0, TH):
        t = min(1.0, (y - y0) / max(1, (y1 - y0)))
        a = int(232 * (t * t * (3 - 2 * t)))
        ds.line([(0, y), (TW, y)], fill=(16, 6, 52, a))
    base = Image.alpha_composite(base, scrim)

    # 标题背后的一团紫色光晕
    halo = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    dh = ImageDraw.Draw(halo)
    dh.ellipse([int(TW * 0.02), int(TH * 0.70), int(TW * 0.98), int(TH * 1.02)], fill=(128, 70, 255, 150))
    halo = halo.filter(ImageFilter.GaussianBlur(90))
    base = Image.alpha_composite(base, halo)

    # ---------- 文案 ----------
    SMALL = txt["small"]
    BIG = txt["big"]
    PILL = txt["pill"]

    f_small = font(104)
    f_big = font(176)
    f_pill = font(46)

    # 基线位置（按 1080x1440 参考比例）
    small_cy = 1078
    big_cy = 1206
    pill_cy = 1362

    def draw_small(d, fill=(255, 255, 255, 255)):
        d.text((TW // 2, small_cy * S), SMALL, font=f_small, fill=fill, anchor="mm", stroke_width=0)

    def draw_big(d, fill=(255, 255, 255, 255), stroke=0, stroke_fill=(40, 12, 100, 255)):
        d.text((TW // 2, big_cy * S), BIG, font=f_big, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=stroke_fill)

    # 1) 外发光（紫色，较宽）
    glow = text_layer(lambda d: (draw_small(d, (140, 84, 255, 255)), draw_big(d, (150, 92, 255, 255))), blur=26)
    glow = text_layer(lambda d: (draw_small(d, (140, 84, 255, 255)), draw_big(d, (150, 92, 255, 255))), blur=48)
    base = Image.alpha_composite(base, glow)

    # 2) 近距光晕（更亮更紧）
    glow2 = text_layer(lambda d: (draw_small(d, (190, 150, 255, 255)), draw_big(d, (200, 160, 255, 255))), blur=10)
    base = Image.alpha_composite(base, glow2)

    # 3) 小字：白色 + 深紫描边
    ln = text_layer(lambda d: (
        d.text((TW // 2, small_cy * S), SMALL, font=f_small, fill=(255, 255, 255), anchor="mm",
               stroke_width=9, stroke_fill=(46, 16, 104)),
    ))
    base = Image.alpha_composite(base, ln)

    # 4) 大字：深紫粗描边 + 白→浅紫渐变填充
    outline = text_layer(lambda d: d.text((TW // 2, big_cy * S), BIG, font=f_big, fill=(40, 12, 100), anchor="mm",
                                          stroke_width=14, stroke_fill=(40, 12, 100)))
    base = Image.alpha_composite(base, outline)

    mask = Image.new("L", (TW, TH), 0)
    dm = ImageDraw.Draw(mask)
    dm.text((TW // 2, big_cy * S), BIG, font=f_big, fill=255, anchor="mm")
    grad = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    dg = ImageDraw.Draw(grad)
    gtop, gbot = (255, 255, 255), (228, 212, 255)
    gy0, gy1 = int((big_cy - 110) * S), int((big_cy + 110) * S)
    for y in range(gy0, gy1):
        t = (y - gy0) / max(1, gy1 - gy0)
        c = tuple(int(gtop[i] + (gbot[i] - gtop[i]) * t) for i in range(3)) + (255,)
        dg.line([(0, y), (TW, y)], fill=c)
    base.paste(grad, (0, 0), mask)

    # 5) 胶囊副标：深蓝底 + 霓虹描边 + 光晕
    d_tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw_p = d_tmp.textlength(PILL, font=f_pill) / S
    pw, ph = tw_p + 96, 74

    def pill_box(expand=0):
        x0 = TW // 2 - (pw / 2 + expand) * S
        y0 = (pill_cy - ph / 2 - expand) * S
        x1 = TW // 2 + (pw / 2 + expand) * S
        y1 = (pill_cy + ph / 2 + expand) * S
        return [x0, y0, x1, y1], (ph / 2 + expand) * S

    def draw_pill_glow(d):
        b, r = pill_box(2)
        d.rounded_rectangle(b, radius=r, outline=(120, 210, 255, 255), width=int(10 * S))
    pg = text_layer(draw_pill_glow, blur=22)
    base = Image.alpha_composite(base, pg)
    pg2 = text_layer(draw_pill_glow, blur=8)
    base = Image.alpha_composite(base, pg2)

    pill = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    dp = ImageDraw.Draw(pill)
    b, r = pill_box(0)
    dp.rounded_rectangle(b, radius=r, fill=(18, 10, 62, 238), outline=(150, 225, 255, 255), width=int(5 * S))
    dp.text((TW // 2, pill_cy * S), PILL, font=f_pill, fill=(255, 255, 255), anchor="mm")
    base = Image.alpha_composite(base, pill)

    out = base.convert("RGB").resize((W, H), Image.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, quality=95)
    print("saved", out_path, out.size)


if __name__ == "__main__":
    main()
