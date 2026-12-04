#!/usr/bin/env python3
"""把 content/chapters.json 编译成网页要的三份数据文件。

用法:
    python3 scripts/make_content.py --project ./my-memoir

读取:  <project>/content/chapters.json
写出:  <project>/site/assets/chapters.js   章节元数据(年代/标题/皮革色/背景色)
       <project>/site/assets/memoir.js     明信片用的正文
       <project>/site/assets/lyrics.js     逐句歌词 + 估算时长

约定:
  * 一章 = 一个年代切片，2-5 段，每段 2-4 句，第一人称口语。
  * 歌词由段落按标点切句得到，单行 8-22 字；时长按 4.2 字/秒估算，
    真正配音生成后再跑 durations.py 用真实音长重排。
"""
import argparse, json, pathlib, re, sys

MIN_LINE, MAX_LINE = 8, 22
CPS = 4.2          # 中文口播大约 4.2 字/秒
PAUSE = 0.35       # 句末停顿

def split_lines(text):
    """按中文标点切句，再把过短的句子并到下一句，过长的句子在逗号处再切。"""
    clauses = re.findall(r"[^，。！？；：、\n]+[，。！？；：、]?", text)
    clauses = [c.strip() for c in clauses if c.strip()]
    lines, buf = [], ""
    for c in clauses:
        cand = buf + c
        if len(cand) <= MAX_LINE:
            buf = cand
            if len(buf) >= MIN_LINE:
                lines.append(buf); buf = ""
        else:
            if buf:
                lines.append(buf); buf = ""
            if len(c) <= MAX_LINE:
                buf = c
            else:  # 超长从句继续按逗号切
                for part in re.split(r"(?<=，)", c):
                    if len(part) <= MAX_LINE:
                        lines.append(part) if len(part) >= MIN_LINE else None
                        if len(part) < MIN_LINE:
                            buf = part
                    else:
                        for i in range(0, len(part), MAX_LINE):
                            lines.append(part[i:i+MAX_LINE])
    if buf:
        lines.append(buf)
    return [l for l in lines if l.strip()]

def dur_of(line):
    n = len(re.sub(r"[，。！？；：、\s]", "", line))
    return round(n / CPS + PAUSE, 2)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, help="项目根目录（含 site/ 与 content/）")
    ap.add_argument("--content", default=None, help="默认 <project>/content/chapters.json")
    a = ap.parse_args()
    root = pathlib.Path(a.project).expanduser().resolve()
    src = pathlib.Path(a.content) if a.content else root / "content" / "chapters.json"
    if not src.exists():
        sys.exit(f"[FAIL] 找不到内容源: {src}\n先复制 examples/content.example.json 到 content/chapters.json")
    data = json.loads(src.read_text(encoding="utf-8"))
    site = data.get("site", {})
    chapters = data["chapters"]
    if not (1 <= len(chapters) <= 15):
        sys.exit("[FAIL] 章节数需要在 1-15 之间（首页唱片架按 9 章设计，6-12 章都好看）")

    assets = root / "site" / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    # 1) chapters.js
    meta = []
    for i, c in enumerate(chapters):
        for k in ("era", "year", "name", "tag", "leather", "bg", "hue"):
            if k not in c:
                sys.exit(f"[FAIL] 第 {i} 章缺少字段 {k}")
        meta.append({**{k: c[k] for k in ("era", "year", "name", "title", "tag", "leather", "bg", "hue") if k in c},
                     "title": c.get("title", c["name"])})
    js = "/* 由 scripts/make_content.py 生成，不要手改；改内容去 content/chapters.json */\n"
    js += "window.SITE=" + json.dumps(site, ensure_ascii=False, indent=2) + ";\n"
    js += "window.CHAPTERS=" + json.dumps(meta, ensure_ascii=False, indent=2) + ";\n"
    (assets / "chapters.js").write_text(js, encoding="utf-8")

    # 2) memoir.js + 3) lyrics.js
    memoir, lyrics = [], []
    for i, c in enumerate(chapters):
        paras = [p.strip() for p in c.get("paras", []) if p.strip()]
        if len(paras) < 2:
            sys.exit(f"[FAIL] 第 {i} 章至少需要 2 段正文")
        memoir.append({"title": c["name"], "era": f"第 {i+1} 章 · {c['name']}", "paras": paras})
        lines = []
        for p in paras:
            for ln in split_lines(p):
                lines.append({"t": ln, "dur": dur_of(ln)})
        lyrics.append(lines)
    (assets / "memoir.js").write_text(
        "window.MEMOIR=" + json.dumps(memoir, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    (assets / "lyrics.js").write_text(
        "window.LYRICS=" + json.dumps(lyrics, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")

    total = 0
    print(f"[OK] {len(chapters)} 章 / {sum(len(m['paras']) for m in memoir)} 段 / {sum(len(L) for L in lyrics)} 行歌词")
    for i, L in enumerate(lyrics):
        s = sum(x["dur"] for x in L); total += s
        print(f"     ch{i}: {len(L):2d} 行, 估算 {int(s//60)}:{int(s%60):02d}  ({s:.1f}s)")
    print(f"     合计约 {int(total//60)} 分 {int(total%60)} 秒")
    print("下一步: python3 scripts/make_silent_audio.py --project", root, "（先让页面能跑），或直接做配音")

if __name__ == "__main__":
    main()
