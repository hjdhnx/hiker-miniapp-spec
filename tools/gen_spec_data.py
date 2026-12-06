#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the non-API data files into the spec docs (generated blocks).

Usage (from anywhere):   python -I tools/gen_spec_data.py [--check]

Inputs (data/)
    invariants.json       17 invariants          -> docs/00 §7
    col-types.json        57 col_types           -> docs/04 §2
    script-assembly.json  preamble protocol      -> docs/05 §3
    injected-globals.json 27 globals + 7 keys    -> docs/05 §4, §5
    api-registry.json     (counts for §5)

Blocks sit between <!-- BEGIN GENERATED:<name> --> and <!-- END GENERATED:<name> -->;
everything outside the markers is hand-written and never touched.
API tables (docs/05 §7 / §12, docs/11, data/api-tables.md) come from gen_api_doc.py.
"""

import argparse
import io
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data(name):
    return json.load(io.open(os.path.join(BASE, "data", name), encoding="utf-8"))


def doc(name):
    return os.path.join(BASE, "docs", name)


DOC00 = doc("00-设计理念与总纲.md")
DOC04 = doc("04-渲染协议.md")
DOC05 = doc("05-JS运行时与API规范.md")
BEGIN = "<!-- BEGIN GENERATED:%s -->"
END = "<!-- END GENERATED:%s -->"

DOC_FILE = {"00": "00-设计理念与总纲.md", "01": "01-架构与运行时.md", "02": "02-数据契约.md",
            "03": "03-URL协议与路由规范.md", "04": "04-渲染协议.md", "05": "05-JS运行时与API规范.md",
            "06": "06-解析器规范.md", "07": "07-分发与打包格式.md", "08": "08-复刻实施指南.md",
            "09": "09-扩展运行时.md", "10": "10-可复刻性自检.md", "11": "11-API语义详解.md"}

CIRCLED = "①②③④⑤⑥⑦⑧⑨"


def link(ref):
    """'02 §2.2' -> markdown link to the doc (section kept as visible text)."""
    num, _, sec = ref.partition(" ")
    return "[%s](./%s)" % (ref, DOC_FILE[num]) if num in DOC_FILE else ref


# ---------------------------------------------------------------- renderers

def render_invariants(inv):
    L = []
    A = L.append
    A("> 本表由 `tools/gen_spec_data.py` 从 `data/invariants.json` 生成，**勿手改**。ID（`INV-01`…`INV-17`）稳定不变，")
    A("> 供追溯矩阵、测试用例、代码审查引用。源码级出处（类名 / 行号）在 JSON 的 `evidence.source` 里。")
    A("")
    A("| ID | 不变量 | 违反后果 | 规格出处 |")
    A("|---|---|---|---|")
    for it in inv["invariants"]:
        A("| `%s` | %s | %s | %s |" % (
            it["id"], it["statement"].replace("|", "\\|"), it["violation"],
            "、".join(link(s) for s in it["evidence"]["spec"])))
    A("")
    return "\n".join(L)


def render_col_types(ct):
    L = []
    A = L.append
    A("> 本节由 `tools/gen_spec_data.py` 从 `data/col-types.json` 生成，**勿手改**。")
    A("> 参数格式：`itemType / span(竖) / span(横) / leftRight`；栅格总宽固定 **%d**。" % ct["grid"]["total"])
    A("")
    exported = sum(1 for c in ct["categories"] for t in c["types"] if t["exportedByGetColTypes"])
    A("- 常量共 **57** 个（含 `header`、`footer`）；`getColTypes()` 导出 **%d** 个。" % exported)
    A("- 未知 / 非法 / 缺省的 col_type 一律回落 **`%s`**（[`INV-10`](./00-设计理念与总纲.md)）；结果项 `pic == \"*\"` 时按 `%s` 渲染（`INV-11`）。" % (
        ct["grid"]["default"], ct["grid"]["defaultWhenPicIsStar"]))
    c = ct["custom"]
    A("- 另有静态常量 **`custom`**（itemType %d，span %d/%d）：不在枚举 `values()` 里，`getColTypes()` 取不到，`getByCode(\"custom\")` 回落 `%s`。" % (
        c["itemType"], c["spanPortrait"], c["spanLand"], c["getByCodeFallsBackTo"]))
    A("- 「聚合」列：`row` = 相邻同类的连续项并成一行；`pair` = 恰好连续 2 个合成一张大图；`dense` = 连续 ≥4 个换更密的布局（span 不变）；见 §4。")
    A("")
    for i, cat in enumerate(ct["categories"], 1):
        A("### 2.%d %s（%d）" % (i, cat["name"], len(cat["types"])))
        A("")
        A("| code | itemType | 竖 | 横 | LR | 聚合 | 结构 / 说明 |")
        A("|---|---|---|---|---|---|---|")
        for t in cat["types"]:
            A("| `%s` | %d | %d | %d | %d | %s | %s |" % (
                t["code"], t["itemType"], t["spanPortrait"], t["spanLand"], t["leftRight"],
                t["grouping"], t["desc"].replace("|", "\\|")))
        A("")
    return "\n".join(L)


def render_assembly(asm):
    L = []
    A = L.append
    A("> 本节由 `tools/gen_spec_data.py` 从 `data/script-assembly.json` 生成，**勿手改**。")
    A("> 每个入口列出前导代码的**拼接顺序**（自上而下）与对应用户脚本；行号是 `JSEngine.java` 里拼装语句的位置。")
    A("")
    for i, e in enumerate(asm["entries"], 1):
        A("#### 3.%d %s（`%s`，L%d）— `%s`" % (i, e["name"], e["method"], e["line"], e["id"]))
        A("")
        A("```js")
        for k, s in enumerate(e["steps"]):
            st = asm["steps"][s]
            body = st["js"]
            if s == "type":
                body = body.replace("'<type>'", "'%s'" % e["myType"])  # 显示该入口的实际值
            A("// %s %s" % (CIRCLED[k], st["call"]))
            for ln in body.split("\n"):
                if ln.startswith("[const _displayName"):
                    continue  # 可选行，在条目下方的注释里说明
                A(ln)
        A("// %s 用户脚本：%s" % (CIRCLED[len(e["steps"])], e["code"]))
        A("```")
        A("")
        if e["myType"]:
            A("- `MY_TYPE` = `'%s'`" % e["myType"])
        for n in e["notes"]:
            A("- %s" % n)
        if "rule" in e["steps"]:
            A("- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）")
        A("")
    A("#### 3.%d 收尾处理" % (len(asm["entries"]) + 1))
    A("")
    for p in asm["postProcessing"]:
        A("- **%s**（%s）：%s" % (p["name"], p["source"], p["what"]))
    r = asm["evalJsResult"]
    A("- **`evalJS` 的返回值**（%s）：%s" % (r["source"], "；".join(r["what"])))
    f = asm["myRuleFilter"]
    A("- **`MY_RULE` 的过滤**（%s）：不包含 %s。" % (f["source"], "、".join("`%s`" % x for x in f["excluded"])))
    A("- **`allFunctions` 的开头**：%s" % asm["allFunctionsHead"])
    A("")
    return "\n".join(L)


def render_globals(g):
    L = []
    A = L.append
    A("> 本表由 `tools/gen_spec_data.py` 从 `data/injected-globals.json` 生成，**勿手改**。共 **%d** 个名字（成对的如 `MOBILE_UA` / `PC_UA` 各算一个）。" % len(g["globals"]))
    A("")
    A("| 变量 | 类型 | 注入时机 | 语义 |")
    A("|---|---|---|---|")
    for it in g["globals"]:
        A("| `%s` | %s | %s | %s |" % (it["name"], it["type"], it["when"], it["meaning"].replace("|", "\\|")))
    A("")
    A("作用域里另有几个非 `MY_` 命名的对象（`evalJS` 求值前放入，%s）：" % g["scopeObjects"]["_about"])
    A("")
    A("| 名字 | 是什么 |")
    A("|---|---|")
    for k, v in g["scopeObjects"]["objects"].items():
        A("| `%s` | %s |" % (k, v))
    A("")
    A("**负清单**（不存在，别造）：%s。" % "；".join("`%s` %s" % (k, v) for k, v in g["notExisting"].items()))
    A("")
    return "\n".join(L)


def render_inject_keys(g, reg):
    L = []
    A = L.append
    A("> 本表由 `tools/gen_spec_data.py` 生成（键与注入目标来自 `data/injected-globals.json`，出现次数由 `api-registry.json` 统计），**勿手改**。")
    A("")
    A("| 注入键（`@Parameter` 的 value） | 注入目标 | 出现次数 | 生成的语句 |")
    A("|---|---|---|---|")
    for k in g["hiddenInjectKeys"]:
        n = sum(1 for r in reg for p in r["params"] if p.get("hasAnn") and p["js"] == k["key"])
        A("| `%s` | `%s` | %d | `%s` |" % (k["key"], k["target"], n, k["js"]))
    total = sum(1 for r in reg for p in r["params"] if p.get("injected"))
    A("")
    A("合计 **%d** 处。「强制」的 5 个键无条件覆盖；`urlKey` / `dirKey` 用 `||` 兜底（调用方显式传了值就用传的）。" % total)
    A("")
    return "\n".join(L)


# ---------------------------------------------------------------- writing

def replace_block(text, name, body):
    b, e = BEGIN % name, END % name
    if b not in text or e not in text:
        raise SystemExit("缺少生成块标记 %s / %s" % (b, e))
    i, j = text.index(b) + len(b), text.index(e)
    return text[:i] + "\n" + body.rstrip("\n") + "\n\n" + text[j:]


def build():
    reg = json.load(io.open(os.path.join(BASE, "data", "api-registry.json"), encoding="utf-8"))
    g = data("injected-globals.json")
    out = {}
    out[DOC00] = replace_block(io.open(DOC00, encoding="utf-8").read(), "invariants", render_invariants(data("invariants.json")))
    out[DOC04] = replace_block(io.open(DOC04, encoding="utf-8").read(), "col-types", render_col_types(data("col-types.json")))
    t = io.open(DOC05, encoding="utf-8").read()
    t = replace_block(t, "assembly", render_assembly(data("script-assembly.json")))
    t = replace_block(t, "injected-globals", render_globals(g))
    t = replace_block(t, "inject-keys", render_inject_keys(g, reg))
    out[DOC05] = t
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="只检查是否有未重新生成的文件")
    args = ap.parse_args(argv)
    out = build()
    stale = []
    for path, text in out.items():
        cur = io.open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if cur != text:
            stale.append(path)
            if not args.check:
                with io.open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
        print("%s %s" % ("STALE" if path in stale else "ok   ", os.path.relpath(path, BASE).replace("\\", "/")))
    if args.check and stale:
        print("有 %d 个文件未重新生成，先跑：python -I tools/gen_spec_data.py" % len(stale), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
