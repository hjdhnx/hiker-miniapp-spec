# HTML UI 0.2 预览 · 使用说明

给 `com.hikerview.secure`（海阔 8.83）加的一层「整页 HTML 页面运行时」：规则里一句话打开一个由系统 WebView 渲染的真实网页，HTML / CSS / JS / 外部脚本 / 多文件相对路径都能用，不再受 col_type 板式限制。

> 这是**预览版**：APK 已真实编译、打补丁、同证书签名并校验，但**没有在本机真机安装验收**（我手上没有设备）。装好后请先跑演示页看效果。

---

## 1. 安装

| 项 | 值 |
|---|---|
| 文件 | `hiker-htmlui-0.2-preview.apk` |
| 包名 / versionCode | `com.hikerview.secure` / `5700`（未改） |
| 签名证书 SHA-256 | `5621ca75e489e39c15d060a064c09344a3eb335655b2cd667968b0c768b26b1c`（与原包一致） |
| APK SHA-256 | `20503220f119440f38ff0c1cf49758a1f3563ae7dbd73c05aad9661bbb050b72` |

- 和你现在用的 8.83 改造包**同证书**，直接覆盖安装即可，规则/配置/登录态保留。
- **不要先卸载**（卸载会清数据）。
- 若你装的是别的签名改包，覆盖会失败；那时只能卸载重装，请先把规则导出备份。
- 回滚：直接装回原来的 `海阔视界 Safe_hiker-8.83.apk`（同证书），同样覆盖安装。

## 2. 先跑演示

导入 `html-ui-demo.hiker`，列表里会出现四个入口：

1. **打开内置 HTML 演示** —— 离线单页（banner、分类筛选、搜索、详情弹层、收藏、手记、夜间主题），用来确认整页渲染、CSS、DOM 事件都正常。
2. **外部 JS 测试（需联网）** —— 页面内联 `<script>` + 从 `cdn.jsdelivr.net` 拉 lodash，验证「外部脚本直连」与 nonce。
3. **查看入口状态** —— toast 显示 `HtmlUi/0.2-preview` 和最近一次入口错误（没有错误不代表页面显示成功）。

演示页的「关于」页有 ready / 标题 / 存储往返三个按钮，可验证 SDK 桥。

## 3. 在规则里怎么调

**A. 列表点击直接开页（lazyRule）**

```js
return h5.html(JSON.stringify({
  ruleId: 'my-page',
  html: '<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"></head><body><h1>Hello</h1></body></html>'
}));
```

**B. 保留原生页，再叠一层（side effect）**

```js
setResult([{title:'打开网页', col_type:'text_center_1',
  url: $('hiker://empty').lazyRule(function(){
    return h5.html(JSON.stringify({ruleId:'my-page', html:'<h1>hi</h1>'}));
  })}]);
```

`h5.html` 返回的 `hiker://empty` 只表示「已排队」，**不代表页面已经显示**；`h5.htmlShow` 返回 JSON 状态，只能当副作用用，不能当跳转 URL。

**C. 多文件页面（相对路径）**

把文件放进规则自己的私有目录，然后：

```js
return h5.html(JSON.stringify({
  ruleId: 'my-site',
  root: '/data/user/0/com.hikerview.secure/files/html-ui/r_<sha256(ruleId)>/mysite',
  entry: 'index.html'
}));
```

`root` 必须在宿主私有目录内，`entry` 默认 `index.html`；页面里的 `styles/app.css`、`scripts/app.js`、图片等相对路径会自动由宿主拦截并读取本地文件。子目录里的 `.html` 也会注入 CSP 与 SDK。

页面是用一个**虚拟 https 源真实加载**的（`https://rule-<sha256>.invalid/index.html`，WebView 在 `shouldInterceptRequest` 里用本地文件应答），不是 `data:` 页面。所以相对路径、`location`、history、CSP、`postMessage` 的来源校验都按标准网页语义走；`ruleId` 不同 → 虚拟域和存储命名空间都不同。

## 4. 配置字段

| 字段 | 说明 |
|---|---|
| `ruleId` | 存储命名空间 + 虚拟域名来源。不同 ruleId 的 storage 互不相通；同一 ruleId 复用同一份 localStorage/存储 |
| `html` | 内联 HTML 字符串（≤8 MiB）。与 `root` 二选一 |
| `root` + `entry` | 本地目录 + 入口文件，仅限私有目录 |
| `initialData` | 任意 JSON，页面里读 `hiker.initialData` |
| `remoteScripts` | `["https://cdn.example.com"]`，允许执行这些 https 源的外部脚本（CSP script-src 白名单） |
| `networkDomains` | `["api.example.com"]`，允许页面 `fetch`/XHR 直连这些域（CSP connect-src） |
| `allowInline` | 默认 `false`。为 `true` 时放行内联事件属性（`onclick="..."`），见 §6 |
| `demo` | `true` = 打开内置演示（等同 `h5.htmlDemo()`） |

图片、CSS、字体、音视频等 https 子资源默认放行（WebView 层不再逐个域名白名单），脚本与 `fetch` 仍受 CSP 约束。

## 5. 页面内 SDK（`window.hiker`）

```js
await hiker.ready();
await hiker.ui.setTitle('标题');
await hiker.navigation.back();          // 页面内可后退则后退，否则关闭
await hiker.storage.set('key', {a:1});  // JSON 存储，按 ruleId 隔离
const v = await hiker.storage.get('key');
await hiker.storage.remove('key');
await hiker.player.open({title:'片段', url:'https://example.com/a.mp4'});
hiker.initialData                       // 传进来的 initialData
```

- 存储：单值 64 KiB、该 ruleId 总量 1 MiB，超出直接 reject。
- 播放：只接受直接 `http(s)` 或 `video://http(s)`；**不接受** `intent:`/`file:`/`content:`、`;{Header@}` 头块、`@lazyRule`、播放列表。返回 `{queued:true, playbackStarted:false}` 只代表已交给宿主播放器。
- 没有 `request` 封装：页面要联网请用自己的 `fetch`，并把域名写进 `networkDomains`。

## 6. 外部 JS 与内联脚本

- 外部脚本：写进 `remoteScripts` 的 https 源会被 CSP 放行，可以直接 `<script src="https://...">`，脚本里能调 `window.hiker`。
- 内联脚本：宿主给每次加载生成 nonce，作者写在 HTML 里的 `<script>...</script>` 块**照常执行**；运行时动态插入 DOM 的 `<script>` 没有 nonce，不执行。
- 内联事件属性（`onclick=`、`onload=`）默认**不执行**：CSP 不允许。要么改用 `addEventListener`，要么在该页配置里加 `"allowInline": true` 整体放行内联脚本/事件属性（安全性降低，页面会注入的内容请自行负责）。
- `iframe` 被禁用（`frame-src 'none'`）。

## 7. 与原生规则的关系

- 页面关掉后，底下的原生列表还在（`setResult` 的内容不会丢）。
- 页内「后退」只影响 Dialog/WebView 历史，不会改规则的分类/页码状态。
- 回到原生页不需要 `refreshPage`。

## 8. 已知限制（未验收项）

- **没有真机安装验收**：渲染、关闭、返回、播放器跳转、系统 WebView 版本差异都待你实机确认。
- `player.open` 只确认了宿主 `PlayerChooser.startPlayer(Context,String,String)` 存在并能反射调用；**播放结果未验证**。
- 远程脚本重定向、非法 CSP 边界只做了源码级测试，未在真实 WebView 里跑恶意载荷。
- 内置演示资源每次打开都整体覆盖复制，非原子更新。
- 页面级网络错误目前只写 logcat（`HtmlPageDialog` tag），页面内没有错误回调 API。
- v0.2 无 `fetch` 桥、无文件选择、无相机/定位等 Web API 白名单控制（系统 WebView 默认行为）。

## 9. 校验

```text
hiker-htmlui-0.2-preview.apk  SHA-256 20503220f119440f38ff0c1cf49758a1f3563ae7dbd73c05aad9661bbb050b72
html-ui-demo.hiker            SHA-256 34fcdfcca7b1e99b2f11bce895250d380e5c5b1e758990aed8ff82eb46a0328c
基线 APK                      SHA-256 758b21b7773e76d7c2c19b74bf79ca7d85dccfb3b25f8b5e7a16090b884b7b15
```

构建审计：`build-report.json`（2849 个 ZIP entry 逐字节一致、classes15 其余 83 个类一致、H5Bridge 原 16 个方法文本保留）。
