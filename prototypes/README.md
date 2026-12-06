# 原型图集（架构 / 时序 / 状态 / 数据流）

> 全部使用 Mermaid 与 ASCII，可直接在 GitHub、VS Code、Typora、Obsidian 渲染。
> 配套可交互 HTML 原型见 `wireframe.html`。

---

## 图 1 · 系统架构（分层 + 组件）

```mermaid
flowchart TB
    subgraph A5["A5 分发层"]
        CMD["口令 / rule://"]
        ZIP[".hk小程序.zip / .hk合集.zip"]
        SUB["订阅 (home_sub)"]
        CLOUD["publishRule：执行用户配置的发布 JS"]
    end

    subgraph A4["A4 表现层"]
        ADAPTER["ArticleListAdapter<br/>57 col_type"]
        HEADER["Header 分类 tab"]
        FOOTER["Footer 加载更多"]
        X5["X5 / Video 内嵌"]
        HTMLUI["HTML UI (可选)"]
    end

    subgraph A3["A3 执行层"]
        JS["JSEngine (Rhino)"]
        API["169 API"]
        INJECT["注入变量 + 隐形参数"]
        PLUGIN["$ 工具 + plugin.js"]
        JAVAMP["Java 小程序<br/>(未启用)"]
    end

    subgraph A2["A2 解析层"]
        HP["HomeParser<br/>选择器"]
        SP["SearchParser"]
        CP["CommonParser<br/>文法引擎"]
        PP["PageParser<br/>子页面路由"]
    end

    subgraph A1["A1 传输层"]
        HTP["HttpParser<br/>URL 模板 / ;段"]
        PROXY["proxy 重写"]
        UA["UA 策略"]
        FETCH["HTTP / WebView 取源"]
    end

    subgraph A0["A0 模型层"]
        RULE["Rule (42 字段)"]
        PAGE["PageRule (7 字段)"]
        ITEM["Item (7 字段)"]
        EXTRA["Extra (11 类)"]
        DB[("hiker.db v54")]
        FS["文件系统<br/>rules/ data/ data2/"]
    end

    CMD --> RULE
    ZIP --> RULE
    SUB --> RULE
    RULE --> DB
    RULE --> PP

    PP --> A2
    HP --> CP
    SP --> CP
    HP -->|"js:"| JS
    SP -->|"js:"| JS
    JS --> API
    JS --> INJECT
    JS --> PLUGIN
    JAVAMP -.->|"同样产出 Item"| ITEM

    A2 --> A1
    HTP --> PROXY --> UA --> FETCH
    FETCH -->|"HTML/JSON"| A2

    A2 -->|"Item[]"| ITEM
    ITEM --> ADAPTER
    ADAPTER --> HEADER
    ADAPTER --> FOOTER
    ADAPTER --> X5
    HTMLUI -.->|"覆盖层"| ADAPTER

    ITEM -->|"点击 url"| DISPATCH["URL 分发器<br/>13 步"]
    DISPATCH --> PP
    DISPATCH --> X5
    DISPATCH --> A4
    DISPATCH --> CMD

    style A3 fill:#fff4e6
    style A2 fill:#e8f5e9
    style A1 fill:#e3f2fd
    style A0 fill:#f3e5f5
```

---

## 图 2 · 首页加载时序

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant F as FilmListActivity
    participant M as ArticleListModel
    participant P as preRule
    participant H as HttpParser
    participant Parser as HomeParser
    participant JS as JSEngine
    participant A as Adapter

    U->>F: 点击小程序
    F->>F: 读 Rule, initHeaders
    F->>M: process(page=1, NEW)
    M->>M: validTicket = now()
    M->>M: 后台线程

    alt page==1 且 preRule 非空 且 未 #noPre#
        M->>P: runScript(CALLBACK_KEY + MY_TYPE + MY_RULE + MY_PARAMS + preRule)
        P-->>M: 完成（可写 setItem / 改 MY_RULE）
    end

    M->>M: buildUrl: fypage/fyclass/fy* 替换
    M->>M: proxy 重写
    M->>H: fetch(url 含 ;get;GBK;{headers})
    H-->>M: html

    alt find_rule 以 "js:" 开头
        M->>JS: parseHome(js, col_type, rule, url, {MY_PAGE:1})
        JS->>JS: 拼装前导串
        JS->>JS: 执行用户脚本
        JS->>JS: setResult(arr) → convertToArticleList × N
        JS-->>M: List<ArticleList>
    else 选择器
        M->>Parser: findList(html, rule)
        Parser->>Parser: 切 ; 得 5 段
        Parser->>Parser: 列表段求值 → Elements
        loop 每个 Element
            Parser->>Parser: 标题/图片/描述/链接
            Parser->>Parser: 违禁词过滤
        end
        Parser-->>M: List<ArticleList>
    end

    M->>M: 归一化 col_type（pic=="*" → text_1）
    M->>M: isValid(ticket)?
    M-->>F: bindArrayToView
    F->>A: render(items)
    A->>A: spanSizeLookup + 相邻聚合
    A-->>U: 列表呈现
```

---

## 图 3 · 点击分发状态机（13 步）

```mermaid
stateDiagram-v2
    [*] --> Empty
    Empty --> Debug: hiker://debug
    Empty --> Route: isInternalRoute
    Empty --> Base64: base64://
    Empty --> SubPage: hiker://page/*
    Empty --> FileSelect: fileSelect://
    Empty --> Detail: dealUrlSimply

    Base64 --> SubPage: 解码后从中断点继续
    Base64 --> Route: 解码后从中断点继续
    Base64 --> Detail: 解码后从中断点继续

    Detail --> Import: code:// / rule:// / 海阔视界
    Detail --> Toast: toast://
    Detail --> Browser: web://
    Detail --> Share: share://
    Detail --> RefreshX5: x5WebView://
    Detail --> Input: input://
    Detail --> Confirm: confirm://
    Detail --> Select: select://
    Detail --> Copy: copy://
    Detail --> Editor: editFile://
    Detail --> External: openFile://
    Detail --> Route: 内部路由
    Detail --> Downloader: magnet/thunder/ftp/ed2k
    Detail --> Continue: 含 @rule= 或 @lazyRule=

    Continue --> Download: download://
    Continue --> Lazy: @lazyRule
    Continue --> Rule: @rule
    Continue --> DetailPage: detail_find_rule
    Continue --> Media: dealWithUrl

    Lazy --> Empty: 返回 hiker://empty（不跳转）
    Lazy --> [*]: 返回新 URL（递归分发）

    Media --> Player: VIDEO
    Media --> MusicPlayer: MUSIC
    Media --> Gallery: IMAGE
    Media --> WebView: HTML
    Media --> External: OTHER

    SubPage --> [*]
    Route --> [*]
    Player --> [*]
    WebView --> [*]
```

---

## 图 4 · 子页面路由决策

```mermaid
flowchart TD
    A["hiker://page/&lt;path&gt;?q#tag#"] --> B{"query 含 rule= ?"}
    B -->|是| C["按 title 查 DB"]
    C --> D{"找到?"}
    D -->|否| E["异常：找不到该小程序"]
    D -->|是| F["用该 Rule 的 pageList"]
    B -->|否| F

    F --> G["path = 去 ; 段<br/>去 ? 段<br/>去 hiker://page/ 前缀<br/>clearTag 剥 25 个白名单"]
    G --> H["遍历 pageList<br/>path.equals(p.path)"]
    H --> I{"命中?"}
    I -->|否| J["异常：找不到该页面"]
    I -->|是| K["setParent / setParentRule / setParams"]

    K --> L["压平为临时 Rule"]
    L --> M["find_rule = p.rule<br/>col_type = p.col_type 或父级<br/>preRule/proxy/group/ua/pages 继承父级<br/>url = params.url 或 extra.url"]
    M --> N["FilmListActivity + putTempRule"]
    N --> O["#autoPage# → tempParentData<br/>#noHistory# → memoryPos=false"]
```

---

## 图 5 · 数据流（Rule → Item → 渲染 → 点击）

```mermaid
flowchart LR
    subgraph Input
        R["Rule<br/>title/url/find_rule/pages"]
    end

    subgraph Pipeline
        U["URL 模板<br/>fypage/fyclass"]
        F["HTTP 请求<br/>;get;GBK;headers"]
        RAW["HTML / JSON"]
        SEL["选择器解析"]
        JSR["js: 解析"]
        NORM["归一化<br/>pic 优先级 + 默认 col_type"]
    end

    subgraph IR
        I["Item[]<br/>title url pic desc content col_type extra"]
    end

    subgraph Render
        SPAN["span 查表<br/>60 栅格"]
        AGGR["相邻聚合<br/>button/card/icon"]
        VIEW["视图 Holder"]
    end

    subgraph Click
        D["URL 分发器"]
        NX["子页面 / 二级"]
        MD["播放器 / WebView"]
        ACT["toast/input/select..."]
    end

    R --> U --> F --> RAW
    RAW --> SEL --> NORM
    RAW --> JSR --> NORM
    NORM --> I
    I --> SPAN --> AGGR --> VIEW
    VIEW -->|"点击"| D
    D --> NX
    D --> MD
    D --> ACT
    NX -->|"新 Rule"| R
```

---

## 图 6 · JS 脚本拼装执行

```mermaid
flowchart TB
    A["调用入口<br/>parseHome / parseSearch / parsePreRule / evalLazyRule"] --> B["生成 UUID<br/>callbackMap[uuid] = cb<br/>resCodeMap[uuid] = 源码"]
    B --> C["拼装前导串"]
    C --> C1["1. allFunctions<br/>169 API 反射包装"]
    C1 --> C2["2. MY_UA / MOBILE_UA / PC_UA"]
    C2 --> C3["3. 业务前导<br/>MY_RULE / MY_TICKET / MY_PAGE / MY_URL / MY_TYPE / MY_PARAMS / CALLBACK_KEY"]
    C3 --> C4["4. getMyJs：去掉 js: 前缀"]
    C4 --> D["getReplaceJS<br/>非严格模式包 try/catch"]
    D --> E["Rhino: enterContext<br/>initStandardObjects"]
    E --> F["putProperty:<br/>_globalMap / rc4 / _base64 / javaContext / javaLoader / h5"]
    F --> G["eval(allFunctions)"]
    G --> H["eval(getJsPlugin()) → $ 工具"]
    H --> I["eval(getJsLazyPlugin()) → console/config/http"]
    I --> J["eval(用户脚本)"]
    J --> K{"脚本调用了什么?"}
    K -->|setResult| L["convertToArticleList × N"]
    K -->|setError| M["callback.error"]
    K -->|return 值| N["字符串化返回"]
    L --> O["归一化 col_type"]
    O --> P["callback.bindArrayToView"]
    J --> Q["finally: Context.exit()<br/>清 callbackMap / resCodeMap"]
```

---

## 图 7 · 结果回传的状态机（setResult 家族）

```mermaid
stateDiagram-v2
    [*] --> Idle: 脚本开始
    Idle --> Pre: setPreResult(arr)
    Pre --> Final: setResult(arr)
    Final --> Done: 回调触发
    Idle --> Final: setResult(arr)
    Idle --> Err: setError(msg)
    Final --> Err: 脚本抛异常

    Pre --> Err: 超时/异常
    Done --> [*]
    Err --> [*]

    note right of Pre
        preCalled.add(uuid)
        type = ARTICLE_LIST_PRE
    end note
    note right of Final
        若 preCalled 含 uuid
        → 移除 → ARTICLE_LIST_AFTER
        否则 → 普通 type
    end note
    note right of Err
        showErr("<规则标题>解析失败！" + 错误详情)
    end note
```

> **关键**：`setResult` 后 `callbackMap.remove(uuid)`，再次调用会因回调不存在而**静默失效**。

---

## 图 8 · 并发票据（防串页）

```mermaid
sequenceDiagram
    participant U as 用户
    participant M as ArticleListModel
    participant Net as 网络
    participant V as 视图

    U->>M: 切到分类 A
    M->>M: validTicket = T1
    M->>Net: 请求 A

    U->>M: 立刻切到分类 B
    M->>M: validTicket = T2
    M->>Net: 请求 B

    Net-->>M: A 的响应（callback ticket=T1）
    M->>M: T1 != T2 → 丢弃
    Note over M: 不渲染

    Net-->>M: B 的响应（callback ticket=T2）
    M->>V: 渲染 B
```

---

## 图 9 · 解析器文法求值

```mermaid
flowchart TD
    A["表达式<br/>body&&#list&&li,1:5"] --> B["按 && 切分"]
    B --> C0["body"]
    B --> C1["#list"]
    B --> C2["li,1:5"]

    C0 --> D0["getTrueElement<br/>document.select('body').first()"]
    D0 --> D1["getTrueElement<br/>node.select('#list').first()"]
    D1 --> D2["selectElements<br/>node.select('li') → 区间切片 1..5"]

    D2 --> E["Element[]"]

    E --> F["逐项取字段"]
    F --> G["标题: a&&Text"]
    F --> H["图片: img&&src"]
    F --> I["描述: .desc&&Text"]
    F --> J["链接: a&&href"]
    J --> K["URL 补全<br/>// / ../ ? → joinUrl(base)"]
    G --> L["文本清理<br/>去换行 / ! 删除子串"]
    L --> M["可选 .js: 二次处理<br/>input = 当前值"]
    K --> M
    M --> N["Item"]
```

---

## 图 10 · 打包/解包

```mermaid
flowchart LR
    subgraph Pack["打包 shareRuleByZip"]
        P1["Rule → JO"] --> P2["JSON.toJSONString<br/>shareFilter 过滤"]
        P2 --> P3["违禁词校验"]
        P3 --> P4["写 rule.json"]
        P4 --> P5["require.json"]
        P5 --> P6["libs.zip"]
        P6 --> P7["data.zip"]
        P7 --> P8["data2.zip"]
        P8 --> P9["整体压成<br/>title.hk小程序.zip"]
    end

    subgraph Unpack["解包 importRuleByZip"]
        U1["解压到 share/title.hk小程序/"] --> U2["读 rule.json"]
        U2 --> U3["parseObject → JO"]
        U3 --> U4["require.json → rules/files/title/"]
        U4 --> U5["libs.zip → rules/files/title/libs/"]
        U5 --> U6["data.zip → data/title/"]
        U6 --> U7["data2.zip → data2/title/"]
        U7 --> U8["确认弹窗"]
        U8 --> U9["fromJO → 保存"]
    end

    P9 -.->|"分享"| U1
```

---

## 图 11 · col_type 栅格布局

```
屏宽 = 60 单位
┌──────────────────────────────────────────────────────────┐
│ text_1  span=60  (1 列)                                   │
├──────────────────────────────────────────────────────────┤
│ text_3 span=20 │ text_3 span=20 │ text_3 span=20           │
├──────────────────────────────────────────────────────────┤
│ movie_1 span=60  (左图右文)                               │
├──────────────────────────────────────────────────────────┤
│ icon_4  span=15 │ icon_4  span=15 │ icon_4  span=15 │ icon_4 span=15 │
├──────────────────────────────────────────────────────────┤
│ movie_3 span=20 │ movie_3 span=20 │ movie_3 span=20         │
│  ┌─────┐        │  ┌─────┐        │  ┌─────┐                 │
│  │ IMG │        │  │ IMG │        │  │ IMG │                 │
│  └─────┘        │  └─────┘        │  └─────┘                 │
│   标题          │   标题          │   标题                  │
├──────────────────────────────────────────────────────────┤
│ flex_button 组（连续多项聚合为一行）                       │
│ [分类1] [分类2] [分类3] [分类4]                            │
├──────────────────────────────────────────────────────────┤
│ line span=60                                             │
└──────────────────────────────────────────────────────────┘

横屏（landSpanCount）：
  movie_3  20 → 10   （3 列变 6 列）
  icon_4   15 → 10   （4 列变 6 列）
  text_3   20 → 20   （不变）
```

---

## 图 12 · 页面层级（导航栈）

```
┌─────────────────────────────────────────────┐
│ MainActivity（小程序管理 / 首页分组）          │
└───────────────┬─────────────────────────────┘
                │ 点击小程序
                ▼
┌─────────────────────────────────────────────┐
│ FilmListActivity（一级：首页列表）            │
│  ├─ Header（class/area/year/sort tab）       │
│  ├─ Item 列表（57 col_type）                 │
│  └─ Footer（加载更多）                       │
└───┬────────────────────────────────────┬────┘
    │ 点击 hiker://page/x                 │ 点击普通 item（有 detail_find_rule）
    ▼                                    ▼
┌──────────────────────────┐   ┌──────────────────────────┐
│ FilmListActivity（子页面）│   │ FilmListActivity（二级） │
│  复用父 Rule 的 pages    │   │  用 detail_find_rule      │
└───┬──────────────────────┘   └──────────────────────────┘
    │ 可继续 hiker://page/y
    ▼
   …（无限层，受导航栈限制）

    │ 点击 video:// 或媒体直链
    ▼
┌─────────────────────────────────────────────┐
│ PlayerActivity（播放器）                     │
└─────────────────────────────────────────────┘
```

---

## 图 13 · 数据模型关系

```mermaid
erDiagram
    RULE ||--o{ PAGERULE : "pages (JSON字符串)"
    RULE ||--o{ ITEM : "解析产出"
    RULE ||--|| REQUIREDEPS : "require.json"
    RULE ||--o{ RULEDATA : "data/ data2/"
    ITEM ||--o| EXTRA : "extra (JSON对象)"
    PAGERULE ||--|| RULE : "压平为临时Rule"

    RULE {
        string title PK
        string url
        string find_rule
        string search_url
        string searchFind
        string detail_find_rule
        string preRule
        string pages "JSON字符串"
        string proxy
        string ua
        int version
    }
    PAGERULE {
        string path PK
        string name
        string rule
        string col_type
    }
    ITEM {
        string title
        string url
        string pic
        string desc
        string col_type
        json extra
    }
    EXTRA {
        string id
        bool newWindow
        bool inheritTitle
        string pageTitle
        array longClick
    }
```

---

## 图 14 · 错误处理矩阵

```
┌──────────────────────┬────────────────────────────┬──────────────────────┐
│ 失败层级             │ 表现形式                    │ 影响范围             │
├──────────────────────┼────────────────────────────┼──────────────────────┤
│ 单字段解析           │ 字段置空 ""                 │ 单条 Item            │
│ 单条 Item 构造       │ 跳过该条（Timber.e）        │ 单条                 │
│ 违禁词               │ 静默丢弃该条                │ 单条                 │
│ JS 编译/运行         │ 列表位显示「JS解析失败: msg」│ 整页                 │
│ 选择器语法错误       │ 「解析失败: exception」     │ 整页                 │
│ 网络失败             │ callback.error              │ 整页                 │
│ 子页面不存在         │ Toast「找不到 x 这个页面」  │ 单次操作             │
│ 小程序不存在         │ Toast「找不到 x 这个小程序」│ 单次操作             │
│ 隐私未解锁           │ 列表替换为空                │ 整页                 │
└──────────────────────┴────────────────────────────┴──────────────────────┘
```

> 「JS解析失败: msg」是规则整体求值失败（`JsEngineBridge`）时的文案；脚本内部调用 `setError(e)` 的文案是 `<规则标题>解析失败！`
> （[`11`](../docs/11-API语义详解.md#api-setError)）。

---

## 图 15 · 复刻实现路线（M0 → M8）

```mermaid
gantt
    title 复刻里程碑（人日）
    dateFormat  YYYY-MM-DD
    axisFormat  %m-%d

    section 基础
    M0 数据层           :m0, 2026-01-01, 8d
    M1 渲染层           :m1, after m0, 15d

    section 核心
    M2 解析层           :m2, after m0, 10d
    M3 传输层           :m3, after m2, 5d
    M4 JS 运行时        :m4, after m2, 25d

    section 整合
    M5 路由交互         :m5, after m1, 10d
    M6 完整小程序       :m6, after m4, 10d
    M7 生态互通         :m7, after m6, 10d
    M8 可选增强         :m8, after m7, 15d
```

> 关键路径：M0 → M2 → M4 → M6 → M7（8+10+25+10+10 = 63 人日）。
> M1 与 M2 可并行；M5 依赖 M1。

---

## 附：可交互原型截图

| 文件 | 内容 |
|---|---|
| `shots/shot-home2.png` | 首页列表（movie_3 三列 + 按钮组聚合 + movie_1 左图右文） |
| `shots/shot-tool.png` | 工具面板（icon_4 宫格 + long_text，纯 JS 型小程序） |
| `shots/shot-read.png` | 阅读正文（text_1 + long_text，横屏 span 演示已开） |

> 截图由 Playwright 在 1280×720 视口下实拍，用于核对 [`04-渲染协议.md`](../docs/04-渲染协议.md) 的栅格实现。
