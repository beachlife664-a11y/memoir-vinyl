#!/usr/bin/env python3
"""生成占位封面与黑胶贴图（不依赖任何外部素材）。

用法:
    python3 scripts/make_placeholders.py --project ./my-memoir [--force]

产出:
    site/assets/covers/c0..cN.jpg   700x700 唱片封套
    site/assets/vinyl_0..N.png      557x557 黑胶俯视图（标签用本章皮革色）

这些只是让页面先跑起来的版式占位，正式封面建议按 references/04-visual.md
用 image_gen 每章生成一张（旧照片质感 / 本章场景 / 不要文字）。
"""
import argparse, json, math, pathlib, random, re
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"
SERIF_B = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
SERIF_I = "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"

def hex2rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def mix(a, b, t): return tuple(int(a[i]*(1-t)+b[i]*t) for i in range(3))

def font(path, size):
    try: return ImageFont.truetype(path, size)
    except Exception: return ImageFont.load_default()

def grain(img, amount=9):
    w, h = img.size
    px = img.load()
    rnd = random.Random(7)
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y][:3]
            n = rnd.randint(-amount, amount)
            px[x, y] = (max(0, min(255, r+n)), max(0, min(255, g+n)), max(0, min(255, b+n)))
    return img

def cover(path, ch, idx, total):
    bg, ink = hex2rgb(ch["bg"]), hex2rgb(ch["leather"])
    S = 700
    img = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(img)

    # 一枚偏出画外的黑胶圆，作为每章统一的版式记号
    cx, cy, R = int(S*.86), int(S*.16), int(S*.52)
    disc = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dd = ImageDraw.Draw(disc)
    dd.ellipse([cx-R, cy-R, cx+R, cy+R], fill=(28, 24, 20, 26))
    dd.ellipse([cx-R*.62, cy-R*.62, cx+R*.62, cy+R*.62], fill=(28, 24, 20, 20))
    dd.ellipse([cx-R*.30, cy-R*.30, cx+R*.30, cy+R*.30], fill=(*ink, 30))
    img = Image.alpha_composite(img.convert("RGBA"), disc).convert("RGB")

    # 顶部小字 + 细线
    d = ImageDraw.Draw(img)
    d.text((54, 52), "MEMORY  ·  SIDE A", font=font(SERIF, 19), fill=(*mix(ink, (255, 255, 255), .35),))
    d.line([(54, 88), (54+186, 88)], fill=(*ink,), width=2)

    # 年代大字
    label = ch["year"] if ch["year"] not in ("PROLOGUE", "NOW") else ("PROLOGUE" if ch["year"] == "PROLOGUE" else "NOW")
    size = 132 if len(label) <= 4 else 96
    f = font(SERIF_B, size)
    tw = d.textbbox((0, 0), label, font=f)[2]
    d.text((54, S-190-size/2), label, font=f, fill=(*ink,))

    # 章名（英文占位，正式版应换成本章照片）
    d.text((58, S-124), f"chapter {idx+1:02d} / {total:02d}", font=font(SERIF_I, 26), fill=(*ink,))
    d.text((58, S-84), "a life, pressed on vinyl", font=font(SERIF_I, 22), fill=(*mix(ink, bg, .35),))

    # 底部一条墨线
    d.line([(54, S-150), (S-54, S-150)], fill=(*ink,), width=1)
    grain(img, 5).save(path, quality=92)

def vinyl(path, ch):
    bg, ink = hex2rgb(ch["bg"]), hex2rgb(ch["leather"])
    S = 557; c = S/2; R = S/2 - 4
    img = Image.new("RGB", (S, S), (255, 255, 255))
    d = ImageDraw.Draw(img)
    # 盘体
    for r in range(int(R), 0, -1):
        t = r / R
        base = int(18 + 26*(t**.6))
        d.ellipse([c-r, c-r, c+r, c+r], fill=(base, base-1, base-2))
    # 沟槽
    for i in range(64):
        r = R*.36 + (R*.60)*i/63
        a = 14 if i % 2 else 24
        d.arc([c-r, c-r, c+r, c+r], 0, 360, fill=(base+a, base+a, base+a), width=1)
    # 柔光：左上角一片虚化高光，不要硬边圆弧
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([c-R*1.05, c-R*1.05, c+R*0.45, c+R*0.15], fill=(255, 255, 255, 30))
    glow = glow.filter(ImageFilter.GaussianBlur(46))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(img)
    # 外圈一道细边
    d.ellipse([c-R, c-R, c+R, c+R], outline=(58, 55, 52), width=2)
    # 标签
    lr = R*.33
    d.ellipse([c-lr, c-lr, c+lr, c+lr], fill=(*ink,))
    d.ellipse([c-lr, c-lr, c+lr, c+lr], outline=(*mix(ink, (255,255,255), .55),), width=3)
    txt = ch["year"] if ch["year"] not in ("PROLOGUE", "NOW") else ("序" if ch["year"] == "PROLOGUE" else "今")
    f = font(SERIF_B, 30 if len(txt) <= 4 else 24)
    d.text((c, c-28), txt, font=f, anchor="mm", fill=(*mix(bg, (255,255,255), .55),))
    d.ellipse([c-8, c-8, c+8, c+8], fill=(14, 12, 10))
    img.save(path)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    root = pathlib.Path(a.project).expanduser().resolve()
    chs = json.loads((root/"content/chapters.json").read_text(encoding="utf-8"))["chapters"]
    cov = root/"site/assets/covers"; cov.mkdir(parents=True, exist_ok=True)
    for i, ch in enumerate(chs):
        n = i+1
        p = cov/f"c{i}.jpg"
        if a.force or not p.exists(): cover(str(p), ch, i, len(chs))
        v = root/"site/assets"/f"vinyl_{i}.png"
        if a.force or not v.exists(): vinyl(str(v), ch)
    print(f"[OK] 生成 {len(chs)} 张封面 + {len(chs)} 张黑胶贴图 -> {cov.parent}")

if __name__ == "__main__":
    main()
