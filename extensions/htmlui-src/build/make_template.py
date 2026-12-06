#!/usr/bin/env python3
"""生成可导入的「HTML UI 自定义界面」模板规则（0.2）。"""
import json

CSS = ("body{margin:0;font:16px/1.6 system-ui,-apple-system,'PingFang SC',sans-serif;"
       "background:radial-gradient(1200px 600px at 10% -10%,#1d3a7a55,transparent),#0b1020;color:#e8eefc;padding:20px 16px 40px}"
       "*{box-sizing:border-box}h1{margin:0 0 6px;font-size:22px}header p{margin:0;color:#9fb0d0;font-size:13px}"
       ".hero{margin:16px 0;padding:18px;border-radius:18px;background:linear-gradient(135deg,#2b6cff,#8b5cf6);box-shadow:0 10px 30px #2b6cff33}"
       ".hero b{font-size:18px}.grid{display:grid;gap:10px}"
       ".card{display:flex;gap:12px;align-items:center;padding:14px;border-radius:14px;background:#151d33;border:1px solid #ffffff12}"
       ".thumb{width:52px;height:52px;border-radius:12px;background:linear-gradient(135deg,#6ea8fe,#a78bfa);flex:0 0 auto}"
       ".card h3{margin:0;font-size:15px}.card p{margin:2px 0 0;font-size:12px;color:#9fb0d0}"
       "button{font:inherit;border:0;border-radius:10px;padding:9px 14px;background:#ffffff14;color:#e8eefc}"
       "button.primary{background:#6ea8fe;color:#06122b;font-weight:600}"
       ".row{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap}#log{margin-top:12px;font-size:12px;color:#9fb0d0;min-height:18px;white-space:pre-wrap}")

def page(title, body, script=""):
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>' + title + '</title><style>' + CSS + '</style></head><body>'
            + body + ('<script>' + script + '</script>' if script else '') + '</body></html>')

P1 = page('自定义 UI 示例',
  '<header><h1>自定义 UI 示例</h1><p>整页 HTML · CSS 渐变 · 内联 JS · 宿主 SDK</p></header>'
  '<section class="hero"><b>这不是 col_type</b><br><span style="font-size:13px;opacity:.9">是真实网页，随你写</span></section>'
  '<div class="grid" id="list"></div>'
  '<div class="row"><button class="primary" id="setTitle">改标题</button><button id="store">存储往返</button><button id="back">关闭</button></div>'
  '<p id="log"></p>',
  "var items=[['渐变卡片','纯 CSS，不用图片'],['本地数据','数组直接渲染'],['宿主能力','hiker.storage / setTitle']];"
  "document.getElementById('list').innerHTML=items.map(function(x){return '<div class=\"card\"><div class=\"thumb\"></div><div><h3>'+x[0]+'</h3><p>'+x[1]+'</p></div></div>';}).join('');"
  "function log(s){document.getElementById('log').textContent=s;}"
  "document.getElementById('setTitle').onclick=function(){if(!window.hiker){log('浏览器预览：无宿主');return;}hiker.ui.setTitle('标题被网页改了').then(function(){log('标题已修改');},function(e){log('失败：'+e.message);});};"
  "document.getElementById('store').onclick=function(){if(!window.hiker){log('浏览器预览：无宿主');return;}var n=Date.now();hiker.storage.set('ping',n).then(function(){return hiker.storage.get('ping');}).then(function(v){log('存储往返 '+(v===n?'OK':'值不一致'));},function(e){log('失败：'+e.message);});};"
  "document.getElementById('back').onclick=function(){if(window.hiker)hiker.navigation.back();};")

P2 = page('外部 JS',
  '<header><h1>外部 JS</h1><p>remoteScripts 声明后，CDN 脚本可直接执行</p></header>'
  '<section class="hero"><b id="ver">正在加载 lodash…</b><br><span style="font-size:13px" id="chunk"></span></section>'
  '<div class="grid"><div class="card"><div class="thumb"></div><div><h3>staticfile 主源</h3><p>失败自动换 jsdelivr</p></div></div></div>'
  '<div class="row"><button class="primary" id="store">存储往返</button><button id="back">关闭</button></div><p id="log"></p>'
  '<script src="https://cdn.staticfile.org/lodash.js/4.17.21/lodash.min.js"></script>'
  '<script src="https://cdn.jsdelivr.net/npm/lodash@4.17.21/lodash.min.js"></script>',
  "function log(s){document.getElementById('log').textContent=s;}"
  "window.addEventListener('load',function(){var v=document.getElementById('ver'),c=document.getElementById('chunk');"
  "if(window._&&_.VERSION){v.textContent='lodash '+_.VERSION+' 已加载';c.textContent='chunk([1,2,3,4],2) = '+JSON.stringify(_.chunk([1,2,3,4],2));}"
  "else{v.textContent='外部脚本没加载成功';}});"
  "document.getElementById('store').onclick=function(){if(!window.hiker){log('浏览器预览：无宿主');return;}hiker.storage.set('k',{a:1}).then(function(){return hiker.storage.get('k');}).then(function(v){log('存储返回：'+JSON.stringify(v));},function(e){log('失败：'+e.message);});};"
  "document.getElementById('back').onclick=function(){if(window.hiker)hiker.navigation.back();};")
P2 = P2.replace('<body>', '<body>', 1)

P3 = page('SDK 能力测试',
  '<header><h1>SDK 能力测试</h1><p>ready / 标题 / 存储 / 返回</p></header>'
  '<div class="grid" id="state"></div>'
  '<div class="row"><button class="primary" id="ready">ready</button><button id="title">setTitle</button><button id="set">storage.set</button><button id="get">storage.get</button><button id="back">back</button></div>'
  '<p id="log">点上面的按钮</p>',
  "var log=function(s){document.getElementById('log').textContent=s;};"
  "document.getElementById('state').innerHTML=(window.hiker?'<div class=\"card\"><div class=\"thumb\"></div><div><h3>宿主已连接</h3><p>window.hiker 可用</p></div></div>':'<div class=\"card\"><div class=\"thumb\"></div><div><h3>无宿主</h3><p>浏览器预览模式</p></div></div>');"
  "document.getElementById('ready').onclick=function(){if(!window.hiker)return log('无宿主');hiker.ready().then(function(){log('ready OK');},function(e){log('ready 失败：'+e.message);});};"
  "document.getElementById('title').onclick=function(){if(!window.hiker)return log('无宿主');hiker.ui.setTitle('SDK 改了标题').then(function(){log('setTitle OK');},function(e){log('失败：'+e.message);});};"
  "document.getElementById('set').onclick=function(){if(!window.hiker)return log('无宿主');hiker.storage.set('t',{n:1}).then(function(){log('set OK');},function(e){log('失败：'+e.message);});};"
  "document.getElementById('get').onclick=function(){if(!window.hiker)return log('无宿主');hiker.storage.get('t').then(function(v){log('get -> '+JSON.stringify(v));},function(e){log('失败：'+e.message);});};"
  "document.getElementById('back').onclick=function(){if(window.hiker)hiker.navigation.back();};")

def cfg(**kw):
    return json.dumps(kw, ensure_ascii=False)

def js_lit(s):
    return json.dumps(s, ensure_ascii=False)

def lazy(config_json):
    return ("url:$('hiker://empty').lazyRule(function(){"
            "try{if(typeof h5==='undefined'||typeof h5.html==='undefined')return 'toast://请先安装 HTML UI 0.2 预览 APK';"
            "return h5.html(" + js_lit(config_json) + ");}catch(e){return 'toast://打开失败';}})")

items = [
    ("{title:'① 最小内联页', desc:'整页 HTML + CSS 渐变 + 内联 JS + 宿主按钮', col_type:'text_center_1', ", 
     cfg(ruleId="tpl-inline", html=P1)),
    ("{title:'② 外部 JS', desc:'remoteScripts 声明 CDN，页面里直接 <script src>', col_type:'text_center_1', ",
     cfg(ruleId="tpl-ext", html=P2, remoteScripts=["https://cdn.staticfile.org", "https://cdn.jsdelivr.net"])),
    ("{title:'③ SDK 能力测试', desc:'ready / setTitle / storage / back 逐个点', col_type:'text_center_1', ",
     cfg(ruleId="tpl-sdk", html=P3)),
]
cards = []
for head, c in items:
    cards.append(head + lazy(c) + "}")
cards.append("{title:'④ 多文件页面', desc:'root + entry：把 html/css/js 放进私有目录，用相对路径引用；root 必须在 files/html-ui/r_<sha(ruleId)>/ 下', col_type:'rich_text'}")
cards.append("{title:'查看入口状态', col_type:'text_center_1', url:$('hiker://empty').lazyRule(function(){"
             "try{var e=String(h5.htmlError());return 'toast://'+String(h5.htmlVersion())+(e?' · '+e:' · 无入口错误（不代表显示成功）');}"
             "catch(e){return 'toast://HTML UI 入口未安装';}})}")

js = "js:\nvar items = [\n  " + ",\n  ".join(cards) + "\n];\nsetResult(items);\n"
rule = {'title': 'HTML UI 自定义界面模板', 'type': 'video', 'author': 'HTML UI', 'version': 1,
        'url': 'hiker://empty', 'col_type': 'text_center_1', 'find_rule': js, 'search_url': '', 'searchFind': '',
        'detail_find_rule': '', 'group': 'HTML UI', 'preRule': '', 'ua': '', 'pages': '[]'}
out = '/var/minis/shared/html-ui-v1/html-ui-template.hiker'
open(out, 'w', encoding='utf-8').write(json.dumps(rule, ensure_ascii=False, indent=2) + '\n')
open('/var/minis/workspace/htmlui-src/template-rule.js', 'w', encoding='utf-8').write(js)
open('/var/minis/workspace/htmlui-packed/tpl1.html', 'w', encoding='utf-8').write(P1)
open('/var/minis/workspace/htmlui-packed/tpl2.html', 'w', encoding='utf-8').write(P2)
open('/var/minis/workspace/htmlui-packed/tpl3.html', 'w', encoding='utf-8').write(P3)
print(out, len(js))
