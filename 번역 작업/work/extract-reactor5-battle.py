from pathlib import Path
import sys,json
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(p))
from font.psx_pages import read_glyph_source
from text import scene
out=Path("work/reactor5-approach-battle")
if not out.exists():
    scene.export(p.parent,out,read_glyph_source(p/"Work/Font-Dialogue"),formations=[*range(332,344),367],revision=p/"Work/Opening-Translation-Test")
seen=set()
for line in (out/"scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    r=json.loads(line)
    key=tuple(r[k] for k in ("scene","kind","slot","actor","script","japanese","korean"))
    if key in seen:
        continue
    seen.add(key)
    mods=";".join(x["edition"]+" "+x["id"]+" "+x["korean"] for x in r["modern_candidates"][:3])
    print(*key,r["formations"],mods,sep=" | ")

