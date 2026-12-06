# JS 运行时与 API 规范

> 本文精确描述海阔 JS 运行时：注入变量、隐形参数机制、类型转换语义、169 个 API 的完整注册表。
> 数据来源：对 `JSEngine.java` 的 `@JSAnnotation` 反射扫描（自动化解析 169 条，含行号）。

## 0. 三个必须先知道的计数事实

| 事实 | 值 | 说明 |
|---|---|---|
| 带 `@JSAnnotation` 的 Java 方法 | **169** | 其中 3 个用**全限定注解** `@com.example...JSEngine.JSAnnotation(...)`，裸 `@JSAnnotation` 正则扫描会漏掉 |
| 不重复 JS 名 | **168** | `refresh` 被 `refreshPage` 与 `setPageReverse` 两个 Java 方法共用 |
| JS 可见名总数（含 alias） | **185** | 169 个 Java 名 + 16 个净新增 alias 名 |

### 0.1 `alias` 是**追加**，不是替换（极重要）

`getFunctionStr` 的行为：

```java
String str10 = str + str9 + str5;        // 先定义 function <JavaName>(...)
this.methodList.add(name);
if (isNotEmpty(alias)) {
    String str11 = str10 + String.format("\nvar %s = %s;", alias, name);
    this.methodList.add(alias);          // 再挂 var <alias> = <JavaName>;
    return str11;
}
```

**后果**：`pdfh` 与 `parseDomForHtml` **同时存在**，`pd` 与 `parseDom` 同时存在，`bf` 与 `batchFetch` 同时存在。

真实规则里两种写法都能跑（存量规则中大量直接写 `parseDomForHtml`）。

> **复刻要求**：**必须同时注册 Java 名和 alias**，不能只保留 alias。

### 0.2 别名冲突 `refresh`

`refreshPage`（1419 行）与 `setPageReverse`（3735 行）都声明了 `alias = "refresh"`。

因为 `getDeclaredMethods()` 顺序未定义，最终哪个生效取决于 JVM 实现。改造包实测中 `refresh` 更接近 `setPageReverse`（切换倒序）。

> **复刻建议（二选一，明确取向）**：
>
> | 取向 | `refresh` 绑定到 | 适用 |
> |---|---|---|
> | **兼容取向**（推荐） | `setPageReverse` | 目标是跑通存量规则；与改造包实测行为一致 |
> | 直觉取向 | `refreshPage` | 只在新规则上使用，接受存量规则行为偏差 |
>
> 无论选哪个，**`refreshPage` 与 `setPageReverse` 两个明确名字都必须保留**。
> §7.1 的「100% 兼容需绑 `setPageReverse`」是**兼容取向**下的结论，与本节不矛盾。

### 0.3 返回值类型分布（169 条实测）

| ReturnType | 数量 | 语义 |
|---|---|---|
| `VOID` | 66 | `undefined` |
| `STRING` | 65 | 字符串化 |
| `JSON` | 15 | 自动 `JSON.parse`（**无 try/catch**，格式不对直接抛异常） |
| `OBJECT` | 10 | 原生对象（唯一绕开字符串协议的通道） |
| `BOOL` | 9 | 严格比较 `"true"` |
| `Num` | 4 | `parseInt` |

---

## 1. 运行时选型

| 项 | 原实现 | 跨平台可选 |
|---|---|---|
| 引擎 | Mozilla Rhino（`org.mozilla.javascript`） | QuickJS / JSCore / V8 / Boa / Goja |
| 语言版本 | `initRhino` 设定（≈ES6 子集） | 建议 ES2020+ |
| 优化级别 | `setOptimizationLevel(-1)`（解释模式） | 解释器即可 |
| Promise | `setTrackUnhandledPromiseRejections(true)` | 需支持 |
| Java 互操作 | `Context.javaToJS` + `NativeJavaObject` | 需自建宿主桥 |
| CommonJS | 内建 `requirejs`（`MyRequire extends Require`） | 自行实现 |

> **关键决策**：真实规则里大量出现 `java.lang.Class.forName(...)`、`javaContext`、`javaLoader`。
> 要 100% 兼容必须使用 JVM + Rhino；跨平台实现需提供**同名 shim**（见 §8）。

## 2. 脚本拼装协议

```
1. allFunctions       ← 169 个 API 的 JS 包装（反射生成）
2. var MY_UA = JSON.parse(getUaObject());
   var MOBILE_UA = MY_UA.mobileUa;
   var PC_UA = MY_UA.pcUa;
3. eval(getJsPlugin());      ← assets/Hikerurl.js（$ 工具）
4. eval(getJsLazyPlugin());  ← assets/plugin.js（console/config/http）
5. 业务前导（按入口不同，见 §3）
6. 用户脚本
```

**顺序不可调换**：`$` 工具需要 `MY_RULE`，`plugin.js` 需要 `MY_RULE` / `_displayName`。

## 3. 各入口的前导串

### 3.1 首页 `find_rule`（`parseHome`）

```js
getMyRule(rule)              // let my_rule='...'; const MY_RULE=JSON.parse(my_rule); my_rule=null;
                             // + const MY_TICKET='uuid';
                             // + eval(getJsPlugin()); eval(getJsLazyPlugin());
generateInjectMap(map)       // var MY_PAGE = 1;
generateMyParams(rule.params)// var _my_params='...'; var MY_PARAMS=JSON.parse(_my_params);
getMyType('home')            // var MY_TYPE = 'home';
getMyCallbackKey(uuid)       // var CALLBACK_KEY = 'uuid';
getMyUrl(url)                // var MY_URL = '...'; var MY_HOME = '...';
getMyJs(find_rule)           // 去掉 'js:' 前缀后的用户代码
```

### 3.2 搜索 `searchFind`（`parseSearchRes`）

```js
var CALLBACK_KEY = 'uuid';
let my_rule = '...'; const MY_RULE = JSON.parse(my_rule); ...
var MY_PAGE = 1; var MY_KEYWORD = '关键词';
var MY_PARAMS = {...};
var MY_URL = '...'; var MY_HOME = '...';
var MY_TYPE = 'search';
// 用户代码
```

### 3.3 二级 `detail_find_rule`

与首页同构，`MY_TYPE` 由调用方传入（决定 `setResult` 走 home 还是 search 分支）。

### 3.4 预处理 `preRule`（`parsePreRule`）

```js
var CALLBACK_KEY = 'uuid';
let my_rule = '...'; const MY_RULE = ...;
var MY_PARAMS = {...};
var MY_TYPE = 'preHome';
// preRule 原文（无 js: 前缀）
```

**注意**：`preRule` **不注入** `MY_URL`。

### 3.5 懒解析 `@lazyRule`（`evalLazyRule`）

```js
var input = '<原URL>';
let my_rule = ...; const MY_RULE = ...;
var MY_TYPE = 'eval';
var CALLBACK_KEY = 'uuid';
// 用户代码（decodeConflictStr 解码后执行）
```

### 3.6 通用 `evalJS(code, input)`

```js
var input = '<input>';
const MY_RULE = ...;
var MY_TYPE = 'eval';
// code
```

---

## 4. 注入变量全表

| 变量 | 类型 | 注入时机 | 语义 |
|---|---|---|---|
| `MY_URL` | string | 首页/搜索/二级/懒解析 | 当前请求地址（替换词后的最终值） |
| `MY_HOME` | string | 同 `MY_URL` | `scheme://domain` |
| `MY_RULE` | object | 全部 | 当前 Rule（`getSimpleFilter` 过滤后） |
| `my_rule` | string | 同上（随后置 null） | 原始 JSON 串 |
| `MY_TICKET` | string | 全部 | 规则身份 UUID，存储命名空间用 |
| `MY_PAGE` | int | 首页/搜索 | 当前页码 |
| `MY_TYPE` | string | 全部 | `home`/`search`/`preHome`/`eval`/`string`/`lastChapter`/`preEngine` |
| `MY_PARAMS` | object | 首页/搜索/二级/预处理 | 来自 `extra` 或 query 的参数 |
| `MY_KEYWORD` | string | 搜索 | 关键词 |
| `MY_CLASS_NAME` / `MY_CLASS_URL` | string | 首页（有 class_url） | 当前分类 |
| `MY_AREA_NAME` / `MY_AREA_URL` | string | 首页（有 area_url） | 当前地区 |
| `MY_YEAR_NAME` / `MY_YEAR_URL` | string | 首页（有 year_url） | 当前年代 |
| `MY_SORT_NAME` / `MY_SORT_URL` | string | 首页（有 sort_url） | 当前排序 |
| `MY_UA` | object | 全部 | `{mobileUa, pcUa}` |
| `MOBILE_UA` / `PC_UA` | string | 全部 | UA 字符串 |
| `MY_DIR` | string | 文件浏览 | 当前目录 |
| `MY_NAME` | string | `plugin.js` | `"海阔视界"` |
| `input` | any | 懒解析/字段 `.js:` | 上游值 |
| `CALLBACK_KEY` | string | 有回调的入口 | 本次调用 UUID |
| `MY_PRE_LINE` | int | 全部 | 前导代码行数 |
| `MY_INDEX` | int | `select://` 回调 | 选中索引 |
| `FROM_HISTORY` | bool | 首页 | 是否来自历史 |

### 4.1 不存在的变量（负清单）

| 变量 | 状态 |
|---|---|
| `MY_CLASS` | ❌ 不存在（只有 `MY_CLASS_NAME` / `MY_CLASS_URL`） |
| `HIKER_URL` | ❌ 不存在 |
| `MY_SOURCE` | ❌ 不存在 |
| `MY_PATH` | ⚠️ 仅文件导入场景 |

## 5. 隐形参数注入机制

`getFunctionStr` 对 `@Parameter(value=...)` 做特殊替换：

```java
case "ruleTitleKey": paramN = MY_TICKET;
case "ruleKey":      paramN = MY_RULE;
case "callbackKey":  paramN = CALLBACK_KEY;
case "urlKey":       paramN = paramN || MY_URL;
case "typeKey":      paramN = MY_TYPE;
case "evalKey":      paramN = eval;
case "dirKey":       paramN = paramN || MY_DIR;
```

这些参数**不需要 JS 传**。JS 函数签名里仍保留形参位置，但传 `undefined` 会被覆盖。

| 注入类型 | 出现次数 |
|---|---|
| `ruleTitleKey` | 27 |
| `ruleKey` | 17 |
| `callbackKey` | 9 |
| `evalKey` | 6 |
| `urlKey` | 4 |
| `typeKey` | 4 |
| `dirKey` | 1 |

> **复刻建议**：不要照搬显式参数。用上下文隐式传递（Dart Zone / Node AsyncLocalStorage / Rust task-local / Go context），对外签名只暴露用户可见参数。

---

## 6. 类型转换语义

| ReturnType | 生成的 JS 包装 | 结果 |
|---|---|---|
| `STRING` | `return retStr == null ? retStr : retStr + ''` | 字符串化；`InputStream` 原样返回 |
| `JSON` | `return JSON.parse(retStr)` | **自动 parse**，失败抛异常 |
| `OBJECT` | `return method.invoke(...)` | 原生对象（可调 Java 方法） |
| `BOOL` | `return retStr + '' == 'true'` | 严格等于字符串 `"true"` |
| `Num` | `return parseInt(retStr)` | **parseInt**，非数字 → `NaN` |
| `VOID` | `method.invoke(...)` 无 return | `undefined` |

**由此产生的真实行为**：
- `getRuleCount()` 返回 **string**，不是 number
- `getAppVersion()` 返回 number（Num → parseInt）
- `getColTypes()` 返回数组（JSON → parse）
- `searchContains()` 严格比较 `"true"` 字符串
- `getParam()` 声明 STRING，但未命中时返回 `Undefined`

### 6.1 `BOOL` 的坑：Java 必须返回字面量 `"true"`

```js
return retStr + '' == 'true';
```

Java 侧方法签名是 `public String xxx()`，必须 `return String.valueOf(bool)`。
如果某个方法错误地返回 `Boolean true`，`true + ''` 仍是 `"true"`，所以实际上也能工作——但若返回 `"1"` 则得到 `false`。

> **复刻注意**：JS 侧拿到的永远是布尔，但边界上做的是**字符串比较**，不是真值判断。

### 6.2 `JSON` 无 try/catch：格式不对直接抛

```js
function pdfa(o1, o2) {
    var retStr = method_parseDomForArray.invoke(javaContext, o1, o2);
    return JSON.parse(retStr);      // ← 没有 try/catch
}
```

**后果**：`pdfa()` 在参数类型不对或被解析内容为空时，Java 返回 `""`，`JSON.parse("")` **抛异常**，脚本中断。

真实规则里常见防御写法：
```js
let arr;
try { arr = pdfa(html, 'body&&li'); } catch(e) { arr = []; }
```

> **复刻要求**：`pdfa` / `xpa` / `_pdfa` / `_pdfl` 这类 JSON 返回的 API，**必须复刻「空值抛异常」的行为**，否则依赖 `try/catch` 的规则会走错分支。

### 6.3 `MY_TICKET` 是 UUID 反查表，不是标题

```java
// generateTicket(title)
String uuid = UUIDUtil.genUUID();
ticketMap.put(uuid, title);     // uuid → title
ruleMap.put(title, uuid);       // title → uuid（同一规则复用）
return uuid;

// getRuleTitle(ticket)
return ticketMap.getOrDefault(ticket, ticket);
```

**设计意图**：
1. JS 侧看不到、也无法伪造规则标题
2. `getItem` / `setItem` / `putMyVar` 这类按标题存取的 API 能安全定位规则

> **复刻要点**：不要直接把 `title` 注入成 `MY_TICKET`。必须维护「票据 ↔ 标题」双向映射，否则跨规则隔离会失效。

### 6.4 `MY_PRE_LINE` 用于错误行号换算

```java
private String appendLineVar(String str) {
    int i = 0;
    for (String line : str.split("\n")) {
        String t = line.trim();
        if (!t.isEmpty() && !t.startsWith("const my_") && !t.startsWith("var my_")
            && !t.startsWith("const MY_") && !t.startsWith("var MY_")
            && !t.startsWith("var input =") && !t.startsWith("var CALLBACK_")
            && !t.startsWith("eval(getJs") && !t.startsWith("const _displayName")) break;
        i++;
    }
    return "const MY_PRE_LINE = " + i + ";\n" + str;
}
```

`MY_PRE_LINE` = 前导代码的行数。`setError` 用它把 Rhino 报的「第 N 行」换算回**用户规则文件的真实行号**（`N - MY_PRE_LINE`）。

> **复刻要求**：若实现了「脚本报错定位」，必须复刻这个偏移；否则所有错误行号都会偏移几十行，调试体验崩溃。

---

## 7. 169 个 API 全表

> 参数列只列**用户可见**参数（已剔除隐形注入）。`*` 表示有默认值。

### 7.1 结果回传（9）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `error` | setError | o | VOID | 1834 |
| `getCode` | getResCode | — | STRING | 914 |
| `setHomeResult` | — | o | VOID | 1538 |
| `setLastChapterResult` | — | o | VOID | 1501 |
| `setLastChapterRule` | — | rule | VOID | 2691 |
| `setPreResult` | — | o | VOID | 1506 |
| `setResult` | — | o | VOID | 1514 |
| `setSearchResult` | — | o | VOID | 1547 |
| `setStrResult` | — | o | VOID | 1453 |

### 7.2 网络请求（20）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `bf` | batchFetch | params, threadNum | JSON | 1994 |
| `buildUrl` | — | arg0, arg1 | STRING | 2355 |
| `ewr` | executeWebRule | url, rule, options | STRING | 2454 |
| `fc` | fetchCache | c, h, options, v=0 | STRING | 3238 |
| `fcbw` | fetchCodeByWebView | url, options | STRING | 298 |
| `fetch` | — | url, options | STRING | 2379 |
| `fetchCookie` | — | url, options | STRING | 2411 |
| `fetchPC` | — | url, options | STRING | 2246 |
| `fetchViaX5` | — | url, options | STRING | 303 |
| `getFetchViaX5Error` | — | — | STRING | 327 |
| `getIP` | — | — | STRING | 3252 |
| `getX5PageHtml` | — | — | STRING | 336 |
| `ipping` | — | ip, h=3000 | BOOL | 3601 |
| `isShorthand` | — | u | BOOL | 4124 |
| `joinUrl` | — | o1, o2 | STRING | 2774 |
| `post` | — | arg0, arg1, arg2 | STRING | 2340 |
| `postPC` | — | arg0, arg1, arg2 | STRING | 2350 |
| `postRequest` | — | arg0, arg1, arg2 | STRING | 2345 |
| `request` | — | url, options | STRING | 2241 |
| `startProxyServer` | — | js | STRING | 3568 |

### 7.3 DOM解析（11）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `_findItem` | — | o | JSON | 1669 |
| `_findItemsByCls` | — | o | JSON | 1682 |
| `_pd` | — | o1, o2, o3 | STRING | 2740 |
| `_pdfa` | — | o1, o2 | JSON | 2751 |
| `_pdfh` | — | o1, o2 | STRING | 2733 |
| `_pdfl` | — | o1, o2, o3, o4, o5 | JSON | 2761 |
| `pd` | parseDom | o1, o2 | STRING | 2723 |
| `pdfa` | parseDomForArray | o1, o2 | JSON | 2713 |
| `pdfh` | parseDomForHtml | o1, o2 | STRING | 2706 |
| `xpa` | xpathArray | html, exp | JSON | 3400 |
| `xpath` | — | html, exp, type=string | OBJECT | 3379 |

### 7.4 存储变量（20）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `addItemAfter` | — | id, o | VOID | 1584 |
| `addItemBefore` | — | id, o | VOID | 1589 |
| `cacheCode0` | — | code | VOID | 3439 |
| `clearItem` | — | key | VOID | 2882 |
| `clearMyVar` | — | o | VOID | 1019 |
| `clearPublicItem` | — | key | VOID | 2939 |
| `clearVar` | — | o | VOID | 1054 |
| `deleteItem` | — | o | VOID | 1627 |
| `deleteItemByCls` | — | o | VOID | 1658 |
| `getItem` | — | key, def | STRING | 2864 |
| `getMyVar` | — | o, defaultVal | STRING | 979 |
| `getPublicItem` | — | key, v | STRING | 2921 |
| `getVar` | — | o, defaultVal | STRING | 950 |
| `listMyVarKeys` | — | — | JSON | 998 |
| `putMyVar` | — | o, o2 | VOID | 989 |
| `putVar` | — | o, o2 | VOID | 1039 |
| `putVar2` | — | o1, o2 | VOID | 1077 |
| `setItem` | — | key, v | VOID | 2900 |
| `setPublicItem` | — | key, v | VOID | 2905 |
| `updateItem` | — | id, o | VOID | 1556 |

### 7.5 文件（19）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `closeMe` | — | obj | VOID | 2400 |
| `copyFiles` | — | p, p2 | Num | 4017 |
| `createQRCode` | — | text, arg1 | VOID | 3831 |
| `createQRCodeToFile` | — | text | STRING | 3883 |
| `decodeImg` | — | t | STRING | 293 |
| `deleteFile` | — | filePath | VOID | 2585 |
| `downloadFile` | — | u, p, headers | VOID | 3012 |
| `exist` | fileExist | path | BOOL | 1926 |
| `getPath` | — | filePath | STRING | 2554 |
| `hjImgBatchLoad` | — | u, r | STRING | 345 |
| `hjImgCacheHit` | — | u | STRING | 358 |
| `hjImgDecode` | — | t | STRING | 367 |
| `hjImgLoad` | — | u, r | STRING | 372 |
| `loadImg` | — | u, r | STRING | 385 |
| `readFile` | — | filePath, mode=1 | STRING | 2576 |
| `saveFile` | — | filePath, content, mode=1 | VOID | 2566 |
| `saveImage` | — | url, path | VOID | 1915 |
| `writeFile` | — | filePath, content, mode=1 | VOID | 2539 |
| `writeHexFile` | — | filePath, content | VOID | 2544 |

### 7.6 UI交互（53）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `back` | — | refreshPage | VOID | 1438 |
| `backToHome` | — | — | VOID | 1444 |
| `checkPrivacyPassword` | — | p | BOOL | 3630 |
| `confirm` | — | ev | VOID | 2161 |
| `copy` | — | o | VOID | 1904 |
| `getAppVersion` | — | — | Num | 2983 |
| `getColTypes` | — | — | JSON | 2994 |
| `getCpuAbi` | — | — | STRING | 3446 |
| `getCurrentActivity` | — | — | OBJECT | 3949 |
| `getEpubChapters` | — | path | JSON | 3474 |
| `getEpubContent0` | — | path, url | STRING | 3479 |
| `getEpubMetadata` | — | path | JSON | 3485 |
| `getHome` | — | url | STRING | 3414 |
| `getHomeSub` | — | — | JSON | 2813 |
| `getJsLazyPlugin` | — | — | STRING | 942 |
| `getJsPlugin` | — | — | STRING | 934 |
| `getLastRules` | — | c | JSON | 2837 |
| `getPageTitle` | — | — | STRING | 2681 |
| `getParam` | — | key, defaultValue | STRING | 924 |
| `getPastes` | — | — | JSON | 2818 |
| `getPrivacyPasswordLen` | — | — | Num | 3621 |
| `getRuleCount` | — | — | STRING | 2859 |
| `getSearchMode` | — | — | Num | 3451 |
| `getUaObject` | — | — | STRING | 2784 |
| `getUrl` | — | — | STRING | 919 |
| `hasHomeSub` | — | url | BOOL | 2792 |
| `hideLoading` | — | — | VOID | 1072 |
| `isLogin` | — | — | BOOL | 2999 |
| `listen` | addListener | event, listener | VOID | 1525 |
| `log` | — | o | VOID | 1475 |
| `openAppIntent` | — | p, a, param | BOOL | 3760 |
| `parsePaste` | — | url | STRING | 2823 |
| `publishRule` | — | c | VOID | 3741 |
| `refresh` | refreshPage | scrollTop | VOID | 1419 |
| `refresh` | setPageReverse | reverse | VOID | 3735 |
| `refreshReadData` | — | p | VOID | 4053 |
| `refreshVideoSource` | — | url, headers | VOID | 1401 |
| `refreshVideoUrl` | — | c, r | VOID | 3719 |
| `refreshX5Desc` | — | desc | VOID | 1414 |
| `refreshX5WebView` | — | url | VOID | 1396 |
| `registerTask` | — | id, time=10000, js | VOID | 3535 |
| `searchContains` | — | text, key, ignoreCase | BOOL | 3468 |
| `setPageParams` | — | t | VOID | 2696 |
| `setPagePicUrl` | — | title | VOID | 2686 |
| `setPageTitle` | — | title | VOID | 2676 |
| `setSearchMode` | — | mode=0 | VOID | 3456 |
| `shareDirectory` | — | p, p2 | VOID | 3966 |
| `sharePaste` | — | content, paste | STRING | 2828 |
| `showLoading` | — | o | VOID | 1062 |
| `showSelectOptions` | — | ev | VOID | 2171 |
| `startQRScanPage` | — | — | VOID | 3908 |
| `toast` | — | str | VOID | 1427 |
| `unRegisterTask` | — | id | VOID | 3559 |

### 7.7 加密编码（14）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `aesDecode` | — | o1, o2 | STRING | 1143 |
| `aesEncode` | — | o1, o2 | STRING | 1165 |
| `base64Decode` | — | o1 | STRING | 1125 |
| `base64Encode` | — | o1 | STRING | 1134 |
| `decodeStr` | — | o1, o2=UTF-8 | STRING | 1093 |
| `encodeStr` | — | o1, o2=UTF-8 | STRING | 1109 |
| `getCryptoJS` | — | — | STRING | 1156 |
| `hexToBase64` | — | c | STRING | 3184 |
| `hexToBytes` | — | c | OBJECT | 3176 |
| `justTestSign` | — | appId, devId, userId | STRING | 3516 |
| `md5` | — | c | STRING | 3369 |
| `rsaDecrypt` | — | encryptBase64Data, key, options | STRING | 1291 |
| `rsaEncrypt` | — | data, key, options | STRING | 1182 |
| `toCorrectJSONString` | — | text | STRING | 3933 |

### 7.8 媒体（7）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `bcm` | batchCacheM3u8 | params | JSON | 2326 |
| `cacheM3u8` | — | url, options, fileName=a | STRING | 2312 |
| `fixM3u8` | — | url, content | STRING | 2321 |
| `initChaquopy` | — | u | VOID | 4101 |
| `isVideoOrMusic` | — | u | BOOL | 4093 |
| `png2Ts` | — | c, headers | VOID | 3694 |
| `proxyClearM3u8` | — | u, h, r | STRING | 4061 |

### 7.9 模块加载（9）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `be` | batchExecute | tasks, listener0, success=0 | VOID | 2027 |
| `evalPrivateJS` | — | c | OBJECT | 3168 |
| `findJavaClass` | — | p, c, so | OBJECT | 3103 |
| `getPrivateJS` | — | c | STRING | 3374 |
| `loadJavaClass` | — | p, c, so | OBJECT | 3076 |
| `rc` | requireCache | c, h, options, v=0 | OBJECT | 3208 |
| `require` | — | c, options, v=0 | OBJECT | 3193 |
| `requireDownload` | — | u, p, headers | VOID | 3004 |
| `syncExecute` | — | task | OBJECT | 2007 |

### 7.10 系统集成（5）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `addWebProxyRule` | — | c | VOID | 3667 |
| `buildWebDav` | — | url, user, pwd | OBJECT | 3426 |
| `refreshWebProxyRule` | — | — | VOID | 3689 |
| `registerDNS` | — | options | VOID | 3494 |
| `removeWebProxyRule` | — | c | VOID | 3680 |

### 7.11 其他（2）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `deleteCache` | — | c=-1 | VOID | 3198 |
| `getCookie` | — | o | STRING | 974 |

---

## 8. 跨平台 shim 需求

要跑真实规则，以下 Rhino 专有能力需要 shim：

| Rhino 特性 | 真实用途 | 跨平台 shim 方案 |
|---|---|---|
| `java.lang.Class.forName("x")` | 反射调用宿主 | 提供假的 `java` 命名空间，映射到宿主 API |
| `javaContext` | JSEngine 实例 | 暴露宿主 API 对象 |
| `javaLoader` | 类加载器 | 传 `null` |
| `NativeJavaObject` 自动拆箱 | `obj.getTitle()` | 宿主对象提供同名 getter |
| `InputStream` 返回 | `fetch(url, {inputStream:true})` | 提供 `.read/.close` 接口 |
| `String` 方法 `fontcolor` | 颜色混排 | 宿主 String 原型注入 |
| `requirejs` (CommonJS) | 模块加载 | 实现简易 CommonJS（见 §9） |

## 9. CommonJS 模块系统（`requirejs`）

```js
// 读取 <root>/libs/<name>.js
let {test} = requirejs('http://x/t.js');   // 远程（先下载再加载）
require('hiker://page/getHeaders')            // 子页面当模块
```

**语义**：
- 模块根目录 = `<root>/libs/`
- 首次加载后进入 `StrongCachingModuleScriptProvider` 缓存，**全局生效**
- 远程 URL 由 `UrlModuleSourceProvider` 负责下载
- `module.exports` / `exports` 标准 CommonJS

> 复刻实现可用任意 JS 引擎自带的模块系统，但必须支持「URL 作为模块名」。

## 10. `$` 工具（assets/Hikerurl.js）

每次脚本执行都会 `eval(getJsPlugin())`，注入全局 `$`：

| API | 作用 |
|---|---|
| `$.toString(fn, ...args)` | 函数 → 立即执行字符串
| `$.stringify(obj)` | 对象/函数 → 字符串 |
| `$.require(path, importParam)` | 取模块 `$.exports`（闭包隔离） |
| `$.type(x)` / `$.dateFormat(d, fmt)` / `$.log(...)` | 类型 / 日期 / 日志 |
| `$.hiker` / `$.exports` | 顶层作用域访问 / 模块导出 |
| `$(url).rule(fn, args)` | 生成 `url@rule=js:(...)()` |
| `$(url).lazyRule(fn, args)` | 生成 `url@lazyRule=.js:(...)()` |
| `$(url).x5Rule(fn)` / `.webLazy()` / `.x5LazyRule()` / `.b64()` | 生成对应 scheme 链接 |
| `$(default, hint).input(fn)` / `$(hint).confirm(fn)` / `$.select()` | 弹窗 |

> 真实规则里 `$()` 使用率极高（38 条样本中 100% 出现）。**不复刻 `$` 等于大部分规则不可用。**

## 11. `plugin.js`（运行时增强）

`eval(getJsLazyPlugin())` 注入：

| 扩展 | 内容 |
|---|---|
| `MY_NAME` | `"海阔视界"` |
| `console.log/info/error/debug/warn` | 映射到 `log` |
| `config` / `initConfig(obj)` | 基于 `getMyVar("initConfig")` 的持久配置对象 |
| `http` | 链式请求：`http.fetch(url,{}).headers({}).success(cb).error(cb).start()` |
| `MY_RULE.title` 覆盖 | 若 `_displayName` 存在，`MY_RULE.title` 改为显示名，原值存 `MY_RULE._title` |


---

## 12. 深度附录（自动生成细节）

> 以下内容由 `tools/parse_jsengine.py` 自动解析 JSEngine.java 生成，与 §7 主表互为校验。主表已逐条核对行号（169/169 一致）。

#### 5.3 隐形注入参数使用频次

| 注入键 | 注入目标 | 使用次数 |
|---|---|---|
| `ruleTitleKey` | `MY_TICKET` | 27 |
| `ruleKey` | `MY_RULE` | 17 |
| `callbackKey` | `CALLBACK_KEY` | 9 |
| `evalKey` | `eval` | 6 |
| `urlKey` | `MY_URL` | 4 |
| `typeKey` | `MY_TYPE` | 4 |
| `dirKey` | `MY_DIR` | 1 |

#### 5.4 带默认值的参数

| JS 名 | 参数 | 默认值 | 生成语句 |
|---|---|---|---|
| `decodeStr` | `o2` | `"UTF-8"` | `paramN = paramN \|\| "UTF-8"` |
| `encodeStr` | `o2` | `"UTF-8"` | `paramN = paramN \|\| "UTF-8"` |
| `be` | `success` | `0` | `paramN = paramN != null ? paramN : 0` |
| `cacheM3u8` | `fileName` | `"a"` | `paramN = paramN \|\| "a"` |
| `writeFile` | `mode` | `1` | `paramN = paramN != null ? paramN : 1` |
| `saveFile` | `mode` | `1` | `paramN = paramN != null ? paramN : 1` |
| `readFile` | `mode` | `1` | `paramN = paramN != null ? paramN : 1` |
| `require` | `v` | `0` | `paramN = paramN != null ? paramN : 0` |
| `deleteCache` | `c` | `"-1"` | `paramN = paramN \|\| "-1"` |
| `rc` | `v` | `0` | `paramN = paramN != null ? paramN : 0` |
| `fc` | `v` | `0` | `paramN = paramN != null ? paramN : 0` |
| `xpath` | `type` | `"string"` | `paramN = paramN \|\| "string"` |
| `setSearchMode` | `mode` | `0` | `paramN = paramN != null ? paramN : 0` |
| `registerTask` | `time` | `10000` | `paramN = paramN != null ? paramN : 10000` |
| `ipping` | `h` | `3000` | `paramN = paramN != null ? paramN : 3000` |

> 注意上面这批参数里，`success`/`mode`/`v`/`c`/`filePath` 等若同时是注入位，默认值不会生效（注入语句先执行）。实际发生叠加的只有 `success`（`be`，配合 `ruleKey` 注入，`success` 本身不是注入键，所以正常生效）。

---

#### 6. 别名（alias）清单

169 个方法中 20 个声明了 alias（**注意：alias 不替换 Java 名，两个名字同时可见**）。其中 3 个与自身 Java 名相同（冗余声明），`refresh` 重复 2 次且冲突，因此净新增 JS 名 16 个。

这一点极易复刻错：`getFunctionStr()` 先用 Java 方法名生成 `function <JavaName>(...)`，再追加 `var <alias> = <JavaName>;`。所以 `pdfh` 与 `parseDomForHtml` **同时存在**，`getCode` 与 `getResCode` 也同时存在。存量规则两种写法都有。

| Java 方法 | alias | 备注 |
|---|---|---|
| `fetchCodeByWebView` | `fcbw` |  |
| `fetchViaX5` | `fetchViaX5` | 与 Java 名相同，冗余 |
| `getFetchViaX5Error` | `getFetchViaX5Error` | 与 Java 名相同，冗余 |
| `getX5PageHtml` | `getX5PageHtml` | 与 Java 名相同，冗余 |
| `getResCode` | `getCode` |  |
| `refreshPage` | `refresh` | **与 `setPageReverse` 冲突** |
| `addListener` | `listen` |  |
| `setError` | `error` |  |
| `fileExist` | `exist` |  |
| `batchFetch` | `bf` |  |
| `batchExecute` | `be` |  |
| `batchCacheM3u8` | `bcm` |  |
| `executeWebRule` | `ewr` |  |
| `parseDomForHtml` | `pdfh` |  |
| `parseDomForArray` | `pdfa` |  |
| `parseDom` | `pd` |  |
| `requireCache` | `rc` |  |
| `fetchCache` | `fc` |  |
| `xpathArray` | `xpa` |  |
| `setPageReverse` | `refresh` | **与 `setPageReverse` 冲突** |

---

#### 7. 别名冲突与重载

#### 7.1 唯一别名冲突：`refresh`

```java
// 第 1419 行
@JSAnnotation(alias = "refresh")
public void refreshPage(@Parameter("scrollTop") Object obj, @Parameter("ruleTitleKey") Object obj2)

// 第 3735 行
@JSAnnotation(alias = "refresh")
public void setPageReverse(@Parameter("reverse") Object obj)
```

`getAllFunctions()` 遍历 `getDeclaredMethods()`，生成为：

```javascript
function refreshPage(...) {...}
var refresh = refreshPage;
function setPageReverse(...) {...}
var refresh = setPageReverse;   // 后者覆盖前者
```

**因此 JS 里 `refresh(...)` 只可能调用到 `setPageReverse`，`refreshPage` 的别名被静默覆盖。**`getDeclaredMethods()` 的顺序在 JVM 规范中未定义，但在该 APK 上是固定顺序；复刻时若要 100% 兼容，需把 `refresh` 绑定到 `setPageReverse`，同时 `refreshPage` 只能通过 Java 名 `refreshPage` 调用。这是一个**真实存在的历史 bug**，且已固化进存量规则。

#### 7.2 Java 层重载（不影响 JS 表面，但影响 `getMethod` 解析）

| 方法名 | 重载 1 | 重载 2 | 是否带 @JSAnnotation |
|---|---|---|---|
| `putVar` | `putVar(Object)` L1035 | `putVar(Object,Object)` L1039 | 只有 2 参版带注解；1 参版是普通 Java 重载，JS 不可见 |
| `setError` | `setError(Object)` L1830 | `setError(Object,Object,Object,Object)` L1834 | 只有 4 参版带注解 |
| `batchExecute` | `batchExecute(JSONArray,JSONObject,...)` L2028（private/synthetic） | `batchExecute(Object,Object,Object,Object)` L2027 带注解 | 注解版是 void 的 JS 入口 |
| `fetch` | `fetch(String,Object)` L2374 返回 String，**无注解** | `fetch(String,Object,Object)` L2379 带注解 | 同名不同签名，但 JS 只有一个 `fetch` |

由于 `getFunctionStr` 生成的调用是 `ScriptAPI.getMethod("<JavaName>", [<完整Java类型数组>])`，类型数组参与签名匹配，因此这些重载不会串味；但**复刻桥接层时必须按「名字 + 参数类型数组」二维定位**，只按名字查找会命中错误的重载。

#### 7.3 参数未加 `@Parameter` 的方法（4 个）

有 4 个方法的部分或全部参数没写 `@Parameter`，因此 `getFunctionStr()` 不会为它们生成注入语句，参数名退化为 `param0..paramN`（反编译源码里保留的是 `str`/`obj`/`obj2`）。这**不影响调用**（位置传参照旧），但说明作者当时没打算给它们做名字自文档化：

| JS 名 | 位置 | Java 形参 | 实际语义（读实现得出） |
|---|---|---|---|
| `post` / `postRequest` / `postPC` | 0,1,2 | `String,Object,Object` | `url, postData(object), options`；三者共用 `post0()`，区别仅在 `postPC` 用 PC UA |
| `buildUrl` | 0,1 | `String,Object` | `baseUrl, paramsObject`，拼成带 query 的 URL |
| `createQRCode` | 1 | bare `@Parameter Object obj2` | 布尔开关：为 `false` 时弹出输入框让用户编辑文本，否则按传入 `text` 直接生成（默认走 input 框） |

`createQRCode` 的第二个参数是**唯一一个写了 `@Parameter` 但没写名字**的位置，`parameter.value()` 返回 `""`，不匹配任何注入键，因此不注入；同时它也没有 `defaultInt`，函数体里手工兜底成 `true`。

#### 7.4 无同名不同签名的 JS 表面重载

除 `refresh` 冲突外，168 个 JS 名互不重复（169 个 Java 名去重后 169 个，加上 16 个净新增 alias 名共 185 个可见名，其中 `refresh` 撞名导致 1 个丢失）——这套 API 刻意避开了「一个名字多种行为」的设计。需要多态时采用**新名字 + 后缀**策略（如 `setResult` / `setHomeResult` / `setSearchResult` / `setPreResult` / `setLastChapterResult`，以及 `pd` / `_pd` / `pdfh` / `_pdfh` 的「带下划线 = 底层版」约定）。

---

#### 8. 复刻检查清单

1. **命名**：**Java 方法名总是存在**；`alias` 非空时**额外**生成 `var <alias> = <JavaName>;`，两者同时可见（不是替换关系）。
2. **参数绑定**：位置绑定，形参名 `param0..N`；`@Parameter.value` 只对 7 个注入键生效。
3. **注入**：5 个强制覆盖键必须在调用前无条件赋值；`urlKey`/`dirKey` 用 `||` 兜底。
4. **默认值**：`defaultValue` → `|| "x"`；`defaultInt` → `!= null ? : N`；顺序在注入之后。
5. **返回封送**：6 种 ReturnType 各写一条通道，`STRING` 带 `InputStream` 直返，`BOOL` 用 `'true'` 字符串比较。
6. **全局环境**：`MY_RULE`、`MY_TICKET`、`CALLBACK_KEY`、`MY_URL`、`MY_HOME`、`MY_TYPE`、`MY_UA`、`MOBILE_UA`、`PC_UA`、`MY_PARAMS` 必须先注入。
7. **插件层**：每个规则执行末尾 `eval(getJsPlugin())` + `eval(getJsLazyPlugin())`（`assets/Hikerurl.js`、`assets/plugin.js`）。
8. **已知偏差**：`refresh` 别名冲突（绑定到 `setPageReverse`）；`png2Ts` 注解 VOID 但 Java 返回 String（丢弃）。

---

#### 附录 A：全量注册表（按源码行号顺序，机读友好）

列含义：`#` 序号、`JS 名`、`Java 名`、`Ret`（ReturnType）、`参数(位置顺序, ↑=注入)`、`JS 实参`（去掉强制注入后的个数）、`组`、`行`。

| # | JS 名 | Java 名 | Ret | 参数 | 位置 | JS 实参 | 必传 | 组 | 行 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `decodeImg` | `decodeImg` | STRING | `t` | 1 | 1 | 1 | 媒体 | 293 |
| 2 | `fcbw` | `fetchCodeByWebView` | STRING | `url, options` | 2 | 2 | 2 | 网络请求 | 298 |
| 3 | `fetchViaX5` | `fetchViaX5` | STRING | `url, options` | 2 | 2 | 2 | 网络请求 | 303 |
| 4 | `getFetchViaX5Error` | `getFetchViaX5Error` | STRING | `—` | 0 | 0 | 0 | 网络请求 | 327 |
| 5 | `getX5PageHtml` | `getX5PageHtml` | STRING | `—` | 0 | 0 | 0 | 网络请求 | 336 |
| 6 | `hjImgBatchLoad` | `hjImgBatchLoad` | STRING | `u, r` | 2 | 2 | 2 | 文件 | 345 |
| 7 | `hjImgCacheHit` | `hjImgCacheHit` | STRING | `u` | 1 | 1 | 1 | 文件 | 358 |
| 8 | `hjImgDecode` | `hjImgDecode` | STRING | `t` | 1 | 1 | 1 | 媒体 | 367 |
| 9 | `hjImgLoad` | `hjImgLoad` | STRING | `u, r` | 2 | 2 | 2 | 文件 | 372 |
| 10 | `loadImg` | `loadImg` | STRING | `u, r` | 2 | 2 | 2 | 文件 | 385 |
| 11 | `getCode` | `getResCode` | STRING | `callbackKey↑` | 1 | 0 | 0 | 存储 | 914 |
| 12 | `getUrl` | `getUrl` | STRING | `urlKey↑?` | 1 | 1 | 0 | 网络请求 | 919 |
| 13 | `getParam` | `getParam` | STRING | `key, defaultValue, urlKey↑?` | 3 | 3 | 2 | 网络请求 | 924 |
| 14 | `getJsPlugin` | `getJsPlugin` | STRING | `—` | 0 | 0 | 0 | 系统集成 | 934 |
| 15 | `getJsLazyPlugin` | `getJsLazyPlugin` | STRING | `—` | 0 | 0 | 0 | 系统集成 | 942 |
| 16 | `getVar` | `getVar` | STRING | `o, defaultVal` | 2 | 2 | 2 | 存储 | 950 |
| 17 | `getCookie` | `getCookie` | STRING | `o` | 1 | 1 | 1 | 网络请求 | 974 |
| 18 | `getMyVar` | `getMyVar` | STRING | `o, defaultVal, ruleTitleKey↑` | 3 | 2 | 2 | 存储 | 979 |
| 19 | `putMyVar` | `putMyVar` | VOID | `o, o2, ruleTitleKey↑` | 3 | 2 | 2 | 存储 | 989 |
| 20 | `listMyVarKeys` | `listMyVarKeys` | JSON | `ruleTitleKey↑` | 1 | 0 | 0 | 存储 | 998 |
| 21 | `clearMyVar` | `clearMyVar` | VOID | `o, ruleTitleKey↑` | 2 | 1 | 1 | 存储 | 1019 |
| 22 | `putVar` | `putVar` | VOID | `o, o2` | 2 | 2 | 2 | 存储 | 1039 |
| 23 | `clearVar` | `clearVar` | VOID | `o` | 1 | 1 | 1 | 存储 | 1054 |
| 24 | `showLoading` | `showLoading` | VOID | `o, ruleTitleKey↑` | 2 | 1 | 1 | UI交互 | 1062 |
| 25 | `hideLoading` | `hideLoading` | VOID | `—` | 0 | 0 | 0 | UI交互 | 1072 |
| 26 | `putVar2` | `putVar2` | VOID | `o1, o2` | 2 | 2 | 2 | 存储 | 1077 |
| 27 | `decodeStr` | `decodeStr` | STRING | `o1, o2="UTF-8"` | 2 | 2 | 1 | 加密编码 | 1093 |
| 28 | `encodeStr` | `encodeStr` | STRING | `o1, o2="UTF-8"` | 2 | 2 | 1 | 加密编码 | 1109 |
| 29 | `base64Decode` | `base64Decode` | STRING | `o1` | 1 | 1 | 1 | 加密编码 | 1125 |
| 30 | `base64Encode` | `base64Encode` | STRING | `o1` | 1 | 1 | 1 | 加密编码 | 1134 |
| 31 | `aesDecode` | `aesDecode` | STRING | `o1, o2` | 2 | 2 | 2 | 加密编码 | 1143 |
| 32 | `getCryptoJS` | `getCryptoJS` | STRING | `—` | 0 | 0 | 0 | 加密编码 | 1156 |
| 33 | `aesEncode` | `aesEncode` | STRING | `o1, o2` | 2 | 2 | 2 | 加密编码 | 1165 |
| 34 | `rsaEncrypt` | `rsaEncrypt` | STRING | `data, key, options` | 3 | 3 | 3 | 加密编码 | 1182 |
| 35 | `rsaDecrypt` | `rsaDecrypt` | STRING | `encryptBase64Data, key, options` | 3 | 3 | 3 | 加密编码 | 1291 |
| 36 | `refreshX5WebView` | `refreshX5WebView` | VOID | `url` | 1 | 1 | 1 | 网络请求 | 1396 |
| 37 | `refreshVideoSource` | `refreshVideoSource` | VOID | `url, headers` | 2 | 2 | 2 | UI交互 | 1401 |
| 38 | `refreshX5Desc` | `refreshX5Desc` | VOID | `desc` | 1 | 1 | 1 | 网络请求 | 1414 |
| 39 | `refresh` | `refreshPage` | VOID | `scrollTop, ruleTitleKey↑` | 2 | 1 | 1 | UI交互 | 1419 |
| 40 | `toast` | `toast` | VOID | `str, ruleTitleKey↑` | 2 | 1 | 1 | UI交互 | 1427 |
| 41 | `back` | `back` | VOID | `refreshPage` | 1 | 1 | 1 | UI交互 | 1438 |
| 42 | `backToHome` | `backToHome` | VOID | `—` | 0 | 0 | 0 | UI交互 | 1444 |
| 43 | `setStrResult` | `setStrResult` | VOID | `o, callbackKey↑, ruleKey↑` | 3 | 1 | 1 | 结果回传 | 1453 |
| 44 | `log` | `log` | VOID | `o, ruleKey↑` | 2 | 1 | 1 | 结果回传 | 1475 |
| 45 | `setLastChapterResult` | `setLastChapterResult` | VOID | `o, callbackKey↑, ruleKey↑` | 3 | 1 | 1 | 结果回传 | 1501 |
| 46 | `setPreResult` | `setPreResult` | VOID | `o, callbackKey↑, ruleKey↑, typeKey↑` | 4 | 1 | 1 | 结果回传 | 1506 |
| 47 | `setResult` | `setResult` | VOID | `o, callbackKey↑, ruleKey↑, typeKey↑` | 4 | 1 | 1 | 结果回传 | 1514 |
| 48 | `listen` | `addListener` | VOID | `event, listener, callbackKey↑` | 3 | 2 | 2 | 结果回传 | 1525 |
| 49 | `setHomeResult` | `setHomeResult` | VOID | `o, callbackKey↑, ruleKey↑, typeKey↑` | 4 | 1 | 1 | 结果回传 | 1538 |
| 50 | `setSearchResult` | `setSearchResult` | VOID | `o, callbackKey↑, ruleKey↑, typeKey↑` | 4 | 1 | 1 | 结果回传 | 1547 |
| 51 | `updateItem` | `updateItem` | VOID | `id, o` | 2 | 2 | 2 | 结果回传 | 1556 |
| 52 | `addItemAfter` | `addItemAfter` | VOID | `id, o` | 2 | 2 | 2 | 结果回传 | 1584 |
| 53 | `addItemBefore` | `addItemBefore` | VOID | `id, o` | 2 | 2 | 2 | 结果回传 | 1589 |
| 54 | `deleteItem` | `deleteItem` | VOID | `o, ruleKey↑` | 2 | 1 | 1 | 结果回传 | 1627 |
| 55 | `deleteItemByCls` | `deleteItemByCls` | VOID | `o` | 1 | 1 | 1 | 结果回传 | 1658 |
| 56 | `_findItem` | `_findItem` | JSON | `o` | 1 | 1 | 1 | 结果回传 | 1669 |
| 57 | `_findItemsByCls` | `_findItemsByCls` | JSON | `o` | 1 | 1 | 1 | 结果回传 | 1682 |
| 58 | `error` | `setError` | VOID | `o, callbackKey↑, ruleKey↑, evalKey↑` | 4 | 1 | 1 | 结果回传 | 1834 |
| 59 | `copy` | `copy` | VOID | `o, ruleTitleKey↑` | 2 | 1 | 1 | UI交互 | 1904 |
| 60 | `saveImage` | `saveImage` | VOID | `url, path` | 2 | 2 | 2 | 文件 | 1915 |
| 61 | `exist` | `fileExist` | BOOL | `path, ruleTitleKey↑` | 2 | 1 | 1 | 文件 | 1926 |
| 62 | `bf` | `batchFetch` | JSON | `params, threadNum, ruleKey↑` | 3 | 2 | 2 | 网络请求 | 1994 |
| 63 | `syncExecute` | `syncExecute` | OBJECT | `task` | 1 | 1 | 1 | 网络请求 | 2007 |
| 64 | `be` | `batchExecute` | VOID | `tasks, listener0, success=0, ruleKey↑` | 4 | 3 | 2 | 网络请求 | 2027 |
| 65 | `confirm` | `confirm` | VOID | `ev, ruleTitleKey↑` | 2 | 1 | 1 | UI交互 | 2161 |
| 66 | `showSelectOptions` | `showSelectOptions` | VOID | `ev, ruleTitleKey↑` | 2 | 1 | 1 | UI交互 | 2171 |
| 67 | `request` | `request` | STRING | `url, options, ruleKey↑` | 3 | 2 | 2 | 网络请求 | 2241 |
| 68 | `fetchPC` | `fetchPC` | STRING | `url, options, ruleKey↑` | 3 | 2 | 2 | 网络请求 | 2246 |
| 69 | `cacheM3u8` | `cacheM3u8` | STRING | `url, options, fileName="a", ruleKey↑` | 4 | 3 | 2 | 媒体 | 2312 |
| 70 | `fixM3u8` | `fixM3u8` | STRING | `url, content` | 2 | 2 | 2 | 媒体 | 2321 |
| 71 | `bcm` | `batchCacheM3u8` | JSON | `params, ruleKey↑` | 2 | 1 | 1 | 媒体 | 2326 |
| 72 | `post` | `post` | STRING | `arg0, arg1, arg2` | 3 | 3 | 3 | 网络请求 | 2340 |
| 73 | `postRequest` | `postRequest` | STRING | `arg0, arg1, arg2` | 3 | 3 | 3 | 网络请求 | 2345 |
| 74 | `postPC` | `postPC` | STRING | `arg0, arg1, arg2` | 3 | 3 | 3 | 网络请求 | 2350 |
| 75 | `buildUrl` | `buildUrl` | STRING | `arg0, arg1` | 2 | 2 | 2 | 网络请求 | 2355 |
| 76 | `fetch` | `fetch` | STRING | `url, options, ruleKey↑` | 3 | 2 | 2 | 网络请求 | 2379 |
| 77 | `closeMe` | `closeMe` | VOID | `obj` | 1 | 1 | 1 | UI交互 | 2400 |
| 78 | `fetchCookie` | `fetchCookie` | STRING | `url, options, ruleKey↑` | 3 | 2 | 2 | 网络请求 | 2411 |
| 79 | `ewr` | `executeWebRule` | STRING | `url, rule, options` | 3 | 3 | 3 | 网络请求 | 2454 |
| 80 | `writeFile` | `writeFile` | VOID | `filePath, content, mode=1` | 3 | 3 | 2 | 文件 | 2539 |
| 81 | `writeHexFile` | `writeHexFile` | VOID | `filePath, content` | 2 | 2 | 2 | 文件 | 2544 |
| 82 | `getPath` | `getPath` | STRING | `filePath` | 1 | 1 | 1 | 文件 | 2554 |
| 83 | `saveFile` | `saveFile` | VOID | `filePath, content, mode=1, ruleTitleKey↑` | 4 | 3 | 2 | 文件 | 2566 |
| 84 | `readFile` | `readFile` | STRING | `filePath, mode=1, ruleTitleKey↑` | 3 | 2 | 1 | 文件 | 2576 |
| 85 | `deleteFile` | `deleteFile` | VOID | `filePath, ruleTitleKey↑` | 2 | 1 | 1 | 文件 | 2585 |
| 86 | `setPageTitle` | `setPageTitle` | VOID | `title` | 1 | 1 | 1 | UI交互 | 2676 |
| 87 | `getPageTitle` | `getPageTitle` | STRING | `—` | 0 | 0 | 0 | UI交互 | 2681 |
| 88 | `setPagePicUrl` | `setPagePicUrl` | VOID | `title` | 1 | 1 | 1 | UI交互 | 2686 |
| 89 | `setLastChapterRule` | `setLastChapterRule` | VOID | `rule` | 1 | 1 | 1 | UI交互 | 2691 |
| 90 | `setPageParams` | `setPageParams` | VOID | `t` | 1 | 1 | 1 | UI交互 | 2696 |
| 91 | `pdfh` | `parseDomForHtml` | STRING | `o1, o2` | 2 | 2 | 2 | 解析 | 2706 |
| 92 | `pdfa` | `parseDomForArray` | JSON | `o1, o2` | 2 | 2 | 2 | 解析 | 2713 |
| 93 | `pd` | `parseDom` | STRING | `o1, o2, urlKey↑?` | 3 | 3 | 2 | 解析 | 2723 |
| 94 | `_pdfh` | `_pdfh` | STRING | `o1, o2` | 2 | 2 | 2 | 解析 | 2733 |
| 95 | `_pd` | `_pd` | STRING | `o1, o2, o3` | 3 | 3 | 3 | 解析 | 2740 |
| 96 | `_pdfa` | `_pdfa` | JSON | `o1, o2` | 2 | 2 | 2 | 解析 | 2751 |
| 97 | `_pdfl` | `_pdfl` | JSON | `o1, o2, o3, o4, o5` | 5 | 5 | 5 | 解析 | 2761 |
| 98 | `joinUrl` | `joinUrl` | STRING | `o1, o2` | 2 | 2 | 2 | 解析 | 2774 |
| 99 | `getUaObject` | `getUaObject` | STRING | `—` | 0 | 0 | 0 | 解析 | 2784 |
| 100 | `hasHomeSub` | `hasHomeSub` | BOOL | `url` | 1 | 1 | 1 | 存储 | 2792 |
| 101 | `getHomeSub` | `getHomeSub` | JSON | `—` | 0 | 0 | 0 | 存储 | 2813 |
| 102 | `getPastes` | `getPastes` | JSON | `—` | 0 | 0 | 0 | 存储 | 2818 |
| 103 | `parsePaste` | `parsePaste` | STRING | `url` | 1 | 1 | 1 | 存储 | 2823 |
| 104 | `sharePaste` | `sharePaste` | STRING | `content, paste` | 2 | 2 | 2 | 存储 | 2828 |
| 105 | `getLastRules` | `getLastRules` | JSON | `c` | 1 | 1 | 1 | 存储 | 2837 |
| 106 | `getRuleCount` | `getRuleCount` | STRING | `—` | 0 | 0 | 0 | 存储 | 2859 |
| 107 | `getItem` | `getItem` | STRING | `key, def, ruleTitleKey↑` | 3 | 2 | 2 | 存储 | 2864 |
| 108 | `clearItem` | `clearItem` | VOID | `key, ruleTitleKey↑` | 2 | 1 | 1 | 存储 | 2882 |
| 109 | `setItem` | `setItem` | VOID | `key, v, ruleTitleKey↑` | 3 | 2 | 2 | 存储 | 2900 |
| 110 | `setPublicItem` | `setPublicItem` | VOID | `key, v` | 2 | 2 | 2 | 存储 | 2905 |
| 111 | `getPublicItem` | `getPublicItem` | STRING | `key, v` | 2 | 2 | 2 | 存储 | 2921 |
| 112 | `clearPublicItem` | `clearPublicItem` | VOID | `key` | 1 | 1 | 1 | 存储 | 2939 |
| 113 | `getAppVersion` | `getAppVersion` | Num | `—` | 0 | 0 | 0 | 系统集成 | 2983 |
| 114 | `getColTypes` | `getColTypes` | JSON | `—` | 0 | 0 | 0 | 系统集成 | 2994 |
| 115 | `isLogin` | `isLogin` | BOOL | `—` | 0 | 0 | 0 | 系统集成 | 2999 |
| 116 | `requireDownload` | `requireDownload` | VOID | `u, p, headers` | 3 | 3 | 3 | 文件 | 3004 |
| 117 | `downloadFile` | `downloadFile` | VOID | `u, p, headers` | 3 | 3 | 3 | 文件 | 3012 |
| 118 | `loadJavaClass` | `loadJavaClass` | OBJECT | `p, c, so, ruleTitleKey↑` | 4 | 3 | 3 | 模块加载 | 3076 |
| 119 | `findJavaClass` | `findJavaClass` | OBJECT | `p, c, so, ruleTitleKey↑` | 4 | 3 | 3 | 模块加载 | 3103 |
| 120 | `evalPrivateJS` | `evalPrivateJS` | OBJECT | `c, evalKey↑` | 2 | 1 | 1 | 加密编码 | 3168 |
| 121 | `hexToBytes` | `hexToBytes` | OBJECT | `c, evalKey↑` | 2 | 1 | 1 | 加密编码 | 3176 |
| 122 | `hexToBase64` | `hexToBase64` | STRING | `c` | 1 | 1 | 1 | 加密编码 | 3184 |
| 123 | `require` | `require` | OBJECT | `c, options, v=0, ruleTitleKey↑, evalKey↑` | 5 | 3 | 2 | 模块加载 | 3193 |
| 124 | `deleteCache` | `deleteCache` | VOID | `c="-1", ruleTitleKey↑` | 2 | 1 | 0 | 模块加载 | 3198 |
| 125 | `rc` | `requireCache` | OBJECT | `c, h, options, v=0, ruleTitleKey↑, evalKey↑` | 6 | 4 | 3 | 模块加载 | 3208 |
| 126 | `fc` | `fetchCache` | STRING | `c, h, options, v=0, ruleTitleKey↑, evalKey↑` | 6 | 4 | 3 | 模块加载 | 3238 |
| 127 | `getIP` | `getIP` | STRING | `—` | 0 | 0 | 0 | 网络请求 | 3252 |
| 128 | `md5` | `md5` | STRING | `c` | 1 | 1 | 1 | 加密编码 | 3369 |
| 129 | `getPrivateJS` | `getPrivateJS` | STRING | `c` | 1 | 1 | 1 | 加密编码 | 3374 |
| 130 | `xpath` | `xpath` | OBJECT | `html, exp, type="string"` | 3 | 3 | 2 | 解析 | 3379 |
| 131 | `xpa` | `xpathArray` | JSON | `html, exp` | 2 | 2 | 2 | 解析 | 3400 |
| 132 | `getHome` | `getHome` | STRING | `url, urlKey↑?` | 2 | 2 | 1 | 网络请求 | 3414 |
| 133 | `buildWebDav` | `buildWebDav` | OBJECT | `url, user, pwd` | 3 | 3 | 3 | 模块加载 | 3426 |
| 134 | `cacheCode0` | `cacheCode0` | VOID | `code` | 1 | 1 | 1 | 存储 | 3439 |
| 135 | `getCpuAbi` | `getCpuAbi` | STRING | `—` | 0 | 0 | 0 | 系统集成 | 3446 |
| 136 | `getSearchMode` | `getSearchMode` | Num | `—` | 0 | 0 | 0 | 系统集成 | 3451 |
| 137 | `setSearchMode` | `setSearchMode` | VOID | `mode=0` | 1 | 1 | 0 | 系统集成 | 3456 |
| 138 | `searchContains` | `searchContains` | BOOL | `text, key, ignoreCase` | 3 | 3 | 3 | 解析 | 3468 |
| 139 | `getEpubChapters` | `getEpubChapters` | JSON | `path` | 1 | 1 | 1 | 解析 | 3474 |
| 140 | `getEpubContent0` | `getEpubContent0` | STRING | `path, url` | 2 | 2 | 2 | 解析 | 3479 |
| 141 | `getEpubMetadata` | `getEpubMetadata` | JSON | `path` | 1 | 1 | 1 | 解析 | 3485 |
| 142 | `registerDNS` | `registerDNS` | VOID | `options, ruleTitleKey↑` | 2 | 1 | 1 | 网络请求 | 3494 |
| 143 | `justTestSign` | `justTestSign` | STRING | `appId, devId, userId` | 3 | 3 | 3 | 加密编码 | 3516 |
| 144 | `registerTask` | `registerTask` | VOID | `id, time=10000, js` | 3 | 3 | 2 | 任务调度 | 3535 |
| 145 | `unRegisterTask` | `unRegisterTask` | VOID | `id` | 1 | 1 | 1 | 任务调度 | 3559 |
| 146 | `startProxyServer` | `startProxyServer` | STRING | `js` | 1 | 1 | 1 | 网络请求 | 3568 |
| 147 | `ipping` | `ipping` | BOOL | `ip, h=3000` | 2 | 2 | 1 | 任务调度 | 3601 |
| 148 | `getPrivacyPasswordLen` | `getPrivacyPasswordLen` | Num | `—` | 0 | 0 | 0 | 系统集成 | 3621 |
| 149 | `checkPrivacyPassword` | `checkPrivacyPassword` | BOOL | `p` | 1 | 1 | 1 | 系统集成 | 3630 |
| 150 | `addWebProxyRule` | `addWebProxyRule` | VOID | `c` | 1 | 1 | 1 | 网络请求 | 3667 |
| 151 | `removeWebProxyRule` | `removeWebProxyRule` | VOID | `c` | 1 | 1 | 1 | 网络请求 | 3680 |
| 152 | `refreshWebProxyRule` | `refreshWebProxyRule` | VOID | `—` | 0 | 0 | 0 | 网络请求 | 3689 |
| 153 | `png2Ts` | `png2Ts` | VOID | `c, headers` | 2 | 2 | 2 | 媒体 | 3694 |
| 154 | `refreshVideoUrl` | `refreshVideoUrl` | VOID | `c, r` | 2 | 2 | 2 | UI交互 | 3719 |
| 155 | `refresh` | `setPageReverse` | VOID | `reverse` | 1 | 1 | 1 | UI交互 | 3735 |
| 156 | `publishRule` | `publishRule` | VOID | `c, ruleTitleKey↑` | 2 | 1 | 1 | 存储 | 3741 |
| 157 | `openAppIntent` | `openAppIntent` | BOOL | `p, a, param, ruleTitleKey↑` | 4 | 3 | 3 | UI交互 | 3760 |
| 158 | `createQRCode` | `createQRCode` | VOID | `text, arg1` | 2 | 2 | 2 | UI交互 | 3831 |
| 159 | `createQRCodeToFile` | `createQRCodeToFile` | STRING | `text` | 1 | 1 | 1 | UI交互 | 3883 |
| 160 | `startQRScanPage` | `startQRScanPage` | VOID | `—` | 0 | 0 | 0 | UI交互 | 3908 |
| 161 | `toCorrectJSONString` | `toCorrectJSONString` | STRING | `text` | 1 | 1 | 1 | 解析 | 3933 |
| 162 | `getCurrentActivity` | `getCurrentActivity` | OBJECT | `ruleTitleKey↑` | 1 | 0 | 0 | UI交互 | 3949 |
| 163 | `shareDirectory` | `shareDirectory` | VOID | `p, p2` | 2 | 2 | 2 | 文件 | 3966 |
| 164 | `copyFiles` | `copyFiles` | Num | `p, p2, dirKey↑?` | 3 | 3 | 2 | 文件 | 4017 |
| 165 | `refreshReadData` | `refreshReadData` | VOID | `p` | 1 | 1 | 1 | UI交互 | 4053 |
| 166 | `proxyClearM3u8` | `proxyClearM3u8` | STRING | `u, h, r` | 3 | 3 | 3 | 媒体 | 4061 |
| 167 | `isVideoOrMusic` | `isVideoOrMusic` | BOOL | `u` | 1 | 1 | 1 | 媒体 | 4093 |
| 168 | `initChaquopy` | `initChaquopy` | VOID | `u` | 1 | 1 | 1 | 文件 | 4101 |
| 169 | `isShorthand` | `isShorthand` | BOOL | `u` | 1 | 1 | 1 | 媒体 | 4124 |

---

#### 附录 B：JS 端 API 名索引（字母序，含 alias 重定向）

| JS 名 | → Java 方法 | 组 |
|---|---|---|
| `_findItem` | `_findItem` | 结果回传 |
| `_findItemsByCls` | `_findItemsByCls` | 结果回传 |
| `_pd` | `_pd` | 解析 |
| `_pdfa` | `_pdfa` | 解析 |
| `_pdfh` | `_pdfh` | 解析 |
| `_pdfl` | `_pdfl` | 解析 |
| `addItemAfter` | `addItemAfter` | 结果回传 |
| `addItemBefore` | `addItemBefore` | 结果回传 |
| `addWebProxyRule` | `addWebProxyRule` | 网络请求 |
| `aesDecode` | `aesDecode` | 加密编码 |
| `aesEncode` | `aesEncode` | 加密编码 |
| `back` | `back` | UI交互 |
| `backToHome` | `backToHome` | UI交互 |
| `base64Decode` | `base64Decode` | 加密编码 |
| `base64Encode` | `base64Encode` | 加密编码 |
| `bcm` | `batchCacheM3u8（alias）` | 媒体 |
| `be` | `batchExecute（alias）` | 网络请求 |
| `bf` | `batchFetch（alias）` | 网络请求 |
| `buildUrl` | `buildUrl` | 网络请求 |
| `buildWebDav` | `buildWebDav` | 模块加载 |
| `cacheCode0` | `cacheCode0` | 存储 |
| `cacheM3u8` | `cacheM3u8` | 媒体 |
| `checkPrivacyPassword` | `checkPrivacyPassword` | 系统集成 |
| `clearItem` | `clearItem` | 存储 |
| `clearMyVar` | `clearMyVar` | 存储 |
| `clearPublicItem` | `clearPublicItem` | 存储 |
| `clearVar` | `clearVar` | 存储 |
| `closeMe` | `closeMe` | UI交互 |
| `confirm` | `confirm` | UI交互 |
| `copy` | `copy` | UI交互 |
| `copyFiles` | `copyFiles` | 文件 |
| `createQRCode` | `createQRCode` | UI交互 |
| `createQRCodeToFile` | `createQRCodeToFile` | UI交互 |
| `decodeImg` | `decodeImg` | 媒体 |
| `decodeStr` | `decodeStr` | 加密编码 |
| `deleteCache` | `deleteCache` | 模块加载 |
| `deleteFile` | `deleteFile` | 文件 |
| `deleteItem` | `deleteItem` | 结果回传 |
| `deleteItemByCls` | `deleteItemByCls` | 结果回传 |
| `downloadFile` | `downloadFile` | 文件 |
| `encodeStr` | `encodeStr` | 加密编码 |
| `error` | `setError（alias）` | 结果回传 |
| `evalPrivateJS` | `evalPrivateJS` | 加密编码 |
| `ewr` | `executeWebRule（alias）` | 网络请求 |
| `exist` | `fileExist（alias）` | 文件 |
| `fc` | `fetchCache（alias）` | 模块加载 |
| `fcbw` | `fetchCodeByWebView（alias）` | 网络请求 |
| `fetch` | `fetch` | 网络请求 |
| `fetchCookie` | `fetchCookie` | 网络请求 |
| `fetchPC` | `fetchPC` | 网络请求 |
| `fetchViaX5` | `fetchViaX5` | 网络请求 |
| `findJavaClass` | `findJavaClass` | 模块加载 |
| `fixM3u8` | `fixM3u8` | 媒体 |
| `getAppVersion` | `getAppVersion` | 系统集成 |
| `getCode` | `getResCode（alias）` | 存储 |
| `getColTypes` | `getColTypes` | 系统集成 |
| `getCookie` | `getCookie` | 网络请求 |
| `getCpuAbi` | `getCpuAbi` | 系统集成 |
| `getCryptoJS` | `getCryptoJS` | 加密编码 |
| `getCurrentActivity` | `getCurrentActivity` | UI交互 |
| `getEpubChapters` | `getEpubChapters` | 解析 |
| `getEpubContent0` | `getEpubContent0` | 解析 |
| `getEpubMetadata` | `getEpubMetadata` | 解析 |
| `getFetchViaX5Error` | `getFetchViaX5Error` | 网络请求 |
| `getHome` | `getHome` | 网络请求 |
| `getHomeSub` | `getHomeSub` | 存储 |
| `getIP` | `getIP` | 网络请求 |
| `getItem` | `getItem` | 存储 |
| `getJsLazyPlugin` | `getJsLazyPlugin` | 系统集成 |
| `getJsPlugin` | `getJsPlugin` | 系统集成 |
| `getLastRules` | `getLastRules` | 存储 |
| `getMyVar` | `getMyVar` | 存储 |
| `getPageTitle` | `getPageTitle` | UI交互 |
| `getParam` | `getParam` | 网络请求 |
| `getPastes` | `getPastes` | 存储 |
| `getPath` | `getPath` | 文件 |
| `getPrivacyPasswordLen` | `getPrivacyPasswordLen` | 系统集成 |
| `getPrivateJS` | `getPrivateJS` | 加密编码 |
| `getPublicItem` | `getPublicItem` | 存储 |
| `getRuleCount` | `getRuleCount` | 存储 |
| `getSearchMode` | `getSearchMode` | 系统集成 |
| `getUaObject` | `getUaObject` | 解析 |
| `getUrl` | `getUrl` | 网络请求 |
| `getVar` | `getVar` | 存储 |
| `getX5PageHtml` | `getX5PageHtml` | 网络请求 |
| `hasHomeSub` | `hasHomeSub` | 存储 |
| `hexToBase64` | `hexToBase64` | 加密编码 |
| `hexToBytes` | `hexToBytes` | 加密编码 |
| `hideLoading` | `hideLoading` | UI交互 |
| `hjImgBatchLoad` | `hjImgBatchLoad` | 文件 |
| `hjImgCacheHit` | `hjImgCacheHit` | 文件 |
| `hjImgDecode` | `hjImgDecode` | 媒体 |
| `hjImgLoad` | `hjImgLoad` | 文件 |
| `initChaquopy` | `initChaquopy` | 文件 |
| `ipping` | `ipping` | 任务调度 |
| `isLogin` | `isLogin` | 系统集成 |
| `isShorthand` | `isShorthand` | 媒体 |
| `isVideoOrMusic` | `isVideoOrMusic` | 媒体 |
| `joinUrl` | `joinUrl` | 解析 |
| `justTestSign` | `justTestSign` | 加密编码 |
| `listen` | `addListener（alias）` | 结果回传 |
| `listMyVarKeys` | `listMyVarKeys` | 存储 |
| `loadImg` | `loadImg` | 文件 |
| `loadJavaClass` | `loadJavaClass` | 模块加载 |
| `log` | `log` | 结果回传 |
| `md5` | `md5` | 加密编码 |
| `openAppIntent` | `openAppIntent` | UI交互 |
| `parsePaste` | `parsePaste` | 存储 |
| `pd` | `parseDom（alias）` | 解析 |
| `pdfa` | `parseDomForArray（alias）` | 解析 |
| `pdfh` | `parseDomForHtml（alias）` | 解析 |
| `png2Ts` | `png2Ts` | 媒体 |
| `post` | `post` | 网络请求 |
| `postPC` | `postPC` | 网络请求 |
| `postRequest` | `postRequest` | 网络请求 |
| `proxyClearM3u8` | `proxyClearM3u8` | 媒体 |
| `publishRule` | `publishRule` | 存储 |
| `putMyVar` | `putMyVar` | 存储 |
| `putVar` | `putVar` | 存储 |
| `putVar2` | `putVar2` | 存储 |
| `rc` | `requireCache（alias）` | 模块加载 |
| `readFile` | `readFile` | 文件 |
| `refresh` | `refreshPage（alias）` | UI交互 |
| `refresh` | `setPageReverse（alias）` | UI交互 |
| `refreshReadData` | `refreshReadData` | UI交互 |
| `refreshVideoSource` | `refreshVideoSource` | UI交互 |
| `refreshVideoUrl` | `refreshVideoUrl` | UI交互 |
| `refreshWebProxyRule` | `refreshWebProxyRule` | 网络请求 |
| `refreshX5Desc` | `refreshX5Desc` | 网络请求 |
| `refreshX5WebView` | `refreshX5WebView` | 网络请求 |
| `registerDNS` | `registerDNS` | 网络请求 |
| `registerTask` | `registerTask` | 任务调度 |
| `removeWebProxyRule` | `removeWebProxyRule` | 网络请求 |
| `request` | `request` | 网络请求 |
| `require` | `require` | 模块加载 |
| `requireDownload` | `requireDownload` | 文件 |
| `rsaDecrypt` | `rsaDecrypt` | 加密编码 |
| `rsaEncrypt` | `rsaEncrypt` | 加密编码 |
| `saveFile` | `saveFile` | 文件 |
| `saveImage` | `saveImage` | 文件 |
| `searchContains` | `searchContains` | 解析 |
| `setHomeResult` | `setHomeResult` | 结果回传 |
| `setItem` | `setItem` | 存储 |
| `setLastChapterResult` | `setLastChapterResult` | 结果回传 |
| `setLastChapterRule` | `setLastChapterRule` | UI交互 |
| `setPageParams` | `setPageParams` | UI交互 |
| `setPagePicUrl` | `setPagePicUrl` | UI交互 |
| `setPageTitle` | `setPageTitle` | UI交互 |
| `setPreResult` | `setPreResult` | 结果回传 |
| `setPublicItem` | `setPublicItem` | 存储 |
| `setResult` | `setResult` | 结果回传 |
| `setSearchMode` | `setSearchMode` | 系统集成 |
| `setSearchResult` | `setSearchResult` | 结果回传 |
| `setStrResult` | `setStrResult` | 结果回传 |
| `shareDirectory` | `shareDirectory` | 文件 |
| `sharePaste` | `sharePaste` | 存储 |
| `showLoading` | `showLoading` | UI交互 |
| `showSelectOptions` | `showSelectOptions` | UI交互 |
| `startProxyServer` | `startProxyServer` | 网络请求 |
| `startQRScanPage` | `startQRScanPage` | UI交互 |
| `syncExecute` | `syncExecute` | 网络请求 |
| `toast` | `toast` | UI交互 |
| `toCorrectJSONString` | `toCorrectJSONString` | 解析 |
| `unRegisterTask` | `unRegisterTask` | 任务调度 |
| `updateItem` | `updateItem` | 结果回传 |
| `writeFile` | `writeFile` | 文件 |
| `writeHexFile` | `writeHexFile` | 文件 |
| `xpa` | `xpathArray（alias）` | 解析 |
| `xpath` | `xpath` | 解析 |

