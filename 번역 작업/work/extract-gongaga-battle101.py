from pathlib import Path
from struct import unpack_from
from hashlib import sha256
import json,sys
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline");sys.path.insert(0,str(p/"tools"))
from common.disc import Disc,image_path
from text import review
from text.ff7tools import field
areas=['GONGAGA.DAT','GOMIN.DAT','GON_I.DAT','GON_WA1.DAT','GON_WA2.DAT','GNINN.DAT','GONJUN1.DAT','GONJUN2.DAT','GNMK.DAT','GNMKF.DAT','GOSON.DAT']
report={};formations={539};proof=[]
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
   if n==1:Path("work/gongaga-battle-"+name.removesuffix(".DAT").lower()+"-scripts-101.txt").write_text(disasm,encoding="utf-8")
   if name=="GONJUN2.DAT":
    at=0x08e1;b=bytes(lay.raw[28+at:28+at+4]);assert b==bytes.fromhex("70 00 1B 02")
    proof.append({"disc":n,"field":name,"at":"0x08e1","formation":539,"bytes":b.hex(" ").upper()})
for name in areas:
 for k in ["active_encounter_tables","control_calls","encounter_bytes"]:assert report['1'][name][k]==report['2'][name][k]==report['3'][name][k],(name,k)
report.update(selected_formations=sorted(formations),raw_direct_calls_all3=proof,scope_note="곤가가11맵의 원본 활성 조우표와 세 디스크에서 바이트를 확인한 직접진형539. 저장된 기술이 실제로 모두 사용된다는 뜻은 아니다. 이야기 진행·BTLON 제어별 실제 노출과 저장 조우표를 구별한다.",no_build_or_runtime=True)
Path('work/gongaga-battle-evidence-101.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FORMATIONS',sorted(formations))
for name,info in report['1'].items():print(name,info['active_encounter_tables'],info['control_calls'])

from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene
out=Path("work/gongaga-battle-101");assert not out.exists()
scene.export(p.parent,out,read_glyph_source(dialogue_source(p)),formations=sorted(formations),revision=p.parent/RELEASE)
rows=[json.loads(l)for l in(out/"scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
from collections import Counter
print('EXPORTED_ROWS',len(rows),'KINDS',dict(Counter(r['kind']for r in rows)),'SCENES',sorted({r['scene']for r in rows}))
