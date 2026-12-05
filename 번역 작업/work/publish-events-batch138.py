from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-138-proposals.json');c=L('events-batch-138-checks.json');plan=L('rocket-reading-plan-138.json');prev=L('events-batch-137-publication-checks.json')
assert len(p['outputs'])==137 and p['unique_field_coverage']==a and a['translated_unique_ids']==8109 and a['per_output_display_row_sum']==8125 and a['published_field_row_counter']==8120 and a['battle_reviewed_rows']==784
assert len(rows)==35 and c['stats']=={'edit':35,'acquisition':1,'ask_calls':1} and len(c['width_warnings'])==2 and sum(x[2]>x[3]for x in c['width_warnings'])==0 and len(c['current_variant_locations'])==32
assert c['current_same_decoded_hex_variant_ids']==[160]and len(a['reviewed_nontext_reference_locations'])==2
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch138_ids'].items()for i in ids}and len(keys)==35 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
comparison=L('rocket-cross-edition-comparison-138.json');assert comparison['raw_exact_record_count']==0 and comparison['same_event_official_full_utterance_transplants']==0

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-138-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조35개','','현재 열은 디스크1 스냅샷이다. 서로 다른32위치의2·3본문은 별도 표에 실었다. 전체 디스크별 바이트·창·참조는 JSON에 있다. ␠는 줄 첫 공백이며 JSON에는 실제 공백이다. 줄 끝 공백도 JSON에 보존했다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 현재 디스크별 변형32곳','','| 위치 | 디스크1 현재 추출 | 디스크2·3 현재 추출 |','|---|---|---|']
for r in rows:
 if len(set(r['current_by_disc'].values()))==1:continue
 assert r['current_by_disc']['2']==r['current_by_disc']['3']
 body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['current_by_disc']['1']),code(r['current_by_disc']['2'])])+' |')
body+=['','## 공식 대조10행','','암호3행과 휴지 마테리아7행의 용어 근거다. 같은 사건의 대사 전문 이식은0건이다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-138.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인2곳','','추정상 기존 창을 넘는 행은 없지만181은 창 폭과 같고185는 여유가 작다. 공백·조사·정식 명칭을 줄이지 않고 실제 글꼴·창에서 확인한다. 새 문구의 게임 인코딩·실제 화면 검수는 하지 않았다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 장면','','이번35개로 로켓 지역 비어 있지 않은 직접 참조449개 중420개를 작성했고 산소통 구조·탈출 포드29개가 남았다. 원문·현재는 남은 문맥까지449개를 읽었다. 지역 저장 유효텍스트4330개 중 참조 밖3881개는 아직 전문 독해하지 않았다. 빈 직접 참조2개는 동적 시계창 바탕으로 분류했으며 번역 개수에는 더하지 않는다.','','누적 필드 고유ID는8144/13118개(62.08%)다. 전투784개·튜토리얼360개는 그대로이며 획득 문구는1개를 더해283개다. 이 필드 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이다. 미추출85개 필드·전투·UI를 포함한 전체 완료율이 아니며 디스크1 전체와 전 구간 번역은 미완료다. 모든 구간 번역과 최종 대조 뒤 지휘자 채팅에 완료 보고한다.']
name='138-마테리아룸의-암호와-시드의-조언.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==35
for m,ids in plan['selected_batch138_ids'].items():plan['maps'][m]['published_new_ids138']=ids
plan.update(published_batch138=True,published_output_138=name,published_nonempty_direct=420,pending_nonempty_direct=29)
a.update(translated_unique_ids=8144,percent=round(8144/13118*100,2),published_field_row_counter=8155,per_output_display_row_sum=8160);a['per_output'][name]=35;a['legacy_row_counter_note']='출력별 표시행 합계8160. 기존 누적8155은35번에서08번 재수록5행을 제외하며 고유ID8144와 구별한다.'
p['outputs'].append({'name':name,'description':'마테리아룸35개전부수정·ASK1획득1.정식암호3/휴지마테리아7근거·raw전문/본문후보0,160인용과167입력창동문.〇✕△☐순서/원문들여쓰기·끝공백/181二回두번복원·D1현재♥를원문제어로오인없음.시드추측/단정뒤늦은유보/기억실패와성공자랑의익살,힌트정답수정없음.보호시스템일반기능/인가사용자접근문맥판단.원문hexrefs3동일/current본문32위치D1vsD2·3상이,160읽기동일hex변형별도.폭2중181창과동일·초과0/축약없음.지역420/449·29남음/全449독해·참조밖3881미독해.필드8144=62.08%·전투784튜토360유지·획득283.'})
p['rocket_preparation_138'].update(published=True,output=str(dest),new_drafted=35,published_region_valid_direct=420,pending_region_valid_direct=29)
p['rocket_input_review_138']={**c,'output':str(dest),'field_unique_after':8144,'field_percent_after':a['percent'],'acquisition_total_after':283,'decision_notes':'work/rocket-input-decision-notes-138.json','cross_edition_comparison':'work/rocket-cross-edition-comparison-138.json'}
p['outstanding_checks'].append('138 마테리아룸35초안.현재본문32위치D1vsD2·3변형과160읽기동일hex변형보존.원문은3같음/실기오류확정아님.폭2중181창과같고185근접·초과0/축약없음.힌트의확신과실제정답구별/퍼즐정답으로원문수정없음.160인용/167지시문정확히동일·ASK1/획득1.새글리프·실기미검수.지역420/449·산소통/포드29남음,全449원문/현재독해·참조밖3881미독해.')
p['acquisition_wording']+=' 138번 휴지 마테리아1획득을 더해 누적283개.手にいれた!는 손에 넣었다!로 유지.'
p['next']='산소통8번의 사고와 시에라 구조·탈출포드29개를 번역.132의과거검사/자기희생대사와후기의시드자책·시에라구조·점검을믿는말을연결.전체완료후에만지휘자보고.'
p['next_evidence']='138 35발행→필드8144/13118=62.08%,출력138·전투784튜토360유지·획득283.로켓직접420/449·29남음·빈2비대사해결.원문현재449독해·지역참조밖3881미독해.기존137문서·원본캐시불변·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8160
notes=L('rocket-input-decision-notes-138.json');notes.update(status='35개수동초안검증·발행.암호인용/입력창동문·버튼순서/ASK/공백보존·공식10행.현재32본문변형/160hex변형보존.폭2·초과0,실기미검수.',output=str(dest))
dest.write_text(text,encoding='utf8');(w/'events-batch-138-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_input_review_138']['output_sha256']=h
for n,o in [('rocket-reading-plan-138.json',plan),('rocket-input-decision-notes-138.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-138-review.md').read_bytes()
save('events-batch-138-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':35,'unique_field_coverage':8144,'percent':a['percent'],'field_legacy_counter':8155,'per_output_display_row_sum':8160,'battle_rows_unchanged':784,'acquisition_total_after':283,'disc1_story_complete':False,'source_valid_read_region':449,'source_unread_region':3881,'current_read_region':449,'current_unread_region':3881,'region_direct_valid_drafted':420,'region_direct_valid_pending':29,'empty_original_direct_pending':0,'resolved_nontext_clock_bases':2,'current_text_variant_locations':32,'current_decoded_same_hex_variant_ids':[160],'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('138発行:フィールド8144/13118=62.08%,地域420/449.戦闘784維持/획득283.既存137文書/원본캐시불변·보고미전송')
