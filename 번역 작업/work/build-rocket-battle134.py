from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
import json,re,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import native_fonts
from text import kernel,scene
w=Path('work');load=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'));dump=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
data=[json.loads(l)for l in(w/'rocket-battle-134/scene-lines.jsonl').read_text(encoding='utf8').splitlines()];choices=load('rocket-battle-decisions-134.json');refs=load('rocket-battle-exact-term-candidates-134.json');proof=load('rocket-battle-AI-evidence-134.json');groups=defaultdict(list)
fields=['scene','kind','slot','actor','script'];key=lambda r:tuple(r[k]for k in fields)
for r in data:groups[key(r)].append(r)
font=read_glyph_source(dialogue_source(p));codes_by_disc={};font_proof=[]
for d in [1,2,3]:
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as j,image_path(p.parent/'OriginalROM',d).open('rb')as k:
  jp=Disc(j).file('INIT','WINDOW.BIN')[1];base=Disc(k).file('INIT','WINDOW.BIN')[1];current=PatchedDisc(k,(p.parent/RELEASE/f'FF7-Korean-Revision-Disc{d}.ppf').read_bytes()).file('INIT','WINDOW.BIN')[1]
  bc,_=scene.battle_codes(base,jp,font);cc,_=scene.battle_codes(current,jp,font);matcher_count=len(cc)
  def tiles(raw):
   widths,banks=native_fonts(raw);result={};at=0
   for bank,count,img in banks:
    for i in range(count):
     token=bytes([i])if bank=='base'else bytes.fromhex(bank)+bytes([i]);x=i%21*12;y=i//21*12
     result[token]=(img.crop((x,y,x+12,y+12)).tobytes(),widths[at+i])
    at+=count
   return result
  bt=tiles(base);ct=tiles(current);changed=[raw for raw in bt if bt[raw]!=ct[raw]]
  assert [raw.hex()for raw in changed]==['3d','dd','df','fdc8','fdcb']
  inherited={}
  for char,raw in bc.items():
   if char not in cc and bt[raw]==ct[raw]:cc[char]=raw;inherited[char]=raw.hex().upper()
  assert set(inherited)=={'.','해','핸','험','헤'}
  # Local read-only comparison image was inspected: DF remains a left parenthesis, with a different raster.
  assert '('not in cc and bc['(']==bytes.fromhex('DF');cc['(']=bc['(']
  codes_by_disc[d]=cc
  used={raw for r in data if d in r['discs']for raw,glyph in kernel.tokens(bytes.fromhex(r['patched_hex']))if glyph}
  assert [raw.hex()for raw in changed if raw in used]==['dd','df']
  font_proof.append({'disc':d,'original_window_sha256':sha256(jp).hexdigest(),'base_window_sha256':sha256(base).hexdigest(),'current_window_sha256':sha256(current).hexdigest(),'base_and_current_native_matcher_codes_same':False,'base_code_count':len(bc),'current_matcher_code_count':matcher_count,'current_verified_code_count':len(cc),'inherited_unchanged_bitmap_and_width_slots':inherited,'visually_confirmed_changed_slots':{'DD':'「','DF':'(', 'image':'work/nibel-battle-font-slots-129.png','review':'134에서이미지를다시직접읽음'},'changed_native_slots':[raw.hex().upper()for raw in changed],'changed_slots_used_by_current_selected_text':['DD','DF'],'current_text_reading_basis':'Extract uses immutable original Korean large_reading. Every used native tile/width is unchanged except DD/DF; visually inspected DD remains an opening quote and DF an opening parenthesis. Thus the selected current text labels retain their reading basis. Native matcher hash-guard loss is not treated as actual glyph absence.'})
usage={};mode24=[];message_count=0
for ns,info in proof['scenes'].items():
 used=defaultdict(list);manip=defaultdict(list)
 for a in info['enemy_records']:
  for v in a['manipulate_berserk_attack_ids']:manip[v].append({'actor':a['actor'],'enemy_id':a['entity_id']})
 for bank in ['scripts','formation_scripts']:
  for sc in info[bank]:
   message_count+=sc['message_93_count']
   for call in sc['calls_92']:
    q=call['immediate_last_two_pushes'];loc={'bank':bank,'entries':sc['entries'],'offset_in_scene':call['offset_in_scene'],'at':call['at']}
    if q is None:
     assert int(ns)==204 and sc['entries']==[[1,1]]and call['at']=='0x0153'
     ins=sc['instructions'];assert ins['0x0150']=='02 00 00'and ins['0x014e']=='60 20'
     assignments={at:int.from_bytes(bytes.fromhex(code)[1:],'little')for at,code in ins.items()if code.startswith('61 ')}
     assert set(assignments.values())=={737,736,277}
     for v in assignments.values():used[v].append({**loc,'dynamic_local0':True,'assigned_values':[737,736,277],'source_register_write_offsets':assignments})
    elif q['mode']==32:used[q['value']].append(loc)
    else:
     assert int(ns)==150 and q=={'mode':36,'value':0};mode24.append({'scene':150,**loc,'meaning':'메시지 표시 대기.기술ID0호출이아님.'})
 usage[int(ns)]={'AI_calls':dict(used),'manipulate_berserk':dict(manip)}
assert message_count==7 and len(mode24)==4
exports=[];held=[];capacity=[];stats=Counter();messages=[];variants=[]
for loc,rs in groups.items():
 for f in ['japanese','japanese_hex','entity_id','formations','status']:assert all(r[f]==rs[0][f]for r in rs),(loc,f)
 r=dict(rs[0]);r['discs']=sorted({d for q in rs for d in q['discs']});assert r['discs']==[1,2,3]
 r.update(apply=False,current_basis_disc=1,current_by_disc={str(d):q['korean']for q in rs for d in q['discs']},current_hex_by_disc={str(d):q['patched_hex']for q in rs for d in q['discs']},same_source_hex_formations_all3=True)
 assert len(set(r['current_hex_by_disc'].values()))==1,(loc,'현재hex')
 if len(set(r['current_by_disc'].values()))>1:variants.append({'location':list(loc),'current_by_disc':r['current_by_disc'],'current_hex_by_disc':r['current_hex_by_disc']})
 choice=choices[r['japanese']];ko=choice['text'];u=usage[r['scene']]
 if r['kind']=='ability':
  calls=u['AI_calls'].get(r['entity_id'],[]);manip=u['manipulate_berserk'].get(r['entity_id'],[]);r['source_usage_evidence']={'AI_calls':calls,'selected_manipulate_berserk_entries':manip,'runtime_display_verified':False}
  if r['entity_id']in [885,356]:
   assert r['scene']==204
   if r['entity_id']==885:assert not calls and not manip
   else:assert calls
   r.update(text='',candidate_text=ko,reason=choice['reason'],new_coverage=False,review_status=choice['evidence_level']);held.append(r);continue
  assert calls or manip,(loc,'호출근거없음')
 if r['kind']=='enemy_message':
  sc=next(s for s in proof['scenes'][str(r['scene'])]['scripts']if[r['actor'],r['script']]in s['entries']);ms=[(at,b)for at,b in sc['instructions'].items()if b.startswith('93 ')];at,b=ms[r['slot']];assert bytes.fromhex(b)[1:-1]==bytes.fromhex(r['japanese_hex'])
  r['source_message_evidence']={'actor':r['actor'],'script':r['script'],'instruction_at_in_bank':at,'offset_in_scene':hex(0xe80+int(at,16)),'raw_93_instruction':b,'runtime_display_verified':False};messages.append(r['source_message_evidence'])
 for pattern in [r'[A-Za-z]+',r'[0-9]+',r'\{[^}]+\}',r'[「」!?()…:・]']:assert re.findall(pattern,r['japanese'])==re.findall(pattern,ko),(loc,pattern)
 assert r['japanese'].count(' ')==ko.count(' ')or r['kind']in ['enemy','ability']
 cap={'scene':r['scene'],'kind':r['kind'],'slot':r['slot'],'actor':r['actor'],'script':r['script'],'entity_id':r['entity_id'],'by_disc':{}}
 for d,codes in codes_by_disc.items():
  try:
   n=len(scene.encode(ko,bytes.fromhex(r['japanese_hex']),codes,str(loc)));item={'encoded_bytes':n,'source_bytes':len(bytes.fromhex(r['japanese_hex']))}
   if r['kind']in ['enemy','ability']:item.update(limit_with_terminator=32,exceeds_fixed_name_slot=n>=32)
   else:item.update(limit_with_terminator=256,variable_AI_message=True,exceeds_message_buffer=n>=256,relocated_script_capacity_not_verified=True)
   cap['by_disc'][str(d)]=item
  except ValueError as e:cap['by_disc'][str(d)]={'error':str(e)}
 capacity.append(cap);r.update(text=ko,reason=choice['reason'],evidence_level=choice['evidence_level'],review_status='draft_'+choice['evidence_level'],new_coverage=True,checks=[],official_reference_rows=[])
 for q in refs:
  if r['japanese']==q['jp_text']or r['japanese'].startswith(q['jp_text']+'「')or(r['japanese']=='タークス:ルード'and q['jp_text']=='ルード'):
   r['official_reference_rows'].append({**q,'exact_full_Japanese_text':q['jp_text']==r['japanese'],'same_original_event_utterance':False,'scope':'같은마법/인물/루드기술명또는다른대상의어휘참고.구체범위는수동판단근거참조.'})
 if r['evidence_level']=='internal_object_name_provisional':r['checks'].append('원본 선택 진형의 연출 객체 이름.일반 적/표적 이름의 실제 화면 노출 미확정.')
 errors=[(d,x['error'])for d,x in cap['by_disc'].items()if'error'in x]
 if errors:r['checks'].append('현재 자동 네이티브 매핑 첫 실패: '+' / '.join('디스크'+d+': '+e for d,e in errors));r['review_status']+='__needs_glyph_mapping'
 if r['kind']=='enemy_message':r['checks'].append('전체 AI뱅크 재배치 용량·실제 표시 폭과 노출은 별도 검수.원문 반복/부호를 줄이지 않음.')
 assert not any(x.get('exceeds_fixed_name_slot')or x.get('exceeds_message_buffer')for x in cap['by_disc'].values())
 exports.append(r);stats[r['kind']]+=1;stats['keep'if ko==r['korean']else'edit']+=1
assert not variants
assert len(groups)==31 and len(exports)==29 and len(held)==2 and stats['enemy']==6 and stats['ability']==16 and stats['enemy_message']==7
newkeys={key(r)for r in exports};prior_same=[]
for f in w.glob('*proposals*.json'):
 if f.name=='rocket-battle-proposals-134.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if not isinstance(priorjson,list):continue
 assert not newkeys&{tuple(r.get(k)for k in fields)for r in priorjson if isinstance(r,dict)},f.name
 for old in priorjson:
  if not isinstance(old,dict)or old.get('scene')is None:continue
  for r in exports:
   if old.get('kind')==r['kind']and old.get('entity_id')==r['entity_id']and old.get('japanese_hex')==r['japanese_hex']and old.get('japanese')==r['japanese']:
    assert old.get('text')==r['text'],(f.name,r['japanese'],old.get('text'),r['text']);prior_same.append({'prior_file':f.name,'prior_scene':old['scene'],'new_scene':r['scene'],'kind':r['kind'],'entity_id':r['entity_id'],'japanese':r['japanese'],'same_JPhex_text':True})
c={'selected_locations':31,'raw_variant_rows':62,'new_battle_rows':29,'held':2,'stats':dict(stats),'original_selected_source_hex_formations_all3_equal':True,'current_selected_text_all3_equal':True,'current_variant_locations':variants,'source_entire_scenes_all3_equal':proof['source_scenes_all3_equal'],'AI_93_messages':message_count,'mode24_wait_calls_not_attack0':mode24,'AI_usage':usage,'dynamic_actor1_local0_values':[737,736,277],'message93_source_offsets_and_hex_verified':messages,'native_font_sources':font_proof,'name_and_message_capacity':capacity,'native_mapping_error_rows':[q for q in capacity if any('error'in a for a in q['by_disc'].values())],'fixed_name_overflow_rows':[q for q in capacity if any(a.get('exceeds_fixed_name_slot')for a in q['by_disc'].values())],'same_original_entity_ID_JPhex_prior_checks':prior_same,'official_raw_exact_term_candidate_rows':26,'whole_same_event_utterance_transplants':0,'field_unique_unchanged':7922,'battle_total_after_publish':784,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for n,o in [('rocket-battle-proposals-134.json',exports),('rocket-battle-held-134.json',held),('rocket-battle-checks-134.json',c)]:dump(n,o)
print('신규29',dict(stats),'보류2','현재디스크차이',len(variants),'기존같은ID/원문/hex일관',len(prior_same),'자동매핑미결',len(c['native_mapping_error_rows']))
for r in c['native_mapping_error_rows']:print('매핑',r['scene'],r['kind'],r['slot'],r['by_disc']['1'])
