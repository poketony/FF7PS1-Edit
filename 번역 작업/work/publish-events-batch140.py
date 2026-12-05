from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-140-proposals.json');c=L('events-batch-140-checks.json');plan=L('wutai-reading-plan-140.json');prev=L('events-batch-139-publication-checks.json')
assert len(p['outputs'])==139 and p['unique_field_coverage']==a and a['translated_unique_ids']==8173 and a['per_output_display_row_sum']==8189 and a['published_field_row_counter']==8184 and a['battle_reviewed_rows']==784
assert len(rows)==68 and c['stats']=={'edit':64,'keep':4,'ask_calls':15} and len(c['width_warnings'])==12 and sum(x[2]>x[3]for x in c['width_warnings'])==3
assert c['current_selected_text_all3_equal'] and not c['current_same_decoded_hex_variants']and len(a['reviewed_nontext_reference_locations'])==2
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
for d in [1,2,3]:
 for n in [f'events-extraction-wutai-disc{d}.json',f'wutai-topology-disc{d}-140.json',f'wutai-event-scripts-disc{d}-140.json']:caches[n]=sha256((w/n).read_bytes()).hexdigest()
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch140_ids'].items()for i in ids}and len(keys)==68 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
comparison=L('yuffie-cross-edition-comparison-140.json');assert comparison['raw_exact_record_count']==0 and comparison['manual_same_words_adoptions']==1 and comparison['same_event_whole_raw_exact_transplants']==0

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-140-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조68개','','현재 열은 같은ID의 디스크1 스냅샷이다. 세 디스크의 읽힌 본문과hex는 같다. 다만51–53·58–60은 별도MES 도입이 먼저 나오므로 아래 연결 표와 함께 읽는다. JSON에는 그 도입 본문·바이트·참조도 따로 보존했다. ␠는 줄 첫 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 같은ID 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 현재의 분리된 앞부분','','다음 두 문구는 현재에서 별도로 먼저 표시되는 내용이다. 원본에 새 대사를 추가한 것으로 집계하지 않는다. 세 디스크에서 본문은 같고 세부 바이트는 JSON에 있다.','','| 원본 전체ID | 현재 선행 슬롯·호출 | 현재 선행 본문 | 뒤의 현재 선택지 |','|---|---|---|---|']
for ids in [[51,52,53],[58,59,60]]:
 r=next(r for r in rows if r['string_id']==ids[0]);q=r['current_linked_prefix_by_disc']['1'];loc=', '.join(x['opcode']+' '+x['script_offset']for x in q['references'])
 body.append('| '+' | '.join([str(ids),str(q['string_id'])+' · '+loc,code(q['text']),str(ids)])+' |')
body+=['','## 공식 대조14행','','57의 실제 발화 어휘 대응은 사람이 원문과 사건을 확인해 정식 한국어를 채택했다. 나머지 행은 명칭·말투·반복 어구의 근거이며 전체 대사 원시 일치라고 세지 않았다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('yuffie-official-references-140.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인12곳','','기존 최소 창을 넘는 추정은5·36·62의3곳이다.42도 창 경계에 가깝다. 정식 문구를 채택한57은 경고 대상이 아니다. 조사·문구·줄을 줄이지 않고 실제 글꼴·창에서 확인한다.51–53·58–60의 현재 폭은 별도 도입 문구까지 포함한 최대값으로 비교했다. 게임 인코딩·실기 검수는 하지 않았다.','','| 위치 | 제안px | 최소 기존 창px | 현재 연결 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 읽은 범위와 남은 구간','','우타이 관련25맵에는 원본 저장문구2761개, 직접 참조729개가 있다. 이번에68개를 초안으로 작성했고661개가 남았다. 원문은 문맥을 위한 후기 자료까지179개를 읽었으며2582개는 아직 전문을 읽지 않았다. 현재는 YOUGAN2의70개 슬롯을 세 디스크에서 읽었는데, 이 가운데69번은 원본에 없는 추가 슬롯이다. 원본을 읽은 개수와 현재의 추가 슬롯 수를 혼동하지 않는다.','','누적 필드 고유ID는8241/13118개(62.82%)다. 전투784개·튜토리얼360개·획득283개는 유지했다. 이 필드 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이며 미추출85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 가입 직전의 수수께끼 닌자 전투는 별도로 원본 진형·기술을 대조해야 한다. 다음은 황무지의 유피와 마테리아 절도 장면을 이어 읽는다. 모든 구간 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고한다.']
name='140-유피와-초원의-가입-실랑이.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==68
for m,ids in plan['selected_batch140_ids'].items():plan['maps'][m]['published_new_ids140']=ids
plan.update(published_batch140=True,published_output_140=name,published_nonempty_direct=68,pending_nonempty_direct=661)
a.update(translated_unique_ids=8241,percent=round(8241/13118*100,2),published_field_row_counter=8252,per_output_display_row_sum=8257);a['per_output'][name]=68;a['legacy_row_counter_note']='출력별 표시행 합계8257. 기존 누적8252는35번에서08번 재수록5행을 제외하며 고유ID8241와 구별한다.'
p['outputs'].append({'name':name,'description':'YOUGAN2가입68(수정64유지4),ASK15획득0.부정세이브안내보존·지도자0/2/8Cloud/Tifa/Cid원본if확인·공통소녀대사4세트동일Korean/선택지말투구별·이름삽입전유피이름추가없음.리메이크/리버스155맥락행재독·공식14행.57같은발화어휘/구두점표시만차이사람판정→정식아그러셔됐어마음대로해/한국어내부부호명시예외.37붙어보자고/뾰족머리·겁먹었구나/마음대로해어휘연결·실제표기차이기록.현재68본문hex3동일·현재14MES+51~53ASK/69MES+58~60ASK분할구조확인/누락초기판단정정·원본전문/제어보존/도입중복반영주의.가니마타안짱아닌오다리/Cid·신체별명의역근거.폭12중3초과추정/축약없음.지역68/729·원문179/2761읽음현재70슬롯.필드8241=62.82%전투784획득283유지.'})
p['wutai_preparation_140'].update(published=True,output=str(dest),new_drafted=68,published_region_valid_direct=68,pending_region_valid_direct=661)
p['yuffie_recruitment_review_140']={**c,'output':str(dest),'field_unique_after':8241,'field_percent_after':a['percent'],'acquisition_total_unchanged':283,'decision_notes':'work/yuffie-recruitment-decision-notes-140.json','cross_edition_comparison':'work/yuffie-cross-edition-comparison-140.json'}
p['outstanding_checks'].append('140가입68초안:폭12中5/36/62초과추정·42근접/조사축약없음.57동일발화어휘의정식K내부부호를그대로채택/原文LF保守/명시부호예외.33왕가슴은원문オッパイ女별명의의역/大きい별도어휘없음기록·34오다리사전근거/시드분기.현재분리14/69도입은실제로남아있음/누락초기판단정정·원본51~53/58~60전문과현재연결표보존/적용시도입중복주의.새글리프·실기미검수.닌자전투원본진형/기술별도.지역68/729·661미초안·원문179읽음2582미독해·현재70중69추가슬롯.')
p['next']='황무지YOUGAN/YOUGAN3의유피재촉과마테리아절도를원문/현재/분기별로이어번역.같은대사는같은한국어로쓰되지도둘의실제어휘·공백·줄차이를확인.이어우타이의추격/턱스와코르네오/고향회상과오강탑.전체완료후에만지휘자보고.'
p['next_evidence']='140 68발행→필드8241/13118=62.82%,출력140·전투784튜토360획득283유지.우타이관련25맵直接68/729·661남음·원문179/2761독해/2582미독해·현재초원70슬롯읽음.기존139문서와22원본캐시불변·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8257
notes=L('yuffie-recruitment-decision-notes-140.json');notes.update(status='68개수동초안검증·발행.선택15/지도자·공통발화동일/57정식K채택·부호명시예외/현재분리도입실존확인·폭12중3초과추정/실기미검수.',output=str(dest),pending=['실제글꼴·창폭5/36/62등사용자구동검수','현재분리도입14/69에적용할경우앞부분중복반영방지','닉네임의한국어낭독후최종문체대조','수수께끼닌자전투원본진형/기술대조'])
dest.write_text(text,encoding='utf8');(w/'events-batch-140-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['yuffie_recruitment_review_140']['output_sha256']=h
for n,o in [('wutai-reading-plan-140.json',plan),('yuffie-recruitment-decision-notes-140.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-140-review.md').read_bytes()
save('events-batch-140-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':68,'unique_field_coverage':8241,'percent':a['percent'],'field_legacy_counter':8252,'per_output_display_row_sum':8257,'battle_rows_unchanged':784,'acquisition_total_unchanged':283,'disc1_story_complete':False,'source_valid_read_region':179,'source_unread_region':2582,'current_cache_read_region':70,'current_only_slot69_included_in_current_read_count':True,'region_direct_valid_drafted':68,'region_direct_valid_pending':661,'region_maps':25,'original_stored_slots':2761,'cache_rows':2762,'current_split_intro_not_missing_verified_all3':True,'manual_same_spoken_words_official_adoption':1,'official_Korean_internal_punctuation_exception':[57],'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('140발행:필드8241/13118=62.82%,우타이68/729·661남음.전투784획득283유지.기존139문서/22원본캐시불변·보고미전송')
