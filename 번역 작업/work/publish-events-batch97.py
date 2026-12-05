from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-97-proposals.json').read_text('utf-8'));held=json.loads((w/'events-batch-97-held.json').read_text('utf-8'));c=json.loads((w/'events-batch-97-checks.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'));a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'))
assert len(rows)==24 and c['stats']=={'edit':23,'keep':1}and c['unmapped_current_direct_glyphs']==0
assert a['translated_unique_ids']==6384 and len(p['outputs'])==96
keys={(r['field'],r['string_id'])for r in rows}
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<97:
  old=json.loads(f.read_text('utf-8'));assert not keys&{(r.get('field'),r.get('string_id'))for r in old},f
intro=(w/'events-batch-97-intro.md').read_text('utf-8')
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip()];last_map=None
for r in rows:
 if last_map!=r['field']:
  body+=['','## '+r['field'],'','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|'];last_map=r['field']
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 직접 참조가 없어 적용을 보류한 슬롯','','| ID | 일본어 | 현재 한글 | 판단 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
text='\n'.join(body)+'\n';name='97-모그와-마그의-작은-이야기.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'events-batch-97-intro.md').write_text(intro,encoding='utf-8');(w/'events-batch-97-review.md').write_text(text,encoding='utf-8')
a.update(translated_unique_ids=6408,percent=round(6408/13118*100,2),published_field_row_counter=6419,per_output_display_row_sum=6424);a['per_output'][name]=24;a['legacy_row_counter_note']='출력별 표시행 합계6424. 기존 누적6419는35번에서08번 재수록5행을 제외하며 고유ID6408과 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'MOGU_1 111슬롯원문/현재전문·직접24(23수정1유지)보류87(0~85대공동저장문구+93격려)·JPhexrefsevents3같음/현재D1vsD2D3 5곳직접4. 공식95의68행맥락재사용/핵심16재독해·모그마그쿠뽀열매·원작두비행순서vs현대마그응원순서·상점/아이7수소급안함. 동화내레이터해요체/직접축복구별·어엿한수컷연결·96/97외톨이구간JPhexKO·날았다반복·꿈을미완성·원래영문/105앞3칸/95끝2개행·부호예외0·폭9. 필드6408=48.85%전투598튜토360획득230.'})
p['mog_house_review_97']={'batch':97,'read_slots':111,'direct_reviewed':24,'stats':c['stats'],'held':87,'ask_calls':0,'acquisition':0,'source_JP_hex_refs_event_all3':'same','current_D2_D3_same':True,'current_variant_ids':[0,87,90,99,108],'current_direct_variant_ids':[87,90,99,108],'all111_human_read':True,'modern_context68_reused_from95':True,'modern_core16_reread':True,'narrative_order_differences_recorded':True,'age_and_Moogle_place_names_provisional':True,'unfinished_dream_phrase_preserved':True,'width_flags':9,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
meta=json.loads((w/'mog-reading-plan-97.json').read_text('utf-8'));meta['source_current_full_human_read']=True;meta['human_read_remaining']='111개 모두 원문/현재 읽음. 차이나는0·87·90·99·108의 현행 세 디스크도 전문 재대조. 이 맵의 미독해 슬롯 없음.';meta['published_batch']=97;meta['direct_reviewed']=24;meta['held']=87;meta['new_field_rows']=24
(w/'mog-reading-plan-97.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');p['mog_preparation_97']=meta
p['next']='곤가가 지역의 원문·현재를 맵별로 읽고 잭스 관련 반응·터크스·마황로·마을 주민의 이야기를 번역한다. 남은 내장 미니게임과 후기 전투·UI도 별도 미완료 범위로 이어 간다.'
p['next_evidence']='97번모그111슬롯전문독해·직접24추가/보류87. 필드6408=48.85%. 내장미니게임별도UI는미완료. 다음곤가가실제지도목록과참조를전체색인/원본에서확인해장별계속. 전체목표active.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-97-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6408,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']))
