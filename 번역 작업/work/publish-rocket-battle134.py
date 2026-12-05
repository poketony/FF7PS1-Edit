from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');before=copy.deepcopy(a);rs=L('rocket-battle-proposals-134.json');held=L('rocket-battle-held-134.json');c=L('rocket-battle-checks-134.json');prev=L('events-batch-133-publication-checks.json')
assert len(p['outputs'])==133 and p['unique_field_coverage']==a and a['translated_unique_ids']==7922 and a['battle_reviewed_rows']==755 and sum(a['per_output'].values())==7938
assert len(rs)==29 and len(held)==2 and c['stats']=={'enemy':6,'keep':17,'edit':12,'ability':16,'enemy_message':7}and len(c['native_mapping_error_rows'])==3 and not c['fixed_name_overflow_rows']
assert c['current_selected_text_all3_equal']and not c['current_variant_locations']and len(c['mode24_wait_calls_not_attack0'])==4 and len(c['same_original_entity_ID_JPhex_prior_checks'])==25
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
newcaches={n:sha256((w/n).read_bytes()).hexdigest()for n in ['rocket-battle-evidence-134.json','rocket-battle-AI-evidence-134.json','rocket-battle-134/scene-lines.jsonl','rocket-battle-134/summary.json']}
def code(t):return '`'+(t or'').replace('\n','↵').replace('|',r'\|')+'`'
def loc(r):
 t=f"{r['scene']} · {r['kind']}/{r['slot']}"
 if r['actor']is not None:t+=f" · actor{r['actor']}/AI{r['script']}"
 return t
body=[(w/'rocket-battle-intro-134.md').read_text(encoding='utf8').rstrip(),'','## 번역 초안29개','','현재 열은 디스크1 스냅샷이며 선택31개 현재 본문·바이트는 세 디스크가 같다.','','| 장면·종류·슬롯/AI | 적·기술ID | 진형 | 일본어 | 현재 추출 | 번역안 | 판단과 확인 |','|---|---|---|---|---|---|---|']
for r in rs:
 note=r['reason']+' · '+' '.join(r['checks'])
 if r.get('source_message_evidence'):note+=' · 원본93 위치 '+r['source_message_evidence']['offset_in_scene']
 if r.get('source_usage_evidence'):
  u=r['source_usage_evidence'];note+=' · 원본92 '+', '.join(x['offset_in_scene']+(' 지역변수0 선택'if x.get('dynamic_local0')else'')for x in u['AI_calls'])
  if u['selected_manipulate_berserk_entries']:note+=' / 조종·버서크 목록 포함'
 body.append('| '+' | '.join([loc(r),str(r['entity_id']),','.join(map(str,r['formations'])),code(r['japanese']),code(r['korean']),code(r['text']),note])+' |')
body+=['','## 보류2개','','보류 문구는 일반 플레이어 대사로 확정하지 않았고 신규29개에 더하지 않았다.','','| 장면·슬롯·기술ID | 일본어 | 현재 추출 | 참고 후보 | 근거 |','|---|---|---|---|---|']
for r in held:body.append('| '+' | '.join([loc(r)+' · '+str(r['entity_id']),code(r['japanese']),code(r['korean']),code(r['candidate_text']),r['reason']])+' |')
body+=['','## 공식 원시 명칭 후보26행','','다른 인물·적의 같은 단어와, 같은 마법·인물·루드의 기술명을 구분해 채택했다. 전체 대사나 사건의 일치 증거로 정규화 후보를 쓰지 않았다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-battle-exact-term-candidates-134.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 자동 문자 매핑 미결3개','','실패한 첫 글자이며 실제 글리프 부재를 확정한 것이 아니다. 뒤쪽 전부와 전체 길이가 통과했다고 계산하지 않았다.','','| 위치 | 번역안 | 첫 미연결 글자 |','|---|---|---|']
key=lambda r:tuple(r.get(k)for k in ['scene','kind','slot','actor','script'])
for x in c['native_mapping_error_rows']:
 r=next(r for r in rs if key(r)==key(x));err=x['by_disc']['1']['error'];ch=chr(int(re.search(r'U\+([A-F0-9]+)',err)[1],16));body.append('| '+' | '.join([loc(r),code(r['text']),code(ch)])+' |')
body+=['','## 누적과 다음 작업','','전투 초안29개를 더해 누적784개다. 필드 고유ID7922/13118개(60.39%), 튜토리얼360개, 획득279개는 이번 전투 작업으로 늘지 않는다. 필드 비율은 추출된 원본 참조 고유ID 기준이며 미추출85개 필드·전투·UI 전체의 완료율이 아니다. 디스크1 전체와 전 구간 번역은 아직 끝나지 않았다. 로켓 마을의 상점·여관, 후기 재발사와 산소통 장면 및 남은 지역을 이어 번역하고, 모든 구간의 최종 대조 뒤에만 지정한 지휘자 채팅에 완료 보고한다.']
name='134-로켓-마을의-경비와-팔머-전투문구.md';dest=Path('outputs')/name;assert not dest.exists();text='\n'.join(body)+'\n'
a['battle_reviewed_rows']=784;a['per_output'][name]=0
for k in before:
 if k not in ['battle_reviewed_rows','per_output']:assert before[k]==a[k],k
p['outputs'].append({'name':name,'description':'로켓21맵원본직접600/816–819·장면150/204의31위치(62전체아카이브변형행)원문현재독해.신규29(적/객체명6·기술16·AI7;수정12유지17),저장かばう/개발label2보류.선택JP/현재본문/hex/진형3동일·전체원본장면동일.팔머웃음4효/3번별도·으헉·마황총3위치와속성호출·루드침묵/신음원형.정식26행·같은루드地走り지면충격파·마법명통일·연막탄·해리어빔/상급전투원/핸드클로/물의파동잠정.上級AIlocal0 737/736/277동적호출확인·24/0대기4개.현재5변경슬롯중DD/DF직접다시읽고미변경5자상속.29중26길이검증/헉숄알3매핑미결·계산고정명32이내·문구축약없음.기존같은ID/JPhex표기25대조.전투784·필드7922=60.39%유지.'})
p['rocket_battle_review_134']={'new':29,'held':2,'new_kinds':{k:c['stats'][k]for k in ['enemy','ability','enemy_message']},'stats':{k:c['stats'][k]for k in ['edit','keep']},'field_unique_unchanged':7922,'battle_total_after':784,'selected_current_source_hex_all3_same':True,'official_reference_rows':26,'native_encoding_length_checked_locations':26,'native_mapping_first_failure_locations':3,'output':str(dest),'source_export':'work/rocket-battle-134/scene-lines.jsonl','field_call_evidence':'work/rocket-battle-evidence-134.json','AI_evidence':'work/rocket-battle-AI-evidence-134.json','checks':'work/rocket-battle-checks-134.json','runtime_checked':False,'no_build_or_execution':True}
p['outstanding_checks'].append('134 로켓전투29초안/2보류.かばう885저장목록직접사용미확인·debug356은AI호출있으나일반명표시미확인.오토자이로/트럭2이름은원본진형600객체이며실제표적명노출미확정.해리어빔/상급전투원/핸드클로/물의파동/마황총등동일대상관련작정식전문근거남음.으헉의헉/숄더어택의숄/공식케알라의알3곳자동매핑첫실패·문구축약없음.26곳길이계산/고정명19개32바이트내·AI메시지7개256버퍼내·전체뱅크/창/실제노출별도.현재본문사용DD/DF는129이미지를다시직접확인/원문현재선택31모두3디스크같음.')
p['next']='로켓 마을의 상점·여관·민가를 원문/현재와 공식 어휘에 대조해 번역.후기 재발사·휴지 마테리아·산소통 구조 장면과 지도명 현재차이,빈참조2개도 이어 처리.모든 구간 최종 대조 후에만 지휘자에게 완료 보고.'
p['next_evidence']='134 전투29발행→누적784,2보류.출력134·고유필드7922/13118=60.39%·튜토360획득279유지.로켓직접필드198/449초안·251남음/빈2별도.기존133문서와원본캐시불변·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==7938
dest.write_text(text,encoding='utf8');(w/'rocket-battle-review-134.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_battle_review_134']['output_sha256']=h
for n,o in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in newcaches.items())
save('rocket-battle-publication-checks-134.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'battle_source_cache_hashes_unchanged':newcaches,'battle_new_rows':29,'battle_total':784,'field_unique_unchanged':7922,'field_percent_unchanged':60.39,'field_per_output_sum_unchanged':7938,'held':2,'native_mapping_first_failure_locations':3,'native_encoding_length_checked_locations':26,'same_original_ID_JPhex_prior_comparisons':25,'completion_report_request_preserved':request,'disc1_story_complete':False,'runtime_checked':False,'no_build_or_execution':True})
print('134발행 전투29신규/2보류→784.필드7922=60.39%유지.기존133문서불변·완료보고미전송')
