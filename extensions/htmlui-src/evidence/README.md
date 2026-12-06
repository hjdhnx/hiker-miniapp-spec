# evidence（反编译证据）说明

本包**不附带**基线 App 的反编译源码，只保留这份说明。运行时里所有 `Class.forName` / `getMethod` 的目标，都是先在基线 APK 的 DEX 里确认过签名才写进代码的，原始反编译片段留在 VPS 工程：

```
/root/rev/work/html-ui-v1/evidence/
├── ActivityManager.java       ← com.example.hikerview.ui.ActivityManager（getInstance/getCurrentActivity）
├── ArticleListModel.java      ← 列表点击/导航链路（hiker://empty 被消费的位置）
├── DetailUIHelper.java        ← dealUrlSimply 对精确 "hiker://empty" 返回 true
├── PlayerChooser.java         ← startPlayer(Context,String,String) 存在性
├── HttpParser.java            ← 宿主网络实现参考
└── RouteBlocker.java          ← 路由拦截参考
```

对应到代码里的三处反射：

| 代码位置 | 反射目标 | 证据 |
|---|---|---|
| `HtmlUi.currentActivity()` | `ActivityManager.getInstance().getCurrentActivity()` | `evidence/ActivityManager.java` |
| `HtmlUi.play()` | `PlayerChooser.startPlayer(Context,String,String)` | `evidence/PlayerChooser.java` |
| `HtmlPageDialog.installSecureBridge()` | `androidx.webkit.WebViewCompat.addWebMessageListener` + `WebViewFeature.isFeatureSupported("WEB_MESSAGE_LISTENER")` | 包内自带 androidx.webkit（已用 baksmali 确认 4 参重载与特性常量） |

`hiker://empty` 为什么可以当返回值：`DetailUIHelper.dealUrlSimply` 对精确匹配 `hiker://empty` 直接 `return true`（消费式 no-op），`ArticleListFragment.clickItem` 在导航前调用它。所以 `h5.html()` 返回这个串不会新开空 Activity。
