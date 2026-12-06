# JS API 注册表（自动生成）

> 由 `tools/gen_api_doc.py` 从 `data/api-registry.json` + `data/api-semantics.json` 生成，勿手改。
> 逐条的返回结构 / 选项键 / 坑见 [`../docs/11-API语义详解.md`](../docs/11-API语义详解.md)。

共 **169** 个方法、**185** 个 JS 可见名、**14** 个组。

## G01 结果回传（9）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `getResCode` | `getResCode`、`getCode` | — | STRING | 返回 resCodeMap[CALLBACK_KEY]（页面原始响应体）；键不存在返回 null；脚本结束后该键被移除 | L914 |
| `setStrResult` | `setStrResult` | o | VOID | o 非 String → showErr(title+'---解析失败！请检查规则')；先移除回调再回调；回调内不能再 setResult | L1453 |
| `setLastChapterResult` | `setLastChapterResult` | o | VOID | 实现为直接调 setStrResult，语义完全相同 | L1501 |
| `setPreResult` | `setPreResult` | o | VOID | 仅 home 类有效（MY_TYPE 为 lastChapter/search 直接 return）；action=ARTICLE_LIST_PRE，不移除回调；之后必须再调一次正式 setResult | L1506 |
| `setResult` | `setResult` | o | VOID | 按 MY_TYPE 分派：lastChapter→setStrResult；search→search 回调；其余→home 回调。裸数组自动包成 {data:[]}；只生效一次（回调后移除）；此前调过 setPreResult 则为追加语义（ARTICLE_LIST_AFTER） | L1514 |
| `setHomeResult` | `setHomeResult` | o | VOID | MY_TYPE=='search' 走 search 回调，否则走 home 回调；其余同 setResult | L1538 |
| `setSearchResult` | `setSearchResult` | o | VOID | MY_TYPE=='home' 走 home 回调，否则走 search 回调；其余同 setResult | L1547 |
| `setError` | `setError`、`error` | o | VOID | 文案 = (title 非空 ? title : '') + '解析失败！'；行号用 MY_PRE_LINE 换算（lineNo - MY_PRE_LINE - 1，仅 sourceName 不含 eval 且差值为正时）；超 2000 字符截断；无回调时改为弹 toast | L1834 |
| `setLastChapterRule` | `setLastChapterRule` | rule | VOID | 广播 SetPageLastChapterRuleEvent(rule)，由当前页面更新规则的 last_chapter_rule | L2691 |

## G02 列表项操作（7）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `updateItem` | `updateItem` | id, o | VOID | (id, o)：o 为对象 → 按 extra.id 更新；o 为字符串 → 只当锚点 id。接收方是当前已渲染页面，匹配不到则无效；o 类型不对抛「updateItem：格式有误，只支持json」 | L1556 |
| `addItemAfter` | `addItemAfter` | id, o | VOID | (id, o)：在锚点项之后插入；o 为单个对象或对象数组；id 非字符串抛「addItemAfter：格式有误，请传入ID字符串」 | L1584 |
| `addItemBefore` | `addItemBefore` | id, o | VOID | 同 addItemAfter，插在锚点项之前 | L1589 |
| `deleteItem` | `deleteItem` | o | VOID | o 为 id 字符串或 id 数组；类型不对抛异常 | L1627 |
| `deleteItemByCls` | `deleteItemByCls` | o | VOID | o 为 col_type 名；删除当前列表中该 cls 的全部项；非字符串抛异常 | L1658 |
| `_findItem` | `_findItem` | o | JSON | o 为项 id；阻塞等当前页面回填匹配项（上限 3 秒）；返回该项的 JSON 字符串，找不到/超时为 'null'（JSON.parse 抛异常） | L1669 |
| `_findItemsByCls` | `_findItemsByCls` | o | JSON | o 为 cls 名；返回该 cls 全部项的 JSON 数组字符串；无匹配为 'null' 或空数组 | L1682 |

## G03 网络请求（17）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `fetchCodeByWebView` | `fetchCodeByWebView`、`fcbw` | url, options | STRING | 阻塞等 WebView 加载完成后取页面 HTML；options 仅 timeout(默认 15000)/waitMs(默认 2500)/checkJs(默认 true)/__diag；LRU(30) 缓存 5 分钟；并发排队（锁 20s）；失败返回 '' | L298 |
| `fetchViaX5` | `fetchViaX5`、`fetchViaX5` | url, options | STRING | 同样阻塞取源码，但不抛错：把错误写入 varMap['fetchViaX5_error']（JS 用 getVar 读）并返回 '' | L303 |
| `getFetchViaX5Error` | `getFetchViaX5Error`、`getFetchViaX5Error` | — | STRING | 返回最近一次 WebView 取源的错误串（main_thread / empty_url / timeout_or_empty / cache_hit…）；无错为 '' | L327 |
| `getX5PageHtml` | `getX5PageHtml`、`getX5PageHtml` | — | STRING | 返回最近一次成功取到的页面 HTML；从未取过为 '' | L336 |
| `getCookie` | `getCookie` | o | STRING | OkHttp jar 与 WebView 的 cookie 合并（同名后者覆盖），拼成 'k=v; k=v'；无 cookie 为 '' | L974 |
| `batchFetch` | `batchFetch`、`bf` | params, threadNum | JSON | params=[{url, options}]；threadNum 在 8.83 被忽略，并发固定 min(16,n)；结果严格按入参顺序；失败/超时项为 null；超时 n/16*10+10 秒后取消剩余 | L1994 |
| `request` | `request` | url, options | STRING | = fetch，另给 headers 补默认移动端 UA（仅当未显式给 User-Agent） | L2241 |
| `fetchPC` | `fetchPC` | url, options | STRING | = request，但注入 PC UA | L2246 |
| `post` | `post` | arg0, arg1, arg2 | STRING | post(url, options)：options.body 非 String 时对象转表单串/JSON；强制 method=POST；移动端 UA；与 postRequest 逐字相同 | L2340 |
| `postRequest` | `postRequest` | arg0, arg1, arg2 | STRING | 8.83 与 post 完全相同（返回响应体字符串） | L2345 |
| `postPC` | `postPC` | arg0, arg1, arg2 | STRING | = post，但注入 PC UA | L2350 |
| `fetch` | `fetch` | url, options | STRING | fetch(url, options)：`hiker://` 系地址全部本地处理（文件 / 子页面 / APK 资源 / 规则库与历史等，见备注），其余地址发 HTTP 请求并返回响应体；选项键见「参数对象里的键」，返回信封见「返回」；任何异常吞成空串 '' | L2379 |
| `fetchCookie` | `fetchCookie` | url, options | STRING | headers 缺 Cookie 时填哨兵 #noCookie#；强制 withHeaders；返回响应头里 set-cookie 数组的 JSON 字符串；无 cookie 返回 '' | L2411 |
| `executeWebRule` | `executeWebRule`、`ewr` | url, rule, options | STRING | (url, rule, options)：隐藏 WebView 加载 url，页面内轮询 eval(rule)（≤120 次）取非空结果；timeout 仅 1000–30000ms 生效否则 30s；超时/异常返回 '' | L2454 |
| `getIP` | `getIP` | — | STRING | 本机局域网 IP（会话建立时刷新；可能为 '0.0.0.0'） | L3252 |
| `startProxyServer` | `startProxyServer` | js | STRING | js 为代码字符串；返回 http://<ip>:<port>/proxy 形态的地址；每个请求执行「var MY_PARAMS=<query 参数 JSON>;」+ js（input=请求 path）；返回 JSON 对象按 {statusCode, headers, body} 响应，否则字符串直接作响应体（默认 Content-Type application/vnd.apple.mpegURL）；服务已在运行则不重启 | L3568 |
| `ipping` | `ipping` | ip, h=3000 | BOOL | (ip, h=3000)：isReachable 语义，可达 true，异常 false | L3601 |

## G04 URL 与参数（5）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `getUrl` | `getUrl` | — | STRING | 原样返回注入的 MY_URL | L919 |
| `getParam` | `getParam` | key, defaultValue | STRING | (key, defaultValue, url=MY_URL)：只解析 URL 的 query；命中返回还原冲突字符后的值，否则返回 defaultValue | L924 |
| `buildUrl` | `buildUrl` | arg0, arg1 | STRING | (baseUrl, params)：params 须为对象，拼成 k=v&k=v（值非字符串 JSON 化，值里的 & 换成全角 ＆＆）；不做 URL 编码；base 含 ? 用 & 连接 | L2355 |
| `joinUrl` | `joinUrl` | o1, o2 | STRING | (base, rel)：标准相对解析；base 为空串返回 rel；base 非法（非 http 协议等）返回 base | L2774 |
| `getHome` | `getHome` | url | STRING | (url=MY_URL)：scheme + '://' + 可注册根主域（如 https://a.b.example.com → https://example.com）；url 与 MY_URL 都空返回 '' | L3414 |

## G05 DOM 解析（9）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `parseDomForHtml` | `parseDomForHtml`、`pdfh` | o1, o2 | STRING | (html, rule)：旧版 Jsoup 语法（&& 分段、:eq/:lt、Text.、urljoin、Attr 等末段指令），base 传空串（相对链接不补全）；入参非字符串返回 '' | L2706 |
| `parseDomForArray` | `parseDomForArray`、`pdfa` | o1, o2 | JSON | (html, rule)：返回命中节点 outerHTML 字符串数组的 JSON 串；命中 0 个为 '[]'；入参非字符串返回 ''（此时 JSON.parse 抛异常，规则依赖该行为） | L2713 |
| `parseDom` | `parseDom`、`pd` | o1, o2 | STRING | (html, rule, url=MY_URL)：同 parseDomForHtml，但第三参参与相对链接补全 | L2723 |
| `_pdfh` | `_pdfh` | o1, o2 | STRING | (html, rule)：新版语法（&& 链、空格子级、:eq/负索引、-- 排除、非末段自动 :eq(0)）；无 base | L2733 |
| `_pd` | `_pd` | o1, o2, o3 | STRING | 同 _pdfh，第三参须显式给出才补全 URL | L2740 |
| `_pdfa` | `_pdfa` | o1, o2 | JSON | (html, rule)：新版语法的列表版，返回 outerHTML 数组 JSON 串；空命中 '[]' | L2751 |
| `_pdfl` | `_pdfl` | o1, o2, o3, o4, o5 | JSON | (html, listRule, titleRule, urlRule, base)：每项输出「标题$链接」；空命中 '[]' | L2761 |
| `xpath` | `xpath` | html, exp, type=string | OBJECT | (html, exp, type='string')：type 为 node/nodeset/number/boolean 时按对应类型返回，其余按字符串 | L3379 |
| `xpathArray` | `xpathArray`、`xpa` | html, exp | JSON | (html, exp)：NODESET 逐个取节点值组成数组；元素节点为 null（仅对属性/text() 表达式有意义） | L3400 |

## G06 存储变量（15）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `getVar` | `getVar` | o, defaultVal | STRING | (key, defaultVal='')：读进程内 varMap；key 非字符串返回 defaultVal | L950 |
| `getMyVar` | `getMyVar` | o, defaultVal | STRING | (key, defaultVal)：key 拼成「<规则标题>@」+key 后走 getVar；key 非字符串返回 ''（不是 defaultVal） | L979 |
| `putMyVar` | `putMyVar` | o, o2 | VOID | (key, value)：写 varMap；值非字符串 JSON 化；进程内，不持久 | L989 |
| `listMyVarKeys` | `listMyVarKeys` | — | JSON | varMap 中以「<规则标题>@」开头的键，去掉前缀后的 JSON 数组 | L998 |
| `clearMyVar` | `clearMyVar` | o | VOID | 移除 varMap 中「<规则标题>@」+key | L1019 |
| `putVar` | `putVar` | o, o2 | VOID | (key, value) 或 ({key, value})：值非字符串自动 JSON 化；形态不符静默忽略 | L1039 |
| `clearVar` | `clearVar` | o | VOID | 移除 key；非字符串忽略 | L1054 |
| `putVar2` | `putVar2` | o1, o2 | VOID | (key, value)：值非字符串自动 JSON 化；key 为空串直接返回 | L1077 |
| `getItem` | `getItem` | key, def | STRING | (key, def)：读当前规则 storage（JSON 对象，持久）；key 不存在返回 def；规则记录不存在返回 ''（不是 def）；值只能是字符串 | L2864 |
| `clearItem` | `clearItem` | key | VOID | 从当前规则 storage 移除 key；不存在静默成功 | L2882 |
| `setItem` | `setItem` | key, v | VOID | (key, v)：写当前规则 storage；整份 >1MB 或单值/键 >512KB 抛异常；规则不存在静默不写 | L2900 |
| `setPublicItem` | `setPublicItem` | key, v | VOID | (key, v)：全局 JSON 文件整体读改写；无大小限制 | L2905 |
| `getPublicItem` | `getPublicItem` | key, v | STRING | (key, def)：键不存在返回 def | L2921 |
| `clearPublicItem` | `clearPublicItem` | key | VOID | 移除 key；不存在静默成功 | L2939 |
| `cacheCode0` | `cacheCode0` | code | VOID | code 非空时广播 CacheCode(code) 事件，缓存 JS 代码 | L3439 |

## G07 文件（19）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `decodeImg` | `decodeImg` | t | STRING | (t)：把混淆图片串本地解码为图片字节，返回 data:image/…;base64,… 的 data URI；失败 ''；t 非字符串抛异常 | L293 |
| `hjImgBatchLoad` | `hjImgBatchLoad` | u, r | STRING | (u, r='')：u 为多行图片地址，≤6 并发下载（带 Referer）并落盘缓存；返回同顺序多行 file:// 路径，失败行保留原串 | L345 |
| `hjImgCacheHit` | `hjImgCacheHit` | u | STRING | (u)：只查缓存文件 _cache/hjimg_<md5(u)>.jpg 是否存在且非空；命中返回 file:// 路径，否则 '' | L358 |
| `hjImgDecode` | `hjImgDecode` | t | STRING | 与 decodeImg 逐字节等价 | L367 |
| `hjImgLoad` | `hjImgLoad` | u, r | STRING | (u, r='')：带 Referer 下载 → 按图片 magic 字节或自定义 base64 变体解码 → 落盘 _cache/hjimg_<md5(u)>.jpg；返回 file:// 路径，写盘失败回退 data URI，失败 '' | L372 |
| `loadImg` | `loadImg` | u, r | STRING | 函数体与 hjImgLoad 完全相同 | L385 |
| `saveImage` | `saveImage` | url, path | VOID | (url, path)：下载图片写到 getFilePath(path)；无完成/失败回调 | L1915 |
| `fileExist` | `fileExist`、`exist` | path | BOOL | (path)：path 不含分隔符时检查 <root>/rules/files/<规则标题>/<path>；否则按 getFilePath 解析后判断存在 | L1926 |
| `closeMe` | `closeMe` | obj | VOID | (obj)：obj 是 fetch({inputStream:true}) 返回的流对象时关闭它；其它类型静默忽略 | L2400 |
| `writeFile` | `writeFile` | filePath, content, mode=1 | VOID | (filePath, content, mode=1)：明文写（覆盖）；黑名单扩展名 .zip/.db/.apk/.mp4/.png/.jpg 与 /backup/ 路径静默拦截 | L2539 |
| `writeHexFile` | `writeHexFile` | filePath, content | VOID | (filePath, hexContent)：hex 转字节写二进制；hex 非法静默不写 | L2544 |
| `getPath` | `getPath` | filePath | STRING | hiker://files/x → 'file://<root>/x'；file://x → 'file://x'；其它原样拼 file://；不检查存在 | L2554 |
| `saveFile` | `saveFile` | filePath, content, mode=1 | VOID | (filePath, content, mode=1)：hiker://files/ 前缀或含分隔符 → 明文直写；纯文件名 → 写 <root>/rules/files/<规则标题>/<名>，mode==1 时 AES 加密（密钥存规则 storage 的 'i--' 键，首次自动生成） | L2566 |
| `readFile` | `readFile` | filePath, mode=1 | STRING | (filePath, mode=1)：含分隔符 → 明文读；纯文件名 → 读规则目录同名文件，mode==1 时 AES 解密；不存在/黑名单返回 '' | L2576 |
| `deleteFile` | `deleteFile` | filePath | VOID | (filePath)：删 getFilePath(filePath)，并且总是再删规则目录下的同名文件（存在才删） | L2585 |
| `downloadFile` | `downloadFile` | u, p, headers | VOID | (u, p, headers)：同步下载到 getFilePath(p)；hiker://files/ 或 file:// 源直接本地复制；失败抛「下载文件失败：…」 | L3012 |
| `createQRCode` | `createQRCode` | text, arg1 | VOID | (text, direct=true)：true 且 text 非空 → 直接生成二维码弹窗展示；false 或 text 为空 → 先弹输入框再生成 | L3831 |
| `createQRCodeToFile` | `createQRCodeToFile` | text | STRING | (text)：生成二维码写临时目录 <时间戳>.jpeg，返回 'file://<路径>'；内容空/失败返回 'toast://…' | L3883 |
| `copyFiles` | `copyFiles` | p, p2 | Num | (p, p2)：源 = MY_DIR 目录下的 p（不是绝对路径）；文件返回 1，目录递归复制返回条目数，失败 0；p2 以 / 结尾自动补源文件名 | L4017 |

## G08 UI 交互（44）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `showLoading` | `showLoading` | o | VOID | (text)：200ms 节流；text 非字符串不显示 | L1062 |
| `hideLoading` | `hideLoading` | — | VOID | 无条件关闭加载框 | L1072 |
| `refreshX5WebView` | `refreshX5WebView` | url | VOID | (url)：通知当前页内嵌 WebView 跳到 url | L1396 |
| `refreshVideoSource` | `refreshVideoSource` | url, headers | VOID | (url, headers)：通知播放器换源；headers 非对象时按空处理 | L1401 |
| `refreshX5Desc` | `refreshX5Desc` | desc | VOID | (desc)：刷新内嵌网页的描述/高度区域 | L1414 |
| `refreshPage` | `refreshPage`、`refresh` | scrollTop | VOID | (scrollTop=true)：200ms 节流；参数只按布尔处理（非布尔一律 true），表示刷新后是否回顶 | L1419 |
| `toast` | `toast` | str | VOID | (str)：200ms 节流；只接受字符串 | L1427 |
| `back` | `back` | refreshPage | VOID | (refreshPage=true)：关闭当前页；布尔表示返回时是否刷新上一页（非布尔一律 true） | L1438 |
| `backToHome` | `backToHome` | — | VOID | 回到小程序首页 | L1444 |
| `log` | `log` | o | VOID | (o)：非字符串 JSON 化；格式「HH:mm:ss.SSS: [规则标题: ]内容」；仅调试日志开关开启时生效；保留最近 10000 条 | L1475 |
| `addListener` | `addListener`、`listen` | event, listener | VOID | (event, listener)：两个参数都必须是字符串；把（事件名, JS 代码串）登记到当前页面会话，可重复登记；不是全局事件总线 | L1525 |
| `copy` | `copy` | o | VOID | (text)：200ms 节流；空串/'undefined' 忽略 | L1904 |
| `confirm` | `confirm` | ev | VOID | ev={title, content, confirm, cancel}：title/content 非空才弹；点确认/取消后分别执行对应 JS 代码串，返回值按 URL 打开（空/'hiker://empty' 不跳转） | L2161 |
| `showSelectOptions` | `showSelectOptions` | ev | VOID | ev={title, options, options2, js, col=3, selectedIndex, bottom}：弹选项列表；选中第 i 项后执行 getMyRule + MY_INDEX=i + ev.js（input=选中文本），返回值按 URL 打开 | L2171 |
| `setPageTitle` | `setPageTitle` | title | VOID | (title)：广播 SetPageTitleEvent，所有前台页面更新标题；同脚本内 getPageTitle 立即可见 | L2676 |
| `getPageTitle` | `getPageTitle` | — | STRING | 返回当前页标题；标题为 null 时返回字符串 'null' | L2681 |
| `setPagePicUrl` | `setPagePicUrl` | title | VOID | (picUrl)：广播 SetPagePicEvent，页面更新收藏/历史记录的封面 | L2686 |
| `setPageParams` | `setPageParams` | t | VOID | (t)：对象则 JSON 化，否则 toString；广播 SetPageParamsEvent 更新当前页参数 | L2696 |
| `getUaObject` | `getUaObject` | — | STRING | 返回 JSON 串 {mobileUa, pcUa}；mobileUa 可被用户设置覆盖，默认值原文见 constants | L2784 |
| `hasHomeSub` | `hasHomeSub` | url | BOOL | (url)：订阅记录里存在 url 完全相同的条目则 true | L2792 |
| `getHomeSub` | `getHomeSub` | — | JSON | 订阅记录数组 JSON（title/url 等）；无订阅为 '[]' | L2813 |
| `getPastes` | `getPastes` | — | JSON | 返回当前可用的云剪贴板名称数组（运行时连通性探测决定） | L2818 |
| `parsePaste` | `parsePaste` | url | STRING | (url)：先切掉「小程序：」/「插件：」尾巴，再匹配导入器解析；返回规则文本或 'error:…'（找不到/地址为空） | L2823 |
| `sharePaste` | `sharePaste` | content, paste | STRING | (content, paste='')：paste 缺省取第一个可用云剪贴板；HTTP 上传，返回分享链接或 'error:…' | L2828 |
| `getLastRules` | `getLastRules` | c | JSON | (c=12)：按最近使用时间倒序的规则数组（不含内置首页规则），c≤0 不限条数；c 类型不对返回 '[]' | L2837 |
| `getRuleCount` | `getRuleCount` | — | STRING | 规则总数的十进制字符串（不是数字） | L2859 |
| `getAppVersion` | `getAppVersion` | — | Num | versionCode 整数（构建号，不是版本名换算）；失败 0 | L2983 |
| `getColTypes` | `getColTypes` | — | JSON | 返回 55 个 col_type 名的数组（57 个常量剔除 header、footer，声明序；完整列表见 constants.colTypesExported） | L2994 |
| `isLogin` | `isLogin` | — | BOOL | 恒返回 true（8.83 即如此，不做任何判断） | L2999 |
| `getCpuAbi` | `getCpuAbi` | — | STRING | 当前进程 ABI，如 arm64-v8a | L3446 |
| `getSearchMode` | `getSearchMode` | — | Num | 全局搜索模式 0/1（Num） | L3451 |
| `setSearchMode` | `setSearchMode` | mode=0 | VOID | (mode=0)：只接受 0/1，其它一律存 0 | L3456 |
| `registerTask` | `registerTask` | id, time=10000, js | VOID | (id, time=10000, js)：周期任务，每 time 毫秒执行一次（下限 500）；js 为代码串，以 input=id 执行；JS 抛异常则任务被移除；仅内存不持久 | L3535 |
| `unRegisterTask` | `unRegisterTask` | id | VOID | (id)：移除该 id 的任务 | L3559 |
| `getPrivacyPasswordLen` | `getPrivacyPasswordLen` | — | Num | 隐私密码长度；未设置返回 0 | L3621 |
| `checkPrivacyPassword` | `checkPrivacyPassword` | p | BOOL | (p)：与设置的隐私密码比对；成功则置「隐私模式已解锁」并关闭标题为「秘密空间」的页面；p 等于生物识别占位串时恒 false | L3630 |
| `refreshVideoUrl` | `refreshVideoUrl` | c, r | VOID | (c, r=true)：通知播放页刷新播放数据/换源；无播放页时静默丢弃 | L3719 |
| `setPageReverse` | `setPageReverse`、`refresh` | reverse | VOID | (reverse=true)：广播 OnReversePageEvent，列表页倒序显示；非布尔一律 true。它的 alias `refresh` 覆盖了 refreshPage 的同名 alias | L3735 |
| `publishRule` | `publishRule` | c | VOID | (c)：确认框 → 执行用户配置的「提交云仓库 JS」（注入 MY_RULE=c、MY_ACCOUNT、MY_PASSWORD）；返回串含 success/成功/完成 即成功并 toast | L3741 |
| `openAppIntent` | `openAppIntent` | p, a, param | BOOL | (包名, 组件类名, param)：action 固定 VIEW；param.intentData→setData，其余 putExtra；先弹确认框（≤1 分钟）；未安装/异常/拒绝返回 false | L3760 |
| `startQRScanPage` | `startQRScanPage` | — | VOID | 拉起扫码页；无相机权限 toast「没有相机权限！」；已在扫码页则直接返回；扫码结果不经本 API 返回 | L3908 |
| `getCurrentActivity` | `getCurrentActivity` | — | OBJECT | 返回页面上下文对象：Android 上是通向真实 FlutterActivity 的反射代理，其余平台是同签名 shim；规则据此调 runOnUiThread/finish 等 | L3949 |
| `shareDirectory` | `shareDirectory` | p, p2 | VOID | (dir, zipName='')：把目录一级文件打成 _cache/<目录名>.hk合集.zip 后系统分享 | L3966 |
| `refreshReadData` | `refreshReadData` | p | VOID | (p)：p 为 CommonReadPageData 结构对象，通知阅读页刷新正文；字段名不匹配抛异常 | L4053 |

## G09 加密编码（15）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `decodeStr` | `decodeStr` | o1, o2=UTF-8 | STRING | (o1, o2='UTF-8')：URL 解码；先把孤立 % 补成 %25、+ 换成 %2B（即不把 + 当空格）；charset 非法返回原串；参数非字符串返回 '' | L1093 |
| `encodeStr` | `encodeStr` | o1, o2=UTF-8 | STRING | (o1, o2='UTF-8')：URL 编码；charset 为空/UTF-8/'*' 时原样返回（默认参数下是恒等），其它 charset 才编码（空格变 +） | L1109 |
| `base64Decode` | `base64Decode` | o1 | STRING | (s)：标准 base64 解码为字符串；非法 base64 抛异常；非字符串返回 '' | L1125 |
| `base64Encode` | `base64Encode` | o1 | STRING | (s)：UTF-8 字节 → 不换行的标准 base64；非字符串返回 '' | L1134 |
| `aesDecode` | `aesDecode` | o1, o2 | STRING | (key, base64 密文)：AES/ECB/PKCS5Padding，key 右补 '0' 到 32 字节；解密失败返回 null；参数非字符串返回 '' | L1143 |
| `getCryptoJS` | `getCryptoJS` | — | STRING | 返回 assets 里 aes.js（CryptoJS）的源码文本 | L1156 |
| `aesEncode` | `aesEncode` | o1, o2 | STRING | (key, 明文)：同上算法，返回 base64 密文；失败返回 null；参数非字符串返回 '' | L1165 |
| `rsaEncrypt` | `rsaEncrypt` | data, key, options | STRING | (data, key, options)：options={config, type, long, block}，默认 RSA/ECB/PKCS1Padding、type=1（公钥）；key 为裸 base64 DER（X509 公钥/PKCS8 私钥）；结果 base64；type 非法/异常返回 '' | L1182 |
| `rsaDecrypt` | `rsaDecrypt` | encryptBase64Data, key, options | STRING | (base64 密文, key, options)：同上；type=2 私钥解密、type=1 公钥解密，其它返回 '' | L1291 |
| `evalPrivateJS` | `evalPrivateJS` | c | OBJECT | (c)：用固定密钥 hk6666666109 解密出 JS 源码并在调用方作用域求值，返回求值结果；解密失败得 undefined | L3168 |
| `hexToBytes` | `hexToBytes` | c | OBJECT | (hex)：返回 JS Uint8Array；遇到非 hex 字符截断；奇数长度丢弃最后一字符 | L3176 |
| `hexToBase64` | `hexToBase64` | c | STRING | (hex)：hex → 字节 → 标准 base64；奇数长度/非法字符抛异常 | L3184 |
| `md5` | `md5` | c | STRING | (s)：32 位小写 hex；参数非字符串抛异常 | L3369 |
| `getPrivateJS` | `getPrivateJS` | c | STRING | (c)：用固定密钥 hk6666666109 加密文本并返回（作者侧工具，与 evalPrivateJS 配对） | L3374 |
| `justTestSign` | `justTestSign` | appId, devId, userId | STRING | (appId, devId, userId)：对「appId:devId:userId:0」做 SHA256withECDSA（密钥首次生成后持久保存）；返回 <r\|\|s 128 位 hex> + '01##04' + 公钥 SPKI DER hex | L3516 |

## G10 媒体（7）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `cacheM3u8` | `cacheM3u8` | url, options, fileName=a | STRING | (url, options, fileName='a')：非 m3u8 链接原样返回；抓取索引，含 #EXT 才写入 _cache/<fileName>（fileName 为空或 'a' 时用 md5(url).m3u8）；返回 'file://<路径>##<原 url>'；只缓存索引，不下载分片 | L2312 |
| `fixM3u8` | `fixM3u8` | url, content | STRING | (url, content)：纯文本处理，把分片行与 EXT-X-KEY/EXT-X-MAP 的 URI 补成绝对地址；url 非法抛异常 | L2321 |
| `batchCacheM3u8` | `batchCacheM3u8`、`bcm` | params | JSON | params=[{url, options}]：并发 min(16,n) 逐项 cacheM3u8（fileName=md5(url)+下标）；超时 n/16*10+10 秒后取消剩余；返回 JSON 数组串，未完成为 null | L2326 |
| `png2Ts` | `png2Ts` | c, headers | VOID | (c, headers)：c 为图片 URL 或本地路径；PNG 跳过 8 字节头、BMP 跳过 14 字节头，其余字节写成同名 .ts 并返回路径；非 PNG/BMP 原样返回；会先清空 _cache 目录 | L3694 |
| `proxyClearM3u8` | `proxyClearM3u8` | u, h, r | STRING | (u, h, r)：h={headers\|header}；r=[{name, hosts[], regex[]}]，为空时用 auto 规则；递归解析嵌套 m3u8（≤8 层）剔广告分片，写 _cache/md5(u).m3u8；返回 'file://<路径>##<原 u>'；不起代理；u 为 undefined 返回 '' | L4061 |
| `isVideoOrMusic` | `isVideoOrMusic` | u | BOOL | (u)：按 UrlDetector 规则表判定是否视频或音乐（见 notes 的 9 步顺序） | L4093 |
| `initChaquopy` | `initChaquopy` | u | VOID | (u)：把 u 指向的 apk 复制为 <root>/chaquopy.apk 并把其 assets 挂进宿主；8.83 只做这两步，不启动 Python；异常被吞 | L4101 |

## G11 模块加载（9）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `syncExecute` | `syncExecute` | task | OBJECT | ({func, param})：同步执行 func(param) 并原样返回其结果；无超时；func 缺失抛异常 | L2007 |
| `batchExecute` | `batchExecute`、`be` | tasks, listener0, success=0 | VOID | tasks=[{func, param, id}], listener={func, param}, success=0：每任务结束调 listener(param, id, error, result)（成功失败都调）；listener 返回 'break' 或成功数达标则跳过剩余；阻塞到全部结束 | L2027 |
| `requireDownload` | `requireDownload` | u, p, headers | VOID | (u, p, headers)：目标已存在则跳过，否则等同 downloadFile | L3004 |
| `loadJavaClass` | `loadJavaClass` | p, c, so | OBJECT | (p, c, so)：p 必须是本地 dex/jar 路径（http 开头直接返回 null）；c 缺省为 p；首次需授权弹窗（≤1 分钟，结果持久化）；返回类实例（无零参构造则返回类对象）；拒绝/超时返回 null | L3076 |
| `findJavaClass` | `findJavaClass` | p, c, so | OBJECT | 参数与授权流程同 loadJavaClass（共用授权记录），但返回类对象本身，不实例化 | L3103 |
| `require` | `require` | c, options, v=0 | OBJECT | (c, options, v=0)：c 须为 http(s)、hiker://files/、hiker://page/<标题>、hiker://assets/ 或 file://（相对路径抛异常）；缓存 <root>/libs/md5(url).js，仅当缓存版本 < v 才重拉；响应体是 HTML/XML 时保留旧缓存；在调用方作用域求值并返回结果；失败抛「获取远程依赖失败：…」 | L3193 |
| `deleteCache` | `deleteCache` | c=-1 | VOID | (c='-1')：'-1' 清当前规则登记的全部依赖缓存；c 为 http 地址时删该地址缓存（先留 .bak）；非 http 抛异常 | L3198 |
| `requireCache` | `requireCache`、`rc` | c, h, options, v=0 | OBJECT | (c, h=24, options, v=0)：与 require 相同，另按 h 小时过期（非数字默认 24）；c 须 http 开头 | L3208 |
| `fetchCache` | `fetchCache`、`fc` | c, h, options, v=0 | STRING | (c, h, options, v)：与 requireCache 同一套下载与缓存逻辑，但直接返回依赖源码字符串（不执行）；失败抛「获取远程依赖失败：…」 | L3238 |

## G12 系统集成（5）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `buildWebDav` | `buildWebDav` | url, user, pwd | OBJECT | (url, user, pwd)：返回 holder 对象，方法 list()→文件列表 JSON、download(name, path)→bool、upload(name, filePath)、child(name)→holder、makeDir(name)→holder、delete(name)；全部同步阻塞 | L3426 |
| `registerDNS` | `registerDNS` | options | VOID | options={域名: DoH 地址}（值须为字符串）；先授权弹窗（≤1 分钟），同意后登记；对 host 精确或后缀匹配的请求改用该 DoH 解析；只影响小程序自己的 HTTP 链路 | L3494 |
| `addWebProxyRule` | `addWebProxyRule` | c | VOID | c={name, match, replace, force, requestHeaders, responseHeaders}（name、match 必填）：同名替换并落盘；用于网页资源替换/改请求响应头/重定向 | L3667 |
| `removeWebProxyRule` | `removeWebProxyRule` | c | VOID | (name)：按名删除并落盘；无同名不报错 | L3680 |
| `refreshWebProxyRule` | `refreshWebProxyRule` | — | VOID | 从磁盘重读规则文件覆盖内存规则 | L3689 |

## G13 文本与文档（5）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `searchContains` | `searchContains` | text, key, ignoreCase | BOOL | (text, key, ignoreCase)：text 空 false；key 空 true；key 按空格切分，多词要求按顺序依次出现（有序子串） | L3468 |
| `getEpubChapters` | `getEpubChapters` | path | JSON | (path)：章节表，每项 {title, url, index, startFragmentId, endFragmentId, nextUrl}；按 path 缓存 | L3474 |
| `getEpubContent0` | `getEpubContent0` | path, url | STRING | (path, url)：url 对应章节的 HTML（outerHtml）；与下一章首段重复时只返回上半部分；找不到返回 '' | L3479 |
| `getEpubMetadata` | `getEpubMetadata` | path | JSON | (path)：元数据 JSON（title/creator 等 dublin core 字段）；无元数据返回 'null' | L3485 |
| `toCorrectJSONString` | `toCorrectJSONString` | text | STRING | (text)：容错解析对象文本后规范化输出；只接受对象（数组文本解析失败）；失败返回字面量 'null' | L3933 |

## G14 JS 环境（3）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `getJsPlugin` | `getJsPlugin` | — | STRING | 返回 Hikerurl.js 全文（首次读取后缓存） | L934 |
| `getJsLazyPlugin` | `getJsLazyPlugin` | — | STRING | 返回 plugin.js 全文 | L942 |
| `isShorthand` | `isShorthand` | u | BOOL | u 是函数且为箭头函数/方法简写时 true；传字符串恒 false | L4124 |
