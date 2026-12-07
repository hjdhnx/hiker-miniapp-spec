# 道德经离线版（教科书小程序 · 第 1 号）

> **这是什么**：把「道德经」改造成**断网可用**的版本，作为复杂小程序的回归样本。
> 版权归本项目发起者所有（`hiker` 仓库在 `hjdhnx` 名下、提交邮箱与本仓库一致，2026-12-07 确认），因此与其它第三方规则不同，**可以入库**。
>
> **为什么要它**：道德经是「订阅型小程序」——壳 + 模块系统 + 输出劫持 + 双层存储 + 聚合搜索，一套组合拳。第三方兼容实现能把它跑通，基本说明引擎的**组合层**是对的，而不是某一条 API 碰巧对上。
>
> 机制解剖见 [`research/道德经与轻合集-订阅型小程序解剖.md`](../../research/道德经与轻合集-订阅型小程序解剖.md)。

## 一、装了什么

| 组成 | 内容 |
|---|---|
| 壳 | 道德经原版的 `find_rule` + 七个页面（`ClassTab` / `Config` / `frameLoad` / `dataLoad` / `hijackEnv` / `funcTools` / `libs`），**逐字保留** |
| 订阅层 | `subscribe.js` 1.2.8（与作者最终版逐字符相同），打进 `libs.zip` |
| **6 份内置订阅 · 179 条规则** | `批处理` 7、`biubiu` 44、`DR书签` 61、`聚听书` 30、`磁力集` 20、`软件资源` 17 |
| 1 条内置样例 | `离线示例·静态列表`：订阅数据被用户删光时仍有东西可跑 |
| 10 个第三方依赖 | `subscribe.js` / `$hiker.js` / `File.js` / `fileSelect.js` / `dr.js` / `zyw.js` / `资源网预处理.js` / `自动模板匹配.js` / `依赖检测.js` / `ali.js`，按 `md5(URL).js` 打包，`require` 命中即不联网 |

订阅数据来自 `ruleCache` 快照里「url 指向本地文件」的六份，**已逐份扫过没有 `auth=` / 硬编码口令 / Cookie / 密钥**。剔除的 3 条（依赖一个叫 `模板·Q` 的小程序，现已提供但作为独立包）见 [`subscriptions/_EXCLUDED.md`](./subscriptions/_EXCLUDED.md)。

**前置小程序**：订阅里有些规则跨小程序引用页面（`hiker://page/x?rule=<名字>`），所以要先装 [`teaching/模板小程序/`](../模板小程序/README.md) 的五个包（模板·Q / 云盘汇影 / DR模板 / CMS模板 / 道长仓库Pro）。缺哪个，首启动日志会列出来。

## 二、与原版的差异（只有五处）

| # | 原版 | 离线版 | 为什么 |
|---|---|---|---|
| 1 | 订阅数据靠「导入口令 → 更新订阅」从远程拉 | 首启动把内置的 6 份订阅列表与 178 条规则写到 `hiker://files/rules/dzHouse/ruleCache/`；**已存在则不覆盖** | 断网也能出图标；用户的启停/排序/改图标都保留 |
| 2 | 依赖从 `dr.playdreamer.cn` 下载 | 打进 `libs.zip`（`md5(URL).js`），导入时逐个拷到 `root/libs/` | `JSEngine.require0`：本地文件存在且 `v=0` 时直接读盘，永不联网 |
| 3 | `libs` 页读 `hiker://files/rules/js/$hiker.js`（要先导入 `$` 扩展） | 改读 `https://dr.playdreamer.cn/js/$hiker.js`，命中随包缓存 | 免去「导入 $ 扩展」这一步 |
| 4 | 标题 / 图标 / 分组：`道德经`、远程 PNG、`#️⃣轻主页` | `道德经离线版`、内置图标、`#️⃣教科书` | 远程图标离线会裂图 |
| 5 | 首页 `HikerHome` 默认开 | 首启动写 `disableHome=1`（用户可在「选项 → 主页」打开） | 首页时钟天气要联网 |

其余全部逐字保留：`hijackEl`、`$.require` 模块系统、`paramHandle` 的 `？？` / `；；` 转义、`setLastChapterRule` 劫持。改动用 `tools/make_rule.py` 生成，可复现、可 diff。

## 三、目录

```
teaching/
├── 模板小程序/                  ← 三个模板包原样入库（道德经订阅内容的运行基础）
│   ├── CMS模板.hk小程序.hkzip     （1 个页面 ruleGen，自带 cms.js）
│   ├── DR模板.hk小程序.hkzip      （1 个页面 ruleGen，自带 5 个依赖）
│   └── 道长仓库Pro.hk小程序.hkzip （27 个页面：utiliy / globalParse / Route / localStorage / genApi…）
└── 道德经离线版/
    ├── rule.json                ← 生成物（可重新生成，勿手改）
    ├── subscriptions/           ← 6 份订阅的规则数据 + _EXCLUDED.md（剔除记录）
    ├── data/                    ← 示例规则读的数据（打进 data.zip）
    ├── tools/make_rule.py       ← 从原包 + subscriptions/ 生成 rule.json
    ├── tools/build_package.py   ← 装配成可导入的 .hk小程序.zip
    ├── DEPENDENCIES.json        ← 第三方依赖的 URL / 缓存名 / sha256
    └── dist/                    ← 产物，不入库
```

## 四、构建

```bash
# 需要：原始道德经包（仓库外）+ hiker 仓库（提供 subscribe.js / $hiker.js / File.js / fileSelect.js）
python -I teaching/道德经离线版/tools/build_package.py \
    --hiker    E:/gitwork/hiker \
    --original "E:/gitwork/hikerview/小程序/道德经.hk小程序.hkzip"

# 只改生成物、不重新打包
python -I teaching/道德经离线版/tools/make_rule.py \
    "E:/gitwork/hikerview/小程序/道德经.hk小程序.hkzip"

# 离线自检（不联网、不需要原始包）
python -I tools/check_teaching.py
```

产物：`dist/道德经离线版.hk小程序.zip`（约 149 KB，内含 `rule.json` 712 KB、`libs.zip` 28 KB、`data.zip` 0.8 KB）。

**第三方代码不入库**：`subscribe.js`、`$hiker.js`、`File.js`、`fileSelect.js` 是道长（本项目发起者）的作品，但为了仓库里不散落裸 JS，构建时从本机取；仓库只存 URL、缓存名与 sha256（`DEPENDENCIES.json`）。

## 五、导入与验收

导入 `dist/道德经离线版.hk小程序.zip`（App 里「导入小程序包」）。包结构是 `<标题>.hk小程序/` 嵌套；`libs.zip` 导入后逐个拷到 `root/libs/`，`data.zip` 落到 `root/data/<标题>/`。

**断网验收（飞行模式）**：

- [ ] **先装好 `teaching/模板小程序/` 的五个包**（顺序见那边 README §四）
- [ ] 首页出现「⚙选项⚙」+ **6 个订阅按钮**（默认选中 `DR书签`）+ 第一个订阅的规则图标；全程无网络请求
- [ ] 切到 `biubiu` / `聚听书` / `磁力集` / `批处理` / `软件资源`，各自能出图标
- [ ] 点开任意一条 **DR 规则**，能进列表页、进二级页，返回后**仍在「道德经离线版」壳里**
- [ ] 设置页「清除缓存，立即更新」提示「仓库为本地文件，不会进行缓存」
- [ ] 选项 →「依赖管理」能列出 4 条依赖，本地缓存路径存在
- [ ] 选项 →「检测升级」报通讯错误（**预期**：这一项必然要联网，离线版不保证）
- [ ] 杀掉 App 重进：订阅选择、`customData`（启停/排序/图标）保留

**已知不覆盖**：`更新当前订阅` / `更新订阅` 会对远程地址发请求，断网时按 `subscribe.js` 自己的失败路径处理（当前订阅的 `active` 全为 `false`，所以「更新全部」不会跑任何任务）。

## 六、三条被剔除的规则

`磁力集` 的 `grab4k`、`bt下载`、`片源网（磁力）` 在 `find_rule` 里未注释地引用 `hiker://page/dtfl?rule=模板·Q`（或 `yzm`）。`模板·Q` 用户已提供、但不是订阅数据而是独立小程序，所以这三条仍未放回——装上 `模板·Q` 后它们就能跑，只是这里不内置它们的订阅条目。明细见 [`subscriptions/_EXCLUDED.md`](./subscriptions/_EXCLUDED.md)。

> 早先还剔过 `软件资源` 的 `星火资源[QQ文档]`（依赖 `云盘汇影`），**已恢复**：云盘汇影已由 `teaching/模板小程序/` 提供。

## 七、还差什么（下一批）

| 缺的东西 | 影响 | 状态 |
|---|---|---|
| `模板·Q`（已提供，独立包） | `磁力集` 的三条规则需要它 | 装 `teaching/模板小程序/dist/模板·Q.hk小程序.zip` |
| `settings-ali.json` | 云盘汇影的搜索源列表为空 | 原服务器已停；`ali.js` 允许为空 |
| 一份可用的 CMS 采集源 | CMS模板 生成的规则要真源才能验行为 | 待用户提供或录制响应 |
| `x5rule.js`、`SrcJu*.js`、`juyue/*`、`pako`、`Btea.js` | 别的规则的依赖；仓库与公网都没有 | 非核心，不做 |

## 八、第三方实现怎么用这套东西

1. 先过最小引擎：`setResult` + `pdfh/pdfa` + `$.require` 模块系统，让「离线示例·静态列表」过。
2. 再实现壳：订阅按钮、切换、`Config`、`hijackEnv`（`method_setResult.invoke` / `method_require.invoke`），让 6 个订阅能出图标。
3. 最后跑真实规则：任选一条 `.DR` 规则，进列表 → 二级页 → 返回，**壳不能丢**。
4. 把 `rule.json` 的 diff 当契约：除了第二节那五处，**不允许有任何行为差异**。
