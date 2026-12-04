#!/usr/bin/env python3
"""从模板新建一个回忆录项目，并打上"必须替换谈话记录"的提醒。

用法:
    python3 scripts/init_project.py --out ../奶奶的回忆录 --title "河埠头" --teller "外婆"

做的事:
    1. 复制 template/ 到 <out>/site/
    2. 复制示例访谈内容到 <out>/content/chapters.json
    3. 生成示例配音角色配置 <out>/voice.json
    4. 编译数据、生成占位封面/黑胶、生成静音占位音轨
    5. 打印替换清单，并写入 TODO.md
"""
import argparse, json, pathlib, shutil, subprocess, sys, datetime

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout); print(r.stderr); sys.exit(f"[FAIL] {' '.join(map(str,cmd))}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="新项目目录")
    ap.add_argument("--title", default="从时间里走来")
    ap.add_argument("--teller", default="爷爷")
    ap.add_argument("--chapters", type=int, default=9, help="想拆成几章（示例给 9 章）")
    a = ap.parse_args()

    out = pathlib.Path(a.out).expanduser().resolve()
    if out.exists() and any(out.iterdir()):
        sys.exit(f"[FAIL] 目录非空: {out}")

    # 1) site + 工具（项目自带脚本，命令都能直接跑）
    shutil.copytree(REPO/"template", out/"site")
    shutil.copytree(HERE, out/"scripts", ignore=shutil.ignore_patterns("__pycache__","*.pyc",".DS_Store"))
    shutil.copytree(REPO/"references", out/"references")

    # 2) content
    (out/"content").mkdir(parents=True, exist_ok=True)
    ex = json.loads((REPO/"examples/content.example.json").read_text(encoding="utf-8"))
    ex["site"]["title"] = a.title
    if a.chapters != len(ex["chapters"]):
        print(f"[WARN] 示例内容固定 {len(ex['chapters'])} 章；要 {a.chapters} 章请改 content/chapters.json 后重跑 make_content.py")
    (out/"content/chapters.json").write_text(json.dumps(ex, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3) voice
    voice = json.loads((REPO/"voices/voice.example.json").read_text(encoding="utf-8"))
    voice["teller"] = a.teller
    (out/"voice.json").write_text(json.dumps(voice, ensure_ascii=False, indent=2), encoding="utf-8")

    (out/"project.json").write_text(json.dumps({
        "title": a.title, "teller": a.teller, "status": "draft",
        "created": datetime.date.today().isoformat(),
        "note": "把 status 改成 ready 之前，check_project.py 会一直提示你替换谈话记录"
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4) build demo assets
    py = sys.executable
    run([py, str(HERE/"make_content.py"), "--project", str(out)])
    run([py, str(HERE/"make_placeholders.py"), "--project", str(out), "--force"])
    run([py, str(HERE/"make_silent_audio.py"), "--project", str(out)])
    run([py, str(HERE/"durations.py"), "--project", str(out)])

    todo = f"""# 待办：把示例换成 {a.teller} 的真实回忆

- [ ] **替换谈话记录**：整理 `content/chapters.json`（每章 2-5 段、第一人称口语）。
      录音/逐字稿怎么拆章：见 `references/01-interview.md`
- [ ] 跑 `python3 scripts/make_content.py --project .` 重新编译正文与歌词
- [ ] **配音**：改 `voice.json` 里的讲述人（年龄/口音/音色/语速），
      跑 `python3 scripts/tts_plan.py --project .` 生成配音清单，见 `references/03-voice.md`
- [ ] 生成封面：`python3 scripts/make_placeholders.py --project . --force`（占位），
      正式封面按 `references/04-visual.md` 每章生成一张
- [ ] 改标题：`site/assets/title-home.svg` 与 `site/index.html` 内联的 `#hTitleSvg`
- [ ] 跑 `python3 scripts/check_project.py --project .`，全绿后
      把 `project.json` 的 `status` 改成 `ready`
- [ ] 本地预览 `cd site && python3 -m http.server 8899`
"""
    (out/"TODO.md").write_text(todo, encoding="utf-8")

    (out/"README.md").write_text(f"""# {a.title}

用「留声 / memoir-vinyl」模板做的回忆录网页。讲述人：{a.teller}。

## 现在是什么状态

示例内容 + 占位封面 + 静音音轨，页面可以完整跑一遍。
**必须先替换谈话记录，再谈视觉和配音。**

## 怎么改

| 要改什么 | 改哪里 |
|---|---|
| 章节、正文 | `content/chapters.json`，然后 `python3 scripts/make_content.py --project .` |
| 讲述人音色/口音 | `voice.json`，然后 `python3 scripts/tts_plan.py --project .` |
| 封面 / 黑胶 | `site/assets/covers/`、`site/assets/vinyl_*.png`（文件名不变） |
| 首页标题 | `site/assets/title-home.svg` + `site/index.html` 的 `#hTitleSvg` |
| 配乐 | `site/assets/audio/music/home.mp3`、`m0..mN.mp3` |

## 常用命令

```bash
python3 scripts/check_project.py --project .     # 交付前自检
python3 scripts/build.py --project . --mode static --zip
cd site && python3 -m http.server 8899
```

素材署名见 `site/index.html` 页脚（唱机模型 CC BY 4.0），不要删除。
""", encoding="utf-8")

    print("\n" + "="*62)
    print("  项目已创建：" + str(out))
    print("="*62)
    print(todo)
    print("⚠️  注意：现在站里放的是**示例回忆录**，不是真实访谈。")
    print("   请先替换 content/chapters.json，再继续做视觉与配音。")

if __name__ == "__main__":
    main()
