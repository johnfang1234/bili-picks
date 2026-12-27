import json, os, sys, bili_picks as b

cfg = json.load(open("config.json", encoding="utf-8"))
split = lambda s: [x.strip().lower() for x in s.replace("，", ",").split(",") if x.strip()]
jobs = [(q, "") for t in cfg["topics"].values() for q in split(t["q"])] + [(q, "up") for q in split(cfg["ups"])]
data = {"config": cfg}
for q, mode in jobs:
    try:
        data[("up:" if mode else "") + q] = b.search(q, mode)
    except Exception as e:
        print("失败：", q, e)
if sum(len(v) for k, v in data.items() if k != "config") == 0:
    sys.exit("一个视频也没抓到，保留上一次的网页")

page = b.PAGE
def rep(old, new):
    global page
    assert old in page, old
    page = page.replace(old, new, 1)
rep('await (await fetch("/search?q="+encodeURIComponent(q)+(mine?"&mode=up":""))).json()', '((await db)[(mine?"up:":"")+q]||[])')
rep("go();\n</script>", 'const db=fetch("data.json",{cache:"no-cache"}).then(r=>r.json());\ndb.then(d=>{cfg.topics=d.config.topics;cfg.ups=d.config.ups;go()});\n</script>')
rep("add,gear)", "gear)")
rep("</style>", "#own,#del,#ups,#box p:has(#ups){display:none}\n</style>")
os.makedirs("site", exist_ok=True)
open("site/index.html", "w", encoding="utf-8").write(page)
json.dump(data, open("site/data.json", "w", encoding="utf-8"), ensure_ascii=False)
