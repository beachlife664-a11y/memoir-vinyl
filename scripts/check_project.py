#!/usr/bin/env python3
"""交付前自检：内容、音轨、时长、素材、讲述人是否真的换过。

用法:
    python3 scripts/check_project.py --project ./my-memoir

退出码 1 = 有 FAIL，不能交付；WARN 不拦。
"""
import argparse, json, pathlib, re, shutil, subprocess, sys

def arr(path, head):
    s = path.read_text(encoding="utf-8")
    s = s[s.index(head)+len(head):]
    return json.loads(s[s.index("["):].rstrip().rstrip(";"))

def probe(p):
    if shutil.which("ffprobe"):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=nk=1:nw=1", str(p)], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip(): return float(r.stdout.strip())
    r = subprocess.run(["ffmpeg", "-i", str(p)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    return int(m[1])*3600+int(m[2])*60+float(m[3]) if m else None

def is_silent(p):
    r = subprocess.run(["ffmpeg", "-i", str(p), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"mean_volume: ([-0-9.]+) dB", r.stderr)
    return float(m[1]) < -50 if m else False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.project).expanduser().resolve()
    site = root/"site"; assets = site/"assets"
    fails, warns, oks = [], [], []

    # 1 content
    cp = root/"content/chapters.json"
    if not cp.exists():
        fails.append("缺 content/chapters.json")
        chs = []
    else:
        data = json.loads(cp.read_text(encoding="utf-8"))
        chs = data["chapters"]
        blob = json.dumps(data, ensure_ascii=False)
        if "周德顺" in blob or "示例" in blob:
            fails.append("content/chapters.json 还是示例访谈（出现“周德顺/示例”）——请替换为真实谈话记录")
        oks.append(f"内容源 {len(chs)} 章")

    # 2 data files
    try:
        meta = arr(assets/"chapters.js", "window.CHAPTERS=")
        memoir = arr(assets/"memoir.js", "window.MEMOIR=")
        lyrics = arr(assets/"lyrics.js", "window.LYRICS=")
    except Exception as e:
        print("[FAIL] 数据文件读不出来:", e, "\n先跑 make_content.py"); sys.exit(1)
    for name, n in (("chapters", len(meta)), ("memoir", len(memoir)), ("lyrics", len(lyrics))):
        (oks if n == len(chs) else fails).append(f"{name}.js {n} 章 (期望 {len(chs)})")

    # 3 assets
    miss = [f"covers/c{i}.jpg" for i in range(len(chs)) if not (assets/"covers"/f"c{i}.jpg").exists()]
    miss += [f"vinyl_{i}.png" for i in range(len(chs)) if not (assets/f"vinyl_{i}.png").exists()]
    if miss: fails.append("缺封面/黑胶: " + ", ".join(miss[:6]))
    else: oks.append(f"封面 {len(chs)} 张 / 黑胶 {len(chs)} 张")

    # 4 audio + duration
    html = (site/"index.html").read_text(encoding="utf-8")
    m = re.search(r"const CH_TOT=\[([^\]]*)\];", html)
    tot = [float(x) for x in m[1].split(",")] if m else []
    if len(tot) != len(chs):
        fails.append(f"CH_TOT 有 {len(tot)} 项，应为 {len(chs)}；跑 durations.py")
    silent = []
    for i in range(len(chs)):
        f = assets/"audio/chapters"/f"ch{i}.mp3"
        if not f.exists():
            fails.append(f"缺音轨 ch{i}.mp3"); continue
        d = probe(f)
        if d and i < len(tot) and abs(d-tot[i]) > 1.0:
            fails.append(f"ch{i} 音轨 {d:.1f}s ≠ CH_TOT {tot[i]:.1f}s；跑 durations.py")
        if is_silent(f): silent.append(i)
    if silent:
        warns.append("ch " + ",".join(map(str,silent)) + " 是静音占位音轨——还没配音（或章节无词）")
    elif len(chs): oks.append(f"{len(chs)} 条音轨与 CH_TOT 对齐")

    # 5 lyrics vs audio
    lyric_ok = True
    for i, L in enumerate(lyrics):
        s = sum(x["dur"] for x in L)
        if i < len(tot) and abs(s-tot[i]) > 0.5:
            fails.append(f"ch{i} 歌词总时长 {s:.1f}s ≠ 音轨 {tot[i]:.1f}s"); lyric_ok = False
    if lyric_ok: oks.append("歌词时长与音轨对齐")

    # 6 voice
    vp = root/"voice.json"
    if not vp.exists():
        fails.append("缺 voice.json（讲述人角色）")
    else:
        v = json.loads(vp.read_text(encoding="utf-8"))
        if v.get("narrator") not in v.get("voices", {}):
            fails.append("voice.json narrator 未指向有效音色")
        else:
            label = v["voices"][v["narrator"]].get("label", "")
            oks.append(f"讲述人 {label}")
            if not v.get("customized"):
                warns.append("voice.json 还是预设音色（customized=false），请按真实受访者改年龄/口音/音色")

    # 7 project status gate
    pj = root/"project.json"
    if pj.exists():
        st = json.loads(pj.read_text(encoding="utf-8")).get("status")
        if st != "ready":
            fails.append("project.json status 仍是 draft——替换完谈话记录后改成 ready")

    print("\n=== 自检 ===")
    for x in oks: print("  PASS ", x)
    for x in warns: print("  WARN ", x)
    for x in fails: print("  FAIL ", x)
    print(f"\n{len(oks)} pass / {len(warns)} warn / {len(fails)} fail")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
