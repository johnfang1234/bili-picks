#!/usr/bin/env python3
"""B站精选：运行 python bili_picks.py ，浏览器会打开 http://127.0.0.1:8765 （只需 Python 3.8+）"""
import hashlib, html, json, random, re, ssl, threading, time, webbrowser
import http.cookiejar, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT, CACHE_HOURS = 8765, 6
TAB = [46,47,18,2,53,8,23,32,15,50,10,31,58,3,45,35,27,43,5,49,33,9,42,19,29,28,14,39,12,38,41,13,37,48,7,16,24,55,40,61,26,17,0,1,60,51,30,4,22,25,54,21,56,59,6,63,57,62,11,36,20,34,44,52]
jar = http.cookiejar.CookieJar()
ctx = ssl.create_default_context()
try:
    import certifi  # Mac 上常缺系统证书
    ctx.load_verify_locations(certifi.where())
except ImportError:
    pass
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), urllib.request.HTTPSHandler(context=ctx))
opener.addheaders = [("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"), ("Referer", "https://www.bilibili.com/")]
cache, lock, key = {}, threading.Lock(), [None, 0]

def get(url):
    with opener.open(url, timeout=15) as r:
        return json.load(r)

def wbi_key():
    if not key[0] or time.time() - key[1] > 3600:
        d = get("https://api.bilibili.com/x/frontend/finger/spi")["data"]
        for name, val in (("buvid3", d["b_3"]), ("buvid4", d["b_4"])):
            jar.set_cookie(http.cookiejar.Cookie(0, name, val, None, False, ".bilibili.com", True, True, "/", True, False, None, False, None, None, {}))
        img = get("https://api.bilibili.com/x/web-interface/nav")["data"]["wbi_img"]
        raw = "".join(u.rsplit("/", 1)[1].split(".")[0] for u in (img["img_url"], img["sub_url"]))
        key[:] = ["".join(raw[i] for i in TAB)[:32], time.time()]
    return key[0]

def num(x):
    try: return int(x)
    except (TypeError, ValueError): return 0

def clean(v):
    secs = 0
    for part in str(v.get("duration", "0")).split(":"):
        secs = secs * 60 + num(part)
    text = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s or ""))
    pic = v.get("pic", "")
    return dict(id=v["bvid"], title=text(v.get("title")), up=v.get("author", ""), play=num(v.get("play")),
                like=num(v.get("like")), fav=num(v.get("favorites")), secs=secs, date=num(v.get("pubdate")),
                info=text(v.get("tag")) + " " + text(v.get("description")),
                pic="https:" + pic if pic.startswith("//") else pic)

def search(q, mode=""):
    with lock:  # 一次只发一个请求，避免被风控
        if (mode, q) in cache and time.time() - cache[mode, q][0] < CACHE_HOURS * 3600:
            return cache[mode, q][1]
        found = []
        for order, page in ((("pubdate", 1), ("totalrank", 1)) if mode == "up" else (("totalrank", 1), ("totalrank", 2), ("click", 1))):
            p = dict(search_type="video", keyword=re.sub(r"[!'()*]", "", q), order=order, page=page, wts=int(time.time()))
            query = urllib.parse.urlencode(sorted(p.items()), quote_via=urllib.parse.quote)
            sign = hashlib.md5((query + wbi_key()).encode()).hexdigest()
            res = get("https://api.bilibili.com/x/web-interface/wbi/search/type?" + query + "&w_rid=" + sign)
            if res.get("code") != 0 or "v_voucher" in res.get("data", {}):
                raise RuntimeError("B站拒绝了请求（风控），请过一会儿再试")
            found += [clean(v) for v in res["data"].get("result") or [] if v.get("bvid")]
            time.sleep(random.uniform(1, 2))
        cache[mode, q] = (time.time(), found)
        return found

PAGE = r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>B站精选</title>
<style>
:root{color-scheme:light dark;--bg:#fff;--ink:#18191c;--sub:#9499a0;--chip:#f1f2f3;--blue:#00aeec}
@media(prefers-color-scheme:dark){:root{--bg:#17181a;--ink:#e7e9eb;--sub:#8f959c;--chip:#2a2c30}}
body{margin:0 auto;max-width:2400px;padding:0 clamp(16px,4.8vw,110px) 48px;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,"PingFang SC",sans-serif}
button,input,textarea{font:inherit;color:inherit;background:var(--chip);border:0;border-radius:6px;padding:7px 14px;cursor:pointer}
input,textarea{cursor:text}textarea{width:100%;box-sizing:border-box}
nav{position:sticky;top:0;z-index:2;background:var(--bg);display:flex;flex-wrap:wrap;gap:8px;padding:14px 0}
nav .on{background:var(--blue);color:#fff}
main{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:48px 20px}article{min-width:0;position:relative}
.cover{display:block;position:relative;aspect-ratio:16/9;border-radius:8px;overflow:hidden;background:var(--chip)}
img{width:100%;height:100%;object-fit:cover}
.bar{position:absolute;inset:auto 0 0;display:flex;gap:12px;padding:28px 10px 7px;color:#fff;font-size:13px;background:linear-gradient(transparent,#000e)}
.bar span:last-child{margin-left:auto}
.title{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin:10px 2px 6px;color:var(--ink);text-decoration:none;font-size:15px;line-height:22px;height:44px}
.meta{display:flex;gap:6px;align-items:center;color:var(--sub);font-size:13px;white-space:nowrap;overflow:hidden}
.tag{color:#f26b1f;background:#f26b1f1f;border-radius:3px;padding:0 4px}
.meta .who{overflow:hidden;text-overflow:ellipsis}.meta .date{flex:none;margin-left:auto}
.done{position:absolute;top:8px;right:8px;padding:3px 10px;font-size:12px;background:#000b;color:#fff}
@media(hover:hover){.done{opacity:0}article:hover .done,.done:focus-visible{opacity:1}}
label{display:inline-block;margin:4px 12px 4px 0}input[type=number]{width:90px}#box{margin-bottom:20px}nav .gear{margin-left:auto}
@media(max-width:900px){main{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:700px){main{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
<nav id="tabs"></nav>
<div id="box" hidden><div id="nums"></div>
<p>关注的博主（填 B 站上的完整名字，逗号分隔）<textarea id="ups"></textarea></p>
<p id="own">本类别的搜索词<textarea id="q"></textarea>标题或简介必须包含其一（可留空）<textarea id="must"></textarea></p><p>标题排除<textarea id="ban"></textarea></p>
<button id="save">保存并刷新</button> <button id="del">删除本类别</button> <button id="reset">清空“看过”记录</button></div>
<main id="list"></main><p id="msg" role="status"></p>
<script>
const $=i=>document.getElementById(i), split=s=>s.split(/[,，]/).map(x=>x.trim().toLowerCase()).filter(Boolean);
const def={play:20000,like:1000,mins:3,months:18,max:24,ups:"",ban:"震惊,暴富,月入,带货,抽奖,鬼畜",topics:{
"AI大模型应用":{q:"AI大模型应用实战,AI智能体教程,Claude使用教程,DeepSeek应用",must:"ai,大模型,智能体,claude,deepseek,gpt"},
"教育":{q:"AI辅助教学,课堂教学设计,教育心理学,国际中文教学",must:"教学,教育,课堂,老师,学习"}}};
const more={"金融":{q:"金融知识科普,理财入门,宏观经济解读",must:"金融,理财,经济,投资"},
"民生":{q:"民生热点解读,社会民生观察",must:""},
"生活技巧":{q:"实用生活技巧,生活小妙招,收纳整理",must:""}};
const load=(k,d)=>{try{return JSON.parse(localStorage[k])||d}catch(e){return d}};
let cfg=load("cfg2",null);
if(!cfg){const old=load("cfg",{});cfg={...def,...old,max:24,topics:{...def.topics,...old.topics,...more}};cfg.ban=split(cfg.ban).filter(w=>w!=="赚钱").join(",")}
const store=()=>localStorage.cfg2=JSON.stringify(cfg), MINE="我关注的", ALL="全部";
let seen=load("seen",[]), cur=ALL, data={}, run=0;
const names={play:"最低播放",like:"最低点赞",mins:"最短分钟",months:"最近几个月",max:"每次最多几个"};
for(const k in names){const l=document.createElement("label");l.textContent=names[k]+" ";const i=document.createElement("input");i.type="number";i.id=k;l.append(i);$("nums").append(l)}
function el(t,text){const e=document.createElement(t);e.textContent=text||"";return e}
const wan=n=>n>=10000?(n/10000).toFixed(1)+"万":String(n);
const two=n=>String(n).padStart(2,"0");
const clock=n=>n<3600?Math.floor(n/60)+":"+two(n%60):Math.floor(n/3600)+":"+two(Math.floor(n/60)%60)+":"+two(n%60);
const followed=v=>split(cfg.ups).includes(v.up.toLowerCase());
function rank(name){
 const mine=name===MINE, all=data[name]||[], t=cfg.topics[name]||{must:""}, must=split(t.must), ban=split(cfg.ban+",illustrator"), since=Date.now()/1000-cfg.months*2592000;
 const score=v=>(v.fav+v.like)/(v.play||1);
 const sex=/性爱|性生活|性感|性福|性癖|性行为|做爱|约炮|一夜情|两性|混浴|裸泡|裸体|全裸|真裸|裸露|裸照|色情|情色|福利姬|擦边|比基尼|内衣|黑丝|美腿|美胸|巨乳|成人用品|porn|nsfw|\bsex/i;
 const list=all.filter(v=>{if(seen.includes(v.id)||v.date<since)return false;
  if(sex.test(v.title+" "+v.info))return false;
  if(mine)return followed(v);
  const n=v.title.toLowerCase(), f=n+" "+v.info.toLowerCase();
  if(must.length&&!must.some(w=>f.includes(w))||ban.some(w=>n.includes(w))||v.secs<cfg.mins*60)return false;
  return followed(v)||v.play>=cfg.play&&v.like>=cfg.like})
  .sort((a,b)=>mine?b.date-a.date:followed(b)-followed(a)||score(b)-score(a)).slice(0,cfg.max);
 return list}
function card(v){
const c=el("article"),cover=el("a"),img=el("img"),bar=el("div"),title=el("a",v.title),m=el("div"),x=el("button","看过了");x.className="done";
  cover.className="cover";title.className="title";title.title=v.title;bar.className="bar";m.className="meta";
  cover.href=title.href="https://www.bilibili.com/video/"+v.id;cover.target=title.target="_blank";
  img.referrerPolicy="no-referrer";img.loading="lazy";img.src=v.pic.includes("hdslb.com")&&!v.pic.includes("@")?v.pic+"@672w_378h_1c.webp":v.pic;img.onerror=()=>{img.onerror=null;img.src=v.pic};img.alt=v.title;
  bar.append(el("span","▶ "+wan(v.play)),el("span","★ "+wan(v.fav)),el("span",clock(v.secs)));cover.append(img,bar);
  const tag=followed(v)?"已关注":v.like>=10000?Math.floor(v.like/10000)+"万点赞":"";
  if(tag){const s=el("span",tag);s.className="tag";m.append(s)}
  const d=new Date(v.date*1000);const who=el("span",v.up),date=el("span",(d.getMonth()+1)+"月"+d.getDate()+"日");who.className="who";date.className="date";m.append(who,date);
  x.onclick=()=>{seen.push(v.id);localStorage.seen=JSON.stringify(seen);c.remove()};
  c.append(cover,title,m,x);return c}
let shown=new Set(), count={};
function show(name){
 for(const v of rank(name)){
  if((count[name]||0)>=cfg.max)break;
  if(shown.has(v.id))continue;
  shown.add(v.id);count[name]=(count[name]||0)+1;$("list").append(card(v))}}
function tab(text,fn,on){const b=el("button",text);if(on)b.className="on";b.onclick=fn;return b}
function addTopic(){
 const f=el("form"),n=el("input"),k=el("input");n.placeholder="类别名称";k.placeholder="搜索词（可不填）";n.required=true;
 f.append(n,k,el("button","添加"));$("tabs").append(f);n.focus();
 f.onsubmit=e=>{e.preventDefault();const name=n.value.trim();if(!name||name===MINE||name===ALL)return;
  if(!cfg.topics[name])cfg.topics={[name]:{q:k.value.trim()||name,must:""},...cfg.topics};cur=name;store();go()}}
async function go(){
 const id=++run, mine=cur===MINE;
 for(const k in names)$(k).value=cfg[k];
 $("ups").value=cfg.ups;$("ban").value=cfg.ban;$("q").value=cfg.topics[cur]?.q||"";$("must").value=cfg.topics[cur]?.must||"";
 $("own").hidden=$("del").hidden=!cfg.topics[cur];
 const pick=n=>()=>{cur=n;go()};
 const add=tab("＋ 添加类别",()=>{add.disabled=true;addTopic()});
 const gear=tab("⚙ 筛选设置",()=>{$("box").hidden=!$("box").hidden;scrollTo(0,0)});gear.className="gear";
 $("tabs").replaceChildren(...[ALL,...Object.keys(cfg.topics),MINE].map(n=>tab(n,pick(n),n===cur)),add,gear);
 data={};shown=new Set();count={};$("list").replaceChildren();$("msg").textContent="";
 if(mine&&!split(cfg.ups).length){$("msg").textContent="还没有关注的博主。在设置里填入名字后保存。";$("box").hidden=false;return}
 // 各类别的搜索词轮流读取，“全部”里内容自然混合
 const groups=(cur===ALL?Object.keys(cfg.topics):[cur]).map(n=>[n,split(mine?cfg.ups:cfg.topics[n].q)]), jobs=[];
 for(let i=0;groups.some(g=>i<g[1].length);i++)for(const [n,w] of groups)if(w[i])jobs.push([n,w[i]]);
 let failed="";
 for(const [name,q] of jobs){
  try{const r=await (await fetch("/search?q="+encodeURIComponent(q)+(mine?"&mode=up":""))).json();if(id!==run)return;if(r.error)throw Error(r.error);
   data[name]=data[name]||[];data[name].push(...r.filter(v=>!data[name].some(o=>o.id===v.id)));show(name)}
  catch(e){if(id!==run)return;failed=e.message}}
 $("msg").textContent=failed?"部分内容读取失败："+failed:shown.size?"":"没有符合条件的视频，可以在设置里降低门槛。"}
$("save").onclick=()=>{for(const k in names)cfg[k]=Number($(k).value);cfg.ban=$("ban").value;cfg.ups=$("ups").value;
 if(cfg.topics[cur])Object.assign(cfg.topics[cur],{q:$("q").value,must:$("must").value});store();go()};
$("del").onclick=()=>{if(!cfg.topics[cur])return;delete cfg.topics[cur];cur=Object.keys(cfg.topics)[0]||MINE;store();go()};
$("reset").onclick=()=>{seen=[];localStorage.seen="[]";show()};
go();
</script></html>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        kind, body = "text/html", PAGE
        if u.path == "/search":
            q = urllib.parse.parse_qs(u.query).get("q", [""])[0][:50]
            try: data = search(q, urllib.parse.parse_qs(u.query).get("mode", [""])[0])
            except Exception as e: data = {"error": str(e)}
            kind, body = "application/json", json.dumps(data, ensure_ascii=False)
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())
    def log_message(self, *a): pass

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print(f"打开 http://127.0.0.1:{PORT} ，按 Ctrl+C 退出")
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    server.serve_forever()
