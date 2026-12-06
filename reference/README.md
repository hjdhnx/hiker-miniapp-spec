# 参考（Reference）

> 本目录收录**外部资源**与**内部速查**两类材料，用于交叉验证 `docs/` 中的结论。

---

## 1. 外部资源

### 1.1 官方 / 一手

| 资源 | 地址 | 可信度 | 说明 |
|---|---|---|---|
| 官方在线开发者手册 | <https://docs.189.tyrantg.com> | 高 | VitePress 站，含 `help_js` / `help_rules` / `help_col_type` / `help_tag` / `help_link` / `help_auto_import` 等分节 |
| 文档站源码 | <https://github.com/ReflectionLab/Documents> | 高 | 上述站点的 Markdown 源 |
| 官方示例规则 | <https://github.com/qiusunshine/hiker-rules> | 高 | 作者本人仓库，含 `示例/` `模板/` `rules/` 与真实打包产物 |
| 版本清单 | <https://raw.githubusercontent.com/qiusunshine/hiker-rules/master/versions.json> | 高 | 官方发布的版本号 |

### 1.2 社区

| 资源 | 地址 | 说明 |
|---|---|---|
| 社区规则集合 | <https://github.com/TyrantG/hikerViewRules> | 按 VIDEO/COMIC/TEXT/TOOL 分类的 JS 模块化规则 |
| 规则仓库 + 订阅工作流 | <https://github.com/qiusunshine/HikerDepotRules> | GitHub Actions 合并 `rules/*.json` → `manifest.json` |
| 社区站 | <https://haikuoshijie.cn> | 教程与规则分享 |
| `$` 工具文档 | <https://www.yuque.com/docs/share/d1b05e3b-6168-41be-b374-e87094dab126> | `$.require` / `$.rule` / `$.lazyRule` / `$.toString` |
| Web 规则编辑器 | <https://www.123pan.com/s/fajA-QGqQh.html> | 第三方桌面版/浏览器扩展（作者 zerOne123） |

### 1.3 已知不可访问

以下资源在研究过程中尝试但失败，列出以避免重复劳动：

| 目标 | 结果 |
|---|---|
| `https://docs.189.tyrantg.com/sitemap.xml` | 404（站点无 sitemap） |
| 知乎 / CSDN 相关教程 | 403 / 521 |
| 微信公众号 / QQ 群教程 | 非公开可抓取 |

---

## 2. 内部速查

### 2.1 关键数字

| 项 | 值 | 详见 |
|---|---|---|
| Rule 字段 | 42（35 可导出） | `docs/02` §1.1 |
| PageRule / Item / Extra | 7 / 7 / 11 | `docs/02` §2-4 |
| col_type | 57 | `docs/04` §2 |
| JS API | 169（168 不重复名） | `docs/05` §7 |
| 注入全局变量 | 21 | `docs/05` §4 |
| `#tag#` 白名单 | 25 | `docs/03` §3 |
| 路由分发步骤 | 13 | `docs/03` §5 |
| 不变量 | 17 | `docs/00` §7 |

### 2.2 最容易记错的五条

1. **`col_type` 缺省兜底是 `movie_3`，不是 `text_1`**
   （`text_1` 只出现在 `pic == "*"` 的降级分支）

2. **`preRule` 不带 `js:` 前缀**，而 `find_rule` 带

3. **`pages` 是 JSON 字符串**，空值是 `""` 不是 `[]`

4. **搜索与首页的段序不同**：
   - 首页 `列表;标题;图片;描述;链接`
   - 搜索 `列表;标题;链接;描述;详情;图片`

5. **`alias` 是追加**：`pdfh` 与 `parseDomForHtml` 同时存在

### 2.3 术语对照

| 本仓库用词 | 官方中文 | 代码标识 |
|---|---|---|
| 小程序 | 小程序 / 规则 | `ArticleListRule` |
| 首页规则 | 解析规则 | `find_rule` |
| 二级规则 | —— | `detail_find_rule` |
| 子页面 | 子页面 | `pages[]` / `ArticleListPageRule` |
| 列表项 | —— | `ArticleList` / `Item` |
| 样式 | 显示样式 | `col_type` |
| 分发 | 跳转 / 路由 | `RouteBlocker` + `DetailUIHelper` |

---

## 3. 源码定位表

若你手上有反编译产物，按下表定位（行号基于 `hiker-8.83`）：

| 想看什么 | 类 | 关键方法 |
|---|---|---|
| 规则字段定义 | `ui/home/model/ArticleListRule.java` | 全字段 + `getPageList()` |
| 子页面路由 | `service/parser/PageParser.java` | `getNextPage()` / `parsePageRule()` |
| 选择器文法 | `service/parser/CommonParser.java` | `getTrueElement()` / `getTextByRule()` / `getUrlByRule()` |
| 首页解析分流 | `service/parser/HomeParser.java` | `findList()` |
| 搜索解析 | `service/parser/SearchParser.java` | `findList()` |
| URL 模板 / `;` 段 | `service/parser/HttpParser.java` | `parsePageClassUrl()` / `getFirstPageUrl()` |
| JS 引擎核心 | `service/parser/JSEngine.java` | `runScript()` / `getFunctionStr()` / `parseHome()` |
| 结果回传 | `service/parser/JSEngine.java` | `callbackHomeResult()` / `setResult()` |
| 点击分发 | `ui/detail/DetailUIHelper.java` | `dealUrlSimply()` |
| 内部路由 | `ui/home/model/RouteBlocker.java` | `isRoute()` |
| tag 白名单 | `ui/browser/model/UrlDetector.java` | `clearTag()` |
| 媒体判定 | `ui/browser/model/UrlDetector.java` | `getMediaType()` |
| 视图分派 | `ui/home/ArticleListAdapter.java` | `getItemViewType()` / `onCreateViewHolder()` |
| col_type 参数 | `constants/ArticleColTypeEnum.java` | 枚举构造器 |
| 线程与票据 | `ui/home/model/ArticleListModel.java` | `process()` / `WrapBaseCallback` |
| 打包/解包 | `utils/AutoImportHelper.java` + `ShareRuleUtil` | `checkAutoText()` / `shareRuleByZip()` |

---

## 4. 术语来源标注约定

`docs/` 中的结论按三种可信度标注：

| 标记 | 含义 | 处理方式 |
|---|---|---|
| （无标记） | 源码直证，附类名 + 行号 | 可直接依赖 |
| **推断** | 依据间接证据（如参数装配顺序） | 已在正文说明推理链 |
| **待验证** | 静态代码无法确认（如运行时行为、平台差异） | 已在 `docs/10` §5 汇总 |

这条约定的目的：**让你知道哪些可以直接信，哪些需要自己验一遍。**
