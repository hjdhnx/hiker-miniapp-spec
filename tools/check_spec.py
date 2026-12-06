#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Consistency gate for this repo: data <-> generated docs <-> hand-written docs.

Usage:
    python -I tools/check_spec.py            # run everything, non-zero on any problem
    python -I tools/check_spec.py --verbose  # also list what was checked

What it checks
  1  data integrity      api-registry / api-semantics / invariants / injected-globals /
                         script-assembly / col-types agree with each other
  2  generated docs      gen_api_doc.py --check and gen_spec_data.py --check pass
  3  links               every relative markdown link in docs/, README.md, CONTRIBUTING.md,
                         prototypes/README.md resolves (file and anchor)
  4  section references  every "05 §7.3" style reference points at a heading that exists
  5  index coverage      docs/README.md mentions every file in docs/, data/, tools/
  6  stale phrases       wording that is known to be wrong must not come back

Why it exists: the spec is consumed by machines and by another repo's generator.
A number drifting (185 vs 189 visible names) or a group name meaning two things
costs far more to find downstream than here.
"""

import argparse
import io
import json
import os
import re
import subprocess
import sys
from urllib.parse import unquote

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(BASE, *p)  # noqa: E731

PROBLEMS = []
STATS = []


def problem(where, what):
    PROBLEMS.append("%s: %s" % (where, what))


def load(name):
    return json.load(io.open(D("data", name), encoding="utf-8"))


# ---------------------------------------------------------------- 1. data

def check_data():
    reg = load("api-registry.json")
    sem = load("api-semantics.json")
    inv = load("invariants.json")
    glb = load("injected-globals.json")
    asm = load("script-assembly.json")
    ct = load("col-types.json")

    # --- registry
    if len(reg) != 169:
        problem("data/api-registry.json", "应为 169 条，实际 %d" % len(reg))
    java = [r["javaName"] for r in reg]
    if len(set(java)) != len(java):
        problem("data/api-registry.json", "javaName 不唯一")
    by_java = {r["javaName"]: r for r in reg}
    names = set()
    for r in reg:
        names.add(r["javaName"])
        if r["alias"]:
            names.add(r["alias"])
    if len(names) != 185:
        problem("data/api-registry.json", "JS 可见名应为 185，实际 %d" % len(names))
    STATS.append("注册表 %d 条，可见名 %d" % (len(reg), len(names)))

    # --- semantics vs registry
    apis = sem["apis"]
    if set(apis) != set(by_java):
        problem("data/api-semantics.json",
                "与注册表不一致：缺 %s；多 %s" % (sorted(set(by_java) - set(apis))[:5], sorted(set(apis) - set(by_java))[:5]))
    gids = [g["id"] for g in sem["groups"]]
    if len(set(gids)) != len(gids):
        problem("data/api-semantics.json", "分组 id 重复")
    gcount = {g["id"]: 0 for g in sem["groups"]}
    for jn, a in apis.items():
        r = by_java.get(jn)
        if not r:
            continue
        if a["group"] not in gcount:
            problem("data/api-semantics.json", "%s 的分组 %s 不存在" % (jn, a["group"]))
        else:
            gcount[a["group"]] += 1
        if a["line"] != r["line"]:
            problem("data/api-semantics.json", "%s 的行号 %s 与注册表 %s 不一致" % (jn, a["line"], r["line"]))
        if a["jsName"] != r["jsName"] or a["alias"] != r["alias"]:
            problem("data/api-semantics.json", "%s 的 jsName/alias 与注册表不一致" % jn)
        if a["returnType"] != r["returnType"]:
            problem("data/api-semantics.json", "%s 的 returnType 与注册表不一致" % jn)
        if not a["summary"].strip():
            problem("data/api-semantics.json", "%s 缺 summary" % jn)
        if not a["notes"]:
            problem("data/api-semantics.json", "%s 缺 notes（至少一条行为细节）" % jn)
        for k in ("契约", "DsPlayer"):
            if k in a["summary"]:
                problem("data/api-semantics.json", "%s 的 summary 含移植仓库的指针「%s」" % (jn, k))
    for g in sem["groups"]:
        if g["count"] != gcount[g["id"]]:
            problem("data/api-semantics.json", "分组 %s 声明 %d 条，实际 %d 条" % (g["id"], g["count"], gcount[g["id"]]))
    if sum(gcount.values()) != len(reg):
        problem("data/api-semantics.json", "分组成员合计 %d ≠ %d" % (sum(gcount.values()), len(reg)))
    STATS.append("语义 %d 条，分组 %s" % (len(apis), " ".join("%s=%d" % (k, v) for k, v in gcount.items())))

    # --- invariants
    ids = [it["id"] for it in inv["invariants"]]
    if ids != ["INV-%02d" % i for i in range(1, 18)]:
        problem("data/invariants.json", "id 应为 INV-01..INV-17 连续，实际 %s" % ids)
    for it in inv["invariants"]:
        if not it["evidence"]["spec"] or not it["evidence"]["source"]:
            problem("data/invariants.json", "%s 缺出处" % it["id"])

    # --- injected globals
    gnames = [g["name"] for g in glb["globals"]]
    if len(gnames) != 27 or len(set(gnames)) != 27:
        problem("data/injected-globals.json", "注入变量应为 27 个不重复名字，实际 %d" % len(gnames))
    keys = [k["key"] for k in glb["hiddenInjectKeys"]]
    if keys != ["ruleTitleKey", "ruleKey", "callbackKey", "evalKey", "urlKey", "typeKey", "dirKey"]:
        problem("data/injected-globals.json", "隐形注入键应为 7 类，实际 %s" % keys)
    n_inj = sum(1 for r in reg for p in r["params"] if p.get("injected"))
    if n_inj != 68:
        problem("data/api-registry.json", "隐形注入位应出现 68 处，实际 %d" % n_inj)

    # --- script assembly
    step_keys = set(asm["steps"])
    eids = [e["id"] for e in asm["entries"]]
    if len(set(eids)) != len(eids):
        problem("data/script-assembly.json", "入口 id 重复")
    types = set()
    for e in asm["entries"]:
        for s in e["steps"]:
            if s not in step_keys:
                problem("data/script-assembly.json", "%s 引用了不存在的步骤 %s" % (e["id"], s))
        if e["myType"]:
            types.add(e["myType"])
    unknown = {t.strip() for t in re.split(r"[/、]", [g for g in glb["globals"] if g["name"] == "MY_TYPE"][0]["meaning"])} - types
    if unknown:
        problem("data/script-assembly.json / injected-globals.json", "MY_TYPE 取值 %s 没有对应的拼装入口" % sorted(unknown))
    if "preHome" not in types or "eval" not in types:
        problem("data/script-assembly.json", "缺预处理 / evalJS 入口")

    # --- col types
    flat = [t for c in ct["categories"] for t in c["types"]]
    codes = [t["code"] for t in flat]
    if len(flat) != 57 or len(set(codes)) != 57:
        problem("data/col-types.json", "col_type 应为 57 个不重复 code，实际 %d" % len(flat))
    for t in flat:
        for k in ("spanPortrait", "spanLand"):
            if not (0 < t[k] <= ct["grid"]["total"]) or ct["grid"]["total"] % t[k]:
                problem("data/col-types.json", "%s 的 %s=%s 不能整除栅格 %d" % (t["code"], k, t[k], ct["grid"]["total"]))
    exported = [t["code"] for t in flat if t["exportedByGetColTypes"]]
    # 顺序不同是正常的：col-types 按类别排，constants 按枚举声明序；只比集合
    if set(exported) != set(sem["constants"]["colTypesExported"]) or len(exported) != len(sem["constants"]["colTypesExported"]):
        problem("data/col-types.json", "exportedByGetColTypes 的 %d 个与 api-semantics.constants.colTypesExported（%d 个）不一致"
                % (len(exported), len(sem["constants"]["colTypesExported"])))
    if len(exported) != 55:
        problem("data/col-types.json", "getColTypes 导出应为 55 个，实际 %d" % len(exported))
    if ct["grid"]["default"] != "movie_3":
        problem("data/col-types.json", "缺省 col_type 必须是 movie_3")
    if not any("movie_3" in it["statement"] for it in inv["invariants"]):
        problem("data/invariants.json", "没有一条不变量声明 col_type 缺省回落 movie_3")
    STATS.append("col_type %d 个（导出 %d），不变量 %d，注入变量 %d" % (len(flat), len(exported), len(ids), len(gnames)))


# ---------------------------------------------------------------- 2. generated

def check_generated():
    for tool in ("gen_api_doc.py", "gen_spec_data.py"):
        r = subprocess.run([sys.executable, "-I", D("tools", tool), "--check"],
                           cwd=BASE, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            problem("tools/%s" % tool, "生成物过期或生成失败：先跑 python -I tools/%s" % tool)


# ---------------------------------------------------------------- 3/4. docs

MD_FILES = [D("README.md"), D("CONTRIBUTING.md"), D("prototypes", "README.md")] + \
           [D("docs", f) for f in sorted(os.listdir(D("docs"))) if f.endswith(".md")]


def read_lines(path):
    return io.open(path, encoding="utf-8").read().split("\n")


def prose_lines(lines):
    """Yield (lineno, text) outside fenced code blocks."""
    fence = None
    for i, l in enumerate(lines, 1):
        s = l.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            fence = None if fence else s[:3]
            continue
        if fence is None:
            yield i, l


def slug(title):
    s = title.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.U)
    return s.replace(" ", "-")


def anchors_of(path):
    ids = set()
    for _, l in prose_lines(read_lines(path)):
        m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", l)
        if m:
            ids.add(slug(m.group(1)))
        for m in re.finditer(r'<a\s+(?:id|name)="([^"]+)"', l):
            ids.add(m.group(1))
    return ids


def headings_of(docnum):
    """{heading number -> line} for docs/<docnum>-*.md."""
    path = DOC_PATH[docnum]
    out = {}
    for _, l in prose_lines(read_lines(path)):
        m = re.match(r"^#{1,6}\s+(\d+(?:\.\d+)*)\.?\s", l)
        if m:
            out.setdefault(m.group(1), l)
    return out


DOC_PATH = {}
for _f in sorted(os.listdir(D("docs"))):
    if re.match(r"^\d{2}-", _f):
        DOC_PATH[_f[:2]] = D("docs", _f)


def check_links():
    n_links = 0
    for path in MD_FILES:
        rel = os.path.relpath(path, BASE).replace("\\", "/")
        cache = {}
        for ln, l in prose_lines(read_lines(path)):
            for m in re.finditer(r"\[[^\]]*\]\(([^)\s]+)\)", l):
                target = m.group(1)
                if re.match(r"^(https?:|mailto:|#)", target):
                    if target.startswith("#"):
                        n_links += 1
                        if unquote(target[1:]) not in anchors_of(path):
                            problem("%s:%d" % (rel, ln), "页内锚点不存在：%s" % target)
                    continue
                n_links += 1
                pth, _, frag = unquote(target).partition("#")
                if not pth:
                    continue
                full = os.path.normpath(os.path.join(os.path.dirname(path), pth))
                if not os.path.exists(full):
                    problem("%s:%d" % (rel, ln), "链接目标不存在：%s" % target)
                    continue
                if frag and os.path.isfile(full) and full.endswith(".md"):
                    if full not in cache:
                        cache[full] = anchors_of(full)
                    if unquote(frag) not in cache[full]:
                        problem("%s:%d" % (rel, ln), "链接锚点不存在：%s" % target)
    STATS.append("相对链接 %d 个" % n_links)


def check_section_refs():
    """`05 §7.3` / 05 §7 / §12 7.1 / `00` 图 7 style references."""
    heads = {k: headings_of(k) for k in DOC_PATH}
    n = 0
    pat = re.compile(r"(?<![\d.])(\d{2})\s*(?:`\s*)?§\s*(\d+(?:\.\d+)*)")
    for path in MD_FILES:
        if os.path.basename(path) in ("11-API语义详解.md",):
            continue  # 生成物，引用都由生成器保证
        rel = os.path.relpath(path, BASE).replace("\\", "/")
        for ln, l in prose_lines(read_lines(path)):
            for m in pat.finditer(l):
                d, sec = m.group(1), m.group(2)
                if d not in heads:
                    continue
                n += 1
                if sec not in heads[d]:
                    ctx = l[max(0, m.start() - 12):m.end() + 4]
                    problem("%s:%d" % (rel, ln), "引用「%s」：%s 没有编号为 %s 的章节" % (ctx.strip(), d, sec))
            # “`00` 图 7” / “docs/00 图 14”
            for m in re.finditer(r"`(\d{2})`\s*图\s*(\d+)", l):
                d, fig = m.group(1), m.group(2)
                if d in DOC_PATH:
                    n += 1
                    txt = io.open(DOC_PATH[d], encoding="utf-8").read()
                    if not re.search(r"(^|\n)#+\s*图\s*%s\b" % fig, txt):
                        problem("%s:%d" % (rel, ln), "引用「`%s` 图 %s」：%s 没有编号为「图 %s」的小节（带编号的图在 prototypes/README.md）" % (d, fig, d, fig))
    STATS.append("章节引用 %d 处" % n)


# ---------------------------------------------------------------- 5. index

def check_index():
    idx = io.open(D("docs", "README.md"), encoding="utf-8").read()
    for sub, exts in (("docs", (".md",)), ("data", (".json", ".md")), ("tools", (".py",))):
        for f in sorted(os.listdir(D(sub))):
            if f.endswith(exts) and f != "README.md" and f not in idx:
                problem("docs/README.md", "文档地图没有收录 %s/%s" % (sub, f))
    root = io.open(D("README.md"), encoding="utf-8").read()
    n_docs = len([f for f in os.listdir(D("docs")) if re.match(r"^\d{2}-", f)])
    for m in re.finditer(r"(\d+)\s*篇", root):
        if int(m.group(1)) != n_docs:
            problem("README.md", "写「%s 篇」，实际 docs/ 下有 %d 篇编号规格" % (m.group(0), n_docs))
    STATS.append("编号规格 %d 篇" % n_docs)


# ---------------------------------------------------------------- 6. stale wording

STALE = [
    (r"\b189\b\s*个\s*(JS\s*)?可见名", "可见名是 185（189 是 alias 声明数，不是可见名数）"),
    (r"\b168\b[^。\n]{0,12}185\b[^。\n]{0,20}\b184\b", "可见名算术写错"),
]


def check_stale():
    for path in MD_FILES:
        rel = os.path.relpath(path, BASE).replace("\\", "/")
        for ln, l in prose_lines(read_lines(path)):
            for rx, why in STALE:
                if re.search(rx, l):
                    problem("%s:%d" % (rel, ln), "过时表述（%s）：%s" % (why, l.strip()[:60]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)
    check_data()
    check_generated()
    check_links()
    check_section_refs()
    check_index()
    check_stale()
    if args.verbose:
        for s in STATS:
            print("  · " + s)
    for p in PROBLEMS:
        print("✗ " + p)
    print("%s（%d 项问题）%s" % ("check_spec 通过" if not PROBLEMS else "check_spec 失败", len(PROBLEMS),
                              "" if not PROBLEMS else "  ← 逐条修到过为止，不要放宽本脚本"))
    return 1 if PROBLEMS else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
