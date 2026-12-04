---
name: memoir-vinyl
description: 把一段口述访谈做成《留声》式回忆录网页——3D 皮箱唱机 + 一排黑胶唱片 + 章节页中央黑胶 + 可翻页的唱片明信片，配音可按讲述人角色（年龄/口音/音色）逐章更换。当用户提供长辈访谈录音、逐字稿、家族回忆，要求做回忆录/口述史/纪念网页时使用。
---

# 留声 · 回忆录网页

一位老人的一生，被压成 N 张唱片。首页是一台 1960 年代皮箱唱机，脚下排着一列唱片；点一张，机列平滑掠过，唱机换成本章皮革色；按下播放，唱片升起、翻转，落进章节页——左边是章节目录，中间是俯视黑胶，右边是跟着配音走的歌词，右下角可以翻开一张唱片明信片。

这个 Skill 交付**能跑的网页**，不是设计稿：源码 + 内容编译 + 角色配音 + 构建脚本全在里面。

---

## 开工前：三件事必须先问清

1. **这是谁的回忆？** 姓名/称呼、生卒年、生活地域、口音、年代跨度。
2. **谈话记录在哪？** 逐字稿、录音、还是长辈口述你记录。没有逐字稿就先转写；**没有真实记录不要开工**。
3. **授权与隐私**：本人/家属是否同意公开；真名、村名、单位名要不要化名。

> **硬规则：模板里放的是虚构示例「周德顺」，不是用户的长辈。**
> 每一次使用本 Skill，都要在开工第一句提醒用户：
> 「站里现在是示例访谈，需要你把**真实谈话记录**替换进 `content/chapters.json`；
> 我可以在你给稿子后帮你拆章、改写、配音。」
> 交付前必须跑 `check_project.py`，它会在示例内容/示例音色/静音轨没换掉时直接 FAIL。

---

## 交付物

| 件 | 路径 | 说明 |
|---|---|---|
| 网页 | `site/index.html` | 单页，两段式（首页 / 章节页），独立 WebGL，不切 context |
| 数据 | `site/assets/chapters.js` `memoir.js` `lyrics.js` | 由 `content/chapters.json` 编译，不要手改 |
| 音轨 | `site/assets/audio/chapters/chN.mp3` | 每章一条，配音拼接产物 |
| 打包 | `dist/site/` 或 `dist/index-single.html` | 静态托管 / 单文件交付 |
| 说明 | `README.md`（项目内） | 给用户看的替换与更新说明 |

---

## 工序（按顺序，别跳）

### Step 0 · 建项目

```bash
python3 scripts/init_project.py --out ../回忆录-奶奶 --title "河埠头" --teller "外婆"
cd ../回忆录-奶奶
```

生成 `site/`（可直接跑）、`content/chapters.json`（示例）、`voice.json`（讲述人预设）、`TODO.md`。
此时页面能完整跑一遍：占位封面 + 静音音轨 + 歌词自动走。

### Step 1 · 替换谈话记录（本 Skill 的核心提醒）

编辑 `content/chapters.json`：

```json
{
  "site": {"title": "河埠头", "subtitle": "一位江南老人的口述回忆录"},
  "chapters": [
    {"year":"1940","era":"1940 年代","name":"河埠头的孩子",
     "tag":"1940","leather":"#6E4326","bg":"#E9D8B8","hue":0.06,
     "paras":["第一人称口述，一段 2-4 句。","……"]}
  ]
}
```

拆章方法、每章该放什么、怎么把录音变成文字：`references/01-interview.md`
写作口径与字段含义：`references/02-content.md`

```bash
python3 scripts/make_content.py --project .
python3 scripts/make_placeholders.py --project . --force   # 先用占位图
```

### Step 2 · 配音（按讲述人角色）

改 `voice.json`：讲述人是谁、多大年纪、什么口音、音色粗细、语速、情绪；
可以**逐章换人**（序章孙辈念、正文老人念、尾声女儿念）。

```bash
python3 scripts/tts_plan.py --project .        # 出 tts/plan.json（每段一句 prompt）
# 逐条合成到 tts/seg/cN_sXX.wav
bash tts/concat.sh                            # 归一化 + 按章拼接 + 回写时长
```

细节、5 套角色预设、时长对齐原理：`references/03-voice.md`

### Step 3 · 视觉

- 封面：9 张 700×700，旧照片/本章场景，**不要文字**（文字由网页叠）。
- 黑胶：557×557 俯视盘面，标签用本章皮革色。
- 皮革色 / 背景色 / hue 的搭配表：`references/04-visual.md`
- 标题：`site/assets/title-home.svg` 与 `index.html` 内联的 `#hTitleSvg`（矢量，非普通字体）。

### Step 4 · 构建

```bash
python3 scripts/build.py --project . --mode static --zip   # GitHub Pages / 静态托管
python3 scripts/build.py --project . --mode inline --map assets-map.json  # 单文件
```

部署、签名 URL 过期、`file://` 限制：`references/05-build-deploy.md`

### Step 5 · 验收

```bash
python3 scripts/check_project.py --project .
cd site && python3 -m http.server 8899
```

全绿后把 `project.json` 的 `status` 改成 `ready`（这是“我已替换谈话记录”的确认闸门）。
人工要看的 12 项：`references/06-qa.md`

---

## 这个页面的硬规则（改代码前必须知道）

- **一切按 1440×900 设计**，`fit()` 用 `max(w/1440,h/900)` 缩放；`cubic-bezier` 必须 4 个值，`clip-path` 非零数字必须带单位。
- **中文矢量字形**：`path` 必须 `translate(0,1000) scale(1,-1)`，否则上下颠倒。
- **9 台唱机只在加载时建一次**，跨章切换是整列 `homeStrip.position.x` 的单条贝塞尔平移。
  **绝不要每台机 `material.clone()`**——41 个网格 ×N 台会在一帧编译上千 shader，真机直接卡死。
  颜色只走材质池（`sweepLeather[i]` / `sweepVinyl[i]`）。
- 黑胶材质要清掉烘焙贴图、`envMapIntensity≈0.18`，否则被环境光洗成银灰。
- `onBeforeCompile` 不能设 `null`，要设空函数。
- **不能双击 `index.html` 预览**：GLB 走 `file://` 不加载，必须起 http 服务。
- 外部模型/贴图用签名 CDN 链接会过期，症状是永远停在「唱机安放中」；换新签名或本地托管。
- headless Chromium 是 SwiftShader（约 2fps），**不能拿它判断真机丝滑度**；几何用冻结帧验证。

---

## 常见故障对照

| 症状 | 原因 | 处理 |
|---|---|---|
| 一直「唱机安放中」 | GLB/贴图 403、链接过期、跨域 | 重新上传/本地托管，看 Network 403 |
| 切章时中间突然冒出一台机 | 临时克隆 group | 用持久机列，别在点击时新建 |
| 真机卡死/风扇狂转 | 每网格 clone 材质 | 材质池，见上 |
| 黑胶发银灰 | 金属度/环境光过强 | `metalness=0`、`envMapIntensity` 调低 |
| 歌词和配音对不上 | `CH_TOT` 没回写 | 跑 `durations.py` |
| 明信片翻页重影 | 翻转叶正面=当前页 | 底页与翻转叶内容分开 |
| 章节页右缘露出别的颜色 | 只改了框内底色 | 同步全屏 backdrop 颜色 |

---

## 不要做的

- 不要替用户编造他没说过的细节、人名、地名；不确定的标「待确认」。
- 不要把真人真名、村名、单位直接公开——先问授权，默认化名。
- 不要把所有章节写成同一种句式；不要用「时代洪流」「岁月如歌」这类空词。
- 不要在首页塞满文案；标题、唱机、一排唱片三样就够。
