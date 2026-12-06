# 海阔视界改造包 · redroid 真机跑通最小小程序（实测报告）

- 日期：2026-11-10
- 目标：在 redroid 安卓容器里，用已装的 `com.hikerview.secure` 跑通一个最小「小程序」（规则），
  并把「开发 → 导入 → 运行」的最短闭环固化成可复现步骤。
- 结论速览：**闭环成立**。规则文件在 `/root/hiker/demo/`，首页 3 条全部可点、2 个子页面渲染正常、
  1 个真实网页正常加载；导入最终走的是 **Safe API `POST /saveRule`**。

---

> **说明**：本文档为真机实测记录。原始证据（`demo/` 目录下的规则文件、API 探测输出、设备截图）未随仓库分发——它们包含目标 APK 的运行时产物。
> 本文保留全部命令、结果与结论，可直接复现。



## 1. 环境

| 项 | 值 |
|---|---|
| 容器 | `redroid`（`redroid/redroid:14.0.0_64only-latest`，Android 14，x86_64） |
| 容器 IP | `172.17.0.2`（docker bridge；宿主直连容器任意端口，不经 docker-proxy） |
| 屏幕 | 720×1280 / density 320 |
| 目标包 | `com.hikerview.secure`，versionName `hiker-8.83`，versionCode 5700，build `8.83-safe10` |
| 干扰包 | `com.juyue.hikerview2`（旧包，本次未使用） |
| APK | 已装包 pull 出来 32,841,430 B，等于 `hiker-juyue-noX5-hls-v53-webfix-log.apk`（x86 版），**未重装、未重打包** |

### 1.1 adb 的两个坑（重要）

**(a) 5555 端口被别的进程占着。** 容器内 `netstat` 显示：

```console
$ docker exec redroid sh -c 'netstat -ltnp | grep 5555'
tcp6 0 0 [::]:5555 [::]:* LISTEN 1115/com.hagaseca.thost9
```

`com.hagaseca.thost9`（uid `u0_a90`）同时在对 `202.155.x.x:5555` 做大量 SYN_SENT 扫描。
`adbd` 抢不到 5555，所以宿主 `adb connect 172.17.0.2:5555` 一直是 **offline**
—— 之前那次「无响应」根因在这里，不是 App 的问题。

**(b) 把 adbd 挪到 5556 才通。**

```console
$ docker exec redroid sh -c 'setprop service.adb.tcp.port 5556; stop adbd; start adbd; getprop init.svc.adbd'
running
$ adb connect 172.17.0.2:5556
connected to 172.17.0.2:5556
$ adb -s 172.17.0.2:5556 shell 'getprop ro.product.model; getprop ro.build.version.release'
redroid14_x86_64_only
14
```

`init.svc.adbd` 会不定时回到 `stopped`（容器里跑 `am force-stop` 之后尤其明显），
操作前先补一次 `start adbd` + `adb connect` 即可；不行就用 `docker exec` 直连容器兜底
（root 身份，`input` / `screencap` 都能用）。

---

## 2. 命令序列（真实执行过）

### 2.1 启动 App 并截图

```console
$ adb -s 172.17.0.2:5556 shell 'cmd package resolve-activity --brief com.hikerview.secure'
com.hikerview.secure/com.example.hikerview.ui.home.MainActivity
$ adb -s 172.17.0.2:5556 shell 'monkey -p com.hikerview.secure -c android.intent.category.LAUNCHER 1'
$ adb -s 172.17.0.2:5556 exec-out screencap -p > demo/shots/01-launch-updaterecords.png
```

首屏弹「更新日志 v8.84-emonl-webfix」，点「知道啦」后进主界面（"我的主页"）。



### 2.2 探测 52020（Safe 外部 API）

```console
$ for p in 52020 52021 52022 52023 52024 52025; do curl -s --max-time 4 "http://172.17.0.2:$p/test"; done
（全部空）
$ docker exec redroid sh -c 'netstat -ltn | grep 5202'
（无监听）
```

**结论：冷启动不开 52020。** APK 内 `assets/SAFE_API.md` 写「启动 App 后自动开启」，
但实测版（v53-webfix-log / build 8.83-safe10）不成立。

### 2.3 找到 52020 的真正开关（反编译定位）

```console
$ adb -s 172.17.0.2:5556 pull <base.apk> /tmp/installed-secure.apk
$ baksmali d dex_classes2.dex -o /tmp/smali2        # 14 个 dex 里逐个 strings 定位
```

- `com/example/hikerview/ui/webdlan/RemoteServerManager`：`port = 0xcb34 = 52020`，
  `startServer(context, listener)` 用 andserver 起服务，listener 是 `SafeServerListener`（TAG `HikerSafe`）。
- 全包只有 **一处** 调用 `startServer`：`JSEngine.smali:26319`，所在方法
  `public startProxyServer(Ljava/lang/Object;)Ljava/lang/String;` —— 这是暴露给规则 JS 的内建函数。

也就是说：**要让 52020 出现，必须让某条规则执行过一次 `startProxyServer(...)`。**

顺带排除：设置页那个「MCP 调试服务」开关不是它。开关写 `shared_prefs/juyue_mcp.xml`，
起的是 `com.juyue.qjs.McpServer`，只监听 `127.0.0.1:8790`（`/ping`、`/mcp`，鉴权头
`Authorization: Bearer hermes`，工具是 `webview_fetch/http_fetch/cookie_get/device_info`，不能存规则）。
详见 `demo/api-probe.txt` 第 9 节（证据文件，未随仓库分发）。

### 2.4 造最小规则

```console
$ cd /root/hiker/demo && python3 make.py
rule bytes   = 1766
base64 bytes = 2356
wrote: demo.hiker, demo.rule-uri.txt, demo.base64-uri.txt
```

规则核心（完整版见 `demo/rule.json`，证据文件未随仓库分发）：

```json
{
  "title": "Demo小程序",
  "url": "hiker://empty",
  "col_type": "text_1",
  "find_rule": "js:var d=[];d.push({title:'① 子页面 hello（pages 第二页）',url:'hiker://page/hello',...});...;setResult(d);",
  "pages": "[{\"name\":\"hello\",\"path\":\"hello\",\"col_type\":\"text_1\",\"parent\":\"Demo小程序\",\"rule\":\"js:...setResult(d);\"}, {\"name\":\"about\",...}]"
}
```

### 2.5 导入（三条路径都试了，按结果排序）

#### 路径 A（失败）：`rule://` 口令 / 剪贴板口令

设置 → 「剪贴板口令」有输入框，用 shell 注入 1771 字符的 `rule://<base64>`：

```console
$ URI=$(cat demo.rule-uri.txt); docker exec redroid sh -c "input text '$URI'"
real 0m15.4s
```

结果输入框里只剩 `rule://eyJ0aX` —— **`input text` 在 EditText 上被截断**（12 字符），
口令导入这条路在纯 adb 自动化下不可用，除非分批注入或换 IME。截图未留（对话框已被 Cancel）。

#### 路径 B（失败）：文件导入

```console
$ adb -s 172.17.0.2:5556 push demo/demo.hiker /sdcard/Download/demo.hiker
demo/demo.hiker: 1 file pushed, 0 skipped. 0.4 MB/s (1274 bytes in 0.003s)
```

文件到位了，但**这一版 UI 里没有文件导入入口**：
设置 → 小程序管理 只有「新增 / 编辑 / 保存」，分组卡片的 `…` 只是搜索，
`AndroidManifest` 里也没有 `rule://` 的 scheme（`am start -d hiker://webRule` 只会拉起
`ResolverActivity`）。所以 `.hiker` 文件在 8.83-safe10 上没有可点的导入按钮。

#### 路径 C（可用，本次采用）：Safe API `POST /saveRule`

52020 不会自己起，得先让 App 执行一次带 `startProxyServer('')` 的规则
（实测做法：把 `find_rule` 的 js 首行加一句 `try{startProxyServer('')}catch(e){}` 后落库/保存，
再切到该 tab 让 js 跑一遍；`demo/rule.bootstrap-api.json` 就是这个形态（证据文件未随仓库分发））：

```console
$ curl -s http://172.17.0.2:52020/test
{"ok":true,"app":"hiker-safe","build":"8.83-safe10","port":52020,"device":"ok","ruleEdit":"/ruleEdit",...}
```

然后直接写规则：

```console
$ curl -s -X POST http://172.17.0.2:52020/saveRule \
       -H 'Content-Type: application/json' --data-binary @demo/rule.json
{"isSuccess":true}
$ curl -s http://172.17.0.2:52020/getAllRuleTitles
["我的主页","Demo小程序"]
```

重启 App 后规则还在（落的是 `databases/hiker.db` 的 `articlelistrule` 表）。

#### 路径 D（兜底，早期验证用过）：直接落库

`docker cp` 出 `hiker.db` → `python3 import_db.py`（以已有「我的主页」行为模板复制列，
只覆盖 `title/url/col_type/find_rule/pages`）→ `docker cp` 回去 → `chown u0_a88` →
删 `-journal` → `am start`。这条路径在 API 起来之前用来验证过整个渲染链路，
`demo/import_db.py` 保留着（证据文件未随仓库分发）。

### 2.6 运行验证

```console
$ adb -s 172.17.0.2:5556 shell input tap 352 88          # 顶部切到 Demo小程序
$ adb -s 172.17.0.2:5556 exec-out screencap -p > demo/shots/04-demo-list.png
$ adb -s 172.17.0.2:5556 shell input tap 360 189         # 点第 ① 条
$ adb -s 172.17.0.2:5556 exec-out screencap -p > demo/shots/06-subpage-hello.png
$ adb -s 172.17.0.2:5556 shell 'dumpsys activity activities | grep -m1 topResumedActivity'
... com.example.hikerview.ui.home.FilmListActivity
```

点第 ② 条进 `WebViewActivity`，百度首页完整渲染；点第 ③ 条进第二个子页面 `about`。

---

## 3. 结果

### 3.1 成功

| # | 事项 | 证据 |
|---|---|---|
| 1 | `com.hikerview.secure` 可启动、进主界面 | `01`（证据文件，未随仓库分发） / `02`（证据文件，未随仓库分发） |
| 2 | adb 可用（改用 5556） | 命令见 §1.1、§2.6 |
| 3 | Safe API 52020 存在，`/test` 返回 build `8.83-safe10` | `api-probe.txt`（证据文件，未随仓库分发） |
| 4 | 导入规则 → App 顶部出现「Demo小程序」tab | `03b`（证据文件，未随仓库分发） |
| 5 | `js:` + `setResult` 列表正常渲染 3 条 | `04`（证据文件，未随仓库分发） |
| 6 | 首页 → 子页面 `hello` 跳转 + 子页面 js 渲染 2 条 | `06`（证据文件，未随仓库分发） |
| 7 | 首页 → 子页面 `about` 跳转 + 渲染 3 条 | `08`（证据文件，未随仓库分发） |
| 8 | 首页 → 真实网页 `baidu.com` 完整加载（网络通） | `09`（证据文件，未随仓库分发） |
| 9 | `POST /saveRule` 写入成功 | `{"isSuccess":true}` |
| 10 | `GET /safeEval` 能拿到规则的解析结果 | 见 `api-probe.txt`（证据文件，未随仓库分发） §8 |






### 3.2 失败 / 走不通（都记下来了）

| 事项 | 现象 | 原因 |
|---|---|---|
| `adb connect :5555` | 一直 `offline` | 5555 被 `com.hagaseca.thost9` 占用并对外扫描，adbd 绑不上 |
| adbd 长时间存活 | `init.svc.adbd` 反复变 `stopped` | 容器内无 USB，adbd 生命周期不稳；每次操作前 `start adbd` |
| `uiautomator dump` | `Segmentation fault (core dumped)` | 容器里 toybox `grep`/`regexec` 段错误，改用截图判读 |
| 冷启动期待 52020 自启 | 无监听 | 只有 JS 调 `startProxyServer()` 才启动（§2.3） |
| `rule://` 口令导入 | 输入框只剩前 12 字符 | `input text` 在 EditText 上被截断 |
| 文件导入 `.hiker` | 找不到入口 | 8.83-safe10 的 UI 未暴露导入按钮，manifest 也没有 `rule://` scheme |
| 子页面第一次点不动 | toast：`找不到"hello"这个页面` | `pages[].path` 写成了 `hiker://page/hello`；`PageParser.parsePageRule` 比对的是去掉前缀的 `path`，应写 `hello` |
| `data:` URL 当条目 | 点击无反应、无 toast | 首页条目只处理 http(s) 与 `hiker://page/`，`data:` 被忽略（`07-dataurl-page.png`（证据文件，未随仓库分发） 与列表一致） |
| `file:///sdcard/...` 当条目 | `Webpage not available … net::ERR_ACCESS_DENIED` | WebView 不允许访问外部存储（`07-file-url-page.png`（证据文件，未随仓库分发）） |
| `GET /ruleEdit` | `The resource [/index.html] is not found.` | 路由注册了，但 APK 没打 `assets/webs/index.html` 静态资源 |
| `POST /safeEval`（JSON body） | `{"ok":false,"error":"timeout","timeoutSec":0}` | POST 分支没取到 body；同一规则用 GET 正常 |

---

## 4. 结论

**「开发 — 导入 — 运行」最小闭环成立。**

```
rule.json（hiker://empty + js: find_rule + pages 子页面）
   │  make.py → demo.hiker / rule:// 口令
   ▼
POST /saveRule（52020，需 startProxyServer 引导）── 或 ── 落库 hiker.db.articlelistrule
   ▼
App 顶部 tab「Demo小程序」→ js: setResult 渲染 3 条
   ├─ hiker://page/hello  → FilmListActivity 子页面 ✅
   ├─ https://www.baidu.com → WebViewActivity 真实网页 ✅（网络通）
   └─ hiker://page/about  → FilmListActivity 子页面 ✅
```

关键约束（写规则时必踩的两条）：

1. `pages[].path` 必须是**去掉 `hiker://page/` 前缀**的短名（`hello`），否则点击报"找不到这个页面"；
2. `pages[].rule` 是**解析规则字符串**（可 `js:`），不是嵌套的规则 JSON。

另外，网络在这个容器里是通的（百度首页完整渲染），所以本地兜底不是必需项；
真要离线兜底，用**子页面**（`hiker://page/xxx` + 纯 js）比 `data:` / `file://` 可靠 —— 后两者首页条目都不接。

---

## 5. 给后续自动化测试的建议

1. **把 `/safeEval` 当规则单测器。** `GET /safeEval?title=<名>&page=1` 直接返回
   `{"ok":true,"count":N,"list":[...]}`，字段和 `setResult` 的入参一一对应，
   不用起 UI 就能断言解析结果。注意用 **GET**，POST JSON body 这次超时。
   `page=2` 可测分页。
2. **`/ruleEdit` 目前不能当在线编辑器用** —— 静态资源 `assets/webs/index.html` 缺失，
   打开就是 "resource not found"。要恢复得往 APK 里补 assets（本次约束不动 APK）。
   可行的替代：`POST /saveRule`（写）+ `GET /safeEval`（读/测）+ `GET /getRuleContent`（回读全量 JSON）三件套，
   已经足够做「改规则 → 立即验证 → 回读」的自动化循环。
3. **52020 要显式引导。** 自动化脚本第一步先 POST 一条带 `startProxyServer('')` 的规则
   （或用 `demo/rule.bootstrap-api.json`，证据文件未随仓库分发），
   再轮询 `/test` 直到 `ok:true`。`am force-stop` 后必须重来。
4. **不要依赖 5555。** 容器里先用 5556；adbd 会掉，脚本里把 `start adbd` + `adb connect` + 重试写成幂等步骤，
   或者干脆用 `docker exec redroid` 做 `input` / `screencap`（root 身份可用，比 adb 稳）。
5. **截图判读比 `uiautomator` 可靠。** 这个镜像的 toybox `grep` 会 SIGSEGV，`uiautomator dump` 也不稳；
   坐标点击 + `screencap` + 人工/OCR 判读是当前最稳的断言方式。
6. **子页面跳转要断言 `FilmListActivity`**，网页要断言 `WebViewActivity`，
   两者都在 `dumpsys activity activities | grep topResumedActivity` 里能直接看到。
7. 若要在 CI 里重跑：把 `demo/`（`rule.json`、`make.py`、`import_db.py`）和本文档一起带走即可，
   除 `redroid` 容器和 `com.hikerview.secure` 外没有其它前置依赖。
