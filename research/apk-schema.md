# 海阔视界（Hiker）「小程序」技术参考 — 工程结构 / 数据格式 / 加载执行 / JS API / 导入导出

> 目标包：`com.hikerview.secure`，版本 **hiker-8.83**，本仓库内改造包构建号 **`8.83-safe10`**（见 §7.1，`/test` 返回 `"app":"hiker-safe"`）。
> 反编译来源：`/root/rev/apk/原包.apk` → apktool 全量 smali（`/root/rev/out/pending/apktool/smali*/`，14 个 dex）+ jadx 部分源码（`/root/rev/out/pending/jadx/sources/`）+ 资源（`res/`）+ 已导出 assets（`/tmp/assets_scan/assets/`）+ 内置开发者手册（`/root/hiker/docs/builtin-help.md`）。
> 约定：凡本文标注 **〔待验证〕** 的条目，均表示「smali 证据不足或未逐一走到运行期分支」，不做臆测；其余结论均给出来源文件（必要时行号）。

---

## 0. 一分钟速览（给要改小程序的人）

| 问题 | 结论 | 出处 |
|---|---|---|
| 小程序是什么 | 一条 `ArticleListRule` 记录（LitePal/SQLite `hiker.db` 表），加一堆可选的**打包目录**（data/data2/libs/require.json） | `ui/home/model/ArticleListRule.smali` |
| 最小可用字段 | `title` + `url` + `find_rule`（`col_type` 缺省回落 `text_1`） | §1.4 |
| 列表怎么解析 | `find_rule` 走「选择器语法」或 `js:` 前缀；`js:` 直接进 Rhino 引擎 | §3 |
| 子页面 | `pages` 是 **JSON 数组字符串**，元素 `{name,path,rule,col_type,params}`，用 `hiker://page/<path>?…` 进入 | §2 |
| 分享/导入包 | `.hk小程序.zip`（内含 `rule.json`+`libs.zip`+`data.zip`+`data2.zip`+`require.json`）、`.hk合集.zip`、`.hkpkg`/`.hkzip`（中间后缀）、`base64://@标题@b64` 口令 | §5 |
| JS 能调多少 API | **169 个**注册方法（168 个不重复 JS 名，`refresh` 被两个 Java 方法共用） | §4 |
| 自动化测试入口 | 改造包 LAN 服务 `http://手机IP:52020/safeEval`（POST JSON / GET query） | §7.4 |

---

## 1. 规则对象：`ArticleListRule` / `ArticleListRuleJO`

### 1.1 类结构

```
com.example.hikerview.ui.home.model.ArticleListRule
  extends org.litepal.crud.LitePalSupport  implements Cloneable, Comparable<ArticleListRule>
```

- 位置：`/root/rev/out/pending/apktool/smali_classes2/com/example/hikerview/ui/home/model/ArticleListRule.smali`（2194 行，42 个实例字段）
- 序列化框架：**fastjson**（字段用 `@JSONField(ordinal=…)` 固定顺序，便于分享时字段顺序稳定）
- 持久化框架：**LitePal**（`assets/litepal.xml`：`<dbname value="hiker"/>`，`<version value="54"/>`，已映射 `com.example.hikerview.ui.home.model.ArticleListRule`）
- 表名按 LitePal 默认规则为类名小写（`articlelistrule`）；未加 `@Table` 注解 〔待验证：实际库内表名〕

### 1.2 全字段表（含 JSON 语义）

`ordinal` 取自 smali 里的 `@JSONField(ordinal=0x..)`；「导出」列指分享/口令里是否出现（受 `JSONPreFilter.getShareFilter()` 过滤，见 §1.3）。

| 字段 | 类型 | ordinal | 含义 | 导出 | 出处/备注 |
|---|---|---|---|---|---|
| `title` | String | 0x1 | 小程序名称，**主键语义**（DB 查询 `title = ?`） | 是 | `ArticleListRule.smali:238` |
| `author` | String | 0x2 | 作者 | 是 | 仅展示 |
| `version` | int | 0x3 | 规则版本号（整数，用于更新比较/提示） | 是 | 分享不改写；`require` 版本另算 |
| `url` | String | 0x4 | 首页地址 | 是 | 支持 `hiker://empty` 等伪地址 |
| `type` | String | 0x4 ⚠ | 规则类型（`video`/`music`…） | 是 | 与 `url` **ordinal 重复**（历史追加痕迹）；完整取值枚举在代码内数组，〔待验证〕 |
| `col_type` | String | 0x5 | 首页列表样式 | 是 | 枚举见 §1.5；空/非法回落 `text_1` |
| `class_name` | String | 0x6 | 分类显示名，`&` 分隔 | 是 | 与 `class_url` 一一对应 |
| `class_url` | String | 0x7 | 分类值，`&` 分隔 | 是 | |
| `area_name` / `area_url` | String | 0x8 / 0x9 | 地区（显示名/值） | 是 | saveRule 会校验两串长度一致（§7.3） |
| `sort_name` / `sort_url` | String | 0xa / 0xb | 排序 | 是 | |
| `year_name` / `year_url` | String | 0xa / 0xb ⚠ | 年份 | 是 | 与 sort_* **ordinal 重复** |
| `find_rule` | String | 0xc | 列表解析规则（选择器语法 或 `js:`） | 是 | §3 |
| `chapter_find` | String | 0xd | 章节解析规则 | 是 | 阅读类 |
| `movie_find` | String | 0xe | 影视解析规则 | 是 | |
| `searchFind` | String | 0xf | 搜索结果解析规则 | 是 | 注意大小写：`searchFind` |
| *（0x10 空位）* | — | — | 历史字段已删 | — | 仅说明 ordinal 跳号 |
| `search_url` | String | 0x11 | 搜索地址，`**`=关键词占位 | 是 | |
| `titleColor` | String | 0x12 | 标题颜色（`#AARRGGBB`） | 是 | |
| `group` | String | 0x13 | 分组名 | 是 | 首页按 `group` 分栏 |
| *（0x14–0x18 空位）* | — | — | 历史字段已删 | — | |
| `detail_col_type` | String | 0x19 | 二级详情样式 | 是 | |
| `detail_find_rule` | String | 0x1a | 二级详情解析规则 | 是 | |
| `sdetail_col_type` | String | 0x1b | 二级「搜索/简版」详情样式 | 是 | `s`=second/simple，代码中与 detail 分支并列 |
| `sdetail_find_rule` | String | 0x1c | 二级「搜索/简版」详情规则 | 是 | |
| `ua` | String | 0x1d | UA 模式：`auto`/`mobile`/`pc`（`constants/UAEnum`） | 是 | 空值按 `mobile` 处理（`SafeEvalHelper`） |
| `preRule` | String | 0x1e | JS 预处理（无需 `js:` 前缀，返回前执行） | 是 | §3.6 |
| `pages` | String | 0x1f | 子页面 **JSON 数组字符串**（见 §2） | 是 | 非数组开头则视为「无子页面」 |
| `proxy` | String | 0x1f ⚠ | 网络代理（网页代理规则） | 是 | 与 `pages` **ordinal 重复** |
| `icon` | String | 0x20 | 图标（`#AARRGGBB` 纯色 或 图片 URL） | 是 | demo 里是 `#ff6354ef` |
| `firstHeader` | String | 无 | 首页首行 header 渲染标记（`home.json` 取 `class`） | 是（无注解，故不在过滤名单） | 使用点：`ui/home/ArticleListAdapter.smali:2762`；语义〔待验证〕 |
| `last_chapter_rule` | String | 无 | 最新章节规则 | 是 | 可被 JS `setLastChapterRule` 动态改 |
| `params` | String | 无 | 页面附加参数（`@Column(ignore=true)`） | 视 fastjson 默认（非 null 才输出） | 运行期由 `setPageParams` 写入（§4）〔待验证：持久化行为〕 |
| `storage` | String | 无 | 规则私有存储（`serialize=false, deserialize=false`） | **否** | 使用点 `ui/home/MainActivity.smali:21682`；语义〔待验证〕 |
| `gmtCreate` | long | 无 | 创建时间（`serialize=false, deserialize=false`） | 否 | |
| `gmtModified` | long | 无 | 修改时间 | **否**（在 share filter 排除名单） | |
| `lastUseTime` | long | 无 | 最近使用时间（`serialize=false`） | 否 | 「最近使用」排序用 |
| `orderIndex` | int | 无 | 首页排序（`@Column(ignore=true)`，默认 `0x7fffffff`） | 否 | 构造函数里 `iput v0, orderIndex` |
| `pinYin` | String | 无 | 标题拼音（搜索用，`serialize=false`） | 否 | `getPinYin()` 为空时置 `""` |
| `selected` / `batchDeleting` | boolean | 无 | UI 状态（`serialize=false`, `@Column(ignore=true)`） | 否 | |
| `displayName` | String | 无 | 显示名（`@Column(ignore=true)`） | 否 | 在 share filter 排除名单 |
| *（计算属性）* `pageList` | List | — | `getPageList()`：把 `pages` 解析成 `List<ArticleListPageRule>` | 否（filter 排除） | §2.1 |

> **必读**：`ordinal` 有 3 组重复（`url`/`type`=0x4、`sort_*`/`year_*`=0xa&0xb、`pages`/`proxy`=0x1f）。fastjson 的 `ordinal` 只影响输出顺序，不影响解析；重复说明这些字段是**后期追加**在同一位置。反序列化按字段名匹配，所以**新增字段不会破坏老规则**。

### 1.3 JSON 导出过滤：`JSONPreFilter`

`smali/com/example/hikerview/constants/JSONPreFilter.smali`

- `filter0()` 统一排除：`associatedModelsMap*`（LitePal 内部）、`fieldsToSetToDefault`、`listToClear*`、`saved`、`order`、`id`、`gmtCreate`、`gmtModified`、`lastUseTime`、`displayName`
- `getShareFilter()` 再排除：`storage`、`pageList`
- `getShareFilter2(boolean)` 会把 `gmtModified` 从排除名单里移除（同步场景要时间戳）
- `getSimpleFilter()`：另一个极简 filter（同步/备份用）

**结论**：分享出去的标准 JSON **不含** `id/order/gmtCreate/gmtModified/lastUseTime/displayName/storage/pageList`；`params/firstHeader/last_chapter_rule` 无 `@JSONField`，取值非 null 时会带出去。

### 1.4 必填 / 最小可用集合

| 场景 | 必需字段 | 依据 |
|---|---|---|
| 能被保存/被 `/saveRule` 接受 | `title`（非空） | `DlanWebController.saveRule` → `errorMsg:解析数据失败，标题不能为空`；`SafeEvalHelper` → `title required in rule JSON` |
| 能跑出列表 | `title` + `url` + `find_rule`（或 `find_rule` 为 `js:` 且 JS 内自行 `fetch`） | `ArticleListModel.parse` → `HomeParser.findList` |
| 显示正常 | 建议显式给 `col_type`（缺省回落 `text_1`，见 `HomeParser.smali:720`） | |
| 搜索 | `search_url` + `searchFind` | `SearchParser` |
| 二级页 | `detail_find_rule`（+`detail_col_type`） | `DetailUIHelper` |

**最小可用样例**（能过 `/saveRule` 且能出结果）：

```json
{
  "title": "最小示例",
  "url": "https://example.com/list",
  "col_type": "text_1",
  "find_rule": "body&&li;a&&Text;a&&href"
}
```

> 字段类型必须匹配：`version` 是 **int**（传 `"1.2"` 会解析失败或截断，〔待验证〕）；其余字符串字段传数字会被 fastjson 宽松转换（`1` → `"1"`）。

### 1.5 常用枚举

**`col_type`（`constants/ArticleColTypeEnum`，共 60+ 个）**

```
text_1 text_2 text_3 text_4 text_5 text_center_1
movie_1 movie_2 movie_3 movie_1_left_pic movie_1_vertical_pic movie_1_vertical_pic_blur movie_3_marquee
pic_1 pic_2 pic_3 pic_1_full pic_1_center pic_3_square pic_1_card pic_2_card
icon_1_search icon_2 icon_2_round icon_3_round_fill icon_3_fill icon_small_3 icon_4 icon_4_card
icon_small_4 icon_round_4 icon_round_small_4 icon_5 icon_5_no_crop icon_1_left_pic
long_text rich_text avatar text_icon line line_blank blank_block big_blank_block big_big_blank_block
card_pic_1 card_pic_2 card_pic_2_2 card_pic_2_2_left card_pic_3 card_pic_3_center
flex_button scroll_button input x5_webview_single video header footer
```

**`ua`**：`auto` / `mobile` / `pc`（`constants/UAEnum`；JS 侧另有 `MY_UA.mobileUa` / `MY_UA.pcUa`）
**`type`**：`video`、`music` 在 assets 实例中出现；其余取值 〔待验证〕

### 1.6 `ArticleListRuleJO`（导入导出/Web 端 DTO）

`smali_classes2/com/example/hikerview/ui/home/model/ArticleListRuleJO.smali`

- 与 `ArticleListRule` 字段基本一一对应，**差异**：
  - 多 `adBlockUrls`（String）——广告拦截 url，仅 JO 有 → 较新字段
  - 多 `order`（int）——与 `orderIndex` 对应的传输字段
  - 少 `storage`/`params`/`displayName`/`pinYin`/`selected`/`batchDeleting`/`orderIndex`/`gmt*`/`lastUseTime`
- 生命周期方法：`ArticleListRule.fromJO(JO)`（`ArticleListRule.smali:1024`）、`ArticleListRuleJO(ArticleListRule)`（构造拷贝）
- **凡是「打包/口令/HTTP 接口」进出，走 JO 这一层**；落库前必须 `fromJO` 转成实体。

---

## 2. `pages`：子页面结构

### 2.1 存储形态 vs 运行形态

| | 形态 | 类型 | 出处 |
|---|---|---|---|
| 落库/JSON | `pages` | **String**，内容必须是 **JSON 数组**（`[` 开头），否则视为空 | `ArticleListRule.smali:149`（字段）、`getPageList()` 见证据 E2 |
| 运行期 | `List<ArticleListPageRule>` | `ArticleListPageRule` | `ArticleListRule.getPageList()`；解析失败 catch 后返回空 List |
| 编辑器缓存 | `PageEditor.pages`（静态） | `PageEditor.init(list)/getPages()/getPageByName()/getPageByPath()` | `ui/rules/page/PageEditor.smali` |

**`ArticleListPageRule` 字段**（`smali_classes2/com/example/hikerview/ui/home/model/ArticleListPageRule.smali`）：

| 字段 | 类型 | JSON key | 含义 |
|---|---|---|---|
| `name` | String | `name` | 子页面**显示名**（标题） |
| `path` | String | `path` | 子页面**路径标识**（手册里写作「标识」，即 `hiker://page/<path>` 的那段） |
| `rule` | String | `rule` | 子页面**自己的解析规则**（覆盖父规则的 `find_rule`） |
| `col_type` | String | `col_type` | 子页面列表样式 |
| `params` | `Map` | `params` | 运行期注入的 query 参数（`getParamsByUrl` 结果），**不要写进 JSON** |
| `parent` | String | `parent` | 运行期：父级标识/父 title |
| `parentRule` | `ArticleListRule` | — | 运行期：父规则对象（不序列化进 pages） |

**结论（一句话）**：`pages` = `[{"name":"显示名","path":"标识","rule":"子页面find_rule","col_type":"样式"}]`，进入方式是 `hiker://page/<标识>[?key=value&…]`。

### 2.2 `标识#参数` 语法（`#` 分隔）

`hiker://page/` 之后、`?` 之前是 **path（标识）**；夹在其中的 `#…#` 段是**内联标记**，由 `UrlDetector.clearTag()` 按**白名单**剥离（不是自由参数！不在白名单里的 `#` 段不会被清掉）。
另一处来源是 `PageParser.getNextPage` 的 `split(";")[0]` + `splitUrlByQuestionMark()[0]`，即 **`;` 之后的内容对 path 匹配无意义**。

**`clearTag` 白名单全量**（`ui/browser/model/UrlDetector.smali`，正则项已标注）：

```
#autoCache# #autoPage# #autoReader# #background# #cacheOnly# #checkMetadata=false#
#fastPlayMode# #fullTheme# #gameTheme# #ignoreImg=true# #ignoreMusic=true# #ignoreVideo=true#
#immersiveTheme# #isMusic=true# #isVideo=true# #memoryPage# #noHistory# #noLoading#
#noPre# #noRecordHistory# #noRefresh# #originalSize# #pre# #readTheme#
#threads=\d{1,2}#      ← 唯一带参数的标记（并发线程数）
```

实测/证据中的写法（全部来自代码内字符串）：

| 写法 | 含义 | 出处 |
|---|---|---|
| `hiker://page/item#noRecordHistory##noHistory#` | 打开子页面 `item`，带 `noRecordHistory`/`noHistory` 标记（不记录足迹/历史） | `ui/setting/office/PlayerOfficerKt.smali:204`、`BrowserOfficer.smali:1571` |
| `hiker://page/epub#autoCache#?p=` | 子页面 `epub` + `autoCache` 标记 + 查询参数 | `ui/home/reader/EpubFile.smali:951` |
| `hiker://page/txtParser.view?rule=` | 子页面 path 可带 `.`（点号），`rule` 参数直接内联规则 | `ui/download/DownloadRecordsFragment.smali:2281` |
| `hiker://page/loadDm?rule=云盘君.简&title=` | 直接指定 `rule` 参数（引用**另一个小程序**的规则） | `ui/video/VideoPlayerActivity.smali:16173` |
| `danmu#1` / `danmu#` | 弹幕子页面约定（`path=danmu`，`#1` 为参数位） | `ui/video/DanmuSearchPopup.smali:1498,1552` |
| `intent#js#` | 首页/工具入口的 intent 分发标记（JSON 里以 `"intent#js#"` 形式出现） | `ui/home/MainActivity.smali:14579,14667` |
| `search#` / `home#` | 搜索页 / 首页特殊标识（对应 `search_url`、`hiker://home`） | 〔待验证：未在 smali 里找到字面量，逻辑上由 path 匹配 `search`/`home` 处理；见 §2.3 的 path 匹配分支〕 |

> **标题 vs 标识怎么区分**：`name` 只用于**显示**（页面标题/下拉列表），`path` 才是**路由键**。解析时只拿 `path` 与 URL 里的标识做 `equals` 比较（`PageParser.smali`，见 E-§2.3）。所以：**中文名可以随意改，改 `path` 会让所有旧链接失效**。

### 2.3 解析链路：`PageParser`

`smali/com/example/hikerview/service/parser/PageParser.smali`

```
isPageUrl(url)                        // url.startsWith("hiker://page/")
  └─ getNextPage(rule, pageUrl, parentUrl)
       ├─ params = HttpParser.getParamsByUrl(pageUrl)
       ├─ 若 params["rule"] 存在且非空 → 当成"另一个小程序"的 title
       │     LitePal.where("title = ?", title).findFirst(ArticleListRule)
       │     找不到 → throw ParseException("找不到“<title>”这个小程序")
       ├─ path = pageUrl.split(";")[0] → splitUrlByQuestionMark()[0]
       │         → StringUtils.replaceOnce(path, "hiker://page/", "")
       │         → UrlDetector.clearTag(path)
       ├─ 遍历 rule.getPageList()：ArticleListPageRule.path.equals(path)
       │     命中 → setParent(tag)/setParentRule(rule)/setParams(params) → 返回
       │     未命中 → throw ParseException("找不到“<path>”这个页面")
       └─ rule == null → throw ParseException("找不到对应的小程序")
```

`getNextPage` 拿到 `ArticleListPageRule` 后把它「压平」成一个新的 `ArticleListRule`（`PageParser.smali` 内 `new-instance ArticleListRule` 段）：

- `setFind_rule(pageRule.getRule())`（子页面规则覆盖父规则）
- `setCol_type(pageRule.getCol_type())`（为空则沿用父规则 `col_type`）
- `setTitle(...)`、`setUrl(...)`
- 特殊标记处理：URL 含 `#noHistory#` → 打开后去掉该标记且不记历史；含 `#autoPage#` → `FilmListActivity.tempParentData = null`（自动分页重置）

`goPageByPageUrl(Activity, url)`：`getNextPage` → `FilmListActivity.putTempRule(JSON.toJSONString(rule))` → `startActivityForResult(..., 2)`，`parentTitle`/`parentUrl` 一并放进 Intent。

### 2.4 编辑入口

| 类 | 作用 |
|---|---|
| `ui/home/ArticleListRuleEditActivity` | 主编辑页；`getPageList()` → `PageEditor.init(list)`（`ArticleListRuleEditActivity.smali:2312`） |
| `ui/rules/page/PageEditor` | 子页面内存表：`init/getPages/setPages/getPageByName/getPageByPath/update/delete/isNameExist` |
| `ui/rules/page/ArticleListPageRuleEditActivity` | 单个子页面编辑页（拼 `hiker://page/` 预览） |

> **注意**：`RuleWindowActivity` 在本版本**不存在**（全量 smali 无此类）。窗口化相关逻辑在 `ui/home/FilmListActivity` + `ui/home/model/RouteBlocker`。

---

## 3. 执行链路：从 `find_rule` 到 `JSEngine`

### 3.1 首页主链路

```
ArticleListModel.process("ARTICLE_LIST", callback)
  └─ ArticleListModel.parse(url, page, rule, callback, autoPage)   // params 见 §7.4
       ├─ preRule 预处理（若有）→ JSEngine.evalJS
       ├─ 组 URL（class_url/year_url/area_url/sort_url + page 规则）
       ├─ HttpHelper.fetch(…)  → html
       ├─ HomeParser.findList(html, col_type, rule, url, …, page, extraMap, callback)
       │    ├─ rule.startsWith("js:") → extraMap.put("MY_PAGE", page)
       │    │     → JsEngineBridge.parseHomeCallBack(js, col_type, rule, url, extraMap, …, callback)
       │    └─ 否则 → 选择器解析 → callback.bindArrayToView(...)
       └─ 错误 → callback.error("JS解析失败"/…, msg, "404", e)
```

- `HomeParser.findList` 签名（`smali/com/example/hikerview/service/parser/HomeParser.smali:33`）：
  `findList(String html, String col_type, ArticleListRule rule, String url, String baseUrl, int page, Map extra, BaseCallback cb)`
- 搜索/合集/二级分别走 `SearchParser` / `CollectionParser` / `CommonParser`，同样有 `startsWith("js:")` 分流。

### 3.2 `js:` 分流与桥接

| 类 | 方法 | 说明 |
|---|---|---|
| `service/parser/JsEngineBridge` | `parseHomeCallBack(js, col_type, rule, url, extraMap, ruleKey, actionType, BaseCallback)` | 首页/列表 |
| | `parseLastChapterCallback(...)` | 最新章节 |
| | `parseCallBack(...)` ×2（`SearchEngine`+`SearchJsCallBack` / `MovieRule`+`OnFindCallBack`） | 搜索 / 影视 |
| `JsEngineBridge$1` | `onSuccess/bindArrayToView/onUpdate/showErr` | 回调适配；`showErr` 里 `callback.error("JS解析失败", msg, "404", null)` |

`JsEngineBridge` 内部 `runASync(Runnable)` → 组装 JS 前置串 → `JSEngine.evalJS(前置串+用户JS, "error:")`。

### 3.3 注入给 JS 的全局变量（重点）

注入是**调用方拼接前导 JS 字符串**完成的，不是 JSEngine 内部硬编码。统一构造函数：

```java
// JSEngine.generateMY(String name, Object value)  —— JSEngine.smali:16230
value == null   → "var NAME = null;\n"
value instanceof String → "var NAME = '<escapeJavaScriptString(value)>';\n"
其它            → "var NAME = <JSON.toJSONString(value)>;\n" +
                  "var <name小写> = JSON.parse(<上面那串>);\n"
```

| 变量 | 赋值点 | 值 |
|---|---|---|
| `MY_URL` | `JSEngine.getMyUrl(url)`（`JSEngine.smali` ~17352）→ `var MY_URL='…'; var MY_HOME='…'` | 当前请求地址（`StringUtil.getHome(url)` 得到 `MY_HOME`） |
| `MY_PAGE` | `HomeParser.smali:87`、`SearchParser.smali:177`、`CollectionParser$1.smali:158` → `extraMap.put("MY_PAGE", page)` | 页码（int） |
| `MY_CLASS_NAME` / `MY_CLASS_URL` | `CommonParser.smali:2094/2103`、`ui/rules/HighLightEditActivity.smali:1709/1715` | 当前分类名/值（**注意：只有这两个**，没有 `MY_CLASS`） |
| `MY_DIR` | 赋值点 `ui/setting/file/FileBrowserActivity.smali:2195`；JSEngine 侧有 `" || MY_DIR;\n"` 兜底 | 当前目录（文件浏览场景） |
| `MY_TYPE` | 片段 `" = MY_TYPE;\n"` | 页面类型 |
| `MY_PATH` | `ArticleListFragment$15.smali:140` → `generateMY("MY_PATH", UriUtils.getFilePath(uri))` | 文件路径（文件导入场景） |
| `MY_RULE` | `getMyRule(Object)` + `"；；const MY_RULE = JSON.parse(my_rule)"` | 当前规则对象（可用 `MY_RULE.find_rule` 等取值） |
| `my_rule` | 同上，`let my_rule='<json>'` | `MY_RULE` 的原始字符串 |
| `MY_UA` / `MOBILE_UA` / `PC_UA` | JSEngine 构造函数：`var MY_UA = JSON.parse(getUaObject()); var MOBILE_UA = MY_UA.mobileUa; var PC_UA = MY_UA.pcUa` | UA 字符串（`JSEngine.smali:359`） |
| `input` | 参数级 JS 处理（`.js:…`）时注入当前值 | 值替换场景 |
| `CALLBACK_*` / `MY_PRE_LINE` | `appendLineVar()` / `getMyCallbackKey()` 生成 | 回调键、前置行计数（防注入干扰） |
| `ScriptAPI` | `getAllFunctions()` 生成：`var ScriptAPI = java.lang.Class.forName("com.example.hikerview.service.parser.JSEngine", true, javaLoader);` | 所有 API 的宿主对象 |
| `_globalMap` / `rc4` / `_base64` / `javaContext` / `javaLoader` | `evalJS` 里逐个 `put` | Rhino Java 互操作句柄 |
| `globalMap0` / `storage0` | 见 §4.4 | 变量存储对象 |
| `http` | `http.fetch(...).success().start()` 链式封装 | 见 help_js |
| `fetchPC`/`postPC`/`bf`/`pd`/`pdfh`/`pdfa` 等 | 由 `@JSAnnotation(alias=…)` 生成的短名 | §4.2 |

> **负证据（省你时间）**：任务描述里提到的 `MY_CLASS`、`HIKER_URL`、`MY_SOURCE` 在本版本 **完全不存在**——全量 smali 搜 `"MY_CLASS"`/`"HIKER"`/`"MY_SOURCE"` 均无命中；只有 `MY_CLASS_NAME`/`MY_CLASS_URL`（`CommonParser.smali:2094,2103`）。拿这些名字写规则会得到 `undefined`。
>
> 全局变量的注入是**分散**的：`MY_URL`/`MY_HOME`/`MY_PATH`/`MY_RULE` 由调用方拼前导串（`generateMY`），`MY_PAGE` 由各 Parser 塞进 `extraMap`，`MY_UA`/`MOBILE_UA`/`PC_UA` 由 JSEngine 构造时固定拼在 `allFunctions` 末尾。想新增全局变量 = 找到对应调用方追加 `generateMY("MY_X", v)`。

### 3.4 结果回传：`setResult` 家族

```java
setResult(Object o, Object callbackKey, Object ruleKey, Object typeKey)   // @JSAnnotation(returnType=VOID)
```

- 内部按 `typeKey` 分支（`JSEngine.smali` setResult 段）：
  - `"search"` → `callbackSearchResult(...)`
  - `"lastChapter"` → `setLastChapterResult(...)`
  - 其它 → `callbackHomeResult(...)`（首页/列表/二级通用）
- **只接受一次**最终回传；需要「先显示一部分」用 `setPreResult`，二者必须成对且**先 pre 后 result**（help_js 明示）。
- 回调键：`getMyCallbackKey(uuid)` 把 `setResult` 与当前调用绑定（同一 JS 里多次 eval 不串扰）。
- 回调状态串：`JsEngineBridge$1` 里 `"ARTICLE_LIST_PRE"` / `"ARTICLE_LIST_AFTER"`，命中时对外拼 `"<state>@<actionType>"`，否则用 `val$actionType`。
- 支持的项字段：`title / url / pic_url(或 img) / col_type / desc / extra{}`；搜索项可带 `content`；`setResult('字符串')` 用于最新章节。

### 3.5 错误处理

| 位置 | 行为 |
|---|---|
| `JsEngineBridge$1.showErr(msg)` | `callback.error("JS解析失败", msg, "404", null)`，并把规则 JSON + msg 写 `JSEngine.log` |
| `PageParser` | `ParseException("找不到“X”这个小程序")` / `("找不到“X”这个页面")` / `("找不到对应的小程序")` |
| `ArticleListRule.getPageList()` catch | 解析失败 → 空 List（**静默**，pages 写错不报错） |
| `safeEval` | `{"ok":false,"error":"timeout","timeoutSec":N,…}` / `{"ok":false,"error":<msg>}` |
| 规则含违禁词 | `FilterUtil.hasFilterWord` → 分享/保存被拒（`规则含有违禁词，禁止分享`） |

调试建议：`js:` 里 `setError(MY_URL)`、`log(obj)`、`toast(msg)`，或走 `hiker://debug?url=…`（§6.5）。

### 3.6 其它入口

| 入口 | 触发 | 注入 |
|---|---|---|
| `preRule` | 首页解析、搜索解析**之前**执行一遍（无需 `js:`） | `MY_RULE` |
| `search_url` + `searchFind` | 搜索页 | `MY_PAGE` |
| `detail_find_rule` / `sdetail_find_rule` | 二级页 | `MY_URL` 等 |
| `last_chapter_rule` | 收藏页自动请求 | 可被 `setLastChapterRule` 动态改 |
| 链接内联 JS | `href.js:…` / `url.js:input+'/'` / `header@.js:…` | `input` |

---

## 4. JS API 面（169 个注册方法）

### 4.1 注册机制（不是 `@JavascriptInterface`！）

规则 JS 跑在 **Rhino**（`org.mozilla.javascript`）里，API 通过**反射 + 自定义注解**暴露：

```java
// service/parser/JSEngine.java
@Retention(RUNTIME) @Target(METHOD)
public @interface JSAnnotation { String alias() default ""; ReturnType returnType() default VOID; }
public @interface Parameter { String value(); }   // 形参名
```

- `getAllFunctions()`：`getClass().getDeclaredMethods()` → 有 `@JSAnnotation` 的逐个 `getFunctionStr(...)` 生成
  `var ScriptAPI = java.lang.Class.forName("…JSEngine", true, javaLoader);` + 每个方法的绑定代码
- `getFunctionStr` 用 `alias()` 决定 JS 里的名字（空则用 Java 方法名），用 `@Parameter` 决定**形参名**，用 `returnType()` 决定回传转换（`STRING/JSON/BOOL/Num/OBJECT/VOID`）
- 构造时把结果缓存进 `allFunctions`，再拼上 UA 前导：`… var MY_UA = JSON.parse(getUaObject()); var MOBILE_UA = MY_UA.mobileUa; var PC_UA = MY_UA.pcUa`
- 因此：**加 API = 在 JSEngine 上加一个带 `@JSAnnotation` 的 public 方法**，无需改 JS 侧

> 与 `ui/browser/webview/WebViewHelper`、`JsBridgeHolder`、`WebkitExecutorBridge` 里的 `addJavascriptInterface` 是**两套东西**：那一套是「网页注入/嗅探」的 WebView 桥，规则 JS 不走它。

### 4.2 全量 API 表（169 行）

- 「参数名」来自 `@Parameter`（144/169 有注解；无注解的用 `argN` 占位，顺序即 Java 形参顺序）
- 「返回」= `ReturnType` 枚举（`STRING/JSON/BOOL/Num/OBJECT/VOID`）
- 「官方文档」= 是否在 `assets/help_js.json`（即 `builtin-help.md` 的 `help_js` 章节）中被提及

| JS 名 | Java 方法 | 参数名 | 返回 | 官方文档 | 说明 |
|---|---|---|---|---|---|
| `_findItem` | `_findItem` | `o` | JSON | 无 | 按选择器找单个节点 |
| `_findItemsByCls` | `_findItemsByCls` | `o` | JSON | 无 | 按 class 找多个节点 |
| `_pd` | `_pd` | `o1, o2, o3` | STRING | 无 | pd 的内部实现（保留参数透传） |
| `_pdfa` | `_pdfa` | `o1, o2` | JSON | 无 | pdfa 的内部实现 |
| `_pdfh` | `_pdfh` | `o1, o2` | STRING | 无 | pdfh 的内部实现 |
| `_pdfl` | `_pdfl` | `o1, o2, o3, o4, o5` | JSON | 无 | 列表解析内部实现（5 参数） |
| `addItemAfter` | `addItemAfter` | `id, o` | VOID | 有 | （无官方文档，按方法名推断：addItemAfter） |
| `addItemBefore` | `addItemBefore` | `id, o` | VOID | 有 | （无官方文档，按方法名推断：addItemBefore） |
| `listen` | `addListener` | `event, listener, callbackKey` | VOID | 无 | 注册监听器（listen） |
| `addWebProxyRule` | `addWebProxyRule` | `c` | VOID | 无 | 添加网页代理规则 |
| `aesDecode` | `aesDecode` | `o1, o2` | STRING | 有 | AES 解密 |
| `aesEncode` | `aesEncode` | `o1, o2` | STRING | 有 | AES 加密 |
| `back` | `back` | `refreshPage` | VOID | 有 | 关闭当前页（back(true) 刷新上一页） |
| `backToHome` | `backToHome` | `—` | VOID | 有 | 关闭所有页面回首页 |
| `base64Decode` | `base64Decode` | `o1` | STRING | 有 | Base64 解码 |
| `base64Encode` | `base64Encode` | `o1` | STRING | 有 | Base64 编码 |
| `bcm` | `batchCacheM3u8` | `params, ruleKey` | JSON | 无 | 批量缓存 m3u8 |
| `be` | `batchExecute` | `tasks, listener0, success, ruleKey` | VOID | 无 | 批量执行（数组任务 + 回调） |
| `bf` | `batchFetch` | `params, threadNum, ruleKey` | JSON | 无 | 批量 fetch（数组 [{url,options}]，>16 自动分批） |
| `buildUrl` | `buildUrl` | `arg1, arg2` | STRING | 有 | 拼接 URL 查询参数 |
| `buildWebDav` | `buildWebDav` | `url, user, pwd` | OBJECT | 无 | 构造 WebDav 客户端对象 |
| `cacheCode0` | `cacheCode0` | `code` | VOID | 无 | 缓存源码到 0 号槽位 |
| `cacheM3u8` | `cacheM3u8` | `url, options, fileName, ruleKey` | STRING | 有 | 缓存单个 m3u8 到本地 |
| `checkPrivacyPassword` | `checkPrivacyPassword` | `p` | BOOL | 无 | 校验隐私密码 |
| `clearItem` | `clearItem` | `key, ruleTitleKey` | VOID | 有 | 清除持久化 KV |
| `clearMyVar` | `clearMyVar` | `o, ruleTitleKey` | VOID | 有 | 清除规则内变量 |
| `clearPublicItem` | `clearPublicItem` | `key` | VOID | 有 | 清除跨规则公共 KV |
| `clearVar` | `clearVar` | `o` | VOID | 有 | 清除全局变量 |
| `closeMe` | `closeMe` | `obj` | VOID | 有 | 关闭传入的流/对象（如 inputStream） |
| `confirm` | `confirm` | `ev, ruleTitleKey` | VOID | 有 | 弹确认框（回调式） |
| `copy` | `copy` | `o, ruleTitleKey` | VOID | 有 | 复制文本到剪贴板 |
| `copyFiles` | `copyFiles` | `p, p2, dirKey` | Num | 无 | 复制文件/目录 |
| `createQRCode` | `createQRCode` | `text, arg2` | VOID | 有 | 生成二维码并显示 |
| `createQRCodeToFile` | `createQRCodeToFile` | `text` | STRING | 有 | 生成二维码图片文件 |
| `decodeImg` | `decodeImg` | `t` | STRING | 无 | 图片数据解码（返回 base64/dataURL） |
| `decodeStr` | `decodeStr` | `o1, o2` | STRING | 有 | 字符串转码（如 GBK→UTF-8） |
| `deleteCache` | `deleteCache` | `c, ruleTitleKey` | VOID | 有 | （无官方文档，按方法名推断：deleteCache） |
| `deleteFile` | `deleteFile` | `filePath, ruleTitleKey` | VOID | 有 | 删除文件 |
| `deleteItem` | `deleteItem` | `o, ruleKey` | VOID | 有 | （无官方文档，按方法名推断：deleteItem） |
| `deleteItemByCls` | `deleteItemByCls` | `o` | VOID | 有 | （无官方文档，按方法名推断：deleteItemByCls） |
| `downloadFile` | `downloadFile` | `u, p, headers` | VOID | 有 | 下载文件到本地 |
| `encodeStr` | `encodeStr` | `o1, o2` | STRING | 有 | 字符串转码（如 UTF-8→GBK） |
| `evalPrivateJS` | `evalPrivateJS` | `c, evalKey` | OBJECT | 无 | 执行私有 JS |
| `ewr` | `executeWebRule` | `url, rule, options` | STRING | 无 | 执行网页规则（executeWebRule） |
| `fetch` | `fetch` | `url, options, ruleKey` | STRING | 有 | 发起 HTTP 请求（options 支持 headers/body/method/withHeaders/...） |
| `fc` | `fetchCache` | `c, h, options, v, ruleTitleKey, evalKey` | STRING | 无 | 带缓存的 fetch |
| `fcbw` | `fetchCodeByWebView` | `url, options` | STRING | 无 | 用 WebView 加载并取网页源码 |
| `fetchCookie` | `fetchCookie` | `url, options, ruleKey` | STRING | 有 | 只取响应 Set-Cookie（返回数组 JSON 字符串） |
| `fetchPC` | `fetchPC` | `url, options, ruleKey` | STRING | 无 | 用 PC UA 发请求 |
| `fetchViaX5` | `fetchViaX5` | `url, options` | STRING | 有 | 走 X5 内核拉取 HTML（过 Cloudflare 用） |
| `exist` | `fileExist` | `path, ruleTitleKey` | BOOL | 无 | 判断文件是否存在（fileExist） |
| `findJavaClass` | `findJavaClass` | `p, c, so, ruleTitleKey` | OBJECT | 无 | 查找 Java 类（反射入口） |
| `fixM3u8` | `fixM3u8` | `url, content` | STRING | 有 | 修正 m3u8 内容（补全分片地址） |
| `getAppVersion` | `getAppVersion` | `—` | Num | 有 | 取 App 版本号 |
| `getColTypes` | `getColTypes` | `—` | JSON | 有 | 取所有可选 col_type 列表 |
| `getCookie` | `getCookie` | `o` | STRING | 有 | （无官方文档，按方法名推断：getCookie） |
| `getCpuAbi` | `getCpuAbi` | `—` | STRING | 有 | 取 CPU ABI |
| `getCryptoJS` | `getCryptoJS` | `—` | STRING | 有 | 返回 CryptoJS 源码字符串（eval 后可用） |
| `getCurrentActivity` | `getCurrentActivity` | `ruleTitleKey` | OBJECT | 无 | 取当前 Activity 对象（反射用） |
| `getEpubChapters` | `getEpubChapters` | `path` | JSON | 无 | （无官方文档，按方法名推断：getEpubChapters） |
| `getEpubContent0` | `getEpubContent0` | `path, url` | STRING | 无 | （无官方文档，按方法名推断：getEpubContent0） |
| `getEpubMetadata` | `getEpubMetadata` | `path` | JSON | 无 | （无官方文档，按方法名推断：getEpubMetadata） |
| `getFetchViaX5Error` | `getFetchViaX5Error` | `—` | STRING | 有 | 取 fetchViaX5 最近一次失败原因 |
| `getHome` | `getHome` | `url, urlKey` | STRING | 有 | 取指定 url 对应的首页规则 |
| `getHomeSub` | `getHomeSub` | `—` | JSON | 有 | 取首页订阅列表（title/url） |
| `getIP` | `getIP` | `—` | STRING | 有 | 取本机 IP |
| `getItem` | `getItem` | `key, def, ruleTitleKey` | STRING | 有 | 读持久化 KV |
| `getJsLazyPlugin` | `getJsLazyPlugin` | `—` | STRING | 无 | 取懒加载插件 JS 内容 |
| `getJsPlugin` | `getJsPlugin` | `—` | STRING | 无 | 取插件 JS 内容（eval 后注入） |
| `getLastRules` | `getLastRules` | `c` | JSON | 有 | 取最近使用的 N 个小程序 |
| `getMyVar` | `getMyVar` | `o, defaultVal, ruleTitleKey` | STRING | 有 | 读规则内变量（可带默认值） |
| `getPageTitle` | `getPageTitle` | `—` | STRING | 有 | 获取当前页标题 |
| `getParam` | `getParam` | `key, defaultValue, urlKey` | STRING | 有 | （无官方文档，按方法名推断：getParam） |
| `getPastes` | `getPastes` | `—` | JSON | 有 | 取剪贴板/口令列表 |
| `getPath` | `getPath` | `filePath` | STRING | 有 | 取路径（hiker://files 映射到真实路径） |
| `getPrivacyPasswordLen` | `getPrivacyPasswordLen` | `—` | Num | 无 | 取隐私密码长度 |
| `getPrivateJS` | `getPrivateJS` | `c` | STRING | 有 | 取私有 JS 内容 |
| `getPublicItem` | `getPublicItem` | `key, v` | STRING | 有 | 读跨规则公共 KV |
| `getCode` | `getResCode` | `callbackKey` | STRING | 无 | 取最近一次请求的响应体（getResCode） |
| `getRuleCount` | `getRuleCount` | `—` | STRING | 有 | 取小程序数量（字符串） |
| `getSearchMode` | `getSearchMode` | `—` | Num | 有 | 取搜索模式 |
| `getUaObject` | `getUaObject` | `—` | STRING | 无 | 取内置 UA 对象 JSON（mobileUa/pcUa） |
| `getUrl` | `getUrl` | `urlKey` | STRING | 无 | （无官方文档，按方法名推断：getUrl） |
| `getVar` | `getVar` | `o, defaultVal` | STRING | 有 | 读全局变量（可带默认值） |
| `getX5PageHtml` | `getX5PageHtml` | `—` | STRING | 有 | 取当前 X5 页面 HTML |
| `hasHomeSub` | `hasHomeSub` | `url` | BOOL | 有 | 是否已订阅某地址 |
| `hexToBase64` | `hexToBase64` | `c` | STRING | 有 | 十六进制转 Base64 |
| `hexToBytes` | `hexToBytes` | `c, evalKey` | OBJECT | 有 | 十六进制转字节数组 |
| `hideLoading` | `hideLoading` | `—` | VOID | 有 | 隐藏加载中 |
| `hjImgBatchLoad` | `hjImgBatchLoad` | `u, r` | STRING | 无 | hjImg 系列：批量加载图片 |
| `hjImgCacheHit` | `hjImgCacheHit` | `u` | STRING | 无 | hjImg 系列：查图片缓存 |
| `hjImgDecode` | `hjImgDecode` | `t` | STRING | 无 | hjImg 系列：图片解码 |
| `hjImgLoad` | `hjImgLoad` | `u, r` | STRING | 无 | hjImg 系列：加载图片 |
| `initChaquopy` | `initChaquopy` | `u` | VOID | 无 | 初始化 Chaquopy（Python 运行时） |
| `ipping` | `ipping` | `ip, h` | BOOL | 有 | 检测 IP 是否可达 |
| `isLogin` | `isLogin` | `—` | BOOL | 无 | 是否已登录（云仓库） |
| `isShorthand` | `isShorthand` | `u` | BOOL | 无 | 判断是否简写语法 |
| `isVideoOrMusic` | `isVideoOrMusic` | `u` | BOOL | 有 | 判断地址是否为音视频 |
| `joinUrl` | `joinUrl` | `o1, o2` | STRING | 无 | 拼接相对/绝对地址 |
| `justTestSign` | `justTestSign` | `appId, devId, userId` | STRING | 无 | 签名测试辅助 |
| `listMyVarKeys` | `listMyVarKeys` | `ruleTitleKey` | JSON | 有 | 列出规则内所有变量 key |
| `loadImg` | `loadImg` | `u, r` | STRING | 无 | 加载图片（返回 base64/本地路径） |
| `loadJavaClass` | `loadJavaClass` | `p, c, so, ruleTitleKey` | OBJECT | 有 | 加载任意 Java 类（反射入口） |
| `log` | `log` | `o, ruleKey` | VOID | 有 | 写调试日志（log(obj, obj2)） |
| `md5` | `md5` | `c` | STRING | 有 | MD5 |
| `openAppIntent` | `openAppIntent` | `p, a, param, ruleTitleKey` | BOOL | 有 | 启动外部 App/Intent |
| `pd` | `parseDom` | `o1, o2, urlKey` | STRING | 无 | 选择器解析并自动补全 URL（parseDom） |
| `pdfa` | `parseDomForArray` | `o1, o2` | JSON | 无 | 选择器解析出列表数组 JSON |
| `pdfh` | `parseDomForHtml` | `o1, o2` | STRING | 有 | 选择器解析，原样返回（不补全 URL） |
| `parsePaste` | `parsePaste` | `url` | STRING | 有 | 解析分享口令文本 |
| `png2Ts` | `png2Ts` | `c, headers` | VOID | 无 | PNG 伪装 TS 分片处理 |
| `post` | `post` | `arg1, arg2, arg3` | STRING | 有 | POST 请求（body 自动转 a=b&c=d） |
| `postPC` | `postPC` | `arg1, arg2, arg3` | STRING | 无 | 用 PC UA 发 POST |
| `postRequest` | `postRequest` | `arg1, arg2, arg3` | STRING | 无 | POST 请求别名 |
| `proxyClearM3u8` | `proxyClearM3u8` | `u, h, r` | STRING | 无 | 清理代理 m3u8 缓存 |
| `publishRule` | `publishRule` | `c, ruleTitleKey` | VOID | 有 | 发布规则到云仓库 |
| `putMyVar` | `putMyVar` | `o, o2, ruleTitleKey` | VOID | 有 | 写规则内变量（可存对象/数组） |
| `putVar` | `putVar` | `o, o2` | VOID | 有 | 写全局变量（字符串，重启失效） |
| `putVar2` | `putVar2` | `o1, o2` | VOID | 无 | 写全局变量（第二实现/带规则键） |
| `readFile` | `readFile` | `filePath, mode, ruleTitleKey` | STRING | 有 | 读文件（hiker://files/... 或绝对路径） |
| `refresh` | `refreshPage` | `scrollTop, ruleTitleKey` | VOID | 无 | 刷新当前页面（refreshPage；别名亦被 setPageReverse 占用） |
| `refreshReadData` | `refreshReadData` | `p` | VOID | 无 | 刷新阅读数据 |
| `refreshVideoSource` | `refreshVideoSource` | `url, headers` | VOID | 无 | 刷新视频源 |
| `refreshVideoUrl` | `refreshVideoUrl` | `c, r` | VOID | 有 | 刷新视频地址 |
| `refreshWebProxyRule` | `refreshWebProxyRule` | `—` | VOID | 无 | 刷新网页代理规则 |
| `refreshX5Desc` | `refreshX5Desc` | `desc` | VOID | 有 | 只刷新 X5 元素高度等信息 |
| `refreshX5WebView` | `refreshX5WebView` | `url` | VOID | 有 | 刷新 X5 地址/内容 |
| `registerDNS` | `registerDNS` | `options, ruleTitleKey` | VOID | 有 | 注册自定义 DNS（域名→IP/DoH） |
| `registerTask` | `registerTask` | `id, time, js` | VOID | 有 | 注册定时/周期任务 |
| `removeWebProxyRule` | `removeWebProxyRule` | `c` | VOID | 无 | 移除网页代理规则 |
| `request` | `request` | `url, options, ruleKey` | STRING | 有 | 通用请求（fetch 同族） |
| `require` | `require` | `c, options, v, ruleTitleKey, evalKey` | OBJECT | 有 | require 模块加载（CommonJS） |
| `rc` | `requireCache` | `c, h, options, v, ruleTitleKey, evalKey` | OBJECT | 无 | 带缓存的 require（requireCache） |
| `requireDownload` | `requireDownload` | `u, p, headers` | VOID | 有 | 下载依赖文件并登记 require 缓存 |
| `rsaDecrypt` | `rsaDecrypt` | `encryptBase64Data, key, options` | STRING | 有 | RSA 解密 |
| `rsaEncrypt` | `rsaEncrypt` | `data, key, options` | STRING | 有 | RSA 加密（type/分段可配） |
| `saveFile` | `saveFile` | `filePath, content, mode, ruleTitleKey` | VOID | 有 | 写文件（新接口，支持 files 目录） |
| `saveImage` | `saveImage` | `url, path` | VOID | 有 | 保存图片到 hiker://files/...（支持双竖线分隔的备选地址） |
| `searchContains` | `searchContains` | `text, key, ignoreCase` | BOOL | 有 | 搜索包含判断 |
| `error` | `setError` | `o, callbackKey, ruleKey, evalKey` | VOID | 有 | 向界面输出错误信息/调试文本（setError） |
| `setHomeResult` | `setHomeResult` | `o, callbackKey, ruleKey, typeKey` | VOID | 有 | 首页解析结果回传（等价 setResult，自动识别回调类型） |
| `setItem` | `setItem` | `key, v, ruleTitleKey` | VOID | 有 | 写持久化 KV（私密内容） |
| `setLastChapterResult` | `setLastChapterResult` | `o, callbackKey, ruleKey` | VOID | 无 | 回传最新章节结果 |
| `setLastChapterRule` | `setLastChapterRule` | `rule` | VOID | 有 | 动态修改最新章节规则 |
| `setPageParams` | `setPageParams` | `t` | VOID | 有 | 设置当前页附加参数 |
| `setPagePicUrl` | `setPagePicUrl` | `title` | VOID | 有 | 设置当前页图片 |
| `refresh` | `setPageReverse` | `reverse` | VOID | 无 | 刷新当前页面（refreshPage；别名亦被 setPageReverse 占用） |
| `setPageTitle` | `setPageTitle` | `title` | VOID | 有 | 设置当前页标题 |
| `setPreResult` | `setPreResult` | `o, callbackKey, ruleKey, typeKey` | VOID | 无 | 先回传一部分结果（必须与 setResult 成对，先 pre 后 result） |
| `setPublicItem` | `setPublicItem` | `key, v` | VOID | 有 | 写跨规则公共 KV |
| `setResult` | `setResult` | `o, callbackKey, ruleKey, typeKey` | VOID | 有 | 解析结果回传（数组/字符串），显示为列表 |
| `setSearchMode` | `setSearchMode` | `mode` | VOID | 有 | 设置搜索模式 |
| `setSearchResult` | `setSearchResult` | `o, callbackKey, ruleKey, typeKey` | VOID | 无 | 搜索结果回传（项可带 content） |
| `setStrResult` | `setStrResult` | `o, callbackKey, ruleKey` | VOID | 无 | 回传纯字符串结果（最新章节等场景） |
| `shareDirectory` | `shareDirectory` | `p, p2` | VOID | 有 | 分享目录（打包分享） |
| `sharePaste` | `sharePaste` | `content, paste` | STRING | 有 | 生成分享口令文本 |
| `showLoading` | `showLoading` | `o, ruleTitleKey` | VOID | 有 | 显示加载中 |
| `showSelectOptions` | `showSelectOptions` | `ev, ruleTitleKey` | VOID | 有 | 弹出选项选择框 |
| `startProxyServer` | `startProxyServer` | `js` | STRING | 有 | 启动本地代理服务，返回地址 |
| `startQRScanPage` | `startQRScanPage` | `—` | VOID | 有 | 打开扫码页 |
| `syncExecute` | `syncExecute` | `task` | OBJECT | 有 | 同步执行 JS 代码串（阻塞） |
| `toCorrectJSONString` | `toCorrectJSONString` | `text` | STRING | 无 | 把非法 JSON 字符串修成合法 JSON |
| `toast` | `toast` | `str, ruleTitleKey` | VOID | 有 | 弹出 Toast |
| `unRegisterTask` | `unRegisterTask` | `id` | VOID | 有 | 注销任务 |
| `updateItem` | `updateItem` | `id, o` | VOID | 有 | （无官方文档，按方法名推断：updateItem） |
| `writeFile` | `writeFile` | `filePath, content, mode` | VOID | 有 | 写文件（不支持 files 目录的限制见文档） |
| `writeHexFile` | `writeHexFile` | `filePath, content` | VOID | 有 | 写十六进制内容到文件 |
| `xpath` | `xpath` | `html, exp, type` | OBJECT | 有 | XPath 解析（返回对象） |
| `xpa` | `xpathArray` | `html, exp` | JSON | 无 | XPath 解析成数组 JSON |

**统计**：169 个注册方法 / **168 个不重复 JS 名**；官方 help_js 覆盖 **106** 个，**62** 个无文档。别名冲突仅一处：`refresh` 同时被 `refreshPage(Object,Object)` 与 `setPageReverse(Object)` 使用（`getDeclaredMethods` 顺序不定，实际生效者〔待验证〕）。

### 4.3 无文档但常用的 API（改造时优先看这些）

| API | 为什么要看 |
|---|---|
| `setPreResult` / `setStrResult` / `setLastChapterResult` | 结果回传的完整家族（help 只讲了 setPreResult 概念） |
| `setSearchResult` / `setHomeResult` | 混用时的自动识别（help 有提及，但未单列签名） |
| `pd` / `pdfh` / `pdfa` / `_pd` / `_pdfh` / `_pdfa` / `_pdfl` | 选择器家族；`_` 前缀是内部实现，**不建议直接用** |
| `xpath` / `xpa` | XPath 解析（help 未收录） |
| `fc`/`fetchCache`、`bf`/`batchFetch`、`be`/`batchExecute`、`bcm` | 缓存/批量请求（`bf` 有文档，其余短名未列） |
| `hjImg*` 系列 4 个 | 图片加载/解码/缓存/批量（无任何文档） |
| `require` / `rc` / `requireDownload` | CommonJS 依赖，和小程序包的 `libs.zip`+`require.json` 强相关（§5.6） |
| `loadJavaClass` / `findJavaClass` / `getCurrentActivity` / `initChaquopy` | 反射与 Python 运行时入口（风险面） |
| `justTestSign` / `toCorrectJSONString` / `isShorthand` / `getEpub*` | 工具类 |
| `addListener`(`listen`) / `registerTask` / `unRegisterTask` | 监听与定时任务 |
| `addWebProxyRule` / `removeWebProxyRule` / `refreshWebProxyRule` / `proxyClearM3u8` / `startProxyServer` | 代理相关，与 `proxy` 字段配套 |
| `buildWebDav` | WebDav 备份 |

### 4.4 JS 侧全局对象

| 对象 | 提供者 | 用法 |
|---|---|---|
| `ScriptAPI` | `getAllFunctions()` | 所有 API 的宿主（通常直接用短名） |
| `globalMap0` | JSEngine 注入 | `globalMap0.putVar/getVar/clearVar/hasVar/putMyVar/getMyVar`（可存对象） |
| `storage0` | JSEngine 注入 | `storage0.putMyVar/getMyVar/putVar/getVar/setItem/getItem`（JSON 对象友好） |
| `http` | JSEngine 注入 | `http.fetch(url,{}).headers({...}).success(cb).error(cb).start()`，可链式继续 `.fetch()` |
| `CryptoJS` | `eval(getCryptoJS())` 后可用 | AES/MD5 等 |
| `MY_RULE` / `my_rule` | `getMyRule` | 读当前规则字段 |

---

## 5. 小程序包格式与导入导出

### 5.1 口令（纯文本分享）格式

拼装：`AutoImportHelper.getCommand(prefix, content, typeKey)`（`AutoImportHelper.smali:807`）

```
<类型说明行>[，<用户自定义前缀 shareRulePrefix>]￥<typeKey>￥<content>
```

- 类型说明行取值示例（`AutoImportHelper` 内 20 条）：
  `海阔视界规则分享，当前分享的是：小程序` / `…小程序合集` / `…搜索引擎` / `…网页插件` / `…二级页面详情` / `…远程依赖` / `…书签合集` / …
- `typeKey`（`realCheckAutoText` 用 `split("￥")` 后取 **第 2 段**，要求至少 3 段）：`home_rule`、`home_rule_v2`、`home_rule_url`、`web-proxy`、`bookmark`、`bookmark_url`、`publish_account`、`projection_screen`、`require_url`、`publish`、`ad_block_url`、`home_sub`、`search_engine_v2`、`file_url`、`search_engine_url`、`ad_subscribe_url`、`js_url`、`page_detail`、`ad_url_rule`、`xiu_tan`
- `content` 为 `home_rule_v2` 时是 `base64://@<标题>@<Base64(NO_WRAP) 的 JO JSON>`

**解析顺序（`AutoImportHelper.realCheckAutoText`，`AutoImportHelper.smali:6540`）**：

1. 以 `方圆` 开头 → `checkAutoTextByFangYuan`（第三方影视源分享）
2. 同时含 `{`、`}`、`col_type`、`find_rule` → 当作**裸规则 JSON** 直接导入
3. 以 `海阔视界规则分享，当前分享的是：小程序￥home_rule￥` 开头 → 老格式兜底
4. 否则 `split("￥")`，段数 ≥3 → 取 `[1]` 作 `typeKey` 做 `sparse-switch` 分发；`[2]` 作内容

`base64://` 解码：`split("@")[2]` → `StringUtil.replaceLineBlank` → `Base64.decode(…, 2)` → 得到 JO JSON → `RuleChecker.check(ctx, json, runnable)` → 保存（`ShareRuleUtil.smali:2289`、`2344`、`2647`）。

### 5.2 二进制包：三种扩展名

| 扩展名 | 含义 | 出处 |
|---|---|---|
| `.hk小程序` / `.hk小程序.zip` | **单个**小程序包（目录名/文件名都以它命名） | `ShareRuleUtil.smali:240,526,1664` |
| `.hk合集` / `.hk合集.zip` | **合集**包（多个小程序） | `ShareRuleUtil.smali:112,347` |
| `.hkpkg` | 文件选择器过滤后缀之一（等价 zip） | `ShareRuleUtil.smali:119` |
| `.hkzip` / `.zip` | 中间/临时后缀，导入时被替换成空 | `ShareRuleUtil.smali:247,254,308,1676` |

导入时文件名清洗：`replace("(1)"…"(9)","")` → `replace(".hk小程序","")` → `replace(".hkzip","")` → `replace(".zip","")` → `replace("_fileSelect_","")` 得到 **规则标题**（`importRuleByZip`，`ShareRuleUtil.smali:293-310`）。

### 5.3 打包（`ShareRuleUtil.shareRuleByZip`，`ShareRuleUtil.smali:2593` + λ`$shareRuleByZip$1`）

```
root = UriUtils.getRootDir(ctx)           // 见 §5.6
dir  = root/share/<title>.hk小程序/
1. rule.json     ← FileUtil.stringToFile(JSON.toJSONString(JO, JSONPreFilter.getShareFilter()))
                   （先过 FilterUtil.hasFilterWord → 命中则 "规则含有违禁词，禁止分享" 直接 return）
2. require.json  ← root/rules/files/<title>/require.json（存在才带上；条目来自 RequireUtils.getRequireItems(title)）
3. libs.zip      ← ZipUtils.zipFiles(requireItems 里存在的文件…)   // 依赖文件打平成一个 zip
                   失败 → "压缩依赖文件夹失败"
4. data.zip      ← scanDataDir(ctx,"data",title,dir,list)  即 root/data/<title>/* 打成 data.zip
5. data2.zip     ← scanDataDir(ctx,"data2",title,dir,list) 即 root/data2/<title>/* 打成 data2.zip
6. 整体再压一次：ZipUtils.zipFiles([上述文件], root/share/<title>.hk小程序.<suffix>)
                   失败 → "压缩文件夹失败"
```

- 另一条路：`shareRuleWithFile` → **纯文本** `base64://@<title>@<b64>` → `AutoImportHelper.getCommandText(ctx, text, "home_rule_v2")` → `ShareUtil.findChooserToSend`
- 云剪贴板：`shareRuleByCloudClip` → `RuleImporterManager.share(Importer.Num1…Num10, …)`（10 个云剪贴板槽位）

### 5.4 解包（`ShareRuleUtil.importRuleByZip`，`ShareRuleUtil.smali:152` + λ`$importRuleByZip$3`）

```
dir = root/share/<title>.hk小程序/
1. ZipUtils.unzipFile(zipPath, dir)          // 解到上面目录
2. 读 dir/rule.json → 不存在直接 return
3. JSON.parseObject(text, ArticleListRuleJO.class)
4. dir/require.json → 复制到 root/rules/files/<title>/require.json（先 delete 旧的）
5. dir/libs.zip → 解压到 root/rules/files/<title>/libs（失败提示）
6. dir/data.zip → 解压/复制到 root/data/<title>
7. dir/data2.zip → 解压/复制到 root/data2/<title>
8. 汇总提示："已导入 N 个数据文件、M 个依赖文件" → 弹确认
   "确认要导入小程序包“<title>”吗？（包括小程序的依赖文件）"
9. 确认 → ArticleListRuleJO → ArticleListRule.fromJO(...) → 走正常保存/编辑流程
```

- 合集：`importPackageByZip`（`ShareRuleUtil.smali:24`）→ 解到 `root/share/<合集名>.hk合集/` → 列目录让用户勾选（"请选择要导入的合集内容"）→ 逐个 `importRuleByZip`
- 导入失败文案：`失败` / `出错：…` / `规则为空` / `规则有误！`

### 5.5 目录与 require 缓存位置（关键）

| 路径 | 内容 | 代码 |
|---|---|---|
| `UriUtils.getRootDir(ctx)` | 应用根（实现走 `Context.getExternalFilesDir(...)`） | `utils/UriUtils.smali`；典型为 `/sdcard/Android/data/com.hikerview.secure/files` 〔待验证：是否被设置项覆盖为 `/sdcard/hiker`〕 |
| `<root>/rules/files/<规则名>/` | **每条规则的私有目录**（`JSEngine.getFilesDir()` = `<root>/rules/files/`） | `JSEngine.smali` getFilesDir |
| `<root>/rules/files/<规则名>/require.json` | require 依赖清单（打包时带上、导入时还原） | §5.3/5.4 |
| `<root>/rules/files/<规则名>/libs/` | 依赖 JS 文件（打包时压成 `libs.zip`） | §5.4 |
| `<root>/rules/js/` | 插件 JS（`JSEngine.getJsDir()`） | `JSEngine.smali` getJsDir |
| `<root>/data/<规则名>/`、`<root>/data2/<规则名>/` | 规则数据目录（打包成 `data.zip`/`data2.zip`） | `scanDataDir` |
| `<root>/share/` | 分享/解包中转区 | §5.3/5.4 |
| `<root>/rules/rule_template.json` | 开发者代码块模板 | `TemplateHelper.smali:143` |
| `hiker://files/xxx` | 映射到 `<root>/Documents/…`（`file://` 同域） | help_rules/help_js |

> 备份/恢复只覆盖 `hiker://files/rules` 下的文件（help_js 明示）——所以**依赖文件放 `rules/files/<规则名>/`** 才会被备份。

### 5.6 导入识别顺序（三条入口）

| 入口 | 类/方法 | 顺序 |
|---|---|---|
| 剪贴板/文本 | `AutoImportHelper.checkAutoText(ctx, text[, showDialog])` → `realCheckAutoText` | 见 §5.1 的 4 步 |
| 统一分发 | `ui/rules/service/RuleImporterManager.parse(Activity, text)` | 识别 `小程序：`/`插件：` 前缀 → 多口令合并（"从剪贴板检测到多个导入口令"→"导入全部"）→ 单条走对应 Importer |
| 文件 | `ShareRuleUtil.importRuleByZip` / `importPackageByZip` | 按文件名后缀/内容区分单包 vs 合集 |
| URL | `AutoImportHelper.import*ByUrl`（`importHomeRulesByUrl`/`importFileByUrl`/`importSearchRulesByUrl`/`importBookmarkRulesByUrl`） | 先判 `http`/`file`/`hiker://` 前缀（`AutoImportHelper.smali:1992-2008`） |

`RuleImporterManager.Importer` 枚举 = 10 个云剪贴板槽位（`Num1…Num10` → 名称 `云剪贴板1…10`），`getDeprecatedImporter()` 保留旧槽位兼容。

---

## 6. 开发者工具面

### 6.1 `ui/rules/DevAssistantActivity`（开发者助手，3918 行）

从 `hiker://debug?url=<地址>` 进入（`ArticleListFragment.smali:3830` 起，解析 `?url=` 后 `startActivity`）。

能力（字符串证据）：

| 能力 | 证据字符串 |
|---|---|
| 打开网址并取源码，实时改「列表规则/节点规则」看结果 | `列表规则基于源码，只有点击获取源码才会修改列表规则解析的内容。节点规则基于显示的源码…` |
| 代码块快捷插入（`if `/`function `/`var `/`let `/`for `/`const `/`fetch(`/`setResult(`/`return `） | 同上文件 ~835-889 |
| UA 切换（选择/自定义） | `切换UA`、`请选择UA` |
| 云开发助手（远程调试页） | `云开发助手`、`设置云助手地址`、`切换到云开发助手`、`切换回原生开发助手`、Prefs `webDebugUrl`、`webDebugMode` |
| 下划线域名自动修正提示 | `检测到网址域名中包含不符合规范的下划线，是否替换为短横线后发起请求？小程序中使用fetch如遇域名中带下划线报错时也会尝试自动替换为短横线` |
| 调试页骨架 | `hiker://empty#http` / `hiker://empty##http`（把空页面当容器挂 WebView） |
| 结果回填日志 | `updateByFindResult: %s` / `updateByFindResult2: %s` |

### 6.2 `ui/rules/RuleVerifyActivity`（批量验源，3658 行）

| 能力 | 证据 |
|---|---|
| 按分类/地区/年份/排序批量构造搜索并验证 | `"SEARCH_BY_RULE"`、`全部`、`class`/`area`/`year`/`sort`、`&` |
| 并发线程数可调（默认 3/8） | `检测线程数已修改为`、`检测中无法修改线程数`、`"3"`、`"8"` |
| 单条超时 20s | `的检测耗时超过20秒` |
| 失效源检测 | `失效源检测完毕`、`检测完毕` |

### 6.3 `ui/rules/RuleForegroundService`（201 行）

- 前台服务，仅一条常驻通知：标题 `海阔视界·小程序`，文案 `小程序申请的后台播放通知，以保活后台服务`；channel/name `前台小程序通知`、tag `RuleForegroundService`
- 用途：JS 里调起后台播放/长任务时保活（`startForeground`）

### 6.4 `ui/rules/utils/TemplateHelper`（代码块模板）

| 方法 | 作用 |
|---|---|
| `getRuleTemplates()` | 读 `<root>/rules/rule_template.json` |
| `saveTemplates()` / `updateTemplate()` / `addCodeBlockTemplate()` | 写模板；新增时提示 `新建代码块模板`/`请输入模板标题`/`请输入代码块`/`已加入模板` |
| `showMyTemplates()` / `showNoTemplates()` | 列表/空态 |
| 内置示例 | 首次写入含 `模板示例`（普通规则）与 `代码块示例`（`{"title":"代码块示例","templateType":"codeBlock","content":"var json={}; eval('json=' + getResCode());"}`） |

模板项结构：普通规则直接用小程序字段；代码块用 `{title, templateType:"codeBlock", content}`。

### 6.5 特殊 URL 一览（处理位置）

| URL | 处理位置 | 行为 |
|---|---|---|
| `hiker://empty` | `ui/home/model/RouteBlocker.smali:39` | **直接 return null**，不导航（常作 `home.json` 的 `url`，由 JS 自己 setResult） |
| `hiker://empty#…` | DevAssistant 等 | 当「容器页」用，`#` 后是给 WebView 的参数 |
| `hiker://debug?url=…` | `ui/home/ArticleListFragment.smali:3830` 起 | 打开 `DevAssistantActivity`（§6.1） |
| `hiker://webRule` | `RouteBlocker.smali:900` 附近 | 启/停 `RemoteServerManager` → 取 `getServerUrl` → 复制 `http://IP:port/ruleEdit`，提示 `已复制链接，请在同一WiFi下的电脑上打开链接：…`；失败 `出现错误：获取不到本机IP！` |
| `hiker://page/<path>?…` | `service/parser/PageParser` | 子页面路由（§2.3） |
| `hiker://files/…` | `UriUtils` | 文件区（`<root>/Documents/…`） |
| `hiker://assets/…` | `UriUtils` | assets 内置资源（`hiker://assets/home.js`） |
| `hiker://jsfile/<名>` | JSEngine/插件 | 插件 JS 文件区 |
| `hiker://images/<名>` | 资源 | 内置图标 |
| `hiker://search` / `hiker://home` / `hiker://collection` / `hiker://history` / `hiker://download` / `hiker://setting` / `hiker://webdav` / `hiker://adUrl` / `hiker://adRule` / `hiker://group` / `hiker://rule@…` / `hiker://bookmarkGroup@…` / `hiker://rulesGroup@…` / `hiker://tools` / `hiker://explore` / `hiker://localMedia` / `hiker://searchSetting` | `RouteBlocker.smali` 内 path 分支（39–1960 行区间的 const-string） | 各系统页/分组跳转；`hiker://rule@<title>` 直开某小程序 |

---

## 7. 改造包新增的 Safe 外部 API（自动化入口）

### 7.1 服务与端口

- 位置：`smali_classes2/com/example/hikerview/ui/webdlan/`（`DlanWebController`、`DlanWebControllerAdapter`、`RemoteServerManager`、`SafeEvalHelper`、`DlanWebController*Handler`）
- 框架：**andserver**（`com.yanzhenjie.andserver`），`AndServer.webServer(ctx).port(p).timeout(…).listener(…).build().startup()`
- 端口：`RemoteServerManager.port` 静态默认值 `0xcb34` = **52020**；builder 另设 `timeout(60s)`。
  `assets/SAFE_API.md` 声称「占用则 52021…52025」，但 **全量 smali 里除 52020 外无其它端口常量**，该回退逻辑未获证据 〔待验证〕
- `GET /test` 实际返回（`DlanWebController.test()`）：

```json
{"ok":true,"app":"hiker-safe","build":"8.83-safe10","port":52020,
 "device":"<Prefs:deviceName>","ruleEdit":"/ruleEdit",
 "hint":"open http://PHONE_IP:52020/ruleEdit after LAN connect"}
```

> 注意：`assets/SAFE_API.md` 只写到 **safe8**，而本包 smali 里构建号已是 **`8.83-safe10`**；以 smali 为准。

### 7.2 路由表（`DlanWebControllerAdapter.smali` 全量）

| 方法 | 路径 | 后端实现 |
|---|---|---|
| GET | `/` | `home()` |
| GET | `/test`（含 `/test/`） | `test()` |
| GET | `/getAllRuleTitles` | `getAllRuleTitles()` |
| GET | `/getRuleContent/{title}` 或 `/getRuleContent?title=` | `getRuleContent(title)` |
| GET | `/checkRuleExist/{title}` | `checkRuleExist(title)` |
| POST | `/saveRule` | `saveRule(RequestBody)` |
| GET | `/getAllJsTitles` | `getAllJsTitles(false)` |
| GET | `/getJsContent?name=` | `getJsContent(name)` |
| POST | `/saveJs` | `saveJs(RequestBody)` |
| GET | `/getColTypes` | `getColTypes()` |
| GET | `/homeRules` | `getHomeRules(needSync)` |
| GET | `/ruleEdit` | `forward:/index.html`（Web 编辑器，assets/webs） |
| GET/POST | `/safeEval`（含 `/safeEval/`） | `safeEval(String)` → `SafeEvalHelper.evalJson` |
| GET | `/playUrl`、`/getPlayList`、`/playMe`、`/playNext`、`/redirectPlayUrl` | 播放态 |
| GET | `/proxy`、`/proxyDownload`、`/proxyFile`、`/proxyM3u8Download`、`/file` | 代理/文件 |
| — | 另有 `GetUrlHandler`、`ClearM3u8Handler`、`ProxyM3u8Handler` 等 | 对应同上能力 |

### 7.3 主要接口的请求/响应

| 接口 | 请求 | 响应 |
|---|---|---|
| `/getAllRuleTitles` | 无 | JSON 字符串数组 `["A","B"]`；异常返回 `[]` |
| `/getRuleContent?title=X` | `title`（andserver `getParameter` 同时吃 path 变量与 query，**精确匹配**） | 单条 `ArticleListRule` 的 fastjson JSON；未命中返回 `""` |
| `/checkRuleExist?title=X` | query `title` | `true` / `false`（字符串） |
| `/saveRule` | POST body = **完整 JO JSON**（只读 body，无 query 回退；`JSON.parseObject(body, ArticleListRuleJO)`） | 成功 `{"isSuccess":true}`；失败 `{"isSuccess":false,"errorMsg":"…"}`，`errorMsg` 可能是：`含有违禁词`、`解析数据失败，标题不能为空`、`地区名称和地区替换词长度不一致`、`年份名称和年份替换词长度不一致`、`分类名称和分类替换词长度不一致`、`排序名称和排序替换词长度不一致`、`存在同名不同域名的规则，不能在Web端直接更新`；其它异常 `{"isSuccess":false,"errorMsg":"<异常>"}` |
| `/getAllRuleTitles`·`/getColTypes` | 无 | 字符串 JSON |
| `/homeRules` | 受同步开关影响（`needSyncGroup`/`excludeSyncGroup`） | 首页规则同步包 JSON |
| `/ruleEdit` | 无 | 302 到 `assets/webs/index.html`（React 版 Web 编辑器；官方页面，`POST` 到上面的接口） |
| `/safeEval` | 见 §7.4 | 见 §7.4 |

`/saveRule` 的额外校验：`rule.url` 若含 `hiker://page/` 会走域名校验分支；`title` 同名但域名不同 → 拒绝更新。

### 7.4 `/safeEval` 详解（**唯一能直接「跑」小程序并回结果的接口**）

`SafeEvalHelper.evalJson(String body)`（`smali_classes2/com/example/hikerview/ui/webdlan/SafeEvalHelper.smali`）
`DlanWebControllerSafeEvalHandler` 取值顺序：**body → query `json` → query `title`(+`page`/`timeoutSec`) 拼 JSON**。

**入参**

| 键 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `title` | String | — | 已存在的小程序名（DB `title = ?`） |
| `url` + `find_rule` | String | — | 或直接内联一条临时规则（此时 body 整体会被当作 JO 解析，必须含 `title`） |
| `page` | int | **1** | 页码（`0` 视为 1） |
| `timeoutSec` | int | **25** | 等待秒数（`0` 视为 25；SAFE_API.md 写 60，与 smali 不符） |
| 其它 JO 字段 | — | — | 走 `JSON.parseObject(body, ArticleListRuleJO)` → `fromJO`；`ua` 为空自动补 `mobile` |

**分支**

1. body 里**既无** `find_rule` 也**无** `url` → 必须给 `title` → DB 查 `ArticleListRule`；查不到 → `{"ok":false,"error":"rule not found by title",…}`；`title` 也空 → `{"ok":false,"error":"need title or url+find_rule",…}`
2. body 里有 `find_rule` 或 `url` → 当整条 JO 规则解析；`title` 空 → `{"ok":false,"error":"title required in rule JSON",…}`
3. 执行：`ArticleListModel.params(ctx, {page:int, false, rule, true, false})` → `process("ARTICLE_LIST", callback)` → `CountDownLatch.await(timeoutSec, SECONDS)`

**出参**

```json
// 成功
{"ok":true,"page":1,"title":"…","count":N,"list":[{…ArticleList…}],"build":"8.83-safe10"}
// 超时
{"ok":false,"error":"timeout","timeoutSec":25,"title":"…","build":"8.83-safe10"}
// 解析失败（callback.error 的第 1 个参数）
{"ok":false,"error":"<msg>","build":"8.83-safe10"}
```

**用法**

```bash
# A. 直接跑一条内联规则（最快验证 find_rule / js:）
curl -s -X POST "http://127.0.0.1:52020/safeEval" -H 'Content-Type: application/json' -d '{
  "title":"Demo","url":"https://example.com","col_type":"text_1",
  "find_rule":"js:setResult([{title:\"a\",url:\"http://x\"}])","page":1,"timeoutSec":30}'

# B. 跑数据库里已有的小程序
curl -s "http://127.0.0.1:52020/safeEval?title=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote("规则名"))')&page=1&timeoutSec=30"

# C. 改完立刻回写再跑（闭环）
curl -s -X POST "http://127.0.0.1:52020/saveRule" -H 'Content-Type: application/json' -d @rule.json
curl -s "http://127.0.0.1:52020/safeEval?title=规则名&page=1"
```

> 全流程会走 `preRule` → 网络请求 → `js:`/选择器 → 回调，等价于在 App 里点开该小程序的第一页（不含二级页）。
> 局域网 **无鉴权**（与官方远程编辑一致），不要暴露公网。

### 7.5 建议的自动化测试流程

1. `GET /test` 确认 `ok:true` 且记下 `build`
2. `GET /getRuleContent?title=X` 取现状（备份）
3. 本地改 `find_rule`/`pages`/`preRule` → `POST /saveRule`
4. `GET /safeEval?title=X` 断言 `count>0` 与首项 `title/url`
5. 需要覆盖二级/搜索时：把二级规则临时塞进一条 `title` 唯一的内联规则再 `safeEval`（`find_rule` 里 `js:` 直接 `setResult`），或用 `/ruleEdit` 人工确认
6. 失败回归：`/safeEval` 的 `error` 就是 `JS解析失败` 的原始 msg（§3.5）

---

## 8. 待验证清单（别再猜，需真机/动态验证）

1. **`type` 的完整枚举**：仅确认 `video`/`music`；编辑页下拉项来自代码内数组，未逐项提取。
2. **`storage` / `firstHeader` 的确切语义**：`storage` 只在 `MainActivity` 出现（`serialize=false`，疑似规则级 UI/状态存储）；`firstHeader` 只在 `ArticleListAdapter` 出现，`home.json` 值 `class`，疑似「首页首行渲染成分类 tab」。
3. **`params` 是否持久化到 DB**：`@Column(ignore=true)` 但无 `serialize=false`。
4. **`root` 目录实际值**：`getRootDir` 走 `getExternalFilesDir`，是否被设置项覆盖为 `/sdcard/hiker` 未验证。
5. **DB 表名/字段列名**：LitePal 默认小写类名，未实机 dump `hiker.db`。
6. **`refresh` 别名冲突**的最终生效者（`refreshPage` vs `setPageReverse`）。
7. **`search#` / `home#` 字面量**：未在 smali 找到；`pages` 里用这两个 path 的效果需实测（推测走 `search_url`/首页分支）。
8. **端口回退 52020→52025**：smali 里只有默认常量 `0xcb34`，未见回退循环；`SAFE_API.md` 的说法待实测（`netstat` 占用 52020 后再启动）。
9. **`X5/McpEngine`（`com.juyue.qjs.McpEngine`）路径**：`JSEngine.evalJS(String,String)` 里出现 `McpEngine.register(this)`，说明还有一套 QuickJS 侧实现，未展开。
10. **safe10 相对 safe8 的改动**：`/safeEval` 默认超时从 60→25、`GET` 支持等仅在 smali 里可见，`SAFE_API.md` 未更新。

---

## 9. 证据（关键 smali 片段）

**E1 — `ArticleListRule` 里 `pages` 与 `proxy` 共用 ordinal 0x1f（后期追加字段的痕迹）**
`smali_classes2/com/example/hikerview/ui/home/model/ArticleListRule.smali:149-160,178-184`

```smali
.field private pages:Ljava/lang/String;
    .annotation runtime Lcom/alibaba/fastjson/annotation/JSONField;
        ordinal = 0x1f
    .end annotation
.end field
.field private proxy:Ljava/lang/String;
    .annotation runtime Lcom/alibaba/fastjson/annotation/JSONField;
        ordinal = 0x1f
    .end annotation
.end field
```

**E2 — `pages` 必须是 JSON 数组，解析成 `List<ArticleListPageRule>`**
`smali_classes2/com/example/hikerview/ui/home/model/ArticleListRule.smali` `getPageList()`

```smali
    iget-object v0, p0, Lcom/example/hikerview/ui/home/model/ArticleListRule;->pages:Ljava/lang/String;
    const-string v1, "["
    invoke-virtual {v0, v1}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    iget-object v0, p0, Lcom/example/hikerview/ui/home/model/ArticleListRule;->pages:Ljava/lang/String;
    const-class v1, Lcom/example/hikerview/ui/home/model/ArticleListPageRule;
    invoke-static {v0, v1}, Lcom/alibaba/fastjson/JSON;->parseArray(Ljava/lang/String;Ljava/lang/Class;)Ljava/util/List;
```

**E3 — JS API 靠 `@JSAnnotation` 反射注册（`alias`/`returnType`），非 `@JavascriptInterface`**
`smali/com/example/hikerview/service/parser/JSEngine.smali` `getAllFunctions()`

```smali
    const-string v2, " var ScriptAPI = java.lang.Class.forName(\"%s\", true, javaLoader);\n"
    const-class v5, Lcom/example/hikerview/service/parser/JSEngine$JSAnnotation;
    invoke-virtual {v4, v5}, Ljava/lang/reflect/Method;->getAnnotation(Ljava/lang/Class;)Ljava/lang/annotation/Annotation;
    check-cast v5, Lcom/example/hikerview/service/parser/JSEngine$JSAnnotation;
    invoke-interface {v5}, Lcom/example/hikerview/service/parser/JSEngine$JSAnnotation;->returnType()Lcom/example/hikerview/service/parser/JSEngine$ReturnType;
    invoke-direct {p0, v2, v6, v5, v4}, Lcom/example/hikerview/service/parser/JSEngine;->getFunctionStr(Ljava/lang/String;Lcom/example/hikerview/service/parser/JSEngine$ReturnType;Ljava/lang/String;Ljava/lang/reflect/Method;)Ljava/lang/String;
```

**E4 — 首页 `js:` 分流 + `MY_PAGE` 注入**
`smali/com/example/hikerview/service/parser/HomeParser.smali:49-66`

```smali
    const-string v1, "&&"
    const-string v2, "js:"
    invoke-virtual {v0, v2}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    const-string v1, "MY_PAGE"
    invoke-static/range {p5 .. p5}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    invoke-interface {v5, v1, v2}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    invoke-static/range {v1 .. v8}, Lcom/example/hikerview/service/parser/JsEngineBridge;->parseHomeCallBack(...)V
```

**E5 — 改造包 `/test` 自报构建号 `8.83-safe10`**
`smali_classes2/com/example/hikerview/ui/webdlan/DlanWebController.smali:4563` `test()`

```smali
    const-string/jumbo v2, "{\"ok\":true,\"app\":\"hiker-safe\",\"build\":\"8.83-safe10\",\"port\":"
    sget v2, Lcom/example/hikerview/ui/webdlan/RemoteServerManager;->port:I
    const-string v2, ",\"device\":\""
    const-string v1, "\",\"ruleEdit\":\"/ruleEdit\",\"hint\":\"open http://PHONE_IP:52020/ruleEdit after LAN connect\"}"
```
