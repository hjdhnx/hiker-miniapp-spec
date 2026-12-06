# -*- coding: utf-8 -*-
"""
海阔小程序「不变量」机械校验器
==============================

用途：任何复刻实现都可以用本脚本对导出的规则 JSON 做合规检查。
它不检查「规则写得好不好」，只检查「实现是否会因为结构性错误而静默失效」。

用法：
    python -I check_invariants.py <rule.json|rule.zip|dir> [...]

退出码：
    0 = 全部通过
    1 = 有 FAIL
    2 = 参数错误

设计原则：
  - 只校验有源码证据的硬约束（见 _design/00-设计理念与总纲.md §7）
  - 不确定的情况标 WARN 而非 FAIL，避免误伤真实规则
  - 每条输出都带「为什么」与「怎么改」
"""

import json
import os
import sys
import zipfile

FAIL = []
WARN = []
PASS = []


def fail(code, msg, hint):
    FAIL.append((code, msg, hint))


def warn(code, msg, hint):
    WARN.append((code, msg, hint))


def ok(code, msg):
    PASS.append((code, msg))


# --------------------------------------------------------------------------
# 已知常量
# --------------------------------------------------------------------------
COL_TYPES = {
    "text_1", "text_2", "text_3", "text_4", "text_5", "text_center_1",
    "movie_1", "movie_2", "movie_3", "movie_1_left_pic", "movie_1_vertical_pic",
    "movie_1_vertical_pic_blur", "movie_3_marquee",
    "pic_1", "pic_2", "pic_3", "pic_1_full", "pic_1_center", "pic_3_square",
    "pic_1_card", "pic_2_card",
    "icon_1_search", "icon_2", "icon_2_round", "icon_3_round_fill",
    "icon_3_fill", "icon_small_3", "icon_4", "icon_4_card", "icon_small_4",
    "icon_round_4", "icon_round_small_4", "icon_5", "icon_5_no_crop",
    "icon_1_left_pic",
    "long_text", "rich_text", "avatar", "text_icon",
    "x5_webview_single", "video", "header", "footer",
    "line", "line_blank", "blank_block", "big_blank_block",
    "flex_button", "scroll_button", "card_pic_1", "card_pic_2",
    "card_pic_3", "card_pic_3_center", "card_pic_2_2", "card_pic_2_2_left",
    "input", "big_big_blank_block", "custom",
}

# URL 里合法出现的 # 标记（UrlDetector.clearTag 白名单）
TAGS = {
    "#ignoreVideo=true#", "#isVideo=true#", "#ignoreImg=true#",
    "#immersiveTheme#", "#noRecordHistory#", "#noHistory#", "#noLoading#",
    "#isMusic=true#", "#ignoreMusic=true#", "#autoPage#", "#autoReader#",
    "#pre#", "#noPre#", "#fullTheme#", "#readTheme#", "#gameTheme#",
    "#noRefresh#", "#background#", "#autoCache#", "#cacheOnly#",
    "#originalSize#", "#memoryPage#", "#fastPlayMode#", "#checkMetadata=false#",
}

TYPE_VALUES = {"video", "read", "news", "cartoon", "live", "all", "other",
               "tool", "music", "picture"}

UA_VALUES = {"auto", "mobile", "pc"}

TITLE_FORBIDDEN = set('/:*?"<>')


# --------------------------------------------------------------------------
# 单条规则校验
# --------------------------------------------------------------------------
def check_rule(rule, src="<inline>"):
    """校验一条规则，返回是否致命失败。"""
    if not isinstance(rule, dict):
        fail("R000", f"[{src}] 规则不是 JSON 对象", "顶层必须是 object")
        return False

    prefix = f"[{src}]"

    # --- I1: title ---
    title = rule.get("title")
    if not title or not isinstance(title, str):
        fail("R001", f"{prefix} title 缺失或非字符串",
             "title 是主键语义，必须非空字符串")
    else:
        bad = TITLE_FORBIDDEN & set(title)
        if bad:
            fail("R002", f"{prefix} title 含非法字符 {sorted(bad)}",
                 "不能含 / : * ? \" < >（会被当路径处理）")
        else:
            ok("R001", f"{prefix} title 合法")

    # --- I2: find_rule ---
    fr = rule.get("find_rule")
    if fr is None or fr == "":
        # 允许：有 rule 字段（历史别名）
        if rule.get("rule"):
            warn("R003", f"{prefix} 只有 rule 字段，没有 find_rule",
                 "官方主字段是 find_rule；导入时应归一化 rule → find_rule")
        else:
            fail("R003", f"{prefix} find_rule 与 rule 都为空",
                 "至少要有其一，否则无法解析")
    elif isinstance(fr, str):
        if fr.startswith("js:"):
            body = fr[3:].strip()
            if not body:
                fail("R004", f"{prefix} find_rule 是 'js:' 但代码为空",
                     "纯 JS 规则需在 js: 后写代码")
            elif "setResult" not in body and "setHomeResult" not in body \
                    and "setError" not in body and "setPreResult" not in body:
                warn("R004", f"{prefix} js: 规则未出现 setResult 系列调用",
                     "除非有意只做副作用，否则可能永远不会出列表")
            else:
                ok("R004", f"{prefix} find_rule 是 js: 且含结果回传")
        else:
            segs = fr.split("==>")[0].split(";")
            if len(segs) not in (5, 6):
                fail("R005",
                     f"{prefix} 选择器规则段数为 {len(segs)}（应为 5 或 6）",
                     "格式：列表;标题;图片;描述;链接[;col_type]")
            else:
                if len(segs) == 6 and segs[5] not in COL_TYPES:
                    warn("R005b",
                         f"{prefix} 第 6 段 col_type='{segs[5]}' 不在已知集合",
                         "未知 col_type 会兜底为 movie_3")
                ok("R005", f"{prefix} 选择器规则 {len(segs)} 段")
    else:
        fail("R003", f"{prefix} find_rule 类型错误：{type(fr).__name__}",
             "必须是 string")

    # --- I3: preRule 不应带 js: ---
    pre = rule.get("preRule")
    if isinstance(pre, str) and pre.strip().startswith("js:"):
        fail("R006", f"{prefix} preRule 带了 'js:' 前缀",
             "preRule 直接执行，不要加 js:（加了会语法错误）")

    # --- I4: pages 必须是 JSON 字符串 ---
    pages = rule.get("pages")
    pages_arr = None
    if pages is None:
        ok("R007", f"{prefix} pages 未设置")
    elif isinstance(pages, list):
        # 常见错误：直接写数组。仍继续校验内部结构，给出完整诊断
        fail("R007", f"{prefix} pages 类型为 list",
             "必须是 JSON 字符串；数组请 JSON.stringify 后放入")
        pages_arr = pages
    elif not isinstance(pages, str):
        fail("R007", f"{prefix} pages 类型为 {type(pages).__name__}",
             "必须是 JSON 字符串；数组请 JSON.stringify 后放入")
    elif pages == "":
        ok("R007", f"{prefix} pages 为空字符串（正确写法）")
    elif not pages.strip().startswith("["):
        fail("R007b", f"{prefix} pages 不以 '[' 开头",
             "宿主只解析 [ 开头的字符串；否则视为无子页面")
    else:
        try:
            pages_arr = json.loads(pages)
        except Exception as e:
            fail("R007c", f"{prefix} pages 不是合法 JSON：{e}",
                 "请 JSON.stringify 后放入")
            pages_arr = None

    if isinstance(pages_arr, list):
        paths = set()
        for k, p in enumerate(pages_arr):
            if not isinstance(p, dict):
                fail("R008", f"{prefix} pages[{k}] 不是对象",
                     "元素格式 {name,path,rule,col_type}")
                continue
            pth = p.get("path")
            if not pth:
                fail("R008b", f"{prefix} pages[{k}] 缺 path",
                     "path 是路由键，必填")
            elif not isinstance(pth, str):
                fail("R008b2", f"{prefix} pages[{k}].path 非字符串",
                     "必须是短名字符串")
            elif pth.startswith("hiker://page/"):
                fail("R008c",
                     f"{prefix} pages[{k}].path='{pth}' 带前缀",
                     "path 只写短名（如 detail.view），不带 hiker://page/")
            elif pth in paths:
                fail("R008d", f"{prefix} pages 中 path 重复：'{pth}'",
                     "path 必须唯一，否则路由命中第一个")
            else:
                paths.add(pth)
            r = p.get("rule")
            if not r:
                fail("R008e", f"{prefix} pages[{k}]('{pth}') 缺 rule",
                     "每个子页面必须有解析规则")
            elif isinstance(r, dict):
                fail("R008f",
                     f"{prefix} pages[{k}]('{pth}').rule 是对象",
                     "rule 必须是字符串（不是嵌套对象）")
            elif isinstance(r, str) and not r.startswith("js:"):
                segs = r.split("==>")[0].split(";")
                if len(segs) not in (5, 6):
                    warn("R008h",
                         f"{prefix} pages[{k}]('{pth}').rule 段数为 {len(segs)}",
                         "选择器规则应为 5 或 6 段")
            ct = p.get("col_type")
            if ct and ct != "*" and ct not in COL_TYPES:
                warn("R008g",
                     f"{prefix} pages[{k}] col_type='{ct}' 未知",
                     "会继承父规则或兜底 movie_3")
        if paths:
            ok("R008", f"{prefix} pages 共 {len(pages_arr)} 个子页面，path 校验通过")

    # --- I5: col_type 合法性 ---
    ct = rule.get("col_type")
    if ct is None or ct == "":
        warn("R009", f"{prefix} col_type 为空",
             "会兜底 movie_3；建议显式声明")
    elif ct not in COL_TYPES:
        warn("R009b", f"{prefix} col_type='{ct}' 未知",
             "非法/未知值兜底为 movie_3（不是 text_1）")
    else:
        ok("R009", f"{prefix} col_type='{ct}'")

    # --- I6: 分类/地区/年代/排序 长度一致 ---
    for dim in ("class", "area", "year", "sort"):
        n = rule.get(f"{dim}_name")
        u = rule.get(f"{dim}_url")
        if not n and not u:
            continue
        if bool(n) != bool(u):
            fail("R010",
                 f"{prefix} {dim}_name / {dim}_url 只有一个非空",
                 "两者必须同时存在或同时为空")
            continue
        if n.count("&") != u.count("&"):
            fail("R010b",
                 f"{prefix} {dim}_name 有 {n.count('&')+1} 项，"
                 f"{dim}_url 有 {u.count('&')+1} 项",
                 "名称与替换词数量必须一致（保存时会被拦）")
        else:
            ok("R010", f"{prefix} {dim} 名称/替换词数量一致")

    # --- I7: firstHeader ---
    fh = rule.get("firstHeader")
    if fh and fh not in ("class", "area", "year", "sort"):
        warn("R011", f"{prefix} firstHeader='{fh}' 非标准值",
             "标准值：class/area/year/sort；未知值 fyAll 会退化为 class_url")

    # --- I8: type ---
    t = rule.get("type")
    if t and t not in TYPE_VALUES:
        warn("R012", f"{prefix} type='{t}' 非已知值",
             "已确认取值：" + ", ".join(sorted(TYPE_VALUES)))

    # --- I9: ua ---
    ua = rule.get("ua")
    if ua and ua not in UA_VALUES and len(ua) < 20:
        warn("R013", f"{prefix} ua='{ua}' 既非 auto/mobile/pc 也不像完整 UA",
             "三档或直接填完整 UA 字符串")

    # --- I10: search ---
    su = rule.get("search_url")
    sf = rule.get("searchFind")
    if bool(su) != bool(sf):
        warn("R014", f"{prefix} search_url / searchFind 只有其一",
             "搜索需要两者都有；只有其一时搜索会失败")
    if isinstance(su, str) and su and "%" not in su and "**" not in su:
        warn("R014b", f"{prefix} search_url 里没有 ** 或 %% 占位符",
             "关键词无法注入；如确实不需要占位可忽略")
    if isinstance(sf, str) and sf and not sf.startswith("js:"):
        segs = sf.split(";")
        if len(segs) != 6:
            warn("R014c", f"{prefix} searchFind 段数为 {len(segs)}（应为 6）",
                 "搜索段序是 列表;标题;链接;描述;详情;图片（与首页不同）")

    # --- I11: detail ---
    dct = rule.get("detail_col_type")
    dfr = rule.get("detail_find_rule")
    if dct and not dfr:
        warn("R015", f"{prefix} 有 detail_col_type 但无 detail_find_rule",
             "二级样式无效")
    if isinstance(dfr, str) and dfr and not dfr.startswith("js:"):
        segs = dfr.split("==>")[0].split(";")
        if len(segs) not in (5, 6):
            warn("R015b", f"{prefix} detail_find_rule 段数为 {len(segs)}",
                 "应为 5 或 6 段")

    # --- I12: proxy 格式 ---
    px = rule.get("proxy")
    if isinstance(px, str) and px.strip():
        for line in px.splitlines():
            line = line.strip()
            if not line:
                continue
            if "=>" not in line:
                fail("R016", f"{prefix} proxy 行缺少 '=>'：{line[:40]}",
                     "格式：原地址片段=>新地址，一行一条")
            elif len(line.split("=>")) != 2:
                warn("R016b", f"{prefix} proxy 行含多个 '=>'：{line[:40]}",
                     "建议只写一对")

    # --- I13: url 关键字 ---
    url = rule.get("url")
    if isinstance(url, str) and url:
        if "fypage" in url and not url.split(";")[0].rstrip().endswith("fypage"):
            pass  # 正常
        elif "fypage" in url:
            warn("R017", f"{prefix} url 以 fypage 结尾",
                 "官方文档明确：页数规则不能放 URL 最末尾，末尾需加无效串（如 ?_t=0）")
        # 检查未在白名单的 tag（先剔除 hiker://empty## 借道传参）
        if "#" in url:
            import re
            scan = url
            # hiker://empty##<真实地址> 的 ## 是借道分隔符，不是 tag
            if scan.lower().startswith("hiker://empty##"):
                scan = scan[len("hiker://empty##"):]
            elif scan.lower().startswith("hiker://empty#"):
                scan = scan[len("hiker://empty#"):]
            for m in re.finditer(r"#[^#]+#", scan):
                tag = m.group(0)
                if tag not in TAGS and not re.fullmatch(r"#threads=\d{1,2}#", tag):
                    warn("R018", f"{prefix} url 含非白名单标记 {tag}",
                         "只有 25 个白名单标记会被剥离；其余会留在 path 里导致匹配失败")
        if url.strip() == "hiker://empty" and fr and not fr.startswith("js:"):
            warn("R019", f"{prefix} url=hiker://empty 但 find_rule 不是 js:",
                 "空页面拿不到 HTML，选择器将解析空文档")

    # --- I14: last_chapter_rule ---
    lcr = rule.get("last_chapter_rule")
    if isinstance(lcr, str) and lcr and not lcr.startswith("js:"):
        segs = lcr.split(";")
        if len(segs) != 1:
            warn("R020", f"{prefix} last_chapter_rule 段数为 {len(segs)}",
                 "该字段只取一个文本结果")

    # --- I15: title 富文本标记（提示，不是错误）---
    # 只有含 ““ 或 ‘‘ 时才走 Html.fromHtml；否则 HTML 标签原样显示
    if isinstance(title, str) and ("<" in title and ">" in title):
        has_color_mark = ("““" in title) or ("‘‘" in title)
        if not has_color_mark:
            warn("R021",
                 f"{prefix} title 含尖括号但不含颜色标记（““ / ‘‘）",
                 "setSpanText 会直接 setText，HTML 标签将原样显示；"
                 "要富文本需用 ““红字”” 语法，或改用 rich_text 样式")

    # --- I16: js: 规则里的 pdfa/xpa 未包裹 try（静态启发式）---
    if isinstance(fr, str) and fr.startswith("js:"):
        body = fr[3:]
        for api in ("pdfa(", "xpa(", "pdfa (", "xpa ("):
            if api in body:
                # 粗略判断：出现该调用且全篇没有 try
                if "try" not in body:
                    warn("R022",
                         f"{prefix} 使用了 {api.strip('( ')} 但脚本中没有 try",
                         "JSON 类 API 无 try/catch，空值会抛异常中断脚本；建议包 try")
                break

    # --- I17: title 里出现 hiker://page/ 但 pages 为空（可能拼错）---
    if isinstance(fr, str) and "hiker://page/" in fr:
        pv = rule.get("pages")
        if not pv:
            warn("R023", f"{prefix} 规则引用了 hiker://page/ 但 pages 为空",
                 "跳转目标不存在，点击会提示「找不到该页面」")

    return True


# --------------------------------------------------------------------------
# 输入加载
# --------------------------------------------------------------------------
def load_rules(path):
    """支持 .json / .hiker / .zip / 目录。返回 [(name, obj), ...]"""
    out = []
    if os.path.isdir(path):
        for root, _, files in os.walk(path):
            for f in sorted(files):
                if f.lower().endswith((".json", ".hiker", ".txt")):
                    p = os.path.join(root, f)
                    out.extend(load_rules(p))
        return out

    low = path.lower()
    if low.endswith(".zip") or ".hk" in low:
        try:
            with zipfile.ZipFile(path) as z:
                for n in z.namelist():
                    if n.lower().endswith(("rule.json", ".hiker", ".json")):
                        raw = z.read(n).decode("utf-8", "replace")
                        for obj in parse_text(raw):
                            out.append((f"{os.path.basename(path)}:{n}", obj))
        except Exception as e:
            fail("F001", f"无法读取 zip {path}: {e}", "确认是合法 zip")
        return out

    try:
        raw = open(path, encoding="utf-8", errors="replace").read()
    except Exception as e:
        fail("F002", f"无法读取 {path}: {e}", "检查路径")
        return out

    for obj in parse_text(raw):
        out.append((os.path.basename(path), obj))
    return out


def parse_text(raw):
    """从文本里提取规则对象。支持：裸 JSON / 口令 / 数组 / NDJSON。"""
    raw = raw.strip()
    if not raw:
        return []

    # 1) 口令：...￥home_rule￥<content>
    for sep in ("￥", "$"):
        if sep in raw and raw.count(sep) >= 2:
            parts = raw.split(sep)
            if len(parts) >= 3:
                key, content = parts[1].strip(), sep.join(parts[2:]).strip()
                if key in ("home_rule", "home_rule_v2"):
                    if content.startswith("base64://@"):
                        try:
                            import base64
                            seg = content.split("@")
                            if len(seg) >= 3:
                                dec = base64.b64decode(seg[2].strip()).decode(
                                    "utf-8", "replace")
                                return [x for x in parse_text(dec)]
                        except Exception:
                            pass
                    return [x for x in parse_text(content)]
                if key == "home_rule_url":
                    warn("F003", "这是订阅地址口令，不是规则本体",
                         "需要先下载该 URL 得到规则数组")
                    return []

    # 2) 直接 JSON
    for candidate in (raw, raw[raw.find("{"):raw.rfind("}") + 1] if "{" in raw else ""):
        if not candidate:
            continue
        try:
            obj = json.loads(candidate)
        except Exception:
            continue
        if isinstance(obj, dict):
            return [obj]
        if isinstance(obj, list):
            return [x for x in obj if isinstance(x, dict) or isinstance(x, str)]

    # 3) NDJSON：每行一个 JSON
    out = []
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


# --------------------------------------------------------------------------
# 主流程
# --------------------------------------------------------------------------
def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2

    total = 0
    for arg in argv[1:]:
        for name, obj in load_rules(arg):
            total += 1
            if isinstance(obj, str):
                # 可能是 base64 或嵌套
                for sub in parse_text(obj):
                    check_rule(sub, f"{name}#str")
                continue
            check_rule(obj, name)

    print("=" * 68)
    print("海阔小程序不变量校验报告")
    print("=" * 68)
    print(f"检查规则数：{total}")
    print(f"通过：{len(PASS)}   警告：{len(WARN)}   失败：{len(FAIL)}")
    print()

    if FAIL:
        print("── 失败（必须修复，否则实现会静默失效）" + "─" * 26)
        for code, msg, hint in FAIL:
            print(f"  ✗ [{code}] {msg}")
            print(f"      → {hint}")
        print()

    if WARN:
        print("── 警告（可能影响兼容性）" + "─" * 42)
        for code, msg, hint in WARN:
            print(f"  ! [{code}] {msg}")
            print(f"      → {hint}")
        print()

    if not FAIL and not WARN:
        print("全部通过，未发现结构性问题。")

    print("=" * 68)
    print("说明：本脚本只校验「结构性硬约束」。规则逻辑是否正确、")
    print("      目标站是否可达，需要跑真实解析才能判断。")
    return 1 if FAIL else 0


if __name__ == "__main__":
    # Windows 控制台默认 GBK，统一转 UTF-8 避免 UnicodeEncodeError
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main(sys.argv))
