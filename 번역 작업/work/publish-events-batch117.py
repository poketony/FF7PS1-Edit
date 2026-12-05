from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');load=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
p=load('event-translation-progress.json');a=load('translation-progress-audit.json');c=load('events-batch-117-checks.json');rows=load('events-batch-117-proposals.json');held=load('events-batch-117-held.json');plan=load('nibel-reading-plan-117.json')
assert len(p['outputs'])==116 and a['translated_unique_ids']==7192 and a['published_field_row_counter']==7203 and a['per_output_display_row_sum']==7208
assert len(rows)==126 and c['stats']=={'edit':107,'keep':19,'ask_calls':3}and len(held)==67 and len(c['width_warnings'])==37 and c['acquisition']==0
assert c['raw_controls_newlines_indent_english_numbers_checks']and len(c['same_source_body_same_Korean_pairs'])==10 and len(c['recorded_uncertain_locations'])==7
assert all(not v for v in c['current_variants_within_read194'].values())and c['original_all3_equal']
assert p['completion_report_request']==load('completion-report-request.json')and p['completion_report_request']['sent']is False
assert len(load('nibel-vincent-modern-reading-117.json')['rows'])==76 and len(load('nibel-official-references-117.json'))==19 and len(load('nibel-cross-edition-comparison-117.json'))==9
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in plan['source_caches_sha256'].items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]]
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==126
for r in rows:
 m=r['field'];i=r['string_id'];assert i not in plan['maps'][m]['published_before_114_ids']and r['apply']is False
 for d in range(3):
  q=ds[d][m][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[k2]
assert all(r['text']==''and r['apply']is False and not r['original_references']for r in held)
assert sum(r['status']=='held_verified_non_text_terminal_boundary'for r in held)==2
assert plan['decoded_source_read_record_count']==503 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==5268 and 503+2+5268==5773
lookup={(r['field'],r['string_id']):r for r in rows}
refs={r['id']:r for r in load('nibel-official-references-117.json')}
assert lookup['SININB2.DAT',11]['text']=='「……'+refs['$C3110_MAIN_5400_0200_00_vin']['kr_text']+'」'
assert lookup['SININB2.DAT',117]['text']=='{VINCENT}\n「'+refs['$C3110_MAIN_5500_0300_00_vin']['kr_text']+'……」'
assert '아무래도'not in lookup['SININB2.DAT',70]['text']and'것 같'not in lookup['SININB2.DAT',70]['text']
assert c['official_callback_width_checks'][1]['proposal_px']==136 and c['official_callback_width_checks'][1]['minimum_existing_window_px']==126

def code(t):
 if t is None:return '—(유효 본문 없는 종단 경계)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-117-intro.md').read_text(encoding='utf-8-sig').rstrip(),'','## 번역 대조126개','','현재 열은 디스크1 추출 스냅숏 기준이다. 이번 두 지도에서 읽은194레코드의 현재 한글·바이트·창은 세 디스크 사이에 차이가 없다. 원본 정적 호출이 있는 모든 문구가 정상 디스크1 진행에 나온다고 주장하지 않는다. `␠`는 행 첫 공백 표시이며 제안 JSON에는 실제 공백이 들어 있다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 공식 원시 대조 행','','같은 발화 어구·다른 문장의 이름·다른 사건의 말투 참고를 구별한다. 실제 일본어 차이는 `nibel-cross-edition-comparison-117.json`의9쌍에 보관했다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 동일 본문 대조10쌍','','이름 삽입이 다른 두 화자의 공통 본문과 익명 공유 문구를 구별해 대조했다. 같은 일본어 본문을 괜히 다르게 번역하지 않는다.','','| 위치1 | 위치2 | 공통 한국어 본문 |','|---|---|---|']
for one,two in c['same_source_body_same_Korean_pairs']:
 r=lookup[tuple(one)];t=r['text'];t=t.split('\n',1)[1]if t.startswith('{')else t;body.append('| '+' | '.join([one[0]+'/'+str(one[1]),two[0]+'/'+str(two[1]),code(t)])+' |')
body+=['','## 이 지도 직접 호출 없는 공유 문구와 종단 경계67개','','유효 문구65개는 읽었으나 이 지도에서 부르지 않아 번역 완료로 세지 않는다. 본문이 없는 종단 경계2개는 원본 재확인 근거로 따로 표시했다. 다른 지도에서 쓰는 문구를 전역 미사용이라고 단정하지 않는다.','','| 위치 | 일본어 | 현재 디스크1 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current_by_disc']['1']),r['reason']])+' |')
body+=['','## 독해 범위','','이번 지하 방은 전체165레코드를 검사했다. 지하 통로는 필요한29레코드만 읽거나 종단 경계를 확인했고 나머지136개는 현재 지역 독해에서 미독해로 남겼다.','','| 지도 | 저장 | 유효 일본어 독해 | 본문 없는 경계 확인 | 미독해 | 새 초안 |','|---|---:|---:|---:|---:|---:|']
for m in ['SININB2.DAT','SININB1.DAT']:
 q=plan['maps'][m];body.append(f"| {m} | {q['slots']} | {len(q['source_read_ids_this_review'])} | {len(q.get('source_verified_non_text_ids',[]))} | {len(q['source_unread_ids_this_review'])} | {sum(n==m for n,i in keys)} |")
body+=['','니블 지역 합계는 유효 본문503독해 + 종단 경계2확인 + 일반 미독해5268 = 추출5773레코드다. 전체 원본 물리5782슬롯과9개 빈 생략 슬롯은 별도 기록한다.','','## 정식 문구의 폭 확인','','공식 한국어를 줄이지 않은 상태다. 실제 표시 확인 전이며,117번의 문구를 줄이거나 줄 제어를 바꾼 변경안은 확정하지 않았다.','','| 위치 | 제안px | 기존 창px | 내용 영역 추정px | 상태 |','|---|---:|---:|---:|---|']
for q in c['official_callback_width_checks']:body.append(f"| {q['field']}/{q['string_id']} | {q['proposal_px']} | {q['minimum_existing_window_px']} | {q['available_estimate_px']} | {'폭 검수 보류·공식 문구 유지'if q['exceeds_estimated_content_area']else'추정 범위 내·실기 미확인'} |")
body+=['','## 표시 폭 확인37곳','','원문 줄·조사·고유명사와 시그니처를 보존한 기본 글꼴 추정이다. 실제 새 글리프 매핑과 구동 확인을 대신하지 않는다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==126
name='117-빈센트의-악몽과-동행.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_117=607,pending_direct_after_117=312,published_output_117=name);plan.setdefault('publications',{})['117']={'direct':126,'maps':['SININB2.DAT','SININB1.DAT']}
for m in ['SININB2.DAT','SININB1.DAT']:plan['maps'][m]['published_new_ids_117']=sorted(i for n,i in keys if n==m)
plan['historical_reading_note']=plan['historical_reading_note'].replace('126새직접초안은아직미발행','준비당시126새직접초안은미발행이었으며현재117번으로발행')
count=a['translated_unique_ids']+126;assert count==7318
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7329,per_output_display_row_sum=7334);a['per_output'][name]=126;a['legacy_row_counter_note']='출력별 표시행 합계7334. 기존 누적7329는35번에서08번 재수록5행을 제외하며 고유ID7318과 구별한다.'
p['outputs'].append({'name':name,'description':f'빈센트첫만남·죄고백104/동행22=126(수정107유지19)·ASK3·획득0·기존지명1중복제외·미호출65+종단경계2별도.원작죄책감·못했다반복·사랑아니존경수정/일행별속죄반박/티파직접존대와방백미확정/공유질문50·동일본문10쌍/진행변수04ab·0644분기.리버스첫마디·眠らせてくれ공식한국어본문그대로/罪늘었다구문차이추정어배제·현대문맥76·공식원시19·비교9쌍·공식프로필2.3디스크현재194개동일·종단164원본재확인·독해503+본문없음2/미독해5268.폭37·공식136/창126유지.지역607/919발행312남음.고유필드7318={a["percent"]}%전투668튜토360획득265.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_117']=plan
p['nibel_vincent_preparation_117'].update(status='draft_published_no_runtime_validation',new_published_coverage=126,raw_official_refs=19,source_decoded_read_region=503,source_verified_non_text_region=2,source_current_unread_region=5268,current_records_read=505)
p['nibel_vincent_review_117']={'direct_reviewed':126,'stats':c['stats'],'ask_calls':3,'acquisition':0,'acquisition_total_unchanged':265,'held_valid_uncalled':65,'held_verified_non_text_terminal':2,'old_map_label_not_recounted':[['SININB1.DAT',5]],'official_raw_rows':19,'modern_first_meeting_rows_read':76,'comparison_pairs':9,'same_source_body_same_Korean_pairs':c['same_source_body_same_Korean_pairs'],'official_callback_width_checks':c['official_callback_width_checks'],'source_name_insertion_and_unclosed_quote_preserved':True,'source_101_added_target_newline_removed':True,'current_variants_within_read194':c['current_variants_within_read194'],'recorded_uncertain_locations':c['recorded_uncertain_locations'],'proper_name_punctuation_exceptions':c['proper_name_punctuation_exceptions'],'width_flags':37,'source_decoded_read_region':503,'source_verified_non_text_region':2,'source_unread_region':5268,'current_read_region':505,'region_direct_published':607,'region_direct_total':919,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['outstanding_checks'].append('117 폭37곳·공식眠らせてくれ한국어136px/창126px를축약없이보존하고사용자에게알림.현재본문/바이트/창194개세디스크동일.원본B1/B2각164는끝경계본문없음으로재확인·빈대사로계산안함.루크레치아공식직접출전미확인·26/112의방백/직접대상미확정기록.실기·새글리프미확인.원문유효독해503+경계2/미독해5268·직접919중607초안312남음.')
p['next']='신라 저택 지하의 세피로스 재회·리유니온과 탈출 기록·잭스 회상에 해당하는 SININB32/33/35/42/52를 읽는다.원작5년전회상의기존문구와신규현재분기를구별하고크라이시스코어·현대공식대응을확인한다.저택과니블산의전투문구및남은모든구간도계속한다.'
p['next_evidence']=f'117번126발행→고유필드7318/13118={a["percent"]}%.출력117·전투668·튜토360·획득265.니블919직접중607발행312남음.503유효본문독해/2종단경계/5268일반미독해.모든구간완료후지휘자보고요청은미전송유지.디스크1전체미완료·목표active.'
notes=load('nibel-vincent-decision-notes-117.json');notes['status']='117번126개 초안 발행.폭·직접상대·정식 이름 출전의 명시된 미확정 항목은 검수로 남김.';notes['published_output']=str(dest)
assert p['completion_report_request']==load('completion-report-request.json')and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
dest.write_text(text,encoding='utf-8');(w/'events-batch-117-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['nibel_vincent_review_117']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-117.json',plan),('nibel-vincent-decision-notes-117.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7334 and dest.read_bytes()==(w/'events-batch-117-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':116,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':126,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total_unchanged':265,'disc1_story_complete':False,'source_decoded_read_region':503,'source_verified_non_text_region':2,'source_unread_region':5268,'current_read_region':505,'region_direct_published':607,'region_direct_total':919,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-117-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'기존116산출물불변·원본캐시불변','니블후속',312)
