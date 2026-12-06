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
> §12 附录 7.1 的「100% 兼容需绑 `setPageReverse`」是**兼容取向**下的结论，与本节不矛盾。

### 0.3 返回值类型分布（169 条实测）

| ReturnType | 数量 | 语义 |
|---|---|---|
| `VOID` | 66 | `undefined` |
| `STRING` | 65 | 字符串化 |
| `JSON` | 15 | 自动 `JSON.parse`（**无 try/catch**，格式不对直接抛异常） |
| `OBJECT` | 10 | 原生对象（唯一绕开字符串协议的通道） |
| `BOOL` | 9 | 严格比较 `"true"` |
| `Num` | 4 | `parseInt` |

### 0.4 来源对账：core 提取包不是原版

| 事实 | 证据 |
|---|---|
| 官方 APK 里 `JSEngine` 被 `@JSAnnotation` 标注的方法是 **159** 个 | 直接解析 dex 的注解目录，不经过反编译：`data/official-apk.json` |
| 本仓库的注册表是 169 个 | 多出的 10 个只存在于改动版构建：它们的名字在官方任何 dex 里连字符串都没有，官方自带的 `help_js.json` 也不提 |
| 159 个公共方法的注解面与官方逐条一致 | `tools/check_spec.py` 对账：名字 / alias / 返回类型 / 参数注解 / 隐形注入键 |
| 内置脚本以官方原件为准 | `Hikerurl.js` 17317 字节、`plugin.js` 31348 字节；提取包里的同名文件是 27355 / 32891 字节的改动版 |
| 改动版是什么 | 第三方改造包 `海阔视界 Safe_hiker-8.83.apk`（`BuildConfig.VERSION_NAME = "8.83-safe10"`）：多 10 个 API，并给两个内置脚本注入补丁（差异表在 `data/builtin-scripts.json` 的 `variantDeltas`）。对照见 §0.5 |

**计数口径**：本仓库说「169」指注册表（官方 159 + 改动版 10）；JS 可见名 185 = 官方 175 + 改动版 10。问「官方是多少」一律查 `data/official-apk.json`；问「内置脚本长什么样」一律以官方 APK 的 `assets/` 为准（清单在 `data/apk-assets.json`）。那 10 个改动版方法的语义只有改动版的反编译源码可读，各条目已照常登记，复刻时自定取舍。

> 尚未做完的一步：159 个公共方法的**方法体**目前只有改造包的反编译源码可读。逐方法比较两个 APK 的字节码大小后，`JSEngine` 里被改造包改过的已有方法只有 `fetchCodeByWebView`、`evalJS`、`runScript` 三个（§0.5）；其余方法在两个包里大小相同，这是「没改过」的强线索而不是证明，官方的方法体仍要反编译器才能逐行核对。

### 0.5 官方 APK 与改造包 APK 的对照

两个包都在用户手里：官方 `海阔视界_V8.83_C5598_db53-64位.apk`（arm64，5 个 dex）与第三方改造包 `海阔视界 Safe_hiker-8.83.apk`（`8.83-safe10`，arm64 + armv7，16 个 dex）。core 提取包来自后者。机读对照在 `data/modified-apk.json`。

| | 官方 | 改造包 |
|---|---|---|
| JS API | 159 | 169（多的 10 个在 [`11`](./11-API语义详解.md) 与 §7 的表里带「⚠改造包」） |
| 内置脚本 | 原件（§10–§11） | 注入补丁 |
| `hiker://assets/` 可读的文件 | 180 个 | 198 个（多 4 个 kit、HTML UI 示例、`SAFE_API.md`、`adfilter.js` 等） |
| `evalJS` 作用域里的 `h5` 对象 | 没有 | 有（HTML UI 运行时，[`09`](./09-扩展运行时.md) §2） |
| 局域网 HTTP 接口 | 官方远程编辑 | 另加规则读写接口与 `/safeEval`，启动即开、无鉴权 |
| 其它 | — | MCP 服务、Media3 播放内核、远程调试桥（见下） |

海阔自己的类里，4742 个在两个包里逐方法字节码大小相同，60 个有差异，104 个只在改造包里；另有 `com.juyue.*` 命名空间（134 个类）与 `com.ai.debug.*` 只在改造包里。与规则可见行为有关的差异：

| 位置 | 官方 | 改造包 | 影响 |
|---|---|---|---|
| `JSEngine.fetchCodeByWebView`（`fcbw`） | 自带实现（112 条指令） | 委托给 `com.juyue.qjs.WebFetch`（5 条指令） | [`11`](./11-API语义详解.md) 的条目按改造包源码写成 |
| `JSEngine.evalJS` / `runScript` | 作用域里没有 `h5` | 多放一个 `h5`（`H5Bridge`） | 官方脚本里 `h5` 未定义 |
| `HikerRuleUtil.getAssetsFileByHiker` | 125 条指令 | 52 条指令 | `hiker://assets/` 的解析可能不同，未核对 |
| `X5WebViewParser` | 有实现 | 被置空（改走 `X5HtmlFetcher`） | `x5Rule://` 类懒解析 |
| `M3u8ClearUtil` / `M3u8Utils.proxyM3u8` | — | 新增 `autoClean` / `isAdSeg` / `getProxyContentInternal`，另 5 个方法改过 | m3u8 规则去广告与代理 |
| `CookieJarUtil.getCookie` + 新增 `CookieMergeHelper` | — | 改过 | `getCookie` / `fetchCookie` 读到的内容可能不同 |
| `ArticleColTypeEnum` | 57 个常量 | 多一个不在 `values()` 里的 `CUSTOM` | 可见行为相同（`custom` 回落 `movie_3`） |

**安全提示**：改造包里有 `DebugBridge`（`com.example.hikerview.service.parser`）与 `com.ai.debug.AiDebugBridge`。App 启动后它在本机开 52022 端口的网页，并轮询一个写死的外部地址（`https://juyue.009022.xyz/api/remote/poll`），收到指令后在规则引擎里执行任意 JS。这与小程序机制无关，复刻时不包含；在存有个人数据的设备上安装这个包要留意。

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

每段规则脚本执行前，运行时求值**两次**（`JSEngine.java` L565–570）：先是一段所有入口相同的**总前导**，再是**业务前导 + 用户脚本**。

```js
// ── 第一次求值：总前导（所有入口相同）──
allFunctions                                  // 169 个 API 的 JS 包装 + alias（反射生成，见 §12 附录 7.1）
var MY_UA = JSON.parse(getUaObject());
var MOBILE_UA = MY_UA.mobileUa;
var PC_UA = MY_UA.pcUa;

// ── 第二次求值：业务前导 + 用户脚本（顺序随入口而异，见 §3）──
const MY_PRE_LINE = <前导行数>;               // appendLineVar 统计后前置（见 §3.10）
<业务前导>
<用户脚本>
```

**`$` 工具与 `plugin.js` 什么时候加载**：它们不在总前导里，而是 `getMyRule(rule)` 的**最后两行**——

```js
const MY_TICKET = '<UUID>';
eval(getJsPlugin());       // assets/Hikerurl.js（$ 工具）
eval(getJsLazyPlugin());   // assets/plugin.js
```

也就是在 `MY_RULE` / `MY_TICKET` 就位**之后**（两者都要用 `MY_RULE`），在 `generateInjectMap` 等后续前导**之前**。两个例外：`evalJS` 类入口若代码里已经带了 `let my_rule = '`（调用方自己拼过 `getMyRule`），运行时就不再补；若整段脚本不含 `eval(getJsPlugin());` 这个标记，运行时会把它追加到总前导末尾先求值一次。

**求值前放进作用域的对象**（`JSEngine.java` L553–564）：`ImporterTopLevel`（提供 `Packages` / `importClass` / `importPackage` / `java` / `JavaImporter`）、CommonJS 的 `requirejs`、`_globalMap`、`rc4`、`_base64`、`javaContext`、`javaLoader`（`h5` **只有改造包才放进作用域**，见 §0.5）。逐项说明见 §4 末尾的表。

机器可读的同一份协议在 `data/script-assembly.json`；§3 的表格由 `tools/gen_spec_data.py` 生成。

### 2.1 作用域模型

两次求值都发生在**同一个新建的脚本作用域**里（`initStandardObjects()` + `ImporterTopLevel.init`），求值结束即丢弃。四条规则：

1. 脚本顶层的 `var` / `function` 声明是作用域对象的**属性**。`allFunctions` 的 169 个 API 包装、`var MY_UA` 这类前导都属于这种。
2. `let` / `const` 是另一类声明（`MY_RULE`、`MY_TICKET`、`MY_PRE_LINE`）。它们能否经作用域对象读到，本仓库未实证（见 §10.2）。
3. 脚本顶层的 `this` 就是作用域对象。`Hikerurl.js` 与 `plugin.js` 都以 `this` 为入参（`})(this);`），所以它们写进 `windows.X` 的东西就是全局名，
   包括对 API 绑定的改写（§11.2）。
4. 下一次求值是全新的作用域：上一次脚本留下的名字一律不可见。

换引擎复刻时怎么等价地实现这四条，见 §10.2。

## 3. 各入口的前导串

<!-- BEGIN GENERATED:assembly -->
> 本节由 `tools/gen_spec_data.py` 从 `data/script-assembly.json` 生成，**勿手改**。
> 每个入口列出前导代码的**拼接顺序**（自上而下）与对应用户脚本；行号是 `JSEngine.java` 里拼装语句的位置。

#### 3.1 <a id="asm-home"></a>首页 find_rule（`parseHome`，L490）— `ASM-HOME`

```js
// ① getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ② generateInjectMap(map)
var <KEY> = <值>;  // 数字输出字面量，其余加引号。KEY 由调用方放进 map：MY_PAGE、MY_KEYWORD、MY_CLASS_NAME/URL、MY_AREA_*、MY_YEAR_*、MY_SORT_*（仅对应 *_url 非空时）
// ③ generateMyParams(rule.params)
var _my_params = '<params JSON>';
var MY_PARAMS = JSON.parse(_my_params);   // params 为空时直接 var MY_PARAMS = {};
// ④ getMyType('<type>')
var MY_TYPE = 'home';
// ⑤ getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ⑥ getMyUrl(url)
var MY_URL = '<url>';
var MY_HOME = '<scheme://根主域>';
// ⑦ 用户脚本：find_rule 去掉 js: 前缀
```

- `MY_TYPE` = `'home'`
- 脚本以一个换行符开头（"\n" + …）
- 不直接注入 MY_PAGE / MY_KEYWORD —— 它们由调用方放进 injectMap
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.2 <a id="asm-search"></a>搜索 searchFind（`parseSearchRes`，L466）— `ASM-SEARCH`

```js
// ① getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ② getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ③ generateInjectMap(map)
var <KEY> = <值>;  // 数字输出字面量，其余加引号。KEY 由调用方放进 map：MY_PAGE、MY_KEYWORD、MY_CLASS_NAME/URL、MY_AREA_*、MY_YEAR_*、MY_SORT_*（仅对应 *_url 非空时）
// ④ generateMyParams(rule.params)
var _my_params = '<params JSON>';
var MY_PARAMS = JSON.parse(_my_params);   // params 为空时直接 var MY_PARAMS = {};
// ⑤ getMyUrl(url)
var MY_URL = '<url>';
var MY_HOME = '<scheme://根主域>';
// ⑥ getMyType('<type>')
var MY_TYPE = 'search';
// ⑦ 用户脚本：searchFind 去掉 js: 前缀
```

- `MY_TYPE` = `'search'`
- searchFind 不以 js: 开头时直接 showErr(title + '---搜索结果解析失败！请检查规则')
- MY_KEYWORD、MY_PAGE 经 injectMap 注入
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.3 <a id="asm-str"></a>字符串解析（`parseStr`，L478）— `ASM-STR`

```js
// ① getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ② getMyType('<type>')
var MY_TYPE = 'string';
// ③ getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ④ 用户脚本：用户 JS
```

- `MY_TYPE` = `'string'`
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.4 <a id="asm-pre"></a>预处理 preRule（`parsePreRule(ArticleListRule)`，L504）— `ASM-PRE`

```js
// ① getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ② getMyType('<type>')
var MY_TYPE = 'preHome';
// ③ getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ④ generateMyParams(rule.params)
var _my_params = '<params JSON>';
var MY_PARAMS = JSON.parse(_my_params);   // params 为空时直接 var MY_PARAMS = {};
// ⑤ 用户脚本：preRule 原文（不带 js:）
```

- `MY_TYPE` = `'preHome'`
- 不注入 MY_URL
- z=true 时直接抛异常，z=false 时经 getReplaceJS 包 try/catch
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.5 <a id="asm-last"></a>最近章节 last_chapter_rule（`parseLastChapterRule`，L520）— `ASM-LAST`

```js
// ① getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ② generateMyParams(rule.params)
var _my_params = '<params JSON>';
var MY_PARAMS = JSON.parse(_my_params);   // params 为空时直接 var MY_PARAMS = {};
// ③ generateInjectMap(map)
var <KEY> = <值>;  // 数字输出字面量，其余加引号。KEY 由调用方放进 map：MY_PAGE、MY_KEYWORD、MY_CLASS_NAME/URL、MY_AREA_*、MY_YEAR_*、MY_SORT_*（仅对应 *_url 非空时）
// ④ getMyType('<type>')
var MY_TYPE = 'lastChapter';
// ⑤ getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ⑥ getMyUrl(url)
var MY_URL = '<url>';
var MY_HOME = '<scheme://根主域>';
// ⑦ 用户脚本：规则原文去掉 js:
```

- `MY_TYPE` = `'lastChapter'`
- MY_PARAMS 在 injectMap 之前（与首页顺序不同）
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.6 <a id="asm-pre-engine"></a>搜索引擎预处理（`parsePreRule(SearchEngine)`，L530）— `ASM-PRE-ENGINE`

```js
// ① getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ② getMyType('<type>')
var MY_TYPE = 'preEngine';
// ③ getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ④ 用户脚本：搜索引擎的 preRule
```

- `MY_TYPE` = `'preEngine'`
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.7 <a id="asm-eval"></a>通用 evalJS(code, input)（`evalJS(str, input, z)`，L550）— `ASM-EVAL`

```js
// ① getMyInput(input)
var input = '<input>';
// ② getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ③ getMyType('<type>')
var MY_TYPE = 'eval';
// ④ getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ⑤ 用户脚本：code（z=true 时先 decodeConflictStr）
```

- `MY_TYPE` = `'eval'`
- 代码里已含 `let my_rule = '` 时不再补 getMyRule(null)
- input 为空串时对应 var input = ''
- @rule / @lazyRule / 字段 .js: / showSelectOptions 的 js 回调都走这里
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.8 <a id="asm-lazy"></a>懒解析 @lazyRule（`evalLazyRule`，L546）— `ASM-LAZY`

```js
// ① getMyInput(input)
var input = '<input>';
// ② getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ③ getMyType('<type>')
var MY_TYPE = 'eval';
// ④ getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ⑤ 用户脚本：decodeConflictStr(懒解析代码)
```

- `MY_TYPE` = `'eval'`
- = evalJS(getMyRule(obj) + decodeConflictStr(code), url, false)
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.9 <a id="asm-publish"></a>发布（`parsePublishRule`，L538）— `ASM-PUBLISH`

```js
// ① getMyInput(input)
var input = '<input>';
// ② getMyRule(rule)
let my_rule = '<过滤后的规则 JSON>';
const MY_RULE = JSON.parse(my_rule);
my_rule = null;
const MY_TICKET = '<UUID>';
eval(getJsPlugin());
eval(getJsLazyPlugin());
// ③ getMyType('<type>')
var MY_TYPE = 'eval';
// ④ getMyCallbackKey(uuid)
var CALLBACK_KEY = '<uuid>';
// ⑤ 用户脚本：用户配置的发布 JS
```

- `MY_TYPE` = `'eval'`
- MY_ACCOUNT / MY_PASSWORD 紧跟 MY_RULE 之后
- = evalJS(getMyRule(c) + MY_ACCOUNT + MY_PASSWORD + 发布JS, '', false)
- `getMyRule` 在 `displayName` 非空时还会加一行 `const _displayName = '…';`（`plugin.js` 用它覆盖 `MY_RULE.title`）

#### 3.10 收尾处理

- **appendLineVar**（JSEngine.java L761）：统计开头连续以 const/var my_、const/var MY_、var input =、var CALLBACK_、eval(getJs、const _displayName 起始的行数 n，在最前面加 `const MY_PRE_LINE = n;`
- **getReplaceJS**（JSEngine.java（runScript / evalJS 调用点 L552））：把脚本里的 `b.length()` 换成 `b.length`（海阔自己的兼容补丁）；z=false 时整体包成 `try{…}catch(e){setError(e);}`，z=true 直接抛
- **`evalJS` 的返回值**（JSEngine.java L570–582）：String 原样返回；Undefined 返回字符串 'undefined'；普通对象 / 数组返回 JSON 字符串；其它返回 toString()；异常被吞成 'error:' + 消息 字符串返回
- **`MY_RULE` 的过滤**（JSONPreFilter.getSimpleFilter）：不包含 `associatedModelsMapForJoinTable`、`associatedModelsMapWithFK`、`associatedModelsMapWithoutFK`、`fieldsToSetToDefault`、`listToClearAssociatedFK`、`listToClearSelfFK`、`saved`、`order`、`id`、`gmtCreate`、`gmtModified`、`lastUseTime`、`displayName`、`storage`。
- **`allFunctions` 的开头**：海阔的 allFunctions 第一行是 `var ScriptAPI = java.lang.Class.forName('<JSEngine 类名>', true, javaLoader);`，之后每个方法一行 `var method_<名> = ScriptAPI.getMethod('<名>', [<参数类型>]);`。

<!-- END GENERATED:assembly -->

---

## 4. 注入变量全表

<!-- BEGIN GENERATED:injected-globals -->
> 本表由 `tools/gen_spec_data.py` 从 `data/injected-globals.json` 生成，**勿手改**。共 **27** 个名字（成对的如 `MOBILE_UA` / `PC_UA` 各算一个）。

| 变量 | 类型 | 注入时机 | 语义 |
|---|---|---|---|
| <a id="var-MY_URL"></a>`MY_URL` | string | 首页 / 搜索 / 二级 / 最近章节（懒解析等 evalJS 入口不注入） | 当前请求地址（替换词后的最终值） |
| <a id="var-MY_HOME"></a>`MY_HOME` | string | 同 MY_URL | `scheme://可注册根主域`，随 MY_URL 一起注入（getMyUrl） |
| <a id="var-MY_RULE"></a>`MY_RULE` | object | 全部 | 当前规则（经 getSimpleFilter 过滤：不含 LitePal 持久化字段、自增 id、displayName、storage、lastUseTime） |
| <a id="var-my_rule"></a>`my_rule` | string | 随 MY_RULE，随后置 null | 规则的原始 JSON 串（`let my_rule='…'`，解析后 `my_rule = null`） |
| <a id="var-MY_TICKET"></a>`MY_TICKET` | string | 全部（规则标题非空时） | 规则身份 UUID，存储命名空间用；由 getMyRule 里的 generateTicket(title) 生成并复用 |
| <a id="var-MY_PAGE"></a>`MY_PAGE` | int | 首页 / 搜索（经 injectMap） | 当前页码 |
| <a id="var-MY_TYPE"></a>`MY_TYPE` | string | 全部 | home / search / preHome / eval / string / lastChapter / preEngine |
| <a id="var-MY_PARAMS"></a>`MY_PARAMS` | object | 首页 / 搜索 / 二级 / 预处理 / 最近章节 | 来自 extra 或 query 的参数；空时 `{}` |
| <a id="var-MY_KEYWORD"></a>`MY_KEYWORD` | string | 搜索（经 injectMap） | 关键词 |
| <a id="var-MY_CLASS_NAME"></a>`MY_CLASS_NAME` | string | 首页（class_url 非空，经 injectMap） | 当前分类名 |
| <a id="var-MY_CLASS_URL"></a>`MY_CLASS_URL` | string | 同上 | 当前分类的替换值 |
| <a id="var-MY_AREA_NAME"></a>`MY_AREA_NAME` | string | 首页（area_url 非空，经 injectMap） | 当前地区名 |
| <a id="var-MY_AREA_URL"></a>`MY_AREA_URL` | string | 同上 | 当前地区的替换值 |
| <a id="var-MY_YEAR_NAME"></a>`MY_YEAR_NAME` | string | 首页（year_url 非空，经 injectMap） | 当前年代名 |
| <a id="var-MY_YEAR_URL"></a>`MY_YEAR_URL` | string | 同上 | 当前年代的替换值 |
| <a id="var-MY_SORT_NAME"></a>`MY_SORT_NAME` | string | 首页（sort_url 非空，经 injectMap） | 当前排序名 |
| <a id="var-MY_SORT_URL"></a>`MY_SORT_URL` | string | 同上 | 当前排序的替换值 |
| <a id="var-MY_UA"></a>`MY_UA` | object | 全部（allFunctions 尾部） | `{mobileUa, pcUa}`，即 getUaObject() 的解析结果 |
| <a id="var-MOBILE_UA"></a>`MOBILE_UA` | string | 同上 | UA 字符串 = MY_UA.mobileUa |
| <a id="var-PC_UA"></a>`PC_UA` | string | 同上 | UA 字符串 = MY_UA.pcUa |
| <a id="var-MY_DIR"></a>`MY_DIR` | string | 文件浏览 | 当前目录（copyFiles 的 dirKey 兜底来源） |
| <a id="var-MY_NAME"></a>`MY_NAME` | string | plugin.js 求值后 | `'海阔视界'` |
| <a id="var-input"></a>`input` | any | evalJS 类入口（@rule / @lazyRule / 字段 .js: / 代理请求） | 上游值：懒解析的原始 URL、选中项文本、请求 path、任务 id…… |
| <a id="var-CALLBACK_KEY"></a>`CALLBACK_KEY` | string | 有回调的入口 | 本次调用的 UUID（callbackMap / resCodeMap 的键） |
| <a id="var-MY_PRE_LINE"></a>`MY_PRE_LINE` | int | 全部（appendLineVar） | 前导代码的行数，setError 用它换算真实行号 |
| <a id="var-MY_INDEX"></a>`MY_INDEX` | int | showSelectOptions 的回调 | 选中项下标 |
| <a id="var-FROM_HISTORY"></a>`FROM_HISTORY` | bool | 首页 | 是否来自历史记录 |

作用域里另有几个非 `MY_` 命名的对象（`evalJS` 求值前放入，evalJS 在求值前放进作用域的对象（JSEngine.java L553–564）；ImporterTopLevel 另提供 Packages / importClass / importPackage / java / JavaImporter。）：

| 名字 | 是什么 |
|---|---|
| <a id="obj-h5"></a>`h5` | （**仅改造包**，官方 8.83 没有）H5Bridge（HTML UI 桥） |
| <a id="obj-globalmap"></a>`_globalMap` | JSEngine.globalMap（ConcurrentHashMap），plugin.js 的 globalMap0 基于它 |
| <a id="obj-rc4"></a>`rc4` | RC4 工具对象 |
| <a id="obj-base64"></a>`_base64` | Base64 工具对象（myBase64） |
| <a id="obj-javacontext"></a>`javaContext` | JSEngine 实例本身 |
| <a id="obj-javaloader"></a>`javaLoader` | 应用 ClassLoader（供 Class.forName / loadClass） |

**负清单**（不存在，别造）：`MY_CLASS` 不存在（只有 MY_CLASS_NAME / MY_CLASS_URL）；`HIKER_URL` 不存在；`MY_SOURCE` 不存在；`MY_PATH` 仅文件导入场景。

<!-- END GENERATED:injected-globals -->

---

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

<!-- BEGIN GENERATED:inject-keys -->
> 本表由 `tools/gen_spec_data.py` 生成（键与注入目标来自 `data/injected-globals.json`，出现次数由 `api-registry.json` 统计），**勿手改**。

| 注入键（`@Parameter` 的 value） | 注入目标 | 出现次数 | 生成的语句 |
|---|---|---|---|
| <a id="key-ruletitlekey"></a>`ruleTitleKey` | `MY_TICKET` | 27 | `paramN = MY_TICKET;` |
| <a id="key-rulekey"></a>`ruleKey` | `MY_RULE` | 17 | `paramN = MY_RULE;` |
| <a id="key-callbackkey"></a>`callbackKey` | `CALLBACK_KEY` | 9 | `paramN = CALLBACK_KEY;` |
| <a id="key-evalkey"></a>`evalKey` | `eval` | 6 | `paramN = eval;` |
| <a id="key-urlkey"></a>`urlKey` | `MY_URL` | 4 | `paramN = paramN || MY_URL;` |
| <a id="key-typekey"></a>`typeKey` | `MY_TYPE` | 4 | `paramN = MY_TYPE;` |
| <a id="key-dirkey"></a>`dirKey` | `MY_DIR` | 1 | `paramN = paramN || MY_DIR;` |

合计 **68** 处。「强制」的 5 个键无条件覆盖；`urlKey` / `dirKey` 用 `||` 兜底（调用方显式传了值就用传的）。

<!-- END GENERATED:inject-keys -->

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

`MY_PRE_LINE` = 前导代码的行数。`setError` 用它把 Rhino 报的「第 N 行」换算回**用户规则文件的真实行号**（`N - MY_PRE_LINE - 1`；仅当脚本来源名不含 `eval` 且差值为正时才换算）。

> **复刻要求**：若实现了「脚本报错定位」，必须复刻这个偏移；否则所有错误行号都会偏移几十行，调试体验崩溃。

---

## 7. 169 个 API 全表

<!-- BEGIN GENERATED:api-index -->
> 本节由 `tools/gen_api_doc.py` 从 `data/api-registry.json` + `data/api-semantics.json` 生成，**勿手改**。
> 分组是唯一权威分组（`api-semantics.json` 的 `groups`）。每条 API 的返回结构、选项键、坑，见 [`11-API语义详解.md`](./11-API语义详解.md)。

参数列只列**用户可见**参数（已剔除隐形注入）；`=x` 是默认值。`L` 是 `JSEngine.java` 的行号。带「⚠改造包」的 10 个方法只存在于第三方改造包，官方 APK 没有（[`05` §0.5](#05-官方-apk-与改造包-apk-的对照)）。

合计 **169** 个方法、**185** 个 JS 可见名（Java 名 + 净新增 alias；`refresh` 冲突见 §0.2）。

| 组 | 名称 | 数量 |
|---|---|---|
| G01 | [结果回传](#g01) | 9 |
| G02 | [列表项操作](#g02) | 7 |
| G03 | [网络请求](#g03) | 17 |
| G04 | [URL 与参数](#g04) | 5 |
| G05 | [DOM 解析](#g05) | 9 |
| G06 | [存储变量](#g06) | 15 |
| G07 | [文件](#g07) | 19 |
| G08 | [UI 交互](#g08) | 44 |
| G09 | [加密编码](#g09) | 15 |
| G10 | [媒体](#g10) | 7 |
| G11 | [模块加载](#g11) | 9 |
| G12 | [系统集成](#g12) | 5 |
| G13 | [文本与文档](#g13) | 5 |
| G14 | [JS 环境](#g14) | 3 |

<a id="g01"></a>

### 7.1 结果回传（G01，9）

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

<a id="g02"></a>

### 7.2 列表项操作（G02，7）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `updateItem` | `updateItem` | id, o | VOID | (id, o)：o 为对象 → 按 extra.id 更新；o 为字符串 → 只当锚点 id。接收方是当前已渲染页面，匹配不到则无效；o 类型不对抛「updateItem：格式有误，只支持json」 | L1556 |
| `addItemAfter` | `addItemAfter` | id, o | VOID | (id, o)：在锚点项之后插入；o 为单个对象或对象数组；id 非字符串抛「addItemAfter：格式有误，请传入ID字符串」 | L1584 |
| `addItemBefore` | `addItemBefore` | id, o | VOID | 同 addItemAfter，插在锚点项之前 | L1589 |
| `deleteItem` | `deleteItem` | o | VOID | o 为 id 字符串或 id 数组；类型不对抛异常 | L1627 |
| `deleteItemByCls` | `deleteItemByCls` | o | VOID | o 为 col_type 名；删除当前列表中该 cls 的全部项；非字符串抛异常 | L1658 |
| `_findItem` | `_findItem` | o | JSON | o 为项 id；阻塞等当前页面回填匹配项（上限 3 秒）；返回该项的 JSON 字符串，找不到/超时为 'null'（JSON.parse 抛异常） | L1669 |
| `_findItemsByCls` | `_findItemsByCls` | o | JSON | o 为 cls 名；返回该 cls 全部项的 JSON 数组字符串；无匹配为 'null' 或空数组 | L1682 |

<a id="g03"></a>

### 7.3 网络请求（G03，17）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `fetchCodeByWebView` | `fetchCodeByWebView`、`fcbw` | url, options | STRING | 阻塞等 WebView 加载完成后取页面 HTML；options 仅 timeout(默认 15000)/waitMs(默认 2500)/checkJs(默认 true)/__diag；LRU(30) 缓存 5 分钟；并发排队（锁 20s）；失败返回 '' | L298 |
| `fetchViaX5` ⚠改造包 | `fetchViaX5`、`fetchViaX5` | url, options | STRING | 同样阻塞取源码，但不抛错：把错误写入 varMap['fetchViaX5_error']（JS 用 getVar 读）并返回 '' | L303 |
| `getFetchViaX5Error` ⚠改造包 | `getFetchViaX5Error`、`getFetchViaX5Error` | — | STRING | 返回最近一次 WebView 取源的错误串（main_thread / empty_url / timeout_or_empty / cache_hit…）；无错为 '' | L327 |
| `getX5PageHtml` ⚠改造包 | `getX5PageHtml`、`getX5PageHtml` | — | STRING | 返回最近一次成功取到的页面 HTML；从未取过为 '' | L336 |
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

<a id="g04"></a>

### 7.4 URL 与参数（G04，5）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `getUrl` | `getUrl` | — | STRING | 原样返回注入的 MY_URL | L919 |
| `getParam` | `getParam` | key, defaultValue | STRING | (key, defaultValue, url=MY_URL)：只解析 URL 的 query；命中返回还原冲突字符后的值，否则返回 defaultValue | L924 |
| `buildUrl` | `buildUrl` | arg0, arg1 | STRING | (baseUrl, params)：params 须为对象，拼成 k=v&k=v（值非字符串 JSON 化，值里的 & 换成全角 ＆＆）；不做 URL 编码；base 含 ? 用 & 连接 | L2355 |
| `joinUrl` | `joinUrl` | o1, o2 | STRING | (base, rel)：标准相对解析；base 为空串返回 rel；base 非法（非 http 协议等）返回 base | L2774 |
| `getHome` | `getHome` | url | STRING | (url=MY_URL)：scheme + '://' + 可注册根主域（如 https://a.b.example.com → https://example.com）；url 与 MY_URL 都空返回 '' | L3414 |

<a id="g05"></a>

### 7.5 DOM 解析（G05，9）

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

<a id="g06"></a>

### 7.6 存储变量（G06，15）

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

<a id="g07"></a>

### 7.7 文件（G07，19）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `decodeImg` ⚠改造包 | `decodeImg` | t | STRING | (t)：把混淆图片串本地解码为图片字节，返回 data:image/…;base64,… 的 data URI；失败 ''；t 非字符串抛异常 | L293 |
| `hjImgBatchLoad` ⚠改造包 | `hjImgBatchLoad` | u, r | STRING | (u, r='')：u 为多行图片地址，≤6 并发下载（带 Referer）并落盘缓存；返回同顺序多行 file:// 路径，失败行保留原串 | L345 |
| `hjImgCacheHit` ⚠改造包 | `hjImgCacheHit` | u | STRING | (u)：只查缓存文件 _cache/hjimg_<md5(u)>.jpg 是否存在且非空；命中返回 file:// 路径，否则 '' | L358 |
| `hjImgDecode` ⚠改造包 | `hjImgDecode` | t | STRING | 与 decodeImg 逐字节等价 | L367 |
| `hjImgLoad` ⚠改造包 | `hjImgLoad` | u, r | STRING | (u, r='')：带 Referer 下载 → 按图片 magic 字节或自定义 base64 变体解码 → 落盘 _cache/hjimg_<md5(u)>.jpg；返回 file:// 路径，写盘失败回退 data URI，失败 '' | L372 |
| `loadImg` ⚠改造包 | `loadImg` | u, r | STRING | 函数体与 hjImgLoad 完全相同 | L385 |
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

<a id="g08"></a>

### 7.8 UI 交互（G08，44）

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

<a id="g09"></a>

### 7.9 加密编码（G09，15）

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

<a id="g10"></a>

### 7.10 媒体（G10，7）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `cacheM3u8` | `cacheM3u8` | url, options, fileName=a | STRING | (url, options, fileName='a')：非 m3u8 链接原样返回；抓取索引，含 #EXT 才写入 _cache/<fileName>（fileName 为空或 'a' 时用 md5(url).m3u8）；返回 'file://<路径>##<原 url>'；只缓存索引，不下载分片 | L2312 |
| `fixM3u8` | `fixM3u8` | url, content | STRING | (url, content)：纯文本处理，把分片行与 EXT-X-KEY/EXT-X-MAP 的 URI 补成绝对地址；url 非法抛异常 | L2321 |
| `batchCacheM3u8` | `batchCacheM3u8`、`bcm` | params | JSON | params=[{url, options}]：并发 min(16,n) 逐项 cacheM3u8（fileName=md5(url)+下标）；超时 n/16*10+10 秒后取消剩余；返回 JSON 数组串，未完成为 null | L2326 |
| `png2Ts` | `png2Ts` | c, headers | VOID | (c, headers)：c 为图片 URL 或本地路径；PNG 跳过 8 字节头、BMP 跳过 14 字节头，其余字节写成同名 .ts 并返回路径；非 PNG/BMP 原样返回；会先清空 _cache 目录 | L3694 |
| `proxyClearM3u8` | `proxyClearM3u8` | u, h, r | STRING | (u, h, r)：h={headers\|header}；r=[{name, hosts[], regex[]}]，为空时用 auto 规则；递归解析嵌套 m3u8（≤8 层）剔广告分片，写 _cache/md5(u).m3u8；返回 'file://<路径>##<原 u>'；不起代理；u 为 undefined 返回 '' | L4061 |
| `isVideoOrMusic` | `isVideoOrMusic` | u | BOOL | (u)：按 UrlDetector 规则表判定是否视频或音乐（见 notes 的 9 步顺序） | L4093 |
| `initChaquopy` | `initChaquopy` | u | VOID | (u)：把 u 指向的 apk 复制为 <root>/chaquopy.apk 并把其 assets 挂进宿主；8.83 只做这两步，不启动 Python；异常被吞 | L4101 |

<a id="g11"></a>

### 7.11 模块加载（G11，9）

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

<a id="g12"></a>

### 7.12 系统集成（G12，5）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `buildWebDav` | `buildWebDav` | url, user, pwd | OBJECT | (url, user, pwd)：返回 holder 对象，方法 list()→文件列表 JSON、download(name, path)→bool、upload(name, filePath)、child(name)→holder、makeDir(name)→holder、delete(name)；全部同步阻塞 | L3426 |
| `registerDNS` | `registerDNS` | options | VOID | options={域名: DoH 地址}（值须为字符串）；先授权弹窗（≤1 分钟），同意后登记；对 host 精确或后缀匹配的请求改用该 DoH 解析；只影响小程序自己的 HTTP 链路 | L3494 |
| `addWebProxyRule` | `addWebProxyRule` | c | VOID | c={name, match, replace, force, requestHeaders, responseHeaders}（name、match 必填）：同名替换并落盘；用于网页资源替换/改请求响应头/重定向 | L3667 |
| `removeWebProxyRule` | `removeWebProxyRule` | c | VOID | (name)：按名删除并落盘；无同名不报错 | L3680 |
| `refreshWebProxyRule` | `refreshWebProxyRule` | — | VOID | 从磁盘重读规则文件覆盖内存规则 | L3689 |

<a id="g13"></a>

### 7.13 文本与文档（G13，5）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `searchContains` | `searchContains` | text, key, ignoreCase | BOOL | (text, key, ignoreCase)：text 空 false；key 空 true；key 按空格切分，多词要求按顺序依次出现（有序子串） | L3468 |
| `getEpubChapters` | `getEpubChapters` | path | JSON | (path)：章节表，每项 {title, url, index, startFragmentId, endFragmentId, nextUrl}；按 path 缓存 | L3474 |
| `getEpubContent0` | `getEpubContent0` | path, url | STRING | (path, url)：url 对应章节的 HTML（outerHtml）；与下一章首段重复时只返回上半部分；找不到返回 '' | L3479 |
| `getEpubMetadata` | `getEpubMetadata` | path | JSON | (path)：元数据 JSON（title/creator 等 dublin core 字段）；无元数据返回 'null' | L3485 |
| `toCorrectJSONString` | `toCorrectJSONString` | text | STRING | (text)：容错解析对象文本后规范化输出；只接受对象（数组文本解析失败）；失败返回字面量 'null' | L3933 |

<a id="g14"></a>

### 7.14 JS 环境（G14，3）

| Java 名 | JS 可见名 | 可见参数 | 返回 | 语义 | 行 |
|---|---|---|---|---|---|
| `getJsPlugin` | `getJsPlugin` | — | STRING | 返回 Hikerurl.js 全文（首次读取后缓存） | L934 |
| `getJsLazyPlugin` | `getJsLazyPlugin` | — | STRING | 返回 plugin.js 全文 | L942 |
| `isShorthand` ⚠改造包 | `isShorthand` | u | BOOL | u 是函数且为箭头函数/方法简写时 true；传字符串恒 false | L4124 |

<!-- END GENERATED:api-index -->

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

## 9. 两条模块加载链路：`requirejs`（CommonJS）与 `require`（Java API）

JS 里有两个名字很像、语义完全不同的东西，必须分开实现：

| | `requirejs(name)` | `require(url, options, v)` |
|---|---|---|
| 是什么 | Rhino 的 CommonJS 加载器（`initRequire`） | `@JSAnnotation` API（[`11`](./11-API语义详解.md#api-require)） |
| 执行方式 | 模块作用域，`module.exports` / `exports` | 把拉到的源码在**调用方作用域**求值，返回求值结果 |
| 缓存 | `StrongCachingModuleScriptProvider`，首次加载后**全局生效** | `<root>/libs/md5(url).js` + `md5(url).json`；仅当缓存版本 `< v` 才重拉 |
| 远程 URL | 由 `UrlModuleSourceProvider` 下载 | 由 `fetch` 链路下载，并登记到该规则的 `require.json` |

**`plugin.js` 把两者接了起来**（`plugin.js` L375–390；求值 `plugin.js` 之后才生效）：

```js
requirejs('名字')        // 以 http 开头 → 模块名取 md5(url)，并先用 fetchCache(url, -1) 预取，再交给原生 requirejs
require('名字')          // 参数不含 '://' → 转给 requirejs(名字)：按模块名找 <root>/libs/
require('http://…')      // 含 '://' → 走 Java 的 require（在调用方作用域求值）
require('hiker://page/x')// 同上：把该子页面的规则当源码求值
```

所以规则里常见的 `require('某库名')` 找的是 `<root>/libs/某库名.js` 这个 CommonJS 模块；`$.require(path, importParam)`（见 §10）则是 `$` 工具在它之上再包的一层（`Module` 类，`$.exports`）。

> 复刻要求：两条链路都要有。只有 ES Module 的引擎需要自己写 CommonJS 加载器，并支持「URL / 路径作模块名」。

## 10. `$` 工具（assets/Hikerurl.js）

`getMyRule(rule)` 的末尾 `eval(getJsPlugin())` 注入全局 `$`。指纹与成员的机读事实在 `data/builtin-scripts.json`，**以官方 APK 原件为准**（见 §0.4：core 提取包里的同名文件是改动版，不要用）。

### 10.1 对外面：成员与输出格式

<!-- BEGIN GENERATED:hikerurl-members -->
> 本表由 `tools/gen_spec_data.py` 从 `data/builtin-scripts.json` 生成，**勿手改**。
> 指纹（官方 APK 原件）：17317 字节 / 494 行，sha256 `796fbb3781038aedd48225994ec79207d0fb452b191f51e49e284e47df63679a`。「用到的 API」是源码段里直接引用的 API（Java 名）。

| 成员 | 行 | 做什么 | 用到的 API |
|---|---|---|---|
| 静态方法 <a id="js-tostring"></a>`$.toString` | L214–220 | `$.toString()` 返回 `'$'`；`$.toString(fn, ...args)` 把函数与参数序列化成 `(函数源码)(参数…)` | — |
| 静态方法 <a id="js-require"></a>`$.require` | L221 | 即 `$require`：`require(modulePath, importParam, headers, time)`，CommonJS 风格的模块系统，解析规则见 docs/05 §10.4 | [request](./11-API语义详解.md#api-request)、[fileExist（JS 名 `exist`）](./11-API语义详解.md#api-fileExist)、[fetchCache（JS 名 `fc`）](./11-API语义详解.md#api-fetchCache)、[writeFile](./11-API语义详解.md#api-writeFile)、[getPath](./11-API语义详解.md#api-getPath)、[md5](./11-API语义详解.md#api-md5) |
| 静态方法 <a id="js-importrequire"></a>`$.importRequire` | L222–239 | `importRequire(path, importParam, scope)`：把模块的全部导出拷到 `scope`（默认 `$.hiker`，即变成全局名） | [request](./11-API语义详解.md#api-request)、[fileExist（JS 名 `exist`）](./11-API语义详解.md#api-fileExist)、[fetchCache（JS 名 `fc`）](./11-API语义详解.md#api-fetchCache)、[writeFile](./11-API语义详解.md#api-writeFile)、[getPath](./11-API语义详解.md#api-getPath)、[md5](./11-API语义详解.md#api-md5) |
| 静态方法 <a id="js-type"></a>`$.type` | L240–245 | `$.type(obj)`：`null` / `undefined` / `boolean` / `number` / `string` / `function` / `array` / `date` / `regexp` / `error` / `promise`… | — |
| 静态方法 <a id="js-dateformat"></a>`$.dateFormat` | L246–263 | `$.dateFormat(date, text)`：`new java.text.SimpleDateFormat(text)`，按 `text` 缓存格式器 | — |
| 静态方法 <a id="js-stringify"></a>`$.stringify` | L264–291 | `$.stringify(data)`：函数取 `Data.toString()`（依赖引擎的 Function.prototype.toString 返回源码），数组 / 对象递归，其它 `JSON.stringify` | — |
| 静态方法 <a id="js-log"></a>`$.log` | L292–309 | `$.log(logX, ...args)`：首参是字符串且参数多于一个时用 `java.lang.String.format` 格式化；否则非字符串先 `$.stringify`；返回首参 | [log](./11-API语义详解.md#api-log) |
| 静态方法 <a id="js-extend"></a>`$.extend` | L310–327 | `$.extend(obj)`：把 `obj` 的键并入 `$`（与静态名同名的置 `undefined`），并用 `putMyVar("$:extend", uneval($extend))` 持久化；无参调用是重置。**用到 Rhino 专有的 `uneval`** | [clearMyVar](./11-API语义详解.md#api-clearMyVar)、[putMyVar](./11-API语义详解.md#api-putMyVar) |
| 静态属性 <a id="js-hiker"></a>`$.hiker` | L330 | **脚本作用域对象本身**（IIFE 的入参 `windows` = 顶层 `this`） | — |
| 静态属性 <a id="js-exports"></a>`$.exports` | L331 | 模块加载期间临时换成该模块的 `exports` | — |
| 静态属性 <a id="js-importparam"></a>`$.importParam` | L332 | 模块加载期间临时换成该模块的 `importParam` | — |
| 实例方法 <a id="js-b64"></a>`$().b64` | L428–432 | 切换「js 段包成 base64」状态（`base64Encode` 后 `eval(base64Decode(…))`），返回自身 | — |
| 实例方法 <a id="js-rule"></a>`$().rule` | L433–435 | `param1 + '@rule=' + (param2 \|\| 'js:' + 序列化的函数调用)` | — |
| 实例方法 <a id="js-lazyrule"></a>`$().lazyRule` | L436–438 | `param1 + '@lazyRule=' + param2 + '.js:' + 序列化的函数调用` | — |
| 实例方法 <a id="js-x5rule"></a>`$().x5Rule` | L439–441 | `'x5WebView://' + 'javascript:var input=' + JSON.stringify(param) + ';' + 函数调用`（`param` 为空串时没有前缀） | — |
| 实例方法 <a id="js-input"></a>`$().input` | L442–448 | `'input://' + JSON.stringify({value, hint, js})` | — |
| 实例方法 <a id="js-confirm"></a>`$().confirm` | L449–451 | `'confirm://' + param + '.js:' + 序列化的函数调用` | [confirm](./11-API语义详解.md#api-confirm) |
| 实例方法 <a id="js-x5lazy"></a>`$().x5Lazy` | L452–454 | `'x5Rule://' + param + '@' + 函数调用` | — |
| 实例方法 <a id="js-weblazy"></a>`$().webLazy` | L455–457 | `'webRule://' + param + '@' + 函数调用` | — |
| 实例方法 <a id="js-select"></a>`$().select` | L458–466 | `'select://' + JSON.stringify({title, selectedIndex, options, col, js})` | — |
| 实例方法 <a id="js-image"></a>`$().image` | L467–481 | 图片地址 +（`@headers={…}`）+ `@js=$.hiker.MY_TITLE = <标题>;` + 函数调用。标题取 `$.stringify($.hiker.MY_RULE ? $.hiker.MY_RULE.title : undefined)` | — |

`$require` 模块系统（L33–211）用到的 API：[request](./11-API语义详解.md#api-request)、[fileExist（JS 名 `exist`）](./11-API语义详解.md#api-fileExist)、[fetchCache（JS 名 `fc`）](./11-API语义详解.md#api-fetchCache)、[writeFile](./11-API语义详解.md#api-writeFile)、[getPath](./11-API语义详解.md#api-getPath)、[md5](./11-API语义详解.md#api-md5)。

**加载期就会用到的 API**：[getMyVar](./11-API语义详解.md#api-getMyVar)、[clearMyVar](./11-API语义详解.md#api-clearMyVar)。

**Java 互操作点（3 处）**：

| 行 | 原文 | 什么时候执行 |
|---|---|---|
| 34、124 | `com.example.hikerview.ui.rules.service.require.RequireUtils.generateRequireMap(title, modulePath, '', getPath(module.id).slice(7))` | 加载期取类；网络模块加载后调用（在 try 里） |
| 258 | `new java.text.SimpleDateFormat(text)` + `.format(date)` | `$.dateFormat` |
| 296、301 | `new java.util.Date(p)`、`java.lang.String.format.apply(...)` | `$.log` |

**原样内置时别「修好」的怪癖**：

- `Module.prototype.load` 读的是 `$.inputParam`（这个属性不存在，恒为 `undefined`），而静态属性名是 `importParam`（L75）：加载完一个模块后 `$.importParam` 会被还原成 `undefined`。原样内置即继承此行为，不要「修好」它

**依赖引擎能力的地方**（换引擎时要补等价物）：

| 依赖 | 出现在 | 需要什么 |
|---|---|---|
| `uneval(obj)` | `$.extend` 持久化 `putMyVar("$:extend", uneval($extend))` | Rhino 专有全局函数。换引擎要提供等价物：把普通对象 / 数组 / 字符串 / 数字序列化成可 eval 的源码，函数取 `toString()` |
| `Function.prototype.toString` 返回函数源码 | `$.stringify` 的函数分支、`toStringFun` 的 `"(" + arr[0] + ")("` | `$().rule(fn)` / `.lazyRule(fn)` 的前提；用测试钉住 |

<!-- END GENERATED:hikerurl-members -->

实例方法的输出格式（`$.fn`，L428–481；`(…)(…)` 表示 `(函数源码)(参数…)`，参数用 `$.stringify` 序列化，函数源码取 `fn.toString()`）：

| 写法 | 结果 |
|---|---|
| `$(url).rule(fn, ...args)` | `url@rule=js:(…)(…)`；构造时给了第二个参数就用它代替 `js:` 段 |
| `$(url).lazyRule(fn, ...args)` | `url@lazyRule=` + 第二个构造参数 + `.js:(…)(…)` |
| `$(url).x5Rule(fn, ...args)` | `x5WebView://javascript:var input=<url 的 JSON>;(…)(…)`（`url` 为空串时没有前缀） |
| `$(url).x5Lazy(fn, ...args)` / `.webLazy(...)` | `x5Rule://<url>@(…)(…)` / `webRule://<url>@(…)(…)` |
| `$(value, hint).input(fn, ...args)` | `input://` + `{"value":…,"hint":…,"js":"…"}` |
| `$(text).confirm(fn, ...args)` | `confirm://<text>.js:(…)(…)` |
| `$(options, col, title, selectedIndex).select(fn, ...args)` | `select://` + `{"title":…,"selectedIndex":…,"options":[…],"col":n,"js":"…"}`（`options` 不是数组时是 `[]`，`col` 缺省 1） |
| `$(url, headers).image(fn, ...args)` | `<url>` +（`@headers={…}`）+ `@js=$.hiker.MY_TITLE = <标题>;` + `(…)(…)`；`<标题>` 是 `$.stringify($.hiker.MY_RULE ? $.hiker.MY_RULE.title : undefined)` |
| `$(url).b64(quote)` | 切换「把 js 段包成 `eval(base64Decode(…))`」，`quote` 缺省 `"`；返回自身供链式调用 |

`$(url)` 的取值细节（`HikerUrl`，L19–28）：`param` 是 `param1 || ""`；`param1` 为空串时保留空串，否则 `param1 || "hiker://empty"`；`param2 || ""`。

> 用户提供的 12 条真实规则里，`$.require` 出现 121 次、`$().lazyRule` 73 次、`$.toString` 34 次、`$.exports` 22 次。**`$` 工具应当原样内置**，不要重写「精简版」——没写进文档的细节正是规则依赖的行为。

### 10.2 作用域对象：`$` 与 `$.hiker` 是什么

`Hikerurl.js` 是一个以 `this` 为入参的 IIFE（L6 `!(function(windows) {`，L494 `})(this);`），而它是在脚本顶层被 `eval` 的，所以：

| 事实 | 出处 | 对复刻的要求 |
|---|---|---|
| `windows` 就是**本次求值的脚本作用域**（脚本顶层的 `this`） | L6、L494 | 每次求值有自己的作用域对象；内置脚本靠 `this` 拿到它 |
| `$.hiker === windows` | L330 | 同上 |
| `$` 是作用域对象上的属性：可写、可枚举、**不可配置** | L484–489 | `$` 不是词法变量 |
| 脚本顶层的 `function` / `var` 声明是作用域对象的属性 | API 的包装全是 `function xxx(…)` 声明，而 `plugin.js` 用 `windows.addListener = …` 改写它确实生效（§11.2） | **API 绑定是作用域对象的属性** |
| 脚本顶层的 `let` / `const` 能否经作用域对象读到，本仓库**未实证** | Rhino 1.7.14 的脚本顶层 `let` / `const` 处理没有在源码层面确认 | 只影响一处：`$.image` 里的 `$.hiker.MY_RULE`（`MY_RULE` 是 `const`） |
| 作用域对象随本次求值结束丢弃 | 每次求值前 `initStandardObjects()` 新建 | 本次脚本写进作用域的名字不泄漏到下一次求值 |

**换引擎复刻时的硬要求**：如果把整段脚本包在一个函数里求值、把 API 包装写成函数作用域里的 `function xxx(){}` 声明，那么 `plugin.js` 用 `windows.xxx = …` 做的改写会被词法声明遮蔽，用户脚本调到的仍是原始 API（§11.2）。正确做法是把 API 绑定与 `var` 型注入变量装到作用域对象上（属性），`this` 指向它，求值结束后丢弃或恢复它。

### 10.3 加载顺序（每次 `eval(getJsPlugin())` 都走一遍）

1. `$require` 模块系统（L33–211）。**第一行（L34）就要拿到 `com.example.hikerview.ui.rules.service.require.RequireUtils`**，拿不到整个 `$` 都加载不了。
2. `$extend = eval.call(null, getMyVar("$:extend", "({})"))`（L335–345）。**加载期调用 API [`getMyVar`](./11-API语义详解.md#api-getMyVar)**；出错则 [`clearMyVar`](./11-API语义详解.md#api-clearMyVar) 后继续。
3. `Object.assign($, $extend, $staticFunc, $staticAttrs)`；随后把 8 个静态方法设为不可写、不可配置，3 个静态属性设为可写（L346–358）。
4. `$.fn` 对象字面量；`HikerUrl.prototype = $.prototype = $.fn`。
5. `Object.defineProperty(windows, "$", {value: $, writable: true, enumerable: true, configurable: false})`（L484–489）。
6. `goPreRule()`（L490；实现在 L380–412，见 §10.4）。
7. `typeof $.initHiker === "function"` 则调用（L491–493）：`$.extend` 留下的用户钩子（§10.5）。

### 10.4 `$.require` 的解析规则与预处理 `@include`

`require.resolve(modulePath)`（L185–192）：

| `modulePath` | 解析成 |
|---|---|
| 以 `http://` 或 `https://` 开头 | `hiker://files/libs/<md5(url)>.js` |
| 其它不以 `hiker://`、`file://` 开头的 | `hiker://page/<modulePath>`（把该子页面的规则当模块源码） |
| 已经是 `hiker://` 或 `file://` | 原样 |

**原版没有 `./`、`../` 相对路径分支**（那是改动版加的，见 §0.4）。

模块源码怎么取（`getScript`，L92–135）：`.json` 后缀按 JSON 读（解析失败退回按 JS 执行）；`hiker://page/` 开头用 [`request`](./11-API语义详解.md#api-request) 取该子页面的 `.rule`；本地文件或 `hiker://assets/` 下有 `time` 就走 [`fetchCache`](./11-API语义详解.md#api-fetchCache)、否则 `request`；网络地址用 `request` 拉取，`isJsCode` 判定不是 JS 就抛 `failed to get module "<path>" from the network!`，是则 [`writeFile`](./11-API语义详解.md#api-writeFile) 到 `hiker://files/libs/<md5>.js`。模块体用 `new Function("module", "exports", "__filename", script)` 执行，`this` 是 `exports`；加载期间 `$.exports` / `$.importParam` 临时换成该模块的。缓存 `Module._cache` 每次求值新建。网络模块加载后调 `RequireUtils.generateRequireMap(...)` 登记依赖（在 try 里）。

**预处理 `@include`**（`goPreRule`，L380–412）：`MY_RULE.preRule` 以 `/*<$>` 开头且含 `<$>*/` 时，取两者之间的文本，在 `@include start` 与 `@include end` 之间逐行处理：

| 每行的写法 | 效果 |
|---|---|
| `路径 => 名字` | `$.hiker[名字] = $.require(路径)` |
| `路径` | `$.importRequire(路径)`：把模块的全部导出拷到 `$.hiker`，也就是成为当前脚本的全局名 |

任何异常都会 `throw Error("引入预处理插件失败\nat " + e)`：插件加载失败，整个脚本失败。`$.importRequire(path, importParam, scope)` 的 `scope` 缺省就是 `$.hiker`。

### 10.5 `$.extend` 与 `$.initHiker`

`$.extend(obj)`（L310–327）把 `obj` 的键并入 `$`（与静态名同名的键被置成 `undefined`），并 `putMyVar("$:extend", uneval($extend))` 持久化；下次加载时第 2 步把它 `eval` 回来。无参调用 `$.extend()` 是重置。它落在内存变量 `varMap` 里，只活到进程结束。`$.initHiker` 没有内置定义，是留给规则作者经 `$.extend({initHiker: …})` 放进来的钩子。

> **`uneval` 是 Rhino 专有的全局函数**（把对象序列化成可 `eval` 的源码）。换引擎复刻时要提供等价物，否则 `$.extend` 抛 ReferenceError。另一个依赖是 `Function.prototype.toString` 必须返回函数源码（`$.stringify` 的函数分支与 `toStringFun` 的 `"(" + fn + ")("`）。

## 11. `plugin.js`（运行时增强）

`getMyRule(rule)` 的末尾 `eval(getJsLazyPlugin())` 注入。**以官方 APK 原件为准**（848 行）。机读事实在 `data/builtin-scripts.json`。

文件最前面（IIFE 之外，L4–8）先用作用域里的 `MY_RULE`、`_displayName` 做一件事：`_displayName` 存在时 `MY_RULE._title = MY_RULE.title; MY_RULE.title = _displayName || MY_RULE.title;`。

### 11.1 导出清单

<!-- BEGIN GENERATED:plugin-exports -->
> 本表由 `tools/gen_spec_data.py` 从 `data/builtin-scripts.json` 生成，**勿手改**。
> 指纹（官方 APK 原件）：31348 字节 / 848 行，sha256 `86273e38d8f14acea13265315fb27c52ec1e6305267d7bd53a207d71f22e5c2d`。
> `windows.X = …` 共 **28** 个导出名，全部无条件导出。「用到的 API」是源码段里直接引用的 API（Java 名）。

| 导出 | 类型 | 行 | 说明 | 用到的 API |
|---|---|---|---|---|
| <a id="plugin-my_name"></a>`MY_NAME` | 常量 | L11 | `'海阔视界'`。规则会拿它判断宿主 | — |
| <a id="plugin-initconfig"></a>`initConfig` | 函数 | L12–26 | `initConfig(obj)`：读 `getMyVar('initConfig', '{}')` 里的旧配置，用 `obj` 的键覆盖，`putMyVar` 写回并赋给 `config`；`obj` 为空或 `{}` 时只是把旧配置写回 | [getMyVar](./11-API语义详解.md#api-getMyVar)、[putMyVar](./11-API语义详解.md#api-putMyVar) |
| <a id="plugin-config"></a>`config` | 访问器属性 | L27–39 | getter 懒加载：`config0` 为空时从 `getMyVar('initConfig', '{}')` 读；setter 写 `config0`。落在内存变量里，不持久 | [getMyVar](./11-API语义详解.md#api-getMyVar) |
| <a id="plugin-config0"></a>`config0` | 属性 | L40–54 | `config` 的缓存（首次读取 `config` 时赋值） | [log](./11-API语义详解.md#api-log) |
| <a id="plugin-console"></a>`console` | 对象 | L55–64 | `log` / `info` / `error` / `debug` / `warn` 都映射到 API `log`；`clear` 是空函数 | [log](./11-API语义详解.md#api-log) |
| <a id="plugin-http"></a>`http` | 对象 | L65–167 | `http.fetch / post / request / postRequest / fetchCookie(url, options)` 返回可链式对象：`.headers(h)` `.success(fn)` `.error(fn)` `.func(f)` `.start()`。回调是**同步**的：结果为空串或以 `error:` 开头走 error；是带 `url`、`headers` 的信封时 `error` 非空走 error，否则 body 形如 JSON 对象会先解析再走 success | [fetch](./11-API语义详解.md#api-fetch)、[post](./11-API语义详解.md#api-post)、[request](./11-API语义详解.md#api-request)、[postRequest](./11-API语义详解.md#api-postRequest)、[fetchCookie](./11-API语义详解.md#api-fetchCookie) |
| <a id="plugin-window0"></a>`window0` | 对象 | L168–238 | 只有 `btoa` / `atob` | — |
| <a id="plugin-convertbase64image"></a>`convertBase64Image` | 函数 | L239–256 | `(url, headers)`：`downloadFile` 到 `hiker://files/cache/test.png`，用作用域对象 `_base64.encodeToString(FileUtil.fileToBytes(path), _base64.NO_WRAP)` 转成 base64，删临时文件，返回 `data:image/jpeg;base64,<bs>` | [downloadFile](./11-API语义详解.md#api-downloadFile)、[getPath](./11-API语义详解.md#api-getPath) |
| <a id="plugin-finditem"></a>`findItem` | 函数 | L257–266 | 包 API `_findItem`：结果里的 `extra` 是 JSON 串时解析成对象 | [_findItem](./11-API语义详解.md#api-_findItem) |
| <a id="plugin-finditemsbycls"></a>`findItemsByCls` | 函数 | L267–307 | 包 API `_findItemsByCls`：逐项解析 `extra` | [_findItemsByCls](./11-API语义详解.md#api-_findItemsByCls) |
| <a id="plugin-storage0"></a>`storage0` | 对象 | L308–346 | 存储类 API 的对象版，值自动 JSON 化。**只有 8 个方法**：`getItem` `setItem` `getPublicItem` `setPublicItem` `getVar` `putVar` `getMyVar` `putMyVar` | [getItem](./11-API语义详解.md#api-getItem)、[setItem](./11-API语义详解.md#api-setItem)、[getPublicItem](./11-API语义详解.md#api-getPublicItem)、[setPublicItem](./11-API语义详解.md#api-setPublicItem)、[getVar](./11-API语义详解.md#api-getVar)、[putVar](./11-API语义详解.md#api-putVar)、[getMyVar](./11-API语义详解.md#api-getMyVar)、[putMyVar](./11-API语义详解.md#api-putMyVar) |
| <a id="plugin-addlistener"></a>`addListener` | 改写 API 绑定 | L347–355 | 包 API `addListener`：第 2 参不是字符串时先 `$.toString(param1)`，所以可以直接传函数 | [addListener（JS 名 `listen`）](./11-API语义详解.md#api-addListener) |
| <a id="plugin-confirm"></a>`confirm` | 改写 API 绑定 | L356–365 | 包 API `confirm`：`param0.confirm` / `param0.cancel` 不是字符串时先 `$.toString` | [confirm](./11-API语义详解.md#api-confirm) |
| <a id="plugin-cachecode"></a>`cacheCode` | 函数 | L366–374 | 包 API `cacheCode0`：参数不是字符串时先 `$.toString`（`cacheCode` 本身不是 API） | [cacheCode0](./11-API语义详解.md#api-cacheCode0) |
| <a id="plugin-requirejs"></a>`requirejs` | 改写 API 绑定 | L375–383 | 包 CommonJS `requirejs`：参数以 `http` 开头时模块名取 `md5(url)`，并先 `fetchCache(url, -1)` 预取 | [md5](./11-API语义详解.md#api-md5)、[fetchCache（JS 名 `fc`）](./11-API语义详解.md#api-fetchCache) |
| <a id="plugin-require"></a>`require` | 改写 API 绑定 | L384–390 | 包 API `require`：参数不含 `://` 时转给 `requirejs(param0)` | [require](./11-API语义详解.md#api-require) |
| <a id="plugin-getepubcontent"></a>`getEpubContent` | 函数 | L391–401 | 包 API `getEpubContent0`：去掉 `div` 标签、`<p>` 段落前加两个全角空格并接 `<br>`、图片 `src` 追加 `?pid=<md5(path)>@@<base64(c)>`（`getEpubContent` 本身不是 API） | [getEpubContent0](./11-API语义详解.md#api-getEpubContent0)、[md5](./11-API语义详解.md#api-md5)、[base64Encode](./11-API语义详解.md#api-base64Encode) |
| <a id="plugin-findreachableip"></a>`findReachableIP` | 函数 | L402–430 | `(arr, timeout)`：对每个 IP 调 API `ipping`，经 API `batchExecute`（JS 名 `be`）执行，第一个成功即 `'break'`；全部失败返回 null | [ipping](./11-API语义详解.md#api-ipping)、[batchExecute（JS 名 `be`）](./11-API语义详解.md#api-batchExecute) |
| <a id="plugin-clearm3u8ad"></a>`clearM3u8Ad` | 函数 | L431–458 | `(url, options, rules)`：有 `rules` 走 API `proxyClearM3u8`；否则 `cacheM3u8` 后读索引，按 `#EXT-X-DISCONTINUITY` 换行切段，段数为 4 / 6 / 8 / 10 时丢弃第 2、4…段后重写 | [proxyClearM3u8](./11-API语义详解.md#api-proxyClearM3u8)、[cacheM3u8](./11-API语义详解.md#api-cacheM3u8)、[readFile](./11-API语义详解.md#api-readFile)、[writeFile](./11-API语义详解.md#api-writeFile) |
| <a id="plugin-clearm3u8adlazy"></a>`clearM3u8AdLazy` | 函数 | L459–461 | `$().lazyRule(...)` 包一层，点击时才执行 `clearM3u8Ad` | — |
| <a id="plugin-convertm3u8withpngproxy"></a>`convertM3u8WithPngProxy` | 函数 | L462–486 | `(c, options)`：把 m3u8 文本里非 m3u8 / key 的 http 行换成 `startProxyServer` 起的本地代理地址（回调里 `png2Ts`），302 到 `file://` 或 http | [startProxyServer](./11-API语义详解.md#api-startProxyServer)、[base64Decode](./11-API语义详解.md#api-base64Decode)、[png2Ts](./11-API语义详解.md#api-png2Ts)、[base64Encode](./11-API语义详解.md#api-base64Encode) |
| <a id="plugin-cachem3u8withpngproxy"></a>`cacheM3u8WithPngProxy` | 函数 | L487–497 | `cacheM3u8` 后对索引文件做上一条的转换 | [cacheM3u8](./11-API语义详解.md#api-cacheM3u8)、[readFile](./11-API语义详解.md#api-readFile)、[writeFile](./11-API语义详解.md#api-writeFile) |
| <a id="plugin-ispagereversed"></a>`isPageReversed` | 函数 | L498–501 | 返回 `MY_PARAMS['hiker_reverse']` | — |
| <a id="plugin-globalmap0"></a>`globalMap0` | 对象 | L502–593 | 建在作用域对象 `_globalMap` 之上的 8 个方法：`getVar` `putVar` `hasVar` `clearVar` `getMyVar` `putMyVar` `hasMyVar` `clearMyVar`。`MyVar` 系键前缀是**加载时**取的 `MY_RULE.title + '@'`。`put` 不存 `undefined`；`get` 把 Java 的 String / Double / Boolean 转回 JS 原始值 | — |
| <a id="plugin-getrule"></a>`getRule` | 函数 | L594–598 | 返回 `JSON.stringify(MY_RULE)` | — |
| <a id="plugin-getreadcontentdata"></a>`getReadContentData` | 函数 | L599–729 | `(url, options)`：用 API `executeWebRule` 跑一段 Readability 网页脚本（Readability 库取自 `hiker://files/Readability.js`），再用 `pdfh` / `pdfa` 拆段落并过滤脏词，返回 `{data, next, nextPage, title}`。`options.jsLoadingInject` 默认 true，`blockRules` 追加 `.gif .png .jpg .jpeg .svg google` | [executeWebRule（JS 名 `ewr`）](./11-API语义详解.md#api-executeWebRule)、[parseDomForHtml（JS 名 `pdfh`）](./11-API语义详解.md#api-parseDomForHtml)、[parseDomForArray（JS 名 `pdfa`）](./11-API语义详解.md#api-parseDomForArray) |
| <a id="plugin-loadreadcontentpage"></a>`loadReadContentPage` | 函数 | L730–841 | `(url0, options)`：`setResult` 输出 `rich_text` 段落列表。`options.fromReader` 为真是阅读模式（`refreshReadData`，找不到下一页就再用 `pd` / 网页脚本兜底）；否则 while 循环 `addItemAfter` 自动追加下一页 | [getParam](./11-API语义详解.md#api-getParam)、[setResult](./11-API语义详解.md#api-setResult)、[log](./11-API语义详解.md#api-log)、[refreshReadData](./11-API语义详解.md#api-refreshReadData)、[fetch](./11-API语义详解.md#api-fetch)、[parseDom（JS 名 `pd`）](./11-API语义详解.md#api-parseDom)、[executeWebRule（JS 名 `ewr`）](./11-API语义详解.md#api-executeWebRule)、[addItemAfter](./11-API语义详解.md#api-addItemAfter) |
| <a id="plugin-isfromhistorypage"></a>`isFromHistoryPage` | 函数 | L842–847 | `FROM_HISTORY` 未定义返回 false，否则返回它 | — |

**它改写了 4 个 API 绑定**（`windows.X = …`，对用户脚本生效）：

| 名字 | 原绑定 | 改写后的行为 |
|---|---|---|
| `addListener` | API addListener | 第 2 参不是字符串时 `$.toString(param1)` |
| `confirm` | API confirm | `param0.confirm` / `param0.cancel` 不是字符串时 `$.toString` |
| `requirejs` | `initRequire` 放进作用域的 CommonJS 加载器 | `http` 开头 → 模块名取 `md5(url)` 并 `fetchCache(url, -1)` |
| `require` | API require | 不含 `://` → `requirejs(param0)` |

**求值 `plugin.js` 当场就要有的 API 绑定**：[fetch](./11-API语义详解.md#api-fetch)、[post](./11-API语义详解.md#api-post)、[request](./11-API语义详解.md#api-request)、[postRequest](./11-API语义详解.md#api-postRequest)、[fetchCookie](./11-API语义详解.md#api-fetchCookie)、[log](./11-API语义详解.md#api-log)。

**Java 互操作点（3 处）**：

| 行 | 原文 | 在哪 |
|---|---|---|
| L239–253 | `java.io.File`、`new JavaImporter()` + `importPackage(Packages.com.example.hikerview.utils)` 后用 `FileUtil.fileToBytes(path)`；作用域对象 `_base64.encodeToString(bytes, _base64.NO_WRAP)` | convertBase64Image |
| L529–533 | `instanceof java.lang.String / Double / Boolean` | globalMap0 的 get0 |
| L568–593 | 作用域对象 `_globalMap`（Java `HashMap`）的 `containsKey` / `get` / `put` / `remove` | globalMap0 |

**原样内置时别「修好」的怪癖**：`storage0` 只有 8 个方法（没有 `hasVar` / `clearVar` / `hasMyVar` / `clearMyVar`，那 4 个在 `globalMap0`）；`cacheCode`、`getEpubContent` 不是 API：API 的 Java 名是 `cacheCode0`、`getEpubContent0`，前者是 plugin.js 加的新名字

<!-- END GENERATED:plugin-exports -->

几组要知道的细节：

| 导出 | 说明 |
|---|---|
| `MY_NAME` | `'海阔视界'`（规则会拿它判断宿主，复刻时不要改名） |
| `console.log/info/warn/error/debug` | 映射到 `log` |
| `config` / `initConfig(obj)` / `config0` | `initConfig(obj)`：读 `getMyVar('initConfig')` 里的配置，用 `obj` 覆盖后写回并赋给 `config`；`config` 是懒加载 getter，`config0` 是它的缓存。**注意它落在内存变量里，不持久**（[`01`](./01-架构与运行时.md) §3.3） |
| `http` | 链式请求：`http.fetch(url,{}).headers({}).success(cb).error(cb).start()`，回调**同步**执行 |
| `window0` | **只有 `btoa` / `atob`** 两个方法：浏览器 `window` 的 base64 能力的纯 JS 模拟（L168–236） |
| `storage0` | 存储类 API 的**对象版**封装：值自动 JSON 序列化 / 反序列化。**只有 8 个方法**：`getItem/setItem`、`getPublicItem/setPublicItem`、`getVar/putVar`、`getMyVar/putMyVar`（L308–346）。后端仍是各自原来的后端 |
| `convertBase64Image(url, headers)` | `downloadFile` 到 `hiker://files/cache/test.png`，用作用域对象 `_base64.encodeToString(FileUtil.fileToBytes(path), _base64.NO_WRAP)` 转 base64，删临时文件，返回 `data:image/jpeg;base64,…`（L239–253）。改动版把它改成了返回文件路径——那不是原版行为 |
| `globalMap0` | 8 个方法：`getVar/putVar/hasVar/clearVar`、`getMyVar/putMyVar/hasMyVar/clearMyVar`，建在作用域里的 Java `_globalMap`（`HashMap`）之上：进程级共享（L502–593） |

### 11.2 它改写了哪些 API 绑定

`plugin.js` 不是只往外加名字，它还用 `windows.X = …` **替换了作用域对象上原有的几个 API 绑定**。API 包装本身就是作用域对象的属性（§10.2），所以用户脚本里 `addListener(...)`、`confirm(...)`、`require(...)`、`requirejs(...)` 调到的都是 `plugin.js` 的版本：

| 名字 | 原绑定 | 改写后的行为 | 行 |
|---|---|---|---|
| `addListener` | API [`addListener`](./11-API语义详解.md#api-addListener) | 第 2 参不是字符串时先 `$.toString(param1)`，所以可以直接传函数 | L347–355 |
| `confirm` | API [`confirm`](./11-API语义详解.md#api-confirm) | `param0.confirm` / `param0.cancel` 不是字符串时先 `$.toString` | L356–365 |
| `requirejs` | `initRequire` 放进作用域的 CommonJS 加载器（§9） | 参数以 `http` 开头时模块名取 `md5(url)`，并先 `fetchCache(url, -1)` 预取 | L375–383 |
| `require` | API [`require`](./11-API语义详解.md#api-require) | 参数不含 `://` 时转给 `requirejs(param0)`；其余照旧 | L384–390 |

> **复刻要求**：这四处改写必须对用户脚本生效。把 API 绑定做成「作用域对象的属性」就能自然满足；写成求值包装函数里的词法声明就会被遮蔽。

另有两个**新名字**包的是带 `0` 后缀的 API：`cacheCode` → [`cacheCode0`](./11-API语义详解.md#api-cacheCode0)，`getEpubContent` → [`getEpubContent0`](./11-API语义详解.md#api-getEpubContent0)。`cacheCode`、`getEpubContent` 本身不是 API。

### 11.3 加载期依赖

求值 `plugin.js` 时**当场就会用到**的 API（缺失即 ReferenceError，不是调用时才报）：`fetch` `post` `request` `postRequest` `fetchCookie`（L68–72 取绑定）、`log`（L56）。另有 `addListener` `confirm` `requirejs` `require` 四个作用域属性在加载期被读出来存成 `xxx0`。

**Java 互操作点（3 处）**：L239–253（`java.io.File`、`JavaImporter` + `importPackage(Packages.com.example.hikerview.utils)` 后用 `FileUtil.fileToBytes`、作用域对象 `_base64`，在 `convertBase64Image` 里）；L529–533（`instanceof java.lang.String / Double / Boolean`，在 `get0` 里）；`_globalMap`（Java `HashMap`，由运行时放进作用域；用到 `containsKey` / `get` / `put` / `remove`）。

> 改动版的 `plugin.js` 文件尾还有一段「hiker-safe bootstrap」，会去取四个不在官方包里的可选 asset 并可能多导出一个 `captcha`。原版没有这些（§0.4）。

---

## 12. 深度附录（自动生成细节）

> 本节的表格由 `tools/gen_api_doc.py` 从 `data/api-registry.json` + `data/api-semantics.json` 生成（标记块内勿手改），
> 与 §7 同源。§7 的分组与附录的分组是同一份（`api-semantics.json` 的 `groups`）。

<!-- BEGIN GENERATED:stats -->
#### 隐形注入参数使用频次

| 注入键 | 注入目标 | 出现次数 | 强制覆盖？ |
|---|---|---|---|
| `ruleTitleKey` | MY_TICKET | 27 | 是 |
| `ruleKey` | MY_RULE | 17 | 是 |
| `callbackKey` | CALLBACK_KEY | 9 | 是 |
| `evalKey` | eval | 6 | 是 |
| `urlKey` | MY_URL（`paramN || MY_URL` 兜底） | 4 | 否（`||` 兜底） |
| `typeKey` | MY_TYPE | 4 | 是 |
| `dirKey` | MY_DIR（`paramN || MY_DIR` 兜底） | 1 | 否（`||` 兜底） |

#### 带默认值的参数

| API | 参数 | 默认值 | 生成的语句 |
|---|---|---|---|
| `decodeStr` | `o2` | `UTF-8` | `param1 = param1 \|\| "UTF-8"` |
| `encodeStr` | `o2` | `UTF-8` | `param1 = param1 \|\| "UTF-8"` |
| `batchExecute` | `success` | `0` | `param2 = param2 != null ? param2 : 0` |
| `cacheM3u8` | `fileName` | `a` | `param2 = param2 \|\| "a"` |
| `writeFile` | `mode` | `1` | `param2 = param2 != null ? param2 : 1` |
| `saveFile` | `mode` | `1` | `param2 = param2 != null ? param2 : 1` |
| `readFile` | `mode` | `1` | `param1 = param1 != null ? param1 : 1` |
| `require` | `v` | `0` | `param2 = param2 != null ? param2 : 0` |
| `deleteCache` | `c` | `-1` | `param0 = param0 \|\| "-1"` |
| `requireCache` | `v` | `0` | `param3 = param3 != null ? param3 : 0` |
| `fetchCache` | `v` | `0` | `param3 = param3 != null ? param3 : 0` |
| `xpath` | `type` | `string` | `param2 = param2 \|\| "string"` |
| `setSearchMode` | `mode` | `0` | `param0 = param0 != null ? param0 : 0` |
| `registerTask` | `time` | `10000` | `param1 = param1 != null ? param1 : 10000` |
| `ipping` | `h` | `3000` | `param1 = param1 != null ? param1 : 3000` |

<!-- END GENERATED:stats -->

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
| `setPageReverse` | `refresh` | **与 `refreshPage` 冲突** |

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

除 `refresh` 冲突外，168 个 JS 名互不重复（169 个方法对应 169 个互不相同的 Java 名；`refresh` 这个 alias 被声明两次、后者生效，所以 alias 净新增 16 个名字；169 + 16 = 185 个可见名）——这套 API 刻意避开了「一个名字多种行为」的设计。需要多态时采用**新名字 + 后缀**策略（如 `setResult` / `setHomeResult` / `setSearchResult` / `setPreResult` / `setLastChapterResult`，以及 `pd` / `_pd` / `pdfh` / `_pdfh` 的「带下划线 = 底层版」约定）。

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

<!-- BEGIN GENERATED:registry-by-line -->
#### 附录 A：全量注册表（按源码行号）

列含义：`#` 序号、Java 名、JS 可见名、返回类型、可见参数（已剔除隐形注入）、组、行。

| # | Java 名 | JS 可见名 | Ret | 可见参数 | 组 | 行 |
|---|---|---|---|---|---|---|
| 1 | [`decodeImg`](./11-API语义详解.md#api-decodeImg) | `decodeImg` | STRING | t | 文件 | L293 |
| 2 | [`fetchCodeByWebView`](./11-API语义详解.md#api-fetchCodeByWebView) | `fetchCodeByWebView`、`fcbw` | STRING | url, options | 网络请求 | L298 |
| 3 | [`fetchViaX5`](./11-API语义详解.md#api-fetchViaX5) | `fetchViaX5`、`fetchViaX5` | STRING | url, options | 网络请求 | L303 |
| 4 | [`getFetchViaX5Error`](./11-API语义详解.md#api-getFetchViaX5Error) | `getFetchViaX5Error`、`getFetchViaX5Error` | STRING | — | 网络请求 | L327 |
| 5 | [`getX5PageHtml`](./11-API语义详解.md#api-getX5PageHtml) | `getX5PageHtml`、`getX5PageHtml` | STRING | — | 网络请求 | L336 |
| 6 | [`hjImgBatchLoad`](./11-API语义详解.md#api-hjImgBatchLoad) | `hjImgBatchLoad` | STRING | u, r | 文件 | L345 |
| 7 | [`hjImgCacheHit`](./11-API语义详解.md#api-hjImgCacheHit) | `hjImgCacheHit` | STRING | u | 文件 | L358 |
| 8 | [`hjImgDecode`](./11-API语义详解.md#api-hjImgDecode) | `hjImgDecode` | STRING | t | 文件 | L367 |
| 9 | [`hjImgLoad`](./11-API语义详解.md#api-hjImgLoad) | `hjImgLoad` | STRING | u, r | 文件 | L372 |
| 10 | [`loadImg`](./11-API语义详解.md#api-loadImg) | `loadImg` | STRING | u, r | 文件 | L385 |
| 11 | [`getResCode`](./11-API语义详解.md#api-getResCode) | `getResCode`、`getCode` | STRING | — | 结果回传 | L914 |
| 12 | [`getUrl`](./11-API语义详解.md#api-getUrl) | `getUrl` | STRING | — | URL 与参数 | L919 |
| 13 | [`getParam`](./11-API语义详解.md#api-getParam) | `getParam` | STRING | key, defaultValue | URL 与参数 | L924 |
| 14 | [`getJsPlugin`](./11-API语义详解.md#api-getJsPlugin) | `getJsPlugin` | STRING | — | JS 环境 | L934 |
| 15 | [`getJsLazyPlugin`](./11-API语义详解.md#api-getJsLazyPlugin) | `getJsLazyPlugin` | STRING | — | JS 环境 | L942 |
| 16 | [`getVar`](./11-API语义详解.md#api-getVar) | `getVar` | STRING | o, defaultVal | 存储变量 | L950 |
| 17 | [`getCookie`](./11-API语义详解.md#api-getCookie) | `getCookie` | STRING | o | 网络请求 | L974 |
| 18 | [`getMyVar`](./11-API语义详解.md#api-getMyVar) | `getMyVar` | STRING | o, defaultVal | 存储变量 | L979 |
| 19 | [`putMyVar`](./11-API语义详解.md#api-putMyVar) | `putMyVar` | VOID | o, o2 | 存储变量 | L989 |
| 20 | [`listMyVarKeys`](./11-API语义详解.md#api-listMyVarKeys) | `listMyVarKeys` | JSON | — | 存储变量 | L998 |
| 21 | [`clearMyVar`](./11-API语义详解.md#api-clearMyVar) | `clearMyVar` | VOID | o | 存储变量 | L1019 |
| 22 | [`putVar`](./11-API语义详解.md#api-putVar) | `putVar` | VOID | o, o2 | 存储变量 | L1039 |
| 23 | [`clearVar`](./11-API语义详解.md#api-clearVar) | `clearVar` | VOID | o | 存储变量 | L1054 |
| 24 | [`showLoading`](./11-API语义详解.md#api-showLoading) | `showLoading` | VOID | o | UI 交互 | L1062 |
| 25 | [`hideLoading`](./11-API语义详解.md#api-hideLoading) | `hideLoading` | VOID | — | UI 交互 | L1072 |
| 26 | [`putVar2`](./11-API语义详解.md#api-putVar2) | `putVar2` | VOID | o1, o2 | 存储变量 | L1077 |
| 27 | [`decodeStr`](./11-API语义详解.md#api-decodeStr) | `decodeStr` | STRING | o1, o2=UTF-8 | 加密编码 | L1093 |
| 28 | [`encodeStr`](./11-API语义详解.md#api-encodeStr) | `encodeStr` | STRING | o1, o2=UTF-8 | 加密编码 | L1109 |
| 29 | [`base64Decode`](./11-API语义详解.md#api-base64Decode) | `base64Decode` | STRING | o1 | 加密编码 | L1125 |
| 30 | [`base64Encode`](./11-API语义详解.md#api-base64Encode) | `base64Encode` | STRING | o1 | 加密编码 | L1134 |
| 31 | [`aesDecode`](./11-API语义详解.md#api-aesDecode) | `aesDecode` | STRING | o1, o2 | 加密编码 | L1143 |
| 32 | [`getCryptoJS`](./11-API语义详解.md#api-getCryptoJS) | `getCryptoJS` | STRING | — | 加密编码 | L1156 |
| 33 | [`aesEncode`](./11-API语义详解.md#api-aesEncode) | `aesEncode` | STRING | o1, o2 | 加密编码 | L1165 |
| 34 | [`rsaEncrypt`](./11-API语义详解.md#api-rsaEncrypt) | `rsaEncrypt` | STRING | data, key, options | 加密编码 | L1182 |
| 35 | [`rsaDecrypt`](./11-API语义详解.md#api-rsaDecrypt) | `rsaDecrypt` | STRING | encryptBase64Data, key, options | 加密编码 | L1291 |
| 36 | [`refreshX5WebView`](./11-API语义详解.md#api-refreshX5WebView) | `refreshX5WebView` | VOID | url | UI 交互 | L1396 |
| 37 | [`refreshVideoSource`](./11-API语义详解.md#api-refreshVideoSource) | `refreshVideoSource` | VOID | url, headers | UI 交互 | L1401 |
| 38 | [`refreshX5Desc`](./11-API语义详解.md#api-refreshX5Desc) | `refreshX5Desc` | VOID | desc | UI 交互 | L1414 |
| 39 | [`refreshPage`](./11-API语义详解.md#api-refreshPage) | `refreshPage`、`refresh` | VOID | scrollTop | UI 交互 | L1419 |
| 40 | [`toast`](./11-API语义详解.md#api-toast) | `toast` | VOID | str | UI 交互 | L1427 |
| 41 | [`back`](./11-API语义详解.md#api-back) | `back` | VOID | refreshPage | UI 交互 | L1438 |
| 42 | [`backToHome`](./11-API语义详解.md#api-backToHome) | `backToHome` | VOID | — | UI 交互 | L1444 |
| 43 | [`setStrResult`](./11-API语义详解.md#api-setStrResult) | `setStrResult` | VOID | o | 结果回传 | L1453 |
| 44 | [`log`](./11-API语义详解.md#api-log) | `log` | VOID | o | UI 交互 | L1475 |
| 45 | [`setLastChapterResult`](./11-API语义详解.md#api-setLastChapterResult) | `setLastChapterResult` | VOID | o | 结果回传 | L1501 |
| 46 | [`setPreResult`](./11-API语义详解.md#api-setPreResult) | `setPreResult` | VOID | o | 结果回传 | L1506 |
| 47 | [`setResult`](./11-API语义详解.md#api-setResult) | `setResult` | VOID | o | 结果回传 | L1514 |
| 48 | [`addListener`](./11-API语义详解.md#api-addListener) | `addListener`、`listen` | VOID | event, listener | UI 交互 | L1525 |
| 49 | [`setHomeResult`](./11-API语义详解.md#api-setHomeResult) | `setHomeResult` | VOID | o | 结果回传 | L1538 |
| 50 | [`setSearchResult`](./11-API语义详解.md#api-setSearchResult) | `setSearchResult` | VOID | o | 结果回传 | L1547 |
| 51 | [`updateItem`](./11-API语义详解.md#api-updateItem) | `updateItem` | VOID | id, o | 列表项操作 | L1556 |
| 52 | [`addItemAfter`](./11-API语义详解.md#api-addItemAfter) | `addItemAfter` | VOID | id, o | 列表项操作 | L1584 |
| 53 | [`addItemBefore`](./11-API语义详解.md#api-addItemBefore) | `addItemBefore` | VOID | id, o | 列表项操作 | L1589 |
| 54 | [`deleteItem`](./11-API语义详解.md#api-deleteItem) | `deleteItem` | VOID | o | 列表项操作 | L1627 |
| 55 | [`deleteItemByCls`](./11-API语义详解.md#api-deleteItemByCls) | `deleteItemByCls` | VOID | o | 列表项操作 | L1658 |
| 56 | [`_findItem`](./11-API语义详解.md#api-_findItem) | `_findItem` | JSON | o | 列表项操作 | L1669 |
| 57 | [`_findItemsByCls`](./11-API语义详解.md#api-_findItemsByCls) | `_findItemsByCls` | JSON | o | 列表项操作 | L1682 |
| 58 | [`setError`](./11-API语义详解.md#api-setError) | `setError`、`error` | VOID | o | 结果回传 | L1834 |
| 59 | [`copy`](./11-API语义详解.md#api-copy) | `copy` | VOID | o | UI 交互 | L1904 |
| 60 | [`saveImage`](./11-API语义详解.md#api-saveImage) | `saveImage` | VOID | url, path | 文件 | L1915 |
| 61 | [`fileExist`](./11-API语义详解.md#api-fileExist) | `fileExist`、`exist` | BOOL | path | 文件 | L1926 |
| 62 | [`batchFetch`](./11-API语义详解.md#api-batchFetch) | `batchFetch`、`bf` | JSON | params, threadNum | 网络请求 | L1994 |
| 63 | [`syncExecute`](./11-API语义详解.md#api-syncExecute) | `syncExecute` | OBJECT | task | 模块加载 | L2007 |
| 64 | [`batchExecute`](./11-API语义详解.md#api-batchExecute) | `batchExecute`、`be` | VOID | tasks, listener0, success=0 | 模块加载 | L2027 |
| 65 | [`confirm`](./11-API语义详解.md#api-confirm) | `confirm` | VOID | ev | UI 交互 | L2161 |
| 66 | [`showSelectOptions`](./11-API语义详解.md#api-showSelectOptions) | `showSelectOptions` | VOID | ev | UI 交互 | L2171 |
| 67 | [`request`](./11-API语义详解.md#api-request) | `request` | STRING | url, options | 网络请求 | L2241 |
| 68 | [`fetchPC`](./11-API语义详解.md#api-fetchPC) | `fetchPC` | STRING | url, options | 网络请求 | L2246 |
| 69 | [`cacheM3u8`](./11-API语义详解.md#api-cacheM3u8) | `cacheM3u8` | STRING | url, options, fileName=a | 媒体 | L2312 |
| 70 | [`fixM3u8`](./11-API语义详解.md#api-fixM3u8) | `fixM3u8` | STRING | url, content | 媒体 | L2321 |
| 71 | [`batchCacheM3u8`](./11-API语义详解.md#api-batchCacheM3u8) | `batchCacheM3u8`、`bcm` | JSON | params | 媒体 | L2326 |
| 72 | [`post`](./11-API语义详解.md#api-post) | `post` | STRING | arg0, arg1, arg2 | 网络请求 | L2340 |
| 73 | [`postRequest`](./11-API语义详解.md#api-postRequest) | `postRequest` | STRING | arg0, arg1, arg2 | 网络请求 | L2345 |
| 74 | [`postPC`](./11-API语义详解.md#api-postPC) | `postPC` | STRING | arg0, arg1, arg2 | 网络请求 | L2350 |
| 75 | [`buildUrl`](./11-API语义详解.md#api-buildUrl) | `buildUrl` | STRING | arg0, arg1 | URL 与参数 | L2355 |
| 76 | [`fetch`](./11-API语义详解.md#api-fetch) | `fetch` | STRING | url, options | 网络请求 | L2379 |
| 77 | [`closeMe`](./11-API语义详解.md#api-closeMe) | `closeMe` | VOID | obj | 文件 | L2400 |
| 78 | [`fetchCookie`](./11-API语义详解.md#api-fetchCookie) | `fetchCookie` | STRING | url, options | 网络请求 | L2411 |
| 79 | [`executeWebRule`](./11-API语义详解.md#api-executeWebRule) | `executeWebRule`、`ewr` | STRING | url, rule, options | 网络请求 | L2454 |
| 80 | [`writeFile`](./11-API语义详解.md#api-writeFile) | `writeFile` | VOID | filePath, content, mode=1 | 文件 | L2539 |
| 81 | [`writeHexFile`](./11-API语义详解.md#api-writeHexFile) | `writeHexFile` | VOID | filePath, content | 文件 | L2544 |
| 82 | [`getPath`](./11-API语义详解.md#api-getPath) | `getPath` | STRING | filePath | 文件 | L2554 |
| 83 | [`saveFile`](./11-API语义详解.md#api-saveFile) | `saveFile` | VOID | filePath, content, mode=1 | 文件 | L2566 |
| 84 | [`readFile`](./11-API语义详解.md#api-readFile) | `readFile` | STRING | filePath, mode=1 | 文件 | L2576 |
| 85 | [`deleteFile`](./11-API语义详解.md#api-deleteFile) | `deleteFile` | VOID | filePath | 文件 | L2585 |
| 86 | [`setPageTitle`](./11-API语义详解.md#api-setPageTitle) | `setPageTitle` | VOID | title | UI 交互 | L2676 |
| 87 | [`getPageTitle`](./11-API语义详解.md#api-getPageTitle) | `getPageTitle` | STRING | — | UI 交互 | L2681 |
| 88 | [`setPagePicUrl`](./11-API语义详解.md#api-setPagePicUrl) | `setPagePicUrl` | VOID | title | UI 交互 | L2686 |
| 89 | [`setLastChapterRule`](./11-API语义详解.md#api-setLastChapterRule) | `setLastChapterRule` | VOID | rule | 结果回传 | L2691 |
| 90 | [`setPageParams`](./11-API语义详解.md#api-setPageParams) | `setPageParams` | VOID | t | UI 交互 | L2696 |
| 91 | [`parseDomForHtml`](./11-API语义详解.md#api-parseDomForHtml) | `parseDomForHtml`、`pdfh` | STRING | o1, o2 | DOM 解析 | L2706 |
| 92 | [`parseDomForArray`](./11-API语义详解.md#api-parseDomForArray) | `parseDomForArray`、`pdfa` | JSON | o1, o2 | DOM 解析 | L2713 |
| 93 | [`parseDom`](./11-API语义详解.md#api-parseDom) | `parseDom`、`pd` | STRING | o1, o2 | DOM 解析 | L2723 |
| 94 | [`_pdfh`](./11-API语义详解.md#api-_pdfh) | `_pdfh` | STRING | o1, o2 | DOM 解析 | L2733 |
| 95 | [`_pd`](./11-API语义详解.md#api-_pd) | `_pd` | STRING | o1, o2, o3 | DOM 解析 | L2740 |
| 96 | [`_pdfa`](./11-API语义详解.md#api-_pdfa) | `_pdfa` | JSON | o1, o2 | DOM 解析 | L2751 |
| 97 | [`_pdfl`](./11-API语义详解.md#api-_pdfl) | `_pdfl` | JSON | o1, o2, o3, o4, o5 | DOM 解析 | L2761 |
| 98 | [`joinUrl`](./11-API语义详解.md#api-joinUrl) | `joinUrl` | STRING | o1, o2 | URL 与参数 | L2774 |
| 99 | [`getUaObject`](./11-API语义详解.md#api-getUaObject) | `getUaObject` | STRING | — | UI 交互 | L2784 |
| 100 | [`hasHomeSub`](./11-API语义详解.md#api-hasHomeSub) | `hasHomeSub` | BOOL | url | UI 交互 | L2792 |
| 101 | [`getHomeSub`](./11-API语义详解.md#api-getHomeSub) | `getHomeSub` | JSON | — | UI 交互 | L2813 |
| 102 | [`getPastes`](./11-API语义详解.md#api-getPastes) | `getPastes` | JSON | — | UI 交互 | L2818 |
| 103 | [`parsePaste`](./11-API语义详解.md#api-parsePaste) | `parsePaste` | STRING | url | UI 交互 | L2823 |
| 104 | [`sharePaste`](./11-API语义详解.md#api-sharePaste) | `sharePaste` | STRING | content, paste | UI 交互 | L2828 |
| 105 | [`getLastRules`](./11-API语义详解.md#api-getLastRules) | `getLastRules` | JSON | c | UI 交互 | L2837 |
| 106 | [`getRuleCount`](./11-API语义详解.md#api-getRuleCount) | `getRuleCount` | STRING | — | UI 交互 | L2859 |
| 107 | [`getItem`](./11-API语义详解.md#api-getItem) | `getItem` | STRING | key, def | 存储变量 | L2864 |
| 108 | [`clearItem`](./11-API语义详解.md#api-clearItem) | `clearItem` | VOID | key | 存储变量 | L2882 |
| 109 | [`setItem`](./11-API语义详解.md#api-setItem) | `setItem` | VOID | key, v | 存储变量 | L2900 |
| 110 | [`setPublicItem`](./11-API语义详解.md#api-setPublicItem) | `setPublicItem` | VOID | key, v | 存储变量 | L2905 |
| 111 | [`getPublicItem`](./11-API语义详解.md#api-getPublicItem) | `getPublicItem` | STRING | key, v | 存储变量 | L2921 |
| 112 | [`clearPublicItem`](./11-API语义详解.md#api-clearPublicItem) | `clearPublicItem` | VOID | key | 存储变量 | L2939 |
| 113 | [`getAppVersion`](./11-API语义详解.md#api-getAppVersion) | `getAppVersion` | Num | — | UI 交互 | L2983 |
| 114 | [`getColTypes`](./11-API语义详解.md#api-getColTypes) | `getColTypes` | JSON | — | UI 交互 | L2994 |
| 115 | [`isLogin`](./11-API语义详解.md#api-isLogin) | `isLogin` | BOOL | — | UI 交互 | L2999 |
| 116 | [`requireDownload`](./11-API语义详解.md#api-requireDownload) | `requireDownload` | VOID | u, p, headers | 模块加载 | L3004 |
| 117 | [`downloadFile`](./11-API语义详解.md#api-downloadFile) | `downloadFile` | VOID | u, p, headers | 文件 | L3012 |
| 118 | [`loadJavaClass`](./11-API语义详解.md#api-loadJavaClass) | `loadJavaClass` | OBJECT | p, c, so | 模块加载 | L3076 |
| 119 | [`findJavaClass`](./11-API语义详解.md#api-findJavaClass) | `findJavaClass` | OBJECT | p, c, so | 模块加载 | L3103 |
| 120 | [`evalPrivateJS`](./11-API语义详解.md#api-evalPrivateJS) | `evalPrivateJS` | OBJECT | c | 加密编码 | L3168 |
| 121 | [`hexToBytes`](./11-API语义详解.md#api-hexToBytes) | `hexToBytes` | OBJECT | c | 加密编码 | L3176 |
| 122 | [`hexToBase64`](./11-API语义详解.md#api-hexToBase64) | `hexToBase64` | STRING | c | 加密编码 | L3184 |
| 123 | [`require`](./11-API语义详解.md#api-require) | `require` | OBJECT | c, options, v=0 | 模块加载 | L3193 |
| 124 | [`deleteCache`](./11-API语义详解.md#api-deleteCache) | `deleteCache` | VOID | c=-1 | 模块加载 | L3198 |
| 125 | [`requireCache`](./11-API语义详解.md#api-requireCache) | `requireCache`、`rc` | OBJECT | c, h, options, v=0 | 模块加载 | L3208 |
| 126 | [`fetchCache`](./11-API语义详解.md#api-fetchCache) | `fetchCache`、`fc` | STRING | c, h, options, v=0 | 模块加载 | L3238 |
| 127 | [`getIP`](./11-API语义详解.md#api-getIP) | `getIP` | STRING | — | 网络请求 | L3252 |
| 128 | [`md5`](./11-API语义详解.md#api-md5) | `md5` | STRING | c | 加密编码 | L3369 |
| 129 | [`getPrivateJS`](./11-API语义详解.md#api-getPrivateJS) | `getPrivateJS` | STRING | c | 加密编码 | L3374 |
| 130 | [`xpath`](./11-API语义详解.md#api-xpath) | `xpath` | OBJECT | html, exp, type=string | DOM 解析 | L3379 |
| 131 | [`xpathArray`](./11-API语义详解.md#api-xpathArray) | `xpathArray`、`xpa` | JSON | html, exp | DOM 解析 | L3400 |
| 132 | [`getHome`](./11-API语义详解.md#api-getHome) | `getHome` | STRING | url | URL 与参数 | L3414 |
| 133 | [`buildWebDav`](./11-API语义详解.md#api-buildWebDav) | `buildWebDav` | OBJECT | url, user, pwd | 系统集成 | L3426 |
| 134 | [`cacheCode0`](./11-API语义详解.md#api-cacheCode0) | `cacheCode0` | VOID | code | 存储变量 | L3439 |
| 135 | [`getCpuAbi`](./11-API语义详解.md#api-getCpuAbi) | `getCpuAbi` | STRING | — | UI 交互 | L3446 |
| 136 | [`getSearchMode`](./11-API语义详解.md#api-getSearchMode) | `getSearchMode` | Num | — | UI 交互 | L3451 |
| 137 | [`setSearchMode`](./11-API语义详解.md#api-setSearchMode) | `setSearchMode` | VOID | mode=0 | UI 交互 | L3456 |
| 138 | [`searchContains`](./11-API语义详解.md#api-searchContains) | `searchContains` | BOOL | text, key, ignoreCase | 文本与文档 | L3468 |
| 139 | [`getEpubChapters`](./11-API语义详解.md#api-getEpubChapters) | `getEpubChapters` | JSON | path | 文本与文档 | L3474 |
| 140 | [`getEpubContent0`](./11-API语义详解.md#api-getEpubContent0) | `getEpubContent0` | STRING | path, url | 文本与文档 | L3479 |
| 141 | [`getEpubMetadata`](./11-API语义详解.md#api-getEpubMetadata) | `getEpubMetadata` | JSON | path | 文本与文档 | L3485 |
| 142 | [`registerDNS`](./11-API语义详解.md#api-registerDNS) | `registerDNS` | VOID | options | 系统集成 | L3494 |
| 143 | [`justTestSign`](./11-API语义详解.md#api-justTestSign) | `justTestSign` | STRING | appId, devId, userId | 加密编码 | L3516 |
| 144 | [`registerTask`](./11-API语义详解.md#api-registerTask) | `registerTask` | VOID | id, time=10000, js | UI 交互 | L3535 |
| 145 | [`unRegisterTask`](./11-API语义详解.md#api-unRegisterTask) | `unRegisterTask` | VOID | id | UI 交互 | L3559 |
| 146 | [`startProxyServer`](./11-API语义详解.md#api-startProxyServer) | `startProxyServer` | STRING | js | 网络请求 | L3568 |
| 147 | [`ipping`](./11-API语义详解.md#api-ipping) | `ipping` | BOOL | ip, h=3000 | 网络请求 | L3601 |
| 148 | [`getPrivacyPasswordLen`](./11-API语义详解.md#api-getPrivacyPasswordLen) | `getPrivacyPasswordLen` | Num | — | UI 交互 | L3621 |
| 149 | [`checkPrivacyPassword`](./11-API语义详解.md#api-checkPrivacyPassword) | `checkPrivacyPassword` | BOOL | p | UI 交互 | L3630 |
| 150 | [`addWebProxyRule`](./11-API语义详解.md#api-addWebProxyRule) | `addWebProxyRule` | VOID | c | 系统集成 | L3667 |
| 151 | [`removeWebProxyRule`](./11-API语义详解.md#api-removeWebProxyRule) | `removeWebProxyRule` | VOID | c | 系统集成 | L3680 |
| 152 | [`refreshWebProxyRule`](./11-API语义详解.md#api-refreshWebProxyRule) | `refreshWebProxyRule` | VOID | — | 系统集成 | L3689 |
| 153 | [`png2Ts`](./11-API语义详解.md#api-png2Ts) | `png2Ts` | VOID | c, headers | 媒体 | L3694 |
| 154 | [`refreshVideoUrl`](./11-API语义详解.md#api-refreshVideoUrl) | `refreshVideoUrl` | VOID | c, r | UI 交互 | L3719 |
| 155 | [`setPageReverse`](./11-API语义详解.md#api-setPageReverse) | `setPageReverse`、`refresh` | VOID | reverse | UI 交互 | L3735 |
| 156 | [`publishRule`](./11-API语义详解.md#api-publishRule) | `publishRule` | VOID | c | UI 交互 | L3741 |
| 157 | [`openAppIntent`](./11-API语义详解.md#api-openAppIntent) | `openAppIntent` | BOOL | p, a, param | UI 交互 | L3760 |
| 158 | [`createQRCode`](./11-API语义详解.md#api-createQRCode) | `createQRCode` | VOID | text, arg1 | 文件 | L3831 |
| 159 | [`createQRCodeToFile`](./11-API语义详解.md#api-createQRCodeToFile) | `createQRCodeToFile` | STRING | text | 文件 | L3883 |
| 160 | [`startQRScanPage`](./11-API语义详解.md#api-startQRScanPage) | `startQRScanPage` | VOID | — | UI 交互 | L3908 |
| 161 | [`toCorrectJSONString`](./11-API语义详解.md#api-toCorrectJSONString) | `toCorrectJSONString` | STRING | text | 文本与文档 | L3933 |
| 162 | [`getCurrentActivity`](./11-API语义详解.md#api-getCurrentActivity) | `getCurrentActivity` | OBJECT | — | UI 交互 | L3949 |
| 163 | [`shareDirectory`](./11-API语义详解.md#api-shareDirectory) | `shareDirectory` | VOID | p, p2 | UI 交互 | L3966 |
| 164 | [`copyFiles`](./11-API语义详解.md#api-copyFiles) | `copyFiles` | Num | p, p2 | 文件 | L4017 |
| 165 | [`refreshReadData`](./11-API语义详解.md#api-refreshReadData) | `refreshReadData` | VOID | p | UI 交互 | L4053 |
| 166 | [`proxyClearM3u8`](./11-API语义详解.md#api-proxyClearM3u8) | `proxyClearM3u8` | STRING | u, h, r | 媒体 | L4061 |
| 167 | [`isVideoOrMusic`](./11-API语义详解.md#api-isVideoOrMusic) | `isVideoOrMusic` | BOOL | u | 媒体 | L4093 |
| 168 | [`initChaquopy`](./11-API语义详解.md#api-initChaquopy) | `initChaquopy` | VOID | u | 媒体 | L4101 |
| 169 | [`isShorthand`](./11-API语义详解.md#api-isShorthand) | `isShorthand` | BOOL | u | JS 环境 | L4124 |

<!-- END GENERATED:registry-by-line -->

---

<!-- BEGIN GENERATED:name-index -->
#### 附录 B：JS 端名字索引（字母序）

| JS 名 | 指向 | 组 |
|---|---|---|
| `_findItem` | `_findItem` | 列表项操作 |
| `_findItemsByCls` | `_findItemsByCls` | 列表项操作 |
| `_pd` | `_pd` | DOM 解析 |
| `_pdfa` | `_pdfa` | DOM 解析 |
| `_pdfh` | `_pdfh` | DOM 解析 |
| `_pdfl` | `_pdfl` | DOM 解析 |
| `addItemAfter` | `addItemAfter` | 列表项操作 |
| `addItemBefore` | `addItemBefore` | 列表项操作 |
| `addListener` | `addListener` | UI 交互 |
| `addWebProxyRule` | `addWebProxyRule` | 系统集成 |
| `aesDecode` | `aesDecode` | 加密编码 |
| `aesEncode` | `aesEncode` | 加密编码 |
| `back` | `back` | UI 交互 |
| `backToHome` | `backToHome` | UI 交互 |
| `base64Decode` | `base64Decode` | 加密编码 |
| `base64Encode` | `base64Encode` | 加密编码 |
| `batchCacheM3u8` | `batchCacheM3u8` | 媒体 |
| `batchExecute` | `batchExecute` | 模块加载 |
| `batchFetch` | `batchFetch` | 网络请求 |
| `bcm` | `batchCacheM3u8`（alias） | 媒体 |
| `be` | `batchExecute`（alias） | 模块加载 |
| `bf` | `batchFetch`（alias） | 网络请求 |
| `buildUrl` | `buildUrl` | URL 与参数 |
| `buildWebDav` | `buildWebDav` | 系统集成 |
| `cacheCode0` | `cacheCode0` | 存储变量 |
| `cacheM3u8` | `cacheM3u8` | 媒体 |
| `checkPrivacyPassword` | `checkPrivacyPassword` | UI 交互 |
| `clearItem` | `clearItem` | 存储变量 |
| `clearMyVar` | `clearMyVar` | 存储变量 |
| `clearPublicItem` | `clearPublicItem` | 存储变量 |
| `clearVar` | `clearVar` | 存储变量 |
| `closeMe` | `closeMe` | 文件 |
| `confirm` | `confirm` | UI 交互 |
| `copy` | `copy` | UI 交互 |
| `copyFiles` | `copyFiles` | 文件 |
| `createQRCode` | `createQRCode` | 文件 |
| `createQRCodeToFile` | `createQRCodeToFile` | 文件 |
| `decodeImg` | `decodeImg` | 文件 |
| `decodeStr` | `decodeStr` | 加密编码 |
| `deleteCache` | `deleteCache` | 模块加载 |
| `deleteFile` | `deleteFile` | 文件 |
| `deleteItem` | `deleteItem` | 列表项操作 |
| `deleteItemByCls` | `deleteItemByCls` | 列表项操作 |
| `downloadFile` | `downloadFile` | 文件 |
| `encodeStr` | `encodeStr` | 加密编码 |
| `error` | `setError`（alias） | 结果回传 |
| `evalPrivateJS` | `evalPrivateJS` | 加密编码 |
| `ewr` | `executeWebRule`（alias） | 网络请求 |
| `executeWebRule` | `executeWebRule` | 网络请求 |
| `exist` | `fileExist`（alias） | 文件 |
| `fc` | `fetchCache`（alias） | 模块加载 |
| `fcbw` | `fetchCodeByWebView`（alias） | 网络请求 |
| `fetch` | `fetch` | 网络请求 |
| `fetchCache` | `fetchCache` | 模块加载 |
| `fetchCodeByWebView` | `fetchCodeByWebView` | 网络请求 |
| `fetchCookie` | `fetchCookie` | 网络请求 |
| `fetchPC` | `fetchPC` | 网络请求 |
| `fetchViaX5` | `fetchViaX5` | 网络请求 |
| `fetchViaX5` | `fetchViaX5` | 网络请求 |
| `fileExist` | `fileExist` | 文件 |
| `findJavaClass` | `findJavaClass` | 模块加载 |
| `fixM3u8` | `fixM3u8` | 媒体 |
| `getAppVersion` | `getAppVersion` | UI 交互 |
| `getCode` | `getResCode`（alias） | 结果回传 |
| `getColTypes` | `getColTypes` | UI 交互 |
| `getCookie` | `getCookie` | 网络请求 |
| `getCpuAbi` | `getCpuAbi` | UI 交互 |
| `getCryptoJS` | `getCryptoJS` | 加密编码 |
| `getCurrentActivity` | `getCurrentActivity` | UI 交互 |
| `getEpubChapters` | `getEpubChapters` | 文本与文档 |
| `getEpubContent0` | `getEpubContent0` | 文本与文档 |
| `getEpubMetadata` | `getEpubMetadata` | 文本与文档 |
| `getFetchViaX5Error` | `getFetchViaX5Error` | 网络请求 |
| `getFetchViaX5Error` | `getFetchViaX5Error` | 网络请求 |
| `getHome` | `getHome` | URL 与参数 |
| `getHomeSub` | `getHomeSub` | UI 交互 |
| `getIP` | `getIP` | 网络请求 |
| `getItem` | `getItem` | 存储变量 |
| `getJsLazyPlugin` | `getJsLazyPlugin` | JS 环境 |
| `getJsPlugin` | `getJsPlugin` | JS 环境 |
| `getLastRules` | `getLastRules` | UI 交互 |
| `getMyVar` | `getMyVar` | 存储变量 |
| `getPageTitle` | `getPageTitle` | UI 交互 |
| `getParam` | `getParam` | URL 与参数 |
| `getPastes` | `getPastes` | UI 交互 |
| `getPath` | `getPath` | 文件 |
| `getPrivacyPasswordLen` | `getPrivacyPasswordLen` | UI 交互 |
| `getPrivateJS` | `getPrivateJS` | 加密编码 |
| `getPublicItem` | `getPublicItem` | 存储变量 |
| `getResCode` | `getResCode` | 结果回传 |
| `getRuleCount` | `getRuleCount` | UI 交互 |
| `getSearchMode` | `getSearchMode` | UI 交互 |
| `getUaObject` | `getUaObject` | UI 交互 |
| `getUrl` | `getUrl` | URL 与参数 |
| `getVar` | `getVar` | 存储变量 |
| `getX5PageHtml` | `getX5PageHtml` | 网络请求 |
| `getX5PageHtml` | `getX5PageHtml` | 网络请求 |
| `hasHomeSub` | `hasHomeSub` | UI 交互 |
| `hexToBase64` | `hexToBase64` | 加密编码 |
| `hexToBytes` | `hexToBytes` | 加密编码 |
| `hideLoading` | `hideLoading` | UI 交互 |
| `hjImgBatchLoad` | `hjImgBatchLoad` | 文件 |
| `hjImgCacheHit` | `hjImgCacheHit` | 文件 |
| `hjImgDecode` | `hjImgDecode` | 文件 |
| `hjImgLoad` | `hjImgLoad` | 文件 |
| `initChaquopy` | `initChaquopy` | 媒体 |
| `ipping` | `ipping` | 网络请求 |
| `isLogin` | `isLogin` | UI 交互 |
| `isShorthand` | `isShorthand` | JS 环境 |
| `isVideoOrMusic` | `isVideoOrMusic` | 媒体 |
| `joinUrl` | `joinUrl` | URL 与参数 |
| `justTestSign` | `justTestSign` | 加密编码 |
| `listen` | `addListener`（alias） | UI 交互 |
| `listMyVarKeys` | `listMyVarKeys` | 存储变量 |
| `loadImg` | `loadImg` | 文件 |
| `loadJavaClass` | `loadJavaClass` | 模块加载 |
| `log` | `log` | UI 交互 |
| `md5` | `md5` | 加密编码 |
| `openAppIntent` | `openAppIntent` | UI 交互 |
| `parseDom` | `parseDom` | DOM 解析 |
| `parseDomForArray` | `parseDomForArray` | DOM 解析 |
| `parseDomForHtml` | `parseDomForHtml` | DOM 解析 |
| `parsePaste` | `parsePaste` | UI 交互 |
| `pd` | `parseDom`（alias） | DOM 解析 |
| `pdfa` | `parseDomForArray`（alias） | DOM 解析 |
| `pdfh` | `parseDomForHtml`（alias） | DOM 解析 |
| `png2Ts` | `png2Ts` | 媒体 |
| `post` | `post` | 网络请求 |
| `postPC` | `postPC` | 网络请求 |
| `postRequest` | `postRequest` | 网络请求 |
| `proxyClearM3u8` | `proxyClearM3u8` | 媒体 |
| `publishRule` | `publishRule` | UI 交互 |
| `putMyVar` | `putMyVar` | 存储变量 |
| `putVar` | `putVar` | 存储变量 |
| `putVar2` | `putVar2` | 存储变量 |
| `rc` | `requireCache`（alias） | 模块加载 |
| `readFile` | `readFile` | 文件 |
| `refresh` | `setPageReverse`（生效）；`refreshPage` 的同名 alias 被覆盖 | UI 交互 |
| `refresh` | `setPageReverse`（生效）；`refreshPage` 的同名 alias 被覆盖 | UI 交互 |
| `refreshPage` | `refreshPage` | UI 交互 |
| `refreshReadData` | `refreshReadData` | UI 交互 |
| `refreshVideoSource` | `refreshVideoSource` | UI 交互 |
| `refreshVideoUrl` | `refreshVideoUrl` | UI 交互 |
| `refreshWebProxyRule` | `refreshWebProxyRule` | 系统集成 |
| `refreshX5Desc` | `refreshX5Desc` | UI 交互 |
| `refreshX5WebView` | `refreshX5WebView` | UI 交互 |
| `registerDNS` | `registerDNS` | 系统集成 |
| `registerTask` | `registerTask` | UI 交互 |
| `removeWebProxyRule` | `removeWebProxyRule` | 系统集成 |
| `request` | `request` | 网络请求 |
| `require` | `require` | 模块加载 |
| `requireCache` | `requireCache` | 模块加载 |
| `requireDownload` | `requireDownload` | 模块加载 |
| `rsaDecrypt` | `rsaDecrypt` | 加密编码 |
| `rsaEncrypt` | `rsaEncrypt` | 加密编码 |
| `saveFile` | `saveFile` | 文件 |
| `saveImage` | `saveImage` | 文件 |
| `searchContains` | `searchContains` | 文本与文档 |
| `setError` | `setError` | 结果回传 |
| `setHomeResult` | `setHomeResult` | 结果回传 |
| `setItem` | `setItem` | 存储变量 |
| `setLastChapterResult` | `setLastChapterResult` | 结果回传 |
| `setLastChapterRule` | `setLastChapterRule` | 结果回传 |
| `setPageParams` | `setPageParams` | UI 交互 |
| `setPagePicUrl` | `setPagePicUrl` | UI 交互 |
| `setPageReverse` | `setPageReverse` | UI 交互 |
| `setPageTitle` | `setPageTitle` | UI 交互 |
| `setPreResult` | `setPreResult` | 结果回传 |
| `setPublicItem` | `setPublicItem` | 存储变量 |
| `setResult` | `setResult` | 结果回传 |
| `setSearchMode` | `setSearchMode` | UI 交互 |
| `setSearchResult` | `setSearchResult` | 结果回传 |
| `setStrResult` | `setStrResult` | 结果回传 |
| `shareDirectory` | `shareDirectory` | UI 交互 |
| `sharePaste` | `sharePaste` | UI 交互 |
| `showLoading` | `showLoading` | UI 交互 |
| `showSelectOptions` | `showSelectOptions` | UI 交互 |
| `startProxyServer` | `startProxyServer` | 网络请求 |
| `startQRScanPage` | `startQRScanPage` | UI 交互 |
| `syncExecute` | `syncExecute` | 模块加载 |
| `toast` | `toast` | UI 交互 |
| `toCorrectJSONString` | `toCorrectJSONString` | 文本与文档 |
| `unRegisterTask` | `unRegisterTask` | UI 交互 |
| `updateItem` | `updateItem` | 列表项操作 |
| `writeFile` | `writeFile` | 文件 |
| `writeHexFile` | `writeHexFile` | 文件 |
| `xpa` | `xpathArray`（alias） | DOM 解析 |
| `xpath` | `xpath` | DOM 解析 |
| `xpathArray` | `xpathArray` | DOM 解析 |

<!-- END GENERATED:name-index -->
