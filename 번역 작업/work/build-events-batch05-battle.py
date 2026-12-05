from pathlib import Path
import json,re
from collections import Counter
w=Path("work")
draft={}
for line in (w/"events-batch-05-battle.txt").read_text(encoding="utf-8-sig").splitlines():
    if line:
        n,kind,slot,korean,note=line.split("|",4)
        draft[int(n),kind,int(slot)]=korean,note
rows={}
for line in (w/"reactor5-approach-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    r=json.loads(line)
    key=(r["scene"],r["kind"],r["slot"])
    if 1 in r["discs"]:
        assert key not in rows,key
        rows[key]=r
assert set(rows)==set(draft)
md=(w/"events-batch-05-battle-intro.md").read_text(encoding="utf-8-sig").rstrip()
q=chr(96)
table=[]
sets=set()
for key,(korean,note) in draft.items():
    r=rows[key]
    sets.update(r["formations"])
    cells=[f'{key[0]} · {key[1]}/{key[2]} · {r["entity_id"]}',
        ", ".join(str(x) for x in r["formations"]),r["japanese"],r["korean"],korean,note]
    assert all(c is not None and "|" not in c for c in cells)
    assert re.findall(r"\{[^{}]*\}",korean)==re.findall(r"\{[^{}]*\}",r["japanese"])
    for i in (2,3,4):cells[i]=q+cells[i]+q
    table.append("| "+" | ".join(cells)+" |")
assert sets==set(range(332,344))|{367}
(w/"events-batch-05-battle.md").write_text(md+"\n"+"\n".join(table)+"\n",encoding="utf-8")
print("battle",len(table))

