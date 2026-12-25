"""Downloads and unpacks the CC0 recordings used by the effects and voices. Pages whose licence is not CC0 are skipped. Run: python3 scripts/fetch_sounds.py"""
import re,subprocess,os,html
from concurrent.futures import ThreadPoolExecutor
S="20-sword-sound-effects-attacks-and-clashes swishes-sound-pack fantasy-weapons-and-apparel-sfx-library battle-sound-effects 10-impactshield-blocks impact punch fantozzis-footsteps-grasssand-stone metal-footsteps-on-concrete rpg-sound-pack 35-wooden-crackshitsdestructions ripping-into-meat footsteps-leather-cloth-armor female-rpg-voice-starter-pack female-hurt-grunts-groans".split()
out=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../assets_src/packs/oga-sfx")
def one(s):
    h=subprocess.run(["curl","-sL","--max-time","40","-A","Mozilla/5.0","https://opengameart.org/content/"+s],capture_output=True).stdout.decode("utf8","ignore")
    lic=re.findall(r"license-name'?\"?>([^<]+)",h)
    urls=list(dict.fromkeys(re.findall(r'href="(https://opengameart.org/sites/default/files/[^"]+\.(?:zip|7z|rar|ogg|wav|mp3|flac))"',h)))
    if "CC0" not in lic: return s,lic,"SKIP"
    d=f"{out}/{s}";os.makedirs(d,exist_ok=True);r=[]
    for u in urls:
        f=d+"/"+re.sub(r"[^\w.-]","_",html.unescape(u.split("/")[-1]))
        subprocess.run(["curl","-sL","--retry","3","-A","Mozilla/5.0","-o",f,u])
        if f.endswith((".zip",".7z")): subprocess.run(["7z","x","-y","-bso0","-bsp0",f"-o{d}/x_{os.path.basename(f).rsplit(chr(46),1)[0]}",f])
        r.append((os.path.basename(f),os.path.getsize(f)//1024 if os.path.exists(f) else 0))
    return s,lic,r
with ThreadPoolExecutor(5) as e:
    for r in e.map(one,S): print(*r)
