from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text('utf-8-sig'));save=lambda n,obj:(w/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-123-checks.json');rows=L('events-batch-123-proposals.json');plan=L('nibel-reading-plan-123.json');prev=L('events-batch-122-publication-checks.json')
assert len(p['outputs'])==122 and a['translated_unique_ids']==7462 and a['published_field_row_counter']==7473 and a['per_output_display_row_sum']==7478 and p['unique_field_coverage']==a
assert len(rows)==30 and c['stats']=={'keep':15,'edit':15}and c['ask_calls']==c['acquisition']==0 and len(c['width_warnings'])==1 and len(c['prior_published_JP_hex_KO_equal'])==8
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and len(L('nibel-official-references-123.json'))==8 and len(L('nibel-cross-edition-comparison-123.json'))==6 and len(L('nibel-reactor-modern-scene-reading-123.json')['rows'])==35
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())and sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in L(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]];keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==30
for m,ids in plan['selected_batch_123_ids'].items():
 done=set()
 for k,v in plan['maps'][m].items():
  if 'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 assert not set(ids)&done
indexed=set()
for l in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 q=json.loads(l)
 if q['original_references']:indexed.add((q['field'],q['string_id']))
assert keys<=indexed
for r in rows:
 m=r['field'];i=r['string_id'];assert r['apply']is False
 for d in range(3):
  q=ds[d][m][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[k2]
assert plan['decoded_source_read_record_count']==641 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==5130 and plan['current_read_record_count']==643 and 641+2+5130==5773
assert sum(len(q['source_read_ids_this_review'])for q in plan['maps'].values())==641 and sum(len(q['source_unread_ids_this_review'])for q in plan['maps'].values())==5130

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-123-intro.md').read_text('utf-8-sig').rstrip(),'','## 번역 대조30개','','현재 열은 디스크1 추출 스냅숏이다. `␠`는 행 첫 공백이며 JSON에는 실제 공백을 보존했다. 선정30개 현재 본문은 세 디스크가 같고 바이트·창 차이는 별도로 확인했다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 공식 원시 대조 행','','이름·어휘·발화 전체의 대응을 구별한다. 실질 어구가 같은 약속은 공식 표현을 원작 호흡에 맞춰 사용했고, 다른 문구는 차이를 근거에 남겼다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 독해 범위','','| 지도 | 저장 | 직접 호출 독해 | 미독해 | 새 초안 |','|---|---:|---:|---:|---:|']
for m in plan['selected_batch_123_maps']:
 q=plan['maps'][m];body.append(f"| {m} | {q['slots']} | {len(q['source_read_ids_this_review'])} | {len(q['source_unread_ids_this_review'])} | {sum(n==m for n,i in keys)} |")
body+=['','## 표시 폭 확인1곳','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','원문 바이트·참조, 세 디스크 현재 바이트·창·참조, 공식 원시 행과 판단은 `work/events-batch-123-proposals.json` 및 해당 비교 JSON에 함께 저장했다. 원작 비표시 이름과 전체 실행 도달성 미확인은 확정하지 않았다.']
text='\n'.join(body)+'\n';assert text.count('| **')==30
name='123-마황로에서-되찾은-기억과-약속.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch_123_maps']:plan['maps'][m]['published_new_ids_123']=sorted(i for n,i in keys if n==m)
plan.update(published_direct_after_123=687,pending_direct_after_123=232,published_output_123=name);plan.setdefault('publications',{})['123']={'direct':30,'maps':plan['selected_batch_123_maps']}
covered=pending=0
for m,q in plan['maps'].items():
 done=set()
 for k,v in q.items():
  if'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 direct={i for i,r in ds[0].get(m,{}).items()if r['original_references']};covered+=len(direct&done);pending+=len(direct-done)
assert covered==687 and pending==232
count=7492;a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7503,per_output_display_row_sum=7508);a['per_output'][name]=30;a['legacy_row_counter_note']='출력별 표시행 합계7508. 기존 누적7503은35번에서08번 재수록5행을 제외하며 고유ID7492와 구별한다.'
p['outputs'].append({'name':name,'description':f'마황로기억회복30(수정15유지15),신규획득·ASK0.동일原JP·hex8개기발행한국어재사용/약속127공식어구와원작호흡유지/존경·동경의도병렬/돌려내와현대비난문구차이/구나·네종결/익명이름표·CLOUD보존.현대35·공식8·比較6·원시전체exact0.동적루틴도달성과모델미검수.3맵541중직접42독해499미독해.니블641+경계2/미독해5130·지역687/919발행232남음.폭1.고유필드7492={a["percent"]}%전투668튜토360획득276.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_123']=plan
notes=L('nibel-reactor-memory-decision-notes-123.json');notes.update(status='123번30개초안발행. 익명 화자 표시와 동적 루틴 도달성·실물 모델은 미확정으로 보존.',no_new_draft_123_yet=False,published_output=str(dest),direct_stats=c['stats']);p['nibel_reactor_memory_preparation_123']=notes
p['nibel_reactor_memory_review_123']={**c,'new_field_coverage':30,'region_direct_published':687,'region_direct_total':919,'acquisition_total_after_publication':276,'no_build_or_execution':True}
p['outstanding_checks'].append('123 폭1곳NVMKIN22/51약140/창145·기존동일대사표현그대로.저장cl대사일부의전체실행도달성·실제모델미확인/CLOUD보존.匿名73·74문맥상클라우드이나이름표추가안함.CC동일한국어문장직접출전미확보.641유효독해+2경계/5130미독해·니블687/919초안232남음.글리프·실기미확인.')
p['next']='니블헤임 기억 회복의 남은 마을·어린 시절 장면과 클라우드의 고백을 읽고 원작과 현대의 역할·시점·말투를 대조한다. 남은 모든 구간의 번역을 계속한다.'
p['next_evidence']=f'123번30개발행→고유필드7492/13118={a["percent"]}%.출력123·전투668·튜토360·획득276.니블919직접중687발행232남음.641유효본문독해/2종단경계/5130일반미독해.기존122출력·캐시불변.전체완료후지휘자보고요청미전송·디스크1전체미완료·목표active.'
e=L('nibel-context-evidence-123.json');e.update(status='123번30개초안발행',output=str(dest))
assert p['completion_report_request']==L('completion-report-request.json')
dest.write_text(text,encoding='utf-8');(w/'events-batch-123-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_reactor_memory_review_123']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-123.json',plan),('nibel-reactor-memory-decision-notes-123.json',notes),('nibel-context-evidence-123.json',e),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,obj)
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7508 and dest.read_bytes()==(w/'events-batch-123-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':122,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':30,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':276,'disc1_story_complete':False,'source_valid_read_region':641,'source_verified_non_text_region':2,'source_unread_region':5130,'current_read_region':643,'region_direct_published':687,'region_direct_total':919,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
save('events-batch-123-publication-checks.json',report);print('저장',name,'고유필드',count,'대조율',a['percent'],'기존122출력·캐시불변','니블후속',232)
