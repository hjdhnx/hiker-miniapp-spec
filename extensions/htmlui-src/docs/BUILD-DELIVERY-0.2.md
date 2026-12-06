# HTML UI 0.2 预览 · 构建交付（技术）

## 产物

| 文件 | SHA-256 |
|---|---|
| `hiker-htmlui-0.2-preview.apk`（31,843,737 B） | `20503220f119440f38ff0c1cf49758a1f3563ae7dbd73c05aad9661bbb050b72` |
| `html-ui-demo.hiker` | `34fcdfcca7b1e99b2f11bce895250d380e5c5b1e758990aed8ff82eb46a0328c` |
| 基线 `海阔视界 Safe_hiker-8.83.apk` | `758b21b7773e76d7c2c19b74bf79ca7d85dccfb3b25f8b5e7a16090b884b7b15` |
| 签名证书 | `5621ca75e489e39c15d060a064c09344a3eb335655b2cd667968b0c768b26b1c`（与基线同证书） |

## 0.2 相对 0.1 的变化

1. **内联 `<script>` 支持**：每次加载生成 24 字符 nonce，写入 CSP `script-src 'nonce-…'`，并给作者 HTML 里所有非 `src` 的 `<script>` 打上 nonce。外链脚本不改写。
2. **`allowInline` 开关**：`{"allowInline":true}` 时改用 `script-src 'unsafe-inline'`（不再注入 nonce），放行 `onclick=` 等内联事件属性。默认关闭。
3. **https 子资源放开**：`shouldInterceptRequest` 不再按域名白名单拦图片/CSS/字体/媒体，一律放行 https，让 CSP 负责脚本与 `connect-src` 的限制。`remoteScripts` 仅用于 CSP 脚本白名单，`networkDomains` 仅用于 `connect-src`。
4. **CSP 补全**：`style-src`/`font-src`/`media-src` 放开 https，新增 `media-src 'self' blob: https:`、`form-action 'none'`。
5. **MIME 补全**：gif / ico / avif / ttf / otf / mp4 / webm / m4a / aac / mp3 / wasm。
6. **版本**：`h5.htmlVersion()` → `HtmlUi/0.2-preview`；`HtmlUi.VERSION = "0.2"`；APK 名 `hiker-htmlui-0.2-preview.apk`。
7. **虚拟源真实加载**：入口不再用 `loadDataWithBaseURL`（data: 页面来源不透明，会让 CSP `'self'` 和 `WebMessageListener` 的来源校验落空），改为 `web.loadUrl("https://rule-<sha256>.invalid/" + entry)`，由 `shouldInterceptRequest` 用内联 HTML 或私有目录文件应答。文档来源因此是真实虚拟域，CSP、相对路径、history、postMessage 都按标准网页语义工作；CSP 同时显式列出该 origin，不单靠 `'self'`。
8. 演示规则重做：四个入口（内置演示 / 外部 JS 测试 / 入口状态 / 说明）。

## 构建链路（未改）

`python3 build_htmlui.py`（需 `HTMLUI_KS_PASS`）：

1. 校验基线 SHA-256；
2. 官方 Android 35 `android.jar` + javac source/target 8；
3. D8 `--min-api 26` → 单个 `classes.dex`（装配为 `classes16.dex`）；
4. baksmali 拆原 `classes15.dex`，只往 `com/juyue/qjs/H5Bridge` 加 5 个方法；
5. smali 重组 `classes15.dex`，逐类比对；
6. 精确删除 `META-INF/JUYUE.SF`、`JUYUE.RSA`、`MANIFEST.MF`（保留 `META-INF/services`）；
7. 新 assets `assets/html-ui-demo/**`；
8. zipalign 4 → apksigner v2/v3（v1 关闭）→ verify；
9. 逐 entry 回比基线。

本次结果：`unchanged_entries=2849`、`unchanged_dex15_classes=83`、`unchanged_bridge_methods=16`、`manifest_unchanged=true`。

## 代码事实（反射均来自原包反编译）

- 当前 Activity：`com.example.hikerview.ui.ActivityManager.getInstance().getCurrentActivity()`
- 播放：`com.example.hikerview.ui.video.PlayerChooser.startPlayer(Context,String,String)`
- `hiker://empty`：`DetailUIHelper.dealUrlSimply` 第 108–110 行对精确匹配返回 `true`（消费式 no-op），证据在 `evidence/`.
- WebMessage 桥：`androidx.webkit.WebViewCompat.addWebMessageListener(WebView,String,Set,WebMessageListener)` 在包内存在，带 `WEB_MESSAGE_LISTENER` 特性常量；只在特性可用时安装，**不回退 JavascriptInterface**。
- 消息校验：https + 与虚拟 origin 精确匹配 + 主框架 + 无 userinfo；`onPostMessage` 取 `args[3]=isMainFrame`。

## 测试

| 套件 | 结果 |
|---|---|
| `tests/runtime-sdk.mjs`（抽真实 Java 方法 → 生成 JS → Node vm） | **23 PASS / 0 FAIL**（含 CSP nonce、内联/外链改写、allowInline、MIME、超时、128 pending、pagehide） |
| `tests/source-contract.mjs` | 20 PASS / 0 FAIL / 2 REVIEW（远程来源、真机导航边界） |
| 演示页浏览器验收（0.2 APK 内 assets 原文件） | 6 卡片、分类、搜索、详情弹层、收藏、手记（HTML 转义）、夜间主题、底部 tab 全通过，0 JS 错误 |
| 外部 JS 演示页（真实浏览器） | lodash 4.17.21 加载成功，`_.chunk([1,2,3,4],2)` 正确 |

## 未验（不得当作已通过）

- 真机安装 / 启动 / 渲染 / 关闭 / 返回 / 播放。
- 远程脚本重定向、CSP 实际拦截、恶意载荷。
- 系统 WebView 版本过低时的降级提示（代码有 Toast + 拒绝打开，未实测）。

## 复现

```sh
cd /root/rev/work/html-ui-v1
HTMLUI_KS_PASS=... python3 build_htmlui.py          # → hiker-htmlui-0.2-preview.apk
node tests/runtime-sdk.mjs .                        # 22 项
node tests/source-contract.mjs .                    # 静态合同
python3 make_demo_rule.py                           # 生成 html-ui-demo.hiker
```

审计输出：`build-preview/report.json`、`build-preview/apksigner-verify.txt`、`build-preview/verify15/`、`build-preview/verify16/`。
