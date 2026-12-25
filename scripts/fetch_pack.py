"""Free download of a CC0 Quaternius pack from itch.io: python3 scripts/fetch_pack.py <page name> assets_src/packs/<page name>, then unzip into its x/ folder.
Uses the same free link as "No thanks, just take me to the downloads"."""
import sys,re,json,os,urllib.request as u,urllib.parse as q,http.cookiejar as c,html
slug,dest=sys.argv[1],sys.argv[2]
base="https://quaternius.itch.io/"+slug
o=u.build_opener(u.HTTPCookieProcessor(c.CookieJar())); o.addheaders=[("User-Agent","Mozilla/5.0")]
def get(url,data=None):
    return o.open(url,q.urlencode(data).encode() if data is not None else None,timeout=60)
tok=lambda t:html.unescape(re.search(r'name="csrf_token" value="([^"]+)"',t).group(1))
p=get(base).read().decode()
url=json.load(get(base+"/download_url",{"csrf_token":tok(p)}))["url"]
d=get(url).read().decode()
names=re.findall(r'data-upload_id="(\d+)".*?class="name"[^>]*title="([^"]+)"|title="([^"]+)" class="name"',d,re.S)
ups=[(m.group(1),d[m.end():m.end()+900]) for m in re.finditer(r'data-upload_id="(\d+)"',d)]
os.makedirs(dest,exist_ok=True)
for i,ctx in ups:
    n=re.search(r'title="([^"]+)"',ctx); n=n.group(1) if n else i
    print(slug,i,n,flush=True)
    if not re.search(r'standard|\.zip$',n,re.I) or re.search(r'source|\[pro\]',n,re.I): continue
    r=json.load(get(f"{base}/file/{i}?source=game_download",{"csrf_token":tok(d)}))
    if "url" not in r: print("  no url",r); continue
    f=os.path.join(dest,os.path.basename(n))
    with get(r["url"]) as s,open(f,"wb") as w:
        while b:=s.read(1<<20): w.write(b)
    print("  saved",f,os.path.getsize(f)>>20,"MB")
