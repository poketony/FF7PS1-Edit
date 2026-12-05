from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
import json,copy,re
w=Path('work');load=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'));dump=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
rs=load('nibel-battle-proposals-129.json');held=load('nibel-battle-held-129.json');c=load('nibel-battle-checks-129.json');sources=load('nibel-battle-reading-sources-129.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');before=copy.deepcopy(a)
assert len(p['outputs'])==128 and a['translated_unique_ids']==7724 and a['battle_reviewed_rows']==668 and sum(a['per_output'].values())==7740
assert len(rs)==110 and len(held)==7 and c['new_battle_rows']==87 and c['reprised_rows']==23 and c['stats_new']=={'edit':46,'keep':41}
assert len(c['native_mapping_error_rows'])==14 and not c['fixed_name_overflow_rows']and len(c['mode24_wait_calls_not_attack0'])==2
assert all(r['apply']is False for r in rs+held)
report_request=copy.deepcopy(p['completion_report_request']);assert report_request['sent']is False
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
def code(s):return '`'+(s or'').replace('\n','↵').replace('|',r'\|')+'`'
def loc(r):
 t=f"{r['scene']} · {r['kind']}/{r['slot']}"
 if r['actor']is not None:t+=f" · actor {r['actor']}/AI {r['script']}"
 return t
body=[(w/'nibel-battle-intro-129.md').read_text(encoding='utf8').rstrip(),'','## 新規 번역 초안'.replace('新規','신규'),'','| 장면·종류·슬롯/AI | 적·기술ID | 진형 | 일본어 | 현재 추출 | 제안 | 판단·남은 확인 |','|---|---|---|---|---|---|---|']
def addrow(r):
 note=r['reason']
 if r['checks']:note+=' · '+' '.join(r['checks'])
 if r.get('source_message_evidence'):note+=' · 원본93 위치 '+r['source_message_evidence']['offset_in_scene']
 if r.get('source_usage_evidence'):
  u=r['source_usage_evidence'];note+=' · 원본92 '+', '.join(x['offset_in_scene']for x in u['AI_calls'])
  if u['selected_manipulate_berserk_entries']:note+=' / 조종·버서크 목록 포함'
 body.append('| '+' | '.join([loc(r),str(r['entity_id']),','.join(map(str,r['formations'])),code(r['japanese']),code(r['korean']),code(r['text']),note])+' |')
for r in rs:
 if r['new_coverage']:addrow(r)
body+=['','## 앞선33과 같은 위치의 재대조23개','','아래 항목은 앞선 초안과 같은 일본어·원시 바이트·한국어를 확인했다. 진형 목록은 이번에 선택한 범위로 표시한다. 신규 전투 계수에는 더하지 않는다. 초코보 관련4개는 조건부 공용AI 저장 문구 후보 상태를 유지한다.','','| 장면·종류·슬롯/AI | 적·기술ID | 진형 | 일본어 | 현재 추출 | 제안 | 판단·남은 확인 |','|---|---|---|---|---|---|---|']
for r in rs:
 if not r['new_coverage']:addrow(r)
body+=['','## 직접 사용을 확인하지 못한 저장명7개','','이번 선택 원본 스크립트의 모든92호출·조종/버서크 표에서 찾지 못한 위치다. 전체 게임에서 절대 쓰지 않는다고 단정하지 않으며 새 초안 계수에서 제외한다.','','| 장면·슬롯·기술ID | 일본어 | 현재 추출 | 참고 후보 | 보류 근거 |','|---|---|---|---|---|']
for r in held:body.append('| '+' | '.join([loc(r)+' · '+str(r['entity_id']),code(r['japanese']),code(r['korean']),code(r['candidate_text']),r['reason']])+' |')
body+=['','## 정식 대조31행','','판본·파일·행ID를 그대로 남긴다. 전문 일치가 다른 대상의 같은 단어인 경우 같은 사건·효과를 뜻하지 않는다. 원작 대사 전문을 정규화해 일치 판정한 행은 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 | 대응 위치와 근거 범위 |','|---|---|---|---|']
for q in load('nibel-battle-official-references-129.json'):
 mapped=[r for r in rs+held if r['japanese']in q['matched_terms']];places=', '.join(loc(r)for r in mapped)
 species=q['edition']=='Rebirth';scope='같은 종명 직접 설명. 대사 전체 일치 아님.'if species else'같은 마법명/어휘 전문. 다른 대상의 기술·부위·상태는 어휘 참고만.'
 body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text']),places+' · '+scope])+' |')
body+=['','## 자동 문자 매핑에서 처음 멈춘14개 위치','','이 문자는 자동 인코더가 바로 연결하지 못한 첫 문자다. 실제 글리프 부재를 뜻하지 않는다. 뒤의 모든 문자·전체 길이를 통과한 것으로 계산하지 않으며, 문구를 짧게 바꾸지 않았다.','','| 위치 | 제안 | 첫 미연결 문자 | 디스크 |','|---|---|---|---|']
key=lambda r:tuple(r.get(k)for k in ['scene','kind','slot','actor','script'])
for x in c['native_mapping_error_rows']:
 r=next(r for r in rs if key(r)==key(x));err=x['by_disc']['1']['error'];m=re.search(r'U\+([A-F0-9]+)',err);ch=chr(int(m[1],16))if m else err
 body.append('| '+' | '.join([loc(r),code(r['text']),code(ch),'1·2·3'])+' |')
body+=['','## 범위와 누적','','새 전투 초안87개를 더해 전투 누적755개다. 필드 고유ID7724/13118개(58.88%), 튜토리얼360개, 획득 문구276개는 이번 전투 검토로 늘지 않는다.13118개는 추출된 원본 스크립트 참조의 세 디스크 합집합이며 전체 ROM의 모든 미추출 필드를 포함한 총량은 아니다. 현재 디스크1 전체와 전체 게임 번역은 아직 끝나지 않았다. 이후 로켓마을을 비롯한 남은 구간을 계속 읽고, 모든 구간의 번역·최종 대조가 끝난 뒤에만 지휘자 채팅에 완료를 보고한다.']
text='\n'.join(body)+'\n';name='129-니블산과-신라저택의-적과-전투문구.md';dest=Path('outputs')/name;assert not dest.exists()
assert len([r for r in rs if r['new_coverage']])==87
prep={'scope':'니블60맵 활성 조우표·즉시 전투 호출의40진형,장면139~149','formations':load('nibel-battle-evidence-129.json')['selected_formations'],'scenes':list(range(139,150)),'raw_variant_rows':234,'human_read_original_current_locations':117,'new_drafted':87,'reprised':23,'reprised_conditional_shared_AI_messages':4,'held_unused_stored_names':7,'published':True,'new_battle_coverage':87,'source_current_hex_forms_all3_equal':True,'entire_selected_original_scenes_all3_equal':True,'source_export':'work/nibel-battle-129/scene-lines.jsonl','field_and_formation_evidence':'work/nibel-battle-evidence-129.json','AI_evidence':'work/nibel-battle-AI-evidence-129.json','official_references':'work/nibel-battle-official-references-129.json','runtime_checked':False,'apply':False,'no_build_or_execution':True,'pending':['7개 저장 기술명 직접 사용 미확인.4개 기발행 초코보 메시지의 실제 니블 진형 표시 미확인.','정식 전문 직접 확인이 남은 잠정 명칭·자동 문자 매핑14개 위치·메시지 재배치 용량과 창 폭·실제 표시/행동 검수.']}
a['battle_reviewed_rows']=755;a['per_output'][name]=0
p['outputs'].append({'name':name,'description':'니블60맵40진형·장면139~149의117위치 대조.새87(적22/기술59/메시지6;수정46/유지41),33의23개 JP·hex·KO 같은 재게시0계수,기발행초코보4개조건부유지.저장기술7보류.세디스크선택본문/현재/hex/진형동일·전체원본장면동일·93메시지10오프셋확인·24모드2개는대기.공식31행/두CSV전체읽기·즈/큐빌듀누스직접종명·저지/스크리머교정·내부동작명구별.현재WINDOW변경5슬롯중선택문자사용DF괄호직접확인;미변경5문자상속대조.110제안중96길이확인/14자동매핑미결·고정명90개32바이트내.전투755·필드7724=58.88%유지.'})
p['nibel_battle_preparation_129']=prep;p['nibel_battle_review_129']={'new':87,'reprised':23,'held':7,'new_kinds':c['new_kinds'],'stats':c['stats_new'],'official_raw_rows':31,'native_mapping_first_failure_locations':14,'current_WINDOW_delta_reading_evidence':'work/nibel-battle-checks-129.json','no_build_or_execution':True}
p['outstanding_checks'].append('129 니블전투87신규/23재게시/저장기술7보류.즈·인/양등잠정전문과내부동작표시/조건부초코보4개구동확인남음.제안110중14위치자동매핑첫실패는실제글리프부재와구별;공식즈및원문부호/문구를축약하지않음.현WINDOW변경5슬롯중현재본문사용DF는기반/릴리스여는괄호직접확인.고정명90길이확인/10미결·가변메시지6길이확인/4미결,전체AI뱅크재배치와창폭은별도.')
p['next']='니블 지역 전투까지 대조한 뒤, 로켓마을의 시드·셰라·파머·타이니 브롱코 사건과 후반 재방문을 원본 맵/진행도별로 구분해 이어 읽는다.남은 모든 구간의 번역·최종 대조가 끝날 때까지 계속하고,전체 완료 뒤에만 지휘자 채팅에 보고한다.'
p['next_evidence']='129 전투 신규87→누적755,기발행23중복제외·저장명7보류.출력129·고유필드7724/13118=58.88%유지·튜토360획득276.니블 직접필드919개 초안은 완료했으나 미참조문자열/모든주변월드조우/전체미추출필드완료의미아님.다음 로켓마을.전체목표active·완료보고pending.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==report_request
for k in before:
 if k not in ['battle_reviewed_rows','per_output']:assert before[k]==a[k],k
assert sum(a['per_output'].values())==7740
# Publish only workspace review artifacts and progress records.
dest.write_text(text,encoding='utf8');(w/'nibel-battle-review-129.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_battle_review_129']['output_sha256']=h
for n,o in [('event-translation-progress.json',p),('translation-progress-audit.json',a),('nibel-battle-reading-plan-129.json',prep)]:dump(n,o)
assert dest.read_bytes()==(w/'nibel-battle-review-129.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in older.items())
report={'new_output':name,'output_sha256':h,'older_output_hashes_unchanged':older,'battle_new_rows':87,'battle_total':755,'field_unique_unchanged':7724,'field_percent_unchanged':58.88,'field_per_output_sum_unchanged':7740,'all23_prior33_translation_words_and_source_hex_unchanged':True,'held_stored_names':7,'native_mapping_first_error_locations':14,'native_encoding_length_checked_locations':96,'source_cache_sha256':{n:sha256((w/n).read_bytes()).hexdigest()for n in ['nibel-battle-evidence-129.json','nibel-battle-AI-evidence-129.json','nibel-battle-129/scene-lines.jsonl','nibel-battle-reading-sources-129.json']},'completion_report_request_preserved_unsent':True,'runtime_checked':False,'no_build_or_execution':True}
dump('nibel-battle-publication-checks-129.json',report)
print('발행',name,'신규87/재게시23/보류7','전투755','필드7724=58.88%유지','기존128파일불변/완료보고미전송')
