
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
w=Path('work');out=w/'temple-battle-extraction160';assert not out.exists()
areas=['JTEMPL.DAT', 'JTEMPLB.DAT', 'JTEMPLC.DAT', 'JTMPIN1.DAT', 'JTMPIN2.DAT', 'KURO_1.DAT', 'KURO_10.DAT', 'KURO_11.DAT', 'KURO_12.DAT', 'KURO_2.DAT', 'KURO_3.DAT', 'KURO_4.DAT', 'KURO_5.DAT', 'KURO_6.DAT', 'KURO_7.DAT', 'KURO_8.DAT', 'KURO_82.DAT', 'KURO_9.DAT'];report={};forms=set();proof=[]
for d in (1,2,3):
 report[str(d)]={};top=json.loads((w/f'ancients-temple-topology-disc{d}-152.json').read_text('utf8'))
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as h:
  disc=Disc(h)
  for m in areas:
   raw=disc.file('FIELD',m)[1];assert sha256(raw).hexdigest()==top[m]['original_field_sha256'];lay=review.read_field(raw);ev=lay.raw[28:28+lay.pointers[1]-lay.pointers[0]]
   _,actors,_,table,extras=unpack_from('<HBBHH',ev);start=32+actors*72+extras*4;body=field.disassemble(ev[start:table],start)
   assert body==json.loads((w/f'ancients-temple-event-scripts-disc{d}-152.json').read_text('utf8'))[m]
   entries=[]
   for line in body.splitlines():
    match=re.fullmatch(r'([0-9a-f]+): batle ([0-9a-f]{2}) ([0-9a-f]{2}) ([0-9a-f]{2})',line)
    if not match:continue
    assert match[2]=='00';formation=int(match[3],16)+256*int(match[4],16);at=int(match[1],16);rawcall=bytes(ev[at:at+4]);assert rawcall==bytes([0x70,0,formation&255,formation>>8]);forms.add(formation)
    item={'disc':d,'field':m,'at':'0x'+match[1],'formation':formation,'bytes':rawcall.hex(' ').upper()};proof.append(item);entries.append(item)
   e_start=28+lay.pointers[5]-lay.pointers[0];e_end=28+lay.pointers[6]-lay.pointers[0];enc=lay.raw[e_start:e_end]
   tables=[sorted({v&0x3ff for v in unpack_from('<11H',enc,b+2)if v>>10})for b in (0,24)if enc[b]]
   report[str(d)][m]={'original_field_sha256':sha256(raw).hexdigest(),'direct_calls':entries,'active_random_encounter_tables_read_but_not_added_to_this_direct_scope':tables,'battle_control_calls':[line for line in body.splitlines()if re.search(r'\b(btlmd|btltb|btlon)\b',line)]}
assert sorted(forms)==[644,645,648,649,652],forms
for m in areas:
 for key in ['active_random_encounter_tables_read_but_not_added_to_this_direct_scope','battle_control_calls']:assert len({json.dumps(report[str(d)][m][key],sort_keys=True)for d in (1,2,3)})==1
report.update(selected_formations=sorted(forms),raw_direct_calls_all3=proof,scope='신전18맵 직접 즉시값 BATLE5진형. 랜덤조우 테이블은 별도 읽고 아직 이번 번역 범위에 합산하지 않음.',no_build_or_runtime=True)
(w/'temple-battle-source-evidence160.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
scene.export(p.parent,out,read_glyph_source(dialogue_source(p)),formations=sorted(forms),revision=p.parent/RELEASE)
rows=[json.loads(l)for l in(out/'scene-lines.jsonl').read_text('utf8').splitlines()]
print('진형',sorted(forms),'저장행',len(rows),'종류',dict(Counter(r['kind']for r in rows)),'장면',sorted({r['scene']for r in rows}))
