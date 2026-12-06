# 海阔视界（Hiker）小程序开发文档 · 网络资料研究报告

- **研究时间**：2026-11-10 08:56–09:10 UTC（环境时钟）
- **研究方法**：抓取官网 13 个静态页 → HTML 转 Markdown 全文通读；与 APK 内置手册导出件逐节 diff；从官方/社区 GitHub 仓库拉取真实规则源码与打包产物；社区站抓取。
- **约定**：每条结论后附来源链接。「未获取到」= 已尝试但拿不到，不做推测填充。

---

## §1 来源清单

### 1.1 成功获取

| # | 来源 | URL | 类型 | 抓取时间 (UTC) | 可信度 | 说明 |
|---|---|---|---|---|---|---|
| S1 | 在线开发者手册（TyrantGenesis 提供） | <https://docs.189.tyrantg.com/> | VitePress 静态站「Feather」 | 2026-11-10 08:56 | **高**（一手，APK 内指向它） | 可访问，HTTP 200。侧边栏共 **13 页**，全部抓取成功（见 1.3） |
| S2 | APK 内置手册导出件 | `/root/hiker/docs/builtin-help.md`（2543 行） | 官方内置 JSON 帮助文案 | 本地 | **最高**（随包发布，含 `8.83-safe5` 字样） | 10 个 `help_*.json` 分节；**无** `$` 工具分节 |
| S3 | 官方示例规则仓库 | <https://github.com/qiusunshine/hiker-rules> | GitHub 仓库（126★） | 2026-11-10 08:57 | **高**（作者本人仓库） | 含 `示例/`、`模板/`、`rules/`、真实 `.hk合集.zip` 产物、`versions.json` |
| S4 | 社区规则源码集合 | <https://github.com/TyrantG/hikerViewRules> | GitHub 仓库（51★） | 2026-11-10 09:00 | **中高**（文档站提供者本人） | 目录 `VIDEO/COMIC/TEXT/TOOL/HOME…`，规则以 `.js` 模块形式 |
| S5 | 社区新手指南 | <https://haikuoshijie.cn/archives/hai-kuo-shi-jie-xin-shou-zhi-nan> | 官方社区博客（小棉袄） | 2026-11-10 09:04 | **中**（社区运营方，非逐条技术规范） | 站点标题「小棉袄的百味人生」，有「软件定位/什么是小程序/如何导入」 |
| S6 | 仓库规则 + 订阅工作流 | <https://github.com/qiusunshine/HikerDepotRules>、<https://github.com/RebornQ/HikerRules> | GitHub 仓库 | 2026-11-10 09:02 | **中** | 用 GitHub Actions 合并 `rules/*.json` → `manifest.json` 供订阅 |
| S7 | Node.js 开发工具包 | <https://github.com/Lingyan000/hiker-nice> | GitHub / npm | 2026-11-10 09:02 | **中低**（第三方工具，非规范） | `lib/validate.ts` 只做 JSON/statusCode 兼容判断，无字段 schema |
| S8 | 应用源码 | <https://github.com/qiusunshine/hikerView> | GitHub 仓库 | 2026-11-10 09:06 | **高**（但仅取到遗留模型） | `model/MovieRule.java` 为旧版模型，与现行 32 字段规则对象不一致 |
| S9 | 版本清单 | <https://raw.githubusercontent.com/qiusunshine/hiker-rules/master/versions.json> | 官方 JSON | 2026-11-10 09:06 | **高** | `hiker v8.82 / c5590`，`youtoo v6.82` |

### 1.2 未获取到 / 被拦截

| 目标 | 结果 | 说明 |
|---|---|---|
| <https://www.123pan.com/s/fajA-QGqQh.html>（zerOne123 的 Web 规则编辑器桌面版 / 浏览器扩展） | **未获取到** | 连接超时（`curl` exit 28），无内容。其功能描述只能引内置手册原文 |
| <https://zhuanlan.zhihu.com/p/583623057>（知乎相关文章） | **未获取到** | HTTP 403（反爬） |
| <https://blog.csdn.net/weixin_46596269/article/details/121590008>（CSDN 相关文章） | **未获取到** | HTTP 521（源站不可用） |
| `https://docs.189.tyrantg.com/sitemap.xml`、`/llms.txt` | **未获取到** | 均 HTTP 404；站点无 sitemap，目录以侧边栏为准 |
| 微信公众号 / QQ 群内的教程 | **未获取到** | 非公开可抓取渠道 |

> 检索途径说明：本会话 `web_search` 工具不可用（上游 API 401），改用 DuckDuckGo HTML 端点 + GitHub REST API 直接检索，结果以实际抓取页面为准。

### 1.3 S1 站点结构（VitePress，13 页全量）

主导航：`海阔视界文档` / `JS指南` / `$工具` / `GitHub`。侧边栏：

| 侧边栏名称 | 路径 | 转换后行数 |
|---|---|---|
| 使用技巧 | `/docs/hikerview/help_skill.html` | 51 |
| 常用规则 | `/docs/hikerview/help_rules.html` | 346 |
| 组件样式 | `/docs/hikerview/help_col_type.html` | 356 |
| JS指南 | `/docs/hikerview/help_js.html` | 1413 |
| 资源标识 | `/docs/hikerview/help_tag.html` | 124 |
| 二级列表 | `/docs/hikerview/help_film_list_rules.html` | 156 |
| 网页接口 | `/docs/hikerview/help_web_bridge.html` | 346 |
| 口令标识 | `/docs/hikerview/help_auto_import.html` | 172 |
| 链接跳转路由 | `/docs/hikerview/help_link.html` | 284 |
| 开放API接口 | `/docs/hikerview/help_api.html` | 128 |
| 静态属性 | `/docs/$/static_property.html` | 62 |
| 静态方法 | `/docs/$/static_method.html` | 287 |
| 方法 | `/docs/$/method.html` | 19（**仅有标题，无正文**） |

---

## §2 官方开发流程（从建规则到分享上架）

> 说明：官方**没有**一篇线性「教程」。以下流程由 S1 各页 + S2 打包/订阅章节 + S5 新手指南拼合，每步都标注出处；拼合部分单独提示。

### 步骤 1 · 理解「小程序 = 规则 = 把网页变成原生界面的载体」

- 「简单的规则实现复杂的功能，原来需要在浏览器中浏览的网页都能变成原生界面」；「软件只是一个容器、一个转码工具，不提供内容，可以自己导入或者编写小程序」；「什么是小程序？把网页变成原生界面的载体，即规则」— [S5 新手指南](https://haikuoshijie.cn/archives/hai-kuo-shi-jie-xin-shou-zhi-nan)
- 站点首页口号：「利用海阔内置语法，自由构建小程序…无需繁琐的代码编写」— [S1 首页](https://docs.189.tyrantg.com/)

### 步骤 2 · 开发入口与调试入口

| 入口 | 方式 | 来源 |
|---|---|---|
| 内置开发者手册 | 软件设置 → 开发者手册；手册里「使用技巧」页有指向在线文档的链接 | S2 `help_skill.json`；[S5 新手指南](https://haikuoshijie.cn/archives/hai-kuo-shi-jie-xin-shou-zhi-nan) |
| 在线文档 | `https://docs.189.tyrantg.com` | [S1](https://docs.189.tyrantg.com/) |
| Web 规则编辑器（桌面/浏览器扩展） | 内置手册「使用技巧」页；作者 zerOne123（宽佬）；支持代码高亮、自动补全、模板、分模块编辑 | S2 `help_skill.json`（**S1 该页无此条**，见 §5） |
| Web 编辑模式路由 | `hiker://webRule`，点击即开启 Web 编辑规则模式 | [S1 链接跳转路由](https://docs.189.tyrantg.com/docs/hikerview/help_link.html) |
| 开发助手页 | `hiker://debug`，做成首页按钮一点即跳 | 同上 |
| 报错/日志 | `setError(x)`（缩写 `error`）、`log(x)`；`setError` 可用来打印 `MY_URL`、`getRule()` 调试 | [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html) |
| WebView 里抓 DOM | `webRule://链接@JS代码`、`x5Rule://链接@JS代码`，每 250ms 轮询 JS 返回值，30s 超时 | [S1](https://docs.189.tyrantg.com/docs/hikerview/help_link.html) |
| 后台执行 webRule | `executeWebRule(url, jsString, opts)`，同步阻塞，默认 30s 超时 | S2 `help_js.json`（**在线文档无**） |
| X5 过盾 | `fetchViaX5(url, opts)`，走 TBS/X5 内核，失败原因可用 `getVar('fetchViaX5_error')` 读 | S2 `help_js.json`（**在线文档无**） |

### 步骤 3 · 写规则本体：一个 JSON 对象，两个必填字段

最小可用规则对象只需 `title` + `url` + `rule`（或 `find_rule`）：

```json
{"title": "Poki游戏", "url": "hiker://empty##https://poki.cn", "interceptor": "", "rule": "js:\nsetResult([...])"}
```

依据：`qiusunshine/hiker-rules` 仓库 `rules/xiujue/mini-program.json` 中 14 条真实规则，键集合恰为 `{col_type, interceptor, pages, rule, title, ua, url}` — [S3](https://github.com/qiusunshine/hiker-rules)。

规则可来自两种写法（可混用）：

1. **选择器写法**：`url` + `find_rule`（列表;标题;图片;描述;链接）— 见 §3.3
2. **纯 JS 写法**：`find_rule` / `rule` 以 `js:` 开头，用 `getResCode()` 取源码、`setHomeResult` / `setSearchResult` / `setResult` 返回 — 见 §3.5

### 步骤 4 · 命名与组织（多页面）

- 子页面：定义后以 `hiker://page/标识` 打开；文档描述「子页面标识形如 `index.html`」「子页面其实类似二级页面，只是界面上做了优化」— [S1 二级列表](https://docs.189.tyrantg.com/docs/hikerview/help_film_list_rules.html)
- 跨小程序调用子页面：`hiker://page/index?rule=xxx` — 同上
- **`pages` 字段**：真实规则里把子页面写进规则对象的 `pages`（JSON 字符串，元素 `{col_type, name, path, rule}`）。**此字段在线文档与内置手册均未收录说明**，结构取自 [S3](https://github.com/qiusunshine/hiker-rules) 真实样本，见 §4.5 与 §5。

### 步骤 5 · 调试要点（官方给的调试手段）

- `setError('111')` 返回报错信息「可用来调试」— [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html)
- `log({key:'value'})` 只接受一个参数 — 同上
- 页面级调试：`#noLoading#` 关 loading、`#noRefresh#`、`#noHistory#` 等标识 — [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)
- 二级页不允许调 `back()`（一级页面已屏蔽）— [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html)
- `hiker://debug` 开发助手页 — [S1 链接路由](https://docs.189.tyrantg.com/docs/hikerview/help_link.html)

### 步骤 6 · 打包（三种产物，官方唯一定义在 S2）

| 产物 | 扩展名 | 内部结构 | 来源 |
|---|---|---|---|
| 单规则 | `.hiker` / `.txt` 口令 | 口令文本：`海阔视界…￥<标识>￥<规则JSON或URL>`（见 §3.7） | S2 `help_auto_import.json` + [S3 真实 .hiker 文件](https://github.com/qiusunshine/hiker-rules/tree/master/rules) |
| 小程序包 | `.hk小程序.zip` | `rule.json`（规则本体）+ `libs.zip`（`require`/`requireCache` 产生的依赖）+ `data.zip` + `data2.zip` + `require.json`（远程依赖表） | S2 `help_api.json`「小程序包」 |
| 合集包 | `.hk合集.zip` / `.hkpkg` | 可含 `.hiker`、`.txt` 规则、`.hk小程序.zip`、`.json` 聚合、`.txt`/`.hiker` 云口令，另可含 `.hkshell` 脚本 | S2 `help_api.json`「小程序合集包」 |

- `libs.zip` 来源：`require`/`requireCache` 拉取远程依赖后落到 `libs` 目录的 js — S2
- `data.zip` = `hiker://files/data/<规则名>/` 下文件；`data2.zip` 只参与包分享，不进备份/WebDav（常用于分发 Drpy 源）— S2
- `.hkshell` 脚本：类 Dockerfile，每行只支持 `COPY`；也支持 `js:` 开头 + `copyFiles(a, b, c)` — S2

实测验证：`12月小程序合集.hk合集.zip`（3.3 MB）解包后确为 `*.json`、`*.hiker`、内嵌 `DrpyHiker和297个测试源.hk合集.zip`（内含 `DrpyHiker.hk小程序.hkzip` 与 `drpy_js/*.js`）— 与 S2 描述一致。

### 步骤 7 · 分享

| 方式 | 做法 | 来源 |
|---|---|---|
| 单规则口令 | 前缀 `海阔视界规则分享，当前分享的是：小程序￥home_rule_v2￥` + 规则 JSON | [S4 tyrantgenesis.js](https://github.com/TyrantG/hikerViewRules/blob/master/tyrantgenesis.js) 中的常量 `rule_password` |
| 合集口令 | 前缀 `海阔视界，首页频道合集￥home_rule_url￥` + 规则 JSON 文件 URL | 同上常量 `collection_password`；S2 标识表 |
| 点按钮导入 | url 写成 `rule://` + base64(前缀 + 内容) | [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)「支持点击导入规则」；S4 中 `"rule://"+base64Encode(rule_password+JSON.stringify(each.rule))` 为其真实实现 |
| 分享文件/文件夹 | `share://hiker://files/a.txt`；`shareDirectory(path, name)`（第二个参数不传默认 `<文件夹名>.hk合集.zip`） | [S1 链接路由](https://docs.189.tyrantg.com/docs/hikerview/help_link.html)、S2 |
| 提交云仓库 | `publishRule(rule)`，软件弹窗征得用户同意后才上传；账号密码用口令 `￥publish_account￥` 设置 | S2 `help_js.json` + `help_auto_import.json` |
| 网页里导入 | `fy_bridge_app.importRule('口令')` | [S1 网页接口](https://docs.189.tyrantg.com/docs/hikerview/help_web_bridge.html) |

### 步骤 8 · 订阅（分发后的自动更新）

- 订阅标识 `home_sub`：`海阔视界，合集规则订阅￥home_sub￥https://gitee.com/sub.json` — S2 `help_auto_import.json`
- 订阅地址须**直接返回小程序规则合集数组** — S2 `help_api.json`
- 高级用法：订阅地址可写 JS，`http://a.com/1.txt@js=let a = fetch(input); JSON.parse(a).url`；返回网址→继续拉规则数组；返回 `hiker://empty`/`toast://` → 视为规则自己做了更新提示；返回空或 `error:` 开头 → 记检测更新失败 — S2 `help_api.json`
- 仓库化订阅（社区实践）：`rules/*.json` 单文件单规则 → GitHub Actions 合并成 `manifest.json` → 用户订阅该 manifest — [S6 RebornQ/HikerRules README](https://github.com/qiusunshine/HikerDepotRules)
- 依赖更新口令：`海阔视界，依赖更新￥require_url￥https://xxx.cn/test.js` — S2

---

## §3 字段 / 语法 / API 速查

### 3.1 规则对象字段（32 个键，实测并集）

来源：`qiusunshine/hiker-rules` 的 `rules/xiujue/mini-program.json`(14 条) ∪ `12月小程序合集.hk合集.zip` 内 `2024-12-13-38个小程序.json`(38 条)，键并集 = **32** — [S3](https://github.com/qiusunshine/hiker-rules)。

| 字段 | 取值 / 形态 | 作用 | 文档出处 |
|---|---|---|---|
| `title` | 字符串 | 小程序名（频道名） | S2/S3 |
| `author` | 字符串 | 作者，如 `"Joker&&Reborn"` | S3 样本 |
| `version` | 整数（如 `32`、`6`） | 规则版本号 | S3 样本 |
| `type` | `video` / `read` / `news` / `cartoon` / `live` / `all` / `other` / `tool` | 内容类型（决定播放器/阅读器行为） | S3 样本实测取值 |
| `group` | 字符串（如 `"①推荐"`、`"综合"`） | 分组名 | S3 样本 |
| `url` | 链接，含 `fypage` 等占位；常见 `hiker://empty##<真实地址>` | 首页频道请求地址 | [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html) |
| `find_rule` | `列表;标题;图片;描述;链接` 或 `js:` 代码 | **首页频道解析规则** | 同上 |
| `col_type` | 见 §3.2 | 默认显示样式 | [S1 组件样式](https://docs.189.tyrantg.com/docs/hikerview/help_col_type.html) |
| `search_url` | 链接，关键词用 `**`（冲突时用 `%%`） | 搜索入口 | [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html) |
| `searchFind` | `列表;标题;链接;描述;详情;图片` 或 `js:` | **搜索解析规则** | 同上 |
| `detail_find_rule` | 同上格式 | **二级列表解析规则** | [S1 二级列表](https://docs.189.tyrantg.com/docs/hikerview/help_film_list_rules.html) |
| `detail_col_type` | 样式名 | 二级页默认样式 | S3 样本 |
| `sdetail_find_rule` / `sdetail_col_type` | 同上 | **搜索结果的二级**规则 / 样式 | S3 样本（`sdetail_find_rule` 非空 7 条） |
| `last_chapter_rule` | 规则字符串或 `js:` | 收藏页「最新章节」解析 | S2 `help_js.json`「修改最新章节规则」 |
| `class_name` / `class_url` | 文本 / 链接 | 分类（替换 `fyclass`） | [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html) |
| `area_name` / `area_url` | 文本 / 链接 | 地区（`fyarea`） | 同上 |
| `year_name` / `year_url` | 文本 / 链接 | 年代（`fyyear`） | 同上 |
| `sort_name` / `sort_url` | 文本 / 链接 | 排序（`fysort`） | 同上 |
| `ua` | `mobile` / `pc` / `auto` | 请求 UA 档位 | S3 样本实测取值 |
| `preRule` | JS 代码（无需 `js:` 前缀） | **JS 预处理**，首页/搜索解析前执行，可读 `MY_RULE` | [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)「JS预处理」；23/38 条有值 |
| `proxy` | 一行一条 `原地址=>新地址` | 网络请求代理，对 fetch/request/require/首页/搜索链接生效 | [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)「网络请求代理 proxy」 |
| `icon` | 图片链接 | 小程序图标 | S3 样本 |
| `titleColor` | 颜色串，如 `#ff228be6` | 标题颜色 | S3 样本（**文档未说明**） |
| `pages` | JSON 字符串，元素 `{col_type,name,path,rule}` | 内置子页面定义 | S3 样本（**文档未收录**，见 §5） |
| `rule` | `js:` 代码 | 纯 JS 版解析规则（与 `find_rule` 二选一/并存） | S3 `mini-program.json` |
| `interceptor` | 实测均为 `""` | **未获取到说明**（两份文档均无此字段） | — |
| `firstHeader` | 实测值如 `"sort"` | **未获取到说明** | — |

> 注（38 条样本实测计数）：`searchFind` 非空 26 条、`search_url` 非空 26 条、`preRule` 非空 23 条、`detail_find_rule` 非空 **8** 条、`sdetail_find_rule` 非空 **7** 条、`proxy` **0** 条；单条记录的键数在 **27~30** 之间浮动（`titleColor`/`firstHeader` 只有部分记录带）。

### 3.2 `col_type` 组件样式（在线 46 + 内置独占 7 = 53）

来源：<https://docs.189.tyrantg.com/docs/hikerview/help_col_type.html>（46）与 S2 `help_col_type.json`（53）；下表的「仅内置」项在线文档没有。

| 分类 | 样式 | 说明 |
|---|---|---|
| 影视 | `movie_3`（默认）、`movie_3_marquee`、`movie_2`、`movie_1`、`movie_1_left_pic`、`movie_1_vertical_pic`、`movie_1_vertical_pic_blur` | 1/2/3 列图文；`movie_1_vertical_pic_blur` 背景高斯模糊，可 `extra:{gradient:true}` |
| 文本 | `text_1`、`text_center_1`、`text_2`、`text_3`、`text_4`、`text_5`、`long_text`、`rich_text` | `text_*` 支持 `extra:{textAlign:'left'}`、`extra:{lineVisible:false}`；`long_text` 支持 `extra:{textSize:18}`（默认 16.5）；`rich_text` 支持 `lineSpacing` |
| 图片 | `pic_3`、`pic_3_square`、`pic_2`、`pic_2_card`、`pic_1`、`pic_1_full`、`pic_1_center` | `pic_1_full` 宽=屏宽，高按比例；`pic_1_center` 用于验证码等小图 |
| 图标 | `icon_4`、`icon_4_card`、`icon_small_4`、`icon_small_3`、`icon_round_4`、`icon_round_small_4`、`icon_2`、`icon_2_round` | 桌面图标式 / 左图右文 |
| 图标（仅内置） | `icon_1_left_pic`、`icon_3_round_fill`、`icon_3_fill`、`icon_5`、`icon_5_no_crop` | 行内列数 3/5 的图标变体；`icon_5_no_crop` 不做圆形裁剪 |
| 装饰 | `line`、`line_blank`、`blank_block`、`avatar`、`text_icon` | 分割线 / 空白块 / 头像 / 左文右图 |
| 卡片 | `card_pic_2`、`card_pic_1`、`card_pic_2_2`、`card_pic_2_2_left`、`card_pic_3`、`card_pic_3_center`（仅内置） | `card_pic_2_2` 需连续 push 两个自动聚合 |
| 按钮组 | `flex_button`、`scroll_button` | 自适应流式 / 横向滚动，连续 push 自动聚合，标题支持 html |
| 交互 | `input`、`icon_1_search` | `input` 的 `url` 是点击确定时执行的 JS（`input` 为输入值）；`extra` 支持 `onChange`/`titleVisible`/`defaultValue`/`type`(`textarea`/`password`/`number`)/`height`/`highlight` |
| 网页 | `x5_webview_single` | X5 组件；**一个页面只能有一行**；`desc` 控高度：`float&&255`、`list&&video`、`list&&screen`、`list&&screen-100`、`float&&top`；extra 支持 `canBack`/`ua`/`js`/`jsLoadingInject`/`blockRules`/`referer`/`urlInterceptor`/`floatVideo`/`showProgress`/`autoPlay`/`imgLongClick` |
| 视频（仅内置） | `video` | 基于 X5（与 `x5_webview_single` 不能共存）；`{col_type:'video', url:'https://a.com/1.mp4'}`；`extra` 传 headers；动态刷新用 `refreshVideoSource(url, headers)`；**只吃直链，不能是 `video://`** |
| 混用 | 逐项 `col_type` | JS 解析时可 `j[0].col_type='text_3'`；非 JS 解析不支持混用 |

`text_1` 红/橙混排：用中文引号包住要变色的片段，如 `““小棉袄””‘‘真帅’’啊`（真实规则里写成 `'““””' + it.fontcolor('red')`）— [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)「text_1字体颜色混排」、[S1 组件样式](https://docs.189.tyrantg.com/docs/hikerview/help_col_type.html)、[S3 样本](https://github.com/qiusunshine/hiker-rules)。

### 3.3 选择器语法（`find_rule` / `searchFind` / `detail_find_rule` 通用）

格式：`列表;标题;图片;描述;链接`（首页）；`列表;标题;链接;描述;详情;图片`（搜索）。**搜索前三个必填**，后三个可用 `*` 占位 — [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)。

| 语法 | 含义 | 示例 |
|---|---|---|
| `A&&B` | 取 A 的子元素 B（类 querySelector） | `body&&#post-list&&li` |
| `#id` / `.class` / `tag` | id / class / 标签选择器 | `.index-intro&&Text` |
| `Text` / `Html` | 取纯文字 / 含标签文本；**其余默认取属性名** | `img&&src`、`a&&href`、`.c&&Text` |
| `A--B` | 排除 | `body--a&&a&&href`（排除第一个 a 后取第一个 a 的 href） |
| `,索引` | 取第 N 个，支持负数 | `body&&a,1`（第二个）、`body&&a,-1&&href`（倒数第一） |
| `A\|\|B` | 或：先找 A，找不到再找 B | `body&&#app\|\|#app2&&Text` |
| Jsoup 原生 | 只要不与 `&&`/`\|\|` 冲突即可用 | `body img[src$=.png]&&src` |
| 多选择器拼接 | 用 `+` 连接，字符串用 `'` 包 | `a,0&&title+'--'+a,1&&title` |
| 后置 JS | `.js:` 后缀，`input` 为上游值 | `a&&href.js:'https://x.com/'+input` |
| 全 JS 规则 | 整条规则以 `js:` 开头 | 见 §3.5 |
| `fyIndex` | 二级列表「按点击位置取不同规则」 | `body&&.list,fyIndex&&li` |
| `fyclass`/`fyarea`/`fyyear`/`fysort`/`fyAll`/`fypage` | 分类/地区/年代/排序/全类型/页数替换词 | `...&start=fypage@-1@*20@&tags=fyclass` |

`fypage` 进阶：`fypage@-1@*20@` 表示 0,20,40 递增；**页数规则不可放最末尾**（末尾要加无效串如 `?_t=0`）；首页非 `fypage` 时用 `http://a.com/fypage.html[firstPage=http://a.com/]` — [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)。

### 3.4 链接增强与资源标识（`#...=`）

| 标识 | 作用 | 来源 |
|---|---|---|
| `;get;GBK;{UA@x&&Cookie@y}` / `;POST;gbk;{...}` | 请求方式/编码/header 后缀 | [S1](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html) |
| `@headers={"User-Agent":"…","Cookie":"…"}` | 图片/资源自定义 header（旧写法 `@Referer=…@User-Agent=…@Cookie=…`，`@Cookie` 须在最后） | 同上 |
| `@lazyRule=…` | 二级列表/首页点击时二次解析真实链接；`&&` 用中文 `＆＆＆＆` 代替；**不能嵌套，只能用于最后一级** | 同上 |
| `@rule=…` | 深层嵌套（可多个 `@rule=`） | [S1 二级列表](https://docs.189.tyrantg.com/docs/hikerview/help_film_list_rules.html) |
| `@import=js:<JS>` | 剪贴板云口令自动识别：`input` = 前面那行的内容 | S2 `help_auto_import.json` |
| `#noLoading#` `#noHistory#` `#noRecordHistory#` `#noRefresh#` `#background#` `#immersiveTheme#` `#fullTheme#` `#readTheme#` `#gameTheme#` `#autoPage#` `#autoCache#` `#cacheOnly#` `#pre#` `#noPre#` `#originalSize#` `#ignoreImg=true#` `#ignoreVideo=true#` `#ignoreMusic=true#` `#isVideo=true#` `#isMusic=true#` `#ignoreM3U8#` `#isM3u8#` `#m3u8` `#memoryPosition=full` | 统一约定：请求时自动删除该标识，仅作标记；主题标识改页面渲染形态 | [S1 资源标识](https://docs.189.tyrantg.com/docs/hikerview/help_tag.html) |
| **仅内置**：`#memoryPage#` `#concat#` `#fastPlayMode#` `#threads=xxx#`（3–32，只能配 `#fastPlayMode#`）`#checkMetadata=false#` | 记忆页数 / 分段视频拼接 / 极速播放 / 线程数 / 跳过音频元数据 | S2 `help_tag.json` |
| `web://` `x5://` `x5Play://` `x5WebView://` `rule://` `pics://` `toast://` `input://` `confirm://` `copy://` `select://` `download://` `share://` `fileSelect://` `video://` `editFile://` `openFile://` `javascript:` | URL 路由前缀 | [S1 链接跳转路由](https://docs.189.tyrantg.com/docs/hikerview/help_link.html) |
| `hiker://home@A\|\|B\|\|http://c` `hiker://empty` `hiker://search?s=&group=&rule=` `hiker://page/x?rule=y` `hiker://history?rule=` `hiker://collection?group=` `hiker://explore?path=` `hiker://localMedia` `hiker://webSearch` `hiker://webdav` `hiker://webRule` `hiker://debug` `hiker://files/...` | 内部路由 | 同上 + S2 |

### 3.5 `js:` 规则常用 API（按用途分组）

来源：<https://docs.189.tyrantg.com/docs/hikerview/help_js.html>（下称 S1-js）与 S2 `help_js.json`；标「仅内置」的在线文档没有。

**返回结果**

| API | 说明 |
|---|---|
| `setResult(arr)` | 通用返回；搜索项还可带 `content`；最新章节只能返回字符串 |
| `setHomeResult(arr)` / `setSearchResult(arr)` | 首页/搜索专用；元素 `{title,pic_url&#124;img,desc,url}` / `{title,img&#124;pic_url,desc,content,url}` |
| `setPreResult(arr)` | 先返回首屏、再 `setResult` 追加（**必须成对且顺序固定**，不支持多次 `setResult`）— 仅内置 |
| `getResCode()` | 取当前页面的网页源码 |

**取值与解析**：`parseDom`(`pd`)、`parseDomForHtml`(`pdfh`)、`parseDomForArray`(`pdfa`)、`xpath`/`xpathArray`(`xpa`)、`getRule()`、`getParam(k,def)`、`request('hiker://page/x')`

**JS 域内变量**：`MY_URL`、`MY_HOME`、`MY_RULE`、`MY_PAGE`、`MY_TYPE`（`home`/`search`）、`MY_PARAMS`、`MY_NAME`（`海阔视界`/`嗅觉浏览器`）、`MOBILE_UA`、`PC_UA`、`input`

**请求**：`fetch` / `post` / `fetchPC` / `postPC`；选项 `{headers,body,method,withHeaders,withStatusCode,redirect,timeout,inputStream,toHex,onlyHeaders,dns}`；`buildUrl`、`batchFetch`(`bf`)、`fetchCookie`、`http.fetch().success().error().start()`

**网络增强**：`registerDNS({'.a.com':'1.1.1.1'})`（需用户授权）、`ipping`、`findReachableIP`、`getIP`

**存储**：`putVar/getVar/clearVar`（进程内全局）、`putMyVar/getMyVar/clearMyVar/listMyVarKeys`（规则内）、`setItem/getItem`、`setPublicItem/getPublicItem/clearPublicItem`（跨规则公开）、`storage0.*`（存 JSON 对象）；私密文件 `saveFile/readFile/deleteFile/fileExist`（`hiker://files/rules/files/<规则名>/`，自动加解密）

**媒体**：`cacheM3u8`/`batchCacheM3u8`(`bcm`)、`fixM3u8`、`clearM3u8Ad`/`clearM3u8AdLazy`、`cacheM3u8WithPngProxy`、`refreshVideoUrl`（仅内置）、`startProxyServer`、`isVideoOrMusic`（仅内置）、`getHeaderUrl`、`videoUrls`

**界面**：`refreshPage(boom)`、`setPageTitle/getPageTitle`、`setPagePicUrl`、`setPageParams`、`toast`、`showLoading/hideLoading`、`confirm`、`showSelectOptions`/`select://`（仅内置，支持 `selectedIndex`、`bottom`、`col`、`MY_INDEX`）、`updateItem/deleteItem/deleteItemByCls/addItemAfter/addItemBefore/findItem/findItemsByCls`、`setPageReverse/isPageReversed`（仅内置）、`addListener('onRefresh'\|'onClose', str)`

**工具**：`md5`、`base64Encode/Decode`、`decodeStr/encodeStr`、`aesEncode/Decode`、`rsaEncrypt/Decrypt`、`rc4`、`hexToBytes`、`hexToBase64`、`writeHexFile`、`getCryptoJS()`+`eval`、`window0.btoa/atob`、`$.dateFormat`、`$.type`、`convertBase64Image`、`_base64`

**模块**：`require(url, headers, ver)`（顶层 eval，md5 缓存）、`requirejs('a')` / `require('a')`（CommonJS，读 `libs/a.js`）、`requireCache`(`rc`)、`fetchCache`(`fc`)、`deleteCache`、`loadJavaClass(dex, class, soDir)`（高危需授权）、`getCpuAbi()`、`evalPrivateJS(code)`

**并发/任务**：`batchExecute`(`be`，最大 16 线程、单任务 ≤30s)、`syncExecute`、`registerTask(id, ms, code)`（最小 500ms）、`unRegisterTask`

**其他（仅内置）**：`fetchViaX5`、`getX5PageHtml`、`executeWebRule`、`loadReadContentPage`/`getReadContentData`、`publishRule`、`openAppIntent`、`createQRCode`/`createQRCodeToFile`、`shareDirectory`、`getFetchViaX5Error`

### 3.6 `$` 工具（在线独占，内置手册无此分节）

| API | 作用 | 来源 |
|---|---|---|
| `$.toString(fn, ...args)` | 函数 → 立即执行字符串，`((a,b)=>{…})(1,2)` | [S1 静态方法](https://docs.189.tyrantg.com/docs/$/static_method.html) |
| `$.stringify(obj)` | 对象/函数 → 字符串 | 同上 |
| `$.require(path, importParam)` | 取模块 `$.exports`；闭包隔离，外部变量需传参或 `$.hiker.x` | 同上 |
| `$.type(x)` / `$.dateFormat(d, fmt)` / `$.log(...)` | 类型 / 日期格式化 / 格式化输出 | 同上 |
| `$.hiker` / `$.exports` | 顶层作用域访问 / 模块导出 | [S1 静态属性](https://docs.189.tyrantg.com/docs/$/static_property.html) |
| `$(url).rule(fn,args)` | 生成 `url@rule=js:(…)()` | [S1 二级列表](https://docs.189.tyrantg.com/docs/hikerview/help_film_list_rules.html) |
| `$(url).lazyRule(fn,args)` | 生成 `url@lazyRule=.js:(…)()` | 同上 |
| `$(url).x5Rule(fn)` / `.webLazy()` / `.x5LazyRule()` / `.b64()` | 生成 `javascript:` / webRule / x5 链接 | [S1 方法页仅有标题](https://docs.189.tyrantg.com/docs/$/method.html)（正文缺失） |
| `$(default,hint).input(fn)` / `$(hint).confirm(fn)` / `$.select()` | 弹输入框 / 确认框 / 下拉 | 同上 |

> `$().method` 页正文**未获取到**（页面只有 10 个 `##` 标题，无内容）。

### 3.7 口令 / 导入标识（`￥` 分隔）

格式：`海阔视界，<类型名>￥<标识>￥<内容>` — S2 `help_auto_import.json`

| 标识 | 用途 |
|---|---|
| `home_rule` | 单个首页频道（内容为规则 JSON） |
| `home_rule_url` | 首页频道合集（内容为 URL，返回单规则或合集 JSON） |
| `home_rule_v2` | 「规则分享，当前分享的是：小程序」— 来自 S4 常量，S2 表未列该标识 |
| `search_engine_v2` / `search_engine_url` | 搜索引擎 / 合集 |
| `js_url` | 网页插件（`<域名>_<序号>_<名字>@<URL>`，按序号先后加载） |
| `ad_url_rule` / `ad_subscribe_url` | 广告网址拦截 / 广告订阅（`{urlV2, domBlockRuleUrl}`） |
| `bookmark` / `bookmark_url` | 书签规则 / 合集 |
| `file_url` | 本地文件 |
| `fast_play_urls` / `xt_dialog_rules` | 极速播放白名单 / 嗅探弹窗黑名单 |
| `home_sub` | **小程序规则订阅** |
| `publish_account` | 云仓库账号密码（`user@pass`） |
| `require_url` | 更新依赖 |
| `web-proxy` | 浏览器代理规则 |
| `@import=js:` | 云口令钩子：`input` = 前一行内容 |

**实测观察**：`云简搜索引擎规则「114」条.hiker` 实际分隔符是 `$` 而非 `￥`，尾部追加了 `$a@import=js:$.require('import?rule='+"云盘君.简")(input)`；base64 段解出 114 条 `{name,author,find,basicUrl,findAliUrl,page,lastModify,group,ruleType}` 的搜索引擎条目（`ruleType:"HTML"`）。`$` 与 `￥` 两种写法都在真实文件中出现，**哪一个才是规范分隔符：未获取到明确说明**。

### 3.8 网页侧接口（X5 组件 / webview 内）

`fy_bridge_app`，可简写 `fba` — [S1 网页接口](https://docs.189.tyrantg.com/docs/hikerview/help_web_bridge.html)：

`setAppBarColor` / `playVideo` / `playVideos` / `showPic` / `setWebTitle` / `setWebUa` / `importRule` / `writeFile` / `request` / `request00` / `requestAsync` / `putVar` / `getVar` / `clearVar` / `getCookie` / `refreshPage` / `getInternalJs` / `parseDomForHtml` / `parseDomForArray` / `refreshX5Desc` / `saveImage` / `open` / `newPage` / `parseLazyRule` / `parseLazyRuleAsync` / `parsePaste` / `getHeaderUrl` / `getRequestHeaders` / `getUa` / `openThirdApp` / `clearM3u8Ad` / `getUrls` / `log` / `toDetailPage`（已废弃）

**坑**：`javascript:` 模式下浏览器内核问题导致 `request` 等不可用，须先 `eval(fy_bridge_app.getInternalJs())`；网页里 `$` 可能被页面占用，工具对象写作 **`$$$`**（如 `$$$.toString(...)`）— 同上，并在 [S3 真实规则](https://github.com/qiusunshine/hiker-rules) 中得到印证（38 条样本里 `$$$()` 只出现在注入 webview 的 `extra.js` 中，且配套 `fy_bridge_app.parseLazyRule`）。

---

## §4 示例小程序源码

> 以下均为真实产物原文，未改写逻辑；仅加注释说明。

### 4.1 最小可用小程序（8 行 JS + X5 组件）

来源：[S3 `rules/xiujue/mini-program.json`](https://github.com/qiusunshine/hiker-rules) 中的「Poki游戏」。

规则对象（压缩后即一条 `.hiker` 口令的内容）：

```json
{"title":"Poki游戏","url":"hiker://empty##https://poki.cn","interceptor":"","rule":"js:\nsetResult([{\n    url: MY_URL.split(\"##\")[1],\n    col_type: \"x5_webview_single\",\n    desc: \"float&&100%\",\n    extra: {\n        canBack: true\n    }\n}])"}
```

`rule` 展开：

```js
js:
setResult([{
    url: MY_URL.split("##")[1],   // MY_URL = "hiker://empty##https://poki.cn" → 取真实地址
    col_type: "x5_webview_single",// 整页一个 X5 组件
    desc: "float&&100%",           // 悬浮 + 满高
    extra: {
        canBack: true              // 启用返回键
    }
}])
```

要点：`hiker://empty##<真实地址>` 是「不请求、只借道传参」的常用写法（`hiker://empty` 直接返回空字符串，见 [S1 链接跳转路由](https://docs.189.tyrantg.com/docs/hikerview/help_link.html)「hiker://empty」条目）。

### 4.2 选择器 + JS 混写（含 `fypage` 翻页）

来源：同上仓库「吾爱破解」，**原文照录**：

```js
js:
var res = {};
var d = [];
var html = getResCode();

//列表
var list = parseDomForArray(html,'body&&tbody[id]');

for(var i=1;i<list.length+1;i++){
d.push({
title: (i)+ '. ' +parseDomForHtml(list[i-1],'.xst&&Text'),
url:'x5://https://www.52pojie.cn/'+parseDomForHtml(list[i-1],'a&&href'),
col_type: 'text_1'});
}

res.data = d;
setHomeResult(res);
```

配套 `url`：`https://www.52pojie.cn/forum.php?mod=guide&view=hot&page=fypage`
→ 软件把 `fypage` 换成 1,2,3…（见 §3.3），并在 JS 里通过 `MY_PAGE` 可读当前页。

要点：`setHomeResult` 支持 `{data: [...]}` 或直接数组；`x5://` 前缀表示用 X5 全屏打开而非二级解析（[S1 链接路由](https://docs.189.tyrantg.com/docs/hikerview/help_link.html)）。

### 4.3 二级页 + 子页面 require（`$.rule` 深链模式）

来源：[S4 `VIDEO/OneList.js`](https://github.com/TyrantG/hikerViewRules/blob/master/VIDEO/OneList.js)，**1115 B 全文照录**：

```js
const empty = 'hiker://empty'

const baseParse = () => {
  let d = []
  const json = getResCode()
  const list = JSON.parse(json).data

  list.forEach(item => {
    d.push({
      title: item.title,
      desc: item.score+'分',
      pic_url: item.image,
      url: $(empty+'#immersiveTheme#').rule((id) => {
        require('hiker://page/one')
        secParse(id)
      }, item.ID),
    })
  })

  setResult(d)
}

const secParse = (id) => {
  let d = []
  const url = 'https://onelist.top/v1/api/video/id?id='+id
  const json = fetch(url, {headers:{},method:'POST'})
  const data = JSON.parse(json).data

  const list = data.url_content.split("\n")

  d.push({
    title: '主演：'+data.authors,
    desc: '简介：'+data.content,
    pic_url: data.image,
    url: 'https://onelist.top/detail?id='+id,
    col_type: 'movie_1_vertical_pic_blur',
  })

  d.push({
    title: '选集',
    url: "hiker://empty",
    col_type: 'text_1',
  })

  list.forEach((item, index) => {
    d.push({
      title: '第'+(index+1)+'集',
      url: item.split('$')[1],
      col_type: 'text_4',
    })
  })

  setResult(d)
}
```

要点（对照文档）：
- `$(url).rule(fn, arg)` 生成的字符串即 `url@rule=js:(…)(arg)`，二级页执行时用 `input` 取参数 — [S1 二级列表](https://docs.189.tyrantg.com/docs/hikerview/help_film_list_rules.html)「深层嵌套示例」
- 该文件是 **JS 模块**，`$.exports` 由宿主页面 `require` 引入后再调 `baseParse()`/`secParse()`；二级页里 `require('hiker://page/one')` 是把子页面当模块用（见 [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html)「$工具」）
- `#immersiveTheme#` 仅用于二级/子页面，不支持首页 — [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html)

### 4.4 真实完整规则对象（骨架 + 关键段）

来源：`12月小程序合集.hk合集.zip` → `2024-12-13-38个小程序.json` 中的「期刊杂志demo」（[S3](https://github.com/qiusunshine/hiker-rules)）。这是**一条含全部主要字段的真实规则**，`find_rule` 原文长 ~2000 字，此处保留结构与关键段：

```jsonc
{
  "title": "期刊杂志demo",
  "author": "Joker",
  "version": 6,
  "type": "read",                       // video/read/news/cartoon/live/all/other/tool
  "url": "hiker://empty##fypage",       // 借道传参 + 翻页占位
  "col_type": "movie_3",
  "group": "①推荐",
  "ua": "mobile",
  "class_name": "", "class_url": "",    // 分类（无分类则全空）
  "area_name": "",  "area_url": "",
  "year_name": "",  "year_url": "",
  "sort_name": "",  "sort_url": "",
  "find_rule": "js:\nlet d = [];\nlet now = getItem('now', '推荐期刊');\nif (MY_PAGE == 1) {\n  …顶部分类按钮 scroll_button…\n}\nsetResult(d);",
  "searchFind": "js:\nlet d = [];\neval(JSON.parse(fetch(\"hiker://page/getHeaders\")).rule);\nlet qk_list = JSON.parse(request(\"https://api.lifves.com/magazine/search?keyword=\" + MY_URL.split(\"##\")[1], {\n    headers: headers\n})).data_list;\n…",
  "search_url": "hiker://empty##**",     // 关键词占位符 **，值经 MY_URL.split('##')[1] 取出
  "detail_col_type": "movie_1",
  "detail_find_rule": "",               // 本例留空（38 条样本中仅 8 条非空）
  "sdetail_col_type": "movie_1",
  "sdetail_find_rule": "",              // 38 条样本中仅 7 条非空
  "last_chapter_rule": "",
  "preRule": "",                        // 本例空；38 条中 23 条有值
  "proxy": "",
  "icon": "http://qk.demo.lifves.com/favicon.ico",
  // 本记录共 28 个键；样本集里单条记录键数在 27~30 之间浮动
  "pages": "[{\"col_type\":\"movie_3\",\"name\":\"目录\",\"path\":\"catalogue\",\"rule\":\"js:…\"}, …共 5 个子页面…]"
}
```

`pages` 实际展开（5 个）：

| name | path | col_type | rule 长度 |
|---|---|---|---|
| 目录 | `catalogue` | movie_3 | 1795 |
| 获取请求头 | `getHeaders` | movie_3 | 741 |
| 往期期刊 | `history` | movie_3 | 2181 |
| 文章 | `text` | movie_3 | 2417 |
| 设置页 | `setting` | movie_3 | 2763 |

交叉验证：`find_rule` 里出现的 `hiker://page/catalogue#immersiveTheme#`、`hiker://page/setting`、`fetch("hiker://page/getHeaders")` 三个跳转目标，都能在 `pages` 的 `path` 里一一对上 —— 说明 `pages[].path` 就是 `hiker://page/<path>` 的标识，`pages[].rule` 就是该子页面的解析代码。

`find_rule` 的**关键段**（原文摘录，保留缩进）：

```js
js:
let d = [];
let now = getItem('now', '推荐期刊');
if (MY_PAGE == 1) {                       // 仅第一页 push 顶部分类
    let arr = ['推荐期刊', '热门期刊', '直播', '收藏'];
    for (let it of arr) {
        d.push({
            title: now == it ? '““””' + it.fontcolor('red') : it,   // text_1 红字高亮
            col_type: 'scroll_button',                              // 横向滚动分类
            url: $('#noLoading#').lazyRule((it) => {                // $().lazyRule 生成 @lazyRule
                setItem("now", it);
                refreshPage();
                return 'hiker://empty';
            }, it)
        })
    }
    d.push({ title: '规则设置', col_type: 'scroll_button', url: 'hiker://page/setting' });
}
// … 分支：直播 / 推荐期刊 / 热门期刊 / 收藏 …
for (let i in qk_list) {
    let it = qk_list[i];
    d.push({
        title: it.title,
        desc: it.qishu,
        img: it.img,
        col_type: 'movie_3',
        url: 'hiker://page/catalogue#immersiveTheme#',   // 跳子页面 + 沉浸
        extra: { href: 'https://api.lifves.com/magazine/book?mag_id=' + it.mag_id }  // 参数经 MY_PARAMS 传
    });
}
setResult(d);
```

对照文档的 5 个硬点：`MY_PAGE` 分页、`scroll_button` 聚合、`$().lazyRule` 与 `#noLoading#`、`extra` 传参 → 子页面 `MY_PARAMS`、`#immersiveTheme#` 层级限制 — 分别见 [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html)、[S1 组件样式](https://docs.189.tyrantg.com/docs/hikerview/help_col_type.html)、[S1 二级列表](https://docs.189.tyrantg.com/docs/hikerview/help_film_list_rules.html)。

### 4.5 多子页面：`pages` 字段结构（文档未收录，实测样本）

来源：同上 38 条样本中的「吾爱破解」，`pages` 为 **JSON 字符串**，解析后：

```jsonc
[
  {"col_type":"movie_3","name":"广告拦截","path":"ad","rule":"海阔视界规则分享…￥ad_url_rule￥/ad/&&.GIF&&/sh/to/"},
  {"col_type":"movie_3","name":"ysfx","path":"ysfx","rule":"js:\nvar d = [];\nlet rule = getParam(\"r\").split(\"##\")[0];\n…"},
  {"col_type":"movie_3","name":"u","path":"u","rule":"…"}
]
```

- 键集合固定为 `{col_type, name, path, rule}`；`path` 即 `hiker://page/<path>` 的标识（与 `hiker://page/index?rule=xxx` 的用法一致）
- 「青豆」样本有 3 个子页面，其中一个 `path:"setting-editor"`，`rule` 为一段带 JSDoc 的编辑器生成函数
- **该字段在 S1、S2 中均无任何说明** — 见 §5

### 4.6 模板类（子页面 HTML）

[S3 `模板/`](https://github.com/qiusunshine/hiker-rules/tree/master/模板) 给了 12 个样例：`图片分类.html`、`图片详情.html`、`图片选集.html`、`视频1.html`、`视频2.html`、`视频选集.html`、`资讯.html`、`阅读分类.html`、`阅读正文.html`、`阅读选集.html` + 素材图/视频。说明官方推荐的子页面组织方式就是「一套 HTML 模板 + 一套规则」。

---

## §5 与内置手册的差异 & 版本演进

### 5.1 方法论

S1 与 S2 同源（都是 `help_*.json` 渲染出来的），因此**逐节标题 diff** 是判断版本先后的最硬指标。下表由脚本对 10 个同名分节做集合比较得出（S1 = 在线 13 页；S2 = 内置导出件）。

### 5.2 术语演进：`首页频道` → `小程序`

| S1（在线） | S2（内置） |
|---|---|
| 首页频道链接 | **小程序首页链接** |
| 首页频道链接增强 | **小程序链接增强** |
| 首页频道解析规则 + 选择器语法说明 | **小程序解析规则** + 选择器语法说明 |
| 首页频道（`help_auto_import` 条目） | **小程序规则** |
| 图片解密 | 图片解密**/失败处理** |

结论：官方在 8.x 周期把「规则」整体改称「小程序」，并把「首页频道」这个词替换掉。在线文档停在旧称，内置手册是新称 → **内置手册更新**。

### 5.3 分节级差异（S1 缺失项 = 内置新增）

| 分节 | 在线 | 内置 | 仅内置（新增） |
|---|---|---|---|
| `help_js` | 72 | **87** | `返回结果数据`（含 `setPreResult`）、`回到首页`、`修改最新章节规则`、`弹出下拉选择框`、`使用X5过盾后拉HTML（fetchViaX5）`、`禁止/覆写Cookie`、`后台执行webRule的代码`、`刷新播放地址`、`切换倒序/顺序显示`、`提交规则到云仓库`、`打开第三方软件`、`生成二维码`、`跳转二维码扫描界面`、`分享文件夹`、`智能加载解析小说正文`、`判断链接地址是不是音视频` |
| `help_col_type` | 46 | **53** | `icon_1_left_pic`、`icon_3_round_fill`、`icon_3_fill`、`icon_5`、`icon_5_no_crop`、`card_pic_3_center`、**`video`** |
| `help_tag` | 19 | **24** | `#memoryPage#`、`#concat#`、`#fastPlayMode#`、`#threads=xxx#`、`#checkMetadata=false#` |
| `help_link` | 42 | **46** | `跳转本地文件管理界面`（`hiker://explore?path=`）、`跳转本地音视频媒体界面`（`hiker://localMedia`）、`跳转网页搜索`（`hiker://webSearch`）、`wasm.js`（`$.require('hiker://assets/wasm.js')`）。另有 2 处同名改名：`pics://url`→`pics://https://a.com/1.jpg&&…`、`自动提取视频`→`自动提取视频（视频提取）`；净增 6−2=4 |
| `help_api` | **4** | **11** | `Safe外部API 8.83-safe5`、`小程序订阅`、`小程序包`、`小程序合集包`、`小程序处理外部唤起的JS文件`、`小程序提供弹幕搜索功能`、`支持Python代码运行` |
| `help_web_bridge` | 31 | **32** | `判断链接地址是不是音视频` |
| `help_skill` | 7 | **8** | `Web小程序规则编辑器桌面版`（123pan 链接 + zerOne123） |
| `help_rules` | 35 | 35 | 数量相同，仅 4 处术语替换 + `图片解密/失败处理` 扩写 |
| `help_film_list_rules` | 7 | 7 | **完全一致**（无差异） |

反向（在线有、内置无）：仅 `help_js` 的 `二级列表动态设置最新章节规则`（内置改名为 `修改最新章节规则`）、`$` 工具三个分节（`静态属性`/`静态方法`/`方法`）整体缺失。

### 5.4 在线独占：`$` 工具文档

`https://docs.189.tyrantg.com/docs/$/static_property.html`、`static_method.html`、`method.html` 是**在线独有**的 `$` 工具手册（`$.toString`/`$.stringify`/`$.require`/`$.type`/`$.dateFormat`/`$.log`/`$.hiker`/`$.exports`）。内置手册只在 `help_js.json` 的「$工具（LoyDglk大佬提供）」一节点到语雀外链，正文没搬进来。
→ 说明两份文档**不是简单的「内置旧、在线新」**，而是各自有独占内容。

### 5.5 版本定位

| 证据 | 值 | 来源 |
|---|---|---|
| 内置手册标题 | `Safe外部API 8.83-safe5` | S2 `help_api.json` |
| 官方版本清单 | `hiker v8.82, c5590` | [S3 versions.json](https://github.com/qiusunshine/hiker-rules/blob/master/versions.json) |
| 版本获取 API | `getAppVersion()` 返回整型「如 1800」 | [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html) |
| 应用模型 | `model/MovieRule.java` 仍是 `BaseUrl/SearchUrl/SearchFind/ChapterUrl/ChapterFind/MovieUrl/MovieFind` 的旧模型 | [S8](https://github.com/qiusunshine/hikerView) |

结论（部分为推断，已标注）：内置手册里出现 `8.83-safe5` 字样，**该串挂在「Safe 外部 API」小标题上，严格说是该外部 API 的版本标识，而非已证实的应用 `versionName`**；但结合「Safe 分支 = 8.83」这一命名惯例，可合理推断这份内置手册来自 **8.83+** 的 Safe 分支，比 versions.json 记录的 8.82 更新。S8 里那份 `MovieRule` 是更早世代的模型（`BaseUrl/SearchFind/ChapterFind/MovieFind`，与现行 `find_rule` 体系完全不同），不能用来解释现行规则对象。**内置手册的确切 APK 版本号：未获取到**（需要 `getAppVersion()` 实机返回值才能确认）。

### 5.6 8.x 关键能力演进（有据可查的几条）

| 能力 | 证据 |
|---|---|
| 样式矩阵扩张到 53 种（`icon_5*`、`card_pic_3_center`） | §5.3 diff |
| **`video` 组件**（X5 内核播放器组件，与 `x5_webview_single` 互斥） | S2 `help_col_type.json` |
| **`fetchViaX5`**（走 TBS/X5 内核过 Cloudflare 盾，`still_cf`/`timeout`/`empty_html` 分类错误） | S2 `help_js.json` |
| **`executeWebRule` / `loadReadContentPage`**（webRule 后台化、Readability 正文提） | S2 `help_js.json` |
| **`setPreResult` 首屏优先** | S2「返回结果数据」 |
| **极速播放 / 分段拼接 / 线程数**（`#fastPlayMode#`、`#concat#`、`#threads=`） | S2 `help_tag.json` |
| **Safe 分支外部 API**（监听 52020，`/getAllRuleTitles`、`/getRuleContent`、`/saveRule`、`/ruleEdit`） | S2 `help_api.json`「Safe外部API 8.83-safe5」 |
| **Python 运行**（Chaquopy + `initChaquopy(path)`） | S2 `help_api.json` |
| **小程序包规范**（`rule.json` + `libs.zip` + `data.zip` + `data2.zip` + `require.json`） | S2「小程序包」 |
| **`.hkpkg` / `.hkshell`** | S2「小程序合集包」 |
| `$` 工具独立成册（`$`/`$$$` 双环境） | S1 `$` 三页 + S1 网页接口 |
| **`pages` 字段 / `titleColor` / `firstHeader` / `interceptor`** | 仅见于真实规则对象，两份文档都没有 |

### 5.7 明确的一致性结论

- **一致的**：选择器语法（`&&`/`--`/`,n`/`||`/`js:`/`Text`）、`@lazyRule` 不可嵌套、`fypage` 不可放末尾、`col_type` 主体 46 种、`hiker://` 路由主体、`help_film_list_rules` 全文一致。
- **不一致/需以内置为准的**：术语（频道→小程序）、`help_api` 覆盖面、`help_js` 多出 16 节、`col_type` 多 7 种、`help_tag` 多 5 个标识。
- **两份都没有的**：`pages`、`titleColor`、`firstHeader`、`interceptor` 字段语义；`$().method` 页正文；`.hk小程序.zip` 里 `rule.json` 的字段级 schema。

---

## §6 常见坑与最佳实践

> 每条都标了出处；「实测」表示我解包/比对真实规则时观察到的。

### 6.1 文档明确写出的坑

1. **页数规则不能放末尾**。`fypage` 在链接最末尾会失效，要补无效串：`https://movie.dban.com/1` → `https://movie.dban.com/1?_t=0`。原文自嘲「已经忘了会不会有影响」— [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)
2. **`@lazyRule` 不能嵌套**，只能用在最后一级解析规则 — 同上
3. **`@lazyRule` 里的 `&&` 要写成中文 `＆＆＆＆`** — 同上
4. **`@js=` 必须放链接最后**，即在 `@Referer=`/`@Cookie=`/`@headers=` 之后 — 同上「图片解密」
5. **旧 header 写法顺序**：`@Cookie` 必须在 `@Referer`、`@User-Agent` 之后；混用 `@headers=` 时它还须更靠后 — 同上
6. **`setResult` 不支持多次调用**；要「先给首屏再追加」必须 `setPreResult` + `setResult` 成对且顺序固定 — S2 `help_js.json`
7. **`back()` 只能二级页用**，一级页面已屏蔽 — [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html)
8. **`isPageReversed()` 只能在解析规则里用，不能在 `lazyRule` 里直接用** — S2
9. **`x5_webview_single` 一个页面只能有一行**（样式名里的 `single` 就是提醒）— [S1 组件样式](https://docs.189.tyrantg.com/docs/hikerview/help_col_type.html)
10. **`input` 与 `flex_button`/`scroll_button` 不要同页混用**：刷新 flex/scroll 会全局刷新导致 input 失焦、数据错乱；有 input 时也别批量删除不连续元素 — [S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html)
11. **回调类 JS 不能引用外部变量**：`confirm`、`addListener`、`batchExecute` 的 `func`、`evalPrivateJS`、远程 `require` 模块，都要靠传参（`$.toString(fn, obj)`）— S1 JS指南 + S2
12. **`$.require` 是闭包**，`$.exports` 里的函数用不到外部变量，需传参或 `$.hiker.x`（后者「不建议也不应这样用」）— [S1 静态方法](https://docs.189.tyrantg.com/docs/$/static_method.html)
13. **`fetch` 不能拿来纠正非 UTF-8 乱码**：它已按 UTF-8 解过一遍 — S1 JS指南
14. **远程 `require` 不会自动更新**，要给链接加 `?v=1` 之类的版本参数 — 同上
15. **`registerDNS` 需用户授权**，第一次调用会弹授权框；`loadJavaClass` 也是「高危险方法，需征得用户授权」— 同上
16. **`cacheM3u8` 的 `options` 参数不能省**（自定义文件名时第二参必须传 `{}`）— 同上
17. **选集的 `extra.id` 必须全局唯一**，只在本规则唯一会串进度 — [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)「视频播放进度记忆」；`updateItem` 的 id 同理（S1 JS指南）
18. **`pages`/子页面标题继承**：默认「当前页标题 + 按钮 title」；不想要就用 `extra:{inheritTitle:false}` 或 `extra:{pageTitle:'xxx'}` — S1 JS指南
19. **`#immersiveTheme#` 只支持二级和子页面，不支持首页** — S1 JS指南
20. **网页里 `$` 被页面占用**，工具对象要写 `$$$`（`$$$.toString`），且 `javascript:` 模式要先 `eval(fy_bridge_app.getInternalJs())` 才能用 `request` — [S1 网页接口](https://docs.189.tyrantg.com/docs/hikerview/help_web_bridge.html)；实测 38 条真实规则中 `$$$` 全部出现在注入 webview 的 `extra.js` 里
21. **`x5_webview_single` 和 `video` 组件不能共存**（都基于 X5）；`video` 只吃直链，不能是 `video://` — S2
22. **`#threads=` 只能跟 `#fastPlayMode#` 连用**，取值 3–32 — S2
23. **`#autoCache#` 只缓存第一页**，且「请勿用于正文页面」；缓存 key = 链接+标题的 md5，所以要保证唯一 — S2
24. **`#fastPlayMode#` 会被用户黑名单/下载器繁忙状态吞掉** — S2
25. **`setLastChapterRule` 的 js 写法不能给选集列表传参**，只能在 `$.toString` 里重新获取，否则「收藏永远无法获取最新章节」— S1 JS指南
26. **官方示例本身有错字，别照抄**：在线文档「常用规则」页「增强：获取文字或者属性后面可以用 js 再处理」一段把 `split` 拼成了 `spilt`，且整行被 URL 编码破坏成 `%5B0%5D` 形态 → 该行不可直接复用（抓取原文即如此）。

### 6.2 打包 / 分享 / 订阅的坑

27. **口令必须带「海阔视界」等文字**，「口令不只是链接」— [S5 新手指南](https://haikuoshijie.cn/archives/hai-kuo-shi-jie-xin-shou-zhi-nan)
28. **`rule://` 后接的是完整口令的 base64**，不是裸规则 JSON（「海阔视界这几个字也要有」）— [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html)；[S4](https://github.com/TyrantG/hikerViewRules/blob/master/tyrantgenesis.js) 里实现为 `base64Encode(rule_password + JSON.stringify(rule))`
29. **订阅地址必须直接返回规则数组**，不能返回 HTML 页面 — S2 `help_api.json`
30. **`data2.zip` 不进备份/WebDav**，适合放 Drpy 源这类「可分享、不必备份」的数据 — S2
31. **`libs.zip` 只收 `require`/`requireCache` 产生的依赖**，普通 `hiker://files/` 下文件要放 `data.zip` — S2
32. **`.hkshell` 每行只支持 `COPY`**；用 `js:` 形式时 `MY_DIR` 只在点击执行时注入，子页面里没有，得手动传 — S2

### 6.3 实测发现的坑（文档未写）

33. **同一个 `.hiker` 里可以塞 100+ 条规则**：`云简搜索引擎规则「114」条.hiker` 就是 1 条口令 → base64 → 114 条 JSON。做大合集时注意口令体积（160 KB 文本）。
34. **合集包里可以再套合集包**：`12月小程序合集.hk合集.zip` → `DrpyHiker和297个测试源.hk合集.zip` → `DrpyHiker.hk小程序.hkzip`，三层。写解包工具要递归。
35. **`pages` 是字符串不是数组**：`JSON.parse(rule.pages)` 才能用；空值是 `""` 而不是 `[]`。
36. **`type` 会影响播放/阅读行为（推断，文档未逐条说明）**：`read` 配 `#readTheme#`/`#autoPage#` 走阅读器、`live` 走直播、`video` 走播放器；样本里 `type` 与 `col_type`、`detail_col_type` 的搭配是一套的，改类型要连带检查样式。
37. **`ua` 三档**（`mobile`/`pc`/`auto`）比文档描述的「电脑端 UA 用 fetchPC」更粗粒度，是规则级开关。

### 6.4 最佳实践（官方示例里反复出现的模式）

| 模式 | 写法 | 出处 |
|---|---|---|
| 借道传参不请求 | `url: 'hiker://empty##<真实地址>'`，JS 里 `MY_URL.split('##')[1]` | [S3](https://github.com/qiusunshine/hiker-rules) 多条样本 |
| 首页只渲染顶栏一次 | `if (MY_PAGE == 1) { …push 分类… }` | §4.4 |
| 顶部分类用 `scroll_button`/`flex_button` 连续 push | 自动聚合成一行 | [S1 组件样式](https://docs.189.tyrantg.com/docs/hikerview/help_col_type.html) |
| 切换分类不整页刷新提示 | `$('#noLoading#').lazyRule(...)` + `refreshPage()` + `return 'hiker://empty'` | §4.4、[S1 JS指南](https://docs.189.tyrantg.com/docs/hikerview/help_js.html) |
| 高亮当前项 | `'““””' + name.fontcolor('red')`（`text_1` 混排） | §4.4 |
| 复杂二级用 `$(url).rule(fn, arg)` 而不是手拼字符串 | 避免 `@rule=js:` 里的引号地狱 | [S1 二级列表](https://docs.189.tyrantg.com/docs/hikerview/help_film_list_rules.html)「秘籍」 |
| 长规则模块化 | `$.exports` + `require('hiker://page/x')`，子页面当模块 | §4.3 |
| 图片/视频防盗链 | `@headers={...}` 或 `extra:{referer}` / `extra:{ua}` | [S1 常用规则](https://docs.189.tyrantg.com/docs/hikerview/help_rules.html) |
| 调试期关 loading | 链接加 `#noLoading#` | 同上 |
| 大列表提速 | `batchFetch`(≤16 并发) / `batchExecute`(16 线程，单任务 ≤30s) | S1 JS指南 |

---

## 附录 A · 抓取产物与可复现命令

本轮抓取的 13 个页面转 Markdown 后落在 `/tmp/d189/*.md`（临时目录，非交付物）。复现：

```bash
curl -sS https://docs.189.tyrantg.com/ -o index.html
grep -oE 'href="/docs/[^"]*"' index.html          # 拿到侧边栏路由
# 逐页抓取后 html2text 转换，选择器用 .vp-doc
```

示例规则下载：

```bash
curl -sSL -o mini-program.json \
  https://raw.githubusercontent.com/qiusunshine/hiker-rules/master/rules/xiujue/mini-program.json
curl -sSL -o hk.zip \
  "https://raw.githubusercontent.com/qiusunshine/hiker-rules/master/rules/12%E6%9C%88%E5%B0%8F%E7%A8%8B%E5%BA%8F%E5%90%88%E9%9B%86.hk%E5%90%88%E9%9B%86.zip"
unzip -l hk.zip
```

## 附录 B · 仍未获取到的内容

- zerOne123 的 Web 规则编辑器（123pan）：**未获取到**（超时），只能用内置手册的一段描述
- `$().method` 页正文（`$().rule`/`lazyRule`/`b64`/`x5Rule`/`input`/`confirm`/`select`/`x5Lazy`/`webLazy`/`x5LazyRule` 全部只有标题）：**未获取到**
- `rule.json` 的字段级 schema（官方没发布 JSON Schema）：**未获取到**；本报告 §3.1 的 32 字段来自真实样本并集
- `interceptor`、`firstHeader`、`titleColor` 字段语义：**未获取到**
- 官方更新日志 / 版本变更表：**未获取到**（versions.json 只有当前版本号）
- 知乎、CSDN 上的中文教程原文：**未获取到**（403 / 521）
