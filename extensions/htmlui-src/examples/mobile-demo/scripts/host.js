/* 基于真实 HtmlPageDialog.sdkScript() 的 v0.1 合同；不访问 request/player。 */
(() => {
  'use strict';
  const real=window.hiker;
  const preview=new URLSearchParams(location.search).get('preview')==='1';
  const cache=new Map();
  const mock=preview&&!real?{ready(){},ui:{setTitle(title){document.title=title;}},navigation:{back(){throw new Error('Mock 不关闭宿主页面');}},storage:{get:key=>Promise.resolve(cache.has(key)?cache.get(key):null),set:(key,value)=>{cache.set(key,String(value));return Promise.resolve(true);},remove:key=>{cache.delete(key);return Promise.resolve(true);}},initialData:'{"preview":true}'}:null;
  const sdk=real||mock;
  const available=!!(sdk&&typeof sdk.ready==='function'&&typeof sdk.ui?.setTitle==='function'&&typeof sdk.storage?.get==='function'&&typeof sdk.storage?.set==='function'&&typeof sdk.storage?.remove==='function');
  function deadline(value){return Promise.race([Promise.resolve(value),new Promise((_,reject)=>setTimeout(()=>reject(new Error('宿主响应超时（5 秒）')),5000))]);}
  let initialData={};
  try{initialData=typeof sdk?.initialData==='string'?JSON.parse(sdk.initialData):(sdk?.initialData||{});}catch(_){initialData={};}
  window.DemoHost={mode:real?'host':mock?'mock':'web',available,initialData,
    // 当前源码 ready 无返回，title/back 的 Promise 尚无 reply；发送后不假称已收到 ACK。
    ready(){if(available)sdk.ready();},
    setTitle(title){if(!available)throw new Error('无可用 SDK');sdk.ui.setTitle(title);},
    back(){if(!sdk?.navigation||typeof sdk.navigation.back!=='function')throw new Error('无 navigation.back');sdk.navigation.back();},
    get(key){if(!available)return Promise.resolve(null);return deadline(sdk.storage.get(key));},
    set(key,value){if(!available)return Promise.reject(new Error('无可用 SDK'));return deadline(sdk.storage.set(key,String(value)));},
    remove(key){if(!available)return Promise.reject(new Error('无可用 SDK'));return deadline(sdk.storage.remove(key));}
  };
})();
