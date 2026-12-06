# 贡献指南

感谢你的兴趣。本仓库是一份**逆向工程规格文档**，因此贡献方式与普通代码项目略有不同。

---

## 最重要的一条：来源可验证

任何对 `docs/` 的修改，必须能回答「**这个结论从哪来**」。

### 结论分级

新增或修改结论时，请使用以下三种标记之一：

| 标记 | 何时使用 | 要求 |
|---|---|---|
| （无标记） | 源码直证 | 必须给出**类名 + 方法名 + 行号** |
| **推断** | 依据间接证据（如参数装配顺序反推语义） | 必须写出推理链 |
| **待验证** | 静态代码无法确认（运行时行为、平台差异） | 必须说明验证方法 |

**没有来源的断言会被拒绝**，即使它「看起来对」。

### 反例

```markdown
❌ col_type 缺省时回落到 text_1
   （错误：源码是 movie_3，见 docs/00 §7 注 1）

❌ JSEngine 大概有一百多个 API
   （错误：必须给出精确数字与统计方法）

✅ 官方 APK 的 JSEngine 有 159 个 @JSAnnotation 方法（注册表与它逐条一致；改造包的 169 个里多出的 10 个已移出主数据）
   （`getFunctionStr` 扫描；3 个方法用全限定注解，见 docs/05 §0）
```

---

### 复刻目标与两个 APK

**复刻目标是官方 APK**（用户 2026-12-06 拍板：全部功能按官方包对齐；改造包新加的东西不适配，只作参考）。

| | 官方 | 改造包（仅参考） |
|---|---|---|
| 文件 | `海阔视界_V8.83_C5598_db53-64位.apk`（sha256 与解析结果在 `data/official-apk.json`） | `海阔视界 Safe_hiker-8.83.apk`（`8.83-safe10`，`data/modified-apk.json`） |
| JS API | 159 个，注册表与它逐条一致 | 169 个，多出的 10 个在 `data/modified-only-apis.json` |
| 内置脚本 | 原件（`data/builtin-scripts.json`） | 被注入补丁，不要用 |
| `h5`、4 个 kit、`/safeEval`、MCP、远程调试桥 | 没有 | 有，不在复刻范围 |

仓库里的 `海阔/_x_core/` 提取包来自改造包：它是**唯一可读的反编译源码**，注册表的行号指它；159 个 API 的方法体里 158 个官方与改造包逐指令相同，所以语义核对以它为准。被改造包改过的 `fetchCodeByWebView` 和 11 处下游（`getCookie`、`fetch` 的客户端、`hiker://assets/`、m3u8 去广告……）已按官方 APK 的 dex 指令改正，对照在 [`docs/12`](docs/12-宿主子系统官方核对.md) 与 `data/modified-apk.json` 的 `strictDiff`；提取包里写着 `Method not decompiled` 的方法不要靠推断，读官方 dex。引用数量时用官方口径：159 个 API、175 个可见名。想加回改造包的东西，先问用户，再改 `data/`。

## 可以贡献什么

### 1. 修正错误（最有价值）

发现文档与源码不一致时，请附：
- 原文位置（文件 + 章节）
- 源码证据（类名 + 行号 + 代码片段）
- 正确表述

### 2. 补充「待验证」项

`docs/10-可复刻性自检.md` §5 列出了 7 项静态分析无法确认的内容。如果你有真机环境，欢迎补充实测结果。

### 3. 新增平台映射

`docs/04-渲染协议.md` §7 目前给出 Flutter / Web 的映射示例。欢迎补充 iOS / Rust / Compose 的实现要点。

### 4. 完善校验器

`tools/check_invariants.py` 欢迎新增检查项，要求：
- 每条新检查都有对应真实失败案例
- FAIL 与 WARN 分级明确（不要把「不确定」判成 FAIL）
- 在 `tools/` 里补充正反例

### 5. 修正失效链接

`reference/README.md` 收录了外部资源。链接失效时欢迎更新。

---

## 不要提交什么

以下内容**禁止**进入仓库（`.gitignore` 已排除，但请勿用 `--force` 绕过）：

| 内容 | 原因 |
|---|---|
| 海阔视界 APK | 第三方专有软件 |
| APK 反编译产物（`.java` / `.smali` / `res/` / `assets/`） | 衍生复制 |
| 第三方规则文件（`.hiker` / `.hk小程序.zip` / 合集） | 规则作者著作权 |
| `hiker.db` 或用户数据 | 隐私 |
| 抓取到的站点头像/海报/视频 | 版权 |

详见 [`NOTICE.md`](NOTICE.md)。

---

## 提交流程

```bash
# 1. 分支
git checkout -b fix/col-type-fallback

# 2. 修改
# ...编辑文档...

# 3. 自检（重要）
python -I tools/check_invariants.py tools/sample-valid.json
python -I tools/check_invariants.py tools/sample-invalid.json

# 4. 提交
git add -A
git commit -m "fix(docs): col_type 兜底应为 movie_3 而非 text_1

源码依据：
- HomeParser.java:83 → ArticleColTypeEnum.MOVIE_3
- JsEngineBridge\$1.onSuccess:73 → MOVIE_3

原表述见 docs/00 §7 注 1 的勘误段落。"

# 5. 推送并发起 PR
git push -u origin fix/col-type-fallback
```

### 提交信息约定

```
<type>(<scope>): <subject>

<body: 为什么改、证据是什么>
```

| type | 用途 |
|---|---|
| `fix` | 修正错误结论 |
| `docs` | 补充/重写文档 |
| `feat` | 新增工具或脚本 |
| `test` | 补充测试用例 |
| `refactor` | 重组结构（不改变结论） |

---

## 文档写作约定

### 中文优先

本项目的主要读者是中文使用者。技术名词保留英文（`col_type` / `find_rule` / `extra`），不要翻译成中文别名。

### 表格优先

对比性内容用表格，不要用段落罗列。

### 每条不变量都要有「违反后果」

```markdown
| # | 不变量 | 违反后果 |
|---|---|---|
| 1 | `pages` 是 JSON 字符串 | 子页面全部失效 |
```

只说「应该这样」而不说「不这样会怎样」，对读者没有约束力。

### 代码块标注语言

```markdown
✅ ```js
✅ ```java
✅ ```bash
❌ ```   （无语言标注）
```

---

### 锚点是 ID，别的仓库在用

生成块里的逐条锚点是跨仓库链接的目标：移植项目用 `…/blob/main/docs/<文件>#<锚点>` 直接指到某一条 API、某一条不变量、某一个 col_type。
完整的锚点清单在 [`docs/README.md`](docs/README.md)「ID 与术语」。所以：

- **不改** Java 名、`INV-*`、`G*`、`ASM-*`、col_type 的 code、内置脚本的成员名与导出名；
- 确有必要改时，在提交信息里写明「锚点变更」及新旧对照，让下游能跟着改；新增条目不受此限；
- 生成块里的锚点由 `tools/gen_spec_data.py` / `tools/gen_api_doc.py` 产出，不要手改生成块；`$` 工具的成员用 `js-<成员名>`，`plugin.js` 的导出用 `plugin-<导出名>`；
- `tools/check_spec.py` 会核对每个 ID 都有对应的锚点。

## 校对清单

提交前自查：

- [ ] 新增结论有来源标注（类名 + 行号 / 推断说明 / 待验证方法）
- [ ] 数字与 `docs/README.md` 的总表一致（159 API / 57 col_type / 17 不变量）
- [ ] 交叉引用的文档路径存在
- [ ] 没有提交被 `.gitignore` 排除的内容
- [ ] 代码块有语言标注
- [ ] 中英文混排时，中文与英文之间留空格

---

## 本地复现 CI

GitHub Actions 需要可用的计费额度。若 Actions 不可用，可本地逐条跑：

```bash
# job 1: 不变量
python -I tools/check_invariants.py tools/sample-valid.json   # 期望 exit 0
python -I tools/check_invariants.py tools/sample-invalid.json # 期望 exit 1

# job 2: 数据一致性
python -I -c "
import json
r=json.load(open('data/api-registry.json',encoding='utf-8'))
assert len(r)==159
print('OK')
"

# job 3: 规格一致性（数据完整性 + 生成物是否最新 + 链接锚点 + 章节引用 + 索引收录）
python -I tools/check_spec.py            # 期望 exit 0

# job 4: 相对链接（只查 git 跟踪的 md；与 check_spec 的链接检查互补，这里不解析锚点）
git config core.quotepath false
python -I - <<'PY'
import re,subprocess,pathlib,sys
tracked=[t for t in subprocess.run(['git','ls-files','*.md'],capture_output=True,
         text=True,encoding='utf-8').stdout.splitlines() if t.strip()]
bad=[]
for t in tracked:
    f=pathlib.Path(t)
    for m in re.finditer(r'\[([^\]]*)\]\(([^)]+)\)', f.read_text(encoding='utf-8',errors='replace')):
        ref=m.group(2).split('#')[0].strip()
        if ref and not ref.startswith(('http://','https://','mailto:')) and not (f.parent/ref).resolve().exists():
            bad.append('%s -> %s'%(t,ref))
print('BROKEN:', bad if bad else 'none'); sys.exit(1 if bad else 0)
PY

# job 5: 专有物
git ls-files | grep -Ei '\.(apk|aab|dex|smali|jar)$' && echo "FAIL" || echo "OK"
```

> 改过 `data/` 里的 JSON 之后，先跑 `python -I tools/gen_api_doc.py` 和 `python -I tools/gen_spec_data.py` 重新生成文档，再跑 `check_spec.py`。
> 新增 `docs/`、`data/`、`tools/` 下的文件时，记得登记到 [`docs/README.md`](docs/README.md) 的文档地图，否则 `check_spec.py` 会报「没有收录」。

> Windows 下若遇到 `UnicodeEncodeError`，先 `set PYTHONIOENCODING=utf-8`。

---

## 行为准则

- 对事不对人。指出错误时聚焦证据，不评价作者。
- 不讨论下游用途（如抓取哪些网站）。本仓库只讨论引擎机制。
- 不要求维护者提供反编译产物。请自行获取并核对。

---

## 联系方式

- 发现问题：提 Issue（附源码证据）
- 安全/法律问题：见 [`NOTICE.md`](NOTICE.md) §末尾
