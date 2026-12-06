# 海阔 HTML UI 运行时 · 全部源码包（0.2 预览）

给 `com.hikerview.secure`（海阔视界 8.83 改造包）加的「整页 HTML 页面运行时」的完整源码、构建链、测试与演示资源。规则里一句 `h5.html(...)` 就能开一个系统 WebView 渲染的真实网页，随意写 HTML/CSS/JS。

- 对应 APK：`hiker-htmlui-0.2-preview.apk`，SHA256 `20503220f119440f38ff0c1cf49758a1f3563ae7dbd73c05aad9661bbb050b72`
- 基线 APK：`海阔视界 Safe_hiker-8.83.apk`，SHA256 `758b21b7773e76d7c2c19b74bf79ca7d85dccfb3b25f8b5e7a16090b884b7b15`
- 签名证书：`5621ca75e489e39c15d060a064c09344a3eb335655b2cd667968b0c768b26b1c`（与基线同证书，可覆盖安装）

> 注意：这不是独立 App，是**在原 APK 上做 DEX 补丁**的工程。它不新建 Activity、不加 Manifest 组件、不改包名/versionCode。

---

## 一、目录结构

```
hiker-htmlui-src-20261121/
├── README.md                      ← 本文件：总览 + 复现步骤
├── 逐文件说明.md                  ← 每个文件、每个关键方法是干什么的（含行号）
├── src/com/juyue/htmlui/
│   ├── HtmlUi.java                ← 规则入口实现（h5.html 最终调到这里）
│   └── HtmlPageDialog.java        ← 全屏 WebView 宿主 + CSP + JS SDK 桥
├── build/
│   ├── build_htmlui.py            ← 主构建：javac → D8 → smali 补丁 → 签名 → 审计
│   ├── make_demo_rule.py          ← 生成内置演示规则 html-ui-demo.hiker
│   └── make_template.py           ← 生成模板规则 html-ui-template.hiker
├── tests/
│   ├── runtime-sdk.mjs            ← 抽真实 Java 方法→生成 JS→Node vm 跑 SDK/CSP（23 项）
│   ├── source-contract.mjs        ← 源码静态合同检查（20 PASS + 2 REVIEW）
│   ├── browser-acceptance.js      ← 浏览器里跑的演示页验收脚本
│   ├── runtime-sdk-result.json    ← 最近一次结果
│   └── source-contract-result.json
├── examples/mobile-demo/          ← 打进 APK assets 的离线演示页
│   ├── index.html
│   ├── styles/app.css
│   └── scripts/{app.js,host.js}
├── rules/
│   ├── html-ui-demo.hiker         ← 内置演示入口（4 个按钮）
│   └── html-ui-template.hiker     ← 自定义界面模板（①内联页 ②外部JS ③SDK测试）
├── docs/
│   ├── USAGE-0.2.md               ← 给使用者：怎么装、怎么调、字段表、SDK、坑
│   ├── BUILD-DELIVERY-0.2.md      ← 给开发者：0.2 改了什么、构建链、测试、未验项
│   └── build-report-0.2.json      ← 构建审计报告（哈希、entry 比对、签名）
└── evidence/                      ← （本包内为占位说明）反编译证据见 VPS 工程
```

## 二、运行链路（一次 `h5.html()` 到底发生了什么）

```
规则 JS
  └─ h5.html(jsonStr)                       ← H5Bridge 新增方法（DEX 补丁注入）
      └─ HtmlUi.open(jsonStr)               ← 校验 + 主线程排队，返回 hiker://empty
          └─ HtmlUi.enqueue()
              ├─ 主线程 Handler.post          （规则线程不阻塞）
              ├─ prepare(): {"demo":true} 时把 assets/html-ui-demo 复制到私有目录
              └─ currentActivity()            ← 反射宿主 ActivityManager.getCurrentActivity()
                  └─ HtmlPageDialog.open(activity, json)
                      ├─ parseConfig()        解析 ruleId/html/root/entry/remoteScripts/...
                      ├─ installSecureBridge() 反射 androidx.webkit.addWebMessageListener
                      ├─ loadPage()           web.loadUrl("https://rule-<sha>.invalid/entry")
                      │    └─ GuardClient.intercept()  ← 本地文件/内联 HTML 应答（虚拟源）
                      └─ csp() + sdkScript()   注入 CSP 与 window.hiker
```

要点：

- **虚拟源真实加载**：不是 `loadDataWithBaseURL`。页面 URL 是 `https://rule-<sha256前48位>.invalid/<entry>`，由 `shouldInterceptRequest` 用内存/私有目录应答。这样文档来源真实存在，CSP、相对路径、history、`postMessage` 来源校验都按标准网页走。
- **消息桥**：只用 `androidx.webkit` 的 `WebMessageListener`（`__hikerNative`），**不回退** `JavascriptInterface`；只接受主框架、https、与虚拟 origin 精确匹配的消息。
- **播放**：页面 `hiker.player.open()` → `HtmlUi.play()` → 反射 `PlayerChooser.startPlayer(Context,String,String)`；只允许直链 `http(s)` / `video://http(s)`。

## 三、从源码复现 APK

环境：Linux + JDK（javac/jar）+ Android 构建工具（`d8`、`baksmali.jar`、`smali.jar`、`zipalign`、`apksigner`）+ 官方 `android-35/android.jar`。

```sh
# 目录结构需与 VPS 工程一致：
#   <proj>/toolchain/android-35/android.jar
#   <proj>/toolchain/juyue.jks            （与基线同证书的签名库）
#   <proj>/tools/{baksmali.jar,smali.jar,android-14/d8,apksigner,zipalign}
#   <proj>/apk/海阔视界 Safe_hiker-8.83.apk （基线，哈希写死在脚本 EXPECTED）
cd <proj>
HTMLUI_KS_PASS=<签名库口令> python3 build/build_htmlui.py
# 产物：hiker-htmlui-0.2-preview.apk + build-preview/report.json
```

构建脚本会做这些事，任何一步不符直接失败：

1. 校验基线 APK 的 SHA256；
2. `javac -source 8 -target 8` 编译 `src/**/*.java`；
3. `d8 --min-api 26` 打成单个 `classes.dex`，装配为 `classes16.dex`；
4. `baksmali` 拆基线 `classes15.dex`，只往 `com/juyue/qjs/H5Bridge.smali` 追加 5 个方法：

   ```smali
   .method public html(Ljava/lang/String;)Ljava/lang/String;        # → HtmlUi.open
   .method public htmlShow(Ljava/lang/String;)Ljava/lang/String;    # → HtmlUi.show
   .method public htmlDemo()Ljava/lang/String;                      # → HtmlUi.demo
   .method public htmlError()Ljava/lang/String;                     # → HtmlUi.lastError
   .method public htmlVersion()Ljava/lang/String;                   # → "HtmlUi/0.2-preview"
   ```

5. `smali` 重组 `classes15.dex`，回拆比对：H5Bridge 原有 16 个方法文本必须不变、其余 83 个类必须逐字节相同；
6. 复制基线 ZIP 的每个 entry（`classes15.dex` 换成补丁版），新增 `classes16.dex` 与 `assets/html-ui-demo/**`，**只删** `META-INF/JUYUE.SF|RSA|MANIFEST.MF`（保留 `META-INF/services`）；
7. `zipalign -p 4` → `apksigner` v2/v3 签名（v1 关闭）→ `verify`；
8. 逐 entry 回比基线，源文件/资源在构建期间被改动就拒绝出包。

## 四、测试

```sh
node tests/runtime-sdk.mjs .        # 23/23 PASS
node tests/source-contract.mjs .    # 20 PASS / 0 FAIL / 2 REVIEW
```

- `runtime-sdk.mjs`：从 `HtmlPageDialog.java` **抽取真实方法**（`sdkScript`/`csp`/`nonceScripts`/`mime`…）→ javac 编译 → 运行得到真实 JS → 放进 Node vm，替换传输与时钟，验证 ready/标题/返回/存储、超时、128 pending、pagehide、CSP nonce、allowInline。
- `source-contract.mjs`：静态检查源码结构（入口委托、桥接方式、销毁、CSP 等）；两条 REVIEW 是真机才能确认的边界。
- 浏览器侧另有 CSP 仿真（本地 HTTP 按宿主同样方式注入 meta CSP + nonce）与演示页交互验收，结果见 `docs/BUILD-DELIVERY-0.2.md`。

## 五、要改东西时看哪里

| 想改 | 改哪里 |
|---|---|
| 页面能调的新 API（如 `hiker.fetch`） | `HtmlPageDialog.handleMessage()` + `sdkScript()` 两处同步加 |
| CSP 策略（放开/收紧某个资源） | `HtmlPageDialog.csp()` |
| 内联脚本/事件属性的放行规则 | `csp()` + `nonceScripts()` + `parseConfig()` 里的 `allowInline` |
| 本地资源类型（MIME） | `HtmlPageDialog.mime()` |
| 虚拟域名 / 存储命名空间 | `parseConfig()` 里的 `origin` 与 `namespace` |
| 打开/播放的准入校验 | `HtmlUi.mediaUrl()` / `HtmlUi.play()` |
| 构建产物名、版本串 | `build/build_htmlui.py`（`htmlVersion`、输出文件名） |

## 六、边界（务必知道）

- **未真机验收**：渲染、关闭/返回、播放器跳转、远程脚本重定向、系统 WebView 版本差异都没在设备上跑过。
- 只支持 `http(s)` 直链播放，不支持 `;{Header@}` 头块、`@lazyRule`、intent/file/content。
- 页面 `fetch` 受 `connect-src` 限制（只能打 `networkDomains` 里的域）。
- `iframe` 被禁用；单页 HTML ≤ 8 MiB。
- `evidence/` 里的反编译代码仅用于确认反射目标签名，不要外传。
