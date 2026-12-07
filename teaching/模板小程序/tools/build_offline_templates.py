# -*- coding: utf-8 -*-
"""把「模板·Q / DR模板 / CMS模板 / 云盘汇影 / 道长仓库Pro」做成独立可导入的离线版。

    python -I teaching/模板小程序/tools/build_offline_templates.py --hiker E:/gitwork/hiker

每个产物 = 原包 + 补齐的依赖（按 md5(URL).js 打进 libs.zip）+ 必要的离线改写：

| 小程序 | 原包自带 | 要补的依赖 | 改写 |
|---|---|---|---|
| 模板·Q | 自包含，零依赖 | 无 | 无 |
| DR模板 | 5 个 | `dr.js` | 无（`config.模板` 由 DR 规则的 preRule 设，缓存已就位） |
| CMS模板 | 1 个 | `资源网预处理.js`、`zyw.js`、`依赖检测.js` | 无 |
| 云盘汇影 | 0 个 | `ali.js` | 无（`settings-ali.json` 缺，ali.js 允许为空） |
| 道长仓库Pro | 4 个 | `fileSelect.js`、`sub.js`、`subscribe.js` | 无 |

产物在 `teaching/模板小程序/dist/`（不入库）。第三方依赖从 `--hiker` 指定的仓库取，只记进 `DEPENDENCIES.json`。
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = "https://dr.playdreamer.cn/js/"
LIBS = "https://dr.playdreamer.cn/libs/"

# 每个小程序要补齐的依赖：URL -> hiker 仓库里的相对路径
EXTRA = {
    "模板·Q": {},
    "DR模板": {
        JS + "dr.js": "js/dr.js",
    },
    "CMS模板": {
        JS + "资源网预处理.js": "js/资源网预处理.js",
        JS + "zyw.js": "js/zyw.js",
        JS + "依赖检测.js": "js/依赖检测.js",
    },
    "云盘汇影": {
        "http://lficy.com:30000/mrfly/hiker-icy/raw/master/ali.js": "js/ali.js",
    },
    "道长仓库Pro": {
        LIBS + "fileSelect.js": "js/fileSelect.js",
        LIBS + "sub.js": "libs/sub.js",
        JS + "subscribe.js": "js/subscribe.js",
    },
}


def md5_name(url):
    return hashlib.md5(url.encode("utf-8")).hexdigest() + ".js"


def sha256(path):
    h = hashlib.sha256()
    with io.open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hiker", required=True, help="hiker 仓库根目录")
    a = ap.parse_args()

    dist = os.path.join(HERE, "dist")
    shutil.rmtree(dist, ignore_errors=True)
    os.makedirs(dist)
    manifest = []

    for title, extra in EXTRA.items():
        src = os.path.join(HERE, title + ".hk小程序.hkzip")
        if not os.path.exists(src):
            raise SystemExit("缺原包：%s" % src)
        tmp = os.path.join(dist, "." + title)
        os.makedirs(os.path.join(tmp, "libs"))

        with zipfile.ZipFile(src) as z:
            rule = z.read("rule.json")
            inner_libs = {}
            if "libs.zip" in z.namelist():
                with zipfile.ZipFile(io.BytesIO(z.read("libs.zip"))) as lz:
                    for n in lz.namelist():
                        inner_libs[n] = lz.read(n)
        # 原包自带的依赖原样保留
        for n, b in inner_libs.items():
            io.open(os.path.join(tmp, "libs", n), "wb").write(b)

        deps = []
        for url, rel in extra.items():
            name = md5_name(url)
            p = os.path.join(a.hiker, rel.replace("/", os.sep))
            if not os.path.exists(p):
                raise SystemExit("缺依赖源文件：%s（%s）" % (p, url))
            if name not in inner_libs:          # 原包已有就不覆盖
                shutil.copyfile(p, os.path.join(tmp, "libs", name))
            deps.append({"url": url, "cache": name, "bytes": os.path.getsize(p),
                         "sha256": sha256(p)})

        libs_zip = os.path.join(tmp, "libs.zip")
        names = sorted(f for f in os.listdir(os.path.join(tmp, "libs")) if f.endswith(".js"))
        with zipfile.ZipFile(libs_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for n in names:
                z.write(os.path.join(tmp, "libs", n), n)

        # require.json：运行时格式（依赖管理页展示用）
        android = "/storage/emulated/0/Android/data/com.example.hikerview/files/libs/"
        req = [{"url": d["url"], "file": android + d["cache"], "proxy": "", "accessTime": 0}
               for d in deps] if deps else []
        req_path = os.path.join(tmp, "require.json")
        io.open(req_path, "w", encoding="utf-8", newline="\n").write(
            json.dumps(req, ensure_ascii=False, separators=(",", ":")))

        rule_path = os.path.join(tmp, "rule.json")
        io.open(rule_path, "wb").write(rule)

        out = os.path.join(dist, title + ".hk小程序.zip")
        inner = title + ".hk小程序"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(rule_path, inner + "/rule.json")
            if req:
                z.write(req_path, inner + "/require.json")
            z.write(libs_zip, inner + "/libs.zip")
        manifest.append({"title": title, "package": os.path.basename(out),
                         "bytes": os.path.getsize(out), "deps": deps,
                         "libs": len(names)})
        print("%-12s %7d bytes  libs %2d  %s" % (title, os.path.getsize(out), len(names),
                                                 "、".join(d["cache"][:8] for d in deps) or "自带即全"))
        shutil.rmtree(tmp, ignore_errors=True)

    io.open(os.path.join(HERE, "DEPENDENCIES.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps({"_about": "模板小程序的离线打包记录：每个包补了哪些依赖（不入库，构建时从 hiker 仓库取）。"
                              "cache 名 = md5(url).js，导入后拷到 root/libs/，require 命中即不联网。",
                    "packages": manifest}, ensure_ascii=False, indent=1) + "\n")
    print("\n→ teaching/模板小程序/dist/  与  DEPENDENCIES.json")


if __name__ == "__main__":
    main()
