#!/usr/bin/env python3
"""按“讲述人角色”生成配音清单：每段一句可直接投给 TTS 的提示词。

用法:
    python3 scripts/tts_plan.py --project ./my-memoir
    python3 scripts/tts_plan.py --project ./my-memoir --chapter 0   # 只出某一章

读:  voice.json（讲述人、音色、口音、逐章换人）
写:  tts/plan.json           每段配音任务（含 prompt / 输出文件名）
     tts/concat.sh           归一化 + 按章拼接 + 回写时长的脚本
     tts/README.md           操作说明

约定: 每个 segment ≤ 60 字。太长的句子 TTS 容易赶、情绪会平。
"""
import argparse, json, pathlib, re, sys

def load_arr(path, head):
    s = path.read_text(encoding="utf-8")
    s = s[s.index(head)+len(head):]
    return json.loads(s[s.index("["):].rstrip().rstrip(";"))

def split_sentences(par):
    parts = re.findall(r"[^。！？；]+[。！？；]?", par)
    return [p.strip() for p in parts if p.strip()]

def segment(par, limit):
    """把一段切成 ≤limit 的朗读片段，优先在句末断。"""
    out, buf = [], ""
    for sent in split_sentences(par):
        if len(buf)+len(sent) <= limit:
            buf += sent
        else:
            if buf: out.append(buf)
            if len(sent) <= limit:
                buf = sent
            else:
                for clause in re.split(r"(?<=，)", sent):
                    if len(buf)+len(clause) <= limit:
                        buf += clause
                    else:
                        if buf: out.append(buf)
                        buf = clause
    if buf: out.append(buf)
    return [o for o in out if o.strip()]

def build_prompt(v, text):
    bits = [v.get("role", "").strip(), f"{v.get('gender','')}，约 {v.get('age','')} 岁".strip("，")]
    if v.get("timbre"): bits.append(f"音色：{v['timbre']}")
    if v.get("accent"): bits.append(f"口音：{v['accent']}")
    if v.get("speed"): bits.append(f"语速{v['speed']}")
    if v.get("emotion"): bits.append(v['emotion'])
    head = "。".join([b for b in bits if b])
    return (f"{head}。用第一人称回忆的口吻朗读下面这段话，像坐在屋里跟晚辈聊天，"
            f"句与句之间留一点停顿，不要播音腔、不要念稿感：\n{text}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--chapter", type=int, default=None)
    ap.add_argument("--limit", type=int, default=60)
    a = ap.parse_args()
    root = pathlib.Path(a.project).expanduser().resolve()

    vp = root/"voice.json"
    if not vp.exists():
        sys.exit("[FAIL] 缺 voice.json（先从 examples/voice.example.json 复制）")
    cfg = json.loads(vp.read_text(encoding="utf-8"))
    voices = cfg.get("voices", {})
    narrator = cfg.get("narrator")
    if narrator not in voices:
        sys.exit(f"[FAIL] voice.json 的 narrator={narrator!r} 不在 voices 里")

    memoir = load_arr(root/"site/assets/memoir.js", "window.MEMOIR=")
    overrides = cfg.get("chapter_overrides", {})
    limit = cfg.get("segment_chars", a.limit)

    plan = []
    for ci, m in enumerate(memoir):
        if a.chapter is not None and ci != a.chapter:
            continue
        vkey = overrides.get(str(ci), narrator)
        v = voices.get(vkey)
        if not v:
            sys.exit(f"[FAIL] 第 {ci} 章指定的音色 {vkey!r} 不存在")
        s = 0
        for p in m.get("paras", []):
            for seg in segment(p, limit):
                sid = f"c{ci}_s{s:02d}"
                plan.append({
                    "id": sid, "chapter": ci, "seq": s, "voice": vkey,
                    "voice_label": v.get("label", vkey), "text": seg,
                    "prompt": build_prompt(v, seg),
                    "out": f"tts/seg/{sid}.wav",
                })
                s += 1

    (root/"tts").mkdir(exist_ok=True)
    (root/"tts/plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

    n = len(memoir)
    concat = f"""#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SEG="$ROOT/tts/seg"; NORM="$ROOT/tts/norm"; OUT="$ROOT/site/assets/audio/chapters"
mkdir -p "$NORM" "$OUT"
shopt -s nullglob
for ch in $(seq 0 {n-1}); do
  files=("$SEG"/c${{ch}}_s*.wav)
  if [ ${{#files[@]}} -eq 0 ]; then echo "!! ch$ch 没有配音片段"; exit 1; fi
  : > "$NORM/list$ch.txt"
  for f in "${{files[@]}}"; do
    b=$(basename "$f")
    ffmpeg -y -loglevel error -i "$f" -ar 44100 -ac 1 -c:a pcm_s16le "$NORM/$b"
    echo "file '$NORM/$b'" >> "$NORM/list$ch.txt"
  done
  ffmpeg -y -loglevel error -f concat -safe 0 -i "$NORM/list$ch.txt" -c:a libmp3lame -b:a 128k "$OUT/ch$ch.mp3"
  echo "ch$ch ok"
done
python3 "$ROOT/scripts/durations.py" --project "$ROOT"
"""
    (root/"tts/concat.sh").write_text(concat, encoding="utf-8")
    (root/"tts/concat.sh").chmod(0o755)

    readme = f"""# 配音任务（{len(plan)} 段）

讲述人：`{narrator}`（{voices[narrator].get('label','')}）
逐章换人：{json.dumps(overrides, ensure_ascii=False) if overrides else '无'}

1. 逐条把 `plan.json` 里的 `prompt` 投给语音合成（seed-audio 等），
   产物存成 `tts/seg/<id>.wav`（如 `c0_s00.wav`），采样率不限。
2. 全部齐了跑：`bash tts/concat.sh`
   它会按章归一化、拼接成 `site/assets/audio/chapters/chN.mp3`，
   并调用 durations.py 回写 CH_TOT 与歌词时长。
3. 想换讲述人：改 `voice.json` 的 `narrator` 或 `chapter_overrides`，重跑本脚本。
"""
    (root/"tts/README.md").write_text(readme, encoding="utf-8")

    print(f"[OK] {len(plan)} 段配音任务 -> tts/plan.json")
    for p in plan[:3]:
        print(f"     {p['id']}  [{p['voice_label']}]  {p['text'][:24]}…")
    print("     …")
    print("说明: tts/concat.sh 已生成；配音片段放 tts/seg/<id>.wav")

if __name__ == "__main__":
    main()
