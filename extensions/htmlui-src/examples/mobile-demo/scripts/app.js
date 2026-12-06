/* 独立脚本；无第三方库。未确认的 SDK 仅探测，不调用。 */
(() => {
  'use strict';
  const $ = s => document.querySelector(s);
  const $$ = s => Array.from(document.querySelectorAll(s));
  const items = [
    {id:'coffee',cat:'日常',icon:'☕',color:'linear-gradient(135deg,#d9b594,#c68e67)',title:'给自己冲一杯慢咖啡',desc:'让香气叫醒一个不着急的早晨。',mins:12,tag:'晨间仪式',steps:['选一只喜欢的杯子，留出一小块干净桌面。','按自己的习惯准备咖啡，或换成茶与温水。','把手机放远，认真感受第一口的温度。']},
    {id:'walk',cat:'户外',icon:'🌳',color:'linear-gradient(135deg,#a8bc90,#6f9676)',title:'去附近的小路走走',desc:'不赶路的时候，才看得见风景。',mins:25,tag:'城市漫游',steps:['选一条熟悉、安全的步行路线。','留意三种颜色，听一会儿身边的声音。','在安全处停下，记住今天最喜欢的一片树影。']},
    {id:'read',cat:'阅读',icon:'📖',color:'linear-gradient(135deg,#e7cd9e,#d3af78)',title:'翻开没读完的那一页',desc:'十分钟，也能进入一个新世界。',mins:10,tag:'纸上旅行',steps:['选一本一直想读的书，不要求从头开始。','把这十分钟留给自己，只读几页也很好。','记下一句话，用自己的话说说为什么喜欢。']},
    {id:'plant',cat:'日常',icon:'🌱',color:'linear-gradient(135deg,#c2ceb0,#99af8d)',title:'照看窗边的一点绿',desc:'观察新叶，比催促生长更有趣。',mins:8,tag:'微小生长',steps:['观察叶片与土壤，先了解植物的实际需要。','依照植物品种按需护理，不要盲目浇水。','换个角度看新叶，记录今天的一点变化。']},
    {id:'draw',cat:'创作',icon:'🎨',color:'linear-gradient(135deg,#d4b4b0,#b68e94)',title:'画一张不求完美的画',desc:'让颜色自由，给想象一个出口。',mins:20,tag:'自由涂鸦',steps:['拿出一张纸和手边能找到的笔。','画出眼前的小物件，允许线条歪歪扭扭。','给这张小画取个名字，不必拿它与别人比较。']},
    {id:'letter',cat:'创作',icon:'✉️',color:'linear-gradient(135deg,#b4c4cf,#879fae)',title:'给未来写一封短信',desc:'把此刻的期许，轻轻寄给明天。',mins:15,tag:'心情邮局',steps:['写下此刻最真实的心情。','给未来的自己一句温柔的鼓励。','把纸收进书里，留给某个偶然翻开的日子。']}
  ];
  const categories = [['全部','✦'],['日常','☕'],['户外','♧'],['阅读','▤'],['创作','✎']];
  const state = {category:'全部',query:'',sorted:false,view:'home',saved:new Set(),selected:null};
  let previousFocus = null;
  let toastTimer;
  const host=window.DemoHost;
  $('#bridge-status').textContent=host?.mode==='mock'?'浏览器预览 Mock · 非 Android 验收':host?.mode==='host'?'检测到宿主 SDK · 等待实际往返验证':'纯网页模式 · 未调用宿主 SDK';
  $('#sdk-detail').textContent=host?.mode==='mock'?'模拟 ready / 标题 / 内存 storage；不安装 window.hiker，不代表宿主通过。':'真实 SDK 合同：ready()；ui.setTitle(string)；storage.get/set/remove，字符串值；initialData 可为 JSON 字符串或对象。仅实际往返成功后报告存储通过。';
  if(host?.available){
    try{host.ready();}catch(error){$('#sdk-result').textContent='ready 发送失败：'+error.message;}
    $('#sdk-title').disabled=false;$('#sdk-title').textContent=host.mode==='mock'?'试试 Mock 标题':'发送宿主标题';
    $('#sdk-title').addEventListener('click',()=>{try{host.setTitle('慢岛 · 今天也要好好生活');$('#sdk-result').textContent='标题消息已发送（不表示 UI 已确认）';}catch(error){$('#sdk-result').textContent=error.message;}});
    $('#sdk-storage').disabled=false;
    $('#sdk-storage').addEventListener('click',async()=>{const button=$('#sdk-storage');button.disabled=true;const key='demo.roundtrip.'+Date.now();try{await host.set(key,'中文值 / <script> / \\');const value=await host.get(key);if(value!=='中文值 / <script> / \\')throw new Error('读取值不一致');await host.remove(key);const removed=await host.get(key);if(removed!==null&&removed!==undefined)throw new Error('remove 后仍有值');$('#sdk-result').textContent=(host.mode==='mock'?'Mock 内存':'宿主')+'存储 set/get/remove 实际往返通过';}catch(error){$('#sdk-result').textContent='存储未通过：'+error.message;}finally{button.disabled=false;}});
  }
  function toast(message) {clearTimeout(toastTimer);$('#toast').textContent=message;$('#toast').hidden=false;toastTimer=setTimeout(() => {$('#toast').hidden=true;},2300);}
  function makeCard(item) {
    const button=document.createElement('button');button.type='button';button.className='card';button.dataset.id=item.id;button.setAttribute('aria-label','查看详情：'+item.title);
    // 结构固定；所有内容均以 textContent 写入，避免输入被当作 HTML。
    button.innerHTML='<div class="card-art"><span class="art-label"></span><span class="art-icon" aria-hidden="true"></span></div><div class="card-copy"><h3></h3><p></p><div class="card-meta"><span class="tag"></span><span class="time"></span></div></div>';
    button.querySelector('.card-art').style.setProperty('--art',item.color);
    button.querySelector('.art-label').textContent=item.cat;
    button.querySelector('.art-icon').textContent=item.icon;
    button.querySelector('h3').textContent=item.title;
    button.querySelector('p').textContent=item.desc;
    button.querySelector('.tag').textContent='# '+item.tag;
    button.querySelector('.time').textContent=item.mins+' 分钟'+(state.saved.has(item.id)?' · 已收藏':'');
    button.addEventListener('click',() => openDetail(item,button));return button;
  }
  function fill(target,list){target.textContent='';list.forEach(item => target.appendChild(makeCard(item)));}
  function render(){
    let list=items.filter(item => (state.category==='全部'||item.cat===state.category)&&[item.title,item.desc,item.tag,item.cat].join(' ').includes(state.query));
    if(state.sorted)list.sort((a,b) => a.mins-b.mins);
    fill($('#cards'),list);$('#result-count').textContent='('+list.length+')';$('#empty').hidden=list.length>0;
    $$('.category').forEach(button => {const active=button.dataset.category===state.category;button.classList.toggle('active',active);button.setAttribute('aria-pressed',String(active));});
    const saved=items.filter(item => state.saved.has(item.id));fill($('#saved-cards'),saved);$('#saved-empty').hidden=saved.length>0;
  }
  function changeView(view){state.view=view;$$('.view').forEach(section => {section.hidden=section.id!=='view-'+view;});$$('.nav-item').forEach(button => {const active=button.dataset.view===view;button.classList.toggle('active',active);if(active)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');});window.scrollTo(0,0);}
  function updateSave(){const saved=state.saved.has(state.selected.id);$('#save').textContent=saved?'取消收藏':'收藏灵感';$('#save').setAttribute('aria-pressed',String(saved));}
  function openDetail(item,trigger){state.selected=item;previousFocus=trigger||document.activeElement;$('#detail-title').textContent=item.title;$('#detail-art').textContent=item.icon;$('#detail-art').style.setProperty('--art',item.color);$('#detail-meta').textContent=item.cat+' / '+item.mins+' 分钟';$('#detail-description').textContent=item.desc;$('#detail-steps').textContent='';item.steps.forEach(step => {const li=document.createElement('li');li.textContent=step;$('#detail-steps').appendChild(li);});updateSave();$('#modal').hidden=false;document.body.classList.add('modal-open');$('.sheet').focus();}
  function closeDetail(){$('#modal').hidden=true;document.body.classList.remove('modal-open');const replacement=previousFocus?.dataset.id?$('#view-'+state.view+' .card[data-id="'+previousFocus.dataset.id+'"]'):null;const target=previousFocus&&document.contains(previousFocus)?previousFocus:replacement||$('.nav-item.active');if(target)target.focus();}
  categories.forEach(([name,icon]) => {const button=document.createElement('button');button.type='button';button.className='category';button.dataset.category=name;const symbol=document.createElement('span');symbol.textContent=icon;symbol.setAttribute('aria-hidden','true');button.append(symbol,document.createTextNode(name));button.addEventListener('click',() => {state.category=name;render();});$('#categories').appendChild(button);});
  $('#search-form').addEventListener('submit',event => {event.preventDefault();state.query=$('#search').value.trim();render();});
  $('#search').addEventListener('input',() => {state.query=$('#search').value.trim();render();});
  $('#sort').addEventListener('click',() => {state.sorted=!state.sorted;$('#sort').setAttribute('aria-pressed',String(state.sorted));$('#sort').textContent=state.sorted?'恢复默认顺序 ↕':'用时从短到长 ↕';render();});
  $('#explore').addEventListener('click',() => openDetail(items[0]));
  $('#theme').addEventListener('click',() => {const dark=document.body.classList.toggle('dark');$('#theme').setAttribute('aria-pressed',String(dark));$('#theme').textContent=dark?'☀':'☾';$('#theme').setAttribute('aria-label',dark?'切换日间主题':'切换夜间主题');});
  $$('.nav-item').forEach(button => button.addEventListener('click',() => changeView(button.dataset.view)));
  $('#close-detail').addEventListener('click',closeDetail);$('.scrim').addEventListener('click',closeDetail);
  document.addEventListener('keydown',event => {if($('#modal').hidden)return;if(event.key==='Escape'){event.preventDefault();closeDetail();}if(event.key==='Tab'){const controls=$$('.sheet button:not(:disabled)');const first=controls[0],last=controls[controls.length-1];if(event.shiftKey&&(document.activeElement===first||document.activeElement===$('.sheet'))){event.preventDefault();last.focus();}else if(!event.shiftKey&&(document.activeElement===last||document.activeElement===$('.sheet'))){event.preventDefault();first.focus();}}});
  $('#save').addEventListener('click',() => {const id=state.selected.id;if(state.saved.has(id))state.saved.delete(id);else state.saved.add(id);updateSave();render();toast(state.saved.has(id)?'已收藏，留给有空的自己':'已取消收藏');});
  $('#note').addEventListener('input',() => {$('#note-count').textContent=$('#note').value.length+' / 200';});
  $('#note-form').addEventListener('submit',event => {event.preventDefault();const text=$('#note').value.trim();if(!text){toast('写下一点内容再保存吧');return;}const li=document.createElement('li'),time=document.createElement('time'),content=document.createElement('span');const now=new Date();time.dateTime=now.toISOString();time.textContent=now.toLocaleString('zh-CN');content.textContent=text;li.append(time,content);$('#notes').prepend(li);$('#note').value='';$('#note-count').textContent='0 / 200';toast('已收好，仅本次页面会话可见');});
  render();
})();
