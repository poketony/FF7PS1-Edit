from pathlib import Path
from struct import unpack_from
from hashlib import sha256
from collections import Counter
import json,re,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,image_path
from text import review,scene
from text.ff7tools import field
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
w=Path('work');out=w/'nibel-battle-129';assert not out.exists()
areas=list(json.loads((w/'nibel-reading-plan-128.json').read_text('utf-8'))['maps'])
report={};formations=set();proof=[]
for n in [1,2,3]:
 report[str(n)]={}
 cached_top=json.loads((w/f'nibel-revisit-topology-disc{n}-114.json').read_text('utf-8-sig'))
 with image_path(p.parent/'OriginalROM-JP',n).open('rb')as h:
  d=Disc(h)
  for name in areas:
   raw=d.file('FIELD',name)[1];assert sha256(raw).hexdigest()==cached_top[name]['original_field_sha256'],(n,name,'원본이기존캐시와다름');lay=review.read_field(raw)
   start=28+lay.pointers[5]-lay.pointers[0];end=28+lay.pointers[6]-lay.pointers[0];enc=lay.raw[start:end];assert len(enc)==48
   tables=[sorted({v&0x3ff for v in unpack_from('<11H',enc,b+2)if v>>10})for b in [0,24]if enc[b]]
   for t in tables:formations.update(t)
   ev=lay.raw[28:28+lay.pointers[1]-lay.pointers[0]];_,actors,_,table,extras=unpack_from('<HBBHH',ev);first=32+actors*72+extras*4
   disasm=field.disassemble(ev[first:table],first)
   calls=[line for line in disasm.splitlines()if any(x in line for x in ['batle ','mgame ','btlon ','btltb '])]
   for line in calls:
    m=re.fullmatch(r'([0-9a-f]+): batle ([0-9a-f]{2}) ([0-9a-f]{2}) ([0-9a-f]{2})',line)
    if m:
     assert m[2]=='00',line
     at=int(m[1],16);f=int(m[3],16)+256*int(m[4],16);b=bytes(ev[at:at+4]);assert b==bytes([0x70,0,f&255,f>>8])
     formations.add(f);proof.append({'disc':n,'field':name,'at':'0x'+m[1],'formation':f,'bytes':b.hex(' ').upper()})
   report[str(n)][name]={'original_sha256':sha256(raw).hexdigest(),'encounter_bytes':enc.hex(' ').upper(),'active_encounter_tables':tables,'control_calls':calls}
for name in areas:
 for k in ['active_encounter_tables','control_calls','encounter_bytes']:assert report['1'][name][k]==report['2'][name][k]==report['3'][name][k],(name,k)
report.update(selected_formations=sorted(formations),raw_direct_calls_all3=proof,scope_note='니블60맵 원본 활성조우표와 즉시값 batle 호출. 저장된 적별 기술 목록은 실제 AI 사용·화면 노출의 증명이 아니며 후속 분석에서 구별.',no_build_or_runtime=True)
(w/'nibel-battle-evidence-129.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('진형',sorted(formations))
for name,info in report['1'].items():
 if info['active_encounter_tables']or info['control_calls']:print(name,info['active_encounter_tables'],info['control_calls'])
assert formations and len(areas)==60
scene.export(p.parent,out,read_glyph_source(dialogue_source(p)),formations=sorted(formations),revision=p.parent/RELEASE)
rows=[json.loads(l)for l in(out/'scene-lines.jsonl').read_text('utf-8').splitlines()]
print('추출변형행',len(rows),'종류',dict(Counter(r['kind']for r in rows)),'장면',sorted({r['scene']for r in rows}))
