from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
import json,re,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import native_fonts
from text import kernel
from text.legacy_codebook import large_reading
from text import scene
w=Path('work');load=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'));dump=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
data=[json.loads(l)for l in(w/'nibel-battle-129/scene-lines.jsonl').read_text(encoding='utf8').splitlines()];choices=load('nibel-battle-decisions-129.json');refs=load('nibel-battle-official-references-129.json');sources=load('nibel-battle-reading-sources-129.json');proof=load('nibel-battle-AI-evidence-129.json');groups=defaultdict(list)
fields=['scene','kind','slot','actor','script'];key=lambda r:tuple(r[k]for k in fields)
for r in data:groups[key(r)].append(r)
prior={key(r):r for r in sources['prior_reprises']};font=read_glyph_source(dialogue_source(p));codes_by_disc={};font_proof=[]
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
  assert [raw.hex()for raw in changed if raw in used]==['df']
  font_proof.append({'disc':d,'original_window_sha256':sha256(jp).hexdigest(),'base_window_sha256':sha256(base).hexdigest(),'current_window_sha256':sha256(current).hexdigest(),'base_and_current_native_matcher_codes_same':False,'base_code_count':len(bc),'current_matcher_code_count':matcher_count,'current_verified_code_count':len(cc),'inherited_unchanged_bitmap_and_width_slots':inherited,'visually_confirmed_changed_slot':{'DF':'(', 'image':'work/nibel-battle-font-slots-129.png'},'changed_native_slots':[raw.hex().upper()for raw in changed],'changed_slots_used_by_current_selected_text':['DF'],'current_text_reading_basis':'Extract uses immutable original Korean large_reading. Every used native tile/width is unchanged except DF; visually inspected DF still a left parenthesis. Thus the selected current text labels retain their reading basis. Native matcher hash-guard loss is not treated as actual glyph absence.'})
usage={};mode24=[];message_count=0
for ns,info in proof['scenes'].items():
 used=defaultdict(list);manip=defaultdict(list)
 for a in info['enemy_records']:
  for v in a['manipulate_berserk_attack_ids']:manip[v].append({'actor':a['actor'],'enemy_id':a['entity_id']})
 for bank in ['scripts','formation_scripts']:
  for sc in info[bank]:
   message_count+=sc['message_93_count']
   for call in sc['calls_92']:
    q=call['immediate_last_two_pushes'];assert q is not None
    loc={'bank':bank,'entries':sc['entries'],'offset_in_scene':call['offset_in_scene'],'at':call['at']}
    if q['mode']==32:used[q['value']].append(loc)
    else:
     assert int(ns)==143 and q=={'mode':36,'value':0};mode24.append({'scene':int(ns),**loc,'meaning':'93메시지 표시 중 대기. 기술ID0 호출로 세지 않음.'})
 usage[int(ns)]={'AI_calls':dict(used),'manipulate_berserk':dict(manip)}
assert message_count==10 and len(mode24)==2
exports=[];held=[];capacity=[];by_entity=defaultdict(list);counts=Counter();reprise_count=0;messages=[]
for loc,rs in groups.items():
 for f in ['japanese','korean','japanese_hex','patched_hex','entity_id','formations','status']:assert all(r[f]==rs[0][f]for r in rs),(loc,f)
 r=dict(rs[0]);r['discs']=sorted({d for q in rs for d in q['discs']});assert r['discs']==[1,2,3]and r['status']in ['editable','debug_text','no_japanese_text']
 choice=choices[r['japanese']];ko=choice['text'];r.update(apply=False,current_basis_disc=1,current_by_disc={str(d):q['korean']for q in rs for d in q['discs']},same_selected_source_current_hex_all3=True)
 u=usage[r['scene']]
 if r['kind']=='ability':
  calls=u['AI_calls'].get(r['entity_id'],[]);manip=u['manipulate_berserk'].get(r['entity_id'],[])
  r['source_usage_evidence']={'AI_calls':calls,'selected_manipulate_berserk_entries':manip,'runtime_display_verified':False}
  if not calls and not manip:
   assert(r['scene'],r['entity_id'])in[(140,560),(141,560),(141,570),(142,570),(144,33),(144,39),(144,36)]
   r.update(text='',candidate_text=ko,reason=choice['reason']+' 이번 선택 원본 AI 전체92호출과 조종/버서크 목록에서 직접 사용 미확인. 전역 미사용이라고 단정하지 않음.',new_coverage=False,review_status='held_stored_name_no_selected_AI_or_manipulate_call');held.append(r);continue
 if r['kind']=='enemy_message':
  scripts=proof['scenes'][str(r['scene'])]['scripts'];sc=next(s for s in scripts if[r['actor'],r['script']]in s['entries']);msg=[(at,b)for at,b in sc['instructions'].items()if b.startswith('93 ')]
  at,b=msg[r['slot']];assert bytes.fromhex(b)[1:-1]==bytes.fromhex(r['japanese_hex'])
  r['source_message_evidence']={'actor':r['actor'],'script':r['script'],'instruction_at_in_bank':at,'offset_in_scene':hex(0xe80+int(at,16)),'raw_93_instruction':b,'runtime_display_verified':False,'conditional_chocobo_shared_AI':choice['evidence_level']=='conditional_message'};messages.append(r['source_message_evidence'])
 assert re.findall(r'[A-Za-z]+',r['japanese'])==re.findall(r'[A-Za-z]+',ko)
 assert re.findall(r'[0-9]+',r['japanese'])==re.findall(r'[0-9]+',ko)
 assert re.findall(r'\{[^}]+\}',r['japanese'])==re.findall(r'\{[^}]+\}',ko)
 assert re.findall(r'[「」!?()…:・]',r['japanese'])==re.findall(r'[「」!?()…:・]',ko)
 assert r['japanese'].count('。')==ko.count('.')
 cap={'scene':r['scene'],'kind':r['kind'],'slot':r['slot'],'actor':r['actor'],'script':r['script'],'entity_id':r['entity_id'],'by_disc':{}}
 for d,codes in codes_by_disc.items():
  try:
   n=len(scene.encode(ko,bytes.fromhex(r['japanese_hex']),codes,str(loc)));item={'encoded_bytes':n,'source_bytes':len(bytes.fromhex(r['japanese_hex']))}
   if r['kind']in ['enemy','ability']:item.update(limit_with_terminator=32,exceeds_fixed_name_slot=n>=32)
   else:item.update(limit_with_terminator=None,variable_AI_message=True,relocated_script_capacity_not_verified=True)
   cap['by_disc'][str(d)]=item
  except ValueError as e:cap['by_disc'][str(d)]={'error':str(e)}
 capacity.append(cap)
 r.update(text=ko,reason=choice['reason'],evidence_level=choice['evidence_level'],review_status='draft_needs_official_term_confirmation'if choice['evidence_level']=='provisional'else'draft',new_coverage=loc not in prior,checks=[],official_reference_rows=[])
 if loc in prior:
  assert ko==prior[loc]['text'];r['prior_translation']=prior[loc];reprise_count+=1
  if r['kind']=='enemy_message':r['review_status']='reprised_conditional_shared_AI_message_display_unconfirmed';r['checks'].append('33에서 이미 계수된 조건부 저장 메시지 재대조. 실제 니블 조우에서 표시된다는 뜻이 아니며 신규 계수0.')
 for q in refs:
  if r['japanese']not in q['matched_terms']:continue
  same_magic=choice['evidence_level']=='official_magic';species=choice['evidence_level']=='official_name_in_sentence';scope='같은 마법명 전문 일치'if same_magic else'같은 종명 직접 설명'if species else'다른 대상의 같은 명칭/어휘 참고; 같은 기술·사건의 대응 근거 아님'
  r['official_reference_rows'].append({**q,'exact_full_Japanese_text':q['jp_text']==r['japanese'],'same_original_event_utterance':False,'scope':scope})
 errors=[(d,x['error'])for d,x in cap['by_disc'].items()if'error'in x]
 overs=[d for d,x in cap['by_disc'].items()if x.get('exceeds_fixed_name_slot')]
 if errors:r['checks'].append('현재 네이티브 매핑 첫 실패: '+' / '.join('디스크'+d+': '+e for d,e in errors));r['review_status']+='__needs_glyph_mapping'
 if overs:r['checks'].append('고정 이름32바이트 슬롯 초과. 이름을 줄이지 않고 반영 방식 검토 필요.');r['review_status']+='__layout_pending'
 if r['kind']=='enemy_message':r['checks'].append('AI 메시지 길이는 가변. 스크립트 재배치/전체 뱅크 용량 및 실제 표시 폭 검수는 별도이며 번역 작업에서 ROM을 빌드하지 않음.')
 exports.append(r);by_entity[r['kind'],r['entity_id'],r['japanese_hex']].append(r)
 if r['new_coverage']:counts['edit'if ko!=r['korean']else'keep']+=1;counts[r['kind']]+=1
for entity_key,rs in by_entity.items():assert len({r['text']for r in rs})==1,entity_key
assert len(groups)==117 and len(exports)==110 and len(held)==7 and reprise_count==23 and sum(r['new_coverage']for r in exports)==87
assert counts['enemy']==22 and counts['ability']==59 and counts['enemy_message']==6,counts
for fn,jp,eid in [('cosmo-battle-proposals-113.json','消える',334),('marsh-mine-battle-proposals.json','鉄球',443),('marsh-mine-battle-proposals.json','火炎放射',80)]:
 old=next(r for r in load(fn)if r['japanese']==jp and r['entity_id']==eid)
 for r in exports:
  if r['entity_id']==eid and r['kind']=='ability':assert r['japanese_hex']==old['japanese_hex']and r['text']==old['text']
newkeys={key(r)for r in exports if r['new_coverage']}
for f in w.glob('*proposals*.json'):
 if f.name=='nibel-battle-proposals-129.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not newkeys&{tuple(r.get(k)for k in fields)for r in priorjson if isinstance(r,dict)},f.name
c={'selected_locations':117,'raw_variant_rows':234,'drafted_locations_including_reprises':110,'new_battle_rows':87,'reprised_rows':23,'reprised_conditional_AI_messages':4,'held_stored_name_locations':7,'held_scene_attack_ids':[[r['scene'],r['entity_id']]for r in held],'new_kinds':{k:counts[k]for k in ['enemy','ability','enemy_message']},'stats_new':{k:counts[k]for k in ['edit','keep']},'source_current_hex_formations_all3_equal':True,'source_entire_scenes_all3_equal':proof['source_scenes_all3_equal'],'AI_all92_immediate_arguments_checked':True,'AI_93_messages':message_count,'mode24_wait_calls_not_attack0':mode24,'AI_usage':usage,'message93_source_offsets_and_hex_verified':messages,'native_font_sources':font_proof,'name_and_message_capacity':capacity,'native_mapping_error_rows':[q for q in capacity if any('error'in a for a in q['by_disc'].values())],'fixed_name_overflow_rows':[q for q in capacity if any(a.get('exceeds_fixed_name_slot')for a in q['by_disc'].values())],'official_raw_rows_read':len(refs),'official_csv_full_read_counts':sources['official_csv_rows_read'],'source_JPhex_existing334_443_80_consistent':True,'all23_published33_reprises_JP_hex_KO_consistent':True,'same_id_name_bytes_and_translation_consistent':True,'english_numbers_controls_punctuation_preserved':True,'period_conversion':'原日本語。は韓国語.に対応。名前内部・は原文字を維持。','new_battle_total_after_publish':755,'field_unique_unchanged':7724,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for n,o in [('nibel-battle-proposals-129.json',exports),('nibel-battle-held-129.json',held),('nibel-battle-checks-129.json',c)]:dump(n,o)
print('117分類 新規',c['new_kinds'],c['stats_new'],'再掲23 保留7 マッピング未確認',len(c['native_mapping_error_rows']),'固定長超過',len(c['fixed_name_overflow_rows']))
for r in c['native_mapping_error_rows']:
 q=next(x for x in exports if key(x)==key(r));print(q['scene'],q['kind'],q['slot'],q['text'],r['by_disc']['1'])
