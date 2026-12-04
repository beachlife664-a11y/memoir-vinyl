# 留声 · memoir-vinyl

把一位老人的口述访谈，做成一台会唱歌的回忆录网页。

首页是一台 1960 年代的皮箱唱机，脚下排着一列黑胶。点一张，整列唱片平滑掠过，
唱机换成本章的皮革色；按下播放，唱片升起、翻转，落进章节页——
左边是章节目录，中间是俯视黑胶，右边是跟着配音逐行亮起的歌词。
翻一张唱片明信片，是这一章的完整正文。

![首页](docs/home.png)
![章节页](docs/chapter.png)

## 它是什么

- **一个网页模板**：单文件结构 + 本地素材，起个 http 服务就能跑。
- **一条内容流水线**：访谈 JSON → 章节/正文/歌词 → 封面与黑胶 → 配音 → 构建。
- **一份给 AI Agent 的 Skill**：`SKILL.md` 写明了工序、硬规则和踩过的坑；
  放进支持 Skill 的 Agent（Claude Code、豆包等）即可直接调用。

## 三个特点

**1. 它默认会提醒你：这是示例，不是你的家人。**
模板里放的是虚构的「周德顺」，`init_project.py` 会把「替换谈话记录」写进 `TODO.md`，
`check_project.py` 在示例内容没换掉时直接 FAIL。**先有逐字稿，再谈视觉。**

**2. 配音按“讲述人角色”换，不只按性别。**
`voice.json` 描述的是一个人：年龄、口音、音色、语速、情绪、说话习惯。
还能逐章换人——序章孙辈念，正文老人自己讲，尾声女儿接过去。

```json
"narrator": "elder_male",
"chapter_overrides": {"0": "grandson", "8": "daughter"}
```

**3. 跨章切换是整列平移，不逐场景跳。**
9 台唱机在加载时就排好，切换只是一条五次贝塞尔的 `x` 位移；
颜色走材质池，41 个网格 ×N 台也不会在真机上卡死。

## 快速开始

```bash
# 1. 建项目（会生成示例内容 + 占位封面 + 静音音轨，先跑起来）
python3 scripts/init_project.py --out ../我的回忆录 --title "河埠头" --teller "外婆"
cd ../我的回忆录

# 2. 替换谈话记录
#    编辑 content/chapters.json（格式见 references/01-interview.md）
python3 scripts/make_content.py --project .

# 3. 配音（先改 voice.json：谁在讲、多大年纪、什么口音）
python3 scripts/tts_plan.py --project .
#    把 plan.json 里每条的 prompt 投给任意 TTS（seed-audio / ElevenLabs / 火山等）
#    存成 tts/seg/cN_sXX.wav
bash tts/concat.sh

# 4. 出图（占位；正式封面按 references/04-visual.md 逐章生成）
python3 scripts/make_placeholders.py --project . --force

# 5. 验收 + 构建
python3 scripts/check_project.py --project .
python3 scripts/build.py --project . --mode static --zip

# 6. 本地看
cd site && python3 -m http.server 8899
```

## 目录

```
memoir-vinyl/
├─ SKILL.md              给 Agent 的使用说明（工序/硬规则/故障表）
├─ references/           六份细则：访谈、写作、配音、视觉、部署、验收
├─ scripts/              初始化 / 编译 / 占位图 / 配音清单 / 时长回写 / 自检 / 构建
├─ template/             可直接跑的网页（含示例内容与静音占位音轨）
├─ voices/               五套讲述人预设
├─ examples/             content.example.json / assets-map.example.json
└─ docs/                 截图
```

## 作为 Skill 使用

- **Claude Code**：把整个目录放到 `~/.claude/skills/memoir-vinyl/`（或项目内 `.claude/skills/`）。
- **其他 Agent**：把 `SKILL.md` 作为技能入口，`references/` 作为按需读取的细则。
- 触发语示例：「把我奶奶的口述做成回忆录网页」「用留声模板做一本口述史」。

`SKILL.md` 里写了**开工前三问**（谁的回忆、谈话记录在哪、授权范围），
以及一条硬规则：没有真实谈话记录不要开始做视觉。

## 素材与许可

- 代码：MIT。
- 示例文本与占位图：CC BY 4.0（可自由替换）。
- 3D 模型：
  - 首页唱机 “Юность 301” · © [k4v8uy](https://sketchfab.com/k4v8uy) · CC BY 4.0
  - 章节唱机 “Toca Discos” · © [vmmaniac](https://sketchfab.com/vmmaniac) · CC BY 4.0

保留页脚两行署名；换模型请换成对应作者与许可。

## 已知限制

- 为 1440×900 桌面设计，手机端只保证可读，不做完整适配。
- 3D 模型约 12MB，弱网首屏会慢；建议给加载屏加超时提示。
- 签名 CDN 链接会过期，症状是「唱机安放中」卡死，见 `references/05-build-deploy.md`。
