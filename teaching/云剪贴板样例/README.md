# 云剪贴板样例（教科书 · 第 2 号）

> **这是什么**：一条**真实**云剪贴板口令的完整解码样本，用来做回归。`parsePaste` 实现对了，就能从这条口令一路解到规则 JSON。
>
> **来源**：用户 2026-12-07 提供。服务端 `pasteme.tyrantg.com` 当日实测可用。

## 一、这条口令

```
云6oooole/xxxxxx/qx8uq1m5anulgolq
```

这是「云剪贴板6」（`BailanImporter`）的地址形态。**不是**给人看的短链——它是把域名做了替换的伪装形态。

## 二、解码链路（四步）

```
① 云6oooole/xxxxxx/qx8uq1m5anulgolq
     replace("云6oooole", "https://pasteme.tyrantg.com")   →  …/xxxxxx/qx8uq1m5anulgolq
     replace("/xxxxxx/", "/api/getContent/")                →  …/api/getContent/qx8uq1m5anulgolq
② GET  https://pasteme.tyrantg.com/api/getContent/qx8uq1m5anulgolq
     Referer: https://pasteme.tyrantg.com/
     → 200  {"return_code":0,"result_code":"SUCCESS","data":"<口令文本>"}
③ data 就是完整口令：
     海阔视界规则分享，当前分享的是：小程序，……￥home_rule_v2￥base64://@道长壁纸@<base64>
④ 取 @ 第 3 段 base64 → 解码 → 1326 字节规则 JSON
```

④ 的解码规则见 [`docs/07` §1.4](../../docs/07-分发与打包格式.md)；②③ 的完整说明见 [`docs/07` §5.5](../../docs/07-分发与打包格式.md)。

## 三、文件

| 文件 | 内容 |
|---|---|
| `道长壁纸.command.txt` | 第 ③ 步取回的**口令原文**（1915 字节） |
| `道长壁纸.decoded.json` | 结构化记录：请求、信封、`typeKey`、`title`、解码后的规则、两处 sha256 |

`道长壁纸.decoded.json` 的 `rule` 字段就是最终产物（27 个字段、1321 字节）：

```json
{"title":"道长壁纸","author":"道长","type":"picture","col_type":"pic_2_card",
 "url":"hiker://empty##fyarea/home.txt#mode=fyclass", …}
```

## 四、回归断言

对任何兼容实现，用这条口令跑一遍应该得到：

- [ ] `canParse("云6oooole/xxxxxx/qx8uq1m5anulgolq")` 为真（且是 `云剪贴板6` / `BailanImporter` 认的）
- [ ] `parsePaste(...)` 返回的字符串**等于** `道长壁纸.command.txt` 的内容（逐字节）
- [ ] 该返回值的 `split("￥")` 是 3 段，`[1] == "home_rule_v2"`
- [ ] 取 `@` 第 3 段 base64 解码后是合法 JSON，且 `title == "道长壁纸"`
- [ ] 解码结果的字段集与 `道长壁纸.decoded.json` 的 `rule` 一致

**不要**断言 `sha256(command)`——服务端返回的文本可能带换行差异。断言 `rule` 的字段与 `title` 即可。

## 五、这条样例覆盖了什么

| 机制 | 覆盖 |
|---|---|
| 地址伪装（`云6oooole` → 真域名） | ✅ |
| 非 JSON 信封（`{return_code, result_code, data}`） | ✅ |
| `Referer` 校验 | ✅ |
| 口令三段结构（`前缀 ￥ typeKey ￥ payload`） | ✅ |
| `home_rule_v2` 的 `base64://@标题@<b64>` | ✅ |
| 口令 → 规则 JSON 的完整转换 | ✅ |

**没覆盖**：上传（`sharePaste`）、多口令识别、其他八家的协议。这些要另外造样例。
