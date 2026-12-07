# -*- coding: utf-8 -*-
"""从原始道德经包生成「离线教科书版」的 rule.json。

    python -I teaching/道德经离线版/tools/make_rule.py <道德经原包>

只改五处，其余（订阅层、七个页面、hijackEnv、funcTools）逐字保留：
  1. title / icon / group 换成离线版标识
  2. preRule：订阅源指向本地，首启动把「内置订阅列表 + 六份真实规则集」落盘
  3. pages：追加 localRules（内置样例）、seedSub / seedConfig / seedFiles（订阅与数据种子）
  4. libs 页：$hiker 改从 URL 载入（命中 libs.zip 里的 md5 缓存，不联网）
  5. 依赖：subscribe.js / $hiker.js / File.js / fileSelect.js 由 build_package.py 打进 libs.zip

内置的六份订阅来自 ruleCache 快照里「引用本地文件且不含凭据」的那几个，
原始数据放在 teaching/道德经离线版/subscriptions/（作者本人作品，可入库）。
"""
import io
import json
import os
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLE = "道德经离线版"
BASE = "hiker://files/rules/dzHouse/ruleCache/"
SUBS_DIR = os.path.join(HERE, "subscriptions")

# 内置订阅：本地数据文件名 -> 订阅标题。只收 ruleCache 里「url 指向本地文件」且已扫过无凭据的那几份。
SUBS = [
    ("批处理", "批处理"),
    ("biubiu", "biubiu"),
    ("DR书签", "DR书签"),
    ("聚听书", "聚听书"),
    ("磁力集", "磁力集"),
    ("软件资源", "软件资源"),
]
DEFAULT_SUB = "DR书签"          # DR 类规则最多、最能验证模板链
DEFAULT_TAB = True              # 分类自定义开

# 内置小程序：订阅里的规则会跨小程序引用页面（`hiker://page/x?rule=<名字>`）。
# 这些包在导入 App 前必须先装好，否则那几条规则会报「找不到页面」。
REQUIRED_APPS = ["模板·Q", "云盘汇影", "DR模板", "CMS模板", "道长仓库Pro"]

PRE_RULE_T = """putMyVar('myCollection', MY_RULE.title);
putMyVar('remoteUrl', 'BASE_SUB.json');
// 首启动：把内置订阅列表、配置与六份规则集落到本地；已存在则不覆盖，用户的改动会保留
try {
    const base = 'BASE';
    const page = (p) => JSON.parse(fetch('hiker://page/' + p + '?rule=' + MY_RULE.title)).rule;
    if (!fileExist(base + 'sub.json')) {
        writeFile(base + 'sub.json', page('seedSub'));
        writeFile(base + 'config.json', page('seedConfig'));
        log('离线版：已写入订阅列表与配置');
    }
    // 规则集逐个补齐（缺哪份补哪份，不妨碍用户删过的）
    const files = page('seedFiles');
    for (const f in files) {
        if (!fileExist(base + f + '.json')) writeFile(base + f + '.json', files[f]);
    }
    if (!fileExist(base + 'cmsData.json')) writeFile(base + 'cmsData.json', files['DEFAULT_SUB']);
    if (!fileExist('disableHome')) saveFile('disableHome', '1');   // 首页时钟天气要联网，默认关
    // 前置小程序检查：订阅里的规则会跨小程序引用页面（hiker://page/x?rule=<名字>）。
    // 缺哪个就提示先装哪个——这是「离线但不静默失败」。
    const required = ['模板·Q', '云盘汇影', 'DR模板', 'CMS模板', '道长仓库Pro'];
    const missing = required.filter((t) => {
        const r = fetch('hiker://home@' + t);
        return !r || r === 'null';
    });
    if (missing.length) {
        log('缺前置小程序：' + missing.join('、') + '（先导入 teaching/模板小程序/dist/ 里的同名包）');
    }
} catch (e) {
    log('离线初始化失败:' + e.message);
}
$.require('hiker://page/libs');"""


def build_pre_rule():
    return (PRE_RULE_T
            .replace("BASE_SUB.json", BASE + DEFAULT_SUB + ".json")
            .replace("'BASE'", "'" + BASE + "'")
            .replace("'DEFAULT_SUB'", "'" + DEFAULT_SUB + "'"))


def load_subs():
    """返回 ({文件名: 规则数组}, 订阅列表)。文件缺失时直接报错——宁可构建失败也不要出半包。"""
    files, subs = {}, []
    for fn, title in SUBS:
        p = os.path.join(SUBS_DIR, fn + ".json")
        if not os.path.exists(p):
            raise SystemExit("缺订阅数据：%s（从 ruleCache 快照里拷到 subscriptions/）" % p)
        arr = json.loads(io.open(p, encoding="utf-8").read())
        if not isinstance(arr, list) or not arr:
            raise SystemExit("%s 不是非空数组" % p)
        for r in arr:
            if not isinstance(r, dict) or "find_rule" not in r:
                raise SystemExit("%s 里有条目缺 find_rule：%s" % (p, str(r)[:60]))
        files[title] = arr
        subs.append({
            "title": title,
            "url": BASE + title + ".json",
            "desc": BASE + title + ".json",
            "tabModify": DEFAULT_TAB,
            "active": False,        # 不参与「更新全部」，离线时不发请求
            "code": "",
        })
    return files, subs


def build_seed_sub(subs):
    return json.dumps(subs, ensure_ascii=False, separators=(",", ":"))


def build_seed_cfg():
    return json.dumps({"now": DEFAULT_SUB, "showMode": "详细"},
                      ensure_ascii=False, separators=(",", ":"))


SAMPLE = [{
    "title": "离线示例·静态列表",
    "author": "教科书", "url": "hiker://empty", "version": 1, "col_type": "movie_3",
    "class_name": "", "class_url": "", "area_name": "", "area_url": "",
    "sort_name": "", "sort_url": "", "year_name": "", "year_url": "",
    "type": "video", "ua": "mobile", "preRule": "", "pages": "[]",
    "last_chapter_rule": "", "params": {}, "group": "", "icon": "hiker://images/icon1",
    "search_url": "", "searchFind": "", "detail_find_rule": "", "detail_col_type": "",
    "sdetail_find_rule": "", "sdetail_col_type": "",
    "find_rule": "js:\nsetResult([{title:'静态条目',desc:'完全由 JS 生成，不联网',url:'hiker://empty'}])",
}]


def main(apk_zip):
    with zipfile.ZipFile(apk_zip) as z:
        rule = json.loads(z.read("rule.json").decode("utf-8"))
    assert rule["title"] == "道德经", rule["title"]

    files, subs = load_subs()

    rule["title"] = TITLE
    rule["icon"] = "hiker://images/icon1"
    rule["group"] = "#️⃣教科书"
    rule["preRule"] = build_pre_rule()

    pages = json.loads(rule["pages"])
    assert all(p["path"] not in ("localRules", "seedSub", "seedConfig", "seedFiles") for p in pages)

    libs = next(p for p in pages if p["path"] == "libs")
    old = 'rc("hiker://files/rules/js/$hiker.js", -1);'
    assert libs["rule"].count(old) == 1, "libs 页的 $hiker 载入方式变了，改脚本前先核对"
    libs["rule"] = libs["rule"].replace(
        old, 'rc("https://dr.playdreamer.cn/js/$hiker.js", -1); // 离线版：命中随包的 md5 缓存')

    pages.append({"col_type": "text_1", "name": "内置样例", "path": "localRules",
                  "rule": json.dumps(SAMPLE, ensure_ascii=False, separators=(",", ":"))})
    pages.append({"col_type": "text_1", "name": "订阅种子", "path": "seedSub",
                  "rule": build_seed_sub(subs)})
    pages.append({"col_type": "text_1", "name": "配置种子", "path": "seedConfig",
                  "rule": build_seed_cfg()})
    pages.append({"col_type": "text_1", "name": "规则集种子", "path": "seedFiles",
                  "rule": json.dumps(files, ensure_ascii=False, separators=(",", ":"))})
    rule["pages"] = json.dumps(pages, ensure_ascii=False, separators=(",", ":"))

    out = os.path.join(HERE, "rule.json")
    with io.open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rule, f, ensure_ascii=False, indent=1)
        f.write("\n")
    total = sum(len(v) for v in files.values())
    print("wrote %s（%d 字符）" % (out, len(json.dumps(rule, ensure_ascii=False))))
    print("内置订阅 %d 份，规则 %d 条：%s" % (
        len(files), total, "、".join("%s(%d)" % (k, len(v)) for k, v in files.items())))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
