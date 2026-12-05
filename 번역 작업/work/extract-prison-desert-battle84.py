from pathlib import Path
from struct import unpack_from
from hashlib import sha256
import json,sys
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline");sys.path.insert(0,str(p/"tools"))
from common.disc import Disc,image_path
from text import review
from text.ff7tools import field
areas=["JAIL1.DAT","JAIL2.DAT","JAIL3.DAT","JAIL4.DAT","JAILIN1.DAT","JAILIN2.DAT","JAILIN3.DAT","JAILIN4.DAT","JAILPB.DAT","DYNE.DAT","DESERT1.DAT","DESERT2.DAT"]
report={};formations={527};proof=[]
for n in [1,2,3]:
 report[str(n)]={}
 with image_path(p.parent/"OriginalROM-JP",n).open("rb")as h:
  d=Disc(h)
  for name in areas:
   raw=d.file("FIELD",name)[1];lay=review.read_field(raw)
   start=28+lay.pointers[5]-lay.pointers[0];end=28+lay.pointers[6]-lay.pointers[0];enc=lay.raw[start:end]
   assert len(enc)==48,(name,len(enc))
   tables=[sorted({v&0x3ff for v in unpack_from("<11H",enc,b+2)if v>>10})for b in [0,24]if enc[b]]
   for t in tables:formations.update(t)
   ev=lay.raw[28:28+lay.pointers[1]-lay.pointers[0]];_,actors,_,table,extras=unpack_from("<HBBHH",ev);first=32+actors*72+extras*4
   disasm=field.disassemble(ev[first:table],first)
   calls=[line for line in disasm.splitlines()if any(x in line for x in ["batle ","mgame ","btlon ","btltb "])]
   report[str(n)][name]={"original_sha256":sha256(raw).hexdigest(),"encounter_bytes":enc.hex(" ").upper(),"active_encounter_tables":tables,"control_calls":calls}
   if n==1:Path("work/prison-desert-"+name.removesuffix(".DAT").lower()+"-scripts-84.txt").write_text(disasm,encoding="utf-8")
   if name=="DYNE.DAT":
    at=0x0516;b=bytes(lay.raw[28+at:28+at+4]);assert b==bytes.fromhex("70 00 0F 02")
    proof.append({"disc":n,"field":name,"at":"0x0516","formation":527,"bytes":b.hex(" ").upper()})
for name in areas:
 for k in ["active_encounter_tables","control_calls","encounter_bytes"]:assert report['1'][name][k]==report['2'][name][k]==report['3'][name][k],(name,k)
report.update(selected_formations=sorted(formations),raw_direct_calls_all3=proof,scope_note="Original active table entries plus verified direct527;stored abilities are not proof all attacks run. Desert wandering fields included. Story-specific BTLON controls preserved for later interpretation.",no_build_or_runtime=True)
Path('work/prison-desert-battle-evidence-84.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FORMATIONS',sorted(formations))
for name,info in report['1'].items():print(name,info['active_encounter_tables'],info['control_calls'])

from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene
out=Path("work/prison-desert-battle-84");assert not out.exists()
scene.export(p.parent,out,read_glyph_source(dialogue_source(p)),formations=sorted(formations),revision=p.parent/RELEASE)
rows=[json.loads(l)for l in(out/"scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
seen=set()
for r in rows:
 key=tuple(r.get(k)for k in ["scene","kind","slot","actor","script"])
 if key in seen:continue
 seen.add(key)
 print(r['scene'],r['kind'],r['slot'],r['actor'],r['script'],r['entity_id'],r['japanese'],'=>',r['korean'],'FORMATIONS',r['formations'],'CANDIDATES',r['modern_candidates'])
print('RAW',len(rows),'LOCATIONS',len(seen))
