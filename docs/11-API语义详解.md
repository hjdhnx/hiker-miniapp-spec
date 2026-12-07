# API 语义详解（11）

> **本文件整体由 `tools/gen_api_doc.py` 从 `data/api-semantics.json` 生成，勿手改。** 要修正某条语义，改那个 JSON 再重新生成。
> 上游：[`05-JS运行时与API规范.md`](./05-JS运行时与API规范.md)（运行时、拼装协议、类型语义）。
> **复刻目标是官方 APK**（用户 2026-12-06 拍板）：本文件只收录官方 8.83 里存在的 159 个方法。第三方改造包多出的 10 个在 `data/modified-only-apis.json`，仅作参考。
> 行号 `L<nnn>` 指 **改造包 8.83-safe10** 反编译产物 `JSEngine.java`（唯一可读的那份源码；其中被改造包改过的方法已在条目里标注）。拿不准时回读那一行。

## 怎么查

| 你想知道 | 看哪里 |
|---|---|
| 某个 API 做什么、返回什么、有什么坑 | 本文件对应小节（锚点 `api-<Java 名>`） |
| 全部 API 的一行式总表 | [`05`](./05-JS运行时与API规范.md) §7 |
| 机器可读的同一份内容 | `data/api-semantics.json`（`apis` → 以 Java 名为键） |
| 签名、参数注解、行号（机器提取） | `data/api-registry.json` |
| 必须逐字一致的常量（UA、固定密钥、col_type 导出表） | 本文末尾「常量」一节 |

每个 API 的入口签名都是 `Java 名(可见参数)`；**Java 名与 alias 同时可见**（[`05`](./05-JS运行时与API规范.md) §0.1）。
隐形注入参数不在签名里列出——它们由运行时填入，JS 调用者看不到也传不了（[`05`](./05-JS运行时与API规范.md) §5）。

## 目录

| 组 | 名称 | 数量 |
|---|---|---|
| G01 | [结果回传](#g01) | 9 |
| G02 | [列表项操作](#g02) | 7 |
| G03 | [网络请求](#g03) | 14 |
| G04 | [URL 与参数](#g04) | 5 |
| G05 | [DOM 解析](#g05) | 9 |
| G06 | [存储变量](#g06) | 15 |
| G07 | [文件](#g07) | 13 |
| G08 | [UI 交互](#g08) | 44 |
| G09 | [加密编码](#g09) | 15 |
| G10 | [媒体](#g10) | 7 |
| G11 | [模块加载](#g11) | 9 |
| G12 | [系统集成](#g12) | 5 |
| G13 | [文本与文档](#g13) | 5 |
| G14 | [JS 环境](#g14) | 2 |

<a id="g01"></a>

## G01 结果回传（9）

[`getResCode`](#api-getResCode) [`setStrResult`](#api-setStrResult) [`setLastChapterResult`](#api-setLastChapterResult) [`setPreResult`](#api-setPreResult) [`setResult`](#api-setResult) [`setHomeResult`](#api-setHomeResult) [`setSearchResult`](#api-setSearchResult) [`setError`](#api-setError) [`setLastChapterRule`](#api-setLastChapterRule)

<a id="api-getResCode"></a>

### `getResCode`（L914）

- 签名：`getResCode()`　返回类型：STRING　alias：`getCode`
- 语义：返回 resCodeMap[CALLBACK_KEY]（页面原始响应体）；键不存在返回 null；脚本结束后该键被移除
- 返回：STRING：对应回调的页面原始响应体
- 细节：
  - resCodeMap 在 parseSearchRes / parseStr / parseHome / parseLastChapterRule 启动时以 UUID 为键放入响应体
  - 键不存在时返回 null（不是空串）
  - 脚本跑完后 runScript 会 remove 该键，延迟取会拿不到

<a id="api-setStrResult"></a>

### `setStrResult`（L1453）

- 签名：`setStrResult(o)`　返回类型：VOID
- 语义：o 非 String → showErr(title+'---解析失败！请检查规则')；先移除回调再回调；回调内不能再 setResult
- 返回：无
- 细节：
  - o 非 String → showErr(title + '---解析失败！请检查规则')
  - 先 remove 回调再 onSuccess(null, str)；回调内不能再 setResult
  - onSuccess 抛异常同样 showErr

<a id="api-setLastChapterResult"></a>

### `setLastChapterResult`（L1501）

- 签名：`setLastChapterResult(o)`　返回类型：VOID
- 语义：实现为直接调 setStrResult，语义完全相同
- 细节：
  - 实现为直接调用 setStrResult，语义完全相同（用于「最近章节」场景）

<a id="api-setPreResult"></a>

### `setPreResult`（L1506）

- 签名：`setPreResult(o)`　返回类型：VOID
- 语义：仅 home 类有效（MY_TYPE 为 lastChapter/search 直接 return）；action=ARTICLE_LIST_PRE，不移除回调；之后必须再调一次正式 setResult
- 返回：无
- 细节：
  - MY_TYPE 为 lastChapter 或 search 时直接 return（不允许预回调）
  - 走 callbackHomeResult(…, z2=true)：callbackKey 记入 preCalled，action = ARTICLE_LIST_PRE，不移除回调
  - 之后必须再调一次正式 setResult，否则回调留在 map 里
  - o 不是 JSONObject 时同样报「分类结果解析失败」

<a id="api-setResult"></a>

### `setResult`（L1514）

- 签名：`setResult(o)`　返回类型：VOID
- 语义：按 MY_TYPE 分派：lastChapter→setStrResult；search→search 回调；其余→home 回调。裸数组自动包成 {data:[]}；只生效一次（回调后移除）；此前调过 setPreResult 则为追加语义（ARTICLE_LIST_AFTER）
- 返回：无
- 细节：
  - 按 MY_TYPE 三路分派：lastChapter → setLastChapterResult（即 setStrResult）；search → search 回调；其余 → home 回调
  - o 须是 JSONObject 且含 data 数组；裸 JSONArray 会被包成 {data:[…]} 后递归处理；纯字符串会报错
  - home 每项字段：title、img/pic/pic_url（三选一）、desc、content、url、extra、col_type→type
  - search 每项字段：title、url、desc（默认填规则标题/显示名）、descMore、content、img/pic/pic_url、extra、type 固定 video
  - 一次性：home 路径成功或失败后 callbackMap.remove(key)（pre 路径除外）；search 路径末尾无条件 remove
  - 此前调过 setPreResult：action = ARTICLE_LIST_AFTER（追加渲染），并消费 preCalled
- 依赖的平台 / 第三方设施：`callbackMap`、`preCalled`、`OnFindCallBack`

<a id="api-setHomeResult"></a>

### `setHomeResult`（L1538）

- 签名：`setHomeResult(o)`　返回类型：VOID
- 语义：MY_TYPE=='search' 走 search 回调，否则走 home 回调；其余同 setResult
- 细节：
  - MY_TYPE=='search' 走 search 回调，否则走 home 回调；其余同 setResult

<a id="api-setSearchResult"></a>

### `setSearchResult`（L1547）

- 签名：`setSearchResult(o)`　返回类型：VOID
- 语义：MY_TYPE=='home' 走 home 回调，否则走 search 回调；其余同 setResult
- 细节：
  - MY_TYPE=='home' 走 home 回调，否则走 search 回调；其余同 setResult

<a id="api-setError"></a>

### `setError`（L1834）

- 签名：`setError(o)`　返回类型：VOID　alias：`error`
- 语义：文案 = (title 非空 ? title : '') + '解析失败！'；行号用 MY_PRE_LINE 换算（lineNo - MY_PRE_LINE - 1，仅 sourceName 不含 eval 且差值为正时）；超 2000 字符截断；无回调时改为弹 toast
- 返回：无
- 细节：
  - 文案前缀 = (rule.title 非空 ? title : '') + '解析失败！'。8.83 的 JSEngine 没有「JS解析失败:」前缀（那属于 JsEngineBridge）
  - 错误文本规范化：String 原样；RhinoException / JavaScriptException → 多行「来源 / 代码 / 行数 / 详情」；NativeError → 取 fileName / lineSource / lineNumber；Exception → getMessage
  - 超过 2000 字符截断并加「...文本过长被截断」
  - 行号换算 realLineNumber：sourceName 含 eval 或没有 MY_PRE_LINE 时原样，否则 lineNo - MY_PRE_LINE - 1（需 >0）
  - callbackMap 里有回调则 remove 后 showErr；没有则 post ToastEvent 弹 toast
- 依赖的平台 / 第三方设施：`evalKey（eval 场景注入的 Scriptable，用于读 MY_PRE_LINE）`、`EventBus`

<a id="api-setLastChapterRule"></a>

### `setLastChapterRule`（L2691）

- 签名：`setLastChapterRule(rule)`　返回类型：VOID
- 语义：广播 SetPageLastChapterRuleEvent(rule)，由当前页面更新规则的 last_chapter_rule
- 返回：无
- 细节：
  - EventBus 广播 SetPageLastChapterRuleEvent(rule)，由当前页面更新规则的 last_chapter_rule
- 依赖的平台 / 第三方设施：`EventBus`

<a id="g02"></a>

## G02 列表项操作（7）

[`updateItem`](#api-updateItem) [`addItemAfter`](#api-addItemAfter) [`addItemBefore`](#api-addItemBefore) [`deleteItem`](#api-deleteItem) [`deleteItemByCls`](#api-deleteItemByCls) [`_findItem`](#api-_findItem) [`_findItemsByCls`](#api-_findItemsByCls)

<a id="api-updateItem"></a>

### `updateItem`（L1556）

- 签名：`updateItem(id, o)`　返回类型：VOID
- 语义：(id, o)：o 为对象 → 按 extra.id 更新；o 为字符串 → 只当锚点 id。接收方是当前已渲染页面，匹配不到则无效；o 类型不对抛「updateItem：格式有误，只支持json」
- 返回：无
- 细节：
  - o 为 JSONObject → convertToArticleList；o 为 String → 作为锚点 id、新项置 null；其它类型抛 Exception('updateItem：格式有误，只支持json')
  - 构造 ItemModifyEvent(list, UPDATE)：anchorId = 传入的 id，否则取新项的 extra.id；传了锚 id 且新项 extra 非空但无 id 时，把锚 id 注入 extra
  - 接收方是当前已渲染页面（ArticleListFragment / SearchFragment 的 onItemModify），按 extra.id 匹配不到就无效
- 依赖的平台 / 第三方设施：`EventBus`

<a id="api-addItemAfter"></a>

### `addItemAfter`（L1584）

- 签名：`addItemAfter(id, o)`　返回类型：VOID
- 语义：(id, o)：在锚点项之后插入；o 为单个对象或对象数组；id 非字符串抛「addItemAfter：格式有误，请传入ID字符串」
- 返回：无
- 细节：
  - 委托 addItem0(id, o, after=true)
  - id 非 String 抛 Exception('addItemAfter：格式有误，请传入ID字符串')
  - o 为单个 JSONObject 或 JSONArray；列表为空静默返回

<a id="api-addItemBefore"></a>

### `addItemBefore`（L1589）

- 签名：`addItemBefore(id, o)`　返回类型：VOID
- 语义：同 addItemAfter，插在锚点项之前
- 返回：无
- 细节：
  - 同 addItemAfter，插在锚点项之前

<a id="api-deleteItem"></a>

### `deleteItem`（L1627）

- 签名：`deleteItem(o)`　返回类型：VOID
- 语义：o 为 id 字符串或 id 数组；类型不对抛异常
- 返回：无
- 细节：
  - o 为 id 字符串或 id 数组；每个 id 构造只含 extra={id} 的 ArticleList 发 ItemModifyEvent(DELETE)
  - o 非 String/JSONArray 抛 Exception('deleteItem：格式有误，请传入ID字符串')

<a id="api-deleteItemByCls"></a>

### `deleteItemByCls`（L1658）

- 签名：`deleteItemByCls(o)`　返回类型：VOID
- 语义：o 为 col_type 名；删除当前列表中该 cls 的全部项；非字符串抛异常
- 返回：无
- 细节：
  - 发 ItemModifyEvent(null, DELETE) 并 setCls(o)；UI 删除当前列表中该 col_type 的全部项
  - 非 String 抛 Exception('deleteItemByCls：格式有误，请传入cls字符串')

<a id="api-_findItem"></a>

### `_findItem`（L1669）

- 签名：`_findItem(o)`　返回类型：JSON
- 语义：o 为项 id；阻塞等当前页面回填匹配项（上限 3 秒）；返回该项的 JSON 字符串，找不到/超时为 'null'（JSON.parse 抛异常）
- 返回：JSON：匹配项的 JSON 字符串；找不到/超时为 'null'
- 细节：
  - 发 ItemFindEvent(id, CountDownLatch(1))，await 最多 3 秒等 UI 侧 ArticleListFragment.findItem 回填
  - 这是「当前页已渲染列表项」的查找，不是 DOM 节点查找
  - UI 不在前台 / 无订阅者时必超时

<a id="api-_findItemsByCls"></a>

### `_findItemsByCls`（L1682）

- 签名：`_findItemsByCls(o)`　返回类型：JSON
- 语义：o 为 cls 名；返回该 cls 全部项的 JSON 数组字符串；无匹配为 'null' 或空数组
- 返回：JSON：该 cls 全部项的数组字符串；无匹配为 'null' 或空数组
- 细节：
  - 发 ClsItemsFindEvent(cls, latch)，机制同 _findItem

<a id="g03"></a>

## G03 网络请求（14）

[`fetchCodeByWebView`](#api-fetchCodeByWebView) [`getCookie`](#api-getCookie) [`batchFetch`](#api-batchFetch) [`request`](#api-request) [`fetchPC`](#api-fetchPC) [`post`](#api-post) [`postRequest`](#api-postRequest) [`postPC`](#api-postPC) [`fetch`](#api-fetch) [`fetchCookie`](#api-fetchCookie) [`executeWebRule`](#api-executeWebRule) [`getIP`](#api-getIP) [`startProxyServer`](#api-startProxyServer) [`ipping`](#api-ipping)

<a id="api-fetchCodeByWebView"></a>

### `fetchCodeByWebView`（L298）

- 签名：`fetchCodeByWebView(url, options)`　返回类型：STRING　alias：`fcbw`
- 语义：阻塞等隐藏的系统 WebView 加载完成，取 <html> 的 outerHTML；options：headers / ua / blockRules / js / jsLoadingInject / checkJs / timeout（仅 1000–30000ms 生效，否则 30 秒）；checkJs 每 250ms 轮询，最多 120 次；超时或失败返回 ''（官方指令已核对）
- 返回：STRING：页面加载完成时 document.documentElement 的 outerHTML；超时未完成、checkJs 轮询用尽或异常都是 ''
- 细节：
  - ✅ 按官方 APK 的 dex 指令核对（JSEngine.fetchCodeByWebView 112 条指令 + WebkitFetcher；WebkitFetcher 各方法官方与改造包逐指令相同，只有默认轮询次数常量被改造包从 120 改成 480）
  - options 不是 undefined / null 时转成 Map（否则按 null）；调用线程用 CountDownLatch 阻塞等待。options.timeout 经 JSON.toJSONString + Integer.parseInt（异常按 -1），只有 1000 ≤ timeout ≤ 30000 时按毫秒等，否则固定等 30 秒；等到与否都返回当时的 fetchResult，没完成就是 ''
  - WebkitFetcher.fetch 在 UI 线程建一个隐藏的 android.webkit.WebView（ArticleWebkitHolder，挂在首页 Activity 上）；地址里的 webview:// 前缀（不区分大小写，只去第一个）先去掉；options.headers 非空就作为附加请求头 loadUrl(url, headers)
  - ua：先取 options.ua；options.headers 里有 User-Agent 则以它为准；非空才 setUserAgentString
  - options.js：页面每次加载完成都注入执行一次；options.jsLoadingInject 为真时在页面开始加载时也执行一次
  - options.blockRules：数组，命中的子资源请求被拦截（shouldInterceptRequest 回空响应）
  - options.checkJs：页面加载完成后在页面里求值 (function(){ try { return eval('<checkJs>') != null ? 'ok' : 'no'; } catch(e) { return 'no'; } })()；结果是 ok 或 "ok" 才取 HTML，否则每 250ms 重试，最多 120 次，用尽返回 ''
  - 取 HTML：在页面里执行 fy_bridge_app.putVar('<uuid>', document.getElementsByTagName('html')[0].outerHTML)，回调里 JSEngine.getVar(uuid) 取回、clearVar、交给调用方，然后销毁 WebView
  - InterruptedException 只打日志；其它 Throwable 先销毁 WebView 再抛出
  - 官方没有主线程保护：在主线程调用会卡死（UI 线程被 await 占住，WebView 的加载任务排不进来）。移植端直接拒绝主线程调用（返回 '' 或抛错）是补防护，不算降级
  - 官方没有 LRU 缓存、并发排队锁、waitMs、__diag——那些是改造包 com.juyue.qjs.WebFetch 的行为，不做
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `headers` | 附加请求头对象；其中 User-Agent 的优先级高于 ua |
  | `ua` | User-Agent 字符串 |
  | `blockRules` | 要拦截的子资源地址规则数组 |
  | `js` | 页面加载完成时注入执行的 JS（jsLoadingInject 为真时开始加载时也执行） |
  | `jsLoadingInject` | 布尔，默认 false；为真时页面开始加载就执行 js |
  | `checkJs` | 就绪判定表达式；求值非 null 才取 HTML |
  | `timeout` | 毫秒；只有 1000–30000 之间才生效，否则固定 30 秒 |

- 依赖的平台 / 第三方设施：`WebkitFetcher`、`ArticleWebkitHolder`、`android.webkit.WebView`、`fy_bridge_app.putVar / getVar`

<a id="api-getCookie"></a>

### `getCookie`（L974）

- 签名：`getCookie(o)`　返回类型：STRING
- 语义：只读请求 Cookie 罐（OkGo 的 CookieJarImpl，落库持久化）：loadForRequest(HttpUrl.get(url)) 匹配到的 Cookie 拼成 'k=v; k=v'；没有匹配是 ''；不含 WebView 的 Cookie（官方指令已核对）
- 返回：STRING：'k1=v1; k2=v2'；没有匹配是 ''
- 细节：
  - ✅ 按官方 APK 的 dex 指令核对（CookieJarUtil$Companion.getCookie 47 条指令）
  - Application.cookieJar 在 Application.onCreate 里创建：new CookieJarImpl(new DBCookieStore(context))——落库持久化，重启不丢；HttpHelper 建的 OkHttp 客户端都用它
  - CookieJar 为 null 或没有匹配 → ''；url 不是合法 URL 时 HttpUrl.get 抛 IllegalArgumentException（JSEngine.getCookie 不捕获）
  - 官方不合并 WebView 的 Cookie：android.webkit.CookieManager 与请求罐是两套，互不同步。网页里的 fetch（fy_bridge_app → JsBridgeHolder$1.fetch）、图片加载（GlideUtil.getImageUrl）、播放请求头（PlayerChooser）读的是 WebView 的 Cookie；getCookie 这个 API 只看请求罐。「合并 WebView 与请求 Cookie」是改造包 CookieMergeHelper 的行为，不做
- 依赖的平台 / 第三方设施：`CookieJarUtil`、`Application.cookieJar（okgo CookieJarImpl + DBCookieStore）`

<a id="api-batchFetch"></a>

### `batchFetch`（L1994）

- 签名：`batchFetch(params, threadNum)`　返回类型：JSON　alias：`bf`
- 语义：params=[{url, options}]；threadNum 在 8.83 被忽略，并发固定 min(16,n)；结果严格按入参顺序；失败/超时项为 null；超时 n/16*10+10 秒后取消剩余
- 返回：JSON：按入参顺序的数组字符串；失败 / 超时项为 null
- 细节：
  - params 须为 JSONArray，每项 {url, options}（options 原样透传给 fetch）
  - threadNum 形参在 8.83 完全被忽略；并发固定 min(size, 16)
  - url 为空的项、超时项、被 cancelByTag 取消的项为 null；fetch 内部异常通常为 ''
  - 整组等待 size/16*10+10 秒，超时后取消剩余并 shutdown

<a id="api-request"></a>

### `request`（L2241）

- 签名：`request(url, options)`　返回类型：STRING
- 语义：= fetch，另给 headers 补默认移动端 UA（仅当未显式给 User-Agent）
- 返回：响应体字符串
- 细节：
  - 与 `fetch` 共用 `HttpHelper.fetch0`：`hiker://` 系地址同样本地处理（见 `fetch` 条目的前两条备注）
  - = fetch(url, generateRequestOptions(options, false), ruleKey)：仅当 headers 没有 User-Agent 时注入默认移动端 UA

<a id="api-fetchPC"></a>

### `fetchPC`（L2246）

- 签名：`fetchPC(url, options)`　返回类型：STRING
- 语义：= request，但注入 PC UA
- 返回：响应体字符串
- 细节：
  - 同 request，但注入 PC UA

<a id="api-post"></a>

### `post`（L2340）

- 签名：`post(arg0, arg1, arg2)`　返回类型：STRING
- 语义：post(url, options)：options.body 非 String 时对象转表单串/JSON；强制 method=POST；移动端 UA；与 postRequest 逐字相同
- 返回：响应体字符串
- 细节：
  - post(url, options)：非 String 的 body 转换（JSONObject → 表单串，其它 → JSON）并强制 method=POST；移动端 UA
  - 表单值里的 & 被换成全角 ＆＆，请求侧 decodeConflictStr 还原
  - 三个形参没有 @Parameter，名字退化为位置参数

<a id="api-postRequest"></a>

### `postRequest`（L2345）

- 签名：`postRequest(arg0, arg1, arg2)`　返回类型：STRING
- 语义：8.83 与 post 完全相同（返回响应体字符串）
- 返回：响应体字符串
- 细节：
  - 8.83 的方法体与 post 逐字相同

<a id="api-postPC"></a>

### `postPC`（L2350）

- 签名：`postPC(arg0, arg1, arg2)`　返回类型：STRING
- 语义：= post，但注入 PC UA
- 返回：响应体字符串
- 细节：
  - 同 post，但注入 PC UA

<a id="api-fetch"></a>

### `fetch`（L2379）

- 签名：`fetch(url, options)`　返回类型：STRING
- 语义：fetch(url, options)：hiker:// 系地址全部本地处理，其余发 HTTP(S) 请求并返回响应体；选项键见「参数对象里的键」，返回形态见「返回」；任何异常吞成空串 ''（官方指令已核对）
- 返回：响应体字符串；withHeaders / withStatusCode / onlyHeaders 为真时是 JSON 信封字符串 {body, headers, url, statusCode, error}（headers 是响应头的 multimap，url 是跳转后的最终地址）；inputStream 为真时直接返回响应体流对象，若同时要信封则返回的是 JSON 对象而不是字符串；出错时是 '' 或信封里的 error
- 细节：
  - ✅ 按官方 APK 的 dex 指令核对（HttpHelper.fetch0，1664 条指令）。这段在改造包的提取源码里是空桩，旧条目的选项表有一部分是推断的，已按指令改正
  - fetch0 对任何地址都先调用 fetchByHiker(url, toHex, inputStream)（JSEngine.java:L1940–1988）：返回 String 或 InputStream 就直接返回，否则才发 HTTP。hiker:// 系地址因此不发网络请求：`hiker://files/…` 与 `file://…` 读文件（不存在得 ''；toHex 给十六进制，inputStream 给文件流）；`hiker://page/…` 把 options 当规则对象（或数组取第 0 个）求值子页面，返回 JSON 串
  - `hiker://assets/<名>` 走 HikerRuleUtil.getAssetsFileByHiker，官方是白名单：只认 home.js、beautify.js、crypto-java.js、wasm.js、translate/ 前缀、localmanager.txt 这六项（读 APK assets 里的文本），其余一律 ''
  - `hiker://home`、`hiker://home@<标题>`、`hiker://bookmark`、`hiker://download`、`hiker://collection`、`hiker://history` 返回规则库 / 书签 / 下载记录 / 收藏 / 历史的 JSON（`HikerRuleUtil.getRulesByHiker`，带隐私过滤）；其它 `hiker://` 地址得 ''。逐地址对照表见 `03` §2.1
  - options 为 null 时直接走默认 GET（跟随重定向、默认超时、不带自定义头、不指定 DoH）
  - 选项里的布尔开关必须传 JS 布尔：内部是 (Boolean) 强转再取值，传 1 或 "true" 会抛 ClassCastException，被最外层 catch-all 吞成 ''
  - fetch0 全文里没有读取的选项键：ua、proxy、chunk、cache、retry、binary。`dns` 与 `rejectCoding` 是真实存在的，见「参数对象里的键」
  - UA 只能通过 headers['User-Agent'] 设置；规则的 proxy 字段是 URL 重写（旧串=>新串，按行多条），不是 HTTP 代理
  - 默认：跟随重定向；超时 10000ms（全局客户端）；重试 0 次（fetch0 固定 retryCount(0)）。timeout > 0 时为本次请求单独建客户端，read / write / connect 三个超时都设成它
  - 客户端基线是官方既有行为：信任全部证书、不校验主机名（自签名站点也能抓）；Cookie 罐是 OkGo 的 CookieJarImpl(DBCookieStore)，落库持久化，海阔所有 HTTP 请求共用
  - 请求方法：默认 GET；HEAD 会强制 onlyHeaders；POST / PUT / DELETE 会重建成对应的请求（body 为空也一样）
  - 请求体：字符串 body 在 POST / PUT / DELETE 时按请求头 Content-Type 分派——含 multipart/form-data; boundary → 按原始 multipart 字节发；含 application/json 或 text/ → 原样字符串体；形如 {…} 或 […] → 当 JSON 体；其它 → 当 a=1&b=2 表单（key / value 各过 decodeConflictStr：全角的「？？＆＆；；，，」换成半角单字符）再重新表单编码。GET 等方法只在 Content-Type 含 multipart boundary 时才带 body
  - 两条执行路径：!onlyHeaders 且没有 headersInterceptor 且不要 inputStream → 同步 execute；否则 enqueue + CountDownLatch 等待，等待秒数 = timeout ≤ 1000 ? 10 : timeout / 1000（整数秒）
  - 响应解码：没给 charset 时用 OkHttp 的 body.string()（按响应头与 BOM 判编码，默认 UTF-8）；请求头 Content-Type 里的 charset=（兼容错拼 charst=）会拿来当响应解码字符集，POST / PUT 且它不是 UTF-8 时还按它重建表单体；toHex 给 bytesToHexString 的十六进制串
  - 兜底重试：error 含 Android internal error、statusCode 为 -1、且主机名含下划线时，把主机名里的 _ 换成 - 再请求一次
  - 响应体以 InputStream 返回时对应的 okhttp Call 不会被 cancel（用完要 closeMe）；其它情况读完即 cancel
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `headers / header` | 请求头对象（两个键名等价，headers 优先）。其中的 Content-Type 决定 body 怎么发；User-Agent 是唯一能设 UA 的地方；`_` 键是 body 的缺省值 |
  | `method` | 默认 GET；支持 POST / PUT / HEAD / DELETE；HEAD 强制带响应头；带对象 body 且方法不在 PUT/POST/HEAD/DELETE 里时自动改为 POST |
  | `body` | 字符串按请求头 Content-Type 分派发送；对象一律转 JSON 字符串。不支持字节数组 / 文件 |
  | `timeout` | 毫秒；>0 时为本次请求单独设 read/write/connect 超时。默认全局 10000；重试次数固定 0 |
  | `redirect` | 默认 true 跟随；false 用不跟随重定向的 client |
  | `withHeaders` | true 时返回 JSON 信封 |
  | `withStatusCode` | true 同样触发信封 |
  | `onlyHeaders` | true 隐含信封，不读 body |
  | `toHex` | true 时 body 以十六进制字符串返回 |
  | `inputStream` | true 时返回响应体流（不读 body）；没有要信封时直接返回流对象，用完要 closeMe |
  | `rejectCoding` | 布尔，默认 false；为真且方法是 POST 时 body 按原样发送（Content-Type 缺省 application/x-www-form-urlencoded），不做表单重新编码 |
  | `dns` | DoH 服务器地址；非空时本请求用它解析域名（DohProvidersKt.buildAutoDNSClient）。不给的话，已开启「DNS 自动化」且主机名命中已注册域名（或含 haikuoshijie）时也会自动走 DoH |

- 依赖的平台 / 第三方设施：`HttpHelper / OkGo / OkHttp`、`fetchByHiker`、`HikerRuleUtil.getAssetsFileByHiker`、`DohProvidersKt`

<a id="api-fetchCookie"></a>

### `fetchCookie`（L2411）

- 签名：`fetchCookie(url, options)`　返回类型：STRING
- 语义：headers 缺 Cookie 时填哨兵 #noCookie#；强制 withHeaders；返回响应头里 set-cookie 数组的 JSON 字符串；无 cookie 返回 ''
- 返回：STRING：set-cookie 数组的 JSON 字符串；无 cookie 为 ''
- 细节：
  - headers 缺 Cookie 时强制填哨兵 #noCookie#（表示不带 cookie 但收集 set-cookie）
  - 置 withHeaders=true 后 fetch；解析返回信封的 headers，取 set-cookie / set-Cookie / Set-Cookie 数组

<a id="api-executeWebRule"></a>

### `executeWebRule`（L2454）

- 签名：`executeWebRule(url, rule, options)`　返回类型：STRING　alias：`ewr`
- 语义：(url, rule, options)：隐藏 WebView 加载 url，页面内轮询 eval(rule)（≤120 次）取非空结果；timeout 仅 1000–30000ms 生效否则 30s；超时/异常返回 ''
- 返回：STRING：rule 在页面内的求值结果；超时 / 异常为 ''
- 细节：
  - rule 是在目标页面 WebView 内 eval 的 JS 代码（不是选择器）
  - 结果经 fy_bridge_appd.finishParse(结果, mode, ticket) 回传；轮询 eval 直到非 null（最多 120 次）
  - 用隐藏的系统 android.webkit.WebView，UI 线程加载，调用线程阻塞，结束 destroy
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `timeout` | 仅 1000–30000ms 生效，否则固定 30s |


<a id="api-getIP"></a>

### `getIP`（L3252）

- 签名：`getIP()`　返回类型：STRING
- 语义：本机局域网 IP（会话建立时刷新；可能为 '0.0.0.0'）
- 返回：STRING：本机局域网 IP（可能是 '0.0.0.0'）
- 细节：
  - 优先 WifiManager 的 ip int 转点分；失败时枚举网络接口；出错时弹 toast
- 依赖的平台 / 第三方设施：`WifiManager`、`LocalServerParser`

<a id="api-startProxyServer"></a>

### `startProxyServer`（L3568）

- 签名：`startProxyServer(js)`　返回类型：STRING
- 语义：js 为代码字符串；返回 http://<ip>:<port>/proxy 形态的地址；每个请求执行「var MY_PARAMS=<query 参数 JSON>;」+ js（input=请求 path）；返回 JSON 对象按 {statusCode, headers, body} 响应，否则字符串直接作响应体（默认 Content-Type application/vnd.apple.mpegURL）；服务已在运行则不重启（官方指令已核对）
- 返回：STRING：http://<局域网IP>:<端口>/proxy；取不到局域网 IP 时是 'null/proxy'
- 细节：
  - ✅ 按官方 APK 的 dex 指令核对（JSEngine.startProxyServer 76 条指令 + RemoteServerManager：JSEngine 方法体官方与改造包逐指令相同）
  - js 是 JS 代码字符串，存入 RemoteServerManager.proxyJS
  - AndServer 端口从 52020 起；启动报 Address already in use 且端口 < 52025 就加 1 重来（最多到 52025）；startServer 发现服务在运行就直接回调 onStarted，不重启；JSEngine 这边最多等 30 秒
  - 每个 /proxy 请求：执行「var MY_PARAMS = JSON.parse('<query/表单参数 JSON>');」+ proxyJS，input = 请求 path（拿不到原始 headers）
  - 返回值是 JSON 对象时按 ProxyResult{statusCode, headers, body} 响应（headers 逐条 setHeader；Location 为 file:// 时返回本地文件；body 为 InputStream/byte[] 时流式）；否则字符串直接作响应体，默认 Content-Type application/vnd.apple.mpegURL
  - 取不到局域网 IP 时 getServerUrl 返回 null，于是得到 'null/proxy'；官方也不把 0.0.0.0 换成 127.0.0.1（那是改造包加的）；没有停服务的入口
- 依赖的平台 / 第三方设施：`RemoteServerManager`、`AndServer`、`DlanWebController`

<a id="api-ipping"></a>

### `ipping`（L3601）

- 签名：`ipping(ip, h=3000)`　返回类型：BOOL
- 语义：(ip, h=3000)：isReachable 语义，可达 true，异常 false
- 返回：BOOL
- 细节：
  - InetAddress.getByName(ip).isReachable(h)；Android 上常退化为 TCP echo 尝试，对 ICMP 不准；异常 false

<a id="g04"></a>

## G04 URL 与参数（5）

[`getUrl`](#api-getUrl) [`getParam`](#api-getParam) [`buildUrl`](#api-buildUrl) [`joinUrl`](#api-joinUrl) [`getHome`](#api-getHome)

<a id="api-getUrl"></a>

### `getUrl`（L919）

- 签名：`getUrl()`　返回类型：STRING
- 语义：原样返回注入的 MY_URL
- 返回：STRING：注入的 MY_URL
- 细节：
  - 把 urlKey 位注入的 MY_URL 原样返回；非字符串会 ClassCastException

<a id="api-getParam"></a>

### `getParam`（L924）

- 签名：`getParam(key, defaultValue)`　返回类型：STRING
- 语义：(key, defaultValue, url=MY_URL)：只解析 URL 的 query；命中返回还原冲突字符后的值，否则返回 defaultValue
- 返回：STRING：参数值；未命中时返回 defaultValue
- 细节：
  - HttpParser.getParamsByUrl(url) 只解析 URL 的 query 串，不处理 fragment 内的参数
  - 命中时返回 decodeConflictStr 还原后的值
  - 未命中且未传 defaultValue 时返回 Undefined

<a id="api-buildUrl"></a>

### `buildUrl`（L2355）

- 签名：`buildUrl(arg0, arg1)`　返回类型：STRING
- 语义：(baseUrl, params)：params 须为对象，拼成 k=v&k=v（值非字符串 JSON 化，值里的 & 换成全角 ＆＆）；不做 URL 编码；base 含 ? 用 & 连接
- 返回：STRING：拼接后的 URL
- 细节：
  - params 须为对象：拼成 k=v&k=v，值为 String 原样，否则 JSON 序列化；值里的 & 换成全角 ＆＆
  - base 不含 ? 追加 ?，含则追加 &；base 为空时只返回参数串
  - 完全不做 URL 编码；键顺序是 JSONObject 的 keySet 顺序
  - 两个形参没有 @Parameter

<a id="api-joinUrl"></a>

### `joinUrl`（L2774）

- 签名：`joinUrl(o1, o2)`　返回类型：STRING
- 语义：(base, rel)：标准相对解析；base 为空串返回 rel；base 非法（非 http 协议等）返回 base
- 返回：STRING：绝对 URL
- 细节：
  - new URL(new URL(base), rel).toExternalForm()（标准相对解析）
  - base 为空串直接返回 rel；MalformedURLException（如 base 是 hiker:// 等非 http 协议）时返回 base

<a id="api-getHome"></a>

### `getHome`（L3414）

- 签名：`getHome(url)`　返回类型：STRING
- 语义：(url=MY_URL)：scheme + '://' + 可注册根主域（如 https://a.b.example.com → https://example.com）；url 与 MY_URL 都空返回 ''
- 返回：STRING：scheme://可注册根主域
- 细节：
  - url 非空取 StringUtil.getHome(url)；否则用注入的 MY_URL；都空返回 ''
  - 例：https://a.b.example.com → https://example.com

<a id="g05"></a>

## G05 DOM 解析（9）

[`parseDomForHtml`](#api-parseDomForHtml) [`parseDomForArray`](#api-parseDomForArray) [`parseDom`](#api-parseDom) [`_pdfh`](#api-_pdfh) [`_pd`](#api-_pd) [`_pdfa`](#api-_pdfa) [`_pdfl`](#api-_pdfl) [`xpath`](#api-xpath) [`xpathArray`](#api-xpathArray)

<a id="api-parseDomForHtml"></a>

### `parseDomForHtml`（L2706）

- 签名：`parseDomForHtml(o1, o2)`　返回类型：STRING　alias：`pdfh`
- 语义：(html, rule)：旧版 Jsoup 语法（&& 分段、:eq/:lt、Text.、urljoin、Attr 等末段指令），base 传空串（相对链接不补全）；入参非字符串返回 ''
- 返回：STRING：规则命定的内容；无命中为空串
- 细节：
  - 委托 CommonParser.parseDomForUrl(html, rule, '')：旧版规则引擎（Jsoup 实现）
  - 两个参数都必须是 String，否则返回 ''
  - base 传空串：相对链接不补全

<a id="api-parseDomForArray"></a>

### `parseDomForArray`（L2713）

- 签名：`parseDomForArray(o1, o2)`　返回类型：JSON　alias：`pdfa`
- 语义：(html, rule)：返回命中节点 outerHTML 字符串数组的 JSON 串；命中 0 个为 '[]'；入参非字符串返回 ''（此时 JSON.parse 抛异常，规则依赖该行为）
- 返回：JSON：命中节点 outerHTML 字符串数组
- 细节：
  - CommonParser.parseDomForList：前 n-1 段逐段收敛 Element，末段 selectElements 取节点，各节点 outerHtml() 组 List
  - 命中 0 个返回 '[]'；入参非 String 返回 ''（此时 JSON.parse('') 抛异常）

<a id="api-parseDom"></a>

### `parseDom`（L2723）

- 签名：`parseDom(o1, o2)`　返回类型：STRING　alias：`pd`
- 语义：(html, rule, url=MY_URL)：同 parseDomForHtml，但第三参参与相对链接补全
- 返回：STRING
- 细节：
  - 三参都为 String 时 CommonParser.parseDomForUrl(html, rule, url)；url 经 getFirstPageUrl 取首页地址、getBaseUrl 作 baseUrl
  - 与 pdfh 唯一差别是第三参参与 URL 补全

<a id="api-_pdfh"></a>

### `_pdfh`（L2733）

- 签名：`_pdfh(o1, o2)`　返回类型：STRING
- 语义：(html, rule)：新版语法（&& 链、空格子级、:eq/负索引、-- 排除、非末段自动 :eq(0)）；无 base
- 返回：STRING
- 细节：
  - 委托 HtmlParser.parseDomForUrl(html, rule, '')：新版自研解析器（基于 Jsoup）
  - 无 base，URL 不补全；HtmlParser 用静态 pdfh_doc 缓存上次解析的 Document

<a id="api-_pd"></a>

### `_pd`（L2740）

- 签名：`_pd(o1, o2, o3)`　返回类型：STRING
- 语义：同 _pdfh，第三参须显式给出才补全 URL
- 返回：STRING
- 细节：
  - HtmlParser.parseDomForUrl(html, rule, o3)；o3 必须显式给出才补全 URL

<a id="api-_pdfa"></a>

### `_pdfa`（L2751）

- 签名：`_pdfa(o1, o2)`　返回类型：JSON
- 语义：(html, rule)：新版语法的列表版，返回 outerHTML 数组 JSON 串；空命中 '[]'
- 返回：JSON：outerHTML 数组
- 细节：
  - parseHikerToJq 把 && 链转空格分隔（非末段自动补 :eq(0)，末段不补），逐段 parseOneRule
  - 静态 pdfa_html / pdfa_doc 缓存：同一 html 字符串复用上次 Document

<a id="api-_pdfl"></a>

### `_pdfl`（L2761）

- 签名：`_pdfl(o1, o2, o3, o4, o5)`　返回类型：JSON
- 语义：(html, listRule, titleRule, urlRule, base)：每项输出「标题$链接」；空命中 '[]'
- 返回：JSON：每项为「标题$链接」
- 细节：
  - o1/o2 必须是 String；对 o2 定位到的每个节点，求 parseDomForUrl(outer, o3, '').trim() + '$' + parseDomForUrl(outer, o4, o5)
  - o3/o4/o5 未做类型检查，传 undefined 会 ClassCastException
  - 标题含 $ 会破坏下游切分

<a id="api-xpath"></a>

### `xpath`（L3379）

- 签名：`xpath(html, exp, type=string)`　返回类型：OBJECT
- 语义：(html, exp, type='string')：type 为 node/nodeset/number/boolean 时按对应类型返回，其余按字符串
- 返回：OBJECT：按 type 为字符串 / 数字 / 布尔 / Node / NodeList
- 细节：
  - html 为字符串时用 HtmlCleaner + DomSerializer 转 W3C DOM，再用 javax.xml.xpath.XPathFactory 求值
  - type 不识别时静默按 string
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `type` | node / nodeset / number / boolean（小写比较）；其它（含默认 string）按字符串 |

- 依赖的平台 / 第三方设施：`HtmlCleaner`、`DomSerializer`、`javax.xml.xpath`

<a id="api-xpathArray"></a>

### `xpathArray`（L3400）

- 签名：`xpathArray(html, exp)`　返回类型：JSON　alias：`xpa`
- 语义：(html, exp)：NODESET 逐个取节点值组成数组；元素节点为 null（仅对属性/text() 表达式有意义）
- 返回：JSON：每个节点的 getNodeValue() 组成的数组
- 细节：
  - 同 xpath 建 DOM，按 NODESET 求值
  - 元素节点的取值为 null（只对属性 / text() 类表达式有意义）

<a id="g06"></a>

## G06 存储变量（15）

[`getVar`](#api-getVar) [`getMyVar`](#api-getMyVar) [`putMyVar`](#api-putMyVar) [`listMyVarKeys`](#api-listMyVarKeys) [`clearMyVar`](#api-clearMyVar) [`putVar`](#api-putVar) [`clearVar`](#api-clearVar) [`putVar2`](#api-putVar2) [`getItem`](#api-getItem) [`clearItem`](#api-clearItem) [`setItem`](#api-setItem) [`setPublicItem`](#api-setPublicItem) [`getPublicItem`](#api-getPublicItem) [`clearPublicItem`](#api-clearPublicItem) [`cacheCode0`](#api-cacheCode0)

<a id="api-getVar"></a>

### `getVar`（L950）

- 签名：`getVar(o, defaultVal)`　返回类型：STRING
- 语义：(key, defaultVal='')：读进程内 varMap；key 非字符串返回 defaultVal
- 返回：STRING：值或 defaultVal（未传时 ''）
- 细节：
  - 读 JSEngine 单例的内存 varMap（HashMap，L206）；无持久化、无过期
  - key 非字符串直接返回 defaultVal
  - Timber.d 会把值打进日志

<a id="api-getMyVar"></a>

### `getMyVar`（L979）

- 签名：`getMyVar(o, defaultVal)`　返回类型：STRING
- 语义：(key, defaultVal)：key 拼成「<规则标题>@」+key 后走 getVar；key 非字符串返回 ''（不是 defaultVal）
- 返回：STRING：值或 defaultVal；key 非字符串时 ''
- 细节：
  - key 拼成「<规则标题>@」+key 后走 getVar；规则标题由 MY_TICKET 经 ticketMap 反查
  - 与 getVar 同一个 varMap，同样不持久
  - o 非字符串时返回 ''（不是 defaultVal）

<a id="api-putMyVar"></a>

### `putMyVar`（L989）

- 签名：`putMyVar(o, o2)`　返回类型：VOID
- 语义：(key, value)：写 varMap；值非字符串 JSON 化；进程内，不持久
- 返回：无
- 细节：
  - putVar2('<规则标题>@'+key, value)；key 非字符串或为空时静默忽略；进程内，不持久

<a id="api-listMyVarKeys"></a>

### `listMyVarKeys`（L998）

- 签名：`listMyVarKeys()`　返回类型：JSON
- 语义：varMap 中以「<规则标题>@」开头的键，去掉前缀后的 JSON 数组
- 返回：JSON：去掉前缀后的键名数组
- 细节：
  - 过滤 varMap.keySet() 中以「<规则标题>@」开头的键，取 split('@')[1]
  - 键里含多个 @ 时只取第二段

<a id="api-clearMyVar"></a>

### `clearMyVar`（L1019）

- 签名：`clearMyVar(o)`　返回类型：VOID
- 语义：移除 varMap 中「<规则标题>@」+key
- 返回：无
- 细节：
  - varMap.remove('<规则标题>@'+key)

<a id="api-putVar"></a>

### `putVar`（L1039）

- 签名：`putVar(o, o2)`　返回类型：VOID
- 语义：(key, value) 或 ({key, value})：值非字符串自动 JSON 化；形态不符静默忽略
- 返回：无
- 细节：
  - o2 非 null/undefined 且 o 是 String → putVar2(o, o2)
  - o 是 {key, value} 对象时按单参形态写入
  - 其它形态静默丢弃

<a id="api-clearVar"></a>

### `clearVar`（L1054）

- 签名：`clearVar(o)`　返回类型：VOID
- 语义：移除 key；非字符串忽略
- 返回：无
- 细节：
  - varMap.remove(key)；非字符串忽略

<a id="api-putVar2"></a>

### `putVar2`（L1077）

- 签名：`putVar2(o1, o2)`　返回类型：VOID
- 语义：(key, value)：值非字符串自动 JSON 化；key 为空串直接返回
- 返回：无
- 细节：
  - o1 必须是 String；o2 非字符串则 JSON 序列化；o1 为空串直接返回
  - varMap 是普通 HashMap，非并发安全

<a id="api-getItem"></a>

### `getItem`（L2864）

- 签名：`getItem(key, def)`　返回类型：STRING
- 语义：(key, def)：读当前规则 storage（JSON 对象，持久）；key 不存在返回 def；规则记录不存在返回 ''（不是 def）；值只能是字符串
- 返回：STRING：值或 def
- 细节：
  - 按规则标题查 ArticleListRule，解析其 storage 列（JSON 对象串）
  - 规则记录不存在时返回 ''（不是 def）；key 不存在才返回 def
  - 值只能是字符串（对象要先 JSON.stringify）

<a id="api-clearItem"></a>

### `clearItem`（L2882）

- 签名：`clearItem(key)`　返回类型：VOID
- 语义：从当前规则 storage 移除 key；不存在静默成功
- 返回：无
- 细节：
  - storage 为空直接 return；否则 remove(key) 回写并 save，post RuleModifiedEvent
  - storage 不是合法 JSON 时抛 fastjson 异常

<a id="api-setItem"></a>

### `setItem`（L2900）

- 签名：`setItem(key, v)`　返回类型：VOID
- 语义：(key, v)：写当前规则 storage；整份 >1MB 或单值/键 >512KB 抛异常；规则不存在静默不写
- 返回：无
- 细节：
  - 整份 storage >1MB 抛「私有存储内容过大（1MB）…」；单值或 key >512KB 抛「内容过大（512K）…」
  - 通过后 put 并 save，post RuleModifiedEvent；规则不存在时静默不写

<a id="api-setPublicItem"></a>

### `setPublicItem`（L2905）

- 签名：`setPublicItem(key, v)`　返回类型：VOID
- 语义：(key, v)：全局 JSON 文件整体读改写；无大小限制
- 返回：无
- 细节：
  - 读写 <root>/rules/_item00.json（全局共享，所有规则同一命名空间），synchronized 整体读改写；值仅字符串；无大小限制

<a id="api-getPublicItem"></a>

### `getPublicItem`（L2921）

- 签名：`getPublicItem(key, v)`　返回类型：STRING
- 语义：(key, def)：键不存在返回 def
- 返回：STRING：值或默认值
- 细节：
  - 读 _item00.json；键不存在 / 文件为空时返回默认值

<a id="api-clearPublicItem"></a>

### `clearPublicItem`（L2939）

- 签名：`clearPublicItem(key)`　返回类型：VOID
- 语义：移除 key；不存在静默成功
- 返回：无
- 细节：
  - 从 _item00.json 移除 key 并回写；键不存在静默成功

<a id="api-cacheCode0"></a>

### `cacheCode0`（L3439）

- 签名：`cacheCode0(code)`　返回类型：VOID
- 语义：code 非空时广播 CacheCode(code) 事件，缓存 JS 代码
- 返回：无
- 细节：
  - code 非空时 EventBus 发 CacheCode(code)
- 依赖的平台 / 第三方设施：`EventBus`

<a id="g07"></a>

## G07 文件（13）

[`saveImage`](#api-saveImage) [`fileExist`](#api-fileExist) [`closeMe`](#api-closeMe) [`writeFile`](#api-writeFile) [`writeHexFile`](#api-writeHexFile) [`getPath`](#api-getPath) [`saveFile`](#api-saveFile) [`readFile`](#api-readFile) [`deleteFile`](#api-deleteFile) [`downloadFile`](#api-downloadFile) [`createQRCode`](#api-createQRCode) [`createQRCodeToFile`](#api-createQRCodeToFile) [`copyFiles`](#api-copyFiles)

<a id="api-saveImage"></a>

### `saveImage`（L1915）

- 签名：`saveImage(url, path)`　返回类型：VOID
- 语义：(url, path)：下载图片写到 getFilePath(path)；无完成/失败回调
- 返回：无
- 细节：
  - FileUtil.getFilePath(path) 解析真实路径，null 直接返回；ImgUtil.downloadImgByGlide 下载落盘；无完成 / 失败回调

<a id="api-fileExist"></a>

### `fileExist`（L1926）

- 签名：`fileExist(path)`　返回类型：BOOL　alias：`exist`
- 语义：(path)：path 不含分隔符时检查 <root>/rules/files/<规则标题>/<path>；否则按 getFilePath 解析后判断存在
- 返回：BOOL
- 细节：
  - path 为空 / undefined → false
  - 规则标题非空且 path 不含分隔符 → 检查 <filesDir>/rules/files/<规则标题>/<path>
  - 否则 FileUtil.getExistFilePath(path) != null

<a id="api-closeMe"></a>

### `closeMe`（L2400）

- 签名：`closeMe(obj)`　返回类型：VOID
- 语义：(obj)：obj 是 fetch({inputStream:true}) 返回的流对象时关闭它；其它类型静默忽略
- 返回：无
- 细节：
  - obj 是 fetch(url, {inputStream:true, withHeaders:true}) 返回的 InputStream；调用 close()
  - 非 InputStream 静默忽略；不 close 会泄漏连接

<a id="api-writeFile"></a>

### `writeFile`（L2539）

- 签名：`writeFile(filePath, content, mode=1)`　返回类型：VOID
- 语义：(filePath, content, mode=1)：明文写（覆盖）；黑名单扩展名 .zip/.db/.apk/.mp4/.png/.jpg 与 /backup/ 路径静默拦截
- 返回：无
- 细节：
  - 明文写（覆盖）；路径落在 rules/files 根目录或 rules/js 时被静默拦截
  - 黑名单扩展名 .zip/.db/.apk/.mp4/.png/.jpg 与含 /backup/ 的路径禁写；所有拦截都是静默失败

<a id="api-writeHexFile"></a>

### `writeHexFile`（L2544）

- 签名：`writeHexFile(filePath, content)`　返回类型：VOID
- 语义：(filePath, hexContent)：hex 转字节写二进制；hex 非法静默不写
- 返回：无
- 细节：
  - 路径在 filesDir 或 jsDir 内直接返回；否则 hex 转字节写二进制；hex 非法静默不写；没有扩展名黑名单

<a id="api-getPath"></a>

### `getPath`（L2554）

- 签名：`getPath(filePath)`　返回类型：STRING
- 语义：hiker://files/x → 'file://<root>/x'；file://x → 'file://x'；其它原样拼 file://；不检查存在
- 返回：STRING：'file://' + 解析后的路径
- 细节：
  - hiker://files/x → <root>/x（root = getExternalFilesDir(DIRECTORY_DOCUMENTS)）
  - file://x → x；其它字符串原样返回
  - 不检查文件是否存在

<a id="api-saveFile"></a>

### `saveFile`（L2566）

- 签名：`saveFile(filePath, content, mode=1)`　返回类型：VOID
- 语义：(filePath, content, mode=1)：hiker://files/ 前缀或含分隔符 → 明文直写；纯文件名 → 写 <root>/rules/files/<规则标题>/<名>，mode==1 时 AES 加密（密钥存规则 storage 的 'i--' 键，首次自动生成）
- 返回：无
- 细节：
  - hiker://files/ 前缀 → 明文直写映射路径
  - 否则写到 <root>/rules/files/<规则标题>/<filePath 最后一段>
  - 规则标题非空时 mode==1 走 AES 加密（密钥存规则 storage 的 i-- 键，首次写入时生成时间戳密钥），mode!=1 明文
  - 扩展名黑名单在所有分支之前统一判断

<a id="api-readFile"></a>

### `readFile`（L2576）

- 签名：`readFile(filePath, mode=1)`　返回类型：STRING
- 语义：(filePath, mode=1)：含分隔符 → 明文读；纯文件名 → 读规则目录同名文件，mode==1 时 AES 解密；不存在/黑名单返回 ''
- 返回：STRING：文件内容；不存在 / 黑名单 / 解密失败为 ''
- 细节：
  - 含分隔符 → 明文读（rules/files 根内或黑名单路径返回 ''）
  - 纯文件名 → 读规则目录同名文件，mode==1 且密钥存在时 AES 解密；charset 自动探测，.js/.json 直接读

<a id="api-deleteFile"></a>

### `deleteFile`（L2585）

- 签名：`deleteFile(filePath)`　返回类型：VOID
- 语义：(filePath)：删 getFilePath(filePath)，并且总是再删规则目录下的同名文件（存在才删）
- 返回：无
- 细节：
  - 含分隔符时删 getFilePath(str)（存在才删），并且总是再删规则目录下的同名文件
  - 没有黑名单保护，可删任意 file:// / 绝对路径文件

<a id="api-downloadFile"></a>

### `downloadFile`（L3012）

- 签名：`downloadFile(u, p, headers)`　返回类型：VOID
- 语义：(u, p, headers)：同步下载到 getFilePath(p)；hiker://files/ 或 file:// 源直接本地复制；失败抛「下载文件失败：…」
- 返回：无
- 细节：
  - 同步 CodeUtil.downloadSync(u, getFilePath(p), headers)
  - u 以 hiker://files/ 或 file:// 开头时直接本地复制（同路径跳过）
  - 失败抛 Exception('下载文件失败：' + 消息)

<a id="api-createQRCode"></a>

### `createQRCode`（L3831）

- 签名：`createQRCode(text, arg1)`　返回类型：VOID
- 语义：(text, direct=true)：true 且 text 非空 → 直接生成二维码弹窗展示；false 或 text 为空 → 先弹输入框再生成
- 返回：无
- 细节：
  - text 为空时置 ''
  - 第二个参数为 true（默认）且 text 非空 → 直接生成边长「屏幕短边 / 3 * 2」的二维码并弹窗展示
  - 为 false 或 text 为空 → 先弹输入框（预填 text），确认后再生成
  - 第二个参数是唯一写了 @Parameter 但没写名字的位置

<a id="api-createQRCodeToFile"></a>

### `createQRCodeToFile`（L3883）

- 签名：`createQRCodeToFile(text)`　返回类型：STRING
- 语义：(text)：生成二维码写临时目录 <时间戳>.jpeg，返回 'file://<路径>'；内容空/失败返回 'toast://…'
- 返回：STRING：'file://<jpeg 绝对路径>'；内容空 / 失败为 'toast://…'
- 细节：
  - 同步生成二维码 Bitmap，写到临时缓存目录 <currentTimeMillis>.jpeg

<a id="api-copyFiles"></a>

### `copyFiles`（L4017）

- 签名：`copyFiles(p, p2)`　返回类型：Num
- 语义：(p, p2)：源 = MY_DIR 目录下的 p（不是绝对路径）；文件返回 1，目录递归复制返回条目数，失败 0；p2 以 / 结尾自动补源文件名
- 返回：Num：文件固定 1；目录为复制条目数；失败 0
- 细节：
  - 源 = new File(getFilePath(dirKey), p)：p 是相对 dirKey 基准目录的子路径，不能传绝对路径
  - p2 以 / 结尾时自动追加源文件名；目录递归复制

<a id="g08"></a>

## G08 UI 交互（44）

[`showLoading`](#api-showLoading) [`hideLoading`](#api-hideLoading) [`refreshX5WebView`](#api-refreshX5WebView) [`refreshVideoSource`](#api-refreshVideoSource) [`refreshX5Desc`](#api-refreshX5Desc) [`refreshPage`](#api-refreshPage) [`toast`](#api-toast) [`back`](#api-back) [`backToHome`](#api-backToHome) [`log`](#api-log) [`addListener`](#api-addListener) [`copy`](#api-copy) [`confirm`](#api-confirm) [`showSelectOptions`](#api-showSelectOptions) [`setPageTitle`](#api-setPageTitle) [`getPageTitle`](#api-getPageTitle) [`setPagePicUrl`](#api-setPagePicUrl) [`setPageParams`](#api-setPageParams) [`getUaObject`](#api-getUaObject) [`hasHomeSub`](#api-hasHomeSub) [`getHomeSub`](#api-getHomeSub) [`getPastes`](#api-getPastes) [`parsePaste`](#api-parsePaste) [`sharePaste`](#api-sharePaste) [`getLastRules`](#api-getLastRules) [`getRuleCount`](#api-getRuleCount) [`getAppVersion`](#api-getAppVersion) [`getColTypes`](#api-getColTypes) [`isLogin`](#api-isLogin) [`getCpuAbi`](#api-getCpuAbi) [`getSearchMode`](#api-getSearchMode) [`setSearchMode`](#api-setSearchMode) [`registerTask`](#api-registerTask) [`unRegisterTask`](#api-unRegisterTask) [`getPrivacyPasswordLen`](#api-getPrivacyPasswordLen) [`checkPrivacyPassword`](#api-checkPrivacyPassword) [`refreshVideoUrl`](#api-refreshVideoUrl) [`setPageReverse`](#api-setPageReverse) [`publishRule`](#api-publishRule) [`openAppIntent`](#api-openAppIntent) [`startQRScanPage`](#api-startQRScanPage) [`getCurrentActivity`](#api-getCurrentActivity) [`shareDirectory`](#api-shareDirectory) [`refreshReadData`](#api-refreshReadData)

<a id="api-showLoading"></a>

### `showLoading`（L1062）

- 签名：`showLoading(o)`　返回类型：VOID
- 语义：(text)：200ms 节流；text 非字符串不显示
- 返回：无
- 细节：
  - 200ms 节流；仅当 o 为 String 时 post LoadingEvent(text, true)

<a id="api-hideLoading"></a>

### `hideLoading`（L1072）

- 签名：`hideLoading()`　返回类型：VOID
- 语义：无条件关闭加载框
- 返回：无
- 细节：
  - 无条件 post LoadingEvent(null, false)；任何规则都能全局关掉 loading

<a id="api-refreshX5WebView"></a>

### `refreshX5WebView`（L1396）

- 签名：`refreshX5WebView(url)`　返回类型：VOID
- 语义：(url)：通知当前页内嵌 WebView 跳到 url
- 返回：无
- 细节：
  - post OnRefreshWebViewEvent(url)；非 String 会 ClassCastException

<a id="api-refreshVideoSource"></a>

### `refreshVideoSource`（L1401）

- 签名：`refreshVideoSource(url, headers)`　返回类型：VOID
- 语义：(url, headers)：通知播放器换源；headers 非对象时按空处理
- 返回：无
- 细节：
  - headers 为 JSONObject 时逐键 getString 收进 HashMap；post OnRefreshVideoUrlEvent(url, map)

<a id="api-refreshX5Desc"></a>

### `refreshX5Desc`（L1414）

- 签名：`refreshX5Desc(desc)`　返回类型：VOID
- 语义：(desc)：刷新内嵌网页的描述/高度区域
- 返回：无
- 细节：
  - post OnRefreshX5HeightEvent(desc)

<a id="api-refreshPage"></a>

### `refreshPage`（L1419）

- 签名：`refreshPage(scrollTop)`　返回类型：VOID　alias：`refresh`（**被 `setPageReverse` 覆盖**，见 [05 §0.2](./05-JS运行时与API规范.md)）
- 语义：(scrollTop=true)：200ms 节流；参数只按布尔处理（非布尔一律 true），表示刷新后是否回顶
- 返回：无
- 细节：
  - 参数名叫 scrollTop，但只按 Boolean 处理（null / undefined / 非 Boolean 一律 true），表示刷新后是否回顶
  - 200ms 节流后 post OnRefreshPageEvent(bool)

<a id="api-toast"></a>

### `toast`（L1427）

- 签名：`toast(str)`　返回类型：VOID
- 语义：(str)：200ms 节流；只接受字符串
- 返回：无
- 细节：
  - canTouchUI 200ms 节流；UI 线程 ToastMgr.shortBottomCenter
  - str 强转 String，不做类型检查

<a id="api-back"></a>

### `back`（L1438）

- 签名：`back(refreshPage)`　返回类型：VOID
- 语义：(refreshPage=true)：关闭当前页；布尔表示返回时是否刷新上一页（非布尔一律 true）
- 返回：无
- 细节：
  - post OnBackEvent(refreshPage 布尔, false)；非 Boolean 一律按 true

<a id="api-backToHome"></a>

### `backToHome`（L1444）

- 签名：`backToHome()`　返回类型：VOID
- 语义：回到小程序首页
- 返回：无
- 细节：
  - UI 线程执行 BackMainEvent.backToHomeNow(当前 Activity)

<a id="api-log"></a>

### `log`（L1475）

- 签名：`log(o)`　返回类型：VOID
- 语义：(o)：非字符串 JSON 化；格式「HH:mm:ss.SSS: [规则标题: ]内容」；仅调试日志开关开启时生效；保留最近 10000 条
- 返回：无
- 细节：
  - 仅当 traceLog（调试日志开关）开启时生效
  - 格式 'HH:mm:ss.SSS: [title: ]内容'；非 String 转 JSON
  - 追加进 logs 列表，超过 10000 条移除最早的

<a id="api-addListener"></a>

### `addListener`（L1525）

- 签名：`addListener(event, listener)`　返回类型：VOID　alias：`listen`
- 语义：(event, listener)：两个参数都必须是字符串；把（事件名, JS 代码串）登记到当前页面会话，可重复登记；不是全局事件总线
- 返回：无
- 细节：
  - 两个参数都必须是字符串；直接调当前回调的 onFindCallBack.onUpdate(event, listener)（不移除，可反复调用）
  - 不是通用 EventBus：事件怎么触发取决于各页面对 onUpdate 的实现
  - callbackKey 无效（页面已消费回调）时静默丢弃

<a id="api-copy"></a>

### `copy`（L1904）

- 签名：`copy(o)`　返回类型：VOID
- 语义：(text)：200ms 节流；空串/'undefined' 忽略
- 返回：无
- 细节：
  - 200ms 节流；空串 / 'undefined'（忽略大小写）直接返回；post CopyEvent(str)

<a id="api-confirm"></a>

### `confirm`（L2161）

- 签名：`confirm(ev)`　返回类型：VOID
- 语义：ev={title, content, confirm, cancel}：title/content 非空才弹；点确认/取消后分别执行对应 JS 代码串，返回值按 URL 打开（空/'hiker://empty' 不跳转）
- 返回：无
- 细节：
  - title/content 非空才弹
  - 点击按钮后在新线程 evalJS(getMyRule(rule) + 对应代码串)
  - 返回值非空且不是 'undefined' / 'hiker://empty' 时当作 url 打开
  - 回调回到 JS 的方式是「再 eval 一段 JS」，没有函数直调
  - 200ms 节流
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `title` | 标题 |
  | `content` | 正文 |
  | `confirm` | 点确认后执行的 JS 代码串 |
  | `cancel` | 点取消后执行的 JS 代码串 |


<a id="api-showSelectOptions"></a>

### `showSelectOptions`（L2171）

- 签名：`showSelectOptions(ev)`　返回类型：VOID
- 语义：ev={title, options, options2, js, col=3, selectedIndex, bottom}：弹选项列表；选中第 i 项后执行 getMyRule + MY_INDEX=i + ev.js（input=选中文本），返回值按 URL 打开
- 返回：无
- 细节：
  - options[0] 是对象数组时把 options 移名为 options2；没有 options/options2 时不弹
  - 选中第 i 项后 evalJS(getMyRule(rule) + MY_INDEX=i + js)，input = 选中项文本
  - 返回值按 url 打开
  - 200ms 节流
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `title` | 标题 |
  | `options` | 字符串列表 |
  | `options2` | SelectOption 列表（优先） |
  | `js` | 选中后执行的 JS 代码串 |
  | `col` | 列数，默认 3 |
  | `selectedIndex` | 默认 -1 |
  | `bottom` | true 底部弹出，否则居中 |


<a id="api-setPageTitle"></a>

### `setPageTitle`（L2676）

- 签名：`setPageTitle(title)`　返回类型：VOID
- 语义：(title)：广播 SetPageTitleEvent，所有前台页面更新标题；同脚本内 getPageTitle 立即可见
- 返回：无
- 细节：
  - EventBus 广播 SetPageTitleEvent(title)：所有注册且在前台的页面都响应
  - FilmListActivity 另会更新 ViewHistory / ViewCollection 里的标题

<a id="api-getPageTitle"></a>

### `getPageTitle`（L2681）

- 签名：`getPageTitle()`　返回类型：STRING
- 语义：返回当前页标题；标题为 null 时返回字符串 'null'
- 返回：STRING：当前前台 Activity 的标题；标题为 null 时返回字符串 'null'
- 细节：
  - 读 ActivityManager 记录的当前前台 Activity；与 MY_TICKET 无关

<a id="api-setPagePicUrl"></a>

### `setPagePicUrl`（L2686）

- 签名：`setPagePicUrl(title)`　返回类型：VOID
- 语义：(picUrl)：广播 SetPagePicEvent，页面更新收藏/历史记录的封面
- 返回：无
- 细节：
  - 形参名叫 title，实为图片 URL；广播 SetPagePicEvent，页面更新 ViewHistory / ViewCollection 的 pic_url

<a id="api-setPageParams"></a>

### `setPageParams`（L2696）

- 签名：`setPageParams(t)`　返回类型：VOID
- 语义：(t)：对象则 JSON 化，否则 toString；广播 SetPageParamsEvent 更新当前页参数
- 返回：无
- 细节：
  - 对象则 toJSONString，否则 toString；广播 SetPageParamsEvent 更新当前页参数

<a id="api-getUaObject"></a>

### `getUaObject`（L2784）

- 签名：`getUaObject()`　返回类型：STRING
- 语义：返回 JSON 串 {mobileUa, pcUa}；mobileUa 可被用户设置覆盖，默认值原文见 constants
- 返回：STRING：JSON 串 {mobileUa, pcUa}
- 细节：
  - mobileUa = SettingConfig.getMobileUA()：优先读用户设置 sysUa，缺省用 UAEnum.MOBILE 原文
  - pcUa = UAEnum.PC 原文
  - 两个默认值原文见本文件 constants.uaMobile / constants.uaPc

<a id="api-hasHomeSub"></a>

### `hasHomeSub`（L2792）

- 签名：`hasHomeSub(url)`　返回类型：BOOL
- 语义：(url)：订阅记录里存在 url 完全相同的条目则 true
- 返回：BOOL
- 细节：
  - url 为非空 String 时逐条比较 SubscribeRecord.getUrl() 是否 equals；空 / 非 String → false；精确匹配，不忽略尾斜杠和大小写

<a id="api-getHomeSub"></a>

### `getHomeSub`（L2813）

- 签名：`getHomeSub()`　返回类型：JSON
- 语义：订阅记录数组 JSON（title/url 等）；无订阅为 '[]'
- 返回：JSON：SubscribeRecord 数组；无订阅为 '[]'
- 细节：
  - LitePal BigTextDO 表 key=home_sub 的大文本

<a id="api-getPastes"></a>

### `getPastes`（L2818）

- 签名：`getPastes()`　返回类型：JSON
- 语义：返回可同步的云剪贴板名称数组（编译期常量判定的 6 项）
- 返回：JSON：可用云剪贴板名称数组
- 细节：
  - 遍历 Importer 枚举：getImporter() 非空且 canUseSync() 为真 → 加入。**实际返回 6 项**：云剪贴板2/5/6/7/9/10
  - 云剪贴板3、4 在枚举里但 getImporter() 返回 null（无实现类），被跳过；云剪贴板1 Pastebin 的 canUseSync() 是常量 false
  - **没有连通性探测**：canUseSync() 是编译期常量。2026-12-07 实测这 6 家里只有 3 家还能上传，复刻应按实测收敛，见 `docs/07` §5.5.7 与 `data/cloud-paste-probe.json`
  - 完整协议（导入器、canParse、上传/取回）见 `docs/07` §5.5。返回的是**枚举显示名**（`云剪贴板1` … `云剪贴板10`，没有 8）。另注意 getImporters() 用下标拼 `云剪贴板0`…`云剪贴板8`，与 getName() 不是同一套名字，且官方无调用者（死代码）

<a id="api-parsePaste"></a>

### `parsePaste`（L2823）

- 签名：`parsePaste(url)`　返回类型：STRING
- 语义：(url)：先切掉「小程序：」/「插件：」尾巴，再匹配导入器解析；返回规则文本或 'error:…'（找不到/地址为空）
- 返回：STRING：规则文本或 'error:…'
- 细节：
  - 先按「小程序：」「插件：」切掉尾巴，再遍历枚举里的 7 个实现（getImporter 非 null 且 canUseSync）找 canParse(url) 命中者执行 parseSync(url)
  - 无命中 'error:找不到可解析的云剪贴板'；空入参 'error:云剪贴板地址不能为空'
  - **解不了 Pasteme / Ubuntu / Pasteme2**：它们不在枚举里，只有 UI 的 RuleImporterManager.parse 才兜底
  - 解码链路与真样例见 `docs/07` §5.5；返回的是**口令文本**，还要交给 `checkAutoText` 才能导入。2026-12-07 实测 `pasteme.tyrantg.com` 可用。

<a id="api-sharePaste"></a>

### `sharePaste`（L2828）

- 签名：`sharePaste(content, paste)`　返回类型：STRING
- 语义：(content, paste='')：paste 缺省取第一个可用云剪贴板；HTTP 上传，返回分享链接或 'error:…'
- 返回：STRING：分享链接或 'error:…'
- 细节：
  - paste 为空 / 'null' / undefined 时取 getSyncableImporters()[0] —— 官方是 **云剪贴板2 NetCut**（实测仍可用，默认路径不会失败）
  - paste 名必须与 getName() 的显示名完全一致，否则 'error:找不到对应的云剪贴板'；云剪贴板3、4 没有实现类，传了也是这个错误
  - 九家的上传协议见 `docs/07` §5.5.2；实测可上传的集合见 §5.5.7；失败按各家原文返回 `'error:…'`。

<a id="api-getLastRules"></a>

### `getLastRules`（L2837）

- 签名：`getLastRules(c)`　返回类型：JSON
- 语义：(c=12)：按最近使用时间倒序的规则数组（不含内置首页规则），c≤0 不限条数；c 类型不对返回 '[]'
- 返回：JSON：规则对象数组
- 细节：
  - LitePal 查 ArticleListRule：title != 内置首页规则名 and lastUseTime > 0，按 lastUseTime 降序；c>0 时 limit(c)
  - c 缺省 12（Integer/Double）；其它类型返回 '[]'；c≤0 不加 limit
  - 经 getShareFilter 序列化

<a id="api-getRuleCount"></a>

### `getRuleCount`（L2859）

- 签名：`getRuleCount()`　返回类型：STRING
- 语义：规则总数的十进制字符串（不是数字）
- 返回：STRING：规则总数的十进制字符串（不是数字）
- 细节：
  - LitePal.count(ArticleListRule.class)

<a id="api-getAppVersion"></a>

### `getAppVersion`（L2983）

- 签名：`getAppVersion()`　返回类型：Num
- 语义：versionCode 整数（构建号，不是版本名换算）；失败 0
- 返回：Num：versionCode（构建号整数）；失败 0
- 细节：
  - PackageManager.getPackageInfo(packageName, 0).versionCode；不是由版本名换算

<a id="api-getColTypes"></a>

### `getColTypes`（L2994）

- 签名：`getColTypes()`　返回类型：JSON
- 语义：返回 55 个 col_type 名的数组（57 个常量剔除 header、footer，声明序；完整列表见 constants.colTypesExported）
- 返回：JSON：55 个 col_type 名的数组（声明序）
- 细节：
  - ArticleColTypeEnum.getCodeArray()：全部枚举常量的 code 剔除 header、footer
  - 不含静态字段 custom；完整列表见本文件 constants.colTypes

<a id="api-isLogin"></a>

### `isLogin`（L2999）

- 签名：`isLogin()`　返回类型：BOOL
- 语义：恒返回 true（8.83 即如此，不做任何判断）
- 返回：BOOL
- 细节：
  - 直接 return Boolean.TRUE.toString()，不判断任何状态（8.83 的兼容桩）

<a id="api-getCpuAbi"></a>

### `getCpuAbi`（L3446）

- 签名：`getCpuAbi()`　返回类型：STRING
- 语义：当前进程 ABI，如 arm64-v8a
- 返回：STRING：如 arm64-v8a
- 细节：
  - MoreSettingOfficer.getCpuAbi(app)

<a id="api-getSearchMode"></a>

### `getSearchMode`（L3451）

- 签名：`getSearchMode()`　返回类型：Num
- 语义：全局搜索模式 0/1（Num）
- 返回：Num：0 或 1
- 细节：
  - 读全局 SharedPreferences int smode（默认 0）

<a id="api-setSearchMode"></a>

### `setSearchMode`（L3456）

- 签名：`setSearchMode(mode=0)`　返回类型：VOID
- 语义：(mode=0)：只接受 0/1，其它一律存 0
- 返回：无
- 细节：
  - mode 默认 0；仅接受 0/1，其它一律存 0

<a id="api-registerTask"></a>

### `registerTask`（L3535）

- 签名：`registerTask(id, time=10000, js)`　返回类型：VOID
- 语义：(id, time=10000, js)：周期任务，每 time 毫秒执行一次（下限 500）；js 为代码串，以 input=id 执行；JS 抛异常则任务被移除；仅内存不持久
- 返回：无
- 细节：
  - time 毫秒，默认 10000，下限 500；周期执行（单 Timer 每 500ms 轮询，距上次执行超过 time 就再跑）
  - js 是代码字符串，经 evalJS(js, id) 执行（input = 任务 id）
  - id 为空 / 'null' / undefined 时自动生成 UUID；按「当前 Activity hashCode」分桶
  - 不持久化；JS 抛异常会把任务 removeById；Activity 退出可被 removeByActivity 清空

<a id="api-unRegisterTask"></a>

### `unRegisterTask`（L3559）

- 签名：`unRegisterTask(id)`　返回类型：VOID
- 语义：(id)：移除该 id 的任务
- 返回：无
- 细节：
  - schedulePool.removeById(id)：遍历所有 activity 桶移除；timer 为 null 或无任务时忽略

<a id="api-getPrivacyPasswordLen"></a>

### `getPrivacyPasswordLen`（L3621）

- 签名：`getPrivacyPasswordLen()`　返回类型：Num
- 语义：隐私密码长度；未设置返回 0
- 返回：Num：隐私密码长度；未设置 0
- 细节：
  - 读 PreferenceMgr 字符串 ppwd（明文存储）

<a id="api-checkPrivacyPassword"></a>

### `checkPrivacyPassword`（L3630）

- 签名：`checkPrivacyPassword(p)`　返回类型：BOOL
- 语义：(p)：与设置的隐私密码比对；成功则置「隐私模式已解锁」并关闭标题为「秘密空间」的页面；p 等于生物识别占位串时恒 false
- 返回：BOOL
- 细节：
  - p 等于 MoreSettingOfficer.BiometricPlaceholder（生物识别占位串）时恒 false
  - 否则与 PreferenceMgr 的 ppwd 明文比对
  - 成功则置 SettingConfig.privacyModeUnlocked=true，并在 UI 线程关闭标题为「秘密空间」的页面

<a id="api-refreshVideoUrl"></a>

### `refreshVideoUrl`（L3719）

- 签名：`refreshVideoUrl(c, r)`　返回类型：VOID
- 语义：(c, r=true)：通知播放页刷新播放数据/换源；无播放页时静默丢弃
- 返回：无
- 细节：
  - c 为字符串或对象（转 JSON 字符串），r 为布尔默认 true；仅当 EventBus 有 PlayDataUpdateEvent 订阅者时 post

<a id="api-setPageReverse"></a>

### `setPageReverse`（L3735）

- 签名：`setPageReverse(reverse)`　返回类型：VOID　alias：`refresh`
- 语义：(reverse=true)：广播 OnReversePageEvent，列表页倒序显示；非布尔一律 true。它的 alias `refresh` 覆盖了 refreshPage 的同名 alias
- 返回：无
- 细节：
  - post OnReversePageEvent(bool)，列表页倒序显示；默认 true
  - 它的 alias refresh 覆盖了 refreshPage 的同名 alias

<a id="api-publishRule"></a>

### `publishRule`（L3741）

- 签名：`publishRule(c)`　返回类型：VOID
- 语义：(c)：确认框 → 执行用户配置的「提交云仓库 JS」（注入 MY_RULE=c、MY_ACCOUNT、MY_PASSWORD）；返回串含 success/成功/完成 即成功并 toast
- 返回：无
- 细节：
  - 规则名空直接返回；UI 线程确认框「小程序X想要提交上传规则或口令到云仓库」
  - 取用户配置的「提交云仓库 JS 规则」（PublishCodeEditActivity，BigTextDO PUBLISH_CODE_KEY）
  - 后台 evalJS：MY_RULE=c 序列化、MY_ACCOUNT / MY_PASSWORD=发布账号、该 JS 自行 POST 到任意仓库
  - 没有硬编码的上传接口 URL；返回串含 success / 成功 / 完成 即成功并 toast；未配置发布规则时弹引导

<a id="api-openAppIntent"></a>

### `openAppIntent`（L3760）

- 签名：`openAppIntent(p, a, param)`　返回类型：BOOL
- 语义：(包名, 组件类名, param)：action 固定 VIEW；param.intentData→setData，其余 putExtra；先弹确认框（≤1 分钟）；未安装/异常/拒绝返回 false
- 返回：BOOL：是否成功 startActivity
- 细节：
  - 规则名空或 canTouchUI 1000ms 限流不过 → 'false'
  - UI 线程弹确认框（不可点外部取消），等待 ≤1 分钟
  - 已安装时按 param 填充：intentData → setData(Uri)，其余按 Integer/Double/Boolean/String putExtra
  - flags 268468224；未安装 / 异常 / 用户拒绝均返回 false
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `p` | 包名 |
  | `a` | 组件类名（不是 action；action 固定 ACTION_VIEW） |
  | `param` | {intentData: Uri 字符串, …其余按类型 putExtra} |


<a id="api-startQRScanPage"></a>

### `startQRScanPage`（L3908）

- 签名：`startQRScanPage()`　返回类型：VOID
- 语义：拉起扫码页；无相机权限 toast「没有相机权限！」；已在扫码页则直接返回；扫码结果不经本 API 返回
- 返回：无
- 细节：
  - MyCaptureActivity 已在栈中时直接返回
  - UI 线程申请相机权限，授权后 startActivityForResult(MyCaptureActivity)
  - 拒绝时 toast「没有相机权限！」
  - 扫码结果靠 onActivityResult，JS 拿不到

<a id="api-getCurrentActivity"></a>

### `getCurrentActivity`（L3949）

- 签名：`getCurrentActivity()`　返回类型：OBJECT
- 语义：返回页面上下文对象：Android 上是通向真实 FlutterActivity 的反射代理，其余平台是同签名 shim；规则据此调 runOnUiThread/finish 等
- 返回：OBJECT：Android Activity 对象
- 细节：
  - 从 ActivityManager 栈顶向下找第一个非暂停的 FilmListActivity / RuleWindowActivity / MainActivity；全不中则 getCurrentActivity()
  - 可移植性：规则若透过它访问海阔自己的类（com.example.hikerview.*），其它宿主无法提供

<a id="api-shareDirectory"></a>

### `shareDirectory`（L3966）

- 签名：`shareDirectory(p, p2)`　返回类型：VOID
- 语义：(dir, zipName='')：把目录一级文件打成 _cache/<目录名>.hk合集.zip 后系统分享
- 返回：无
- 细节：
  - getFilePath(p) 须存在且为目录（否则 toast）
  - 列出一级文件的绝对路径，打成 <root>/_cache/<目录名>.hk合集.zip（或 p2），先删同名旧包，再系统分享
  - 只压一层文件

<a id="api-refreshReadData"></a>

### `refreshReadData`（L4053）

- 签名：`refreshReadData(p)`　返回类型：VOID
- 语义：(p)：p 为 CommonReadPageData 结构对象，通知阅读页刷新正文；字段名不匹配抛异常
- 返回：无
- 细节：
  - JSON.parseObject(json, CommonReadPageData.class) 后直接 post；字段名不匹配抛异常

<a id="g09"></a>

## G09 加密编码（15）

[`decodeStr`](#api-decodeStr) [`encodeStr`](#api-encodeStr) [`base64Decode`](#api-base64Decode) [`base64Encode`](#api-base64Encode) [`aesDecode`](#api-aesDecode) [`getCryptoJS`](#api-getCryptoJS) [`aesEncode`](#api-aesEncode) [`rsaEncrypt`](#api-rsaEncrypt) [`rsaDecrypt`](#api-rsaDecrypt) [`evalPrivateJS`](#api-evalPrivateJS) [`hexToBytes`](#api-hexToBytes) [`hexToBase64`](#api-hexToBase64) [`md5`](#api-md5) [`getPrivateJS`](#api-getPrivateJS) [`justTestSign`](#api-justTestSign)

<a id="api-decodeStr"></a>

### `decodeStr`（L1093）

- 签名：`decodeStr(o1, o2=UTF-8)`　返回类型：STRING
- 语义：(o1, o2='UTF-8')：URL 解码；先把孤立 % 补成 %25、+ 换成 %2B（即不把 + 当空格）；charset 非法返回原串；参数非字符串返回 ''
- 返回：STRING：URL 解码结果；参数非字符串返回 ''
- 细节：
  - HttpParser.decodeUrl：先把孤立的 % 补成 %25、+ 替换为 %2B，再 URLDecoder.decode(str, charset)
  - + 不会被还原成空格
  - charset 非法时返回原串
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `o1` | 待解码串 |
  | `o2` | 字符集，默认 UTF-8 |


<a id="api-encodeStr"></a>

### `encodeStr`（L1109）

- 签名：`encodeStr(o1, o2=UTF-8)`　返回类型：STRING
- 语义：(o1, o2='UTF-8')：URL 编码；charset 为空/UTF-8/'*' 时原样返回（默认参数下是恒等），其它 charset 才编码（空格变 +）
- 返回：STRING：URL 编码结果；参数非字符串返回 ''
- 细节：
  - HttpParser.encodeUrl：charset 为空、UTF-8（忽略大小写）或 '*' 时原样返回不编码
  - 即默认参数下是恒等函数；想真编码须传其它 charset（如 GBK）
  - 真编码时 URLEncoder 会把空格变成 +
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `o1` | 待编码串 |
  | `o2` | 字符集，默认 UTF-8 |


<a id="api-base64Decode"></a>

### `base64Decode`（L1125）

- 签名：`base64Decode(o1)`　返回类型：STRING
- 语义：(s)：标准 base64 解码为字符串；非法 base64 抛异常；非字符串返回 ''
- 返回：STRING：解码后的字符串；非 String 入参返回 ''
- 细节：
  - android.util.Base64.decode(str, 2)（NO_WRAP）后按平台默认字符集 new String
  - 非法 base64 抛 IllegalArgumentException（未被吞）

<a id="api-base64Encode"></a>

### `base64Encode`（L1134）

- 签名：`base64Encode(o1)`　返回类型：STRING
- 语义：(s)：UTF-8 字节 → 不换行的标准 base64；非字符串返回 ''
- 返回：STRING：不换行的标准 base64；非 String 入参返回 ''
- 细节：
  - str.getBytes() 后 Base64.encode(bytes, 2)

<a id="api-aesDecode"></a>

### `aesDecode`（L1143）

- 签名：`aesDecode(o1, o2)`　返回类型：STRING
- 语义：(key, base64 密文)：AES/ECB/PKCS5Padding，key 右补 '0' 到 32 字节；解密失败返回 null；参数非字符串返回 ''
- 返回：STRING：明文；解密失败返回 null；参数非字符串返回 ''
- 细节：
  - AesUtil.decrypt：AES/ECB/PKCS5Padding，无 IV
  - key 不足 32 字符时右侧补 '0' 到 32 字节（AES-256）；超 32 字节会抛异常 → 返回 null
  - 输入 Base64（NO_WRAP），输出 UTF-8
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `o1` | key（字符串） |
  | `o2` | base64 密文 |


<a id="api-getCryptoJS"></a>

### `getCryptoJS`（L1156）

- 签名：`getCryptoJS()`　返回类型：STRING
- 语义：返回 assets 里 aes.js（CryptoJS）的源码文本
- 返回：STRING：assets 里 aes.js（CryptoJS）的源码文本；读失败为 ''
- 细节：
  - FilesInAppUtil.getAssetsString(context, 'aes.js')

<a id="api-aesEncode"></a>

### `aesEncode`（L1165）

- 签名：`aesEncode(o1, o2)`　返回类型：STRING
- 语义：(key, 明文)：同上算法，返回 base64 密文；失败返回 null；参数非字符串返回 ''
- 返回：STRING：base64 密文；加密异常返回 null；参数非字符串返回 ''
- 细节：
  - AesUtil.encrypt：算法同 aesDecode；明文按 UTF-8 取字节，输出 Base64（NO_WRAP）
  - 没有默认 key；固定密钥 hk6666666109 只用于 getPrivateJS / evalPrivateJS
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `o1` | key（字符串） |
  | `o2` | 明文 |


<a id="api-rsaEncrypt"></a>

### `rsaEncrypt`（L1182）

- 签名：`rsaEncrypt(data, key, options)`　返回类型：STRING
- 语义：(data, key, options)：options={config, type, long, block}，默认 RSA/ECB/PKCS1Padding、type=1（公钥）；key 为裸 base64 DER（X509 公钥/PKCS8 私钥）；结果 base64；type 非法/异常返回 ''
- 返回：STRING：base64 密文；type 非法 / 异常 / 参数非字符串返回 ''
- 细节：
  - 密钥格式：裸 Base64 的 DER——公钥 X509EncodedKeySpec，私钥 PKCS8EncodedKeySpec；不支持 PEM 头尾
  - 任何异常被捕获返回 null / ''
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `config` | 自定义 Cipher transformation，默认 RSA/ECB/PKCS1Padding |
  | `type` | 1 = 用公钥（默认）；2 = 用私钥；其它直接返回空串 |
  | `long` | 1 = 整段一次 doFinal（默认）；非 1 = 分段循环 |
  | `block` | 分段时 true = 按模长动态计算（加密 modulusBytes-11、解密 modulusBytes），false = 固定 117/128（1024 位密钥）；默认 true |


<a id="api-rsaDecrypt"></a>

### `rsaDecrypt`（L1291）

- 签名：`rsaDecrypt(encryptBase64Data, key, options)`　返回类型：STRING
- 语义：(base64 密文, key, options)：同上；type=2 私钥解密、type=1 公钥解密，其它返回 ''
- 返回：STRING：明文；失败 ''
- 细节：
  - 与 rsaEncrypt 对称
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `config` | 同 rsaEncrypt |
  | `type` | 2 = 用私钥解密；1 = 用公钥解密；其它返回空串 |
  | `long` | 同 rsaEncrypt |
  | `block` | 同 rsaEncrypt |


<a id="api-evalPrivateJS"></a>

### `evalPrivateJS`（L3168）

- 签名：`evalPrivateJS(c)`　返回类型：OBJECT
- 语义：(c)：用固定密钥 hk6666666109 解密出 JS 源码并在调用方作用域求值，返回求值结果；解密失败得 undefined
- 返回：OBJECT：源码的求值结果
- 细节：
  - AesUtil.decrypt(AES_DEFAULT_KEY, c) 得明文源码，再以 evalKey 在调用方作用域求值
  - 解密失败 AesUtil 返回 null → 对 null 求值得 undefined，不报错
  - 「私有」只是混淆：密钥硬编码在客户端

<a id="api-hexToBytes"></a>

### `hexToBytes`（L3176）

- 签名：`hexToBytes(c)`　返回类型：OBJECT
- 语义：(hex)：返回 JS Uint8Array；遇到非 hex 字符截断；奇数长度丢弃最后一字符
- 返回：OBJECT：JS 的 Uint8Array
- 细节：
  - 在 JS 侧求值一段内嵌源码（MAP_HEX 表，双字符循环）构造 Uint8Array，不是 Java byte[]
  - 遇到非 hex 字符 break 后 slice 截断；奇数长度丢弃最后一个字符
  - 依赖宿主 JS 环境提供 Uint8Array

<a id="api-hexToBase64"></a>

### `hexToBase64`（L3184）

- 签名：`hexToBase64(c)`　返回类型：STRING
- 语义：(hex)：hex → 字节 → 标准 base64；奇数长度/非法字符抛异常
- 返回：STRING：标准 base64
- 细节：
  - StringUtil.hexToBytes 后 MyBase64.encodeToString(bytes, 2)（不换行）
  - 奇数长度 / 非法字符抛 NumberFormatException；空串有 NPE 风险

<a id="api-md5"></a>

### `md5`（L3369）

- 签名：`md5(c)`　返回类型：STRING
- 语义：(s)：32 位小写 hex；参数非字符串抛异常
- 返回：STRING：32 位小写 hex
- 细节：
  - 参数必须是字符串，否则抛异常

<a id="api-getPrivateJS"></a>

### `getPrivateJS`（L3374）

- 签名：`getPrivateJS(c)`　返回类型：STRING
- 语义：(c)：用固定密钥 hk6666666109 加密文本并返回（作者侧工具，与 evalPrivateJS 配对）
- 返回：STRING：AES 加密后的源码
- 细节：
  - AesUtil.encrypt(AES_DEFAULT_KEY, str)；AES_DEFAULT_KEY = 'hk6666666109'（L194）
  - 作者侧工具，与 evalPrivateJS 配对

<a id="api-justTestSign"></a>

### `justTestSign`（L3516）

- 签名：`justTestSign(appId, devId, userId)`　返回类型：STRING
- 语义：(appId, devId, userId)：对「appId:devId:userId:0」做 SHA256withECDSA（密钥首次生成后持久保存）；返回 <r||s 128 位 hex> + '01##04' + 公钥 SPKI DER hex
- 返回：STRING：<128 位 hex 的 r||s> + '01##04' + <公钥 SPKI 整体 DER hex>
- 细节：
  - 待签串 appId:devId:userId:0（固定后缀 :0）
  - 主路径 EcdsaSha256Kt.sign：AndroidKeyStore 别名 MY_ECDSA_KEY_PAIR 的 EC P-256 密钥，SHA256withECDSA
  - 签名 DER 转 hex 后取尾部 128 个 hex 字符（即裸 r||s）
  - 兜底路径用随机私钥（每次不同）
- 依赖的平台 / 第三方设施：`AndroidKeyStore`、`javax.crypto Signature`、`第三方 ecdsa 库`

<a id="g10"></a>

## G10 媒体（7）

[`cacheM3u8`](#api-cacheM3u8) [`fixM3u8`](#api-fixM3u8) [`batchCacheM3u8`](#api-batchCacheM3u8) [`png2Ts`](#api-png2Ts) [`proxyClearM3u8`](#api-proxyClearM3u8) [`isVideoOrMusic`](#api-isVideoOrMusic) [`initChaquopy`](#api-initChaquopy)

<a id="api-cacheM3u8"></a>

### `cacheM3u8`（L2312）

- 签名：`cacheM3u8(url, options, fileName=a)`　返回类型：STRING
- 语义：(url, options, fileName='a')：非 m3u8 链接原样返回；抓取索引，含 #EXT 才写入 _cache/<fileName>（fileName 为空或 'a' 时用 md5(url).m3u8）；返回 'file://<路径>##<原 url>'；只缓存索引，不下载分片
- 返回：STRING：'file://<本地路径>##<原 url>'；非 m3u8 / 抓取失败时原样返回 url
- 细节：
  - 非 m3u8 链接原样返回
  - 带 headers 同步抓取索引，内容含 #EXT 才写入 hiker://files/_cache/<fileName>
  - 只缓存索引，不下载分片
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `fileName` | 默认 'a' 是哨兵值：为空或 'a' 时改用 md5(url).m3u8 |


<a id="api-fixM3u8"></a>

### `fixM3u8`（L2321）

- 签名：`fixM3u8(url, content)`　返回类型：STRING
- 语义：(url, content)：纯文本处理，把分片行与 EXT-X-KEY/EXT-X-MAP 的 URI 补成绝对地址；url 非法抛异常
- 返回：STRING：修正后的 m3u8 文本
- 细节：
  - 按行处理：EXT-X-KEY / EXT-X-MAP 里的 URI=… 与相对路径分片行用 new URL(new URL(url), 行) 补成绝对地址
  - url 非法抛 MalformedURLException
  - 纯文本处理，无网络请求

<a id="api-batchCacheM3u8"></a>

### `batchCacheM3u8`（L2326）

- 签名：`batchCacheM3u8(params)`　返回类型：JSON　alias：`bcm`
- 语义：params=[{url, options}]：并发 min(16,n) 逐项 cacheM3u8（fileName=md5(url)+下标）；超时 n/16*10+10 秒后取消剩余；返回 JSON 数组串，未完成为 null
- 返回：JSON：每项为 cacheM3u8 同款结果；未完成为 null；params 非 JSONArray 时 '[]'
- 细节：
  - params 为 JSONArray，元素 {url, options}；线程池 min(n,16)
  - 每项 fileName = md5(url) + 下标 + '.m3u8'
  - 等待 n/16*10+10 秒后 cancelByTag 并 shutdownNow

<a id="api-png2Ts"></a>

### `png2Ts`（L3694）

- 签名：`png2Ts(c, headers)`　返回类型：VOID
- 语义：(c, headers)：c 为图片 URL 或本地路径；PNG 跳过 8 字节头、BMP 跳过 14 字节头，其余字节写成同名 .ts 并返回路径；非 PNG/BMP 原样返回；会先清空 _cache 目录
- 返回：STRING：.ts 路径；非 PNG/BMP 原样返回（注解标 VOID，但 JS 实际拿得到返回值）
- 细节：
  - c 为 PNG/BMP 的 http URL 或本地路径；http 地址先下载到 _cache/md5(url).<ext>（无扩展名按 png）
  - 按 MIME 判 PNG（跳过 8 字节文件头）或 BMP（跳过 14 字节头），把其余字节写成同名 .ts
  - 会先清空整个 _cache 目录

<a id="api-proxyClearM3u8"></a>

### `proxyClearM3u8`（L4061）

- 签名：`proxyClearM3u8(u, h, r)`　返回类型：STRING
- 语义：(u, h, r)：按规则表处理 m3u8（请求头取 h.headers 或 h.header；r 为空时用设置里的规则表），剔掉广告分片后写 _cache/md5(u).m3u8，返回 'file://<路径>##<原 u>'；处理不出内容时原样返回 u；u 为 undefined 返回 ''；不起代理（官方指令已核对）
- 返回：STRING：'file://<m3u8 路径>##<原始 u>'；没有规则命中或处理不出内容时原样返回 u；u 为 undefined 返回 ''
- 细节：
  - ✅ 按官方 APK 的 dex 指令核对（JSEngine.proxyClearM3u8 175 条指令官方与改造包逐指令相同；被改造包改掉的是下游 M3u8ClearUtil.getProxyContent，官方是 259 条指令）
  - r 转成 M3u8ClearAdRule 列表（字段 name / hosts / regex）；r 为 null 或空列表 → M3u8ClearUtil.getProxyContent(u, headers) 用静态规则表 rules（设置里的 m3u8 去广告规则：initRules → loadSub → JSON.parseArray）
  - getProxyContent(url, headers, rules)：先看 url 的查询参数 url——非空且含 .m3u8 就递归处理它，结果非空且含 #EXTM3U 则返回；否则 hosts = 主机名(url) + "," + 主机名(查询参数 url)（都小写并 trim，取不到为空串）
  - 按顺序遍历 rules，每条规则再遍历它的 hosts（规则没给 hosts 时相当于一条空串）：host 非空且不匹配就跳过。匹配 = hosts.contains(host) 或 hosts 整体 matches 正则 host，正则异常算不匹配。命中后用 HttpRequestUtil.getResponseString(url, headers) 取清单
  - 取到的 body 为空 → 返回它（于是调用方原样返回 u）；不含 #EXTM3U → 返回 ''；按行：遇到 #EXT-X-STREAM-INF 且后面还有行，就跟到第一个子清单（UriUtil.resolve）递归处理并直接返回它的结果——主清单只跟第一个变体，没有层数上限
  - 媒体清单每行：#EXT-X-KEY 行把 URI="…" 换成绝对地址；相对地址行换成绝对地址；其它 # 标签行与 http 开头的行原样保留；每行后面补 \n。最后 clean(结果, 该规则的 regex)
  - clean：regex 为空 → 原样。逐条 r：含 #EXTINF 的跳过（永远当不成数字）；含 #EXT-X-DISCONTINUITY 的跳过并记标记；其余 text.replaceAll(r, "")。有标记再 scan：按 #EXT-X-DISCONTINUITY…切段，分别求每段 #EXTINF 的时长和；每条 r 只要以「时长和的字符串」开头就删掉这一段，被删的段里有 #EXT-X-ENDLIST 就补回一行
  - 写文件：getFilePath('hiker://files/_cache/' + md5(u) + '.m3u8')，FileUtil.stringToFile
  - 官方没有 auto 规则、8 层上限、M3u8Enhancer.enhance、「含 #EXT-X-DISCONTINUITY 就不代理」的提前返回——都是改造包的
  - 处理过程里任何异常只打日志并返回 ''，于是调用方原样返回 u
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `h` | {headers:{…}} 或 {header:{…}}，作请求头 |
  | `r` | M3u8ClearAdRule 数组，每条 {name, hosts:[…], regex:[…]}；为空时用设置里的规则表 |

- 依赖的平台 / 第三方设施：`M3u8ClearUtil`、`M3u8ClearAdRule`、`HttpRequestUtil.getResponseString`、`exoplayer UriUtil.resolve`

<a id="api-isVideoOrMusic"></a>

### `isVideoOrMusic`（L4093）

- 签名：`isVideoOrMusic(u)`　返回类型：BOOL
- 语义：(u)：按 UrlDetector 规则表判定是否视频或音乐（见 notes 的 9 步顺序）
- 返回：BOOL
- 细节：
  - 判定顺序（UrlDetector）：
  - 1. 含 isVideo=true 或 isMusic=true → true；含 ignoreVideo=true 或 #ignoreMusic=true# → false
  - 2. x5Play:// 前缀、rtmp:// / rtsp://、含 video:// → true
  - 3. 含 @rule= / @lazyRule= → false
  - 4. 命中 .mp4.jp / .mp4.png / .avif → false
  - 5. videoRules（默认 .*\.mp4.*，!! 前缀取反，@domain= 限定域名）命中即定论
  - 6. blockUrls（.php?url=http、/?url=http）→ false；安装包后缀 → false
  - 7. 音乐后缀（.mp3 .wav .ogg .flac .m4a …）→ true
  - 8. 视频后缀（.mp4 .m3u8 .flv .avi .3gp mpeg .wmv .mov rmvb .dat .mkv qqBFdownload mime=video%2F =video_mp4，区分大小写各列）→ true
  - 9. 其余 false

<a id="api-initChaquopy"></a>

### `initChaquopy`（L4101）

- 签名：`initChaquopy(u)`　返回类型：VOID
- 语义：(u)：把 u 指向的 apk 复制为 <root>/chaquopy.apk 并把其 assets 挂进宿主；8.83 只做这两步，不启动 Python；异常被吞
- 返回：无
- 细节：
  - getFilePath(u)；若解析后不在应用根目录内、或路径含 /_cache/、_fileSelect_，先复制为 <root>/chaquopy.apk
  - 然后反射 AssetManager.addAssetPath(String)（setAccessible）把该 apk 的 assets 挂进主应用 AssetManager
  - 8.83 core 里没有任何 com.chaquo 引用：不初始化 Python 运行时
  - 异常整体吞掉
- 依赖的平台 / 第三方设施：`AssetManager 反射`

<a id="g11"></a>

## G11 模块加载（9）

[`syncExecute`](#api-syncExecute) [`batchExecute`](#api-batchExecute) [`requireDownload`](#api-requireDownload) [`loadJavaClass`](#api-loadJavaClass) [`findJavaClass`](#api-findJavaClass) [`require`](#api-require) [`deleteCache`](#api-deleteCache) [`requireCache`](#api-requireCache) [`fetchCache`](#api-fetchCache)

<a id="api-syncExecute"></a>

### `syncExecute`（L2007）

- 签名：`syncExecute(task)`　返回类型：OBJECT
- 语义：({func, param})：同步执行 func(param) 并原样返回其结果；无超时；func 缺失抛异常
- 返回：OBJECT：func 的返回值
- 细节：
  - task = {func: 函数, param: 值}（param 键特意不做深转换）
  - synchronized；在调用线程同步执行 func(param)；无超时、无独立线程
  - func 缺失会 NPE；异常原样抛回 JS

<a id="api-batchExecute"></a>

### `batchExecute`（L2027）

- 签名：`batchExecute(tasks, listener0, success=0)`　返回类型：VOID　alias：`be`
- 语义：tasks=[{func, param, id}], listener={func, param}, success=0：每任务结束调 listener(param, id, error, result)（成功失败都调）；listener 返回 'break' 或成功数达标则跳过剩余；阻塞到全部结束
- 返回：无
- 细节：
  - 并发线程池 min(size,16)；每个任务进入新的 Rhino Context 执行
  - 每个任务结束时都回调一次监听函数（成功失败都调，靠 error 参数区分）
  - 监听函数返回字符串 'break' 或成功数达到 success → 跳过剩余任务
  - 主线程 await(size/16*30 + 30 秒)，之后 cancelByTag + shutdownNow
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `tasks` | [{func: 函数, param: 可选, id: 可选}]（纯函数数组不行，必须包成对象） |
  | `listener0` | {func: 监听函数, param: 可选}；监听函数签名 listener(param, id, error, result) |
  | `success` | 成功任务数阈值，默认 0；<=0 或 >size 时取 size |


<a id="api-requireDownload"></a>

### `requireDownload`（L3004）

- 签名：`requireDownload(u, p, headers)`　返回类型：VOID
- 语义：(u, p, headers)：目标已存在则跳过，否则等同 downloadFile
- 返回：无
- 细节：
  - 目标文件已存在则直接返回不下载；否则转调 downloadFile
  - 只按存在性判断，不校验内容 / 版本

<a id="api-loadJavaClass"></a>

### `loadJavaClass`（L3076）

- 签名：`loadJavaClass(p, c, so)`　返回类型：OBJECT
- 语义：(p, c, so)：p 必须是本地 dex/jar 路径（http 开头直接返回 null）；c 缺省为 p；首次需授权弹窗（≤1 分钟，结果持久化）；返回类实例（无零参构造则返回类对象）；拒绝/超时返回 null
- 返回：OBJECT：类的实例（无零参构造 / 不可访问时返回类对象）；拒绝 / 超时 / p 为 http 时返回 null
- 细节：
  - 规则标题为空抛「获取规则失败」
  - 授权闸门 getAuth(ruleTitle, 'loadJavaClass')：DISAGREE → null；NONE → 弹 AuthBridgeEvent 并等待 ≤1 分钟
  - 授权结果持久化在规则 storage 的 _auth 键（AES，密钥 hk6666666109）
  - DexClassLoader，按路径缓存已创建的 ClassLoader
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `p` | 本地 dex/jar 文件路径（http 开头直接返回 null，须先 downloadFile） |
  | `c` | 类全名；为空（或 undefined 且 p 不以 .dex 结尾）时取 p |
  | `so` | 可选 so 库名：把 so 目录挂到 ClassLoader 的 nativeLibraryDirectories |

- 依赖的平台 / 第三方设施：`AuthBridgeEvent`、`DexClassLoader`、`EventBus`

<a id="api-findJavaClass"></a>

### `findJavaClass`（L3103）

- 签名：`findJavaClass(p, c, so)`　返回类型：OBJECT
- 语义：参数与授权流程同 loadJavaClass（共用授权记录），但返回类对象本身，不实例化
- 返回：OBJECT：类对象本身（不实例化）
- 细节：
  - 参数与授权流程同 loadJavaClass（共用同一授权记录），只是 findOnly=true
  - c 为空 / undefined 时一律取 c = p

<a id="api-require"></a>

### `require`（L3193）

- 签名：`require(c, options, v=0)`　返回类型：OBJECT
- 语义：(c, options, v=0)：c 须为 http(s)、hiker://files/、hiker://page/<标题>、hiker://assets/ 或 file://（相对路径抛异常）；缓存 <root>/libs/md5(url).js，仅当缓存版本 < v 才重拉；响应体是 HTML/XML 时保留旧缓存；在调用方作用域求值并返回结果；失败抛「获取远程依赖失败：…」
- 返回：OBJECT：依赖脚本在调用方作用域求值的结果
- 细节：
  - 缓存 <root>/libs/md5(url).js + md5(url).json（版本记录）；仅当缓存版本 < v 才重拉；v=0 且已有缓存则永不更新
  - 响应体以 <!DOCTYPE / <html / <?xml 开头或以 </html> / </rss> 结尾 → 视为非 JS，保留旧缓存不更新
  - gitee 仓库不可见 / 空 body 时静默保留旧缓存
  - 登记到 <root>/rules/files/<规则标题>/require.json（>100 条时清 7 天未用的）
  - 地址非 http/hiker/file → 抛「require地址必须为http地址：…」；拉取失败抛「获取远程依赖失败：…」
  - 规则里的 proxy 字段可改写 require 地址（旧串=>新串，按行多条）
  - c 是 `hiker://assets/<名>` 时同样过 HikerRuleUtil.getAssetsFileByHiker 的白名单（只有 home.js、beautify.js、crypto-java.js、wasm.js、translate/ 前缀、localmanager.txt），见 fetch 条目
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `c` | 依赖地址：http(s)、hiker://files/、hiker://page/<标题>、hiker://assets/、file://；相对路径抛异常 |
  | `options` | fetch 选项（headers/header、method、body、proxy 等），强制 withHeaders:true，只取 2xx 的 body |
  | `v` | 最低版本号（缓存失效阈值），默认 0；不是「返回源码还是执行」的开关 |


<a id="api-deleteCache"></a>

### `deleteCache`（L3198）

- 签名：`deleteCache(c=-1)`　返回类型：VOID
- 语义：(c='-1')：'-1' 清当前规则登记的全部依赖缓存；c 为 http 地址时删该地址缓存（先留 .bak）；非 http 抛异常
- 返回：无
- 细节：
  - c 为 '-1'（默认）→ 清当前规则 require.json 登记的全部依赖缓存并删登记表
  - c 为具体 http 地址 → 删 <root>/libs/md5(c).js（先留 .bak）与 md5(c).json
  - c 非 http 且非 '-1' 抛异常

<a id="api-requireCache"></a>

### `requireCache`（L3208）

- 签名：`requireCache(c, h, options, v=0)`　返回类型：OBJECT　alias：`rc`
- 语义：(c, h=24, options, v=0)：与 require 相同，另按 h 小时过期（非数字默认 24）；c 须 http 开头
- 返回：OBJECT：依赖脚本的求值结果
- 细节：
  - 与 require 同一套 require0 逻辑（useCache=true），另按 h 小时过期或版本更旧时重拉
  - 用 isJsCode 检查内容不是 HTML/RSS
  - 失败抛 Exception「获取远程依赖失败：…」
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `c` | 须 http 开头 |
  | `h` | 缓存时长（小时），非数字默认 24 |
  | `options` | 请求 headers 等 |
  | `v` | 最低版本号，默认 0 |


<a id="api-fetchCache"></a>

### `fetchCache`（L3238）

- 签名：`fetchCache(c, h, options, v=0)`　返回类型：STRING　alias：`fc`
- 语义：(c, h, options, v)：与 requireCache 同一套下载与缓存逻辑，但直接返回依赖源码字符串（不执行）；失败抛「获取远程依赖失败：…」
- 返回：STRING：依赖源码（不执行）
- 细节：
  - 与 requireCache 完全同一套逻辑，只是 useCache=false：不执行回调，直接返回拉到的代码文本
  - 仍会触发下载与缓存写盘

<a id="g12"></a>

## G12 系统集成（5）

[`buildWebDav`](#api-buildWebDav) [`registerDNS`](#api-registerDNS) [`addWebProxyRule`](#api-addWebProxyRule) [`removeWebProxyRule`](#api-removeWebProxyRule) [`refreshWebProxyRule`](#api-refreshWebProxyRule)

<a id="api-buildWebDav"></a>

### `buildWebDav`（L3426）

- 签名：`buildWebDav(url, user, pwd)`　返回类型：OBJECT
- 语义：(url, user, pwd)：返回 holder 对象，方法 list()→文件列表 JSON、download(name, path)→bool、upload(name, filePath)、child(name)→holder、makeDir(name)→holder、delete(name)；全部同步阻塞
- 返回：OBJECT：WebDavHolder
- 细节：
  - WebDavHolder.build(url, user, pwd)（自研 WebDavFile + HttpAuth，非 Sardine）
  - JS 可调方法：list() → 倒序文件列表 JSON（元素含 url / displayName / fileName / URLName / 下载直链 / modifyTime / isDirectory / time / timeText）
  - download(name, path) → boolean；upload(name, filePath)；child(name) → WebDavHolder；makeDir(name) → WebDavHolder；delete(name)
  - 所有方法都是同步阻塞网络调用

<a id="api-registerDNS"></a>

### `registerDNS`（L3494）

- 签名：`registerDNS(options)`　返回类型：VOID
- 语义：options={域名: DoH 地址}（值须为字符串）；先授权弹窗（≤1 分钟），同意后登记；对 host 精确或后缀匹配的请求改用该 DoH 解析；只影响小程序自己的 HTTP 链路
- 返回：无
- 细节：
  - 规则名空抛「获取规则失败」
  - 先查授权 getAuth(ruleTitle, 'registerDNS')：DISAGREE 直接返回；NONE 则弹 AuthBridgeEvent 等 ≤1 分钟
  - 同意后把 {host: dohUrl} 放进静态 autoDomain Map；getDohUrl(url) 按 host 精确或后缀匹配
  - 只影响使用 DoH builder 的请求链路，不是系统级 VPN
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `options` | {域名: DoH 地址}（值为字符串才收） |

- 依赖的平台 / 第三方设施：`AuthBridge`、`DohProvidersKt`、`EventBus`

<a id="api-addWebProxyRule"></a>

### `addWebProxyRule`（L3667）

- 签名：`addWebProxyRule(c)`　返回类型：VOID
- 语义：c={name, match, replace, force, requestHeaders, responseHeaders}（name、match 必填）：同名替换并落盘；用于网页资源替换/改请求响应头/重定向
- 返回：无
- 细节：
  - c 必须是 JSONObject，否则 RuntimeException「参数格式不对」
  - name 或 match 为空抛「name和match不能为空」
  - 同名替换并落盘规则文件；生效点是 WebView 的 shouldInterceptRequest（资源替换 / 改头 / 重定向）
- 参数对象里的键：

  | 键 | 含义 |
  |---|---|
  | `name` | 规则标识（必填） |
  | `match` | URL 匹配串（必填） |
  | `replace` | 替换内容 / URL |
  | `force` | boolean |
  | `requestHeaders` | Map<String,String>，改请求头 |
  | `responseHeaders` | List<BrowserProxyHeader>，改响应头 |


<a id="api-removeWebProxyRule"></a>

### `removeWebProxyRule`（L3680）

- 签名：`removeWebProxyRule(c)`　返回类型：VOID
- 语义：(name)：按名删除并落盘；无同名不报错
- 返回：无
- 细节：
  - c 为规则 name；空串抛「参数不能为空」；删除并保存；无同名不报错

<a id="api-refreshWebProxyRule"></a>

### `refreshWebProxyRule`（L3689）

- 签名：`refreshWebProxyRule()`　返回类型：VOID
- 语义：从磁盘重读规则文件覆盖内存规则
- 返回：无
- 细节：
  - 从磁盘规则文件重读 JSON 数组覆盖内存规则；文件损坏时静默失败

<a id="g13"></a>

## G13 文本与文档（5）

[`searchContains`](#api-searchContains) [`getEpubChapters`](#api-getEpubChapters) [`getEpubContent0`](#api-getEpubContent0) [`getEpubMetadata`](#api-getEpubMetadata) [`toCorrectJSONString`](#api-toCorrectJSONString)

<a id="api-searchContains"></a>

### `searchContains`（L3468）

- 签名：`searchContains(text, key, ignoreCase)`　返回类型：BOOL
- 语义：(text, key, ignoreCase)：text 空 false；key 空 true；key 按空格切分，多词要求按顺序依次出现（有序子串）
- 返回：BOOL
- 细节：
  - text 空 → false；key 空 → true；ignoreCase 时双方转小写
  - key 按空格切分，≥2 个词时要求按顺序依次出现（逐词 indexOf 并前移游标）；单词退化为 contains

<a id="api-getEpubChapters"></a>

### `getEpubChapters`（L3474）

- 签名：`getEpubChapters(path)`　返回类型：JSON
- 语义：(path)：章节表，每项 {title, url, index, startFragmentId, endFragmentId, nextUrl}；按 path 缓存
- 返回：JSON：BookChapter 数组，每项 {title, url, index, startFragmentId, endFragmentId, nextUrl}
- 细节：
  - EpubFile.getChapters：epublib 的 EpubReader.readEpubLazy 懒加载；路径变化时重建章节表
  - EpubFile 是全局单例缓存

<a id="api-getEpubContent0"></a>

### `getEpubContent0`（L3479）

- 签名：`getEpubContent0(path, url)`　返回类型：STRING
- 语义：(path, url)：url 对应章节的 HTML（outerHtml）；与下一章首段重复时只返回上半部分；找不到返回 ''
- 返回：STRING：章节 HTML（outerHtml）；找不到返回 ''
- 细节：
  - 按 url 在章节表中定位
  - 若正文文本长度 >10 且与下一章首段文本相同（跨章断点重复），只返回上半部分

<a id="api-getEpubMetadata"></a>

### `getEpubMetadata`（L3485）

- 签名：`getEpubMetadata(path)`　返回类型：JSON
- 语义：(path)：元数据 JSON（title/creator 等 dublin core 字段）；无元数据返回 'null'
- 返回：JSON：Metadata（title / creator 等 dublin core 字段）；无元数据返回 'null'
- 细节：
  - 清空 otherProperties 后序列化

<a id="api-toCorrectJSONString"></a>

### `toCorrectJSONString`（L3933）

- 签名：`toCorrectJSONString(text)`　返回类型：STRING
- 语义：(text)：容错解析对象文本后规范化输出；只接受对象（数组文本解析失败）；失败返回字面量 'null'
- 返回：STRING：规范化后的 JSON 字符串；解析失败返回字面量 'null'
- 细节：
  - fastjson2 parseObject 后 toJSONString（规范化压缩输出）
  - 只接受对象文本，数组文本会解析失败
  - undefined/null → null；空串 → ''

<a id="g14"></a>

## G14 JS 环境（2）

[`getJsPlugin`](#api-getJsPlugin) [`getJsLazyPlugin`](#api-getJsLazyPlugin)

<a id="api-getJsPlugin"></a>

### `getJsPlugin`（L934）

- 签名：`getJsPlugin()`　返回类型：STRING
- 语义：返回 Hikerurl.js 全文（首次读取后缓存）
- 返回：STRING：assets 里 Hikerurl.js 的全文；读失败为空串
- 细节：
  - 懒加载后缓存在实例字段 jsPlugin，运行期不重读
  - 由 getMyRule / evalJS / runScript 里的 eval(getJsPlugin()) 注入每个脚本作用域

<a id="api-getJsLazyPlugin"></a>

### `getJsLazyPlugin`（L942）

- 签名：`getJsLazyPlugin()`　返回类型：STRING
- 语义：返回 plugin.js 全文
- 返回：STRING：assets 里 plugin.js 的全文
- 细节：
  - 同 getJsPlugin，asset 为 plugin.js

## 常量（必须逐字一致）

| 键 | 值 |
|---|---|
| `uaMobile` | `Mozilla/5.0 (Linux; Android 15; 2407FRK8EC Build/AP3A.240617.008; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/128.0.6613.127 Mobile Safari/537.36` |
| `uaPc` | `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36` |
| `aesDefaultKey` | `hk6666666109` |

`getColTypes()` 导出的 55 个 col_type（声明序；57 个常量剔除 `header`、`footer`）：

```
text_1 text_2 text_3 text_4 text_5 text_center_1 movie_1 movie_2 movie_3
movie_1_left_pic movie_1_vertical_pic movie_1_vertical_pic_blur movie_3_marquee pic_1 pic_2 pic_3 pic_1_full pic_1_center
pic_3_square pic_1_card pic_2_card icon_1_search icon_2 icon_2_round icon_3_round_fill icon_3_fill icon_small_3
icon_4 icon_4_card icon_small_4 icon_round_4 icon_round_small_4 icon_5 icon_5_no_crop long_text rich_text
avatar text_icon x5_webview_single video line line_blank blank_block big_blank_block flex_button
scroll_button card_pic_2 card_pic_3 card_pic_3_center card_pic_1 card_pic_2_2 card_pic_2_2_left input big_big_blank_block
icon_1_left_pic
```

