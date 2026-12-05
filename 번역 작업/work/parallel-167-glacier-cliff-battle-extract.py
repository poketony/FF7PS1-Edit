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
w=Path('work');prefix='parallel-167-glacier-cliff-battle-';out=w/(prefix+'extraction');assert not out.exists()
areas=list(json.loads((w/'glacier-cliff-scope-165.json').read_text('utf-8-sig'))['maps']);assert len(areas)==30
report={};forms=set();direct_forms=set();random_forms=set();proof=[]
for d in (1,2,3):
 report[str(d)]={};top=json.loads((w/f'glacier-cliff-topology-disc{d}-165.json').read_text('utf-8-sig'));saved=json.loads((w/f'glacier-cliff-event-scripts-disc{d}-165.json').read_text('utf-8-sig'))
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as h:
  disc=Disc(h)
  for m in areas:
   raw=disc.file('FIELD',m)[1];assert sha256(raw).hexdigest()==top[m]['original_field_sha256'];lay=review.read_field(raw);ev=lay.raw[28:28+lay.pointers[1]-lay.pointers[0]]
   _,actors,_,table,extras=unpack_from('<HBBHH',ev);start=32+actors*72+extras*4;body=field.disassemble(ev[start:table],start);assert body==saved[m]
   entries=[];dynamic=[]
   for line in body.splitlines():
    match=re.fullmatch(r'([0-9a-f]+): batle ([0-9a-f]{2}) ([0-9a-f]{2}) ([0-9a-f]{2})',line)
    if not match:continue
    if match[2]!='00':dynamic.append(line);continue
    form=int(match[3],16)+256*int(match[4],16);at=int(match[1],16);call=ev[at:at+4];assert call==bytes([0x70,0,form&255,form>>8]);forms.add(form);direct_forms.add(form)
    q={'disc':d,'field':m,'at':'0x'+match[1],'formation':form,'bytes':call.hex(' ').upper()};proof.append(q);entries.append(q)
   enc_at=28+lay.pointers[5]-lay.pointers[0];enc_end=28+lay.pointers[6]-lay.pointers[0];enc=lay.raw[enc_at:enc_end];assert len(enc)==48,(m,len(enc))
   controls=[line for line in body.splitlines()if re.search(r'\b(btlmd|btltb|btlon)\b',line)]
   selector_calls=[{'at':'0x'+z[1],'table':int(z[2],16)}for line in body.splitlines()if(z:=re.fullmatch(r'([0-9a-f]+): btltb ([0-9a-f]{2})',line))]
   selectors={0}|{q['table']for q in selector_calls};assert selectors<={0,1},(m,selectors)
   tables=[]
   for n in [0,1]:
    b=n*24;enabled,rate=enc[b:b+2];assert enabled in[0,1],(m,n,enabled);vals=unpack_from('<10H',enc,b+2);padding=enc[b+22:b+24]
    es=[{'entry':j,'group':'standard'if j<6 else['back_attack_1','back_attack_2','side_attack','both_sides'][j-6],'raw_u16':v,'probability':v>>10,'formation':v&0x3ff}for j,v in enumerate(vals)]
    selected=bool(enabled and rate and n in selectors);chosen=[q['formation']for q in es if q['probability']>0]if selected else[];forms.update(chosen);random_forms.update(chosen)
    tables.append({'table':n,'section_offset':hex(enc_at+b),'raw_24bytes':enc[b:b+24].hex(' ').upper(),'enabled':enabled,'main_rate':rate,'static_selector_evidence':'default_table0'if n==0 else('explicit_BTLTB1'if n in selectors else'no_static_selector'),'included_configuration':selected,'entries':es,'positive_weight_selected_formations':sorted(set(chosen)),'padding_bytes_excluded':padding.hex(' ').upper()})
   report[str(d)][m]={'original_field_sha256':sha256(raw).hexdigest(),'direct_calls':entries,'dynamic_battle_calls_not_resolved':dynamic,'encounter_section_offset':hex(enc_at),'encounter_section_length':len(enc),'tables':tables,'table_selector_calls':selector_calls,'battle_control_calls':controls,'actual_runtime_or_reachability_checked':False}
for m in areas:
 for key in['direct_calls','dynamic_battle_calls_not_resolved','encounter_section_offset','tables','table_selector_calls','battle_control_calls']:
  vals=[report[str(d)][m][key]for d in[1,2,3]]
  if key=='direct_calls':vals=[[{k:v for k,v in q.items()if k!='disc'}for q in z]for z in vals]
  assert len({json.dumps(v,sort_keys=True)for v in vals})==1,(m,key)
report.update(selected_formations=sorted(forms),direct_formations=sorted(direct_forms),configured_random_formations=sorted(random_forms),raw_direct_calls_all3=proof,scope='30맵 직접 즉시값 BATLE + enabled1/main rate양수/entry확률양수인 기본0 또는 BTLTB로 정적선택된 표. 각표10진형+padding분리. 실제게임진입/분기도달/화면관찰은 미검증.',technical_reference='https://ff7-mods.github.io/ff7-flat-wiki/FF7/Field/Encounter',no_build_or_runtime=True)
f=w/(prefix+'source-evidence.json');assert not f.exists();f.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
scene.export(p.parent,out,read_glyph_source(dialogue_source(p)),formations=sorted(forms),revision=p.parent/RELEASE)
rows=[json.loads(l)for l in(out/'scene-lines.jsonl').read_text('utf-8-sig').splitlines()];key=lambda r:tuple(r.get(k)for k in['scene','kind','slot','actor','script']);print('direct',sorted(direct_forms),'random',sorted(random_forms),'all',sorted(forms));print('raw',len(rows),'unique',len({key(r)for r in rows}),'kinds',dict(Counter(r['kind']for r in rows)),'scenes',sorted({r['scene']for r in rows}))
for m,info in report['1'].items():
 if info['direct_calls']or any(t['included_configuration']for t in info['tables']):print(m,'direct',[q['formation']for q in info['direct_calls']],'tables',[(t['table'],t['enabled'],t['main_rate'],t['positive_weight_selected_formations'],t['padding_bytes_excluded'])for t in info['tables']])
