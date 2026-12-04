#!/usr/bin/env python3
"""用真实音轨长度回写页面主时钟 CH_TOT，并把每章歌词按真实时长重新分配。

用法:
    python3 scripts/durations.py --project ./my-memoir

为什么需要它: 章节点唱、进度条、歌词高亮都以 CH_TOT 为准；
歌词的逐行 dur 由字数估算，和真人配音对不上时，这里按比例缩放，
保证最后一行正好落在音轨结尾。
"""
import argparse, json, pathlib, re, shutil, subprocess, sys

def probe(path):
    if shutil.which("ffprobe"):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=nk=1:nw=1", str(path)], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return float(r.stdout.strip())
    r = subprocess.run(["ffmpeg", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    if not m:
        sys.exit(f"[FAIL] 读不出时长: {path}")
    return int(m[1])*3600 + int(m[2])*60 + float(m[3])

def load_arr(path, head):
    s = path.read_text(encoding="utf-8")
    s = s[s.index(head)+len(head):]
    s = s[s.index("["):].rstrip().rstrip(";")
    return json.loads(s)

def fmt(s): return f"{int(s//60)}:{int(s%60):02d}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.project).expanduser().resolve()
    lyrics_p = root/"site/assets/lyrics.js"
    lyrics = load_arr(lyrics_p, "window.LYRICS=")
    audio = root/"site/assets/audio/chapters"

    durs, rescaled, warnings = [], [], []
    for i, L in enumerate(lyrics):
        f = audio/f"ch{i}.mp3"
        if not f.exists():
            sys.exit(f"[FAIL] 缺音轨 {f}（先跑 make_silent_audio.py 或生成配音）")
        real = probe(f)
        est = sum(x["dur"] for x in L)
        if abs(real-est) > 1.0:
            warnings.append(f"ch{i}: 估 {est:.1f}s → 实际 {real:.1f}s，已按比例重排歌词")
        k = real/est if est else 1
        newL = []
        acc = 0
        for j, x in enumerate(L):
            d = round(x["dur"]*k, 2)
            if j == len(L)-1: d = round(real-acc, 2)
            acc += d
            newL.append({"t": x["t"], "dur": d})
        durs.append(round(real, 2)); rescaled.append(newL)

    lyrics_p.write_text("window.LYRICS=" + json.dumps(rescaled, ensure_ascii=False, indent=1) + ";\n",
                        encoding="utf-8")

    # 回写 index.html 的 CH_TOT
    html_p = root/"site/index.html"
    html = html_p.read_text(encoding="utf-8")
    arr = "const CH_TOT=[" + ",".join(f"{d:g}" for d in durs) + "];"
    html2, n = re.subn(r"const CH_TOT=\[[^\]]*\];", arr, html)
    if not n:
        sys.exit("[FAIL] index.html 里找不到 const CH_TOT=[...]")
    html_p.write_text(html2, encoding="utf-8")

    print("[OK] 音轨时长已写回 CH_TOT:")
    for i, d in enumerate(durs):
        print(f"     ch{i}: {fmt(d)}  ({d:.2f}s)")
    if warnings:
        print("\n[WARN] 以下章节按真实音长重排了歌词：")
        for w in warnings: print("  -", w)
    print(f"     合计 {fmt(sum(durs))}")

if __name__ == "__main__":
    main()
