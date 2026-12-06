/* 在已打开的 slow-island/index.html 页面中加载；真实 DOM 交互，不是宿主 SDK 桩。 */
window.runHtmlUiAcceptance = async function () {
  'use strict';
  const results=[];
  const $=s=>document.querySelector(s);
  const all=s=>Array.from(document.querySelectorAll(s));
  function test(name,fn){try{fn();results.push({name,status:'PASS'});}catch(error){results.push({name,status:'FAIL',message:error.message});}}
  function ok(value,message){if(!value)throw new Error(message);}
  const click=s=>{const element=$(s);ok(element,'找不到 '+s);element.click();};
  const input=(s,value)=>{const element=$(s);element.value=value;element.dispatchEvent(new Event('input',{bubbles:true}));};
  click('[data-view="home"]');input('#search','');click('[data-category="全部"]');
  if($('#sort').getAttribute('aria-pressed')==='true')click('#sort');
  test('外部 app.js 已执行且生成六张卡片',()=>ok(all('#cards .card').length===6,'卡片数不为 6'));
  test('外部 CSS 已加载',()=>ok(getComputedStyle($('.cards')).display==='grid','未形成网格'));
  test('主页面无内联脚本',()=>ok(all('script:not([src])').length===0,'发现内联脚本'));
  test('普通预览不伪装 hiker',()=>{if(!new URLSearchParams(location.search).has('preview'))ok(!$('#bridge-status').textContent.includes('Mock'),'默认意外启用 Mock');});
  test('分类局部过滤',()=>{click('[data-category="日常"]');ok(all('#cards .card').length===2,'日常分类应为 2');ok(!$('#view-home').hidden,'分类意外切页');});
  test('中文输入实时搜索',()=>{click('[data-category="全部"]');input('#search','咖啡');ok(all('#cards .card').length===1,'咖啡结果应为 1');});
  test('空结果提示',()=>{input('#search','不存在的灵感xyz');ok(!$('#empty').hidden&&all('#cards .card').length===0,'空状态错误');});
  test('搜索输入不执行 HTML',()=>{input('#search','<img src=x onerror=alert(1)>');ok(!$('#cards img'),'输入成为了 HTML');});
  test('分钟排序',()=>{input('#search','');click('#sort');ok($('#cards .card').dataset.id==='plant','8 分钟应排在最前');click('#sort');});
  test('详情弹层内容与焦点',()=>{click('#cards [data-id="coffee"]');ok(!$('#modal').hidden,'弹层未打开');ok($('#detail-title').textContent==='给自己冲一杯慢咖啡','详情不匹配');ok(document.activeElement===$('.sheet'),'焦点未进入弹层');});
  test('收藏状态更新',()=>{if($('#save').getAttribute('aria-pressed')==='true')click('#save');click('#save');ok($('#save').textContent==='取消收藏','收藏失败');});
  test('Escape 关闭且焦点恢复',()=>{document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));ok($('#modal').hidden,'Escape 未关闭');ok(document.activeElement?.dataset.id==='coffee','焦点未恢复');});
  test('收藏 tab 显示所选内容',()=>{click('[data-view="saved"]');ok(!$('#view-saved').hidden&&all('#saved-cards [data-id="coffee"]').length===1,'收藏列表错误');});
  test('取消收藏刷新空状态',()=>{click('#saved-cards [data-id="coffee"]');click('#save');click('#close-detail');ok(all('#saved-cards [data-id="coffee"]').length===0,'取消收藏失败');});
  test('主题切换并更新可访问状态',()=>{const was=document.body.classList.contains('dark');click('#theme');ok(document.body.classList.contains('dark')!==was,'主题无变化');ok($('#theme').getAttribute('aria-pressed')===String(!was),'主题状态错误');click('#theme');});
  test('手记输入计数',()=>{click('[data-view="notes"]');input('#note','今天看见了树影。');ok($('#note-count').textContent==='8 / 200','计数错误');});
  test('手记提交和输入转义',()=>{input('#note','<img src=x onerror="alert(1)">中文手记');$('#note-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));ok($('#notes li span').textContent.includes('<img'),'内容未保留');ok(!$('#notes img'),'手记被注入 HTML');ok($('#note').value==='','提交后未清空');});
  test('纯空白手记不保存',()=>{const before=all('#notes li').length;input('#note','   ');$('#note-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));ok(all('#notes li').length===before,'保存了空白手记');input('#note','');});
  test('关于页明确说明未确认 SDK',()=>{click('[data-view="about"]');ok($('#sdk-detail').textContent.includes('合同')||$('#sdk-detail').textContent.includes('模拟'),'缺少运行模式说明');});
  test('无页面级横向溢出',()=>{click('[data-view="home"]');ok(document.documentElement.scrollWidth<=innerWidth+1,'页面横向溢出');});
  test('背景点击关闭弹层',()=>{click('#explore');click('.scrim');ok($('#modal').hidden,'遮罩未关闭');});
  const report={suite:'slow-island DOM acceptance',environment:{url:location.href,userAgent:navigator.userAgent,width:innerWidth,height:innerHeight,hikerPresent:!!window.hiker},passed:results.filter(r=>r.status==='PASS').length,failed:results.filter(r=>r.status==='FAIL').length,results,limitations:['不测试 Android Dialog、返回键、桥接线程与文件资源拦截','不测试真实 SDK 或远程 CDN','此测试会在当前页面会话留下一个手记']};
  window.__htmlUiAcceptance=report;return report;
};
