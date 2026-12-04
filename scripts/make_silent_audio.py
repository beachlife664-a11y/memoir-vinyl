#!/usr/bin/env python3
"""按歌词总时长生成“静音占位音轨”，让页面在还没配音时也能完整走一遍。

用法:
    python3 scripts/make_silent_audio.py --project ./my-memoir

产出 site/assets/audio/chapters/ch0..N.mp3（纯静音，长度 = 本章歌词时长之和）
check_project.py 会把静音轨标成“占位”，配音完成后自动消失。
"""
import argparse, json, pathlib, re, subprocess, sys

def load_lyrics(p):
    s = p.read_text(encoding="utf-8")
    s = s[s.index("["):].rstrip().rstrip(";")
    return json.loads(s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.project).expanduser().resolve()
    lyrics = load_lyrics(root/"site/assets/lyrics.js")
    out = root/"site/assets/audio/chapters"; out.mkdir(parents=True, exist_ok=True)
    for i, L in enumerate(lyrics):
        dur = round(sum(x["dur"] for x in L), 2)
        dst = out/f"ch{i}.mp3"
        cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
               "-t", f"{dur}", "-c:a", "libmp3lame", "-b:a", "48k", str(dst)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode or not dst.exists():
            print(r.stderr[-800:]); sys.exit(f"[FAIL] ch{i} 静音轨生成失败")
        print(f"  ch{i}: {dur:6.2f}s  {dst.stat().st_size/1024:5.0f} KB")
    print(f"[OK] {len(lyrics)} 条静音占位音轨 -> {out}")

if __name__ == "__main__":
    main()
