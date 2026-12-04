#!/usr/bin/env python3
"""把 site/ 打包成可交付形态。

用法:
    # A. 静态站点（GitHub Pages / 任意静态托管）：相对路径不变
    python3 scripts/build.py --project ./my-memoir --mode static

    # B. 单文件 HTML（给应用构建器/需要公网素材 URL 的场景）
    #    先把 assets 上传得到 URL，写进 assets-map.json：{"assets/covers/c0.jpg": "https://..."}
    python3 scripts/build.py --project ./my-memoir --mode inline --map assets-map.json

产出 dist/ 目录，--zip 会额外打一个压缩包。
"""
import argparse, json, pathlib, re, shutil, subprocess, sys, zipfile

def inline(html, site, mapping):
    # 1) 三份数据脚本内联
    for name in ("chapters", "memoir", "lyrics"):
        f = site/"assets"/f"{name}.js"
        if not f.exists(): sys.exit(f"[FAIL] 缺 {f}")
        html = html.replace(f'<script src="assets/{name}.js"></script>',
                            "<script>\n" + f.read_text(encoding="utf-8") + "\n</script>")

    # 2) 按命名规律收集数组型资源
    import re as _re
    covers, vinyl, chap, music, models = [], [], [], {}, {}
    for rel, url in mapping.items():
        m = _re.match(r"assets/covers/c(\d+)\.jpg", rel)
        if m:
            i = int(m[1]); covers += [None]*(i+1-len(covers)); covers[i] = url
        m = _re.match(r"assets/vinyl_(\d+)\.png", rel)
        if m:
            i = int(m[1]); vinyl += [None]*(i+1-len(vinyl)); vinyl[i] = url
        m = _re.match(r"assets/audio/chapters/ch(\d+)\.mp3", rel)
        if m:
            i = int(m[1]); chap += [None]*(i+1-len(chap)); chap[i] = url
        m = _re.match(r"assets/audio/music/(\w+)\.mp3", rel)
        if m: music[m[1]] = url
        if rel.endswith("turntable.glb"): models["turntable"] = url
        if rel.endswith("toca_record.glb"): models["toca"] = url

    amap = {"covers": covers, "vinyl": vinyl, "chapterAudio": chap, "music": music, "models": models}
    inject = "<script>window.__A=" + json.dumps(amap, ensure_ascii=False) + ";</script>\n"
    html = html.replace('<script type="module">', inject + '<script type="module">', 1)

    # 3) 固定路径 -> 公网 URL
    for rel, url in sorted(mapping.items(), key=lambda kv: -len(kv[0])):
        html = html.replace(f'"{rel}"', f'"{url}"').replace(f"'{rel}'", f"'{url}'")
        html = html.replace(f"url({rel})", f"url({url})")

    # 4) 只检查“硬引用”（src=/url()），JS 里的兜底字符串不算
    left = sorted(set(_re.findall(r'(?:src="|url\(")(assets/[^"\')]+)', html)))
    return html, left

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--mode", choices=["static", "inline"], default="static")
    ap.add_argument("--map", default=None, help="inline 模式的 资源->URL 映射 JSON")
    ap.add_argument("--zip", action="store_true")
    a = ap.parse_args()
    root = pathlib.Path(a.project).expanduser().resolve()
    site = root/"site"
    dist = root/"dist"; shutil.rmtree(dist, ignore_errors=True); dist.mkdir()

    if a.mode == "static":
        shutil.copytree(site, dist/"site")
        # 调试页不交付
        for junk in ("debug.html", "armpose.html", "armpose_dbg.html", "bbox_test.html",
                     "marker_test.html", "fullmodel_test.html", "fullmodel_hide_test.html"):
            (dist/"site"/junk).unlink(missing_ok=True)
        print(f"[OK] 静态站点 -> {dist/'site'}")
        print("     预览: cd dist/site && python3 -m http.server 8899")
    else:
        if not a.map: sys.exit("[FAIL] inline 模式需要 --map assets-map.json")
        mapping = json.loads(pathlib.Path(a.map).read_text(encoding="utf-8"))
        html, left = inline((site/"index.html").read_text(encoding="utf-8"), site, mapping)
        (dist/"index-single.html").write_text(html, encoding="utf-8")
        print(f"[OK] 单文件 -> {dist/'index-single.html'}  ({len(html)/1024:.0f} KB)")
        if left:
            print("[WARN] 还有没映射的本地路径:", ", ".join(left[:8]))

    if a.zip:
        z = root/"dist.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
            for p in dist.rglob("*"):
                if p.is_file(): f.write(p, p.relative_to(dist))
        print(f"[OK] {z}  ({z.stat().st_size/1024/1024:.1f} MB)")

if __name__ == "__main__":
    main()
