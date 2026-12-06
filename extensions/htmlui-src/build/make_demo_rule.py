#!/usr/bin/env python3
import json
from pathlib import Path
p = Path(__file__).resolve().parent
js = """js:
var items = [
  {title:'HTML UI 0.2 · 预览版', desc:'内置离线演示 + 外部 JS 测试。queued 只代表已排队，不代表页面已显示或播放成功。', col_type:'rich_text'},
  {title:'打开内置 HTML 演示', col_type:'text_center_1', url:$('hiker://empty').lazyRule(function(){
    try { if(typeof h5==='undefined'||typeof h5.htmlDemo==='undefined')return 'toast://请先安装 HTML UI 0.2 预览 APK'; return String(h5.htmlDemo()); }
    catch(e){return 'toast://HTML演示入口不可用';}
  })},
  {title:'外部 JS 测试（需联网）', col_type:'text_center_1', url:$('hiker://empty').lazyRule(function(){
    try {
      if(typeof h5==='undefined'||typeof h5.html==='undefined')return 'toast://请先安装 HTML UI 0.2 预览 APK';
      var css='body{font:16px/1.6 system-ui;margin:0;padding:24px;background:#0f172a;color:#e2e8f0}h1{font-size:20px;margin:0 0 12px}.ok{color:#4ade80}.bad{color:#f87171}code{background:#1e293b;padding:2px 6px;border-radius:4px}p{margin:8px 0}';
      var html='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>外部 JS 测试</title><style>'+css+'</style></head><body>'
        +'<h1>外部 JS + 内联 JS</h1><p id="msg">加载中…</p>'
        +'<script>document.getElementById("msg").textContent="① 内联 script 已执行（nonce 生效）";<'+'/script>'
        +'<script src="https://cdn.staticfile.org/lodash.js/4.17.21/lodash.min.js"><'+'/script>'
        +'<script src="https://cdn.jsdelivr.net/npm/lodash@4.17.21/lodash.min.js"><'+'/script>'
        +'<script>var m=document.getElementById("msg");var ok=window._&&_.VERSION;m.innerHTML=ok?"<span class=\\'ok\\'>② lodash "+_.VERSION+" 加载成功</span><br>chunk([1,2,3,4],2) = <code>"+JSON.stringify(_.chunk([1,2,3,4],2))+"</code>":"<span class=\\'bad\\'>② 外部脚本未执行（离线或被拦截）</span>";<'+'/script>'
        +'</body></html>';
      return h5.html(JSON.stringify({ruleId:'htmlui-ext-js',html:html,remoteScripts:['https://cdn.staticfile.org','https://cdn.jsdelivr.net']}));
    } catch(e) { return 'toast://外部脚本测试失败'; }
  })},
  {title:'查看入口状态', col_type:'text_center_1', url:$('hiker://empty').lazyRule(function(){
    try {var e=String(h5.htmlError());return 'toast://'+String(h5.htmlVersion())+(e?' · '+e:' · 未记录入口错误（不表示显示成功）');}
    catch(e){return 'toast://HTML UI 入口未安装';}
  })}
];
setResult(items);
"""
rule = {'title': 'HTML UI 0.2 预览演示', 'type': 'video', 'author': 'HTML UI Preview', 'version': 2,
        'url': 'hiker://empty', 'col_type': 'text_center_1', 'find_rule': js, 'search_url': '', 'searchFind': '',
        'detail_find_rule': '', 'group': 'HTML UI 预览', 'preRule': '', 'ua': '', 'pages': '[]'}
(p / 'html-ui-demo.hiker').write_text(json.dumps(rule, ensure_ascii=False, indent=2) + '\n')
(p / 'html-ui-demo-rule.js').write_text(js + '\n')
print(p / 'html-ui-demo.hiker')
