from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-119-checks.json');rows=L('events-batch-119-proposals.json');held=L('events-batch-119-held.json');plan=L('nibel-reading-plan-119.json')
assert len(p['outputs'])==118 and a['translated_unique_ids']==7340 and a['published_field_row_counter']==7351 and a['per_output_display_row_sum']==7356
assert len(rows)==31 and c['stats']=={'edit':28,'keep':3,'acquisition':2} and c['acquisition']==2 and c['ask_calls']==0 and len(held)==3 and len(c['width_warnings'])==5
assert c['source_controls_newlines_punctuation_indent_english_numbers'] and c['original_all3_equal'] and c['source_current_records_read']==34
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent'] is False
assert len(L('nibel-official-references-119.json'))==6 and len(L('nibel-sephiroth-modern-recall-reading-119.json')['rows'])==20 and len(L('nibel-cross-edition-comparison-119.json'))==3
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes={**plan['source_caches_sha256'],**plan['outside_region_context_cache_sha256_118']}
assert all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in cache_hashes.items())
ds=[]
for d in [1,2,3]:
 q={'SININB33.DAT':L(f'events-extraction-nibel-revisit-disc{d}.json')['SININB33.DAT']};q.update(L(f'events-extraction-vincent-cave-context-disc{d}.json'));ds.append({m:{r['string_id']:r for r in rs}for m,rs in q.items()})
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==31
# Only published table rows count as completed; mentions in context prose do not.
oldkeys=set()
for name in old_hashes:
 t=Path('outputs',name).read_text(encoding='utf-8-sig')
 for m,sid in re.findall(r'\*\*([A-Z0-9_]+\.DAT)/(\d+)\*\*',t):oldkeys.add((m,int(sid)))
assert not keys&oldkeys,keys&oldkeys
source_index=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl');indexed=set()
for line in source_index.open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed
for r in rows:
 m=r['field'];i=r['string_id'];assert r['apply'] is False
 for d in range(3):
  q=ds[d][m][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[k2]
assert all(r['text']==''and r['apply'] is False and not r['original_references']for r in held)
assert plan['decoded_source_read_record_count']==532 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==5239
assert c['exact_official_utterance_segments']==2 and c['raw_full_entry_exact_official']==0
assert c['official_recall_width_check']['proposal_max_px']==204 and c['official_recall_width_check']['minimum_existing_window_px']==198
for m,rs in ds[1].items():
 for i,r in rs.items():
  for k in ['korean','patched_hex','patched_windows']:assert r[k]==ds[2][m][i][k]

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-119-intro.md').read_text(encoding='utf-8-sig').rstrip(),'','## 번역 대조31개','','현재 열은 디스크1 추출 스냅숏이다. 후반 디스크의 다른 현재 번역은 아래에 함께 보관한다. `␠`는 행 첫 공백이며 제안 JSON에는 실제 공백이 들어 있다. 원래 익명인 발화에는 새 이름표를 붙이지 않았다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 현재 한글의 디스크별 차이31곳','','이34레코드에서 디스크2·3의 현재 본문·바이트·창은 서로 같다. 디스크1과는 현재 본문·바이트31곳, 창9곳이 다르다. 정상 진행 노출이나 실제 표시 오류 판정을 뜻하지 않는다.','','| 위치 | 디스크1 | 디스크2·3 |','|---|---|---|']
for m,i in c['current_variants_within_read34']['korean']:body.append('| '+' | '.join([m+'/'+str(i),code(ds[0][m][i]['korean']),code(ds[1][m][i]['korean'])])+' |')
body+=['','## 공식 원시 대조 행','','원시6행을 보관했다. 세피로스 두 어구만 글자 단위 일치이고, 나머지는 용어·말투 참고다. 실제 차이3쌍은 nibel-cross-edition-comparison-119.json에 남겼다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 직접 호출 없는3개','','모두 원문·현재를 읽었으나 이 지도에서 부르지 않아 새 초안 완료로 세지 않는다. ZZ4/9와10은 일본어 본문·바이트가 같다. 다른 지도에서 쓰는 문구를 전역 미사용이라고 단정하지 않는다.','','| 위치 | 일본어 | 디스크1 현재 | 디스크2·3 현재 | 처리 |','|---|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current_by_disc']['1']),code(r['current_by_disc']['2']),r['reason']])+' |')
body+=['','## 독해·출전 범위','','| 지도 | 저장·독해 | 이번 직접 초안 | 직접 호출 없어 보류 |','|---|---:|---:|---:|']
for m,rs in ds[0].items():body.append(f'| {m} | {len(rs)} | {sum(n==m for n,i in keys)} | {sum(r["field"]==m for r in held)} |')
body+=['','SININB33의7개와 외부 동굴27개는118준비 때 이미 읽었으므로 독해 수치를 다시 더하지 않는다. 니블 지역 유효 본문532 + 종단 경계2 + 일반 미독해5239 = 5773. 이번 지역 직접 발행은7개로636/919, 외부 두 지도는24개 발행·3개 별도 보류다. MDS6_1은 장면 전환 코드 일부와 관련 원본 본문만 맥락으로 확인한 것이며 해당 지도 전체 재검토로 세지 않는다.','','## 공식 회상 문구 폭','','사용자에게 알린 뒤 공식 한국어와 원문 제어를 그대로 둔 상태다.','','| 위치 | 제안px | 기존 창px | 내용 영역 추정px | 상태 |','|---|---:|---:|---:|---|']
q=c['official_recall_width_check'];body.append(f"| {q['field']}/{q['string_id']} | {q['proposal_max_px']} | {q['minimum_existing_window_px']} | {q['available_estimate_px']} | 창 초과 추정·공식 문구 유지·실기 미확인 |")
body+=['','## 그 밖의 표시 폭 확인5곳','','기본 글꼴 추정이며 실제 새 글리프 매핑이나 구동 검수를 대신하지 않는다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==31
name='119-빈센트와-루크레치아의-죄.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_119=636,pending_direct_after_119=283,published_output_119=name);plan.setdefault('publications',{})['119']={'direct':7,'outside_region_direct':24,'maps':plan['selected_batch_119_maps']};plan['maps']['SININB33.DAT']['published_new_ids_119']=list(range(7));plan['outside_region_context_read_118'].update(published_now=24,published_119=24,held_119=3)
count=a['translated_unique_ids']+31;assert count==7371
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7382,per_output_display_row_sum=7387);a['per_output'][name]=31;a['legacy_row_counter_note']='출력별 표시행 합계7387. 기존 누적7382는35번에서08번 재수록5행을 제외하며 고유ID7371과 구별한다.'
p['outputs'].append({'name':name,'description':f'빈센트과거7/루크레치아동굴19/검은배경5=31(수정28유지3)·ASK0획득2·미호출3별도.실제반대와자기무력감구분/두사람의그것이내죄명사구통일/사적인재회반말/현행누락한줄복원·출산오역수정·사망대답동기추정.검은배경0별도세피로스회상원본MDS6_1왕복확인·현대두발화어구문자완전일치공식한국어그대로·원작표시부호.공식6·현대장면20·비교3.루크레치아·데스페널티공식직접출전미확보잠정/카오스관련공식표기참고.폭5+공식204/창198문구유지.지역636/919·유효독해532+경계2/미독해5239.고유필드7371={a["percent"]}%전투668튜토360획득268.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_119']=plan
p['nibel_lab_cave_preparation_118']['reserved_cave_followup_published_119']=True
p['nibel_vincent_lucrecia_review_119']={**c,'new_field_coverage':31,'region_direct_published':636,'region_direct_total':919,'outside_region_direct_published':24,'acquisition_total_after_publication':268,'no_build_or_execution':True}
p['outstanding_checks'].append('119 정식세피로스회상204px/창198px를축약없이유지·사용자통지。다른폭5곳(루크레치아12약204/창192·17약183/창181)。루크레치아/데스페널티정식한국어직접출전미확보잠정·비명실제화자/사망답변의동기미확정기록.현재3장차이31본문9창보존·후반2·3동일.원작줄·페이지·이름·대기유지.니블직접636/919·283남음.실기·글리프미확인.')
p['next']='신라 저택의 잭스·클라우드 탈출 회상 SININB34/35/36과 NIVGATE4·ZTRUCK 연결을 확인해 다음 초안으로 작성한다.빈센트회상과다른이벤트임을구별하고크라이시스코어공식한국어와원작의실제차이를검토한다.니블산의남은직접대사와보스·지역전투,모든남은구간도계속한다.'
p['next_evidence']=f'119번31발행→고유필드7371/13118={a["percent"]}%.출력119·전투668·튜토360·획득268.니블919직접중636발행283남음(외부동굴24별도).532유효본문독해/2종단경계/5239일반미독해.전체완료후지휘자보고요청미전송.디스크1전체미완료·목표active.'
notes={'status':'31개초안발행·3개직접미호출별도보류','output':str(dest),'character_reasoning':'work/events-batch-119-intro.md','official_raw_rows':6,'modern_scene_raw_rows':20,'comparison_pairs':3,'actual_JP_segments_identical':2,'raw_full_entry_exact':0,'uncertainties':c['recorded_uncertain_locations'],'provisional_names':['루크레치아','데스 페널티'],'official_recall_width_check':c['official_recall_width_check'],'older_outputs_modified':False,'no_build_or_execution':True}
assert p['completion_report_request']==L('completion-report-request.json')and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
dest.write_text(text,encoding='utf-8');(w/'events-batch-119-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_vincent_lucrecia_review_119']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-119.json',plan),('nibel-vincent-lucrecia-decision-notes-119.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7387 and dest.read_bytes()==(w/'events-batch-119-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':118,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':31,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':268,'disc1_story_complete':False,'source_valid_read_region':532,'source_verified_non_text_region':2,'source_unread_region':5239,'current_read_region':534,'region_direct_published':636,'region_direct_total':919,'outside_region_direct_published':24,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-119-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'高유필드',count,'대조율',a['percent'],'기존118산출물·원본캐시불변','니블직접후속',283)
