from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
import html,json,os,platform,shutil,time,datetime,io,zipfile
FLAG="flag{red_blue_lab_ok}"
USERS={"admin":"admin123","guest":"guest"}
STATE={"score_red":0,"score_blue":0,"fix_sqli":False,"fix_xss":False,"fix_idor":False,"logs":[],"events":[],"started":time.time()}
def log(team,msg,action="",target="",result=""):
 t=datetime.datetime.now().strftime("%H:%M:%S")
 STATE["logs"].insert(0,{"t":t,"team":team,"msg":msg})
 STATE["logs"]=STATE["logs"][:80]
 if action:
  STATE["events"].insert(0,{"t":t,"team":team,"action":action,"target":target,"result":result or msg})
  STATE["events"]=STATE["events"][:80]
log("系统","红蓝对抗平台启动")
PAGE=r'''<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>红蓝对抗平台</title><style>
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,"Microsoft YaHei";background:#0b1020;color:#e8ecf8}
header{padding:22px;background:linear-gradient(90deg,#7f1d1d,#1e3a8a)}h1{margin:0;font-size:28px}.sub{opacity:.85;margin-top:6px}
.wrap{max-width:1180px;margin:auto;padding:16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}
.card{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);border-radius:16px;padding:16px;backdrop-filter:blur(8px)}
.score{display:flex;gap:12px}.score div{flex:1;text-align:center;padding:14px;border-radius:12px}.red{background:#991b1b}.blue{background:#1d4ed8}.num{font-size:34px;font-weight:800}
input,button,select{width:100%;padding:11px;margin:6px 0;border-radius:10px;border:1px solid #475569;background:#111827;color:#fff}button{cursor:pointer;background:#334155;font-weight:700}button:hover{background:#475569}
.out{min-height:42px;background:#020617;border-radius:10px;padding:10px;word-break:break-all}.log{height:260px;overflow:auto;font-size:13px;line-height:1.7}.tag{padding:2px 7px;border-radius:99px;background:#334155}
small{color:#cbd5e1} .row{display:flex;gap:8px}.row>*{flex:1}
</style></head><body><header><h1>红蓝对抗平台</h1><div class="sub">服务器直连 · 红队攻击 · 蓝队修复 · 实时日志计分</div></header>
<div class="wrap">
<section class="card"><h2>战况</h2><div class="score"><div class="red">红队<div class="num" id="sr">0</div></div><div class="blue">蓝队<div class="num" id="sb">0</div></div></div>
<p><small>玩法：红队完成攻击得分；蓝队开启修复后，攻击失效并得分。双方打开同一链接即可对抗。</small></p>
<button onclick="resetGame()">重新开始</button><a href="/download" style="display:block;text-align:center;padding:12px;border-radius:10px;background:#16a34a;color:#fff;text-decoration:none;font-weight:800">⬇ 下载红蓝对抗软件</a><p><small>Windows 版，解压后双击 start.bat，直连本服务器系统。</small></p></section>
<section class="card"><h2>服务器系统</h2><div id="sys">加载中…</div></section>
<section class="card"><h2>🔴 红队 1：登录绕过</h2><small>目标：不用正确密码登录 admin。提示：试试经典注入语句。</small>
<input id="u" value="admin"><input id="p" placeholder="密码 / 注入语句"><button onclick="attackLogin()">发起攻击</button><div class="out" id="o1"></div></section>
<section class="card"><h2>🔴 红队 2：搜索反射</h2><small>目标：让搜索框原样输出你的代码。</small>
<input id="q" placeholder="搜索内容"><button onclick="attackSearch()">发起攻击</button><div class="out" id="o2"></div></section>
<section class="card"><h2>🔴 红队 3：越权查看</h2><small>目标：普通用户查看管理员资料。</small>
<div class="row"><button onclick="attackUser(1)">看 id=1</button><button onclick="attackUser(2)">看 id=2</button></div><div class="out" id="o3"></div></section>
<section class="card"><h2>🔵 蓝队修复中心</h2>
<button onclick="fix('sqli')">修复登录注入（参数化查询）</button>
<button onclick="fix('xss')">修复搜索反射（输出转义）</button>
<button onclick="fix('idor')">修复越权查看（权限校验）</button>
<div class="out" id="fixout"></div></section>
<section class="card"><h2>攻防战报</h2><div class="log" id="events"></div></section>
<section class="card"><h2>实时日志</h2><div class="log" id="logs"></div></section>
</div><script>
async function api(path){let r=await fetch(path);return await r.json()}
async function refresh(){let s=await api('/api/state');sr.textContent=s.score_red;sb.textContent=s.score_blue;
events.innerHTML=s.events.length?s.events.map(x=>`<div>${x.t} <span class="tag" style="background:${x.team=='红队'?'#991b1b':'#1d4ed8'}">${x.team} ${x.action}</span><br>目标：${x.target}<br>结果：${x.result}</div><hr>`).join(''):'暂无攻防记录';
logs.innerHTML=s.logs.map(x=>`<div>${x.t} <span class="tag">${x.team}</span> ${x.msg}</div>`).join('');
sys.innerHTML=`主机：${s.system.host}<br>系统：${s.system.os}<br>Python：${s.system.python}<br>运行：${s.system.uptime} 秒<br>磁盘剩余：${s.system.disk_free_gb} GB<br>修复状态：注入 ${s.fix_sqli?'已修':'未修'} / 反射 ${s.fix_xss?'已修':'未修'} / 越权 ${s.fix_idor?'已修':'未修'}`}
async function attackLogin(){let r=await api('/api/login?u='+encodeURIComponent(u.value)+'&p='+encodeURIComponent(p.value));o1.textContent=r.msg;refresh()}
async function attackSearch(){let r=await api('/api/search?q='+encodeURIComponent(q.value));o2.innerHTML=r.html;refresh()}
async function attackUser(id){let r=await api('/api/user?id='+id);o3.textContent=r.msg;refresh()}
async function fix(k){let r=await api('/api/fix?k='+k);fixout.textContent=r.msg;refresh()}
async function resetGame(){await api('/api/reset');o1.textContent=o2.textContent=o3.textContent=fixout.textContent='';refresh()}
refresh();setInterval(refresh,2000);
</script></body></html>'''
class H(BaseHTTPRequestHandler):
 def send_body(self,b,ct="text/html;charset=utf-8"):
  if isinstance(b,str):b=b.encode()
  self.send_response(200);self.send_header("Content-Type",ct);self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
 def send_json(self,obj):self.send_body(json.dumps(obj,ensure_ascii=False),"application/json;charset=utf-8")
 def do_GET(self):
  u=urlparse(self.path);q=parse_qs(u.query)
  if u.path=="/":self.send_body(PAGE)
  elif u.path=="/download":
   buf=io.BytesIO()
   with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("RedBlueClient.pyw",'\nimport tkinter as tk,urllib.request,json\nroot=tk.Tk();root.title("红蓝对抗软件");root.geometry("760x560")\ntk.Label(root,text="红蓝对抗软件（直连服务器系统）",font=("Microsoft YaHei",18,"bold")).pack(pady=10)\nurl=tk.Entry(root,width=80);url.insert(0,"https://fun-estimates-sign-rather.trycloudflare.com");url.pack()\nout=tk.Text(root,height=24);out.pack(fill="both",expand=True,padx=10,pady=10)\ndef call(path):\n try:\n  data=urllib.request.urlopen(url.get().rstrip("/")+path,timeout=10).read().decode()\n  out.insert("end",data+"\\n\\n");out.see("end")\n except Exception as e:out.insert("end","连接失败："+str(e)+"\\n")\nfor name,path in [("刷新战况","/api/state"),("红队：登录注入","/api/login?u=admin&p=%27%20OR%20%271%27=%271"),("红队：越权查看","/api/user?id=2"),("蓝队：加固登录","/api/fix?k=sqli"),("蓝队：加固搜索","/api/fix?k=xss"),("蓝队：加固越权","/api/fix?k=idor")]:\n tk.Button(root,text=name,command=lambda p=path:call(p)).pack(fill="x",padx=10,pady=2)\nroot.mainloop()\n')
    z.writestr("start.bat","@echo off\r\npythonw RedBlueClient.pyw\r\n")
    z.writestr("说明.txt","双击 start.bat 打开软件。软件直连红蓝服务器系统，可红队攻击、蓝队加固、查看战报。需要电脑已装 Python。")
   b=buf.getvalue();self.send_response(200);self.send_header("Content-Type","application/zip");self.send_header("Content-Disposition","attachment; filename=RedBlueSoftware.zip");self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
  elif u.path=="/health":self.send_json({"ok":True})
  elif u.path=="/api/state":
   disk=shutil.disk_usage("/")
   self.send_json({**STATE,"system":{"host":platform.node(),"os":platform.platform(),"python":platform.python_version(),"uptime":int(time.time()-STATE["started"]),"disk_free_gb":round(disk.free/1e9,2)}})
  elif u.path=="/api/login":
   user=q.get("u",[""])[0];pwd=q.get("p",[""])[0]
   injected="' or '1'='1" in pwd.lower()
   if injected and not STATE["fix_sqli"]:
    STATE["score_red"]+=10;log("红队","登录注入成功，拿到 flag","成功攻击","登录系统 /api/login","绕过 admin 登录，拿到 flag");self.send_json({"ok":True,"msg":"攻击成功：登录绕过 "+FLAG})
   elif injected and STATE["fix_sqli"]:
    STATE["score_blue"]+=10;log("蓝队","拦截登录注入","成功防守","登录系统","参数化查询拦截注入");self.send_json({"ok":False,"msg":"已被蓝队拦截：参数化查询生效"})
   elif USERS.get(user)==pwd:
    log("系统",user+" 正常登录");self.send_json({"ok":True,"msg":"正常登录成功"})
   else:
    log("红队","登录攻击失败");self.send_json({"ok":False,"msg":"登录失败"})
  elif u.path=="/api/search":
   term=q.get("q",[""])[0]
   is_xss="<" in term and ">" in term
   if is_xss and not STATE["fix_xss"]:
    STATE["score_red"]+=10;log("红队","搜索反射成功","成功攻击","搜索框 /api/search","代码被原样输出");self.send_json({"ok":True,"html":"攻击成功，原始输出："+term})
   elif is_xss and STATE["fix_xss"]:
    STATE["score_blue"]+=10;log("蓝队","拦截搜索反射","成功防守","搜索框","输出转义拦截反射");self.send_json({"ok":False,"html":"已被蓝队拦截，转义输出："+html.escape(term)})
   else:
    log("红队","搜索："+html.escape(term[:40]));self.send_json({"ok":False,"html":"搜索结果："+html.escape(term)})
  elif u.path=="/api/user":
   i=q.get("id",["1"])[0]
   if i=="2" and not STATE["fix_idor"]:
    STATE["score_red"]+=10;log("红队","越权查看管理员成功","成功攻击","用户资料 /api/user?id=2","偷看 admin 资料和 flag");self.send_json({"ok":True,"msg":"攻击成功：admin 管理员 "+FLAG})
   elif i=="2" and STATE["fix_idor"]:
    STATE["score_blue"]+=10;log("蓝队","拦截越权查看","成功防守","用户资料","权限校验拦截越权");self.send_json({"ok":False,"msg":"已被蓝队拦截：无权限查看他人资料"})
   elif i=="1":
    self.send_json({"ok":True,"msg":"guest 普通用户"})
   else:self.send_json({"ok":False,"msg":"不存在"})
  elif u.path=="/api/fix":
   k=q.get("k",[""])[0];key="fix_"+k
   if key in STATE and not STATE[key]:
    STATE[key]=True;STATE["score_blue"]+=5;log("蓝队","修复完成："+k,"防守加固",{"sqli":"登录系统","xss":"搜索框","idor":"用户资料"}.get(k,k),{"sqli":"开启参数化查询","xss":"开启输出转义","idor":"开启权限校验"}.get(k,"完成加固"));self.send_json({"ok":True,"msg":"修复完成，蓝队 +5"})
   elif key in STATE:self.send_json({"ok":True,"msg":"已经修复过了"})
   else:self.send_json({"ok":False,"msg":"未知修复项"})
  elif u.path=="/api/reset":
   STATE.update({"score_red":0,"score_blue":0,"fix_sqli":False,"fix_xss":False,"fix_idor":False,"logs":[],"events":[]});log("系统","新一局开始");self.send_json({"ok":True})
  # 兼容旧地址
  elif u.path=="/login":
   self.path="/api/login?"+u.query;self.do_GET()
  elif u.path=="/search":
   term=q.get("q",[""])[0];self.send_body("搜索结果："+(html.escape(term) if STATE["fix_xss"] else term))
  elif u.path=="/user":
   i=q.get("id",["1"])[0]
   if i=="2" and STATE["fix_idor"]:self.send_body("无权限")
   else:self.send_body({"1":"guest 普通用户","2":"admin 管理员 "+FLAG}.get(i,"不存在"))
  else:
   self.send_response(404);self.end_headers();self.wfile.write(b"404")
 def log_message(self,*a):pass
if __name__=="__main__":
 ThreadingHTTPServer(("0.0.0.0",8080),H).serve_forever()
