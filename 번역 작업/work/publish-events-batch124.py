from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text('utf-8-sig'));save=lambda n,obj:(w/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-124-checks.json');rows=L('events-batch-124-proposals.json');plan=L('nibel-reading-plan-124.json');prev=L('events-batch-123-publication-checks.json')
assert len(p['outputs'])==123 and a['translated_unique_ids']==7492 and a['published_field_row_counter']==7503 and a['per_output_display_row_sum']==7508 and p['unique_field_coverage']==a
assert len(rows)==56 and c['stats']=={'keep':20,'edit':36}and c['ask_calls']==c['acquisition']==0 and len(c['width_warnings'])==6
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and len(L('nibel-official-references-124.json'))==6 and len(L('nibel-cross-edition-comparison-124.json'))==4 and len(L('nibel-childhood-modern-scene-reading-124.json')['rows'])==22
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())and sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in L(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]];keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==56
for m,ids in plan['selected_batch_124_ids'].items():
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
assert plan['decoded_source_read_record_count']==778 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==4993 and plan['current_read_record_count']==780 and 778+2+4993==5773
assert sum(len(q['source_read_ids_this_review'])for q in plan['maps'].values())==778 and sum(len(q['source_unread_ids_this_review'])for q in plan['maps'].values())==4993

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-124-intro.md').read_text('utf-8-sig').rstrip(),'','## 번역 대조56개','','현재 열은 디스크1 추출 스냅숏이다. `␠`는 행 첫 공백이며 제안 JSON에는 실제 공백을 보존했다. 원래 익명인 발화와 내면 인용에는 이름표를 보충하지 않았다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 현재 본문의 세 디스크 차이7곳','','이 차이는 현재 추출 스냅숏의 본문 차이다. 디스크1의 의미 불명 디코딩이 실제 진행 중 표시된다고 확정하지 않는다. 바이트·창 차이의 위치도 checks JSON에 별도로 보관했다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
for m,i in c['current_variants_selected56']['korean']:body.append('| '+' | '.join([m+'/'+str(i)]+[code(ds[d][m][i]['korean'])for d in range(3)])+' |')
body+=['','## 공식 원시 대조 행','','동일한 관계·모티프와 실제 일본어 발화 일치를 구별한다. 이번6개는 관계와 약속·신문·다르다는 자기 설명의 어휘 참고이며, 문장 전체를 그대로 붙여 넣은 공식 대응으로 표시하지 않는다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 독해 범위','','| 지도 | 저장 | 직접 호출 독해 | 미독해 | 새 초안 |','|---|---:|---:|---:|---:|']
for m in plan['selected_batch_124_maps']:
 q=plan['maps'][m];body.append(f"| {m} | {q['slots']} | {len(q['source_read_ids_this_review'])} | {len(q['source_unread_ids_this_review'])} | {sum(n==m for n,i in keys)} |")
body+=['','별도 환영 NIVL_B22는84개 저장 중 직접 참조81개를 맥락으로 읽고3개를 미독해로 남겼다. 이81개는 이번56개 초안과 고유 번역 ID에 합산하지 않았다.','','## 표시 폭 확인6곳','','실제 글리프 매핑·구동 검수를 대신하지 않는 기본 이름·글꼴 추정이다. 전체 문구와 원작 제어를 유지한 검수 대상이다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','TI4/30의 원작 바이트는 열린 따옴표DD1개·닫는 따옴표DE2개다. 현행처럼 중간 닫힘을 지우지 않았다. 원문 바이트·참조와 세 디스크 현재 바이트·창·참조는 제안 JSON에 보존했다.']
text='\n'.join(body)+'\n';assert text.count('| **')==56
name='124-급수탑과-방-안의-어린-기억.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch_124_maps']:plan['maps'][m]['published_new_ids_124']=sorted(i for n,i in keys if n==m)
plan.update(published_direct_after_124=743,pending_direct_after_124=176,published_output_124=name);plan.setdefault('publications',{})['124']={'direct':56,'maps':plan['selected_batch_124_maps']}
covered=pending=0
for m,q in plan['maps'].items():
 done=set()
 for k,v in q.items():
  if'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 direct={i for i,r in ds[0].get(m,{}).items()if r['original_references']};covered+=len(direct&done);pending+=len(direct-done)
assert covered==743 and pending==176
count=7548;a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7559,per_output_display_row_sum=7564);a['per_output'][name]=56;a['legacy_row_counter_note']='출력별 표시행 합계7564. 기존 누적7559는35번에서08번 재수록5행을 제외하며 고유ID7548과 구별한다.'
p['outputs'].append({'name':name,'description':f'급수탑·티파방기억56(수정36유지20),획득·ASK0.생각해냄→떠올림수정/티파믿음과클라우드자기믿음대조/아이들경멸→함께놀고싶던고백/바보·어린애·어쩌면의도되받기/원작無名·17추가여운제거·30중간닫힘DE2보존.현대22公式6比較4·원시전체exact0.현재본문7곳D1vsD2/3보존.4맵88중56독해32미독해·별도환영81후속예약.폭6중2현행창초과·문구제어그대로.니블778+경계2/4993미독해·743/919발행176남음.고유필드7548={a["percent"]}%전투668튜토360획득276.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_124']=plan
notes=L('nibel-childhood-decision-notes-124.json');notes.update(status='124번56개초안발행. 익명 화자 표시·폭6곳·모델 실물은 검수로 남기고 환영81개는 후속 예약.',published_output=str(dest),direct_stats=c['stats']);p['nibel_childhood_preparation_124']=notes
p['nibel_childhood_review_124']={**c,'new_field_coverage':56,'region_direct_published':743,'region_direct_total':919,'acquisition_total_after_publication':276,'no_build_or_execution':True}
p['outstanding_checks'].append('124 폭6곳중E2/12약242/창229·TI4/30약206/창199초과추정.전체문구·조사·원작줄·중간닫힘그대로.현재TI3본문7곳D1의의미불명추출과2/3의한국어보존·실기오류단정안함.익명화자이름표추가안함.778유효독해+2경계/4993미독해·니블743/919초안176남음.별도세피로스환영81개후속예약.글리프·실기미확인.')
p['next']='읽어 둔 NIVL_B22의 세피로스 환영81개를 후반 기억 회복 장면과 구별해 검토한다. 인형·실패작·제노바 주장과 실제 설정을 분리하고, 티파의 두려움·클라우드의 기억 방어가 무너지는 말투와 고유명사를 대조한다. 이어 남은 모든 구간의 번역을 계속한다.'
p['next_evidence']=f'124번56개발행→고유필드7548/13118={a["percent"]}%.출력124·전투668·튜토360·획득276.니블919직접중743발행176남음.778유효본문독해/2종단경계/4993일반미독해.기존123출력·추출캐시불변.전체완료후지휘자보고요청미전송·디스크1전체미완료·목표active.'
e=L('nibel-context-evidence-124.json');e.update(status='124번56개초안발행',output=str(dest))
assert p['completion_report_request']==L('completion-report-request.json')
dest.write_text(text,encoding='utf-8');(w/'events-batch-124-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_childhood_review_124']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-124.json',plan),('nibel-childhood-decision-notes-124.json',notes),('nibel-context-evidence-124.json',e),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,obj)
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7564 and dest.read_bytes()==(w/'events-batch-124-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':123,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':56,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':276,'disc1_story_complete':False,'source_valid_read_region':778,'source_verified_non_text_region':2,'source_unread_region':4993,'current_read_region':780,'region_direct_published':743,'region_direct_total':919,'reserved_illusion_context_not_new_coverage':81,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
save('events-batch-124-publication-checks.json',report);print('저장',name,'고유필드',count,'대조율',a['percent'],'기존123출력·캐시불변','니블후속',176)
