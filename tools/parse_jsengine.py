#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parse @JSAnnotation methods out of a decompiled JSEngine.java into an API registry.

The decompiled JSEngine.java is NOT redistributed with this repository (see NOTICE.md).
Obtain your own copy, then run:

    python -I parse_jsengine.py <path/to/JSEngine.java> -o api-registry.json

Output is a JSON array. Each item describes one registered JS API:
    jsName, javaName, javaReturn, returnType, alias,
    params[] (with defaultValue / defaultInt / injected),
    injects[], visibleCount, totalCount, line

Where the count comes from
--------------------------
Three methods use a *fully-qualified* annotation
(``@com.example.hikerview.service.parser.JSEngine.JSAnnotation(...)``)
because of decompiler output. Matching only the bare ``@JSAnnotation``
token silently drops them. This script matches any ``JSAnnotation``
occurrence. The decompiled source is the third-party modified pack (169 methods);
by default the 10 modified-pack-only methods are dropped, leaving the 159 that the
official APK has (``--include-modified-only`` keeps them).
"""

import argparse
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict

INJECT_KEYS = {
    "ruleTitleKey": "MY_TICKET",
    "ruleKey": "MY_RULE",
    "callbackKey": "CALLBACK_KEY",
    "urlKey": "MY_URL",
    "typeKey": "MY_TYPE",
    "evalKey": "eval",
    "dirKey": "MY_DIR",
}


def split_params(s):
    """Split a Java parameter list on top-level commas."""
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "(<[":
            depth += 1
            cur += ch
        elif ch in ")>]":
            depth -= 1
            cur += ch
        elif ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return out


def parse_jsannotation(ann):
    alias = ""
    rt = "VOID"
    m = re.search(r'alias\s*=\s*"([^"]*)"', ann)
    if m:
        alias = m.group(1)
    m = re.search(r"returnType\s*=\s*(?:[\w\.]*\.)?ReturnType\.(\w+)", ann)
    if m:
        rt = m.group(1)
    return alias, rt


def parse_sig(sig):
    """Parse a Java method signature line."""
    m = re.search(
        r"\b(public|private|protected)\s+(?:static\s+|synchronized\s+|final\s+)*"
        r"([\w\.\<\>\[\]]+)\s+(\w+)\s*\((.*)\)",
        sig,
    )
    if not m:
        return None
    ret_type, name, raw_params = m.group(2), m.group(3), m.group(4)

    params = []
    if raw_params.strip():
        for idx, p in enumerate(split_params(raw_params)):
            p = p.strip()
            pval = ""
            pdefval = ""
            pdefint = None

            # fully-qualified form: @...Parameter("x") Type name
            am = re.match(r"@[\w\.\$]*Parameter\s*\((.*?)\)\s+(.*)$", p)
            # bare form: @Parameter Type name
            am_bare = re.match(
                r"@[\w\.\$]*Parameter\s+(?![A-Za-z]*\s*\()([\w\.\<\>\[\]]+)\s+(\w+)\s*$", p
            )

            if am_bare:
                jtype, jname = am_bare.group(1), am_bare.group(2)
            elif am:
                inner, rest = am.group(1), am.group(2)
                if re.fullmatch(r'"[^"]*"', inner.strip()):
                    pval = inner.strip().strip('"')
                else:
                    vm = re.search(r'\bvalue\s*=\s*"([^"]*)"', inner)
                    if vm:
                        pval = vm.group(1)
                    dm = re.search(r'\bdefaultValue\s*=\s*"([^"]*)"', inner)
                    if dm:
                        pdefval = dm.group(1)
                    im = re.search(r"\bdefaultInt\s*=\s*(-?\d+)", inner)
                    if im:
                        pdefint = int(im.group(1))
                jtype = rest.split()[0]
                jname = rest.split()[-1]
            else:
                jtype = p.split()[0] if p else "?"
                jname = p.split()[-1] if p else "?"

            jsname = pval if pval else "arg%d" % idx
            params.append(
                {
                    "js": jsname,
                    "javaParam": jname,
                    "type": jtype,
                    "defaultValue": pdefval,
                    "defaultInt": pdefint,
                    "hasAnn": bool(am),
                }
            )
    return name, ret_type, params


def collect_records(lines):
    """Locate every @JSAnnotation occurrence and the following method signature."""
    records = []
    for i, line in enumerate(lines):
        if "JSAnnotation" not in line:
            continue
        # skip the annotation's own declaration and reflective lookups
        if "public @interface" in line or "method.getAnnotation" in line:
            continue

        ann = line.strip()
        sig = None
        sig_line = i
        j = i + 1
        while j < len(lines) and j < i + 12:
            if re.search(r"\b(public|private|protected)\b.*\(", lines[j]):
                sig = lines[j].strip()
                sig_line = j
                break
            j += 1

        if sig is None:
            print("WARN: no signature after annotation at line %d" % (i + 1), file=sys.stderr)
            continue

        # signature may wrap; keep appending until we see an opening brace
        k = sig_line
        while "{" not in sig and k < len(lines) - 1:
            k += 1
            sig += " " + lines[k].strip()

        records.append({"ann": ann, "sig": sig, "line": i + 1})
    return records


def build_registry(src_path):
    with io.open(src_path, encoding="utf-8", errors="replace") as f:
        text = f.read()

    records = collect_records(text.split("\n"))

    for r in records:
        alias, rt = parse_jsannotation(r["ann"])
        parsed = parse_sig(r["sig"])
        if not parsed:
            print("WARN: cannot parse signature: %s" % r["sig"], file=sys.stderr)
            continue

        jname, jret, params = parsed
        injects = []
        for p in params:
            if p["js"] in INJECT_KEYS:
                injects.append(p["js"])
                p["injected"] = INJECT_KEYS[p["js"]]
            else:
                p["injected"] = None

        visible = [p for p in params if not p["injected"]]
        r.update(
            {
                "jsName": alias if alias else jname,
                "javaName": jname,
                "javaReturn": jret,
                "returnType": rt,
                "alias": alias,
                "params": params,
                "injects": injects,
                "visibleCount": len(visible),
                "totalCount": len(params),
            }
        )

    return [r for r in records if "jsName" in r]


def summarize(records):
    byname = defaultdict(list)
    for r in records:
        byname[r["jsName"]].append(r)
    collisions = {k: [x["javaName"] for x in v] for k, v in byname.items() if len(v) > 1}

    byjava = defaultdict(list)
    for r in records:
        byjava[r["javaName"]].append(r)
    java_overloads = {k: len(v) for k, v in byjava.items() if len(v) > 1}

    print("total registered methods : %d" % len(records))
    print("unique JS names          : %d" % len(byname))
    print("returnType distribution  : %s" % dict(Counter(r["returnType"] for r in records)))
    print("alias collisions         : %s" % (collisions or "none"))
    print("java-level overloads     : %s" % (java_overloads or "none"))
    print("methods with injections  : %d" % sum(1 for r in records if r["injects"]))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Extract @JSAnnotation API registry from a decompiled JSEngine.java"
    )
    ap.add_argument("src", help="path to decompiled JSEngine.java")
    ap.add_argument("-o", "--out", default="api-registry.json", help="output JSON path")
    ap.add_argument("--quiet", action="store_true", help="suppress summary output")
    ap.add_argument("--include-modified-only", action="store_true",
                    help="保留改造包专有的方法（默认剔除 data/official-apk.json 的 notInOfficialApk：本仓库以官方 APK 为准）")
    args = ap.parse_args(argv)

    try:
        records = build_registry(args.src)
    if not args.include_modified_only:
        # 本仓库以官方 APK 为准：改造包专有的方法不进注册表（它们在 data/modified-only-apis.json 里作参考）
        drop = set()
        try:
            off = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "official-apk.json")
            drop = set(json.load(io.open(off, encoding="utf-8"))["notInOfficialApk"])
        except (OSError, ValueError, KeyError):
            pass
        skipped = sorted(r["javaName"] for r in records if r["javaName"] in drop)
        records = [r for r in records if r["javaName"] not in drop]
        if skipped and not args.quiet:
            print("skipped %d modified-pack-only method(s): %s" % (len(skipped), ", ".join(skipped)))
    except FileNotFoundError:
        print("error: source file not found: %s" % args.src, file=sys.stderr)
        print("       (the decompiled JSEngine.java is not redistributed; see NOTICE.md)",
              file=sys.stderr)
        return 2

    if not records:
        print("error: no @JSAnnotation methods found; is this the right file?", file=sys.stderr)
        return 1

    with io.open(args.out, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=1)

    print("wrote %s (%d records)" % (args.out, len(records)))
    if not args.quiet:
        summarize(records)
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
