#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the JS API registry + semantics into every table the docs show.

Usage (from anywhere; paths default to this repo):

    python -I tools/gen_api_doc.py            # regenerate everything
    python -I tools/gen_api_doc.py --check    # exit 1 if anything is stale

Inputs
    data/api-registry.json   machine-extracted signatures (tools/parse_jsengine.py)
    data/api-semantics.json  hand-curated groups + per-API semantics

Outputs
    data/api-tables.md                  compact index (one row per API)
    docs/05-JS运行时与API规范.md        generated blocks between HTML markers
    docs/11-API语义详解.md              whole file (per-API detail, anchors api-<javaName>)

Why one tool for all of it: the API grouping used to live in three places
(two generators and a hand-written table) and they disagreed.  The grouping
and the wording now come from api-semantics.json only, so "网络请求" means the
same 17 APIs wherever the name appears.

Generated blocks are delimited by

    <!-- BEGIN GENERATED:<name> -->   ...   <!-- END GENERATED:<name> -->

Anything outside the markers is hand-written and never touched.
"""

import argparse
import io
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(BASE, "data", "api-registry.json")
SEMANTICS = os.path.join(BASE, "data", "api-semantics.json")
TABLES_MD = os.path.join(BASE, "data", "api-tables.md")
DOC05 = os.path.join(BASE, "docs", "05-JS运行时与API规范.md")
DOC11 = os.path.join(BASE, "docs", "11-API语义详解.md")

BEGIN = "<!-- BEGIN GENERATED:%s -->"
END = "<!-- END GENERATED:%s -->"

INJECT_TARGET = {
    "ruleTitleKey": "MY_TICKET",
    "ruleKey": "MY_RULE",
    "callbackKey": "CALLBACK_KEY",
    "evalKey": "eval",
    "urlKey": "MY_URL（`paramN || MY_URL` 兜底）",
    "typeKey": "MY_TYPE",
    "dirKey": "MY_DIR（`paramN || MY_DIR` 兜底）",
}
FORCED = {"ruleTitleKey", "ruleKey", "callbackKey", "evalKey", "typeKey"}


# ---------------------------------------------------------------- helpers

def load():
    reg = json.load(io.open(REGISTRY, encoding="utf-8"))
    sem = json.load(io.open(SEMANTICS, encoding="utf-8"))
    return reg, sem


MOD_ONLY = set(json.load(io.open(os.path.join(BASE, "data", "official-apk.json"), encoding="utf-8"))["notInOfficialApk"])
MOD_TAG = "⚠改造包"      # 只存在于第三方改造包、官方 APK 没有的方法（见 docs/05 §0.4–§0.5）


def visible_params(r):
    return [p for p in r["params"] if not p.get("injected")]


def param_text(p):
    s = p["js"]
    if p.get("defaultValue"):
        return s + "=" + p["defaultValue"]
    if p.get("defaultInt") is not None:
        return s + "=" + str(p["defaultInt"])
    return s


def signature(r):
    ps = ", ".join(param_text(p) for p in visible_params(r))
    return "`%s(%s)`" % (r["javaName"], ps)


def js_names(r):
    """JS 可见名：Java 名 + alias（两者同时存在，alias 是追加）。"""
    names = [r["javaName"]]
    if r["alias"]:
        names.append(r["alias"])
    return names


def by_group(reg, sem):
    out = [(g["id"], g["name"], []) for g in sem["groups"]]
    idx = {gid: i for i, (gid, _, _) in enumerate(out)}
    for r in sorted(reg, key=lambda x: x["line"]):
        a = sem["apis"][r["javaName"]]
        out[idx[a["group"]]][2].append(r)
    return out


def anchor(java_name):
    return "api-" + java_name


def visible_names(reg):
    """去重后的 JS 可见名。169 个 Java 名 + 16 个净新增 alias = 185。

    声明数（189）和可见名数（185）不是一回事：20 个 alias 声明里有 3 个与自身
    Java 名同名（冗余），refresh 被声明两次（后者生效）。
    """
    return sorted({n for r in reg for n in js_names(r)})


# ---------------------------------------------------------------- renderers

def render_api_index(reg, sem):
    L = []
    A = L.append
    A("> 本节由 `tools/gen_api_doc.py` 从 `data/api-registry.json` + `data/api-semantics.json` 生成，**勿手改**。")
    A("> 分组是唯一权威分组（`api-semantics.json` 的 `groups`）。每条 API 的返回结构、选项键、坑，见 [`11-API语义详解.md`](./11-API语义详解.md)。")
    A("")
    A("参数列只列**用户可见**参数（已剔除隐形注入）；`=x` 是默认值。`L` 是 `JSEngine.java` 的行号。"
      "带「%s」的 %d 个方法只存在于第三方改造包，官方 APK 没有（[`05` §0.5](#05-官方-apk-与改造包-apk-的对照)）。" % (MOD_TAG, len(MOD_ONLY)))
    A("")
    total = len(reg)
    A("合计 **%d** 个方法、**%d** 个 JS 可见名（Java 名 + 净新增 alias；`refresh` 冲突见 §0.2）。" % (total, len(visible_names(reg))))
    A("")
    A("| 组 | 名称 | 数量 |")
    A("|---|---|---|")
    for gid, gname, items in by_group(reg, sem):
        A("| %s | [%s](#%s) | %d |" % (gid, gname, gid.lower(), len(items)))
    A("")
    for n, (gid, gname, items) in enumerate(by_group(reg, sem), 1):
        A('<a id="%s"></a>' % gid.lower())
        A("")
        A("### 7.%d %s（%s，%d）" % (n, gname, gid, len(items)))
        A("")
        A("| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |")
        A("|---|---|---|---|---|---|")
        for r in items:
            a = sem["apis"][r["javaName"]]
            jn = "、".join("`%s`" % x for x in js_names(r))
            ps = ", ".join(param_text(p) for p in visible_params(r)) or "—"
            mark = " %s" % MOD_TAG if r["javaName"] in MOD_ONLY else ""
            A("| `%s`%s | %s | %s | %s | %s | L%d |" % (
                r["javaName"], mark, jn, ps, r["returnType"], a["summary"].replace("|", "\\|"), r["line"]))
        A("")
    return "\n".join(L)


def render_stats(reg):
    L = []
    A = L.append
    A("#### 隐形注入参数使用频次")
    A("")
    A("| 注入键 | 注入目标 | 出现次数 | 强制覆盖？ |")
    A("|---|---|---|---|")
    keys = ["ruleTitleKey", "ruleKey", "callbackKey", "evalKey", "urlKey", "typeKey", "dirKey"]
    for k in keys:
        n = sum(1 for r in reg for p in r["params"] if p.get("hasAnn") and p["js"] == k)
        A("| `%s` | %s | %d | %s |" % (k, INJECT_TARGET[k], n, "是" if k in FORCED else "否（`||` 兜底）"))
    A("")
    A("#### 带默认值的参数")
    A("")
    A("| API | 参数 | 默认值 | 生成的语句 |")
    A("|---|---|---|---|")
    for r in sorted(reg, key=lambda x: x["line"]):
        for i, p in enumerate(r["params"]):
            if not p.get("hasAnn"):
                continue
            var = "param%d" % i
            if p.get("defaultValue"):
                A("| `%s` | `%s` | `%s` | `%s = %s \\|\\| \"%s\"` |" % (
                    r["javaName"], p["js"], p["defaultValue"], var, var, p["defaultValue"]))
            if p.get("defaultInt") is not None and p["defaultInt"] >= 0:
                A("| `%s` | `%s` | `%d` | `%s = %s != null ? %s : %d` |" % (
                    r["javaName"], p["js"], p["defaultInt"], var, var, var, p["defaultInt"]))
    A("")
    return "\n".join(L)


def render_appendix_a(reg, sem):
    L = []
    A = L.append
    A("#### 附录 A：全量注册表（按源码行号）")
    A("")
    A("列含义：`#` 序号、Java 名、JS 可见名、返回类型、可见参数（已剔除隐形注入）、组、行。")
    A("")
    A("| # | Java 名 | JS 可见名 | Ret | 可见参数 | 组 | 行 |")
    A("|---|---|---|---|---|---|---|")
    gname = {g["id"]: g["name"] for g in sem["groups"]}
    for i, r in enumerate(sorted(reg, key=lambda x: x["line"]), 1):
        ps = ", ".join(param_text(p) for p in visible_params(r)) or "—"
        A("| %d | [`%s`](./11-API语义详解.md#%s) | %s | %s | %s | %s | L%d |" % (
            i, r["javaName"], anchor(r["javaName"]),
            "、".join("`%s`" % x for x in js_names(r)), r["returnType"], ps,
            gname[sem["apis"][r["javaName"]]["group"]], r["line"]))
    A("")
    return "\n".join(L)


def render_appendix_b(reg, sem):
    L = []
    A = L.append
    A("#### 附录 B：JS 端名字索引（字母序）")
    A("")
    gname = {g["id"]: g["name"] for g in sem["groups"]}
    rows = []
    for r in reg:
        for n in js_names(r):
            rows.append((n, r))
    rows.sort(key=lambda x: (x[0].lower(), x[0]))
    A("| JS 名 | 指向 | 组 |")
    A("|---|---|---|")
    for n, r in rows:
        target = "`%s`" % r["javaName"]
        if n != r["javaName"]:
            target += "（alias）"
        if n == "refresh":
            target = "`setPageReverse`（生效）；`refreshPage` 的同名 alias 被覆盖"
        A("| `%s` | %s | %s |" % (n, target, gname[sem["apis"][r["javaName"]]["group"]]))
    A("")
    return "\n".join(L)


def render_tables_md(reg, sem):
    L = []
    A = L.append
    A("# JS API 注册表（自动生成）")
    A("")
    A("> 由 `tools/gen_api_doc.py` 从 `data/api-registry.json` + `data/api-semantics.json` 生成，勿手改。")
    A("> 逐条的返回结构 / 选项键 / 坑见 [`../docs/11-API语义详解.md`](../docs/11-API语义详解.md)。")
    A("")
    A("共 **%d** 个方法、**%d** 个 JS 可见名、**%d** 个组。" % (len(reg), len(visible_names(reg)), len(sem["groups"])))
    A("")
    for gid, gname, items in by_group(reg, sem):
        A("## %s %s（%d）" % (gid, gname, len(items)))
        A("")
        A("| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |")
        A("|---|---|---|---|---|---|")
        for r in items:
            a = sem["apis"][r["javaName"]]
            A("| `%s` | %s | %s | %s | %s | L%d |" % (
                r["javaName"], "、".join("`%s`" % x for x in js_names(r)),
                ", ".join(param_text(p) for p in visible_params(r)) or "—",
                r["returnType"], a["summary"].replace("|", "\\|"), r["line"]))
        A("")
    return "\n".join(L)


def render_doc11(reg, sem):
    L = []
    A = L.append
    A("# API 语义详解（11）")
    A("")
    A("> **本文件整体由 `tools/gen_api_doc.py` 从 `data/api-semantics.json` 生成，勿手改。** 要修正某条语义，改那个 JSON 再重新生成。")
    A("> 上游：[`05-JS运行时与API规范.md`](./05-JS运行时与API规范.md)（运行时、拼装协议、类型语义）。")
    A("> 行号 `L<nnn>` 指 **改造包 8.83-safe10** 反编译产物 `JSEngine.java`。拿不准时回读那一行。")
    A("> 带「%s」的 %d 个方法只存在于第三方改造包，官方 APK 没有（[`05`](./05-JS运行时与API规范.md) §0.5）。" % (MOD_TAG, len(MOD_ONLY)))
    A("")
    A("## 怎么查")
    A("")
    A("| 你想知道 | 看哪里 |")
    A("|---|---|")
    A("| 某个 API 做什么、返回什么、有什么坑 | 本文件对应小节（锚点 `api-<Java 名>`） |")
    A("| 全部 API 的一行式总表 | [`05`](./05-JS运行时与API规范.md) §7 |")
    A("| 机器可读的同一份内容 | `data/api-semantics.json`（`apis` → 以 Java 名为键） |")
    A("| 签名、参数注解、行号（机器提取） | `data/api-registry.json` |")
    A("| 必须逐字一致的常量（UA、固定密钥、col_type 导出表） | 本文末尾「常量」一节 |")
    A("")
    A("每个 API 的入口签名都是 `Java 名(可见参数)`；**Java 名与 alias 同时可见**（[`05`](./05-JS运行时与API规范.md) §0.1）。")
    A("隐形注入参数不在签名里列出——它们由运行时填入，JS 调用者看不到也传不了（[`05`](./05-JS运行时与API规范.md) §5）。")
    A("")
    A("## 目录")
    A("")
    A("| 组 | 名称 | 数量 |")
    A("|---|---|---|")
    for gid, gname, items in by_group(reg, sem):
        A("| %s | [%s](#%s) | %d |" % (gid, gname, gid.lower(), len(items)))
    A("")
    for gid, gname, items in by_group(reg, sem):
        A('<a id="%s"></a>' % gid.lower())
        A("")
        A("## %s %s（%d）" % (gid, gname, len(items)))
        A("")
        A(" ".join("[`%s`](#%s)%s" % (r["javaName"], anchor(r["javaName"]), MOD_TAG if r["javaName"] in MOD_ONLY else "") for r in items))
        A("")
        for r in items:
            a = sem["apis"][r["javaName"]]
            A('<a id="%s"></a>' % anchor(r["javaName"]))
            A("")
            names = js_names(r)
            alias = "" if len(names) == 1 else "　alias：`%s`" % names[1]
            if r["javaName"] == "refreshPage":
                alias = "　alias：`refresh`（**被 `setPageReverse` 覆盖**，见 [05 §0.2](./05-JS运行时与API规范.md)）"
            A("### `%s`（L%d）%s" % (r["javaName"], r["line"], "　" + MOD_TAG if r["javaName"] in MOD_ONLY else ""))
            A("")
            A("- 签名：%s　返回类型：%s%s" % (signature(r), r["returnType"], alias))
            if r["javaName"] in MOD_ONLY:
                A("- 来源：**改造包专有**。官方 APK 的 `JSEngine` 没有这个方法（[`05`](./05-JS运行时与API规范.md) §0.5，`data/official-apk.json`）")
            A("- 语义：%s" % a["summary"])
            if a["returns"]:
                A("- 返回：%s" % a["returns"])
            A("- 细节：")
            for n in a["notes"]:
                A("  - %s" % n)
            if a["opts"]:
                A("- 参数对象里的键：")
                A("")
                A("  | 键 | 含义 |")
                A("  |---|---|")
                for k, v in a["opts"].items():
                    A("  | `%s` | %s |" % (k, v.replace("|", "\\|")))
                A("")
            if a["deps"]:
                A("- 依赖的平台 / 第三方设施：%s" % "、".join("`%s`" % d for d in a["deps"]))
            A("")
    A("## 常量（必须逐字一致）")
    A("")
    c = sem["constants"]
    A("| 键 | 值 |")
    A("|---|---|")
    A("| `uaMobile` | `%s` |" % c["uaMobile"])
    A("| `uaPc` | `%s` |" % c["uaPc"])
    A("| `aesDefaultKey` | `%s` |" % c["aesDefaultKey"])
    A("")
    A("`getColTypes()` 导出的 %d 个 col_type（声明序；57 个常量剔除 `header`、`footer`）：" % len(c["colTypesExported"]))
    A("")
    A("```")
    for i in range(0, len(c["colTypesExported"]), 9):
        A(" ".join(c["colTypesExported"][i:i + 9]))
    A("```")
    A("")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- writing

def replace_block_text(text, name, body):
    """Return `text` with the content between the GENERATED markers `name` replaced."""
    b, e = BEGIN % name, END % name
    if b not in text or e not in text:
        raise SystemExit("docs/05 缺少生成块标记 %s / %s" % (b, e))
    i, j = text.index(b) + len(b), text.index(e)
    return text[:i] + "\n" + body.rstrip("\n") + "\n\n" + text[j:]


def build(reg, sem):
    """Return {path: text} for every output."""
    t = io.open(DOC05, encoding="utf-8").read()
    for name, body in (
        ("api-index", render_api_index(reg, sem)),
        ("stats", render_stats(reg)),
        ("registry-by-line", render_appendix_a(reg, sem)),
        ("name-index", render_appendix_b(reg, sem)),
    ):
        t = replace_block_text(t, name, body)
    return {
        TABLES_MD: render_tables_md(reg, sem),
        DOC11: render_doc11(reg, sem),
        DOC05: t,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="只检查是否有未重新生成的文件")
    args = ap.parse_args(argv)
    reg, sem = load()
    out = build(reg, sem)
    stale = []
    for path, text in out.items():
        cur = io.open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if cur != text:
            stale.append(path)
            if not args.check:
                with io.open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
    for path in out:
        rel = os.path.relpath(path, BASE).replace("\\", "/")
        print("%s %s" % ("STALE" if path in stale else "ok   ", rel))
    if args.check and stale:
        print("有 %d 个文件未重新生成，先跑：python -I tools/gen_api_doc.py" % len(stale), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
