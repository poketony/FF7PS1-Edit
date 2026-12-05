from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');load=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
p=load('event-translation-progress.json');a=load('translation-progress-audit.json');c=load('events-batch-116-checks.json');rows=load('events-batch-116-proposals.json');held=load('events-batch-116-held.json');plan=load('nibel-reading-plan-116.json')
assert len(p['outputs'])==115 and a['translated_unique_ids']==7169 and a['published_field_row_counter']==7180 and a['per_output_display_row_sum']==7185
assert len(rows)==23 and c['stats']=={'ask_calls':3,'edit':18,'keep':5,'acquisition':6}and len(held)==37 and len(c['width_warnings'])==4
assert c['raw_controls_newlines_punctuation_indent_english_checks']and c['canonical_magicup_JP_hex_KO']and c['canonical_capacity_JP_hex_KO']and c['same_piano_notes_previous32_button_word_difference_only']
assert p['completion_report_request']==load('completion-report-request.json')and p['completion_report_request']['sent']is False
assert len(load('nibel-hojo-modern-reading-116.json')['rows'])==48 and len(load('nibel-official-references-116.json'))==4
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in plan['source_caches_sha256'].items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]]
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==23
for r in rows:
 m=r['field'];i=r['string_id'];assert i not in plan['maps'][m]['published_before_114_ids']and r['apply']is False
 for d in range(3):
  q=ds[d][m][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows')]:assert r[k][str(d+1)]==q[k2]
assert all(r['text']==''and r['apply']is False and not r['original_references']for r in held)
lookup={(r['field'],r['string_id']):r for r in rows}
assert '솔과 라가 없는'in lookup['SININ1_1.DAT',170]['text']and lookup['SININ1_1.DAT',168]['text'].endswith('\n'+' '*5)
assert lookup['SININ2_1.DAT',20]['text']==' '*8 and lookup['SININ2_1.DAT',23]['text']=='\n'+' '*8+'눈금'
assert all('손에 넣었다!'in r['text']for r in rows if'手にいれた!'in r['japanese'])

def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-116-intro.md').read_text(encoding='utf-8-sig').rstrip(),'','## 번역 대조23개','','현재 한글은 디스크1 기준이다. 이번에 읽은 상층62개에서는 세 디스크의 현재 본문·바이트·창 차이가 없다. `␠`는 행 첫 공백을 표시하며 제안 JSON에는 실제 공백이 들어 있다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 공식 원시 대조 행','','호조의 다른 사건에 쓰인 문장은 말투 참고로 구별하고, 턱스·오딘은 명칭의 대응으로 적용했다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 읽었지만 이 지도 직접 호출 없는37개','','다른 지도와 공유하는 저장 문구다. 전역 미사용으로 단정하지 않고 이번 지도에서 활성화하거나 번역 완료로 세지 않는다. 현재의 의미 불명 디코딩도 실제 정상 진행의 표시 오류로 단정하지 않는다.','','| 위치 | 일본어 | 현재 디스크1 | 상태 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current_by_disc']['1']),r['reason']])+' |')
body+=['','## 지도별 실제 독해 범위','','빠진 ID를 읽은 것으로 처리하지 않는다. 전체 목록은 `nibel-reading-plan-116.json`에 남겼다.','','| 지도 | 저장 레코드 | 이번 지역 독해에서 읽음 | 미독해 | 이번 초안 새 직접 참조 |','|---|---:|---:|---:|---:|']
for m in plan['selected_batch_116_maps']:
 q=plan['maps'][m];body.append(f"| {m} | {q['slots']} | {len(q['source_read_ids_this_review'])} | {len(q['source_unread_ids_this_review'])} | {sum(n==m for n,i in keys)} |")
body+=['','지하통로 SININB1의28개는 후속 빈센트 문맥으로만 읽었다. 상층에서 새로 읽은62개와 합쳐90개를 추가했으며, 니블 지역 독해 누적은339/5773개다.','','## 표시 폭 확인4곳','','원문 줄·조사·단위와 수량을 보존한 상태의 추정이다. 376px의 이동 순서 문구를260px 창에 맞추는 변경은 확정하지 않았다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==23
name='116-신라-저택의-금고와-호조의-편지.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_116=481,pending_direct_after_116=438,published_output_116=name);plan.setdefault('publications',{})['116']={'direct':23,'maps':plan['selected_batch_116_maps']}
for m in plan['selected_batch_116_maps']:plan['maps'][m]['published_new_ids_116']=sorted(i for n,i in keys if n==m)
count=a['translated_unique_ids']+23;assert count==7192
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7203,per_output_display_row_sum=7208);a['per_output'][name]=23;a['legacy_row_counter_note']='출력별 표시행 합계7208. 기존 누적7203은35번에서08번 재수록5행을 제외하며 고유ID7192와 구별한다.'
p['outputs'].append({'name':name,'description':f'신라저택금고편지6/1층피아노보상5/2층금고10/보상2=23(수정18유지5)·ASK3·획득6·맥락미호출37보류·기존2재독중복제외.호조공식말투·실험도구화/そら=ソラ말장난/다이얼숨은4번째빈선택/20초·방향·걸음·숫자/눈금·공백결과형식/피아노화음·방향교정.공식4원시·현대호조48·원작공통소지한도/매직업일치·티파피아노ボタン차이구별.상층508중62독해446미독해·지하맥락28추가·지역339독해5434미독해·481/919직접발행.폭4(걸음376/창260)·미구동.고유필드7192={a["percent"]}%전투668튜토360획득265.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_116']=plan
p['nibel_manor_safe_review_116']={'direct_reviewed':23,'stats':c['stats'],'held_read_without_local_reference':37,'already_published_reread_not_recounted':c['already_published_reread_not_recounted'],'official_raw_rows':4,'modern_hojo_context_read':48,'width_flags':4,'walking_hint_proposal_px':376,'walking_hint_existing_window_px':260,'wordplay_sora_sol_la_preserved':True,'hidden_fourth_ASK_option_blank5_preserved':True,'piano_wrong_directions_and_chords_corrected':True,'same_piano_notes_previous32_button_word_difference_only':True,'canonical_magicup_JP_hex_KO':True,'canonical_capacity_JP_hex_KO':True,'source_read_region_total':339,'source_unread_region_total':5434,'selected_maps_read_records':62,'selected_maps_unread_records':446,'next_vincent_context_read_records':28,'region_direct_published':481,'region_direct_total':919,'acquisition_total':265,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['acquisition_wording']+=' 116번 트윈 바이퍼/실버 메가폰/에너미 런처/오딘/지하실 열쇠/매직 업6개도 손에 넣었다!로 대조해 누적265개.'
p['outstanding_checks'].append('116 폭4곳·걸음순서376px/창260px는조사·단위·줄을보존하고표시변경미확정.실청·실기·새글리프미확인.そら/ソラ말장난한국어기능번역·원본입력특수처리+비공식보조공략구별.무기3개/매직업/키아이템분류·지하실열쇠공식직접출전미확인.읽은미호출37보류·상층508중62만읽음446미독해·지하문맥28.지역339독해5434미독해·직접919중481발행438남음.')
p['next']='신라 저택 지하 SININB2의 빈센트 첫 만남·루크레치아·자책과 동행 조건을 원본 장면으로 읽는다.지하통로SININB1의118~139는이미문맥으로읽었지만아직초안미발행이다.주도인물이클라우드/티파/시드인후반선택분기와정식용어를구별해번역하고지하세피로스·탈출기록·다른모든구간을계속한다.'
p['next_evidence']=f'116번23발행→고유필드7192/13118={a["percent"]}%.출력116·전투668·튜토360·획득265.니블919직접중481발행438남음.지역독해339/5773.모든구간완료후지휘자채팅보고요청은미전송보존.디스크1전체미완료·목표active.'
assert p['completion_report_request']==load('completion-report-request.json')and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
dest.write_text(text,encoding='utf-8');(w/'events-batch-116-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['nibel_manor_safe_review_116']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-116.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7208 and dest.read_bytes()==(w/'events-batch-116-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':115,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':23,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':265,'disc1_story_complete':False,'source_read_region_total':339,'source_unread_region_total':5434,'region_direct_published':481,'region_direct_total':919,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-116-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'이전115산출물불변·원본캐시불변','니블후속',438)
