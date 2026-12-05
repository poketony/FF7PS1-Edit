from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'));p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-121-checks.json');rows=L('events-batch-121-proposals.json');plan=L('nibel-reading-plan-121.json')
assert len(p['outputs'])==120 and a['translated_unique_ids']==7409 and a['published_field_row_counter']==7420 and a['per_output_display_row_sum']==7425
assert len(rows)==32 and c['stats']=={'keep':17,'edit':15}and c['acquisition']==0 and c['ask_calls']==0 and c['held']==0 and len(c['width_warnings'])==5
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and len(L('nibel-official-references-121.json'))==6 and len(L('nibel-cross-edition-comparison-121.json'))==5
assert len(L('station-modern-related-scene-reading-121.json')['rows'])==58 and len(L('station-modern-year-context-121.json')['rows'])==21
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes={**plan['source_caches_sha256'],**plan['outside_region_context_cache_sha256_118'],**plan['outside_region_zack_escape_cache_sha256_120']}
assert all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in cache_hashes.items())
ds=[{r['string_id']:r for r in L(f'events-extraction-zack-escape-disc{d}.json')['MDS7ST33.DAT']}for d in [1,2,3]];keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==32
oldkeys=set()
for name in old_hashes:
 for m,i in re.findall(r'\*\*([A-Z0-9_]+\.DAT)/(\d+)\*\*',Path('outputs',name).read_text(encoding='utf-8-sig')):oldkeys.add((m,int(i)))
assert not keys&oldkeys
index=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review');indexed=set()
for line in(index/'field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed
for r in rows:
 assert r['field']=='MDS7ST33.DAT'and r['apply']is False;i=r['string_id']
 for d in range(3):
  q=ds[d][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[k2]
assert plan['decoded_source_read_record_count']==555 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==5216
routing=L('station-native-incoming-routing-121.json');summary=json.loads((index/'summary.json').read_text(encoding='utf-8-sig'))
assert {r['field']for r in routing['failed_fields']}=={r['field']for r in summary['unread_fields']}and len(routing['failed_fields'])==85
incoming=L('station-trnad51-all3-native-entry-121.json');assert len(incoming)==3 and len({r['original_field_sha256']for r in incoming})==1 and len({r['event_sha256']for r in incoming})==1 and all(r['station_jump']==['0917: mjump 0d 03 00 00 00 00 00 00 00']for r in incoming)

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-121-intro.md').read_text(encoding='utf-8-sig').rstrip(),'','## 번역 대조32개','','현재 열은 디스크1 추출 스냅숏이다. 본문·바이트·창의 디스크별 차이는 아래에 구별해 남겼다. `␠`는 행 첫 공백이며 제안 JSON에는 실제 공백이 들어 있다. 원래 익명인 문구에는 새 이름표를 붙이지 않았다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 현재 본문 차이2곳','','바이트는0·25·28의3곳, 창은4·6·17·19·20·26·27·28·29·31의10곳에서 차이가 있다. 본문이 같아도 바이트가 같다고 추정하지 않았으며 정확한 바이트와 창은 각 제안 JSON에 세 디스크별로 남겼다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
for m,i in c['current_variants_within_read32']['korean']:body.append('| '+' | '.join([m+'/'+str(i)]+[code(ds[d][i]['korean'])for d in range(3)])+' |')
body+=['','## 공식 원시 대조 행','','원시6행을 보관했다. 명칭 일치와 문장 전체 일치는 별개이며 이번 원문 전체 exact는0건이다. 비교5쌍은 nibel-cross-edition-comparison-121.json에 실제 차이와 함께 보관했다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 읽기 범위','','| 구분 | 확인 범위 | 새 초안 |','|---|---|---:|','| MDS7ST33 | 원문·현재3장 전체32개 | 32 |','| 원본 장면 맥락 | TRNAD_51관련12본문·BLACKBG2/23 한 본문 | 0 |','| 현대 관련 장면 | 리메이크13행·리버스45행 및 연수 후보21행 | 0 |','| 원본 이동 코드 검색 | 787필드 시도·702해석·85실패 | 0 |','','이동 검색 실패85개의 지도명 집합은 기존 summary.json의 미독해85개와 같음을 대조했다. 그85개는 해결했다고 세지 않는다. 관련 맥락13개는 현재 한글이나 지도 전체 독해로 집계하지 않는다. 니블 지역555+종단2+미독해5216의 합계5773과 별도다.','','## 표시 폭 확인5곳','','기본 글꼴 추정이며 실제 새 글리프 매핑이나 구동 검수를 대신하지 않는다. 조사·말투·원작 제어를 줄여 창에 맞추지 않았다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==32
name='121-티파가-기억하는-역의-재회.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_121=636,pending_direct_after_121=283,published_output_121=name);plan.setdefault('publications',{})['121']={'direct':0,'outside_region_direct':32,'maps':['MDS7ST33.DAT']};plan['outside_region_zack_escape_context_120'].update(published_now=70,published_121=32,station_reserved_121=0,direct_all70_drafted=True)
count=a['translated_unique_ids']+32;assert count==7441
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7452,per_output_display_row_sum=7457);a['per_output'][name]=32;a['legacy_row_counter_note']='출력별 표시행 합계7457. 기존 누적7452는35번에서08번 재수록5행을 제외하며 고유ID7441과 구별한다.'
p['outputs'].append({'name':name,'description':f'티파역첫재회회상32(수정15유지17)·ASK0획득0.알아보기전존대8유지/5년과7년불일치/같은몰랐어2·31통일/솔저직업이야기객관화금지/はず기대와의무구별/떠날까두려움·관찰하려아발란치일소개.현대관련58·연수후보21실독·공식6比較5·원시전체일치0.실제전입TRNAD_51의0917세디스크동일/복귀JUNBIN3·다른개발용진입구별.이동검색787/702해석·실패85기존목록동일·본문독해로가산안함.현재본문2/바이트3/창10변형·폭5.고유필드7441={a["percent"]}%전투668튜토360획득268.니블직접636/919·283남음.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_121']=plan
notes=L('station-tifa-decision-notes-121.json');notes.update(status='121번32개초안발행.표시폭5곳은실기검수전이며그밖의대조완료.',published_output=str(dest),direct_stats=c['stats'],open_checks=['표시폭5곳·신규글리프매핑·구동미확인.'],incoming_story_verified='TRNAD_51/0x0917→MDS7ST33 세디스크동일.복귀JUNBIN3와실제전입부를구별.',prior_unique_field_coverage_still=7441)
p['station_tifa_preparation_121']=notes;p['station_tifa_reunion_review_121']={**c,'new_field_coverage':32,'region_direct_published':636,'region_direct_total':919,'outside_zack_and_station_all_direct_drafts':70,'acquisition_total_unchanged':268,'routing_failed_names_equal_original_summary':True,'no_build_or_execution':True}
p['outstanding_checks'].append('121 표시폭5곳·18번208/창201·25번205/창190을문구와조사·원문줄보존상태로검수보류.원작5년/7년과초기존대보존·현대고백시점이식안함.실제전입TRNAD51세디스크동일확인.이동검색의실패85개는기존요약85개와같지만해결이나본문독해로세지않음.신규글리프·구동미확인.')
p['next']='니블산과저택미발행직접283개를읽기계획에서지도별로고른다.기존5년전회상초안과현재재방문/라이프스트림기억회복분기를구별하고관련지역적·보스전투문구도검토한다.그뒤모든남은구간을계속번역한다.'
p['next_evidence']=f'121번32발행→고유필드7441/13118={a["percent"]}%.출력121·전투668·튜토360·획득268.니블919직접중636발행283남음.555유효본문독해/2종단경계/5216일반미독해.외부탈출·역직접70모두초안.전체완료후지휘자보고요청미전송·디스크1전체미완료·목표active.'
e=L('nibel-context-evidence-121.json');e.update(status='121번32개초안발행',routing_failed_names_equal_original_summary=True,output=str(dest))
assert p['completion_report_request']==L('completion-report-request.json')and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
dest.write_text(text,encoding='utf-8');(w/'events-batch-121-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['station_tifa_reunion_review_121']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-121.json',plan),('station-tifa-decision-notes-121.json',notes),('nibel-context-evidence-121.json',e),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7457 and dest.read_bytes()==(w/'events-batch-121-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':120,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':32,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total_unchanged':268,'disc1_story_complete':False,'source_valid_read_region':555,'source_verified_non_text_region':2,'source_unread_region':5216,'current_read_region':557,'region_direct_published':636,'region_direct_total':919,'outside_zack_and_station_all_direct_drafts':70,'routing_failed_names_equal_original_summary':True,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-121-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'기존120산출물·원본캐시불변·원본실패85목록동일')
