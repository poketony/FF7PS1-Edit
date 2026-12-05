from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');load=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
p=load('event-translation-progress.json');a=load('translation-progress-audit.json');c=load('events-batch-118-checks.json');rows=load('events-batch-118-proposals.json');plan=load('nibel-reading-plan-118.json')
assert len(p['outputs'])==117 and a['translated_unique_ids']==7318 and a['published_field_row_counter']==7329 and a['per_output_display_row_sum']==7334
assert len(rows)==22 and c['stats']=={'edit':21,'acquisition':1,'keep':1} and c['acquisition']==1 and c['ask_calls']==0 and c['held']==0
assert c['source_controls_newlines_punctuation_indent_english_numbers'] and c['original_all3_equal'] and len(c['width_warnings'])==7
assert len(load('nibel-official-references-118.json'))==11 and len(load('nibel-cross-edition-comparison-118.json'))==8
assert p['completion_report_request']==load('completion-report-request.json') and p['completion_report_request']['sent'] is False
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
cache_hashes={**plan['source_caches_sha256'],**plan['outside_region_context_cache_sha256_118']}
assert all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]]
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==22
for r in rows:
 m=r['field'];i=r['string_id'];assert r['apply'] is False and i not in plan['maps'][m]['published_before_114_ids']
 for d in range(3):
  q=ds[d][m][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[k2]
assert plan['decoded_source_read_record_count']==532 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==5239 and 532+2+5239==5773
assert len(plan['outside_region_context_cache_sha256_118'])==9
lookup={(r['field'],r['string_id']):r for r in rows}
assert all(lookup['SININB32.DAT',i]['text'].split('\n')[0]=='CーPROJ'for i in [64,66])
assert all('하늘에서 내려온 재앙'in lookup['SININB42.DAT',i]['text']for i in [163,164,166])
assert lookup['SININB42.DAT',8]['text']=='『소멸』 마테리아를 손에 넣었다!'

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-118-intro.md').read_text(encoding='utf-8-sig').rstrip(),'','## 번역 대조22개','','현재 열은 디스크1 추출 스냅숏이다. 먹이를 부르는 SININB35/3만 현재 본문·바이트가 디스크마다 달라 아래에 전부 보관했다. 정적 호출이 모든 디스크의 정상 진행에 노출된다고 주장하지 않는다. `␠`는 행 첫 공백이며 JSON에는 실제 공백이 들어 있다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 현재 한글의 디스크별 차이','','이 추출값만으로 정상 진행의 표시 오류라고 단정하지 않는다. 원본 일본어·바이트·호출은 세 디스크 모두 같다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
r=lookup['SININB35.DAT',3];body.append('| '+' | '.join(['SININB35.DAT/3']+[code(r['current_by_disc'][str(d)])for d in [1,2,3]])+' |')
body+=['','## 공식 원시 대조 행','','11개 원시 행을 읽고 실제 일본어 차이8쌍을 비교표에 보관했다. 명칭의 일치와 문장 전체의 일치를 구별하며, 하늘에서 내려온 재앙은 원작厄災/리메이크災厄의 차이를 기록한 같은 개념의 공식 명칭 채택이다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 독해 범위','','이번 네 지도는 필요한22레코드만 읽었다. 지도 전체332개를 모두 읽었다고 세지 않으며 나머지310개의 정확한 ID는 읽기 계획에 남겼다. 빈센트 과거 SININB33/0~6은 따로 읽고 후속 회상 장면에 예약했다.','','| 지도 | 저장 | 일본어 독해 | 미독해 | 이번 초안 |','|---|---:|---:|---:|---:|']
for m in plan['selected_batch_118_maps']:
 q=plan['maps'][m];body.append(f"| {m} | {q['slots']} | {len(q['source_read_ids_this_review'])} | {len(q['source_unread_ids_this_review'])} | {sum(n==m for n,i in keys)} |")
body+=['','니블 지역은 유효 본문532독해 + 본문 없는 종단 경계2확인 + 일반 미독해5239 = 5773레코드다. 외부 동굴 맥락27개와 후반 리유니온 원본 본문4개는 별도 자료이며 이번 초안22개에 합치지 않았다.','','## 정식 재앙 표현의 폭 확인','','공식 어구를 줄이거나 원문 줄을 바꾸지 않았다.164·166의 창 초과 추정은 사용자에게 알리고 표시 검수로 남겼다.','','| 위치 | 제안 최대px | 재앙 표현 줄px | 기존 창px | 내용 영역 추정px | 상태 |','|---|---:|---:|---:|---:|---|']
for q in c['official_calamity_width_checks']:body.append(f"| {q['field']}/{q['string_id']} | {q['proposal_max_px']} | {q['calamity_line_px']} | {q['minimum_existing_window_px']} | {q['available_estimate_px']} | {'기존 창 폭 초과 추정·문구 유지'if q['raw_window_exceeded']else'공식 어구 유지·실기 미확인'} |")
body+=['','## 표시 폭 확인7곳','','기본 글꼴 추정이며 실제 새 글리프 매핑이나 구동 검수를 대신하지 않는다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==22
name='118-지하-연구실의-재회와-도주자-보고서.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_118=629,pending_direct_after_118=290,published_output_118=name);plan.setdefault('publications',{})['118']={'direct':22,'maps':plan['selected_batch_118_maps']}
for m in plan['selected_batch_118_maps']:plan['maps'][m]['published_new_ids_118']=sorted(i for n,i in keys if n==m)
count=a['translated_unique_ids']+22;assert count==7340
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7351,per_output_display_row_sum=7356);a['per_output'][name]=22;a['legacy_row_counter_note']='출력별 표시행 합계7356. 기존 누적7351은35번에서08번 재수록5행을 제외하며 고유ID7340과 구별한다.'
p['outputs'].append({'name':name,'description':f'지하샘플라벨·손톱기록4/먹이호명1/세피로스재회8/소멸획득·소지안내·지명5/도주보고서4=22(수정21유지1)·ASK0획득1.원문CーPROJ·D0·A/B/코드C/Z·X보존.노출영향관찰과노출사실구별·기관견해/의식혼란추정유지.원작리유니온과현대세계재결합분리·厄災/災厄차이기록후공식재앙명칭통일.원시공식11比較8·세디스크원본동일/먹이1현재차이.폭7/공식164·166창초과유지.지역629/919·유효독해532+경계2/미독해5239·동굴27별도.고유필드7340={a["percent"]}%전투668튜토360획득266.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_118']=plan
p['nibel_lab_cave_preparation_118'].update(status='118_draft_published_119_cave_reserved_no_runtime_validation',new_published_coverage=22,raw_official_refs=11)
p['nibel_lab_reunion_report_review_118']={**c,'comparison_pairs':8,'source_current_all3_verified':True,'current_read_region':534,'region_direct_published':629,'region_direct_total':919,'acquisition_total_after_publication':266,'no_build_or_execution':True}
p['outstanding_checks'].append('118 폭7곳。공식 하늘에서 내려온 재앙 문구164약189/창179·166약141/창132를 축약없이 유지·사용자에게 알림.먹이호명B35/3의 실제 발화자 미확정·익명 보존/현재디스크1만깨진추출과2·3늘임차이기록.유효독해532+종단경계2/미독해5239.루크레치아동굴27과빈센트회상7은읽고119후보로예약.ROM·새글리프·실기미확인.')
p['next']='빈센트의 과거 회상 SININB33/0~6과 BLACKBGC/1~4·ZZ4 동굴 직접 호출19개를 이어 번역한다.BLACKBGC/0은 별도 회상 모듈로 구별해 화자와 사건을 확인한다.루크레치아 관계의 포기·죄책감·모성, 세피로스 사망 답변의 불확실성을 남기며 데스페널티·카오스의 공식 관련작 표기를 조사한다.저택탈출과니블산·전투·남은모든구간도계속한다.'
p['next_evidence']=f'118번22발행→고유필드7340/13118={a["percent"]}%.출력118·전투668·튜토360·획득266.니블919직접중629발행290남음.532유효본문독해/2종단경계/5239일반미독해.전체완료후지휘자보고요청은미전송유지.디스크1전체미완료·목표active.'
notes=load('nibel-lab-cave-decision-notes-118.json');notes.update(status='118번22개 초안 발행.과거빈센트7과동굴27은119맥락으로예약.폭·먹이호명실제화자·동굴공식명칭출전은후속검수.',no_new_output_published=False,published_output=str(dest),published_direct_118=22)
assert p['completion_report_request']==load('completion-report-request.json') and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
dest.write_text(text,encoding='utf-8');(w/'events-batch-118-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_lab_reunion_report_review_118']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-118.json',plan),('nibel-lab-cave-decision-notes-118.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7356 and dest.read_bytes()==(w/'events-batch-118-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items()) and all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':117,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':22,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':266,'disc1_story_complete':False,'source_decoded_read_region':532,'source_verified_non_text_region':2,'source_unread_region':5239,'current_read_region':534,'region_direct_published':629,'region_direct_total':919,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-118-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'기존117산출물불변·원본캐시불변','니블후속',290)
