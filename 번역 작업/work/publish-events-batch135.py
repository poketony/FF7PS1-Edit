from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-135-proposals.json');c=L('events-batch-135-checks.json');plan=L('rocket-reading-plan-135.json');prev=L('rocket-battle-publication-checks-134.json')
assert len(p['outputs'])==134 and p['unique_field_coverage']==a and a['translated_unique_ids']==7922 and a['per_output_display_row_sum']==7938 and a['published_field_row_counter']==7933 and a['battle_reviewed_rows']==784
assert len(rows)==77 and c['stats']=={'edit':66,'ask_calls':6,'keep':11,'acquisition':3}and len(c['width_warnings'])==27 and sum(x[2]>x[3]for x in c['width_warnings'])==7
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches={**prev['source_cache_hashes_unchanged'],**prev['battle_source_cache_hashes_unchanged']};assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch135_ids'].items()for i in ids}and len(keys)==77 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
comparison=L('rocket-cross-edition-comparison-135.json');assert comparison['raw_exact_record_count']==214 and comparison['same_original_event_full_utterance_transplants']==0
assert L('rocket-Cloud-signature-context-reading-135.json')['rows_read']==42

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-135-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조77개','','현재 열은 디스크1 추출 스냅샷이며 이번 선택 본문·바이트는 세 디스크가 같다. ␠는 줄 첫 공백이며 JSON에는 실제 공백을 보존했다. 말장난119·120·122는 원문 직역·변경 범위와 함께 읽을 의역 초안이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조7행','','클라우드의 같은 일본어 시그니처에 두 한국어가 있음을 그대로 남긴다. 각각의 앞뒤 문맥42개 행은 별도 JSON에 저장했다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-135.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인27곳','','기존 최소 창을 넘는 추정은7곳이다. 공식 표현·원작의 줄·조사를 줄이지 않았다. 현재도 창을 넘는 추정인 곳은 현재px를 함께 비교하며 실제 글꼴·사용자 지정 긴 이름·창으로 검수한다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 장면','','이번77개로 로켓 지역 유효 직접 참조449개 중275개를 초안으로 작성했고174개를 이어 다룬다. 빈 직접 참조2개는 별도 확인 중이다. 원문341개·현재281개를 읽었고 지역 저장 텍스트4330개 중 원문3989개·현재4049개는 아직 독해하지 않았다. 읽은 범위와 미독해 ID는 `work/rocket-reading-plan-135.json`에 남겼다. 저장 텍스트 전체와 실제 호출되는 비어 있지 않은 직접 참조 수를 혼동하지 않는다.','','누적 필드 고유ID는7999/13118개(60.98%)다. 전투784개·튜토리얼360개는 그대로이고 획득 문구는3개를 더해282개다. 이 필드 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이며 미추출85개 필드·전투·UI까지 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 다음은 발사대·턱스 대치와 후기 로켓·휴지 마테리아·산소통 구조 장면, 지도명 차이와 빈 참조를 이어 확인한다. 모든 구간의 번역·최종 대조 뒤에만 지휘자 채팅에 완료 보고한다.']
name='135-로켓-마을의-여관과-말장난.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==77
for m,ids in plan['selected_batch135_ids'].items():plan['maps'][m]['published_new_ids135']=ids
plan.update(published_batch135=True,published_output_135=name,published_nonempty_direct=275,pending_nonempty_direct=174)
a.update(translated_unique_ids=7999,percent=round(7999/13118*100,2),published_field_row_counter=8010,per_output_display_row_sum=8015);a['per_output'][name]=77;a['legacy_row_counter_note']='출력별 표시행 합계8015. 기존 누적8010은35번에서08번 재수록5행을 제외하며 고유ID7999와 구별한다.'
p['outputs'].append({'name':name,'description':'여관38+민가27+아이템/무기점12=77(수정66유지11),ASK6/획득3.선택원문/hex/refs/current본문/hex3디스크같음.주민くすぶる속태움·baten운평가vs시에라자책·접수っす친근존대/바텐업무·사적격식구별·화장실오기와소문/평가의주체보존.興味ないね선택33/36관심없어통일·정식관심없다/없어6행문맥42독해·원시ASK후보214중署名16(빈4제외)/일반YESNO198·전문동사건이식0.포스브레스공식동일물품·上海亭상해정/두업아이템잠정.말장난119/120/122수동의역변경이미지·직역별도·기자모함/기술자모아·카페테리아/마테리아참고·고물로켓/마테리아폭탄복원·과장/함장비동음표시.동적동료127/128동문·궁금해서/정진반복·1杯한잔·장음3/1원형.폭27중7초과추정/문구축약없음.지역275/449·174남음/빈2·원문341현재281독해.필드7999=60.98%·전투784튜토360유지/획득282.'})
p['rocket_preparation_135'].update(published=True,output=str(dest),new_drafted=77,published_region_valid_direct=275,pending_region_valid_direct=174,full_build_width_publication_pending=False)
p['rocket_village_review_135']={**c,'output':str(dest),'field_unique_after':7999,'field_percent_after':a['percent'],'acquisition_total_after':282,'decision_notes':'work/rocket-village-decision-notes-135.json','signature_context_reading':'work/rocket-Cloud-signature-context-reading-135.json','cross_edition_comparison':'work/rocket-cross-edition-comparison-135.json'}
p['outstanding_checks'].append('135 여관상점77초안.폭27중7초과추정(RKTINN1/27·28·33·99·100·103,RKT_I/50),공식관심없어및조사/원문줄축약없음.말장난119/120/122는원문직역과변경이미지·추가카페테리아·과장함장비동음수동기록한의역초안.상해정/함장/파워업·가드업같은대상정식관련작전문근거남음.표현장음ー3/1읽기·글꼴검수.새글리프·실제창/영상미검수.지역275/449·174남음/빈2별도.개별214후보는ASK의표시용4공백만분리한것이며일반YESNO/다른사건을전문동일판정에쓰지않음.')
p['acquisition_wording']+=' 135번 파워 업·가드 업·포스 브레스3획득을 더해 누적282개.모두손에넣었다!.포스브레스같은정식방어구이름원시행확인.'
p['next']='후기 로켓 발사대의 병사와 턱스 대치,조종실의 휴지 마테리아·로켓발사·탈출과 산소통 구조 장면을 원본 진행도에 맞춰 이어 번역.지도명 디스크별현재차이·빈참조2도 확인.모든 구간 최종 대조 뒤에만 지휘자에게 완료 보고.'
p['next_evidence']='135 77발행→필드7999/13118=60.98%,출력135·전투784튜토360유지·획득282.로켓직접275/449·174남음/빈2미결.원문341현재281독해.기존134문서·필드/전투캐시불변·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8015
notes=L('rocket-village-decision-notes-135.json');notes.update(status='77개 수동초안 재독·원문/현재·공식시그니처문맥·선택지/제어·폭검증 후 검토 문서 발행.말장난은원문직역/변경범위를명시한의역초안.',output=str(dest))
dest.write_text(text,encoding='utf8');(w/'events-batch-135-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_village_review_135']['output_sha256']=h
for n,o in [('rocket-reading-plan-135.json',plan),('rocket-village-decision-notes-135.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
assert dest.read_bytes()==(w/'events-batch-135-review.md').read_bytes()
save('events-batch-135-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':77,'unique_field_coverage':7999,'percent':a['percent'],'field_legacy_counter':8010,'per_output_display_row_sum':8015,'battle_rows_unchanged':784,'acquisition_total_after':282,'disc1_story_complete':False,'source_valid_read_region':341,'source_unread_region':3989,'current_read_region':281,'current_unread_region':4049,'region_direct_valid_drafted':275,'region_direct_valid_pending':174,'empty_original_direct_pending':2,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('135발행 필드7999/13118=60.98%,지역275/449.전투784유지/획득282.기존134문서·원본필드/전투캐시불변·완료보고미전송')
