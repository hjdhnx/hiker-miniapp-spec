package com.juyue.htmlui;

import android.app.Activity;
import android.app.Dialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.Toast;
import android.view.Gravity;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.CookieManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.security.MessageDigest;
import java.util.UUID;
import java.lang.reflect.*;
import java.util.HashSet;
import java.util.Set;
import java.util.Map;

/** Isolated full-screen WebView host. Uses AndroidX WebMessageListener; never downgrades to JavascriptInterface. */
public final class HtmlPageDialog extends Dialog {
  private static final String TAG="HtmlPageDialog";
  private final Activity activity; private final JSONObject cfg;
  private final Handler main=new Handler(Looper.getMainLooper());
  private WebView web; private String origin,ruleId="default",namespace; private File root;
  private final Set<String> remoteScripts=new HashSet<String>(), remoteScriptOrigins=new HashSet<String>(), networkDomains=new HashSet<String>();
  private String sdkData="{}"; private boolean allowInline; private String inlineHtml; private String entryPath="index.html";
  private Object webMessageListener; private Method removeListener;
  private HtmlPageDialog(Activity a,JSONObject c){super(a);activity=a;cfg=c;}
  public static void open(final Activity a,final String configJson){
    if(a==null||a.isFinishing())return; Runnable r=new Runnable(){public void run(){try{HtmlPageDialog d=new HtmlPageDialog(a,new JSONObject(configJson==null?"{}":configJson));d.show();if(d.getWindow()!=null)d.getWindow().setLayout(-1,-1);}catch(Throwable t){Log.e(TAG,"open failed",t);Toast.makeText(a,"HTML页面打开失败，请更新系统 WebView 后重试",Toast.LENGTH_LONG).show();}}};
    if(Looper.myLooper()==Looper.getMainLooper())r.run();else a.runOnUiThread(r);
  }
  /** Canonical private asset directory for this exact rule id; callers may populate it. */
  public static File rootDir(Activity a,String ruleId){String id=ruleId==null||ruleId.length()==0?"default":ruleId;try{return new File(new File(a.getFilesDir(),"html-ui"),"r_"+sha(id)).getCanonicalFile();}catch(Exception e){return new File(a.getFilesDir(),"html-ui/r_"+sha(id));}}
  private static String originOf(Uri u){if(u==null)return "";int p=u.getPort();return u.getScheme()+"://"+u.getHost()+(p>0&&p!=443?":"+p:"");}
  @Override protected void onCreate(Bundle b){super.onCreate(b);requestWindowFeature(Window.FEATURE_NO_TITLE);getWindow().setBackgroundDrawableResource(android.R.color.transparent);parseConfig();
    web=new WebView(activity); WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);
    if(Build.VERSION.SDK_INT>=16){s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);} if(Build.VERSION.SDK_INT>=21){s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);web.getSettings().setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW); if(Build.VERSION.SDK_INT>=21)CookieManager.getInstance().setAcceptThirdPartyCookies(web,false);}
    web.setBackgroundColor(Color.WHITE);web.setWebViewClient(new GuardClient());web.setWebChromeClient(new WebChromeClient(){@Override public boolean onConsoleMessage(ConsoleMessage m){Log.d(TAG,"[html] "+m.message()+" @"+m.sourceId()+":"+m.lineNumber());return true;}});
    setContentView(web);getWindow().setLayout(-1,-1);getWindow().setGravity(Gravity.CENTER);
    if(!installSecureBridge()){Toast.makeText(activity,"需要更新系统 WebView 才能安全运行 HTML 页面",Toast.LENGTH_LONG).show();dismiss();return;} loadPage();
  }
  private boolean installSecureBridge(){
    try{
      Class<?> compat=Class.forName("androidx.webkit.WebViewCompat"), feature=Class.forName("androidx.webkit.WebViewFeature");
      Method isSupported=feature.getMethod("isFeatureSupported",String.class); if(!Boolean.TRUE.equals(isSupported.invoke(null,"WEB_MESSAGE_LISTENER")))throw new IllegalStateException("WebMessageListener unavailable");
      Class<?> listener=Class.forName("androidx.webkit.WebViewCompat$WebMessageListener"); final InvocationHandler h=new InvocationHandler(){public Object invoke(Object p,Method m,Object[] args){
        if(!m.getName().equals("onPostMessage")||args==null||args.length<4)return null;
        Object source=args[1]; Uri sourceOrigin=(args[2] instanceof Uri)?(Uri)args[2]:null; boolean mainFrame=Boolean.TRUE.equals(args[3]); if(!mainFrame||sourceOrigin==null||sourceOrigin.getUserInfo()!=null||!"https".equalsIgnoreCase(sourceOrigin.getScheme())||!origin.equals(originOf(sourceOrigin)))return null;
        String json=null;try{json=(String)source.getClass().getMethod("getData").invoke(source);}catch(Throwable x){Log.w(TAG,"message read",x);} if(json!=null)handleMessage(json);return null; }};
      Object proxy=Proxy.newProxyInstance(listener.getClassLoader(),new Class[]{listener},h);
      Method add=null;for(Method m:compat.getMethods())if(m.getName().equals("addWebMessageListener")&&m.getParameterTypes().length==4){add=m;break;} if(add==null)throw new NoSuchMethodException("addWebMessageListener");
      Set<String> origins=new HashSet<String>();origins.add(origin);add.invoke(null,web,"__hikerNative",origins,proxy);webMessageListener=proxy;
      for(Method m:compat.getMethods())if(m.getName().equals("removeWebMessageListener")&&m.getParameterTypes().length==2){removeListener=m;break;}
      return true;
    }catch(Throwable t){Log.e(TAG,"Secure WebMessage bridge unsupported; refusing unsafe fallback",t);return false;}
  }
  private void handleMessage(String raw){try{if(raw==null||raw.length()>65536)return;JSONObject m=new JSONObject(raw);String type=m.optString("type");final String id=m.optString("requestId");
    if("ready".equals(type)){reply(id,Boolean.TRUE,null);return;}
    if("title".equals(type)){final String title=m.optString("value","");reply(id,Boolean.TRUE,null);main.post(new Runnable(){public void run(){if(isShowing())setTitle(title);}});return;}
    if("back".equals(type)){reply(id,Boolean.TRUE,null);main.post(new Runnable(){public void run(){if(web!=null&&web.canGoBack())web.goBack();else dismiss();}});return;}
    if("storage.get".equals(type)){String key=m.optString("key","");if(key.length()>1024){reply(id,null,"invalid key");return;}String value=prefs().getString(key,null);Object v=value==null?JSONObject.NULL:parseStored(value);reply(id,v,null);return;}
    if("storage.set".equals(type)){String key=m.optString("key","");String value=m.optString("value","");if(key.length()>1024||value.length()>65536){reply(id,null,"storage quota exceeded");return;}if(!withinQuota(key,value)){reply(id,null,"storage quota exceeded");return;}prefs().edit().putString(key,value).apply();reply(id,Boolean.TRUE,null);return;}
    if("storage.remove".equals(type)){prefs().edit().remove(m.optString("key","")).apply();reply(id,Boolean.TRUE,null);return;}
    if("request".equals(type)){reply(id,null,"network request not implemented");return;}
    if("play".equals(type)){try{JSONObject pl=m.optJSONObject("payload");if(pl==null){reply(id,null,"payload must be object");return;}Class<?> c=Class.forName("com.juyue.htmlui.HtmlUi");Method p=c.getMethod("play",Activity.class,String.class,String.class);Object queued=p.invoke(null,activity,pl.optString("title",""),pl.optString("url",""));if(Boolean.TRUE.equals(queued)){JSONObject v=new JSONObject();v.put("queued",true);v.put("playbackStarted",false);reply(id,v,null);}else reply(id,null,"player request rejected");}catch(Throwable x){reply(id,null,"player chooser not connected");}return;}
    reply(id,null,"unknown action");
  }catch(Throwable t){Log.w(TAG,"bad SDK message",t);}}
  private Object parseStored(String s){try{Object v=new org.json.JSONTokener(s).nextValue();if(new org.json.JSONTokener(s).nextClean()!=0)throw new IllegalArgumentException("trailing data");return v;}catch(Exception e){throw new IllegalArgumentException("invalid stored JSON",e);}}
  private boolean withinQuota(String key,String value){int total=0;for(Map.Entry<String,?> e:prefs().getAll().entrySet()){if(!e.getKey().equals(key)&&e.getValue() instanceof String)total+=((String)e.getValue()).length();}return total+value.length()<=1048576;}
  private void reply(String id,Object value,String error){try{JSONObject o=new JSONObject();o.put("requestId",id);if(error!=null)o.put("error",error);else o.put("value",value==null?JSONObject.NULL:value);final String script="window.__hikerReply&&window.__hikerReply("+o.toString()+")";main.post(new Runnable(){public void run(){if(web!=null)web.evaluateJavascript(script,null);}});}catch(Throwable t){Log.w(TAG,"reply failed",t);}}
  private SharedPreferences prefs(){return activity.getSharedPreferences(namespace,Context.MODE_PRIVATE);}
  private void parseConfig(){ruleId=cfg.optString("ruleId","default");if(ruleId.length()==0)ruleId="default";namespace="r_"+sha(ruleId);origin="https://rule-"+sha(ruleId).substring(0,48)+".invalid";try{File base=rootDir(activity,ruleId).getCanonicalFile();String p=cfg.optString("root","");File candidate=p.isEmpty()?base:new File(p);if(!candidate.isAbsolute())candidate=new File(base,p);root=candidate.getCanonicalFile();String bp=base.getPath();if(!root.getPath().equals(bp)&&!root.getPath().startsWith(bp+File.separator))root=null;}catch(Exception ignored){}
    inlineHtml=cfg.optString("html",null);String entry=cfg.optString("entry","");while(entry.startsWith("/"))entry=entry.substring(1);if(entry.indexOf("..")>=0)entry="";if(entry.length()>0)entryPath=entry;
    JSONObject init=cfg.optJSONObject("initialData");if(init!=null)sdkData=init.toString();
    JSONArray a=cfg.optJSONArray("remoteScripts");if(a!=null)for(int i=0;i<a.length();i++){String u=a.optString(i,"");String o=httpsOrigin(u);if(o!=null){remoteScriptOrigins.add(o);remoteScripts.add(o);}}
    a=cfg.optJSONArray("networkDomains");if(a!=null)for(int i=0;i<a.length();i++){String d=validDomain(a.optString(i,""));if(d!=null)networkDomains.add(d);}
    allowInline=cfg.optBoolean("allowInline",false);}
  private static String httpsOrigin(String raw){try{java.net.URI u=new java.net.URI(raw);String h=u.getHost();int p=u.getPort();if(!"https".equalsIgnoreCase(u.getScheme())||h==null||h.length()==0||u.getUserInfo()!=null||p==0||p>65535)return null;return "https://"+h.toLowerCase()+(p>0&&p!=443?":"+p:"");}catch(Exception e){return null;}}
  private static String validDomain(String raw){if(raw==null)return null;String d=raw.trim().toLowerCase();if(d.startsWith("https://"))d=d.substring(8);if(d.endsWith("."))d=d.substring(0,d.length()-1);if(d.length()==0||d.length()>253||!d.matches("[a-z0-9.-]+")||d.startsWith(".")||d.endsWith(".")||d.contains(".."))return null;for(String label:d.split("\\."))if(label.length()>63||label.length()==0||label.startsWith("-")||label.endsWith("-"))return null;return d;}

  private void loadPage(){web.loadUrl(origin+"/"+entryPath);}
  private String csp(String h){String nonce=sha("n"+System.nanoTime()+Math.random()).substring(0,24);StringBuilder scripts=new StringBuilder("'self' ").append(origin);if(allowInline)scripts.append(" 'unsafe-inline'");else scripts.append(" 'nonce-").append(nonce).append("'");for(String u:remoteScriptOrigins)scripts.append(" ").append(u);StringBuilder c=new StringBuilder("default-src 'self' ").append(origin).append("; script-src ").append(scripts).append("; style-src 'self' ").append(origin).append(" 'unsafe-inline' https:").append("; img-src 'self' ").append(origin).append(" data: blob: https:; connect-src 'self' ").append(origin);for(String d:networkDomains)c.append(" https://").append(d);c.append("; font-src 'self' ").append(origin).append(" data: https:; media-src 'self' ").append(origin).append(" blob: https:; object-src 'none'; base-uri 'none'; frame-src 'none'; child-src 'none'; form-action 'none'");String meta="<meta http-equiv=\"Content-Security-Policy\" content=\""+htmlAttr(c.toString())+"\">";String sdk="<script src=\"/__hiker_sdk.js\"></script>";if(!allowInline)h=nonceScripts(h,nonce);int p=h.toLowerCase().indexOf("<head");if(p>=0){int e=h.indexOf('>',p);if(e>=0)return h.substring(0,e+1)+meta+sdk+h.substring(e+1);}return meta+sdk+h;}
  /** Adds one per-load nonce to author inline script blocks; external src stays governed by script-src. */
  private static String nonceScripts(String h,String n){String low=h.toLowerCase();StringBuilder out=new StringBuilder(h.length()+128);int i=0;while(true){int p=low.indexOf("<script",i);if(p<0){out.append(h,i,h.length());break;}int gt=low.indexOf('>',p);if(gt<0){out.append(h,i,h.length());break;}String attrs=low.substring(p+7,gt);out.append(h,i,gt);if(!attrs.matches("(?s).*\\bsrc\\s*=.*"))out.append(" nonce=\"").append(n).append('"');out.append('>');i=gt+1;}return out.toString();}
  private String sdkScript(){String d=sdkData;return "(function(){var h=window.hiker||(window.hiker={}),q=Object.create(null),n=0,max=128,TO=15000;function send(t,x){if(Object.keys(q).length>=max)return Promise.reject(new Error('too many pending requests'));var id='r'+(++n);x=x||{};x.type=t;x.requestId=id;var p=new Promise(function(ok,no){var timer=setTimeout(function(){delete q[id];no(new Error('request timeout'));},TO);q[id]=[ok,no,timer];});try{window.__hikerNative.postMessage(JSON.stringify(x));}catch(e){var z=q[id];delete q[id];clearTimeout(z[2]);z[1](e);}return p;}window.__hikerReply=function(x){var z=q[x.requestId];if(!z)return;delete q[x.requestId];clearTimeout(z[2]);x.error?z[1](new Error(x.error)):z[0](x.value);};h.ready=function(){return send('ready')};h.ui={setTitle:function(x){return send('title',{value:String(x)})}};h.navigation={back:function(){return send('back')}};h.storage={get:function(k){return send('storage.get',{key:String(k)}).then(function(v){return v})},set:function(k,v){var x;try{x=JSON.stringify(v)}catch(e){return Promise.reject(e)}return send('storage.set',{key:String(k),value:x})},remove:function(k){return send('storage.remove',{key:String(k)})}};h.player={open:function(x){return send('play',{payload:x})}};h.initialData="+d+";window.addEventListener('pagehide',function(){Object.keys(q).forEach(function(k){var z=q[k];delete q[k];clearTimeout(z[2]);z[1](new Error('page closed'));});});setTimeout(function(){h.ready().catch(function(e){});},0);})();";}
  private static String htmlAttr(String x){return x.replace("&","&amp;").replace("\"","&quot;").replace("<","&lt;").replace(">","&gt;");}
  private static String quote(String x){return "'"+x.replace("\\","\\\\").replace("'","\\'").replace("\n"," ")+"'";}
  private final class GuardClient extends WebViewClient{
    @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return !isLocal(r.getUrl());}
    @Override public boolean shouldOverrideUrlLoading(WebView v,String u){return !isLocal(Uri.parse(u));}
    private boolean isLocal(Uri u){return u!=null&&origin.equals(u.getScheme()+"://"+u.getHost())&&(u.getPort()<0||u.getPort()==443);}
    @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){return intercept(r.getUrl());}
    @Override public WebResourceResponse shouldInterceptRequest(WebView v,String u){return intercept(Uri.parse(u));}
    private WebResourceResponse intercept(Uri u){if(u==null)return denied();if(origin.equals(u.getScheme()+"://"+u.getHost())){String path=u.getPath();if(path==null||path.length()==0)path="/";if("/__hiker_sdk.js".equals(path))return new WebResourceResponse("application/javascript","UTF-8",new ByteArrayInputStream(sdkScript().getBytes()));if(inlineHtml!=null&&("/"+entryPath).equals(path)){return new WebResourceResponse("text/html","UTF-8",new ByteArrayInputStream(csp(inlineHtml).getBytes()));}File f=safeFile(path);if(f==null||!f.isFile())return denied();String mime=mime(f.getName());if(mime==null)return denied();try{if("text/html".equals(mime)){String page=read(f);if(page==null)return denied();return new WebResourceResponse(mime,"UTF-8",new ByteArrayInputStream(csp(page).getBytes("UTF-8")));}return new WebResourceResponse(mime,charset(mime),new FileInputStream(f));}catch(Exception e){return denied();}}
      if("https".equalsIgnoreCase(u.getScheme()))return null;
      return denied();}
    private WebResourceResponse denied(){return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",null,new ByteArrayInputStream(new byte[0]));}
    @Override public void onReceivedError(WebView v,WebResourceRequest r,WebResourceError e){if(r!=null&&r.isForMainFrame())fail("load",e==null?0:e.getErrorCode());}
    @Override public void onReceivedError(WebView v,int code,String d,String u){fail("load",code);}
    @Override public void onReceivedHttpError(WebView v,WebResourceRequest r,WebResourceResponse resp){if(r!=null&&r.isForMainFrame())fail("http",resp==null?-1:resp.getStatusCode());}
    private void fail(String stage,int code){Log.e(TAG,"main frame "+stage+" "+code);try{Toast.makeText(activity,"HTML 页面加载失败（"+stage+":"+code+"）",Toast.LENGTH_LONG).show();}catch(Throwable ignored){}}}
  @Override public void dismiss(){if(web!=null){try{if(removeListener!=null)removeListener.invoke(null,web,"__hikerNative");}catch(Throwable t){Log.w(TAG,"listener cleanup",t);}web.stopLoading();web.destroy();web=null;}super.dismiss();}
  @Override public void onBackPressed(){if(web!=null&&web.canGoBack())web.goBack();else dismiss();}
  private File safeFile(String path){if(root==null||path==null)return null;try{String p=Uri.decode(path);while(p.startsWith("/"))p=p.substring(1);File f=new File(root,p).getCanonicalFile();String r=root.getPath();return f.getPath().equals(r)||f.getPath().startsWith(r+File.separator)?f:null;}catch(Exception e){return null;}}
  private static String read(File f){if(f==null||!f.isFile()||f.length()>8*1024*1024)return null;FileInputStream in=null;try{in=new FileInputStream(f);ByteArrayOutputStream out=new ByteArrayOutputStream();byte[]b=new byte[8192];int n,total=0;while((n=in.read(b))!=-1){total+=n;if(total>8*1024*1024)return null;out.write(b,0,n);}return new String(out.toByteArray(),"UTF-8");}catch(Exception e){return null;}finally{if(in!=null)try{in.close();}catch(Exception ignored){}}}
  private static String mime(String n){n=n.toLowerCase();if(n.endsWith(".html")||n.endsWith(".htm"))return"text/html";if(n.endsWith(".js")||n.endsWith(".mjs"))return"application/javascript";if(n.endsWith(".css"))return"text/css";if(n.endsWith(".json"))return"application/json";if(n.endsWith(".svg"))return"image/svg+xml";if(n.endsWith(".png"))return"image/png";if(n.endsWith(".jpg")||n.endsWith(".jpeg"))return"image/jpeg";if(n.endsWith(".webp"))return"image/webp";if(n.endsWith(".gif"))return"image/gif";if(n.endsWith(".ico"))return"image/x-icon";if(n.endsWith(".avif"))return"image/avif";if(n.endsWith(".woff2"))return"font/woff2";if(n.endsWith(".woff"))return"font/woff";if(n.endsWith(".ttf"))return"font/ttf";if(n.endsWith(".otf"))return"font/otf";if(n.endsWith(".mp4"))return"video/mp4";if(n.endsWith(".webm"))return"video/webm";if(n.endsWith(".m4a")||n.endsWith(".aac"))return"audio/aac";if(n.endsWith(".mp3"))return"audio/mpeg";if(n.endsWith(".wasm"))return"application/wasm";return null;}
  private static String charset(String m){return m.startsWith("text/")||m.contains("javascript")||m.contains("json")?"UTF-8":null;}
  private static String norm(String s){return s==null?"":s.replaceAll("#.*$","");} private static String host(String s){if(s==null)return"";s=s.toLowerCase().trim();if(s.startsWith("https://"))s=s.substring(8);int p=s.indexOf('/');return p<0?s:s.substring(0,p);}
  private static String clean(String s){return s==null?"default":s.replaceAll("[^A-Za-z0-9_.-]","_");}
  private static String sha(String s){try{byte[]b=MessageDigest.getInstance("SHA-256").digest(s.getBytes("UTF-8"));StringBuilder x=new StringBuilder();for(byte z:b)x.append(String.format("%02x",z));return x.toString();}catch(Exception e){return"0000000000000000";}}
}
