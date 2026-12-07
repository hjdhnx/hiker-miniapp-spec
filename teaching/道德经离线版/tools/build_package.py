# -*- coding: utf-8 -*-
"""把「道德经离线版」装配成可导入的 .hk小程序.zip。

依赖文件（subscribe.js / $hiker.js / File.js / fileSelect.js）是道长等第三方的代码，
**不进本仓库**；本脚本从你本机的路径取，按 `md5(URL).js` 命名后打进 libs.zip。
导入 App 后 libs.zip 会被逐个拷到 root/libs/，`require` 命中缓存就不再联网
（`JSEngine.require0`：文件存在、v=0、h=-1 时直接读本地）。

用法：
    python -I teaching/道德经离线版/tools/build_package.py \
        --hiker    E:/gitwork/hiker \
        --original "E:/gitwork/hikerview/小程序/道德经.hk小程序.hkzip"

产物：
    teaching/道德经离线版/dist/道德经离线版.hk小程序.zip
    teaching/道德经离线版/DEPENDENCIES.json     （第三方依赖的 URL / md5 / sha256，可入库）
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
TITLE = "道德经离线版"
JS = "https://dr.playdreamer.cn/js/"
BASE = "hiker://files/rules/dzHouse/ruleCache/"

# URL -> (来源, 说明)。来源是你本机的相对路径，构建时读取，产物不入库。
DEPS = {
    JS + "subscribe.js": ("hiker:js/subscribe.js", "订阅层本体（ver 1.2.8，与包里 ff2772… 相同）"),
    JS + "$hiker.js": ("hiker:plugins/$hiker.js", "libs 页用的 $ 扩展（rc 命中这里的缓存）"),
    JS + "File.js": ("hiker:js/File.js", "依赖管理 / 备份用的文件操作"),
    JS + "fileSelect.js": ("hiker:js/fileSelect.js", "选择文件"),
    # 模板·Q 是内置小程序，自带 33 个页面、零外部依赖，这里不用打
    # 云盘汇影：ali.js 是它的全部逻辑；settings-ali.json 没有现成副本，ali.js 允许它为空
    "http://lficy.com:30000/mrfly/hiker-icy/raw/master/ali.js":
        ("hiker:js/ali.js", "云盘汇影（MrFly）的全部逻辑，eval(ali.js) 后调 ali.xxx()"),
    # DR / CMS 模板的 config.模板 指向的脚本（见 make_rule.py 的 initConfig 注入）
    JS + "dr.js": ("hiker:js/dr.js", "DR模板的 config.模板（DR 规则一级/二级解析）"),
    JS + "zyw.js": ("hiker:js/zyw.js", "CMS模板的 config.模板（资源网采集解析）"),
    JS + "资源网预处理.js": ("hiker:js/资源网预处理.js", "CMS 规则的 preRule 会 require 它"),
    JS + "自动模板匹配.js": ("hiker:js/自动模板匹配.js", "DR 自动匹配（detail_find_rule 里 require(config.自动匹配)）"),
    JS + "依赖检测.js": ("hiker:js/依赖检测.js", "zyw 的前置门：要求道长仓库Pro / DR模板 已装"),
}
# 原始包里已经带、且与仓库文件相同的缓存，直接沿用（省得重建）
REUSE_FROM_ORIGINAL = {
    "ff2772b45ac718fb62dff9a66f8a37af.js": JS + "subscribe.js",
}


def md5_name(url):
    return hashlib.md5(url.encode("utf-8")).hexdigest() + ".js"


def sha256(path):
    h = hashlib.sha256()
    with io.open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    with io.open(path, "rb") as f:
        return f.read()


def resolve(spec, hiker, original_dir):
    kind, rel = spec.split(":", 1)
    if kind == "hiker":
        return os.path.join(hiker, rel.replace("/", os.sep))
    if kind == "original":
        return os.path.join(original_dir, rel.replace("/", os.sep))
    raise SystemExit("未知来源类型: " + kind)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hiker", required=True, help="hiker 仓库根目录（含 js/ 与 plugins/）")
    ap.add_argument("--original", required=True, help="原始 道德经.hk小程序.hkzip")
    ap.add_argument("--no-rule", action="store_true", help="跳过 make_rule.py（rule.json 已是最新）")
    a = ap.parse_args()

    # 1. rule.json（由 make_rule.py 从原包生成）
    rule_path = os.path.join(HERE, "rule.json")
    if not a.no_rule:
        import subprocess
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "tools", "make_rule.py"), a.original])
        if r.returncode != 0:
            raise SystemExit("make_rule.py 失败")
    rule = json.loads(io.open(rule_path, encoding="utf-8").read())
    assert rule["title"] == TITLE, rule["title"]

    # 2. 解开原包，取 libs/ 里可复用的缓存
    tmp = os.path.join(HERE, ".build")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(os.path.join(tmp, "libs"))
    with zipfile.ZipFile(a.original) as z:
        if "libs.zip" in z.namelist():
            with zipfile.ZipFile(io.BytesIO(z.read("libs.zip"))) as lz:
                # 只取要复用的那几个；原包其余缓存（DR 模板、聚影、SrcJu…）与离线版无关，不带
                for n in lz.namelist():
                    if n in REUSE_FROM_ORIGINAL:
                        with lz.open(n) as src, io.open(os.path.join(tmp, "libs", n), "wb") as dst:
                            dst.write(src.read())

    # 3. 依赖：优先复用原包缓存，其次从本机取源文件并按 md5 命名
    manifest = []
    for url, (spec, note) in DEPS.items():
        name = md5_name(url)
        dst = os.path.join(tmp, "libs", name)
        if name in REUSE_FROM_ORIGINAL and os.path.exists(os.path.join(tmp, "libs", name)):
            src = os.path.join(tmp, "libs", name)
            origin = "original-package"
        else:
            src = resolve(spec, a.hiker, os.path.join(tmp, "libs"))
            if not os.path.exists(src):
                raise SystemExit("找不到依赖源文件: %s（%s）" % (src, note))
            shutil.copyfile(src, dst)
            origin = spec
        manifest.append({"url": url, "cache": name, "origin": origin, "note": note,
                         "bytes": os.path.getsize(dst), "sha256": sha256(dst)})

    # 4. libs.zip（只放 .js，平铺；导入后逐个拷到 root/libs/）
    libs_zip = os.path.join(tmp, "libs.zip")
    names = sorted(f for f in os.listdir(os.path.join(tmp, "libs")) if f.endswith(".js"))
    with zipfile.ZipFile(libs_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(os.path.join(tmp, "libs", n), n)

    # 5. data.zip（平铺；导入后落到 root/data/<标题>/，规则里用 hiker://files/data/<标题>/ 读）
    data_dir = os.path.join(HERE, "data")
    data_zip = os.path.join(tmp, "data.zip")
    data_names = sorted(os.listdir(data_dir))
    with zipfile.ZipFile(data_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for n in data_names:
            z.write(os.path.join(data_dir, n), n)

    # 6. require.json（运行时格式；file 只给「依赖管理」页展示用）
    android_libs = "/storage/emulated/0/Android/data/com.example.hikerview/files/libs/"
    req = [{"url": m["url"], "file": android_libs + m["cache"], "proxy": "",
            "accessTime": 0} for m in manifest]
    req_path = os.path.join(tmp, "require.json")
    io.open(req_path, "w", encoding="utf-8", newline="\n").write(
        json.dumps(req, ensure_ascii=False, separators=(",", ":")))

    # 7. 外层包：<标题>.hk小程序/ 嵌套结构
    dist = os.path.join(HERE, "dist")
    os.makedirs(dist, exist_ok=True)
    out = os.path.join(dist, TITLE + ".hk小程序.zip")
    inner = TITLE + ".hk小程序"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(rule_path, inner + "/rule.json")
        z.write(req_path, inner + "/require.json")
        z.write(libs_zip, inner + "/libs.zip")
        z.write(data_zip, inner + "/data.zip")

    io.open(os.path.join(HERE, "DEPENDENCIES.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps({"_about": "离线版打包的第三方依赖（不入库，构建时从本机取）。cache 名 = md5(url).js，"
                              "导入后逐个拷到 root/libs/，require 命中即不联网。",
                    "deps": manifest}, ensure_ascii=False, indent=1) + "\n")

    print("libs.zip : %d 个依赖" % len(names))
    print("data.zip : %d 个数据文件 %s" % (len(data_names), data_names))
    print("package  : %s (%d bytes)" % (out, os.path.getsize(out)))
    print("manifest : DEPENDENCIES.json")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
