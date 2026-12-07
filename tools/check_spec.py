#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Consistency gate for this repo: data <-> generated docs <-> hand-written docs.

Usage:
    python -I tools/check_spec.py            # run everything, non-zero on any problem
    python -I tools/check_spec.py --verbose  # also list what was checked
    python -I tools/check_spec.py --assets <dir>   # + re-verify fingerprints of Hikerurl.js / plugin.js

What it checks
  1  data integrity      api-registry / api-semantics / invariants / injected-globals /
                         script-assembly / col-types / builtin-scripts agree with each other
  2  generated docs      gen_api_doc.py --check and gen_spec_data.py --check pass
  3  links               every relative markdown link in docs/, README.md, CONTRIBUTING.md,
                         prototypes/README.md resolves (file and anchor)
  4  section references  every "05 §7.3" style reference points at a heading that exists
  5  row anchors         every ID (INV-*, G*, ASM-*, col_type, injected global, inject key,
                         built-in script member) has its anchor — other repos link to them
  6  index coverage      docs/README.md mentions every file in docs/, data/, tools/
  7  stale phrases       wording that is known to be wrong must not come back

Why it exists: the spec is consumed by machines and by another repo's generator.
A number drifting (185 vs 189 visible names) or a group name meaning two things
costs far more to find downstream than here.
"""

import argparse
import hashlib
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


def bs_assets(d):
    return d if isinstance(d, dict) else {}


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
    if len(reg) != 159:
        problem("data/api-registry.json", "官方 APK 是 159 条，实际 %d" % len(reg))
    java = [r["javaName"] for r in reg]
    if len(set(java)) != len(java):
        problem("data/api-registry.json", "javaName 不唯一")
    by_java = {r["javaName"]: r for r in reg}
    names = set()
    for r in reg:
        names.add(r["javaName"])
        if r["alias"]:
            names.add(r["alias"])
    if len(names) != 175:
        problem("data/api-registry.json", "JS 可见名应为 175（官方），实际 %d" % len(names))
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

    # --- provenance: registry vs the official APK's JSEngine (data/official-apk.json)
    off = load("official-apk.json")
    om = {m["javaName"]: m for m in off["methods"]}
    # 只比较带 @Parameter 的参数名：没带注解的参数，注册表里的名字是解析器起的占位名
    def norm(ps):
        return [(p["type"].rsplit(".", 1)[-1], p["js"] if p.get("hasAnn", True) else "", p["defaultValue"] if p.get("hasAnn", True) else "",
                 -1 if p["defaultInt"] in (None, -1) else p["defaultInt"]) for p in ps]
    for jn, m in om.items():
        r = by_java.get(jn)
        if not r:
            problem("data/api-registry.json", "官方 APK 的 JSEngine 有 %s，注册表里没有" % jn)
            continue
        if (r["alias"] or "") != (m["alias"] or "") or r["returnType"] != m["returnType"] or norm(r["params"]) != norm(m["params"]):
            problem("data/api-registry.json", "%s 的 alias / returnType / 参数注解与官方 APK 不一致" % jn)
    extra = sorted(set(by_java) - set(om))
    if extra:
        problem("data/official-apk.json", "注册表应以官方 APK 为准，却多出 %s（改造包专有的方法应只留在 modified-only-apis.json）" % extra)
    if len(om) != off["jsAnnotatedMethods"] or len(off["aliases"]) != sum(1 for m in om.values() if m["alias"]):
        problem("data/official-apk.json", "方法数 / alias 数与声明不符")
    vis = set(om) | {m["alias"] for m in om.values() if m["alias"]}
    if len(vis) != off["visibleNames"]:
        problem("data/official-apk.json", "官方可见名应为 %d，实际 %d" % (off["visibleNames"], len(vis)))
    STATS.append("官方 APK 对账：%d 个方法 / %d 条 alias / %d 个可见名；注册表与之一致（多出 %d 个）" % (
        len(om), len(off["aliases"]), len(vis), len(extra)))

    # --- provenance: registry vs the third-party modified APK (data/modified-apk.json) — must match exactly
    mod = load("modified-apk.json")
    mm = {m["javaName"]: m for m in mod["methods"]}
    mo = {r["javaName"]: r for r in load("modified-only-apis.json")["registry"]}
    if set(mm) != set(by_java) | set(mo):
        problem("data/modified-apk.json", "改造包的方法集应等于 注册表 ∪ modified-only-apis.json：差 %s" % sorted(set(mm) ^ (set(by_java) | set(mo)))[:6])
    if set(load("modified-only-apis.json")["semantics"]) != set(mo) or set(mo) & set(by_java):
        problem("data/modified-only-apis.json", "它应是「改造包有、注册表没有」的 10 个方法，且注册表条目与语义一一对应")
    for jn, m in mm.items():
        r = by_java.get(jn) or mo.get(jn)
        if r and ((r["alias"] or "") != (m["alias"] or "") or r["returnType"] != m["returnType"] or norm(r["params"]) != norm(m["params"])):
            problem("data/modified-apk.json", "%s 的注解面与注册表不一致" % jn)
    if sorted(set(mm) - set(om)) != off["notInOfficialApk"]:
        problem("data/modified-apk.json", "改造包相对官方多出的方法应等于 official-apk.json 的 notInOfficialApk")
    assets_m = mod["assets"]
    names_m = {e["name"] for e in assets_m["entries"]}
    if assets_m["count"] != len(assets_m["entries"]) or sorted(names_m - {e["name"] for e in load("apk-assets.json")["entries"]}) != assets_m["onlyInModified"]:
        problem("data/modified-apk.json", "改造包 assets 的清单 / onlyInModified 与两份 manifest 对不上")
    for fn, f in mod["builtinScripts"].items():
        if f["sha256"] != {e["name"]: e for e in assets_m["entries"]}[fn]["sha256"]:
            problem("data/modified-apk.json", "%s 的指纹与 assets 清单不一致" % fn)
    if mod["classes"]["sameMethodSizeTables"] + len(mod["classes"]["changed"]) + len(mod["classes"]["onlyInOfficial"]) != mod["classes"]["officialHikerviewClasses"]:
        problem("data/modified-apk.json", "类的计数对不上：相同 + 有差异 + 仅官方 应等于官方类数")
    STATS.append("改造包 APK 对账：%d 个方法 / %d 个可见名（= 注册表 + modified-only 的 10 个）；%d 个类逐方法大小与官方相同，%d 个有差异，%d 个仅改造包" % (
        len(mm), mod["visibleNames"], mod["classes"]["sameMethodSizeTables"], len(mod["classes"]["changed"]), len(mod["classes"]["onlyInModified"])))

    # --- builtin scripts (official APK originals)
    bs = load("builtin-scripts.json")
    assets = {e["name"]: e for e in load("apk-assets.json")["entries"]}
    h, p = bs["hikerurl"], bs["plugin"]
    if (len(h["statics"]), len(h["fn"]), len(h["attrs"])) != (8, 10, 3):
        problem("data/builtin-scripts.json", "$ 的成员应为 8 个静态方法 / 10 个实例方法 / 3 个静态属性")
    if [r["name"] for r in h["attrs"]] != ["hiker", "exports", "importParam"]:
        problem("data/builtin-scripts.json", "$ 的静态属性是 hiker / exports / importParam（不是 inputParam）")
    enames = [e["name"] for e in p["exports"]]
    if len(enames) != 28 or len(set(enames)) != 28 or any(e.get("kind") == "条件导出" for e in p["exports"]):
        problem("data/builtin-scripts.json", "原版 plugin.js 应有 28 个无条件导出，实际 %d 个" % len(enames))
    for fn in ("Hikerurl.js", "plugin.js", "aes.js"):
        f, a = bs["files"][fn], assets.get(fn)
        if not a or (f["bytes"], f["sha256"]) != (a["bytes"], a["sha256"]):
            problem("data/builtin-scripts.json", "%s 的指纹与 data/apk-assets.json（官方 APK）不一致" % fn)
    rows = h["statics"] + h["fn"] + h["attrs"] + p["exports"] + [{"name": "$require", "apis": h["moduleSystem"]["apis"]}]
    for r in rows:
        for a in r["apis"]:
            if a not in by_java:
                problem("data/builtin-scripts.json", "%s 用到的 %s 不是注册表里的 API（要用 Java 名）" % (r["name"], a))
    for a in h["loadTimeApiCalls"] + p["loadTimeApiCalls"] + p["loadTimeRefs"]:
        if a not in by_java or a not in om:
            problem("data/builtin-scripts.json", "内置脚本依赖 %s，但它不在官方 APK 的 JSEngine 里" % a)
    rebound = sorted(x["name"] for x in p["rebinds"])
    for x in rebound:
        if x not in names and x != "requirejs":
            problem("data/builtin-scripts.json", "改写的绑定 %s 既不是 API 名，也不是 CommonJS 的 requirejs" % x)
    # 导出名里与 API 同名的，必须恰好就是被改写的那几个（漏一个就意味着有一处改写没记录）
    clash = sorted(set(enames) & names)
    if clash != sorted(x for x in rebound if x in names):
        problem("data/builtin-scripts.json", "与 API 同名的导出 %s 与改写表 %s 对不上" % (clash, rebound))
    n_bapi = len({a for r in rows for a in r["apis"]})
    STATS.append("内置脚本（官方原件）：$ 成员 %d 个、plugin.js 导出 %d 个、成员体依赖 %d 个 API、加载期依赖 %d 个" % (
        len(h["statics"]) + len(h["fn"]) + len(h["attrs"]), len(enames), n_bapi, len(set(h["loadTimeApiCalls"] + p["loadTimeRefs"]))))

    # --- records returned by hiker:// pseudo-URLs
    recs = load("records.json")["records"]
    if [r["model"] for r in recs] != ["ViewHistory", "ViewCollection", "Bookmark", "DownloadRecord"]:
        problem("data/records.json", "应恰好是 ViewHistory / ViewCollection / Bookmark / DownloadRecord 四张表")
    for r in recs:
        calc = [f["name"] for f in r["fields"] if f["persisted"] and not f["debugOnly"]]
        if calc != r["releaseKeys"]:
            problem("data/records.json", "%s 的 releaseKeys 与字段表不一致" % r["model"])
        anchor = "hiker-" + r["url"].split("://")[1]
        if anchor not in anchors_of(DOC_PATH["03"]):
            problem("data/records.json", "%s 对应的 03 §2.1 行锚点 #%s 不存在" % (r["model"], anchor))

    n_bapi = len({a for r in rows for a in r["apis"]})
    STATS.append("伪地址记录表 %d 张（发布版键 %s）" % (len(recs), " / ".join(str(len(r["releaseKeys"])) for r in recs)))
    STATS.append("内置脚本：$ 成员 %d 个、plugin.js 导出 %d 个、成员体依赖 %d 个 API、加载期依赖 %d 个" % (
        len(h["statics"]) + len(h["fn"]) + len(h["attrs"]), len(enames), n_bapi, len(set(h["loadTimeApiCalls"] + p["loadTimeApiCalls"] + p["loadTimeRefs"]))))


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

# ---------------------------------------------------------------- 2b. assets (optional)

def check_assets(dirpath):
    """--assets <dir>: recompute the fingerprints of Hikerurl.js / plugin.js (read as bytes only)."""
    for name, f in load("builtin-scripts.json")["files"].items():
        path = os.path.join(dirpath, name)
        if not os.path.isfile(path):
            problem("--assets", "目录里没有 %s" % name)
            continue
        raw = io.open(path, "rb").read()
        if len(raw) != f["bytes"] or hashlib.sha256(raw).hexdigest() != f["sha256"]:
            problem("--assets", "%s 与 data/builtin-scripts.json 的指纹不一致：换过文件就要重算机读事实" % name)
    STATS.append("内置脚本指纹 2 个")


# ---------------------------------------------------------------- 3/4. docs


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


def check_anchors():
    """Every stable ID has a row anchor: other repos link to them (docs/README.md「ID 与术语」)."""
    want = {"00": [], "04": [], "05": []}
    want["00"] += [it["id"].lower() for it in load("invariants.json")["invariants"]]
    ct = load("col-types.json")
    want["04"] += ["c%d" % i for i in range(1, len(ct["categories"]) + 1)]
    want["04"] += ["col-%s" % t["code"] for c in ct["categories"] for t in c["types"]]
    want["05"] += ["asm-%s" % e["id"].lower().replace("asm-", "", 1) for e in load("script-assembly.json")["entries"]]
    g = load("injected-globals.json")
    want["05"] += ["var-%s" % x["name"] for x in g["globals"]]
    want["05"] += ["obj-%s" % k.lower().lstrip("_") for k in g["scopeObjects"]["objects"]]
    want["05"] += ["key-%s" % k["key"].lower() for k in g["hiddenInjectKeys"]]
    bs = load("builtin-scripts.json")
    h = bs["hikerurl"]
    want["05"] += ["js-%s" % r["name"].lower() for r in h["statics"] + h["fn"] + h["attrs"]]
    want["05"] += ["plugin-%s" % r["name"].lower() for r in bs["plugin"]["exports"]]
    for docnum, ids in want.items():
        have = anchors_of(DOC_PATH[docnum])
        miss = [i for i in ids if i not in have]
        if miss:
            problem("docs/%s" % os.path.basename(DOC_PATH[docnum]), "缺逐条锚点：%s" % miss[:6])
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            problem("data/", "重复的 ID：%s" % dup)
    STATS.append("逐条锚点 %d 个" % sum(len(v) for v in want.values()))


# ---------------------------------------------------------------- 5. index

def check_index():
    idx = io.open(D("docs", "README.md"), encoding="utf-8").read()
    for sub, exts in (("docs", (".md",)), ("data", (".json", ".md")), ("tools", (".py",))):
        for f in sorted(os.listdir(D(sub))):
            if f.endswith(exts) and f != "README.md" and f not in idx:
                problem("docs/README.md", "文档地图没有收录 %s/%s" % (sub, f))
    root = io.open(D("README.md"), encoding="utf-8").read()
    # 官方 dex 指令核对后的硬约束：数据与文档里不许再有「待核对」，strictDiff 自己要加得起来
    sem = load("api-semantics.json")["apis"]
    for jn, a in sem.items():
        for k in ("summary", "returns"):
            if "待核对" in a[k]:
                problem("data/api-semantics.json", "%s 的 %s 还写着「待核对」（已按官方 dex 核对过的条目不应保留）" % (jn, k))
        if any("待核对" in x for x in a["notes"]):
            problem("data/api-semantics.json", "%s 的 notes 还写着「待核对」" % jn)
    sd = load("modified-apk.json")["strictDiff"]
    mo, cats = sd["methods"], sd["categories"]
    if mo["identical"] + mo["outsOnly"] + mo["formatOnly"] + mo["real"] + mo["onlyOfficial"] != 25855:
        problem("data/modified-apk.json", "strictDiff 的方法分档加起来应为 25855（两包都有的类里的方法；另有 4 个在仅官方才有的类里）")
    if len(sd["real"]) != mo["real"] or sum(cats.values()) != mo["real"]:
        problem("data/modified-apk.json", "strictDiff.real 的条数 / 分类小计与 methods.real 不一致")
    if sd["classes"]["official"] != sd["classes"]["identical"] + sd["classes"]["changed"] + sd["classes"]["onlyOfficial"]:
        problem("data/modified-apk.json", "strictDiff 的类计数加不起来")
    if mo["real"] != 100 or cats.get("api") != 11:
        problem("data/modified-apk.json", "strictDiff 的数字变了（real %s / api %s）：改数据前先确认官方口径，再同步 docs/05 §0.5、docs/12 §0 与 08 §11 第 45 条" % (mo["real"], cats.get("api")))
    for x in sd["real"]:
        if x["category"] not in cats or not x["note"] or x["note"] == "?":
            problem("data/modified-apk.json", "strictDiff.real 里 %s %s 没有分类或说明" % (x["class"].split("/")[-1], x["method"][:40]))
    for path in MD_FILES + sorted(D("docs", f) for f in os.listdir(D("docs")) if re.match(r"^\d{2}-", f)):
        for ln, l in prose_lines(read_lines(path)):
            if "官方行为待核对" in l or "取数的全集" in l:
                problem("%s:%d" % (os.path.relpath(path, BASE).replace("\\", "/"), ln), "过时表述（已按官方 dex 指令核对）：%s" % l.strip()[:60])
    # 云剪贴板实测：JSON 的 usableForShare 必须与 docs/07 §5.5.7 的结论一致
    try:
        probe = load("cloud-paste-probe.json")
        doc7 = io.open(D("docs", "07-分发与打包格式.md"), encoding="utf-8").read()
        sec = doc7[doc7.index("#### 5.5.7"):]
        tail = sec.find("\n#### ")
        if tail > 0:
            sec = sec[:tail]
        for api in probe["usableForShare"]:
            if ("| **%s**" % api) not in sec:
                problem("docs/07 §5.5.7", "实测可用的 %s 没有在表里以加粗行出现" % api)
        alive = {x["api"] for x in probe["importers"] if x.get("status", "").startswith("alive")}
        if alive != set(probe["usableForShare"]):
            problem("data/cloud-paste-probe.json", "usableForShare 与 status=alive* 不一致：%s" % sorted(alive ^ set(probe["usableForShare"])))
        apis = [x["api"] for x in probe["importers"]]
        if apis != ["云剪贴板%d" % i for i in range(1, 11)]:
            problem("data/cloud-paste-probe.json", "条目应是 1–10 的完整序列（8 标 nonexistent、3/4 标 no_impl）")
        # 官方 getPastes 是 6 项：枚举 9 个值 - 无实现的 3、4 - canUseSync=false 的 1
        off = probe.get("officialGetPastes") or []
        if len(off) != 6:
            problem("data/cloud-paste-probe.json", "officialGetPastes 应恰好 6 项（实测 getImporter 只覆盖 7 个枚举值）")
        if set(off) & {"云剪贴板1", "云剪贴板3", "云剪贴板4", "云剪贴板8"}:
            problem("data/cloud-paste-probe.json", "officialGetPastes 不该含 1 / 3 / 4 / 8")
        if off[:1] != ["云剪贴板2"]:
            problem("data/cloud-paste-probe.json", "官方 getPastes 第一项必须是 NetCut（sharePaste 的默认值）")
        if ("**`getPastes` 返回 6 项**" not in doc7) and ("返回 **6 项**" not in doc7):
            problem("docs/07 §5.5", "没有写明 getPastes 返回 6 项（不是 9 家全可用）")
        STATS.append("云剪贴板实测 %d 项（可用 %d，官方报 %d）" % (len(probe["importers"]), len(probe["usableForShare"]), len(off)))
    except FileNotFoundError:
        problem("data/", "缺 cloud-paste-probe.json（云剪贴板实测记录）")

    # assets 的 scope 分类：每个文件都要归类，核心清单要与 docs/12 §8.3 的表一致
    aa = load("apk-assets.json")
    scopes = [e.get("scope") for e in aa["entries"]]
    if None in scopes or set(scopes) - {"core", "peripheral"}:
        problem("data/apk-assets.json", "每个文件都要有 scope（core / peripheral）")
    core = {e["name"] for e in aa["entries"] if e.get("scope") == "core"}
    doc12 = io.open(D("docs", "12-宿主子系统官方核对.md"), encoding="utf-8").read()
    sec = doc12[doc12.index("### 8.3"):]
    listed = set(re.findall(r"^\| `([^`]+)` \| \d+ \| ", sec, re.M))
    if core != listed:
        problem("docs/12 §8.3", "核心 asset 清单与 data/apk-assets.json 的 scope=core 不一致：差 %s" % sorted(core ^ listed)[:6])
    if len(core) != 13:
        problem("data/apk-assets.json", "核心 asset 应为 13 个，实际 %d" % len(core))
    ss = aa.get("scopeSummary", {})
    if ss.get("core") != len(core) or ss.get("coreBytes") != sum(e["bytes"] for e in aa["entries"] if e.get("scope") == "core"):
        problem("data/apk-assets.json", "scopeSummary 的核心个数 / 字节数与条目对不上")
    n_docs = len([f for f in os.listdir(D("docs")) if re.match(r"^\d{2}-", f)])
    for m in re.finditer(r"(\d+)\s*篇", root):
        if int(m.group(1)) != n_docs:
            problem("README.md", "写「%s 篇」，实际 docs/ 下有 %d 篇编号规格" % (m.group(0), n_docs))
    STATS.append("编号规格 %d 篇" % n_docs)


# ---------------------------------------------------------------- 6. stale wording

STALE = [
    (r"\b189\b\s*个\s*(JS\s*)?可见名", "可见名是 175（官方 APK）"),
    (r"(?<![A-Za-z0-9_])169(?![0-9])", "API 数按官方 APK 是 159；169 是含改造包 10 个的旧口径"),
    (r"\b185\b\s*个\s*(JS\s*)?可见名", "JS 可见名按官方 APK 是 175"),
    (r"fetchViaX5", "fetchViaX5 是改造包专有的方法，官方没有"),
    (r"导出 \*\*33 个\*\*|固定导出 33 个|plugin\.js` 的 33 个导出\*\*都存在|1 个条件导出|条件导出（", "原版 plugin.js 是 28 个无条件导出（33 / captcha 属于改动版）"),
    (r"inputParam \| L|静态属性[^\n]{0,30}inputParam", "$ 的静态属性名是 importParam"),
    (r"四个可选|4 个可选 kit|oom_guard|captcha_kit", "可选 kit 只存在于改动版，官方 APK 的 assets 里没有"),
    (r"8\.83-safe10 变体，共 893 行|共 721 行", "行数按官方原件：plugin.js 848 行、Hikerurl.js 494 行"),
    (r"\b168\b[^。\n]{0,12}185\b[^。\n]{0,20}\b184\b", "可见名算术写错"),
    (r"storage0[^\n|]{0,60}hasVar(?![^\n]{0,60}globalMap0)", "storage0 只有 8 个 get / put / set 方法，has / clear 在 globalMap0"),
]


def check_stale():
    for path in MD_FILES:
        rel = os.path.relpath(path, BASE).replace("\\", "/")
        lines = read_lines(path)
        # 08 §11 的清单左列故意引用错误说法，不参与过时表述检查
        skip_from = next((i for i, l in enumerate(lines, 1) if l.startswith("## 11. 常见误判清单")), None)             if os.path.basename(path).startswith("08-") else None
        for ln, l in prose_lines(lines):
            if skip_from and ln > skip_from and l.startswith("| "):
                continue
            if any(k in l for k in ("改造包", "改动版", "改造版", "modified-only")):
                continue  # 来源说明里故意保留的旧口径数字与改造包方法名
            for rx, why in STALE:
                if re.search(rx, l):
                    problem("%s:%d" % (rel, ln), "过时表述（%s）：%s" % (why, l.strip()[:60]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--assets", help="Hikerurl.js / plugin.js 所在目录；给了就按字节重算指纹，与 data/builtin-scripts.json 对照")
    args = ap.parse_args(argv)
    check_data()
    check_generated()
    if args.assets:
        check_assets(args.assets)
    check_links()
    check_section_refs()
    check_anchors()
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
