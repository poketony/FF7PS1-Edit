from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-141-proposals.json');c=L('events-batch-141-checks.json');plan=L('wutai-reading-plan-141.json');prev=L('events-batch-140-publication-checks.json')
assert len(p['outputs'])==140 and p['unique_field_coverage']==a and a['translated_unique_ids']==8241 and a['per_output_display_row_sum']==8257 and a['published_field_row_counter']==8252 and a['battle_reviewed_rows']==784
assert len(rows)==168 and c['stats']=={'keep':21,'edit':147} and len(c['width_warnings'])==56 and sum(x[2]>x[3]for x in c['width_warnings'])==16
assert c['current_selected_text_all3_equal'] and not c['current_same_decoded_hex_variants']and len(a['reviewed_nontext_reference_locations'])==2
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch141_ids'].items()for i in ids}and len(keys)==168 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
comparison=L('yuffie-cross-edition-comparison-141.json');assert comparison['raw_exact_record_count']==12 and comparison['confirmed_same_event_full_transplants']==0

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-141-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조168개','','현재 열은 같은ID의 디스크1 스냅샷이다. 두 맵 각각의 세 디스크 본문·hex는 같다. JSON에 디스크별 원문·현재·창·참조를 보존했다. 같은 원문72개는 두 맵에서 같은 한국어로 이어 읽는다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조4행','','다른 사건의 말투·마테리아 수집 동기 참고다. 이번 원작과 같은 대사 전문으로 이식한 행은 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('yuffie-official-references-141.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 두 맵의 원문 차이12곳','','| ID | YOUGAN 원문 | YOUGAN3 원문 | 구별 |','|---|---|---|---|']
for q in comparison['original_two_map_actual_differences']:body.append('| '+' | '.join([str(q['string_id']),code(q['map1_japanese']),code(q['map3_japanese']),q['difference_category']])+' |')
body+=['','## 표시 폭 확인56곳','','기존 최소 창을 넘는 추정은16곳이다. 특히YOUGAN/84의 마지막 점괘·방향 한 줄은291px로 기존223px 창보다 길다. 원래 줄·조사·반복을 줄이지 않고 표시 폭 검수 항목으로 남겼다. 원문 방향 정보를 삭제하는 대신 실제 글꼴·창에서 확인한다. 새 문구의 게임 인코딩·실기 검수는 하지 않았다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 읽은 범위와 남은 구간','','이번168개를 더해 우타이 관련25맵의 직접 참조729개 중236개를 작성했고493개가 남았다. 원문은319/2761개를 읽었으며2442개는 아직 전문을 읽지 않았다. 현재는 세 디스크의248개 캐시 슬롯을 읽었고2514개는 아직 전문을 읽지 않았다. 현재만 있는YOUGAN2/69와 원본 미참조 편지10개를 새 번역 수에 포함하지 않았다.','','누적 필드 고유ID는8409/13118개(64.10%)다. 전투784개·튜토리얼360개·획득283개는 유지했다. 이 필드 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이다. 미추출85개 필드·전투·UI를 포함한 전체 완료율이 아니며 디스크1 전체와 전 구간 번역은 미완료다. 다음은 우타이 시가지와 유피의 집·마테리아 반환 실랑이, 턱스와 코르네오의 대치, 다차오·오강의 탑을 원문 순서와 분기에 따라 읽는다. 모든 구간 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고한다.']
name='141-황무지의-유피와-사라진-마테리아.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==168
for m,ids in plan['selected_batch141_ids'].items():plan['maps'][m]['published_new_ids141']=ids
plan.update(published_batch141=True,published_output_141=name,published_nonempty_direct=236,pending_nonempty_direct=493)
a.update(translated_unique_ids=8409,percent=round(8409/13118*100,2),published_field_row_counter=8420,per_output_display_row_sum=8425);a['per_output'][name]=168;a['legacy_row_counter_note']='출력별 표시행 합계8425. 기존 누적8420은35번에서08번 재수록5행을 제외하며 고유ID8409와 구별한다.'
p['outputs'].append({'name':name,'description':'황무지2맵84+84=168(수정147유지21),ASK0획득0.동일원문72동일K·실제차이12보존/디스크1vs3아닌한판본두맵.39이일은→40~46『은』조사말장난/동료목소리구별·20원본{YUFFIE}복원·57/60/64같은행방질문동일본문/59·61동문·나나키킁킁/코는거짓말안함주어복원.의도반복/장음외침과포효·일반낱말내부장음3어휘구별·티파/나나키깨달음끝말다듬기.55지도3미닫힘인용원형·YOUGAN80~86북방향/점괘/추정/페이지보존·지도3에추가없음.현재3본문hex동일·지도3/23sourceCloudvs현재병사동일슬롯참조근거·원본미참조편지등10독해/새계수0.공식맥락4행·침묵raw후보12別人/동사건전문0.폭56중16초과추정/축약없음.지역236/729·493미초안·원문319현재248독해.필드8409=64.10%전투784획득283유지.'})
p['wutai_preparation_141'].update(published=True,output=str(dest),new_drafted=168,published_region_valid_direct=236,pending_region_valid_direct=493)
p['yuffie_wilderness_review_141']={**c,'output':str(dest),'field_unique_after':8409,'field_percent_after':a['percent'],'acquisition_total_unchanged':283,'decision_notes':'work/yuffie-wilderness-decision-notes-141.json','cross_edition_comparison':'work/yuffie-cross-edition-comparison-141.json'}
p['outstanding_checks'].append('141황무지168초안.폭56중16초과추정/YOUGAN84점괘/방향줄291px vs223특히확인·原줄/조사/반복축약없음.두맵72동문동일K/12실제차이·55지도3닫는괄호원본부재보존·原20이름코드복원·39~46은말장난.70~72무명침묵화자미확정/주소보존.현재지도3/23병사본문vs原Cloud신라!?같은MES주소참조/실제화면오류관찰아님.지도1북방향삭제없이/지도3없는북추가없음.미참조편지등10맥락독해/일반진행정사로단정없음.새글리프/실기미검수.지역236/729·493미초안·원문319현재248독해.')
p['next']='우타이시가지와유피의집을원문/현재/원본분기별로이어읽고번역.공식우타이/인물/소환명표기근거를확인하고현대임시정부/원작패전관광지의차이를구별.이어턱스/코르네오/다차오/오강탑과관련전투.전체완료후에만지휘자보고.'
p['next_evidence']='141 168발행→필드8409/13118=64.10%,출력141·전투784튜토360획득283유지.우타이25맵直接236/729·493남음·원문319/2761독해2442미독해·현재248/2762슬롯읽음2514미독해.기존140문서와22원본캐시불변·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8425
notes=L('yuffie-wilderness-decision-notes-141.json');notes.update(status='168개수동초안검증·발행.조사은연결/72동문동일K/12실제변형·방향/누락원형·무명침묵불확실성·미참조10보류.폭56중16초과추정·실기미검수.',output=str(dest),lexical_long_vowel_exceptions=['ハハーン→아하','カンケー→상관','ヤロー→자식'],ending_review=['56빈센트그런거였나/빠져있군','82티파깨달음구나/의지거야','83나나키깨달음구나/발견었어'])
dest.write_text(text,encoding='utf8');(w/'events-batch-141-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['yuffie_wilderness_review_141']['output_sha256']=h
for n,o in [('wutai-reading-plan-141.json',plan),('yuffie-wilderness-decision-notes-141.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-141-review.md').read_bytes()
save('events-batch-141-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':168,'unique_field_coverage':8409,'percent':a['percent'],'field_legacy_counter':8420,'per_output_display_row_sum':8425,'battle_rows_unchanged':784,'acquisition_total_unchanged':283,'disc1_story_complete':False,'source_valid_read_region':319,'source_unread_region':2442,'current_cache_read_region':248,'current_cache_unread_region':2514,'region_direct_valid_drafted':236,'region_direct_valid_pending':493,'region_maps':25,'original_stored_slots':2761,'cache_rows':2762,'same_original_across_maps72_identical_Korean':True,'actual_map_variants12_preserved':True,'original_unused_context10_new_coverage':0,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('141발행:필드8409/13118=64.10%,우타이236/729·493남음.전투784획득283유지.기존140문서/22원본캐시불변·보고미전송')
