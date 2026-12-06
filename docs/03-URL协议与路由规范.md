# URL 协议与路由规范

> 海阔把**所有控制流编码进 URL**。本文给出完整的语法、全部 scheme、修饰符、以及**必须严格遵守的分发顺序**。
> 这是复刻时最容易「能跑但不对」的部分：顺序错了，大部分真实规则会静默失效。

---

## 1. URL 通用语法

```
URL := <base> [<fragment-tags>] [<query>] [<modifiers>] [<transport>]
```

从后往前看更清楚（真实解析顺序是「先剥离后段，再处理前段」）：

| 段 | 分隔符 | 出现位置 | 示例 |
|---|---|---|---|
| **transport** | `;` | base 与 query 之后 | `;get;GBK;{UA@xxx&&Cookie@yyy}` |
| **modifiers** | `@` | query 之后 | `@rule=js:...` `@lazyRule=js:...` `@headers={...}` |
| **query** | `?` | tags 之后 | `?id=123&type=mp4` |
| **tags** | `#` | base 之后 | `#noHistory##immersiveTheme#` |
| **base** | — | 最前 | `https://a.com/list/fypage.html` |

### 1.1 解析顺序（必须遵守）

```
1. 若 URL 是 base64:// → 先 Base64 解码得到真实 URL（一次）
2. 剥离 `;` 段：split(";")
     [0] = 主体（base + tags + query + modifiers）
     [1] = 方法（get/post/*）
     [2] = 编码（GBK/UTF-8/*）
     [3] = headers（{...}，可能被 ; 污染所以用中文 ；； 转义）
3. 主体中剥离 `@rule=` / `@lazyRule=`（各取第一次出现）
4. 剩余部分剥离 `#...#` 白名单标记（clearTag）
5. 剩余部分按第一个 `?` 切分 base / query
```

> **注意**：`clearTag` 在 `?` 之前执行，所以 `hiker://page/x#noLoading#?id=1` 能正确得到 path=`x`、query=`id=1`。

### 1.2 冲突字符转义（强制）

URL 里同时需要 `?` `&` `;` `,` 时，**用中文标点双写**表示字面量：

| 字面量 | 转义写法 | 解码函数 |
|---|---|---|
| `?` | `？？` | `StringUtil.decodeConflictStr` |
| `&` | `＆＆` | 同上 |
| `;` | `；；` | 同上 |
| `,` | `，，` | 同上 |

**证据**：`StringUtil.java:336`
```java
return str.replace("？？","?").replace("＆＆","&").replace("；；",";").replace("，，",",");
```

> 这条规则**双向生效**：宿主写入时转义（`HttpParser.getHeadersStr`），读取时解码（`getParamsByUrl`、`getParam`）。
> 只有 `@lazyRule` 里的 `&&` 要求写成 **`＆＆＆＆`（四个）**，因为要经过两层解码。

---

## 2. Scheme 全集与语义

### 2.1 内部路由（`hiker://`）

| URL | 行为 | 实现 |
|---|---|---|
| `hiker://empty` | **立即返回**，不导航。纯 JS 页面的容器 | `RouteBlocker.isRoute` 首行 `str.startsWith("hiker://empty") → false` |
| `hiker://empty##<真实地址>` | 同 empty，`##` 后是「借道传参」，脚本用 `MY_URL.split('##')[1]` 取 | `HttpParser.getFirstPageUrl` |
| `hiker://page/<path>[?q]` | 子页面 | `PageParser` |
| `hiker://home` | 打开小程序管理页 | `RouteBlocker` |
| `hiker://home@<title>` | 切到指定小程序首页 | `OnHomePageChangedEvent` |
| `hiker://home@A\|\|B\|\|http://c` | 依次尝试，第一个存在的生效 | `RouteBlocker.java:133-151` |
| `hiker://search?s=&group=&rule=` | 全局搜索 | `SearchActivity` |
| `hiker://history?rule=` | 历史 | `HistoryListActivity` |
| `hiker://collection?group=` | 收藏 | `CollectionListActivity` |
| `hiker://bookmark` / `hiker://bookmarkGroup@x` | 书签 | `BookmarkActivity` |
| `hiker://download` | 下载记录 | `DownloadRecordsActivity` |
| `hiker://js` | 网页插件列表 | `JSListActivity` |
| `hiker://tools` | 工具面板 | `MoreSettingOfficer.showToolsView` |
| `hiker://explore?path=` | 本地文件浏览 | `FileBrowserActivity` |
| `hiker://localMedia` | 本地音视频 | `MediaFileListsActivity` |
| `hiker://webSearch` | 网页搜索 | `WebUtil.goWebHomeAndSearch` |
| `hiker://debug[?url=]` | 开发助手 | `DevAssistantActivity` |
| `hiker://webRule` | 开启 Web 编辑（起 52020 服务） | `RemoteServerManager` |
| `hiker://webdav` | WebDav 备份 | `WebDavBackupUtil` |
| `hiker://rulesGroup@x` / `hiker://rule@<title>` | 规则分组 / 直开规则 | `RouteBlocker` |
| `hiker://searchSetting` | **已下线**（toast） | — |
| `hiker://files/...` | 文件区 | `UriUtils` |
| `hiker://assets/...` | APK 资源（白名单 6 项，见下表 `hiker-assets`） | `HikerRuleUtil.getAssetsFileByHiker` |
| `hiker://images/<名>` | 内置图标（`ImageUrlMapEnum`） | `RouteBlocker` 首行判定 |
| `hiker://jsfile/<名>` | 插件 JS | `JSEngine.getJsDir` |

> **关键细节**：`RouteBlocker.isRoute` 的**第一行**就 `return false` 的条件是：
> ```java
> str.startsWith("hiker://empty") || !str.startsWith("hiker://") || PageParser.isPageUrl(str) || ImageUrlMapEnum.getIdByUrl(str) > 0
> ```
> 意思是：`empty`、非 hiker、`hiker://page/`、内置图标 —— 这四类**不归 RouteBlocker 管**，必须先由其他处理器接走。复刻时若把 `hiker://page/` 交给通用路由，会造成递归。

**同一批 `hiker://` 地址被 `fetch` / `request` / `post` 取数时的行为**（不发网络请求，走 `JSEngine.fetchByHiker`，L1940–1988。`HttpHelper.fetch0` 的主体未反编译，「`hiker://` 前缀才走这条分支」是由此推断的；逐条语义见 [`11`](./11-API语义详解.md#api-fetch)）：

| 地址 | 得到什么 | 实现 |
|---|---|---|
| <a id="hiker-files"></a>`hiker://files/…`、`file://…` | 文件文本；文件不存在是 `''`。`toHex` 给十六进制；`inputStream` 给文件流 | `getFilePath` 映射后读文件 |
| <a id="hiker-page"></a>`hiker://page/…` | 子页面规则求值结果的 JSON 串；`options` 须是规则对象或规则数组（取第 0 个）；解析异常是 `''` | `PageParser.parsePageRule` |
| <a id="hiker-assets"></a>`hiker://assets/<名>` | APK `assets/<名>` 的文本，但**只放行白名单 6 项**：`home.js`、`beautify.js`、`crypto-java.js`、`wasm.js`、`translate/` 前缀、`localmanager.txt`；其余一律 `''`（官方指令已核对，[`12`](./12-宿主子系统官方核对.md) §0） | `HikerRuleUtil.getAssetsFileByHiker` |
| <a id="hiker-home-title"></a>`hiker://home@<标题>` | 该标题规则的 JSON（分享过滤器）。规则不存在且不是隐私规则 → 字符串 `"null"`；是隐私规则 → 只含 `title` 的空规则 | `HikerRuleUtil.getRulesByHiker` |
| <a id="hiker-home"></a>`hiker://home` | 全部规则的 JSON 数组（排序 + 分享过滤器）；隐私模式未解锁时不含隐私规则 | 同上 |
| <a id="hiker-bookmark"></a>`hiker://bookmark` | 全部书签的 JSON 数组；隐私模式未解锁时不含 `privacy://` 开头的 | 同上 |
| <a id="hiker-download"></a>`hiker://download` | 全部下载记录的 JSON 数组 | 同上 |
| <a id="hiker-collection"></a>`hiker://collection` | 浏览收藏的 JSON 数组（排序） | 同上 |
| <a id="hiker-history"></a>`hiker://history` | 浏览历史的 JSON 数组（排序） | 同上 |
| 其它 `hiker://…`（如 `hiker://empty`、`hiker://search?s=`） | `''` | 同上 |

> 与上面「点击路由」是两回事：点 `hiker://home` 打开管理页，`fetch('hiker://home')` 拿到的是规则库 JSON。复刻时两边都要有。
> 书签 / 下载记录 / 收藏 / 历史四张表的记录字段（发布版会序列化的键）在 `data/records.json`；规则对象的字段见 [`02`](./02-数据契约.md) §1。

### 2.2 能力调用（弹窗/文件/分享）

| Scheme | 语法 | 行为 |
|---|---|---|
| `toast://<文本>` | 直接文本 | 底部 Toast |
| `input://<初始值>////<提示>.js:<JS>` | 旧式 | 输入框，确定后执行 `<JS>`，`input` = 输入值 |
| `input://{json}` | `InputExtra` | 新式，支持 `defaultValue`/`onChange`/`type`/`height` |
| `confirm://<提示>.js:<JS>` | | 确认框 |
| `select://<opt1>&&<opt2>.js:<JS>` | 旧式 | 选择框，`MY_INDEX` = 选中索引 |
| `select://{json}` | `SelectExtra` | 新式，支持 `options`/`options2`/`col`/`bottom`/`selectedIndex`/`attachView` |
| `copy://<文本>[.js:<JS>]` | | 复制到剪贴板 |
| `download://<url>` | | 下载对话框 |
| `share://<path>` | | 系统分享文件 |
| `fileSelect://<js>` | | 系统文件选择器；选完把路径交给 JS |
| `openFile://<path>` | | 用外部应用打开 |
| `editFile://<path>[@js=...]` | | 内置文本编辑器 |
| `code://<口令>` | | 解析并导入规则口令 |
| `rule://<base64>` | | Base64(完整口令) → 导入 |
| `$().rule()` 生成 | `<url>@rule=js:<fn>(args)` | 点击时二次解析 |
| `$().lazyRule()` 生成 | `<url>@lazyRule=.js:<fn>(args)` | 同上，允许返回新 URL |

**`input://` 的 `{{clipboard}}`**：初始值为该标记时，自动读剪贴板（延迟 200ms）。

### 2.3 渲染/媒体

| Scheme | 行为 |
|---|---|
| `video://<url>` | 交给播放器（不弹二级页） |
| `x5://<url>` | 用「单页 X5 组件」打开（内部创建一个临时 Rule，`col_type=x5_webview_single`） |
| `x5WebView://<url>` | 刷新当前页内嵌 X5 组件的地址 |
| `x5Play://<url>` | 剥掉前缀后当普通 URL |
| `webview://<url>` | 系统 WebView 打开 |
| `javascript:<code>` | 在 WebView 中执行 |
| `pics://<url1>&&<url2>` | 看图 |
| <a id="scheme-download"></a>`download://<地址>` | 点击条目时剥掉前缀（忽略大小写、不解码），进「添加文件下载」对话框；见 §10.1 |
| `magnet:` / `thunder:` / `ftp:` / `ed2k:` | 交给迅雷/下载器 |
| `intent:<...>` | Android Intent（平台相关） |

> **`x5` 只是历史命名**：海阔早年内置腾讯 X5 浏览器内核，这些协议名沿用了下来。官方 8.83 同时带 X5 的 SDK 包装类和系统 WebView 两套实现（[`01`](./01-架构与运行时.md) 的跨平台映射表），上表的行为与用哪套内核无关。复刻时用宿主自己的 WebView 引擎实现即可。

### 2.4 特殊：`base64://`

`base64://<base64>` → 解码后得到真实 URL，**然后重新走一遍分发**。

**证据**：`clickItem` 在 `RouteBlocker` 之后立刻处理：
```java
String str3 = str.startsWith("base64://") ? new String(Base64.decode(..., 2)) : str;
if (PageParser.isPageUrl(str3)) { toNextPage(i, str3); return; }
```

> 解码只做**一次**，不递归。
> **注意**：解码后是「从中断点继续」（`isPageUrl` → `fileSelect` → `dealUrlSimply`…），
> 步骤 0-2（空判/debug/RouteBlocker 首查）**不重跑**。
> RouteBlocker 仍可达只因 `dealUrlSimply` 内部 6.14 有一道。

---

## 3. `#...#` 标记白名单（25 个）

`UrlDetector.clearTag` 的**精确名单**（24 个字符串 + 1 个正则）：

```
#ignoreVideo=true#      #isVideo=true#        #ignoreImg=true#
#immersiveTheme#        #noRecordHistory#     #noHistory#
#noLoading#             #isMusic=true#        #ignoreMusic=true#
#autoPage#              #autoReader#          #pre#
#noPre#                 #fullTheme#           #readTheme#
#gameTheme#             #noRefresh#           #background#
#autoCache#             #cacheOnly#           #originalSize#
#memoryPage#            #fastPlayMode#        #checkMetadata=false#
#threads=数字1到2位#
```

### 3.1 语义

| 标记 | 作用 | 作用域 |
|---|---|---|
| `#noLoading#` | 不显示加载动画 | 页面 |
| `#noRefresh#` | 打开后不自动刷新 | 页面 |
| `#noHistory#` | 不记录历史 | 页面 |
| `#noRecordHistory#` | 同上（不同实现路径） | 页面 |
| `#noPre#` | 不执行 `preRule` | 页面 |
| `#pre#` | 强制执行 `preRule`（即使已有缓存） | 页面 |
| `#autoPage#` | 自动翻页（进入时重置 `tempParentData`） | 二级/子页面 |
| `#autoReader#` | 正文续读：由规则的 `nextPageUrl`（`refreshReadData` 设置）驱动，滚到底自动追加下一段（详见 `01` §5.2.1） | 阅读 |
| `#readTheme#` | 阅读器主题 | 阅读 |
| `#immersiveTheme#` | 沉浸式（**仅二级/子页面支持，首页无效**） | 页面 |
| `#fullTheme#` / `#gameTheme#` | 全屏 / 游戏主题 | 页面 |
| `#background#` | 后台播放保活 | 媒体 |
| `#autoCache#` | 缓存第一页（key = md5(链接+标题)） | 页面 |
| `#cacheOnly#` | 只读缓存，不请求 | 页面 |
| `#memoryPage#` | 记忆页码 | 首页 |
| `#originalSize#` | 图片原始尺寸 | 图片 |
| `#ignoreImg=true#` | 不加载图片 | 页面 |
| `#ignoreVideo=true#` | 不识别为视频 | 媒体判定 |
| `#ignoreMusic=true#` | 不识别为音乐 | 媒体判定 |
| `#isVideo=true#` | 强制识别为视频 | 媒体判定 |
| `#isMusic=true#` | 强制识别为音乐 | 媒体判定 |
| `#fastPlayMode#` | 极速播放 | 播放 |
| `#threads=N#` | 并发线程数（3-32，**只能配 `#fastPlayMode#`**） | 播放 |
| `#checkMetadata=false#` | 跳过音频元数据 | 播放 |

> **不在白名单的 `#` 段不会被剥离**。例如 `#foo#` 会原样保留在 path 里，导致页面匹配失败。
> 这意味着：复刻实现**不能**用「去掉所有 # 段」的简单做法。

### 3.2 标记位置

标记可出现在：
- `url` 字段末尾：`"url": "https://a.com/fypage.html#noLoading#"`
- 子页面跳转：`"url": "hiker://page/x#immersiveTheme#?id=1"`
- Item 的 `url`

---

## 4. `@` 修饰符

### 4.1 `@rule=` — 二级解析（静态）

```
<itemUrl>@rule=<ruleString>==><urlRulePart>
```

- `<ruleString>` 是完整的解析规则（选择器或 `js:`）
- `==>` 后是「URL 规则部分」，可选
- 若 `<ruleString>` 用 `;` 切出 6 段且不以 `js:` 开头 → 第 6 段是 **col_type**

**证据**：`clickItem`
```java
String[] strArrSplit4 = strArrayToString2.split(";");
String col_type = this.articleListRule.getCol_type();
if (strArrSplit4.length == 6 && !strArrayToString.startsWith("js:")) {
    col_type = strArrSplit4[5];
    strArrayToString2 = arrayToString(strArrSplit4, 0, 5, ";");
}
```

### 4.2 `@lazyRule=` — 点击时解析（动态）

```
<itemUrl>@lazyRule=<js>
```

- 点击时才执行 `<js>`
- `input` 变量 = 去掉 `@lazyRule=` 后的原 URL
- 返回值：
  - `"hiker://empty"` → 仅副作用，不跳转
  - 其它字符串 → 当作新 URL 继续分发
- **不能嵌套**（只能出现在最后一级）

**证据**：`dealLazyRule` → `JSEngine.evalLazyRule(obj, code, url)`。

### 4.3 判定顺序（不可颠倒）

```java
String[] a = url.split("@rule=");       // ① 先切 @rule
String[] b = a[0].split("@lazyRule=");  // ② 再切 @lazyRule
```

因为 `$().lazyRule()` 生成的是 `url@lazyRule=.js:...`，而 `@rule=` 是它的子串？——**不是子串**，但真实规则里存在 `url@lazyRule=...@rule=...` 的串联写法。先切 `@rule=` 能保证 `@lazyRule` 的 payload 里即使出现 `@rule=` 文本也被正确归属到 `@rule` 段。

> **复刻要求**：严格按此顺序，不要自己优化成「正则一次性提取」。

### 4.4 `@headers={...}` / `@Referer=` / `@User-Agent=` / `@Cookie=`

资源请求头（图片/视频）。**`@Cookie` 必须放最后**；混用 `@headers=` 时还要更靠后。

推荐统一用 `@headers={"User-Agent":"x","Referer":"y","Cookie":"z"}`。

### 4.5 `@import=js:<JS>`

口令钩子：`input` = 前一行内容。用于「云口令」动态生成规则。

### 4.6 `@js=`（图片解密）

```
<url>@headers={...}@js:<JS>
```
必须放**最末尾**（在 `@Referer=`/`@Cookie=`/`@headers=` 之后）。

---

## 5. 点击分发完整顺序（复刻必读）

> 步骤编号 0–13：**0 是前置判空，1–13 共 13 步**。全集说的「13 步分发」指的就是它们。

以下顺序取自 `ArticleListFragment.clickItem` + `DetailUIHelper.dealUrlSimply` 的实际控制流。**必须逐条实现，顺序不可调换**。

```
clickItem(url)
 │
 ├─0. url 为空 → toast「链接为空，规则有误！」→ 结束
 │
 ├─1. url.startsWith("hiker://debug") → 打开 DevAssistant → 结束
 │
 ├─2. RouteBlocker.isRoute(url)
 │     内部先排除：hiker://empty / 非 hiker / hiker://page/ / 内置图标
 │     命中内部路由（home/search/history/tools/...）→ 结束
 │
 ├─3. url.startsWith("base64://") → Base64 解码（一次）得到 url
 │
 ├─4. PageParser.isPageUrl(url) → 子页面跳转 → 结束
 │
 ├─5. url.startsWith("fileSelect://") → 文件选择器 → 结束
 │
 ├─6. DetailUIHelper.dealUrlSimply(url)         ← 大分发器
 │     ├─6.1  code://            → 导入口令
 │     ├─6.2  toast://           → Toast
 │     ├─6.3  web://             → 系统浏览器
 │     ├─6.4  share://           → 分享文件
 │     ├─6.5  "hiker://empty"    → 空操作
 │     ├─6.6  x5WebView://       → 刷新内嵌 X5
 │     ├─6.7  input://           → 输入框（支持 {json} 与 旧式 ////）
 │     ├─6.8  confirm://         → 确认框
 │     ├─6.9  select://          → 选择框
 │     ├─6.10 copy://            → 复制
 │     ├─6.11 editFile://        → 编辑器
 │     ├─6.12 openFile://        → 外部打开
 │     ├─6.13 rule:// 或 以「海阔视界」开头 → 导入
 │     ├─6.14 RouteBlocker 再判  → 内部路由
 │     ├─6.15 含 @lazyRule= 或 @rule= → return false（交给上层）
 │     ├─6.16 magnet/thunder/.torrent/ftp/ed2k → 下载器
 │     └─6.17 无法处理的 scheme → 系统 Intent
 │
 ├─7. 若 url 含 "@rule=" 或 "@lazyRule=" 继续（从上一步返回 false 进来）
 │
 ├─8. download:// → 下载对话框 → 结束
 │
 ├─9. 切分：a = url.split("@rule="), b = a[0].split("@lazyRule=")
 │
 ├─10. b.length > 1 → dealLazyRule（执行 JS，可能返回新 URL 递归第 2 步）
 │
 ├─11. a.length > 1 → dealRule（用 @rule 段解析，进二级页）
 │        └─ 6 段选择器时取第 6 段作 col_type
 │
 ├─12. 有 detail_find_rule 且 !url.startsWith("video://")
 │        → dealRule(rule.detail_find_rule, rule.detail_col_type) → 进二级页
 │
 └─13. 否则 dealWithUrl(url)
         ├─ #noHistory# 剥离 → memoryPos=false
         ├─ PageParser.isPageUrl → 子页面
         ├─ dealUrlSimply → 同上
         ├─ javascript: → WebView
         ├─ func://background → 后台
         ├─ x5:// → 临时 Rule + X5 组件
         ├─ 媒体类型判定（UrlDetector.getMediaType）
         │    VIDEO  → 播放器
         │    MUSIC  → 音乐播放器
         │    IMAGE  → 看图
         │    HTML   → WebView
         │    OTHER  → 外部 Intent
         └─ 其余 → 外部 Intent
```

### 5.1 媒体类型判定（`UrlDetector.getMediaType`）

按**优先级**判定（先命中先返回）：

```
1. rtmp:// 、rtsp://                    → VIDEO
2. url 含 isVideo=true                  → VIDEO
3. url 含 isMusic=true                  → MUSIC
4. needCheckUrl 为空或 <3 字符          → HTML
5. 命中 makeSureNotVideoRules 列表       → OTHER
     (".mp4.jp" ".mp4.png" ".avif")
6. 用户自定义 videoRules（正则，可 @replace= @domain=） → VIDEO/OTHER
7. url 含 .php?url=http / /?url=http     → OTHER
8. 后缀在 htmls {.css .html .js .apk .exe} → HTML
9. 后缀在 images {...}                   → IMAGE
10. 含 #ignoreVideo=true# 则跳过视频判定
11. 后缀在 videos {...}                  → VIDEO
12. 含 #ignoreMusic=true# 则跳过音乐判定
13. 后缀在 musics {...}                  → MUSIC
14. 方法 == POST                         → OTHER
15. 含 haikuoshijie.cn                   → HTML
16. 含 captcha/check_code/check-code     → OTHER
17. 含 /api/ 或 /api?                    → OTHER（type="api"）
18. 含 /login                            → OTHER（type="login"）
19. isVideo(url, headers) 内容嗅探       → 命中则返回 VIDEO
20. 默认                                 → OTHER（type=""）
```

**videos 后缀全集**：`.mp4 .MP4 .m3u8 .M3U8 .flv .avi .3gp mpeg .wmv .mov .MOV rmvb .dat .mkv qqBFdownload mime=video%2F =video_mp4`
**musics**：`.mp3 .wav .ogg .flac .m4a .MP3 .M4A .FLAC`
**images**：`.ico .png .PNG .jpg .JPG .jpeg .JPEG .gif .GIF .webp .svg .avif`
**htmls**：`.css .html .js .apk .exe`

> **复刻要点**：这是**字符串后缀匹配**，不是 MIME 探测。顺序高度敏感。
> - `.mp4.png` 在第 5 步就被 `makeSureNotVideoRules`（`.mp4.jp` `.mp4.png` `.avif`）拦下返回 **OTHER**，根本到不了 images 循环。
> - images 循环确实在 videos 之前（`UrlDetector.java:133-155`），但那只影响 `.png` 这类纯图片后缀。
> - **默认分支不是 HTML**：先做 `isVideo` 内容嗅探，嗅探不出才是 `OTHER`。

---

## 6. `hiker://page` 路由详解

### 6.1 匹配算法

```java
// PageParser.parsePageRule
Map<String,String> params = HttpParser.getParamsByUrl(pageUrl);   // ① 先提 query
if (params 含 "rule" 且非空) {
    rule = DB.find(title = params["rule"]);                        // ② 跨小程序
    if (rule == null) throw "找不到"x"这个小程序";
}
String path = pageUrl.split(";")[0]                                // ③ 去 transport
                     .split("?")[0]                                // ④ 去 query
                     .replaceFirst("hiker://page/", "")             // ⑤ 去前缀
                     ; path = UrlDetector.clearTag(path);           // ⑥ 去白名单 tag
for (PageRule p : rule.getPageList())
    if (path.equals(p.path)) return p;                              // ⑦ 精确相等
throw "找不到"path"这个页面";
```

**注意 ③ 与 ④ 的顺序**：先 `;` 再 `?`。因为 `;` 段可能在 `?` 之后。

### 6.2 path 命名约定

| 约定 | 含义 | 是否系统语义 |
|---|---|---|
| `Main.view` / `Setting/More.view` | 支持子目录，用 `.` 和 `/` | 否，纯字符串 |
| `#v.xxx` / `#f.xxx` / `#j.xxx` | 作者用前缀分类（view/function/json） | 否 |
| `index.html` | 官方文档举例 | 否 |
| `danmu` | 弹幕源约定 | **是**（`DanmuSearchPopup` 硬编码） |
| `search` | 搜索页约定 | 是（推测） |
| `intent#js#` | intent 分发标记 | 是 |

> **path 创建后不可改**（编辑器限制），改名 = 新建 + 改所有引用。

---

## 7. 参数传递的三种方式

| 方式 | 写法 | 读取 | 注意 |
|---|---|---|---|
| URL query | `hiker://page/x?id=1` | `getParam('id')` | 值是字符串；`decodeConflictStr` 解码 |
| `extra` 对象 | `{extra:{id:'1'}}` | `MY_PARAMS.id` | **必须是对象**，且 `id` 建议全局唯一 |
| 两者合并 | — | `MY_PARAMS` 优先 query，再 extra | `PageParser` 里 `params` 来自 query，`rule.url` 来自 extra.url |

**`getParam` 签名**：`getParam(key, defaultValue, urlKey)` —— 第三参隐形注入 `MY_URL`。

> **坑**：`getParam` 返回值经 `decodeConflictStr`，所以 `？？` 会变成 `?`。如果参数值本身含 `？？`，会被误伤。

---

## 8. 分发器实现骨架（伪代码，语言无关）

```
class UrlDispatcher {
  handle(url, ctx) -> Action:
    if url is empty: return Toast("链接为空")
    if url startsWith "hiker://debug": return OpenDevAssistant(url)

    if not isInternalEmpty(url) and isInternalRoute(url): return navigate(url)
    if url startsWith "base64://": url = b64decode(url)
    if isPageUrl(url): return openSubPage(url)
    if url startsWith "fileSelect://": return pickFile(url)

    r = detailDispatch(url, ctx)
    if r != CONTINUE: return r

    if url contains "@rule=" or "@lazyRule=":
       parts = splitAtRule(url)            # 先 @rule 再 @lazyRule
       if parts.lazy: return evalLazy(parts)   # 可返回新 url → 递归
       if parts.rule: return openDetail(parts)
       return CONTINUE

    if url startsWith "download://": return downloadDialog(url)

    if ctx.rule.detail_find_rule and not url startsWith "video://":
       return openDetail(ctx.rule.detail_find_rule, ctx.rule.detail_col_type)

    return dealWithUrl(url, ctx)          # 媒体/网页/外部
}

detailDispatch(url, ctx) -> Action | CONTINUE:
  if toast://   -> Toast
  if web://     -> Browser
  if share://   -> Share
  if "hiker://empty" -> Noop
  if x5WebView:// -> RefreshX5
  if input://   -> InputDialog
  if confirm:// -> ConfirmDialog
  if select://  -> SelectDialog
  if copy://    -> Clipboard
  if editFile://-> Editor
  if openFile://-> ExternalOpen
  if rule:// or startsWith("海阔视界") -> Import
  if isInternalRoute(url) -> navigate
  if contains @rule/@lazyRule -> CONTINUE
  if magnet/thunder/torrent/ftp/ed2k -> Downloader
  if isCannotHandleScheme(url) -> False
  return ExternalIntent
```

---

## 9. 常见错误对照

| 错误实现 | 症状 | 正确做法 |
|---|---|---|
| 用 `split("#")` 剥离所有 tag | 自定义 `#` 参数丢失 | 只剥离 24 字符串 + 1 正则 |
| `base64://` 解码后从头重跑分发 | 空/`hiker://debug` 判断重复执行 | 从中断点继续（见 §2.4） |
| 先切 `@lazyRule` 再切 `@rule` | 某些串联规则 payload 错位 | 先 `@rule` |
| `hiker://page/x` 交给通用路由 | 无限递归 / 崩溃 | RouteBlocker 首行就排除 |
| `extra` 当作字符串直接透传 | `MY_PARAMS` = `{}` | 传对象；宿主侧 `JSON.stringify` |
| 媒体判定用 MIME/HEAD | 慢且不准 | 后缀字符串匹配 + 顺序 |
| `hiker://empty##url` 当普通 URL 请求 | 请求 `hiker://` 失败 | 识别 `##` 借道，不请求 |
| 用 `?` 之前不剥 `;` | `path;get` 匹配失败 | 先 `;` 再 `?` |

---

## 10. 下载子系统：规则能触及的部分

> 下载是 App 功能，不是 JS API：规则引擎里**没有任何能创建下载任务的 API**（[`downloadFile`](./11-API语义详解.md#api-downloadFile) / [`requireDownload`](./11-API语义详解.md#api-requireDownload) / [`cacheM3u8`](./11-API语义详解.md#api-cacheM3u8) 只写文件，不写记录）。规则能触及的是三处：条目地址 `download://`、列表长按菜单里的「下载资源 / 批量下载」、`fetch('hiker://download')` 读记录表。
> 证据来自 `ui/download/*`、`ui/home/ArticleListFragment.java`、`ui/video/VideoPlayerActivity.java`（core 提取包；下载子系统里没有发现改动版补丁的痕迹，但见 §10.6）。

### 10.1 条目地址 `download://`

`ArticleListFragment.clickItem`（L3635–3639）在其它分发之前先判前缀：条目 `url` 以 `download://` 开头（`StringUtil.SCHEME_DOWNLOAD`，忽略大小写）→ `replaceOnceIgnoreCase` 剥掉前缀 → `DownloadDialogUtil.showEditDialog(活动, 条目标题, 剥离后的地址, getFilm(), null, 字幕回调)`。

- 前缀后面跟的是**直接地址**（可以带 `;{…}` 头部串），纯字符串剥离，**不解码**（对比 `base64://` 是解码后重新分发）。
- 地址尾段是 `{…}` 时对话框里只显示第 0 段（`HttpParser.getRealUrlFilterHeaders`，L375–381）；真正的 headers 由 `DownloadTask.setUrl` 自己解析。
- 提交时地址取 `split("##")[0]`。

### 10.2 列表长按菜单

长按列表条目弹 `RuleMenuPopup`（`ArticleListFragment.java` L1918–1957）。固定项：访问链接 / 网站首页 / **下载资源** / **批量下载** / 连续投屏 / 批量投屏 / 调试数据 / 复制链接，再加上规则用 `extra.longClick` 追加的自定义项（完整的三层结构见 [`04`](./04-渲染协议.md) §6.2）。

| 菜单项 | 行为 |
|---|---|
| 下载资源 | 解析条目的 `@rule=` / `@lazyRule=` 得到真实地址（解析中显示「动态解析规则中，请稍候」）；是视频或命中可下载后缀才弹「添加文件下载」对话框；否则 toast「非视频格式，不支持下载」（L3143–3183） |
| 批量下载 | 进入批量模式：之后**单击**条目即加入下载，不弹对话框（L3641–3645 → L2944–2992）；另有「下载全部」确认框，点第一条后自动续下同类型的后续条目，类型变化即停；全部加完弹「所有剧集均已添加下载任务」，按钮「查看下载」跳记录页 |

批量下载时每条先判 `UrlDetector.isVideoOrMusic`，不是则 toast；`film` = 当前页面标题（`getFilm()`，L3204–3212，等于 App 名时为 `null`），`sourcePageTitle` = 条目标题，`sourcePageUrl` = 解析出的下载地址本身。

### 10.3 「添加文件下载」对话框

`DownloadDialogUtil.showEditDialog`（L148–217），布局 `view_dialog_download_add`：

| 控件 | 说明 |
|---|---|
| 文件名 | 预填传入的标题；http 开头会被截成文件名 |
| 下载地址 | 预填清洗后的地址；`setTag` 存原始地址——用户没改地址时提交原始完整地址 |
| 后缀 + 「提取后缀」 | 按 `VideoFormatUtil.getVideoFormat` 猜 |
| 大小 | 仅已知大小时显示 |
| 「退出播放器自动删除」 | 仅视频类；偏好 `download/playAutoClear` |
| 「下载并播放」 | 仅视频类；等价于「下载」但任务 id 追加 `@temp`，随后边下边播 |
| 「其它下载器」 | 交给第三方下载器 |

按钮：下载 / 取消；`.torrent` 多一个「直接云播」；是视频且带回调时多一个「播放」。确认后 `addTask` 并 toast「已加入下载队列」。

### 10.4 下载记录与状态机

记录模型 `DownloadRecord` 的字段在 `data/records.json`。全 App 只有 `DownloadManager.addTask()` 一个入库点。

| 状态 | 含义 |
|---|---|
| `checking` | 格式解析中 |
| `ready` | 队列中 |
| `loading` | 计算文件大小 |
| `running` | 下载中 |
| `break` | 已暂停 |
| `saving` | 保存中 |
| `merging` | 合并中 |
| `cancel` | 已取消 |
| `success` | 下载完成 |
| `error` | 下载失败（`failedReason`） |
| `unknown` | 未知状态 |
| `deleted` | 已删除记录但保留文件 |

流转：`checking` →（检测成功）`ready` →（线程启动）`loading` → `running` → `saving` / `merging` → `success`；任意一步出错 → `error`；暂停 → `break`；App 重启时残留的运行态 → `break`。

引擎：`DownloadManager` 单例，并发默认 2；m3u8 任务先下到 `<文件名>.temp/` 再整目录改名，分片下载后合并（可选自动合并为 MP4）；普通文件用 Range 分片断点续传，下到 `<文件名>.<后缀>.temp/` 再合并；下载根目录 `<root>/download`；重名按库里的 `sourcePageTitle` 加 `(n)`。

### 10.5 记录页与路由

- 路由 `hiker://download*`（只认前缀，不带参数）→ 记录页，停在「已下载」。
- 记录页分「已下载 / 下载中」两个 Tab；同一 `film` 的记录 ≥ 2 条时聚成一个分组（`videoType = "dir"` 的伪记录），最近播放的置顶高亮；排序：按名称 / 按时间 / 按时间倒序。
- 点击记录：视频 → 播放（m3u8 记录经本地 `http://127.0.0.1:<端口>/<文件名>/index.m3u8?id=<id>`）；压缩包 / `.hk小程序` 包 → 可导入小程序；图片 / 电子书 / 字幕各有处理；非音视频 → 系统分享。
- 长按菜单按状态分组：删除 / 批量删除 / 重新下载 / 重命名 / 修改文件夹 / 复制下载链接 / 合并为 MP4 / 修改后缀 / 分享 / 复制路径 / 转存到公开目录 / 恢复下载 / 更新下载链接 / 边下边播 / 暂停 / 取消。
- 播放进度回写：`playPos` = `"百分比%@@时间戳@@秒"`，只由播放器写。

### 10.6 未反编译、推断的部分

`DownloadManager` 的 `lambda$new$0`（存储线程主循环）/ `detectUrl`、`M3u8DownloadTaskThread.parseM3u8`、`NormalFileDownloadTaskThread.run`、`forceMergeNormalFile`、`DownloadRecordsFragment.checkAPKMagicNumber`、`ArticleListFragment.dealLongMenuClick` 的方法体没有反编译出来；`DownloadStoreRefreshEvent` / `ProgressEvent` 的发送点也没找到。上面关于线程数、分片大小、重试次数的具体数字来自 `DownloadConfig` 的默认值与保留的注释，逐条实现时应按行为而非数字对齐。

