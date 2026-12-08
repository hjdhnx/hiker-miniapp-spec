# 海阔视界「小程序」设计文档集

> 从 APK 源码逆向得到的完整机制规格，目标是**让任意开发者用任意语言复刻完整小程序机制，不再局限于 Android 生态**。
>
> 证据基线：`hiker-8.83`（3885 个反编译 `.java` + 内置手册 + 真机实测）｜ 最近一次全面核实：2026-12-06
>
> **本页是整个仓库的导航入口**：查任何东西都从这里出发（见「怎么查」「ID 与术语」）。

---

## 快速开始

| 你是… / 你要… | 从这里开始 |
|---|---|
| 想先看结论 | [`00-设计理念与总纲.md`](./00-设计理念与总纲.md)（一页纸结论 + 17 条不变量） |
| 要动手写代码 | [`08-复刻实施指南.md`](./08-复刻实施指南.md) → [`04-渲染协议.md`](./04-渲染协议.md) → [`06-解析器规范.md`](./06-解析器规范.md) |
| 要实现 JS 运行时 / 某个 API | [`05-JS运行时与API规范.md`](./05-JS运行时与API规范.md)（机制）+ [`11-API语义详解.md`](./11-API语义详解.md)（逐条语义） |
| 哪些是小程序核心、哪些是海阔 App 的周边功能；`assets/` 里哪些文件要内置 | [`12`](./12-宿主子系统官方核对.md#hs-scope) §7–§8 |
| API 背后的宿主行为：`fetch` 的客户端、DoH、局域网服务、广告拦截、两包逐方法对照 | [`12-宿主子系统官方核对.md`](./12-宿主子系统官方核对.md)，锚点 `hs-http` `hs-doh` `hs-lan` `hs-adblock` `hs-x5` `hs-misc` `hs-port` | `data/modified-apk.json` → `strictDiff` |
| 要理解数据结构 | [`02-数据契约.md`](./02-数据契约.md)（含 TypeScript / Rust 现成定义） |
| 要做 UI | [`prototypes/wireframe.html`](../prototypes/wireframe.html)（浏览器直接打开，可交互） |
| 要评估可行性 | [`10-可复刻性自检.md`](./10-可复刻性自检.md) §6 成熟度模型 |
| 是 agent / 要机器读取 | [`data/`](../data/) 下的 JSON（见「机读数据与维护流程」），再用本页的 ID 去文档里找说明 |
| 要验证自己的规则 | `python -I tools/check_invariants.py <你的规则>` |
| 要改这份文档 | 「机读数据与维护流程」（改数据 → 生成 → 校验） |

---

## 一句话概括这套机制

**一条 JSON 规则（Rule）+ 一个受控 JS 运行时 + 一套 60 栅格渲染协议（Item / col_type）**，把任意网页/API 变成原生列表。

```
URL 模板 ──请求──▶ HTML/JSON ──解析(选择器 or JS)──▶ Item[] ──按 col_type 渲染──▶ 原生列表
                                                          │
                                            点击 Item.url ─┴──▶ 13 步 URL 分发（页面/媒体/能力/协议）
```

所有复杂度（分类、搜索、二级、子页面、播放、阅读、下载、打包、订阅）都是这条管道的**参数化扩展**，没有第二个执行模型。

---

## 怎么查（任务 → 位置）

| 我想知道… | 看这里 | 机读形式 |
|---|---|---|
| 某个 API 做什么、返回什么、有什么坑 | [`11`](./11-API语义详解.md)，锚点 `api-<Java 名>` | `data/api-semantics.json` → `apis` |
| 某个 API 的签名、参数注解、源码行号 | [`05`](./05-JS运行时与API规范.md) §7、附录 A | `data/api-registry.json` |
| 某个别名指向谁（`fcbw`、`rc`、`refresh`…） | [`05`](./05-JS运行时与API规范.md) 附录 B | `api-registry.json` 的 `alias` |
| 规则脚本运行时能看到哪些变量 | [`05`](./05-JS运行时与API规范.md) §4 | `data/injected-globals.json` |
| 每种入口（首页 / 搜索 / 预处理 / 二级…）的前导代码顺序 | [`05`](./05-JS运行时与API规范.md) §3 | `data/script-assembly.json` |
| `$` 工具、`plugin.js` 提供了什么 | [`05`](./05-JS运行时与API规范.md) §10–§11 | `data/builtin-scripts.json` |
| 内置脚本改写了哪些 API、加载期依赖什么 | [`05`](./05-JS运行时与API规范.md) §11.2–§11.3 | `data/builtin-scripts.json` |
| 某条 API 是不是官方 APK 里的；core 提取包与原版的差异 | [`05`](./05-JS运行时与API规范.md) §0.4 | `data/official-apk.json` |
| 改造包（Safe 8.83）比官方多了什么：API、内置脚本、asset、被改过的方法、新增的类 | [`05`](./05-JS运行时与API规范.md) §0.5 | `data/modified-apk.json`、`data/modified-only-apis.json`（10 个 API 的语义） |
| 官方 APK 的 `assets/` 里有哪些文件、各多大 | — | `data/apk-assets.json`（官方 `assets/` 清单；`hiker://assets/` 只读其中白名单 6 项） |
| 条目地址 `download://`、长按菜单的「下载资源 / 批量下载」、下载记录页 | [`03`](./03-URL协议与路由规范.md) §10 | `data/records.json`（DownloadRecord） |
| 云剪贴板九家里哪几家还能真正上传、`sharePaste` 该默认用谁 | [`07`](./07-分发与打包格式.md) §5.5.7 | `data/cloud-paste-probe.json` |
| `fetch('hiker://…')` 这类伪地址取数时得到什么 | [`03`](./03-URL协议与路由规范.md) §2.1 的第二张表 | `data/records.json`（书签 / 下载 / 收藏 / 历史的字段） |
| 选择器怎么写、怎么求值 | [`06`](./06-解析器规范.md) §1–§2（`pdfh` 系）、§9（`_pdfh` 系） | — |
| 某个 col_type 的跨度 / 布局 / 聚合 | [`04`](./04-渲染协议.md) §2、§4 | `data/col-types.json` |
| 规则有哪些字段 | [`02`](./02-数据契约.md) §1 | — |
| 一个 URL 点下去会发生什么 | [`03`](./03-URL协议与路由规范.md) §5–§6 | — |
| 口令 / zip / 合集长什么样 | [`07`](./07-分发与打包格式.md) | — |
| 线程、并发票据、缓存、生命周期 | [`01`](./01-架构与运行时.md) | — |
| 存储类 API 各自落在哪（内存 / 数据库 / 文件） | [`01`](./01-架构与运行时.md) §3.3 | — |
| 什么行为绝对不能改 | [`00`](./00-设计理念与总纲.md) §7（`INV-01`…`INV-17`） | `data/invariants.json` |
| 哪些地方容易凭直觉做错 | [`08`](./08-复刻实施指南.md) §4（陷阱）、§11（常见误判清单） | — |
| 做到什么程度算达标 | [`00`](./00-设计理念与总纲.md) §5（`CL0`–`CL5`）、[`10`](./10-可复刻性自检.md) §6–§7 | — |
| 真实规则里某个 API 是怎么被用的 | `python -I tools/corpus_api_usage.py <语料目录> "<API 名>"` | — |

---

## ID 与术语

全仓库用一套稳定的 ID。文档之间引用时一律用 ID，不用「上面那节」「之前说的」。

| 对象 | ID 形态 | 例子 | 定义处 |
|---|---|---|---|
| 规格文档 | 文件名前两位数字 | `05` | 文件名（`00`–`11`） |
| 章节 | `<文档号> §<节号>` | `05` §3.4 | 各文档的标题编号 |
| 架构层 | `A0`–`A5` | `A3` 执行层 | [`00`](./00-设计理念与总纲.md) §2 |
| 兼容等级 | `CL0`–`CL5` | `CL3` JS 可运行 | [`00`](./00-设计理念与总纲.md) §5 |
| 不变量 | `INV-01`–`INV-17` | `INV-10` | [`00`](./00-设计理念与总纲.md) §7 |
| API | **Java 名** | `fetchCodeByWebView` | [`11`](./11-API语义详解.md)，锚点 `api-<Java 名>` |
| API 分组 | `G01`–`G14` | `G03` 网络请求 | [`05`](./05-JS运行时与API规范.md) §7 |
| 拼装入口 | `ASM-<名>` | `ASM-HOME` | [`05`](./05-JS运行时与API规范.md) §3 |
| col_type 类别 | `C1`–`C7` | `C4` 图标类 | [`04`](./04-渲染协议.md) §2 |
| col_type | code | `movie_3` | 同上 |
| 里程碑（语言无关） | `M0`–`M8` | `M4` JS 运行时 | [`08`](./08-复刻实施指南.md) §2 |
| 注入变量 | 变量名 | `MY_URL` | [`05`](./05-JS运行时与API规范.md) §4 |
| 隐形注入键 | `@Parameter` 的 value | `ruleKey` | [`05`](./05-JS运行时与API规范.md) §5 |
| 内置脚本的成员 / 导出 | 名字 | `$.lazyRule`（`$` 工具）、`storage0`（`plugin.js`） | [`05`](./05-JS运行时与API规范.md) §10、§11 |

**逐条锚点**（跨仓库链接直接指到某一条；`tools/check_spec.py` 核对每个 ID 都有锚点）：

| 对象 | 锚点 | 所在文档 |
|---|---|---|
| API | `api-<Java 名>` | [`11`](./11-API语义详解.md) |
| API 分组 | `g01` … `g14` | [`11`](./11-API语义详解.md) |
| 不变量 | `inv-01` … `inv-17` | [`00`](./00-设计理念与总纲.md) §7 |
| col_type 类别 / col_type | `c1` … `c7` / `col-<code>` | [`04`](./04-渲染协议.md) §2 |
| 拼装入口 | `asm-<入口 id 去掉 ASM- 前缀，小写>`（如 `asm-home`） | [`05`](./05-JS运行时与API规范.md) §3 |
| 注入变量 / 作用域对象 | `var-<变量名>`（保留大小写）/ `obj-<对象名>` | [`05`](./05-JS运行时与API规范.md) §4 |
| 隐形注入键 | `key-<键名 小写>` | [`05`](./05-JS运行时与API规范.md) §5 |
| `$` 工具的成员 | `js-<成员名 小写>` | [`05`](./05-JS运行时与API规范.md) §10 |
| `plugin.js` 的导出 | `plugin-<导出名 小写>` | [`05`](./05-JS运行时与API规范.md) §11 |
| `hiker://` 取数 | `hiker-<名>`（如 `hiker-home`） | [`03`](./03-URL协议与路由规范.md) §2.1 |

> 这些锚点是**稳定 ID**：移植项目用 `…/blob/main/docs/<文件>#<锚点>` 做跨仓库链接。不要改 Java 名、`INV-*`、`ASM-*`、col_type 的 code、内置脚本的成员名；
> 确要改时在提交信息里写明「锚点变更」。约定见 [`CONTRIBUTING.md`](../CONTRIBUTING.md)「锚点是 ID，别的仓库在用」。

**API 一律用 Java 名引用。** 别名（alias）是追加出来的第二个名字（`pdfh` = `parseDomForHtml`），同一个函数可能有两个名字，Java 名是唯一的那个。

### 容易混淆的词（一字多义澄清）

| 词 | 各自的含义 | 位置 |
|---|---|---|
| 票据 | ① **并发票据** `validTicket`：请求时戳，防止翻页后旧响应覆盖新页面 ② **规则身份票据** `MY_TICKET`：UUID，做存储命名空间 | ① [`01`](./01-架构与运行时.md) §2.2 ② [`05`](./05-JS运行时与API规范.md) §6.3 |
| 「…解析失败」 | ① `JSEngine.setError`：`<规则标题>解析失败！` ② `HomeParser` 的 catch：`解析失败: <异常>` ③ `JsEngineBridge`：`JS解析失败: <msg>` | [`00`](./00-设计理念与总纲.md) §1 理念七、[`11`](./11-API语义详解.md#api-setError) |
| 两套解析器 | 规则要么走**选择器**，要么走 **`js:`** | [`06`](./06-解析器规范.md) 开头 |
| 两套选择器实现 | `CommonParser`（`pdfh` 系）与 `HtmlParser`（`_pdfh` 系），语法不同 | [`06`](./06-解析器规范.md) §9 |
| `custom` | 第 58 个 col_type 静态常量；不在枚举 `values()` 里，按 `movie_3` 处理 | [`04`](./04-渲染协议.md) §2 |
| 13 步 | URL 分发的步骤 1–13；步骤 0 是前置判空 | [`03`](./03-URL协议与路由规范.md) §5 |
| `M0`–`M8` | 本仓库**语言无关**的里程碑。别的仓库（例如某个移植项目）里的 `M0`–`M6` 是它自己的排期，编号互不对应 | [`08`](./08-复刻实施指南.md) §2 |
| `require` / `requirejs` | 两条模块加载链路，不是一回事 | [`05`](./05-JS运行时与API规范.md) §9 |

---

## 文档地图

```
docs/                                   ← 你在这里（核心规格）
├── README.md                           本文：导航、ID、术语、数字
├── 00-设计理念与总纲.md                 七条理念 · 架构分层 A0–A5 · 时序 · 兼容等级 CL0–CL5 · 17 条不变量
├── 01-架构与运行时.md                   组件职责 · 线程模型 · 并发票据 · 存储后端 · 缓存 · 生命周期
├── 02-数据契约.md                       Rule(42) / PageRule(7) / Item(7) / Extra(11) / 数据库 / 文件系统
├── 03-URL协议与路由规范.md              scheme 全集 · 修饰符 · 13 步分发 · 25 tag 白名单
├── 04-渲染协议.md                       57 col_type 精确跨度 · 60 栅格 · 相邻聚合 · 跨平台映射
├── 05-JS运行时与API规范.md              脚本拼装协议 · 注入变量 · 隐形参数 · 159 API 全表 · $ / plugin.js
├── 06-解析器规范.md                     选择器形式文法 · 求值伪代码 · fypage 算式 · 两套选择器实现
├── 07-分发与打包格式.md                 口令 v1/v2 · rule:// · .hiker · zip 包 · 订阅 · 合集
├── 08-复刻实施指南.md                   选型矩阵 · M0–M8 里程碑 · 陷阱 · 常见误判清单
├── 09-扩展运行时.md                     Java 小程序(未启用) · HTML UI · Web 编辑 API
├── 10-可复刻性自检.md                   完备性检验 · 机器校验 · 成熟度模型 · 审查清单
├── 11-API语义详解.md                    159 个 API 逐条语义（生成物，勿手改）
└── 12-宿主子系统官方核对.md            HTTP 基线 · DoH · 局域网服务 · 广告拦截 · X5 初始化 · 官方规则编辑页字段（读自官方 dex 指令与布局）

prototypes/
├── README.md                           15 张原型图（Mermaid + ASCII）
├── wireframe.html                      可交互渲染协议原型
└── shots/                              原型截图

tools/                                  ← 全部是纯 Python，无第三方依赖
├── check_invariants.py                 规则结构性校验器（23 类检查，可入 CI）
├── parse_jsengine.py                   从反编译 JSEngine.java 提取 API 注册表
├── gen_api_doc.py                      API 数据 → 文档表格（05 §7 / 附录、11 全文、api-tables.md）
├── gen_spec_data.py                    其它数据 → 文档表格（00 §7、04 §2、05 §3–§5）
├── check_spec.py                       本仓库一致性校验（数据 ↔ 生成物 ↔ 链接 ↔ 章节引用）
├── corpus_api_usage.py                 查真实规则包里 API / Java 互操作的实际用法
├── check_teaching.py                   教科书小程序的离线自检（不联网、不需要原始包）
└── sample-valid.json / sample-invalid.json   正反例

data/                                   ← 机读数据（文档表格的来源）
├── api-registry.json                   159 条 API 的签名与参数注解（机器提取）
├── api-semantics.json                  159 条 API 的分组、语义、返回、坑、选项键（人工整理）
├── modified-only-apis.json            改造包专有的 10 个 API（注册表条目 + 语义，仅参考）
├── api-tables.md                       API 表格视图（生成物）
├── invariants.json                     17 条不变量
├── injected-globals.json               27 个注入变量 + 7 类隐形注入键
├── script-assembly.json                各入口的前导代码拼接顺序
└── col-types.json                      57 个 col_type（+ custom）
```

---

## 三个最有价值的发现

### 1. `col_type` 不是组件名，是「栅格跨度三元组」

57 个 col_type 全部是 `(itemType, leftRight, spanCount, landSpanCount)` 的实例化，栅格总宽固定 **60**。

`movie_3` = 竖屏 20（3 列）/ 横屏 10（6 列）——**不是两个组件，是同一个组件的两套跨度**。

这解释了为什么复刻时「按列数硬编码」会失败。

### 2. JS 能力是「注入」而非「绑定」，且 alias 是追加

159 个 API 是在进入 JS 上下文前，**把 Java 方法反射包装成 JS 函数拼成字符串 `eval` 进去**。

其中 7 类参数是**隐形注入**的（`ruleTitleKey`→`MY_TICKET`、`ruleKey`→`MY_RULE` 等），JS 调用者看不到、也传不了。

`alias` 是在 Java 名之外**追加**一个名字：`pdfh` 与 `parseDomForHtml` 同时存在，只保留别名会让存量规则报「未定义」。

### 3. 错误是「Item 级的」

单字段解析失败 → 空串；单条构造失败 → 跳过；违禁词 → 丢弃。
只有 JS 编译失败 / 网络失败才是整页文案。

这是海阔能容纳大量低质量第三方规则的根本原因——**一条坏规则不会毁掉整页**。

---

## 关键数字

| 指标 | 值 | 机读来源 |
|---|---|---|
| Rule 字段 | 42（41 实例字段 + pageList 计算属性；**实际导出 33 个**） | [`02`](./02-数据契约.md) §1.1 |
| PageRule / Item 字段 | 7 / 7 | [`02`](./02-数据契约.md) |
| Extra 子类 | 11 | [`02`](./02-数据契约.md) §4 |
| col_type | 57 个常量（另有静态 `custom`）；`getColTypes()` 导出 55 个 | `data/col-types.json` |
| JS API | **159** 个方法（官方 APK）→ **175** 个 JS 可见名（159 个 Java 名 + 16 个净新增 alias），分 14 组 | `data/api-registry.json`、`data/api-semantics.json` |
| 注入全局变量 | 27 个名字（另有场景对象 `_globalMap` / `rc4` / `_base64` / `javaContext` / `javaLoader`；`h5` 仅改造包有） | `data/injected-globals.json` |
| 隐形注入键 | 7 类，共 68 处 | `data/api-registry.json` |
| `$` 工具 | 8 个静态方法 + 10 个实例方法 | [`05`](./05-JS运行时与API规范.md) §10 |
| `plugin.js` | 28 个导出（官方原件） | [`05`](./05-JS运行时与API规范.md) §11 |
| 官方 APK（复刻目标） | 159 个方法 / 17 条 alias / 175 个可见名；注册表与它逐条一致 | [`05`](./05-JS运行时与API规范.md) §0.4、`data/official-apk.json` |
| 改造包 APK（仅参考） | 169 个方法 / 185 个可见名 = 官方 159 + 改造包专有 10（不在复刻范围） | [`05`](./05-JS运行时与API规范.md) §0.5、`data/modified-only-apis.json` |
| URL scheme | 30+ | [`03`](./03-URL协议与路由规范.md) §2 |
| `#tag#` 白名单 | 25（24 字符串 + 1 正则） | [`03`](./03-URL协议与路由规范.md) §3 |
| 路由分发步骤 | 13（编号 1–13；0 是前置判空） | [`03`](./03-URL协议与路由规范.md) §5 |
| 架构层 | A0–A5（6 层） | [`00`](./00-设计理念与总纲.md) §2 |
| 兼容等级 | CL0–CL5 | [`00`](./00-设计理念与总纲.md) §5 |
| 不变量 | 17（`INV-01`–`INV-17`） | `data/invariants.json` |

> 这些数字由 `tools/check_spec.py` 对照数据文件核对；改数据后记得重新生成文档。

---

## 兼容等级（验收标尺）

全仓库只有这一套定义（`CL` = Compatibility Level）。数字越大要求越高，高等级默认包含低等级的能力。

| 等级 | 名称 | 门槛 |
|---|---|---|
| **CL0** | 数据可读 | 200 条规则通过 `check_invariants.py` 不崩溃 |
| **CL1** | 列表可渲染 | 最小集 col_type（[`04`](./04-渲染协议.md) §7）的 golden test 通过 |
| **CL2** | 选择器可解析 | 60 条选择器规则 ≥ 57 条出列表 |
| **CL3** | JS 可运行 | 60 条 JS 规则 ≥ 48 条出列表 |
| **CL4** | 全链路 | 20 条代表性规则完整流程通过 |
| **CL5** | 生态互通 | 与官方 App 双向导入成功 |

需要的能力与判定口径见 [`00`](./00-设计理念与总纲.md) §5；工作量估算与选型矩阵见 [`08`](./08-复刻实施指南.md)。

---

## 能力边界（诚实声明）

| 能力 | 可移植性 | 说明 |
|---|---|---|
| 核心（Rule + JS + 列表） | ✅ 完全可移植 | 6 种平台映射方案已给出 |
| 选择器解析 | ✅ 完全可移植 | 两套实现都有求值规则 |
| URL 协议 | ✅ 完全可移植 | 13 步顺序 + 全部 scheme |
| 打包 / 订阅 | ✅ 完全可移植 | 格式与清洗规则明确 |
| 159 个 JS API | ✅ 可移植 | 平台专有的几个（Intent / apk 挂载 / 反射加载）在具备能力的平台上按源码实现，其余平台走原版的失败路径 |
| HTML UI | ✅ 可移植 | 虚拟源 + CSP + postMessage |
| Web 编辑 API | ✅ 可移植 | HTTP 契约完整 |
| **Java 小程序**（运行时编译 Java 源码） | ❌ **不可移植** | Android 无 `javax.tools.JavaCompiler`；且自身 3 条约束互相矛盾构成死锁，原包中无任何调用点 |
| **规则直接操作海阔 App 的界面** | ❌ **任何宿主都不可能** | 规则用 Rhino 的 `JavaAdapter` 继承 Java 类，或引用海阔自己的类（`com.example.hikerview.*`、`R.id.*`）造原生 UI。这依赖的是海阔这个 App 本身，不是 API。用户提供的 12 条真实规则里有 2 条属于这一类 |

最后一行是**可移植边界**，不是文档或实现的缺口：别的宿主遇到这类规则，应当给出明确的错误，而不是静默失败。

另有几项原实现本身不确定的内容（如 `interceptor` 语义无使用点、Android 布局 XML 未导出），已在 [`10`](./10-可复刻性自检.md) §5 显式列出，合计影响 < 5% 真实规则。**核心机制没有不确定性。**

---

## 机读数据与维护流程

文档里所有**成体系的表格**都不是手写的，而是从 `data/` 生成。标记块之间（`<!-- BEGIN GENERATED:… -->` … `<!-- END GENERATED:… -->`）的内容不要手改。

| 数据文件 | 生成到 | 由谁生成 |
|---|---|---|
| `api-registry.json` + `api-semantics.json` | [`05`](./05-JS运行时与API规范.md) §7 与附录 A、B；[`11`](./11-API语义详解.md) 全文；`api-tables.md` | `tools/gen_api_doc.py` |
| `invariants.json` | [`00`](./00-设计理念与总纲.md) §7 | `tools/gen_spec_data.py` |
| `col-types.json` | [`04`](./04-渲染协议.md) §2 | `tools/gen_spec_data.py` |
| `script-assembly.json` | [`05`](./05-JS运行时与API规范.md) §3 | `tools/gen_spec_data.py` |
| `injected-globals.json` | [`05`](./05-JS运行时与API规范.md) §4、§5 | `tools/gen_spec_data.py` |
| `builtin-scripts.json` | [`05`](./05-JS运行时与API规范.md) §10、§11 的成员 / 导出表（以官方原件为准） | `tools/gen_spec_data.py` |
| `official-apk.json` | （从官方 APK 的 dex 解析出来，不生成）[`05`](./05-JS运行时与API规范.md) §0.4 | `check_spec.py` 拿它与注册表对账 |
| `modified-only-apis.json` | （手写维护，不生成）从主数据移出的 10 个改造包专有 API，只是参考 | `check_spec.py` 核对它与注册表、改造包 APK 的对账 |
| `modified-apk.json` | （从改造包 APK 的 dex 与 assets 解析出来，不生成）[`05`](./05-JS运行时与API规范.md) §0.5 | `check_spec.py` 拿它与注册表对账（应完全一致） |
| `apk-assets.json` | （官方 APK 的 `assets/` 清单，不生成） | `check_spec.py` 拿它核对内置脚本指纹 |
| `records.json` | （手写维护，不生成）[`03`](./03-URL协议与路由规范.md) §2.1 的 `hiker://bookmark` 等四行 | — |
| `cloud-paste-probe.json` | （手写维护，不生成）[`07`](./07-分发与打包格式.md) §5.5.7 的九家上传端点实测 | — |

**要修正一条 API 语义 / 一个分组 / 一条不变量**：

```bash
# 1. 改 data/ 里对应的 JSON（不要改 docs/ 里的生成块）
# 2. 重新生成
python -I tools/gen_api_doc.py
python -I tools/gen_spec_data.py
# 3. 校验：数据完整性、生成物是否最新、链接、章节引用、索引是否收录新文件
python -I tools/check_spec.py
```

**`api-registry.json` 是从反编译源码机器提取的**（源码不随仓库分发，见 [`NOTICE.md`](../NOTICE.md)）；需要重跑时：

```bash
python -I tools/parse_jsengine.py /path/to/JSEngine.java -o data/api-registry.json
python -I tools/gen_api_doc.py
```

改了 `api-registry.json` 之后，`check_spec.py` 会要求 `api-semantics.json` 同步（每条的行号、别名、返回类型都要对得上）。

`builtin-scripts.json` 里的指纹（字节数、sha256）对应的是**官方 APK** `assets/` 里的原件（APK 不随仓库分发）。
本机从 APK 解出 `assets/` 后，用 `python -I tools/check_spec.py --assets <那个 assets 目录>` 按字节重算核对（只读，不执行）。

---

## 使用建议

1. **先读 [`00`](./00-设计理念与总纲.md)**，理解七条理念与 17 条不变量——它们决定了「能跑」与「兼容」的分界。
2. **按 [`08`](./08-复刻实施指南.md) 的 M0–M8 推进**，每个里程碑都有明确交付与验收标准。
3. **拿不准某个 API 的行为时查 [`11`](./11-API语义详解.md)**，不要凭函数名猜——[`08`](./08-复刻实施指南.md) §11 列出了 49 个真实踩过的误判。
4. **用 `tools/check_invariants.py` 守住规则结构的底线**，任何规则在进入解析器前先过一遍。
5. **用 [`prototypes/wireframe.html`](../prototypes/wireframe.html) 对齐 UI**，它是按 [`04`](./04-渲染协议.md) 实现的参考渲染器。
6. **不要试图「优化」主干**：`js:` 分流、`@rule` 顺序、`col_type` 兜底、`pages` 字符串——这些都是硬约束。

---

## 与原始调研材料的关系

本目录是对 `海阔/` 下四个压缩包的**深化与重写**：

| 原始材料 | 本目录的增量 |
|---|---|
| `research/`（5 篇调研） | 补齐了 159 API 的签名**与逐条语义**、57 col_type 精确跨度、解析器形式文法、跨平台映射 |
| 反编译 Java 源码（3885 个） | 逐类核实并给出行号引用；修正了原文若干错误（如 `col_type` 兜底 `text_1` → 实为 `movie_3`；`putMyVar` 持久化 → 实为内存变量） |
| Java 小程序模块 | 确认其为**未启用能力**（无调用点），并解释为何不可移植 |
| `extensions/htmlui-src/`（HTML UI 0.2） | 提炼安全模型与跨平台等价方案 |
| `teaching/云剪贴板样例/` | 一条真实云剪贴板口令（`云6oooole/…`）的完整解码：地址伪装 → 信封 → 口令三段 → `home_rule_v2` base64 → 规则 JSON；`parsePaste` 的端到端回归 |
| `teaching/道德经离线版/` | 把「道德经」改造成断网可跑的回归样本：壳 + 模块系统 + 输出劫持 + 双层存储 + 聚合搜索；改动用生成器产出、可 diff，四条内置示例规则覆盖从 `setResult` 到 `@rule` 劫持。版权属本项目发起者，故与第三方规则不同，可以入库 |
