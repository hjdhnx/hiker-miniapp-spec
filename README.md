# hiker-miniapp-spec

> **海阔视界「小程序」机制的逆向工程规格书** —— 从 APK 源码还原出的完整设计契约，目标是让任意开发者用任意语言、在任意平台上复刻这套机制，不再局限于 Android 生态。

<p align="left">
  <img alt="docs" src="https://img.shields.io/badge/docs-12%20specs%20%2B%206%20data%20files-blue">
  <img alt="js api" src="https://img.shields.io/badge/JS%20API-159%20methods%20%C2%B7%20175%20names-brightgreen">
  <img alt="col_type" src="https://img.shields.io/badge/col__type-57-orange">
  <img alt="invariants" src="https://img.shields.io/badge/invariants-17-red">
  <img alt="status" src="https://img.shields.io/badge/status-source--verified-success">
</p>

---

## 这是什么

海阔视界（Hiker）的「小程序」不是微信那套 WXML 运行时。它是：

> **一条 JSON 规则（Rule） + 一个受控 JS 运行时 + 一套 60 栅格列表渲染协议。**

```
URL 模板 ──请求──▶ HTML/JSON ──解析(选择器 or JS)──▶ Item[] ──按 col_type 渲染──▶ 原生列表
                                                       │
                                         点击 Item.url ─┴──▶ 13 步 URL 分发（页面/媒体/能力/协议）
```

所有复杂度（分类、搜索、二级、子页面、播放、阅读、下载、打包、订阅）都是这条管道的**参数化扩展**，没有第二个执行模型。

本仓库把这条管道的**每一个分支点**都写成了可执行的规格：字段类型、分发顺序、栅格参数、API 签名与语义、错误语义。
规格既是给人读的文档（`docs/`），也是给机器读的数据（`data/`）——文档里的成体系表格全部由数据生成，并有校验器保证两边一致。

---

## 为什么值得看

如果只看官方文档，你会得到「怎么写规则」。如果只读反编译源码，你会得到 3885 个 `.java` 却不知道从哪看起。

本仓库提供的是**中间那层**：把 3885 个类收敛成 13 篇规格 + 12 份机读数据 + 2 套可执行校验器。

三个最有价值的发现：

### 1. `col_type` 不是组件名，是「栅格跨度三元组」

57 个枚举值全是 `(itemType, leftRight, spanCount, landSpanCount)` 的实例化，栅格总宽固定 **60**。

`movie_3` = 竖屏 20（3 列）/ 横屏 10（6 列）——**不是两个组件，是同一组件的两套跨度**。这就是「按列数硬编码」必然错位的原因。

### 2. JS 能力是「注入」而非「绑定」，且 `alias` 是追加

159 个 API 在进入 JS 上下文前被反射包装成函数拼进前导串 `eval`。7 类参数（`ruleTitleKey`→`MY_TICKET` 等）**隐形注入**，JS 调用者看不到也传不了。

更关键：`pdfh` 与 `parseDomForHtml` **同时存在**。只保留别名会让大量存量规则报「未定义」。

### 3. 错误是「Item 级」的

单字段解析失败 → 空串；单条构造失败 → 跳过；违禁词 → 丢弃。只有 JS 编译失败 / 网络失败才是整页文案。

这是海阔能容纳大量低质量第三方规则的根本原因——**一条坏规则不会毁掉整页**。

---

## 怎么查

完整的导航在 [`docs/README.md`](docs/README.md)。最常用的三条：

| 我要… | 去哪 |
|---|---|
| 查某个 API 做什么 | [`docs/11-API语义详解.md`](docs/11-API语义详解.md)（按 Java 名找，锚点 `api-<Java 名>`）或 `data/api-semantics.json` |
| API 背后的宿主行为（`fetch` 的客户端、DoH、局域网服务、广告拦截），或官方包与改造包的逐方法对照 | [`docs/12-宿主子系统官方核对.md`](docs/12-宿主子系统官方核对.md)，或 `data/modified-apk.json` 的 `strictDiff` |
| 查规则字段 / col_type / URL 协议 / 选择器语法 | [`docs/README.md`](docs/README.md) 的「怎么查」表 |
| 知道哪些地方容易做错 | [`docs/08-复刻实施指南.md`](docs/08-复刻实施指南.md) §11「常见误判清单」（49 条） |

文档之间用一套稳定的 ID 互相引用：架构层 `A0–A5`、兼容等级 `CL0–CL5`、不变量 `INV-01…17`、API 分组 `G01–G14`、API 用 Java 名。定义见 [`docs/README.md`](docs/README.md)「ID 与术语」。

---

## 项目结构

```
.
├── README.md                  ← 你在这里
├── LICENSE                    ← 文档许可（CC BY-NC 4.0）
├── NOTICE.md                  ← 法律边界与第三方素材声明（必读）
├── CONTRIBUTING.md
├── .gitignore
│
├── docs/                      ← 核心规格（13 篇 + 索引）
│   ├── README.md              导航入口：怎么查 · ID 与术语 · 关键数字 · 机读数据
│   ├── 00-设计理念与总纲.md    七条理念 · 架构分层 A0–A5 · 兼容等级 CL0–CL5 · 17 条不变量
│   ├── 01-架构与运行时.md      组件职责 · 线程模型 · 并发票据 · 存储后端 · 缓存
│   ├── 02-数据契约.md          Rule(42) / PageRule(7) / Item(7) / Extra(11)
│   ├── 03-URL协议与路由规范.md  30+ scheme · 13 步分发 · 25 tag 白名单
│   ├── 04-渲染协议.md          57 col_type 精确参数 · 60 栅格 · 跨平台映射
│   ├── 05-JS运行时与API规范.md  脚本拼装协议 · 注入变量 · 159 API 全表 · $ / plugin.js
│   ├── 06-解析器规范.md        选择器形式文法 · 求值伪代码 · 两套选择器实现
│   ├── 07-分发与打包格式.md    口令 v1/v2 · .hiker · zip 包 · 订阅 · 合集
│   ├── 08-复刻实施指南.md      技术选型矩阵 · M0-M8 里程碑 · 陷阱 · 常见误判清单
│   ├── 09-扩展运行时.md        Java 小程序（未启用）· HTML UI · Safe API
│   ├── 10-可复刻性自检.md      完备性检验 · 成熟度模型 · 审查清单
│   ├── 11-API语义详解.md       159 个 API 逐条语义（生成物）
│   └── 12-宿主子系统官方核对.md  宿主子系统（HTTP 基线 / DoH / 局域网服务 / 广告拦截）读自官方 dex 指令
│
├── prototypes/                ← 原型图与可交互演示
│   ├── README.md              15 张 Mermaid / ASCII 图
│   ├── wireframe.html         60 栅格渲染协议的可交互实现
│   └── shots/                 Playwright 实拍截图
│
├── data/                      ← 机读数据（文档表格的来源）
│   ├── api-registry.json      159 条 API 的签名与参数注解（从源码机器提取）
│   ├── api-semantics.json     159 条 API 的分组、语义、返回、坑、选项键
│   ├── api-tables.md          API 表格视图（生成物）
│   ├── invariants.json        17 条不变量
│   ├── injected-globals.json  27 个注入变量 + 7 类隐形注入键
│   ├── script-assembly.json   各入口的前导代码拼接顺序
│   └── col-types.json         57 个 col_type（+ custom）
│
├── tools/                     ← 纯 Python 工具，无第三方依赖
│   ├── check_invariants.py    规则结构性校验器（23 类检查，可入 CI）
│   ├── parse_jsengine.py      从反编译 JSEngine.java 提取 API 注册表
│   ├── gen_api_doc.py         API 数据 → 文档表格
│   ├── gen_spec_data.py       其它数据 → 文档表格
│   ├── check_spec.py          本仓库一致性校验（数据 ↔ 生成物 ↔ 链接 ↔ 章节引用）
│   ├── corpus_api_usage.py    查真实规则包里 API / Java 互操作的实际用法
│   ├── check_teaching.py      教科书小程序的离线自检（不联网、不需要原始包）
│   └── sample-*.json          正反例
│
├── research/                  ← 原始调研记录（保留过程）
│   ├── apk-schema.md          APK 侧逆向细节
│   ├── web-research.md        官方/社区文档研究
│   ├── live-test.md           redroid 真机实测记录
│   ├── 道德经与轻合集-订阅型小程序解剖.md  订阅型小程序的机制、依赖缺口与离线化清单
│   └── 海阔视界小程序开发流程.md
│
├── extensions/                ← 扩展运行时参考实现
│   └── htmlui-src/            DEX 补丁：整页 HTML UI 运行时
│
└── teaching/                  ← 教科书（离线可跑，第三方实现的回归样本）
    ├── 道德经离线版/           壳 + 模块系统 + 输出劫持（6 份订阅 179 条规则）
    ├── 模板小程序/             五个模板/基础小程序各自的离线包
    └── 云剪贴板样例/           一条真实口令的完整解码（parsePaste 的端到端回归）
```

---

## 快速开始

### 只读文档

从 [`docs/README.md`](docs/README.md)（导航）或 [`docs/00-设计理念与总纲.md`](docs/00-设计理念与总纲.md)（一页纸结论与 17 条不变量）开始。

### 校验你的规则

```bash
# 单条
python -I tools/check_invariants.py rule.json

# 整个目录
python -I tools/check_invariants.py ./my-rules/

# 官方小程序包
python -I tools/check_invariants.py demo.hk小程序.zip
```

退出码 `0` 全通过 / `1` 有 FAIL。可直接接入 CI。

### 看渲染协议跑起来

```bash
python -m http.server 8099 --directory prototypes
# 打开 http://127.0.0.1:8099/wireframe.html
```

可以切换四种典型页面（首页列表 / 二级选集 / 工具面板 / 阅读正文），并观察：
- 60 栅格如何决定列数
- 横屏 `landSpanCount` 如何把 `movie_3` 从 3 列变 6 列
- 连续 `scroll_button` 如何聚合为一行

### 改数据、重新生成文档

```bash
python -I tools/gen_api_doc.py      # API 数据 → 05 / 11 / api-tables.md
python -I tools/gen_spec_data.py    # 不变量 / col_type / 拼装协议 / 注入变量 → 00 / 04 / 05
python -I tools/check_spec.py       # 一致性校验，必须零问题
```

`data/api-registry.json` 是从反编译源码机器提取的，源码**不随仓库分发**（见 [`NOTICE.md`](NOTICE.md)）；需要重跑时：

```bash
python -I tools/parse_jsengine.py /path/to/JSEngine.java -o data/api-registry.json
python -I tools/gen_api_doc.py
```

---

## 关键数字

| 指标 | 值 |
|---|---|
| Rule 字段 | 42（41 实例字段 + pageList 计算属性；**实际导出 33 个**） |
| PageRule / Item 字段 | 7 / 7 |
| Extra 子类 | 11 |
| col_type | 57（+ 静态 `custom`；`getColTypes()` 导出 55） |
| JS API | **159** 个方法（官方 APK）→ **175** 个 JS 可见名（159 个 Java 名 + 16 个净新增 alias），分 14 组 |
| 注入全局变量 | 27（另有场景对象 `_globalMap` / `rc4` / `_base64` / `javaContext` / `javaLoader`；`h5` 仅改造包有） |
| 隐形注入键 | 7 类，共 68 处 |
| `$` 工具 / `plugin.js` | 8 + 10 个方法 / 28 个导出（官方原件） |
| 官方 APK（复刻目标） | 159 个 `@JSAnnotation` 方法 / 17 条 alias / 175 个可见名；注册表与它逐条一致（见 [`docs/05`](docs/05-JS运行时与API规范.md) §0.4） |
| 改造包 APK（仅参考） | 169 个方法 / 185 个可见名 = 官方 159 + 改造包专有 10（不在复刻范围，见 [`docs/05`](docs/05-JS运行时与API规范.md) §0.5） |
| URL scheme | 30+ |
| `#tag#` 白名单 | 25 |
| 路由分发步骤 | 13 |
| 不变量 | 17 |
| 架构层 / 兼容等级 | A0–A5 / CL0–CL5 |

---

## 兼容性等级

复刻实现的验收标尺（定义只有这一套，详见 [`docs/00-设计理念与总纲.md`](docs/00-设计理念与总纲.md) §5）：

| 等级 | 名称 | 门槛 |
|---|---|---|
| **CL0** | 数据可读 | 200 条规则通过 `check_invariants.py` 不崩溃 |
| **CL1** | 列表可渲染 | 最小集 col_type golden test 通过 |
| **CL2** | 选择器可解析 | 60 条选择器规则 ≥ 57 条出列表 |
| **CL3** | JS 可运行 | 60 条 JS 规则 ≥ 48 条出列表 |
| **CL4** | 全链路 | 20 条代表性规则完整流程通过 |
| **CL5** | 生态互通 | 与官方 App 双向导入成功 |

工作量估算与选型矩阵见 [`docs/08-复刻实施指南.md`](docs/08-复刻实施指南.md)。

---

## 能力边界（诚实声明）

| 能力 | 可移植性 | 说明 |
|---|---|---|
| 核心（Rule + JS + 列表） | ✅ 完全可移植 | 6 种平台映射方案已给出 |
| 选择器解析 | ✅ 完全可移植 | 两套实现都有求值规则 |
| URL 协议 | ✅ 完全可移植 | 13 步顺序 + 全部 scheme |
| 打包 / 订阅 | ✅ 完全可移植 | 格式与清洗规则明确 |
| 159 个 JS API | ✅ 可移植 | 平台专有的几个在具备能力的平台上按源码实现，其余平台走原版的失败路径 |
| HTML UI / Web 编辑 API | ✅ 可移植 | 契约完整 |
| **Java 小程序**（运行时编译 Java 源码） | ❌ **不可移植** | Android 无 `javax.tools.JavaCompiler`；且自身 3 条约束互相矛盾构成死锁，原包中无任何调用点 |
| **规则直接操作海阔 App 的界面** | ❌ **任何宿主都不可能** | 规则用 `JavaAdapter` 继承 Java 类、或引用海阔自己的类（`com.example.hikerview.*`）造原生 UI。这依赖海阔这个 App 本身，不是 API。用户提供的 12 条真实规则里有 2 条属于这一类；别的宿主应给出明确错误 |

最后一行是**可移植边界**，不是文档或实现的缺口。另有几项原实现本身不确定的内容，已在 [`docs/10-可复刻性自检.md`](docs/10-可复刻性自检.md) §5 显式列出，合计影响 < 5% 真实规则。**核心机制没有不确定性。**

---

## 文档可信度

每条结论都标注了来源。区分三种标记：

| 标记 | 含义 |
|---|---|
| 无标记 | 源码直证（含类名 + 行号） |
| **推断** | 依据间接证据，已明确标注 |
| **待验证** | 无法从静态代码确认，需真机复现 |

159 个 API 的语义逐条对照过反编译源码（`data/api-semantics.json` 每条都带 `JSEngine.java` 的行号；源码读的是改造包那份，其中 `fetchCodeByWebView` 等被改造包改过的方法已标注待核对），核对过程中订正的 32 处「凭名字猜会写错」的地方列在 [`docs/08-复刻实施指南.md`](docs/08-复刻实施指南.md) §11。

原始调研留有过程记录在 [`research/`](research/)，与本仓库的规格层互为交叉验证。

---

## 相关项目

- 官方在线文档：<https://docs.189.tyrantg.com>
- 官方示例规则仓库：<https://github.com/qiusunshine/hiker-rules>
- 社区规则集合：<https://github.com/TyrantG/hikerViewRules>

> 本仓库是独立的逆向工程研究，与上述项目无隶属关系。

---

## CI 说明

`.github/workflows/validate.yml` 定义 5 个检查：不变量自检、数据表一致性、**规格一致性**（`check_spec.py`）、相对链接有效性、禁止提交专有物。

**触发条件：仅打 tag（`v*` / `release-*`）或手动触发**，日常 push 不会运行。

日常开发请按 [`CONTRIBUTING.md`](CONTRIBUTING.md) 的「本地复现 CI」章节手动校验——
本项目所有校验都是纯 Python 脚本，无需任何 CI 额度。

发布时：

```bash
git tag v1.0.0
git push origin v1.0.0     # 此时才会触发 CI
```

---

## License

文档与工具以 [CC BY-NC 4.0](LICENSE) 发布。

**重要**：本仓库**不含**任何海阔视界 APK 的反编译产物、原始二进制或第三方规则内容。
使用前请阅读 [`NOTICE.md`](NOTICE.md)。
