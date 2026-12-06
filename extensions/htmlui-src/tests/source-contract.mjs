#!/usr/bin/env node
/* 静态合同检查：读取真实源码，不构造 Android/WebView 桩，不代表真机验收。 */
import fs from 'node:fs';
import path from 'node:path';
const project=path.resolve(process.argv[2]||path.join(import.meta.dirname||path.dirname(new URL(import.meta.url).pathname),'..','..'));
const dir=path.join(project,'src/com/juyue/htmlui');
const names=['HtmlPageDialog.java','HtmlUi.java'];
const results=[];
function record(name,status,detail){results.push({name,status,detail});}
function check(name,condition,detail){record(name,condition?'PASS':'FAIL',detail);}
const sources={};
for(const name of names){const file=path.join(dir,name);if(fs.existsSync(file))sources[name]=fs.readFileSync(file,'utf8');else record(name+' 已生成','MISSING',file);}
const s=sources['HtmlPageDialog.java'];
if(s){
  check('系统 WebView 和 Dialog',/extends\s+Dialog/.test(s)&&/new\s+WebView\s*\(/.test(s),'源代码结构检查');
  check('JavaScript 启用',/setJavaScriptEnabled\(true\)/.test(s),'多文件脚本需要 JS');
  check('禁用 file/content 访问',/setAllowFileAccess\(false\)/.test(s)&&/setAllowContentAccess\(false\)/.test(s),'静态检查非资源读取实测');
  check('禁用 file URL 跨域',/setAllowFileAccessFromFileURLs\(false\)/.test(s)&&/setAllowUniversalAccessFromFileURLs\(false\)/.test(s),'不得为外部 JS 打开 file 万能访问');
  check('不降级 addJavascriptInterface',!/(?:web|webView)\.addJavascriptInterface\s*\(/.test(s),'注释可提及旧接口，不能实际调用');
  check('安全消息桥',/addWebMessageListener/.test(s)&&/WEB_MESSAGE_LISTENER/.test(s),'要求能力检查');
  check('桥接 isMainFrame 参数位置正确',/mainFrame\s*=\s*Boolean\.TRUE\.equals\(args\[3\]\)/.test(s)||/boolean\s+isMainFrame/.test(s),'标准 onPostMessage 参数下标 3；args[2] 为 sourceOrigin；不认识的实现需人工审阅');
  check('桥接允许来源未传 JSONArray',!/origins\s*=\s*new JSONArray\(\)[\s\S]{0,150}add\.invoke\(null,web,"[^"]+",origins,proxy\)/.test(s),'反射参数必须匹配 Set<String>；检查最初实现的已知错误');
  check('本地文件 canonical 限定',/getCanonicalFile\(\)/.test(s)&&/startsWith\(r\+File\.separator\)/.test(s),'需配合设备的 ../、编码与 symlink 实测');
  check('JS MIME',/application\/javascript/.test(s),'资源实际响应尚需 WebView 测试');
  check('CSS MIME',/text\/css/.test(s),'资源实际响应尚需 WebView 测试');
  check('明确 UTF-8',/UTF-8/.test(s),'中文页面编码');
  check('JSON 序列化注入数据',/JSONObject\.quote\(|\.toString\(\)/.test(s),'宽松结构检查；恶意载荷仍需实际脚本/设备测试');
  check('具备 SDK ready 合同实现',/ready\s*[:=(]/.test(s),'不是仅 message type 的占位处理');
  check('具备 SDK ui.setTitle',/setTitle\s*[:=(]/.test(s),'须存在 JS SDK 导出；不接受只有 Java setTitle 调用');
  check('具备 SDK navigation.back',/navigation\s*[:=]/.test(s)&&/back\s*[:=(]/.test(s),'不等于 Android onBackPressed');
  check('具备 SDK storage get/set/remove',/storage\s*[:=]/.test(s)&&/storage\.get/.test(s)&&/storage\.set/.test(s)&&/storage\.remove/.test(s),'需后续以真实调用确认返回 Promise/类型');
  check('销毁 WebView',/web\.destroy\(\)/.test(s),'只检查销毁调用存在');
  record('远程资源策略','REVIEW','必须实测 HTTPS origin 声明、同源多个路径、非法 HTTP/通配符/端口、重定向；仅 CSP 文本无法证明拦截安全');
  record('注入与路径边界','REVIEW','待真机执行 tests/DEVICE-ACCEPTANCE.md；本脚本不伪造宿主运行结果');
}
const ui=sources['HtmlUi.java'];
if(ui){check('入口委托 HtmlPageDialog',/HtmlPageDialog/.test(ui),'实际源码');check('入口配置解析或转交',/JSONObject|configJson|config/.test(ui),'兼容反射委托，签名仍须人工确认');}
const report={suite:'actual Java source static contract',project,classification:'STATIC_ONLY_NOT_ANDROID_RUNTIME',counts:{pass:results.filter(x=>x.status==='PASS').length,fail:results.filter(x=>x.status==='FAIL').length,missing:results.filter(x=>x.status==='MISSING').length,review:results.filter(x=>x.status==='REVIEW').length},results};
console.log(JSON.stringify(report,null,2));
process.exitCode=report.counts.fail?1:report.counts.missing?2:0;
