# -*- coding: utf-8 -*-
"""teaching/ 的离线自检：不联网、不需要原始包。

    python -I tools/check_teaching.py

校验：
  1. 每个教科书目录都有 rule.json，且 title 与目录名一致
  2. rule.json 的 pages 是 JSON 字符串，能解析成子页面数组，path 不重复
  3. 每个页面的 JS 里不含「必须联网」的地址；`hiker://page/` 引用的子页面都存在
  4. builtin 规则集（localRules 页）每条都有 find_rule 与 last_chapter_rule
  5. 依赖清单（DEPENDENCIES.json）的 cache 名等于 md5(url).js，且带 sha256
"""
import base64
import hashlib
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "teaching")
PROBLEMS = []
STATS = []

# 允许出现的联网地址：只在「缓存缺失」时才用到的兜底导入地址。
# 每一项都要在文档里说明为什么离线版仍然可以断网运行。
FALLBACK_URLS = {
    # libs 页「$.setRoot() 失败」时弹出的 $hiker 插件导入口令；见 teaching/道德经离线版/README.md §六
    "http://hiker.nokia.press/hikerule/rulelist.json?id=5111",
}
# 宿主自带的内置页（不是本小程序自己的子页面）
HOST_PAGES = {"interface", "JSON编辑器", "dataLoad", "libs"}
# 作为独立包提供、因而不会出现在 seedFiles 里的小程序（teaching/模板小程序/ 下有同名 .hkzip）
EXTERNAL_APPS = {"模板·Q", "云盘汇影", "DR模板", "CMS模板", "道长仓库Pro"}

URL_RX = re.compile(r"https?://[^\s'\"`）)]+")


def problem(where, what):
    PROBLEMS.append("%s: %s" % (where, what))


def allowed_urls(src):
    """一段 JS 里允许出现的联网地址。"""
    allowed = set(FALLBACK_URLS)
    for line in src.splitlines():
        if line.lstrip().startswith("//"):
            allowed |= set(URL_RX.findall(line))          # 注释掉的地址
    # require / rc / fetchCache 的第一个参数：URL 只是缓存键，命中 md5(url).js 就不下载
    allowed |= set(re.findall(r"(?:require|rc|fetchCache)\(\s*['\"](https?://[^'\"]+)", src))
    return allowed


def check_one(d):
    name = os.path.basename(d)
    rp = os.path.join(d, "rule.json")
    if not os.path.exists(rp):
        problem(name, "缺 rule.json")
        return
    rule = json.loads(io.open(rp, encoding="utf-8").read())
    if rule.get("title") != name:
        problem(name, "rule.json 的 title（%s）与目录名不一致" % rule.get("title"))
    for k in ("url", "find_rule", "pages", "preRule", "col_type", "proxy"):
        if k not in rule:
            problem(name, "缺字段 %s" % k)
    if not isinstance(rule.get("pages"), str):
        problem(name, "pages 必须是 JSON 字符串")
        return
    try:
        pages = json.loads(rule["pages"])
    except ValueError as e:
        problem(name, "pages 不是合法 JSON：%s" % e)
        return
    paths = [p["path"] for p in pages]
    if len(paths) != len(set(paths)):
        problem(name, "子页面 path 重复")
    for must in ("frameLoad", "hijackEnv", "funcTools", "ClassTab", "Config", "dataLoad"):
        if must not in paths:
            problem(name, "缺壳的核心页面 %s" % must)
    STATS.append("%s: %d 个子页面" % (name, len(pages)))

    # 3. 每段 JS 单独检查（proxy 只是改写映射表，不访问）。
    #    种子页（seedFiles / localRules / seedSub / seedConfig）装的是「别的规则的数据」，不是本小程序的 JS，
    #    它们各自的子页面引用与联网地址属于那些规则自己的事，另行按规则本体校验（见 check_seed_rules）。
    SEED_PAGES = {"localRules", "seedFiles", "seedSub", "seedConfig"}
    sources = {"preRule": rule.get("preRule", ""), "find_rule": rule.get("find_rule", "")}
    for pg in pages:
        if pg["path"] in SEED_PAGES:
            continue
        sources["page:" + pg["path"]] = pg.get("rule", "")
    for where, src in sources.items():
        allowed = allowed_urls(src)
        bad = [u for u in URL_RX.findall(src) if u not in allowed]
        if bad:
            problem(name, "%s 含必须联网的地址 %d 处：%s" % (where, len(bad), bad[:3]))
        for m in re.finditer(r"hiker://page/([A-Za-z0-9_]+)", strip_js_comments(src)):
            p = m.group(1)
            if p not in paths and p not in HOST_PAGES:
                problem(name, "%s 引用了不存在的子页面 %s" % (where, p))

    # 4. builtin 规则集
    for pg in pages:
        if pg["path"].startswith("localRules"):
            try:
                rules = json.loads(pg["rule"])
            except ValueError as e:
                problem(name, "%s 页不是合法 JSON：%s" % (pg["path"], e))
                continue
            if not isinstance(rules, list) or not rules:
                problem(name, "%s 页应为非空数组" % pg["path"])
                continue
            for r in rules:
                for k in ("title", "find_rule", "last_chapter_rule", "params"):
                    if k not in r:
                        problem(name, "%s 的规则「%s」缺 %s" % (pg["path"], r.get("title", "?"), k))
            STATS.append("%s: %d 条内置示例规则" % (name, len(rules)))


def strip_js_comments(js):
    """去掉 // 行注释（注释里的 hiker://page/x 是死代码，不算依赖）。"""
    out = []
    for line in js.replace("\r\n", "\n").split("\n"):
        if line.lstrip().startswith("//"):
            continue
        out.append(re.sub(r"(?<!:)//.*$", "", line))
    return "\n".join(out)


def check_seed_rules(name, pages):
    """种子数据里的每条规则是独立的「小程序」：它的 hiker://page/x 要能在它自己的 pages
    或它明确跨订阅引用（?rule=<订阅名>）的那份订阅里找到。"""
    for pg in pages:
        if pg["path"] != "seedFiles":
            continue
        try:
            files = json.loads(pg["rule"])
        except ValueError as e:
            problem(name, "seedFiles 不是合法 JSON：%s" % e)
            return
        total = 0
        for sub_title, rules in files.items():
            if not isinstance(rules, list):
                problem(name, "seedFiles[%s] 不是数组" % sub_title)
                continue
            for r in rules:
                total += 1
                if "find_rule" not in r:
                    problem(name, "%s 的规则「%s」缺 find_rule" % (sub_title, r.get("title", "?")))
                try:
                    own = {p["path"] for p in json.loads(r.get("pages") or "[]")}
                except (ValueError, TypeError):
                    own = set()
                # 只检查会执行的字段，且先剥注释
                js_blob = "\n".join(strip_js_comments(r[k]) for k in
                                    ("find_rule", "searchFind", "detail_find_rule", "sdetail_find_rule")
                                    if isinstance(r.get(k), str))
                missing = []
                for m in re.finditer(r"hiker://page/([A-Za-z0-9_]+)(?:\?rule=([A-Za-z0-9_@一-鿿]*))?", js_blob):
                    p, target_rule = m.group(1), m.group(2)
                    if p in own or p in HOST_PAGES:
                        continue
                    if target_rule:      # 跨订阅引用：目标订阅里要有这个页面
                        if target_rule in EXTERNAL_APPS:
                            continue     # 由 teaching/模板小程序/ 单独提供，见 README
                        target = files.get(target_rule)
                        if target is None:
                            missing.append("%s(跨订阅 %s 未内置)" % (p, target_rule))
                        elif not any(p in {q["path"] for q in json.loads(y.get("pages") or "[]")}
                                     for y in target):
                            missing.append("%s(跨订阅 %s 无此页)" % (p, target_rule))
                    else:
                        missing.append(p)
                if missing:
                    problem(name, "%s 的规则「%s」引用了并不存在的页面 %s"
                            % (sub_title, r.get("title", "?"), missing[:3]))
        STATS.append("%s: seedFiles 共 %d 条规则（各自的子页面独立校验）" % (name, total))


def check_paste_sample(d):
    """云剪贴板样例：口令文本 + 解码记录必须自洽（不联网也能验）。"""
    name = os.path.basename(d)
    cmd_p = os.path.join(d, "道长壁纸.command.txt")
    dec_p = os.path.join(d, "道长壁纸.decoded.json")
    if not (os.path.exists(cmd_p) and os.path.exists(dec_p)):
        problem(name, "缺 道长壁纸.command.txt / 道长壁纸.decoded.json")
        return
    cmd = io.open(cmd_p, encoding="utf-8").read().strip()
    dec = json.loads(io.open(dec_p, encoding="utf-8").read())
    parts = cmd.split("￥")
    if len(parts) != 3:
        problem(name, "口令应为 ￥ 分隔的 3 段，实际 %d" % len(parts))
        return
    if parts[1] != dec["command"]["typeKey"]:
        problem(name, "口令的 typeKey（%s）与解码记录（%s）不一致" % (parts[1], dec["command"]["typeKey"]))
    payload = parts[2]
    if payload.startswith("base64://"):
        bits = payload.split("@")
        if len(bits) < 3:
            problem(name, "base64:// 载荷应为 base64://@标题@<b64>，实际 %d 段" % len(bits))
            return
        b64, title = bits[-1], bits[-2]
        raw = base64.b64decode(b64 + "=" * (-len(b64) % 4))
        rule = json.loads(raw.decode("utf-8"))
        if title != dec["command"]["title"]:
            problem(name, "口令里的标题（%s）与解码记录（%s）不一致" % (title, dec["command"]["title"]))
        if rule.get("title") != title:
            problem(name, "规则 title（%s）与口令标题（%s）不一致" % (rule.get("title"), title))
        if set(rule) != set(dec["rule"]):
            problem(name, "解码出的规则字段集与解码记录不一致")
        STATS.append("%s: 口令 %d 字节 → 规则 %d 字段" % (name, len(cmd.encode()), len(rule)))


def check_deps():
    for d in sorted(os.listdir(BASE)):
        dp = os.path.join(BASE, d, "DEPENDENCIES.json")
        if not os.path.exists(dp):
            continue
        m = json.loads(io.open(dp, encoding="utf-8").read())
        for x in m.get("deps", []):
            want = hashlib.md5(x["url"].encode("utf-8")).hexdigest() + ".js"
            if x.get("cache") != want:
                problem(d + "/DEPENDENCIES.json", "%s 的 cache 名应为 %s" % (x["url"], want))
            if len(x.get("sha256", "")) != 64:
                problem(d + "/DEPENDENCIES.json", "%s 缺 sha256" % x["url"])
        STATS.append("%s: %d 个第三方依赖（不入库，构建时取）" % (d, len(m.get("deps", []))))


def main():
    if not os.path.isdir(BASE):
        raise SystemExit("找不到 teaching/：" + BASE)
    for d in sorted(os.listdir(BASE)):
        full = os.path.join(BASE, d)
        if not (os.path.isdir(full) and not d.startswith(".")):
            continue
        # 有 rule.json 的才是「教科书条目」；放 .hkzip 包（模板小程序）的目录只做存在性检查
        if os.path.exists(os.path.join(full, "rule.json")):
            check_one(full)
        elif d == "云剪贴板样例":
            check_paste_sample(full)
        else:
            pkgs = sorted(f for f in os.listdir(full) if f.endswith(".hkzip"))
            if not pkgs:
                problem(d, "既没有 rule.json，也没有 .hkzip 包")
            else:
                STATS.append("%s: %d 个包 %s" % (d, len(pkgs), "、".join(pkgs)))
    for d in sorted(os.listdir(BASE)):
        full = os.path.join(BASE, d)
        rp = os.path.join(full, "rule.json")
        if os.path.isdir(full) and os.path.exists(rp):
            r = json.loads(io.open(rp, encoding="utf-8").read())
            check_seed_rules(d, json.loads(r["pages"]))
    check_deps()
    for s in STATS:
        print("  " + s)
    if PROBLEMS:
        print("\n✗ check_teaching 失败（%d 项问题）" % len(PROBLEMS))
        for p in PROBLEMS:
            print("  - " + p)
        return 1
    print("\n✓ check_teaching 通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
