from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rs=load('cosmo-battle-proposals-113.json');held=load('cosmo-battle-held-113.json');c=load('cosmo-battle-checks-113.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json')
assert len(rs)==40 and len(held)==1 and c['stats']=={'edit':20,'keep':20}and c['kinds']=={'enemy':11,'ability':29}
assert a['translated_unique_ids']==7062 and a['battle_reviewed_rows']==628 and len(p['outputs'])==112
assert all(r['apply']is False for r in rs+held)and held[0]['new_coverage']is False and held[0]['entity_id']==548
assert len(c['native_mapping_error_rows'])==8 and c['AI_93_messages']==0
prior_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert any(r['japanese']=='ギ・ナタタク'and r['text']=='기 나타타쿠'and any(q['name_confirmed_by_matching_actor']for q in r['official_reference_rows'])for r in rs)
assert {r['entity_id']for r in rs if r['japanese']=='乗り移り'}=={924,925}and all(r['text']=='빙의'for r in rs if r['japanese']=='乗り移り')
assert all(r['text']=='마구 찌르기'for r in rs if r['japanese']=='乱れ突き')
def code(t):return '`'+(t or'').replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'cosmo-battle-intro-113.md').read_text('utf-8').rstrip(),'','## 번역 초안','','| 장면·종류·슬롯 | 적/기술ID | 진형 | 일본어 | 현재 추출 | 제안 | 판단 근거와 확인 |','|---|---|---|---|---|---|---|']
for r in rs:
 note=r['reason']
 if r['checks']:note+=' · '+' '.join(r['checks'])
 if 'source_usage_evidence'in r:
  calls=r['source_usage_evidence']['AI_calls'];note+=' · 원본AI '+', '.join(q['offset_in_scene']for q in calls)
 body.append('| '+' | '.join([f"{r['scene']} · {r['kind']}/{r['slot']}",str(r['entity_id']),','.join(map(str,r['formations'])),code(r['japanese']),code(r['korean']),code(r['text']),note])+' |')
body+=['','## 해당 범위에서 보류한 저장명','','| 장면·슬롯·기술ID | 일본어 | 현재 추출 | 참고 후보 | 보류 근거 |','|---|---|---|---|---|']
for r in held:body.append('| '+' | '.join([f"{r['scene']} · {r['slot']} · {r['entity_id']}",code(r['japanese']),code(r['korean']),code(r['candidate_text']),r['reason']])+' |')
body+=['','## 개별 정식 대조 행','','명칭 전문 일치·같은 화자명 확인과 구성 어휘 참고를 구별한다.','','| 번역 위치 | 판본·파일·행ID | 일본어 | 정식 한국어 | 확인 범위 |','|---|---|---|---|---|']
for r in rs:
 for q in r['official_reference_rows']:
  evidence='전체 일본어 명칭 일치'if q['exact_full_Japanese_name']else'같은 원문 어휘·구성 어휘 참고'
  if q['name_confirmed_by_matching_actor']:evidence+=' / 일본어·한국어 화자명 직접 일치'
  body.append('| '+' | '.join([f"{r['scene']}/{r['kind']}/{r['slot']}",q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['japanese']),code(q['korean']),evidence])+' |')
body+=['','## 네이티브 문자 매핑 확인','','아래는 각 행에서 처음 멈춘 문자다. 글리프 전체의 실제 부재나 이후 모든 문자의 정상 여부를 단정하지 않는다. 문구를 다른 말로 줄이지 않고 매핑 확인 필요 상태로 남겼다.','','| 위치 | 제안 | 처음 멈춘 문자 | 디스크 |','|---|---|---|---|']
for x in c['native_mapping_error_rows']:
 r=next(r for r in rs if all(r[k]==x[k]for k in ['scene','kind','slot','entity_id']));e=next(v['error']for v in x['by_disc'].values()if'error'in v);m=re.search(r'U\+([0-9A-F]+)',e);char=chr(int(m[1],16))if m else e
 body.append('| '+' | '.join([f"{r['scene']}/{r['kind']}/{r['slot']}",code(r['text']),code(char),', '.join(x['by_disc'])])+' |')
body+=['','40개 중32개는 세 디스크의 현재 네이티브 매핑으로32바이트 슬롯 이내 인코딩 길이를 확인했다.8개는 위 첫 문자에서 멈춰 후속 문자·전체 길이 확인이 남는다. 실제 전투 화면과 동작은 검수하지 않았다.','','## 범위와 누적','','코스모 필드449개 초안에 이어 전투40개 초안을 추가했다. 전투 누적668개, 필드 고유ID7062/13118개(53.83%)다. 필드 비율은 이번 전투 작업으로 오르지 않는다. 직접 호출 없는 필드 저장20개, 전투 저장548, 잠정 명칭·문자 매핑·실기 확인은 별도로 남으며 코스모 월드 주변의 일반 조우 전체 완료를 뜻하지 않는다. 다음은 실제 니블헤임 재방문을 비롯한 후속 필드를 이어 읽는다.']
text='\n'.join(body)+'\n';name='113-코스모-동굴의-적과-전투-기술.md';dest=Path('outputs')/name;assert not dest.exists()
assert text.count('| 135 · ')+text.count('| 136 · ')+text.count('| 137 · ')+text.count('| 138 · ')==41
prep={'scope':'코스모26맵 원본 활성조우·직접전투 진형15개,장면135~138','formations':load('cosmo-battle-evidence-113.json')['selected_formations'],'scenes':[135,136,137,138],'exported_variant_rows':82,'human_read_original_current_locations':41,'drafted':40,'held':1,'published':True,'new_battle_coverage':40,'all_selected_source_current_hex_formations_all3_equal':True,'original_all_selected_full_scene_bytes_all3_equal':True,'all_AI92_arguments_and_manipulate_lists_read':True,'AI_93_message_count':0,'runtime_verified':False,'pending':['548 저장명은 직접 호출 미확인으로 보류.全게임 미사용 단정 안 함.'.replace('全게임','전체 게임'),'현재네이티브매핑8위치·잠정전체명·실제표시/전투동작검수.'],'source_export':'work/cosmo-battle-113/scene-lines.jsonl','evidence':'work/cosmo-battle-evidence-113.json','AI_evidence':'work/cosmo-battle-AI-evidence-113.json','no_build_or_execution':True}
a['battle_reviewed_rows']=668;a['per_output'][name]=0
p['outputs'].append({'name':name,'description':'코스모26맵활성15진형·장면135~138·82변형/41고유위치.원본/현재/hex/진형3디스크동일.적11기술29=40초안(20수정20유지),548직접사용미확인1보류.전체92즉시값·조종/버서크표확인/AI표시문구0·924/925빙의·813돌아가기·334사라지기이전동일원문hex/KO.공식9행·기나타타쿠화자확인·니드호그XIV일한공식채택/별개개체·스팅어/윕구성어휘/스텝·꿰뚫기·마구찌르기수정.현재매핑8행첫문자확인남음·32행슬롯길이확인.전투668·필드7062=53.83%유지.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_battle_preparation_113']=prep
p['cosmo_battle_review_113']={'reviewed_locations':40,'read_classified_locations':41,'held':1,'kinds':c['kinds'],'stats':c['stats'],'current_source_hex_all3_same':True,'AI_evidence':prep['AI_evidence'],'held_not_called_in_selected_AI_or_manipulate':[548],'official_raw_rows':9,'related_title_name_evidence':'work/cosmo-battle-related-title-name-113.json','native_mapping_check_rows':8,'same334_JP_hex_KO_as_lower_junon':True,'all_previous_outputs_unchanged_relative_to_publication':112,'no_build_or_execution':True}
p['outstanding_checks'].append('113 코스모 전투40초안 중8위치 스텝의텝·홀트윕의윕·꿰뚫기의꿰는 현재네이티브매핑첫실패.뒤문자/전체길이·실제글리프부재와구별하며번역축약안함.직접사용확인안된548빙의후보1보류.스텔시스텝/홀트윕등전체공식명직접확인남음.소울파이어복귀813·보스사망334는실제AI호출이나표시여부미확인.니드호그다른정식작동명표기채택은동일개체설정아님.')
p['next']='실제 니블헤임 재방문의 광장·숙소·클라우드와 티파의 집·신라 저택·금고/빈센트/세피로스·산길/마황로를 원본 지도 연결과 시점으로 식별해 세 디스크 본문·현재 한글을 읽는다. 앞서 번역한5년 전 회상과 재방문을 구별하고 해당 전투·선택 분기, 로켓마을 등 디스크1 후반·전체후반·UI를 계속한다.'
p['next_evidence']='113전투40발행→전투668/저장548보류1.필드7062/13118=53.83%유지·출력113·튜토360획득251.코스모26맵직접449/저장469독해와동굴15진형/41전투위치분류.문자매핑8위치확인남음.디스크1전체미완료·전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'cosmo-battle-review-113.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['cosmo_battle_review_113']['output_sha256']=h
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a),('cosmo-battle-reading-plan-113.json',prep)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'cosmo-battle-review-113.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==7078
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in prior_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_hashes_unchanged':prior_hashes,'battle_new_rows':40,'battle_total':668,'field_unique_unchanged':7062,'field_percent_unchanged':53.83,'field_per_output_sum_unchanged':7078,'native_mapping_first_error_locations':8,'native_encoding_length_checked_locations':32,'held':1,'source_cache_sha256':{n:sha256((w/n).read_bytes()).hexdigest()for n in ['cosmo-battle-evidence-113.json','cosmo-battle-AI-evidence-113.json','cosmo-battle-113/scene-lines.jsonl']},'runtime_checked':False,'no_build_or_execution':True}
(w/'cosmo-battle-publication-checks-113.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('발행',name,'전투누적',668,'필드',7062,'기존112산출물불변','보류1/문자매핑8')
