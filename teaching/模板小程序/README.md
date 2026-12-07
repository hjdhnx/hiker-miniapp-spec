# 模板小程序（教科书 · 离线版）

> **这是什么**：五个「道长体系」的小程序，各自做成**断网可导入、断网可跑**的独立包。它们是道德经订阅里那些规则的运行基础——一条 `xxx.DR` 规则能不能跑，取决于这里的 DR模板 / 模板·Q / 云盘汇影 / 道长仓库Pro 装没装。
>
> **版权**：作者为本项目发起者（`hiker` 仓库在 `hjdhnx` 名下、提交邮箱与本仓库一致）。原包逐字节入库；补齐的依赖不入库，构建时从 `E:\gitwork\hiker` 取。

## 一、五个包各自是什么

| 小程序 | 角色 | 原包自带依赖 | 离线版补了 | 产物 |
|---|---|---|---|---|
| **模板·Q** | 33 个页面：`auto` / `Mapping` / `stringtool` / `dtfl` / `erji` / `yzm` / `url-processor` / `categories-header` … 一套「按页面结构自动匹配」的解析器集合 | 无（**完全自包含**） | 无 | 16 KB |
| **DR模板** | `dr模板.js`：DR 体系的生成器 / 管理器；`config.模板` 指向 `dr.js` | 5 个 | `dr.js` | 107 KB |
| **CMS模板** | `cms.js`：采集站（json/xml/app/v1/v2/iptv）规则生成器 | 1 个 | `资源网预处理.js`、`zyw.js`、`依赖检测.js` | 31 KB |
| **云盘汇影** | `ali.js` 的壳：网盘搜索 / 转存 / 播放（阿里云盘体系） | 0 个 | `ali.js` | 39 KB |
| **道长仓库Pro** | 27 个页面：`utiliy` / `globalParse` / `Route` / `localStorage` / `genApi` / `rules` / `ruleDetail` … 一套「页面即库」的基础设施 | 4 个 | `fileSelect.js`、`sub.js`、`subscribe.js` | 99 KB |

## 二、为什么这样打包

海阔的 `libs.zip` 导入时会把**里面每个文件逐个拷到 `root/libs/`**（`ShareRuleUtil.importRuleByZip` 的指令已核对）。而 `require(url)` 的缓存文件名就是 `md5(url).js`（`JSEngine.require0`：本地文件存在且 `v=0` 时直接读盘、不联网）。

所以离线化只有一件事：**把依赖按 `md5(URL).js` 命名、打进 `libs.zip`**。之后规则里的 `require('https://dr.playdreamer.cn/js/xxx.js')` 永远命中本地缓存。

## 三、构建

```bash
python -I teaching/模板小程序/tools/build_offline_templates.py --hiker E:/gitwork/hiker
# → teaching/模板小程序/dist/*.hk小程序.zip  （5 个）
# → teaching/模板小程序/DEPENDENCIES.json    （每个包补了什么，含 sha256）
```

`dist/` 不入库（`.gitignore` 的 `dist/`）。依赖文件也不入库，只记 URL / 缓存名 / sha256。

## 四、安装顺序（重要）

道德经离线版的订阅里有规则跨小程序引用页面（`hiker://page/x?rule=<名字>`），所以**先把这五个装上，再装道德经离线版**：

```
1. 模板·Q.hk小程序.zip
2. 云盘汇影.hk小程序.zip
3. DR模板.hk小程序.zip
4. CMS模板.hk小程序.zip
5. 道长仓库Pro.hk小程序.zip
6. 道德经离线版.hk小程序.zip
```

缺哪个，道德经离线版首启动会在日志里列出「缺前置小程序：…」（`preRule` 里用 `fetch('hiker://home@<名>')` 检查）。

## 五、每个包能验什么

| 包 | 断网验收 |
|---|---|
| 模板·Q | 打开后能看到测试输入框与各模板入口；首页不报「找不到页面」 |
| DR模板 | 首页能出管理界面；`config.模板` 指向的 `dr.js` 命中缓存（依赖管理里能看到） |
| CMS模板 | 首页能出采集站类型选择；不会因为 `资源网预处理.js` 缺失而报错 |
| 云盘汇影 | 首页能出搜索框与设置；`ali.js` 命中缓存。**注意**：`settings-ali.json` 无副本，`ali.js` 允许为空，此时搜索源列表为空——这是预期 |
| 道长仓库Pro | 27 个页面可打开；`localStorage` / `utiliy` / `globalParse` 能被别的规则 `$.require` 到 |

## 六、已知缺口

| 缺口 | 影响 | 说明 |
|---|---|---|
| `settings-ali.json` | 云盘汇影的搜索源列表为空 | 原服务器 `lficy.com` 已停；`ali.js` 的三级兜底（gitee / jsdelivr / lficy）都取不到。用户若还有 `hiker://files/rules/icy/icy-settings-ali.json`，可放进 `libs.zip` 或直接导入 |
| `模板·Q` 的 `push` 页面 | 引用它的规则用不了推送 | 原包 33 个页面里没有 `push`，属于作者已删的功能 |
| CMS 采集源 | CMS模板 能生成规则，但生成的规则要真源才能跑 | 用户说给不了，等实测反馈 |

## 七、给第三方实现的要求

这五个包合起来覆盖：

1. **`libs.zip` 导入落点** —— 必须把每个文件拷到 `root/libs/`，否则 `require` 不命中缓存。
2. **`require(url)` 的缓存语义** —— 文件名 = `md5(url).js`；`v=0` 且有缓存时不重下；`requireCache(url, h)` 按小时过期。
3. **跨小程序 `$.require`** —— `hiker://page/x?rule=<别的标题>` 要能跨规则取页面。
4. **`$.exports.rule`** —— DR / CMS 模板的 `ruleGen` 页面用 `$.exports.rule = {...}` 导出一份规则对象。
5. **`$` 工具** —— 模板脚本大量用 `$.require` / `$.toString` / `$.exports`。
