from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-142-proposals.json');c=L('events-batch-142-checks.json');plan=L('wutai-reading-plan-142.json');prev=L('events-batch-141-publication-checks.json')
assert len(p['outputs'])==141 and p['unique_field_coverage']==a and a['translated_unique_ids']==8409 and a['per_output_display_row_sum']==8425 and a['published_field_row_counter']==8420 and a['battle_reviewed_rows']==784
assert len(rows)==76 and c['stats']=={'keep':5,'edit':71,'acquisition':1} and len(c['width_warnings'])==26 and sum(x[2]>x[3]for x in c['width_warnings'])==8 and c['official_reference_rows_saved']==18
assert c['current_selected_text_all3_equal']and c['current_selected_hex_all3_equal']and len(a['reviewed_nontext_reference_locations'])==2
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch142_ids'].items()for i in ids}and len(keys)==76 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
comparison=L('wutai-cross-edition-comparison-142.json');assert comparison['raw_exact_record_count']==3 and comparison['raw_whole_exact_count']==1 and comparison['same_event_full_transplants']==0
assert p['wutai_proper_names_retrospective_142']['actual_translation_correction_count']==0

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-142-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조76개','','현재 열은 디스크1 스냅샷이다. 선택한 본문·hex는 세 디스크가 같다. JSON에 원문 주소·각 디스크 본문·바이트·창을 보존했다. ␠는 줄 첫 공백이며 JSON에는 실제 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조18행','','같은 이름·친근한 말버릇·물품을 확인하는 근거다. 전체 대사 전문을 같은 사건의 정식 문구로 이식한 행은 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('wutai-official-references-142.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인26곳','','기존 최소 창을 넘는 추정은 UUTAI1/2·7·11·17, UUTAI2/16, UTA_WA/4·5, UTA_IM/7의8곳이다. 원문 줄·조사·명칭을 줄이지 않고 표시 검수 대상으로 남겼다. 정식 한국어 고유명사도 임의 축약하지 않았다. 실제 게임 인코딩·글꼴·창에서 본 검수는 아니다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 구간','','이번76개로 우타이 관련25맵의 직접 참조729개 중312개를 작성했고417개가 남았다. 원문은379/2761개를 읽었으며2382개는 아직 전문을 읽지 않았다. 현재는 세 디스크의324개 캐시 슬롯을 읽었고2438개는 아직 전문을 읽지 않았다. 읽은 범위·미독해ID는 `work/wutai-reading-plan-142.json`에 있다.','','누적 필드 고유ID는8485/13118개(64.68%)다. 전투784개·튜토리얼360개는 유지하고 획득 문구는MP 흡수1개를 더해284개다. 이 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이며 미추출85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 다음은 유피 집의 마테리아 반환과 레버, 턱스와 코르네오의 추격, 다차오·오강의 탑과 관련 전투를 이어 확인한다. 모든 구간 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고한다.']
name='142-우타이의-주민과-턱스의-조건.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==76
for m,ids in plan['selected_batch142_ids'].items():plan['maps'][m]['published_new_ids142']=ids
plan.update(published_batch142=True,published_output_142=name,published_nonempty_direct=312,pending_nonempty_direct=417)
a.update(translated_unique_ids=8485,percent=round(8485/13118*100,2),published_field_row_counter=8496,per_output_display_row_sum=8501);a['per_output'][name]=76;a['legacy_row_counter_note']='출력별 표시행 합계8501. 기존 누적8496은35번에서08번 재수록5행을 제외하며 고유ID8485와 구별한다.'
p['outputs'].append({'name':name,'description':'우타이6맵76(수정71유지5),ASK0획득1.삶/마테리아근원과큰바다문어/접객구별·주민체념/신앙흔들림화자판단·할아버지달오인과아이정정후렴3·묶여들려감/유행블랙유머·어린하이3.정식18행:거북도락정식띄어쓰기/다차오님/고도님/이리나/코르네오/턱스/MP흡수同物전각차이보존.탑/비늘잠정·공식전체부재주장아님.레노と기능별이거지/이말이지/말이야·53연결/현대라고참고·Cloud13けっこう조건수락/시드당연동의·Ti존대혼용교정/마테리아회수실용이유보존.무기철속담·둘러댐·見てって둘러보라/買った흥정구별·ちゃん양화자관계.정상세이브정본/간판앞공백『』/전단지빈줄·색뒤공백·6장보기조건보존.원시후보3=지명1침묵2/동사건전문0.기발행5곳명칭분신감사이미정렬·수정0/170파일본체해시확인.폭26중8초과추정/축약없음.지역312/729·417미초안·필드8485=64.68%전투784유지획득284.'})
p['wutai_preparation_142'].update(published=True,output=str(dest),new_drafted=76,published_region_valid_direct=312,pending_region_valid_direct=417)
p['wutai_village_review_142']={**c,'output':str(dest),'field_unique_after':8485,'field_percent_after':a['percent'],'acquisition_total_after':284,'decision_notes':'work/wutai-village-decision-notes-142.json','cross_edition_comparison':'work/wutai-cross-edition-comparison-142.json'}
p['outstanding_checks'].append('142주민/상점/탑앞협상76초안.폭26中UUTAI1/2·7·11·17,UUTAI2/16,UTA_WA/4·5,UTA_IM/7의8超추정·조사/이름축약없음.오강성의탑/수신님의비늘같은대상정식K근거미확인잠정·관련공식검색/팬미채택기록.18왜다차오상인지질문명칭/화제이유추가분기확인대상.レノ말버릇기능별K·Cloud13조건받음/시드당연응답·Ti혼용수정/도구점미완안내교정.원문/현재본문hexrefs3같음·정상세이브/간판부호/전단지형태보존.새글리프/실기미검수.지역312/729·417미초안/원문379현재324독해.')
p['acquisition_wording']+=' 142번 MP 흡수1획득을 더해 누적284개.원작ASCII MP와현대전각ＭＰ차이기록·정식같은물품명적용/손에넣었다!유지.'
p['next']='유피의집YUFY1/2의반환/고향기억/레버속임수60개를원본현재/분기별로읽고번역.이어턱스주점/코르네오와다차오추격/오강탑,원본전투진형620/621등확인.정식명칭근거미결은별도표시.전체완료후에만지휘자보고.'
p['next_evidence']='142 76발행→필드8485/13118=64.68%,출력142·전투784튜토360유지획득284.우타이25맵直接312/729·417남음·원문379/2761독해2382미독해·현재324/2762슬롯읽음2438미독해.기존141문서와22원본캐시불변·기발행이름감사수정0·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8501
notes=L('wutai-village-decision-notes-142.json');notes.update(status='76개수동초안검증·발행.공식18행/잠정탑·비늘/18질문불확실성표시·정상세이브/전단지형태·협상인과·레노기능별말버릇·아이후렴.폭26중8초과추정/실기미검수.',output=str(dest),official_reference_rows=18)
dest.write_text(text,encoding='utf8');(w/'events-batch-142-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['wutai_village_review_142']['output_sha256']=h
for n,o in [('wutai-reading-plan-142.json',plan),('wutai-village-decision-notes-142.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-142-review.md').read_bytes()
save('events-batch-142-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':76,'unique_field_coverage':8485,'percent':a['percent'],'field_legacy_counter':8496,'per_output_display_row_sum':8501,'battle_rows_unchanged':784,'acquisition_total_after':284,'disc1_story_complete':False,'source_valid_read_region':379,'source_unread_region':2382,'current_cache_read_region':324,'current_cache_unread_region':2438,'region_direct_valid_drafted':312,'region_direct_valid_pending':417,'region_maps':25,'original_stored_slots':2761,'cache_rows':2762,'current_source_hex_refs_all3_equal':True,'prior_name_audit_actual_corrections':0,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('142발행:필드8485/13118=64.68%,우타이312/729·417남음.전투784유지획득284.기존141문서/22원본캐시불변·보고미전송')
