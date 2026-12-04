# 05 · 构建与部署

## A. 静态站点（推荐：GitHub Pages）

```bash
python3 scripts/build.py --project . --mode static --zip
```

产物 `dist/site/`，全部相对路径，直接放到任何静态托管都能跑。

### 发到 GitHub Pages

```bash
cd dist/site
git init
git add .
git commit -m "memoir site"
git branch -M main
git remote add origin git@github.com:<你的账号>/<仓库名>.git
git push -u origin main
```

仓库 Settings → Pages → Source 选 `main` / `/ (root)`。
几十秒后访问 `https://<账号>.github.io/<仓库名>/`。

注意：

- 单文件 9MB 的 GLB 在 GitHub 单文件 100MB 限制内，但**总仓库建议 <50MB**；
  封面 JPG 已经压到 60-160KB/张，不要上传原始 PNG。
- Pages 对 `mp3` 的 Range 请求支持正常，音频可拖动进度。
- 如果用了 Git LFS，Pages 不会自动走 LFS，别把 GLB 放进 LFS。

### 自建/对象存储

把 `dist/site` 整个目录上传到 OSS/COS/S3，开启静态网站托管即可。
**不要**只传 `index.html`：模型、音频、封面都在 `assets/` 里。

## B. 单文件 HTML（给应用构建器 / 内嵌场景）

单文件的要求是：HTML 里不能有本地相对路径。素材必须先上公网。

1. 把 `site/assets/` 下除 `.js` 之外的素材逐个上传，得到 URL。
2. 写 `assets-map.json`：

```json
{
  "assets/turntable.glb": "https://.../turntable.glb",
  "assets/toca_record.glb": "https://.../toca_record.glb",
  "assets/kraft.jpg": "https://.../kraft.jpg",
  "assets/covers/c0.jpg": "https://.../c0.jpg",
  "assets/vinyl_0.png": "https://.../vinyl_0.png",
  "assets/audio/chapters/ch0.mp3": "https://.../ch0.mp3",
  "assets/audio/music/home.mp3": "https://.../home.mp3"
}
```

3. 构建：

```bash
python3 scripts/build.py --project . --mode inline --map assets-map.json
```

`chapters.js / memoir.js / lyrics.js` 会被内联进 HTML；其余路径替换成 URL。
构建完会打印仍残留的本地路径，必须为空。

### 签名 URL 的坑（必读）

对象存储的临时签名链接通常 7-30 天过期。过期后的症状：

- 页面永远停在「唱机安放中」；
- 控制台 403 `AccessDenied`；
- 封面是空白/裂图。

处理：换长期有效的公开读链接，或重新签名后重新构建。
交付时在 README 里写清楚“素材链接有效期至 X 日”。

## C. 本地预览

```bash
cd site
python3 -m http.server 8899
# 打开 http://localhost:8899
```

**不能双击 `index.html`**：`file://` 协议下 GLTFLoader 的 fetch 会被浏览器拦，
表现同样是永远「唱机安放中」。

## D. 体积参考

| 项 | 大小 |
|---|---|
| turntable.glb | ~9 MB |
| toca_record.glb | ~3 MB |
| 9 张封面 JPG | ~1.2 MB |
| 9 张黑胶 PNG | ~2.5 MB |
| 配音 9 章（128kbps） | ~1 MB/分钟 |
| 整站（含 10 分钟配音） | ~25-35 MB |

首页先加载模型和封面；章节页的 toca 模型可以延迟到第一次进章节再加载，
如果网络差，给 `hLoading` 加一个 8 秒兜底文案（“网络慢，稍等”）。
