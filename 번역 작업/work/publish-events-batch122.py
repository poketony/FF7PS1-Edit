from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'));p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-122-checks.json');rows=L('events-batch-122-proposals.json');plan=L('nibel-reading-plan-122.json')
assert len(p['outputs'])==121 and a['translated_unique_ids']==7441 and a['published_field_row_counter']==7452 and a['per_output_display_row_sum']==7457 and p['unique_field_coverage']==a
assert len(rows)==21 and c['stats']=={'acquisition':8,'keep':4,'edit':17}and c['ask_calls']==0 and c['prior_direct_context_not_recounted']==23 and len(c['width_warnings'])==1
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and len(L('nibel-official-references-122.json'))==12 and len(L('nibel-cross-edition-comparison-122.json'))==7
assert len(L('nibel-child-modern-scene-reading-122.json')['rows'])==50
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
retro=L('all-materia-provenance-applied-122.json');prev=L('events-batch-121-publication-checks.json')
assert retro==p['all_materia_provenance_reconciliation_122']and retro['translation_and_control_changes']==retro['new_coverage_rows']==0
assert sha256(Path('outputs',retro['changed_output']).read_bytes()).hexdigest()==retro['new_output_sha256']and prev['older_output_hashes'][retro['changed_output']]==retro['old_output_sha256']
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items()if n!=retro['changed_output'])and sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes={**plan['source_caches_sha256'],**plan['outside_region_context_cache_sha256_118'],**plan['outside_region_zack_escape_cache_sha256_120']}
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in L(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]];keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==21
oldkeys=set()
for name in old_hashes:
 for m,i in re.findall(r'\*\*([A-Z0-9_]+\.DAT)/(\d+)\*\*',Path('outputs',name).read_text(encoding='utf-8-sig')):oldkeys.add((m,int(i)))
assert not keys&oldkeys
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed
for r in rows:
 m=r['field'];i=r['string_id'];assert r['apply']is False
 for d in range(3):
  q=ds[d][m][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[k2]
assert plan['decoded_source_read_record_count']==602 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==5169 and 602+2+5169==5773
assert sum(len(q['source_read_ids_this_review'])for q in plan['maps'].values())==602

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-122-intro.md').read_text(encoding='utf-8-sig').rstrip(),'','## 번역 대조21개','','현재 열은 디스크1 추출 스냅숏이다. `␠`는 행 첫 공백이며 제안 JSON에는 실제 공백이 들어 있다. 원래 익명인 발화에는 개인 이름표를 추가하지 않았다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 읽은44개 중 현재 본문 차이3곳','','NVDUN3/4는 이전 초안의 지명 맥락이며 이번 신규21개에 합치지 않는다.77·78의 디스크1은 의미 불명의 현행 디코딩으로, 디스크2·3의 실제 번역과 함께 보관했다. 정상 진행에서의 표시 오류로 단정하지 않는다. 바이트·창 차이의 전체 위치는 checks JSON에 따로 남겼다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
for m,i in c['current_variants_within_read_direct44']['korean']:body.append('| '+' | '.join([m+'/'+str(i)]+[code(ds[d][m][i]['korean'])for d in range(3)])+' |')
body+=['','## 공식 원시 대조 행','','이번12원시 행은 같은 아이템·명칭 인용·부분 어휘·다른 사건의 발화를 구별해 사용했다. 실제 비교7쌍 중1쌍은121번에서 티파가 말한 모티프를 현대 클라우드가 스스로 설명하는 사례다. 원문 전체의 직접 일치는0건이며 관련 용어를 문장 전체에 대한 공식 번역 근거로 확대하지 않았다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
q=next(r for r in L('nibel-official-references-122.json')if r['id']=='$C2810_MAIN_1400_2200_00_cld');body.append('| '+' | '.join(['이전121 · MDS7ST33/28',q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 동일 안내 기준문','','| 이번 위치 | 이전 기준 위치 | 확인 |','|---|---|---|','| NVDUN1/0·NVDUN3/0 | 118 SININB42/0 | 일본어·원문 바이트·한국어 동일 |','| NVDUN1/21 | 107 COSIN1/5 | 일본어·원문 바이트·한국어 동일 |','| NVDUN1/15 | 95 GAMES_2/36 | 일본어·원문 바이트·한국어 동일 |','','## 독해 범위','','| 지도 | 저장 | 직접 호출 독해 | 미독해 | 새 초안 |','|---|---:|---:|---:|---:|']
for m in plan['selected_batch_122_maps']:
 q=plan['maps'][m];body.append(f"| {m} | {q['slots']} | {len(q['source_read_ids_this_review'])} | {len(q['source_unread_ids_this_review'])} | {sum(n==m for n,i in keys)} |")
body+=['','여섯 지도 합계1087 중44개 직접 호출을 독해하고1043개는 미독해로 남겼다. 읽은44개는 새21+이전23이다. 별도 NVMKIN1/147~149는 읽고 후속으로 예약했다. 니블 지역 유효602+종단경계2+일반미독해5169=5773이며 외부 동굴·탈출·역 회상은 합치지 않는다.','','## 표시 폭 확인1곳','','기본 글꼴 추정이며 실제 새 글리프 매핑이나 구동 검수를 대신하지 않는다. 기존 세이브 기준문과 원작 줄·색상을 그대로 둔다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==21
name='122-니블산의-어린-기억과-되찾은-동행.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_122=657,pending_direct_after_122=262,published_output_122=name);plan.setdefault('publications',{})['122']={'direct':21,'maps':plan['selected_batch_122_maps']}
for m in plan['selected_batch_122_maps']:plan['maps'][m]['published_new_ids_122']=sorted(i for n,i in keys if n==m)
covered=0;pending=0
for m,q in plan['maps'].items():
 done=set()
 for k,v in q.items():
  if'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 direct={i for i,r in ds[0].get(m,{}).items()if r['original_references']};covered+=len(direct&done);pending+=len(direct-done)
assert covered==657 and pending==262
count=a['translated_unique_ids']+21;assert count==7462
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7473,per_output_display_row_sum=7478);a['per_output'][name]=21;a['legacy_row_counter_note']='출력별 표시행 합계7478. 기존 누적7473은35번에서08번 재수록5행을 제외하며 고유ID7462와 구별한다.'
p['outputs'].append({'name':name,'description':f'니블산어린티파어머니회상6/5년전동행정체인식4/획득·안내11=21(수정17유지4)·ASK0획득8.아이의산넘기역설/사망전언추가제거/원작見ていてくれた와현대守ってくれた사건·동사구별/121티파관찰→현대클라우드자기고백모티프연결.현대50·공식12比較7·원시전체exact0·장비4동일물품정식출전미확인.소지/세이브/전체화획득JP·hex·KO기준문동일.58출전설명만분신검토후정리·번역제어0변경.6맵1087중직접44독해/1043미독해·원자로3후속예약.폭1·지역657/919발행262남음.고유필드7462={a["percent"]}%전투668튜토360획득276.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_122']=plan
notes=L('nibel-mountain-childhood-decision-notes-122.json');notes.update(status='122번21개초안발행·같은장비공식출전4건과익명소년개인판단은검수로남김.',published_output=str(dest),direct_stats=c['stats'])
p['nibel_mountain_childhood_review_122']={**c,'new_field_coverage':21,'region_direct_published':657,'region_direct_total':919,'acquisition_total_after_publication':276,'prior_source_explanation_correction':retro,'no_build_or_execution':True}
p['outstanding_checks'].append('122 표시폭1곳(세이브195/창200)기준문과제어그대로유지.룬블레이드/플래티넘바렛타/오버소울/스나이퍼CR동일장비정식한국어직접출전4건미확인·다른물품부분어휘로공식이름확정안함.어린시절과5년전회상구별·익명소년개인판단미확정.독해602+경계2/미독해5169·지역657/919초안262남음.58출전설명만정리대사제어0변경.실기·글리프미확인.')
p['next']='NVMKIN22/32와예약한NVMKIN1/147~149의원자로기억회복30개를읽어다음초안으로검토한다.마황로티파구조·세피로스와클라우드의실제대치·5년전회상과실제기억의화자를구별하고현대공식콜백을확인한다.그뒤니블헤임기억과남은모든구간을계속한다.'
p['next_evidence']=f'122번21발행→고유필드7462/13118={a["percent"]}%.출력122·전투668·튜토360·획득276.니블919직접중657발행262남음.602유효본문독해/2종단경계/5169일반미독해.58출전설명교정0새번역행.전체완료후지휘자보고요청미전송·디스크1전체미완료·목표active.'
e=L('nibel-context-evidence-122.json');e.update(status='122번21개초안발행',output=str(dest))
assert p['completion_report_request']==L('completion-report-request.json')and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in old_hashes.items())
dest.write_text(text,encoding='utf-8');(w/'events-batch-122-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_mountain_childhood_review_122']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-122.json',plan),('nibel-mountain-childhood-decision-notes-122.json',notes),('nibel-context-evidence-122.json',e),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7478 and dest.read_bytes()==(w/'events-batch-122-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':121,'older_output_hashes':old_hashes,'authorized_prior_explanation_only_change_before_publication':retro,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':21,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':276,'disc1_story_complete':False,'source_valid_read_region':602,'source_verified_non_text_region':2,'source_unread_region':5169,'current_read_region':604,'region_direct_published':657,'region_direct_total':919,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-122-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('저장',name,'고유필드',count,'대조율',a['percent'],'발행직전기준기존121출력·캐시불변·58설명정리전후기록보존','니블후속',262)
