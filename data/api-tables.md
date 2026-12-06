# JS API 注册表（自动生成）

> 由 `tools/parse_jsengine.py` 从反编译的 `JSEngine.java` 提取，`tools/gen_api_doc.py` 渲染。
> 共 **169** 个注册方法 / **168** 个不重复 JS 名。

> 参数列只列**用户可见**参数（已剔除隐形注入）。`=x` 表示默认值。

## 返回类型分布

| ReturnType | 数量 |
|---|---|
| `VOID` | 66 |
| `STRING` | 65 |
| `JSON` | 15 |
| `OBJECT` | 10 |
| `BOOL` | 9 |
| `Num` | 4 |

## 1. 结果回传（9）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `error` | setError | o | VOID | 1834 |
| `getCode` | getResCode | — | STRING | 914 |
| `setHomeResult` | — | o | VOID | 1538 |
| `setLastChapterResult` | — | o | VOID | 1501 |
| `setLastChapterRule` | — | rule | VOID | 2691 |
| `setPreResult` | — | o | VOID | 1506 |
| `setResult` | — | o | VOID | 1514 |
| `setSearchResult` | — | o | VOID | 1547 |
| `setStrResult` | — | o | VOID | 1453 |

## 2. 网络请求（20）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `bf` | batchFetch | params, threadNum | JSON | 1994 |
| `buildUrl` | — | arg0, arg1 | STRING | 2355 |
| `ewr` | executeWebRule | url, rule, options | STRING | 2454 |
| `fc` | fetchCache | c, h, options, v=0 | STRING | 3238 |
| `fcbw` | fetchCodeByWebView | url, options | STRING | 298 |
| `fetch` | — | url, options | STRING | 2379 |
| `fetchCookie` | — | url, options | STRING | 2411 |
| `fetchPC` | — | url, options | STRING | 2246 |
| `fetchViaX5` | — | url, options | STRING | 303 |
| `getFetchViaX5Error` | — | — | STRING | 327 |
| `getIP` | — | — | STRING | 3252 |
| `getX5PageHtml` | — | — | STRING | 336 |
| `ipping` | — | ip, h=3000 | BOOL | 3601 |
| `isShorthand` | — | u | BOOL | 4124 |
| `joinUrl` | — | o1, o2 | STRING | 2774 |
| `post` | — | arg0, arg1, arg2 | STRING | 2340 |
| `postPC` | — | arg0, arg1, arg2 | STRING | 2350 |
| `postRequest` | — | arg0, arg1, arg2 | STRING | 2345 |
| `request` | — | url, options | STRING | 2241 |
| `startProxyServer` | — | js | STRING | 3568 |

## 3. DOM解析（11）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `_findItem` | — | o | JSON | 1669 |
| `_findItemsByCls` | — | o | JSON | 1682 |
| `_pd` | — | o1, o2, o3 | STRING | 2740 |
| `_pdfa` | — | o1, o2 | JSON | 2751 |
| `_pdfh` | — | o1, o2 | STRING | 2733 |
| `_pdfl` | — | o1, o2, o3, o4, o5 | JSON | 2761 |
| `pd` | parseDom | o1, o2 | STRING | 2723 |
| `pdfa` | parseDomForArray | o1, o2 | JSON | 2713 |
| `pdfh` | parseDomForHtml | o1, o2 | STRING | 2706 |
| `xpa` | xpathArray | html, exp | JSON | 3400 |
| `xpath` | — | html, exp, type=string | OBJECT | 3379 |

## 4. 存储变量（20）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `addItemAfter` | — | id, o | VOID | 1584 |
| `addItemBefore` | — | id, o | VOID | 1589 |
| `cacheCode0` | — | code | VOID | 3439 |
| `clearItem` | — | key | VOID | 2882 |
| `clearMyVar` | — | o | VOID | 1019 |
| `clearPublicItem` | — | key | VOID | 2939 |
| `clearVar` | — | o | VOID | 1054 |
| `deleteItem` | — | o | VOID | 1627 |
| `deleteItemByCls` | — | o | VOID | 1658 |
| `getItem` | — | key, def | STRING | 2864 |
| `getMyVar` | — | o, defaultVal | STRING | 979 |
| `getPublicItem` | — | key, v | STRING | 2921 |
| `getVar` | — | o, defaultVal | STRING | 950 |
| `listMyVarKeys` | — | — | JSON | 998 |
| `putMyVar` | — | o, o2 | VOID | 989 |
| `putVar` | — | o, o2 | VOID | 1039 |
| `putVar2` | — | o1, o2 | VOID | 1077 |
| `setItem` | — | key, v | VOID | 2900 |
| `setPublicItem` | — | key, v | VOID | 2905 |
| `updateItem` | — | id, o | VOID | 1556 |

## 5. 文件（19）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `closeMe` | — | obj | VOID | 2400 |
| `copyFiles` | — | p, p2 | Num | 4017 |
| `createQRCode` | — | text, arg1 | VOID | 3831 |
| `createQRCodeToFile` | — | text | STRING | 3883 |
| `decodeImg` | — | t | STRING | 293 |
| `deleteFile` | — | filePath | VOID | 2585 |
| `downloadFile` | — | u, p, headers | VOID | 3012 |
| `exist` | fileExist | path | BOOL | 1926 |
| `getPath` | — | filePath | STRING | 2554 |
| `hjImgBatchLoad` | — | u, r | STRING | 345 |
| `hjImgCacheHit` | — | u | STRING | 358 |
| `hjImgDecode` | — | t | STRING | 367 |
| `hjImgLoad` | — | u, r | STRING | 372 |
| `loadImg` | — | u, r | STRING | 385 |
| `readFile` | — | filePath, mode=1 | STRING | 2576 |
| `saveFile` | — | filePath, content, mode=1 | VOID | 2566 |
| `saveImage` | — | url, path | VOID | 1915 |
| `writeFile` | — | filePath, content, mode=1 | VOID | 2539 |
| `writeHexFile` | — | filePath, content | VOID | 2544 |

## 6. UI交互（53）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `back` | — | refreshPage | VOID | 1438 |
| `backToHome` | — | — | VOID | 1444 |
| `checkPrivacyPassword` | — | p | BOOL | 3630 |
| `confirm` | — | ev | VOID | 2161 |
| `copy` | — | o | VOID | 1904 |
| `getAppVersion` | — | — | Num | 2983 |
| `getColTypes` | — | — | JSON | 2994 |
| `getCpuAbi` | — | — | STRING | 3446 |
| `getCurrentActivity` | — | — | OBJECT | 3949 |
| `getEpubChapters` | — | path | JSON | 3474 |
| `getEpubContent0` | — | path, url | STRING | 3479 |
| `getEpubMetadata` | — | path | JSON | 3485 |
| `getHome` | — | url | STRING | 3414 |
| `getHomeSub` | — | — | JSON | 2813 |
| `getJsLazyPlugin` | — | — | STRING | 942 |
| `getJsPlugin` | — | — | STRING | 934 |
| `getLastRules` | — | c | JSON | 2837 |
| `getPageTitle` | — | — | STRING | 2681 |
| `getParam` | — | key, defaultValue | STRING | 924 |
| `getPastes` | — | — | JSON | 2818 |
| `getPrivacyPasswordLen` | — | — | Num | 3621 |
| `getRuleCount` | — | — | STRING | 2859 |
| `getSearchMode` | — | — | Num | 3451 |
| `getUaObject` | — | — | STRING | 2784 |
| `getUrl` | — | — | STRING | 919 |
| `hasHomeSub` | — | url | BOOL | 2792 |
| `hideLoading` | — | — | VOID | 1072 |
| `isLogin` | — | — | BOOL | 2999 |
| `listen` | addListener | event, listener | VOID | 1525 |
| `log` | — | o | VOID | 1475 |
| `openAppIntent` | — | p, a, param | BOOL | 3760 |
| `parsePaste` | — | url | STRING | 2823 |
| `publishRule` | — | c | VOID | 3741 |
| `refresh` | refreshPage | scrollTop | VOID | 1419 |
| `refresh` | setPageReverse | reverse | VOID | 3735 |
| `refreshReadData` | — | p | VOID | 4053 |
| `refreshVideoSource` | — | url, headers | VOID | 1401 |
| `refreshVideoUrl` | — | c, r | VOID | 3719 |
| `refreshX5Desc` | — | desc | VOID | 1414 |
| `refreshX5WebView` | — | url | VOID | 1396 |
| `registerTask` | — | id, time=10000, js | VOID | 3535 |
| `searchContains` | — | text, key, ignoreCase | BOOL | 3468 |
| `setPageParams` | — | t | VOID | 2696 |
| `setPagePicUrl` | — | title | VOID | 2686 |
| `setPageTitle` | — | title | VOID | 2676 |
| `setSearchMode` | — | mode=0 | VOID | 3456 |
| `shareDirectory` | — | p, p2 | VOID | 3966 |
| `sharePaste` | — | content, paste | STRING | 2828 |
| `showLoading` | — | o | VOID | 1062 |
| `showSelectOptions` | — | ev | VOID | 2171 |
| `startQRScanPage` | — | — | VOID | 3908 |
| `toast` | — | str | VOID | 1427 |
| `unRegisterTask` | — | id | VOID | 3559 |

## 7. 加密编码（14）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `aesDecode` | — | o1, o2 | STRING | 1143 |
| `aesEncode` | — | o1, o2 | STRING | 1165 |
| `base64Decode` | — | o1 | STRING | 1125 |
| `base64Encode` | — | o1 | STRING | 1134 |
| `decodeStr` | — | o1, o2=UTF-8 | STRING | 1093 |
| `encodeStr` | — | o1, o2=UTF-8 | STRING | 1109 |
| `getCryptoJS` | — | — | STRING | 1156 |
| `hexToBase64` | — | c | STRING | 3184 |
| `hexToBytes` | — | c | OBJECT | 3176 |
| `justTestSign` | — | appId, devId, userId | STRING | 3516 |
| `md5` | — | c | STRING | 3369 |
| `rsaDecrypt` | — | encryptBase64Data, key, options | STRING | 1291 |
| `rsaEncrypt` | — | data, key, options | STRING | 1182 |
| `toCorrectJSONString` | — | text | STRING | 3933 |

## 8. 媒体（7）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `bcm` | batchCacheM3u8 | params | JSON | 2326 |
| `cacheM3u8` | — | url, options, fileName=a | STRING | 2312 |
| `fixM3u8` | — | url, content | STRING | 2321 |
| `initChaquopy` | — | u | VOID | 4101 |
| `isVideoOrMusic` | — | u | BOOL | 4093 |
| `png2Ts` | — | c, headers | VOID | 3694 |
| `proxyClearM3u8` | — | u, h, r | STRING | 4061 |

## 9. 模块加载（9）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `be` | batchExecute | tasks, listener0, success=0 | VOID | 2027 |
| `evalPrivateJS` | — | c | OBJECT | 3168 |
| `findJavaClass` | — | p, c, so | OBJECT | 3103 |
| `getPrivateJS` | — | c | STRING | 3374 |
| `loadJavaClass` | — | p, c, so | OBJECT | 3076 |
| `rc` | requireCache | c, h, options, v=0 | OBJECT | 3208 |
| `require` | — | c, options, v=0 | OBJECT | 3193 |
| `requireDownload` | — | u, p, headers | VOID | 3004 |
| `syncExecute` | — | task | OBJECT | 2007 |

## 10. 系统集成（5）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `addWebProxyRule` | — | c | VOID | 3667 |
| `buildWebDav` | — | url, user, pwd | OBJECT | 3426 |
| `refreshWebProxyRule` | — | — | VOID | 3689 |
| `registerDNS` | — | options | VOID | 3494 |
| `removeWebProxyRule` | — | c | VOID | 3680 |

## 11. 其他（2）

| JS 名 | Java 方法 | 可见参数 | 返回 | 行号 |
|---|---|---|---|---|
| `deleteCache` | — | c=-1 | VOID | 3198 |
| `getCookie` | — | o | STRING | 974 |
