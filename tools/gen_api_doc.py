#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the JS API registry (produced by parse_jsengine.py) into Markdown tables.

Usage:
    python -I gen_api_doc.py [registry.json] [-o api-tables.md]

Defaults: ../data/api-registry.json -> ../data/api-tables.md
"""

import argparse
import collections
import io
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))

# Function grouping of the 169 registered JS APIs.
GROUPS = {
    "结果回传": [
        "setResult", "setPreResult", "setHomeResult", "setSearchResult", "setStrResult",
        "setLastChapterResult", "setLastChapterRule", "setError", "error", "getResCode", "getCode",
    ],
    "网络请求": [
        "fetch", "request", "post", "postPC", "fetchPC", "postRequest", "fetchCookie",
        "bf", "batchFetch", "fc", "fetchCache", "fcbw", "fetchCodeByWebView",
        "fetchViaX5", "getFetchViaX5Error", "getX5PageHtml", "ewr", "executeWebRule",
        "buildUrl", "joinUrl", "getIP", "ipping", "isShorthand", "startProxyServer",
    ],
    "DOM解析": [
        "pd", "pdfh", "pdfa", "_pd", "_pdfh", "_pdfa", "_pdfl", "_findItem",
        "_findItemsByCls", "xpath", "xpa", "xpathArray", "parseDom",
        "parseDomForHtml", "parseDomForArray",
    ],
    "存储变量": [
        "getVar", "putVar", "putVar2", "clearVar", "getMyVar", "putMyVar", "clearMyVar",
        "listMyVarKeys", "getItem", "setItem", "clearItem", "deleteItem", "updateItem",
        "deleteItemByCls", "addItemAfter", "addItemBefore", "getPublicItem",
        "setPublicItem", "clearPublicItem", "cacheCode0",
    ],
    "文件": [
        "readFile", "saveFile", "writeFile", "writeHexFile", "deleteFile", "fileExist",
        "exist", "getPath", "copyFiles", "downloadFile", "saveImage", "createQRCode",
        "createQRCodeToFile", "closeMe", "decodeImg", "hjImgBatchLoad", "hjImgCacheHit",
        "hjImgDecode", "hjImgLoad", "loadImg",
    ],
    "UI交互": [
        "toast", "confirm", "showSelectOptions", "copy", "log", "showLoading", "hideLoading",
        "refresh", "refreshPage", "setPageTitle", "getPageTitle", "setPagePicUrl",
        "setPageParams", "setPageReverse", "back", "backToHome", "startQRScanPage",
        "openAppIntent", "shareDirectory", "sharePaste", "publishRule", "getPastes",
        "parsePaste", "searchContains", "registerTask", "unRegisterTask", "listen",
        "addListener", "refreshX5WebView", "refreshX5Desc", "refreshVideoSource",
        "refreshVideoUrl", "refreshReadData", "getLastRules", "getRuleCount", "getHome",
        "getHomeSub", "hasHomeSub", "getParam", "getUrl", "getSearchMode", "setSearchMode",
        "getAppVersion", "getCpuAbi", "getCurrentActivity", "getJsPlugin",
        "getJsLazyPlugin", "checkPrivacyPassword", "getPrivacyPasswordLen", "isLogin",
        "getUaObject", "getColTypes", "getEpubChapters", "getEpubContent0", "getEpubMetadata",
    ],
    "加密编码": [
        "md5", "base64Decode", "base64Encode", "aesDecode", "aesEncode", "rsaEncrypt",
        "rsaDecrypt", "decodeStr", "encodeStr", "hexToBase64", "hexToBytes",
        "getCryptoJS", "toCorrectJSONString", "justTestSign",
    ],
    "媒体": [
        "cacheM3u8", "batchCacheM3u8", "bcm", "fixM3u8", "proxyClearM3u8",
        "isVideoOrMusic", "png2Ts", "initChaquopy",
    ],
    "模块加载": [
        "require", "requireCache", "rc", "requireDownload", "evalPrivateJS",
        "getPrivateJS", "syncExecute", "be", "batchExecute", "loadJavaClass", "findJavaClass",
    ],
    "系统集成": [
        "registerDNS", "buildWebDav", "addWebProxyRule", "removeWebProxyRule",
        "refreshWebProxyRule",
    ],
}
ORDER = list(GROUPS) + ["其他"]


def bucket(name):
    for group, names in GROUPS.items():
        if name in names:
            return group
    return "其他"


def param_text(p):
    s = p["js"]
    if p.get("defaultValue"):
        s += "=" + p["defaultValue"]
    elif p.get("defaultInt") is not None:
        s += "=" + str(p["defaultInt"])
    return s


def render(registry_path):
    with io.open(registry_path, encoding="utf-8") as f:
        records = json.load(f)

    by_group = collections.defaultdict(list)
    for r in records:
        by_group[bucket(r["jsName"])].append(r)

    out = []
    a = out.append
    a("# JS API 注册表（自动生成）")
    a("")
    a("> 由 `tools/parse_jsengine.py` 从反编译的 `JSEngine.java` 提取，"
      "`tools/gen_api_doc.py` 渲染。")
    a("> 共 **%d** 个注册方法 / **%d** 个不重复 JS 名。" % (
        len(records), len({r["jsName"] for r in records})))
    a("")
    a("> 参数列只列**用户可见**参数（已剔除隐形注入）。`=x` 表示默认值。")
    a("")

    rt = collections.Counter(r["returnType"] for r in records)
    a("## 返回类型分布")
    a("")
    a("| ReturnType | 数量 |")
    a("|---|---|")
    for k in ("VOID", "STRING", "JSON", "OBJECT", "BOOL", "Num"):
        if rt.get(k):
            a("| `%s` | %d |" % (k, rt[k]))
    a("")

    for idx, group in enumerate(ORDER, 1):
        items = by_group.get(group)
        if not items:
            continue
        a("## %d. %s（%d）" % (idx, group, len(items)))
        a("")
        a("| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |")
        a("|---|---|---|---|---|")
        for r in sorted(items, key=lambda x: x["jsName"]):
            visible = [p for p in r["params"] if not p.get("injected")]
            ps = ", ".join(param_text(p) for p in visible) or "—"
            jn = r["javaName"] if r["javaName"] != r["jsName"] else "—"
            a("| `%s` | %s | %s | %s | %d |" % (
                r["jsName"], jn, ps, r["returnType"], r["line"]))
        a("")

    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "registry",
        nargs="?",
        default=os.path.join(BASE, "..", "data", "api-registry.json"),
    )
    ap.add_argument(
        "-o", "--out", default=os.path.join(BASE, "..", "data", "api-tables.md")
    )
    args = ap.parse_args(argv)

    if not os.path.exists(args.registry):
        print("error: registry not found: %s" % args.registry, file=sys.stderr)
        return 2

    md = render(args.registry)
    with io.open(args.out, "w", encoding="utf-8") as f:
        f.write(md)
    print("wrote %s (%d chars)" % (args.out, len(md)))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
