from pathlib import Path
import json,hashlib,copy,re
w=Path('work')
def read(n):return json.loads((w/n).read_text('utf-8'))
rs=read('gongaga-battle-proposals-101.json');held=read('gongaga-battle-held-101.json');c=read('gongaga-battle-checks-101.json');p=read('event-translation-progress.json');a=read('translation-progress-audit.json')
assert len(rs)==30 and len(held)==5 and c['stats']=={'edit':13,'keep':17}
assert a['translated_unique_ids']==6613 and a['battle_reviewed_rows']==598 and len(p['outputs'])==100
assert all(r['apply']is False for r in rs+held)and all(not r['new_coverage']for r in held)
last=Path('outputs/100-곤가가-턱스와-마황로-촌장의-물음.md');before=hashlib.sha256(last.read_bytes()).hexdigest();assert before==p['gongaga_jungle_reactor_mayor_review_100']['output_sha256']
def code(t):return '`'+(t or'').replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'gongaga-battle-intro-101.md').read_text('utf-8').rstrip(),'','## 번역 초안','','| 장면·종류·슬롯 | 개체ID | 화자·AI | 진형 | 일본어 | 현재 추출 | 제안 | 판단 근거와 확인 |','|---|---|---|---|---|---|---|---|']
for r in rs:
 who='—'if r['actor']is None else f"{r['actor']} / {r['script']}"
 note=r['reason']
 if r['kind']=='enemy_message':note+=' · 적AI '+r['enemy_AI_bank_offset']+' / 장면 '+r['offset_in_scene']
 if r['checks']:note+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"{r['scene']} · {r['kind']}/{r['slot']}",str(r['entity_id']),who,','.join(map(str,r['formations'])),code(r['japanese']),code(r['korean']),code(r['text']),note])+' |')
body+=['','## 해당 범위에서 적용을 보류한 저장명','','| 장면·슬롯·기술ID | 일본어 | 현재 추출 | 참고 후보 | 보류 근거 |','|---|---|---|---|---|']
for r in held:body.append('| '+' | '.join([f"{r['scene']} · {r['slot']} · {r['entity_id']}",code(r['japanese']),code(r['korean']),code(r['candidate_text']),r['reason']])+' |')
body+=['','## 개별 정식 대조 행','','전체 문구의 동일성 여부와 이름·어휘의 참고 범위를 구별한다.','','| 번역 위치 | 판본·파일·행ID | 일본어 | 정식 한국어 | 전체 일본어 이름 동일 |','|---|---|---|---|---|']
for r in rs:
 for q in r['official_reference_rows']:
  body.append('| '+' | '.join([f"{r['scene']}/{r['kind']}/{r['slot']}",q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['japanese']),code(q['korean']),'예'if q['exact_full_Japanese_name']else'아니오 — 이름 부분·어휘/관용구 참고'])+' |')
body+=['','## 네이티브 문자 매핑 확인','','아래는 각 행에서 처음 확인하지 못한 문자다. 전체 글리프 부재나 후속 문자 전부의 정상 여부를 단정하지 않는다.','','| 위치 | 제안 | 처음 멈춘 문자 | 디스크 |','|---|---|---|---|']
for x in c['native_mapping_error_rows']:
 r=next(r for r in rs if all(r[k]==x[k]for k in ['scene','kind','slot','actor','script']));e=next(v['error']for v in x['by_disc'].values()if'error'in v);m=re.search(r'U\+([0-9A-F]+)',e);char=chr(int(m[1],16))if m else e
 body.append('| '+' | '.join([f"{r['scene']}/{r['kind']}/{r['slot']}",code(r['text']),code(char),', '.join(x['by_disc'])])+' |')
text='\n'.join(body)+'\n';name='101-곤가가-전투와-턱스의-퇴각.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'gongaga-battle-review-101.md').write_text(text,encoding='utf-8')
a['battle_reviewed_rows']=628;a['per_output'][name]=0;p['outputs'].append({'name':name,'description':'곤가가활성9진형·장면132~134·70변형행35고유위치. 원문/현재/hex/진형3디스크같음. 적8기술19메시지3=30초안(13수정17유지),직접명령/조종없음4+개발명1보류5후보보존. 실제루드티파제외/예외와침묵2·레노퇴각관용구/고말버릇·정식턱스광선/터치미/플라워프롱/헤비탱크·윌리어휘·W/핸드로드이전동일원문연결. 공식44·현재글리프매핑6행미확인·ROM/구동없음. 전투628·필드6613=50.41%유지.'})
p['unique_field_coverage']=copy.deepcopy(a)
prep=p['gongaga_battle_preparation_101'];prep.update(drafted=30,published=True,new_battle_coverage=30,held_reference_locations=5,source_AI_analyzed=True,runtime_verified=False,pending=['현재네이티브문자매핑6행·잠정전체명·실제표시/전투동작검수.원본AI분기와조종목록분석은완료.']);prep['scope']=prep['scope'].replace('터크스','턱스')
p['gongaga_battle_review_101']={'reviewed_locations':30,'read_classified_locations':35,'held':5,'kinds':c['kinds'],'stats':c['stats'],'current_source_hex_all3_same':True,'AI_evidence':'work/gongaga-battle-AI-evidence-101.json','Rude_Tifa_conditional_target_and_silence_preserved':True,'held_not_called_in_selected_AI_or_manipulate':[333,512,461,885],'held_diagnostic_but_called':356,'official_raw_rows_including_reuse':44,'native_mapping_check_rows':6,'current_vs_base_font_mapping_difference_recorded':True,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
p['outstanding_checks'].append('101 곤가가 전투30초안 중6행은 현재 네이티브 매핑 확인 필요(W·헤·윌·핸·숄·알은 각 첫 실패). 실제 전체 글리프 부재 판정과 구별하며 공식명/원래W를 바꾸지 않음. 저장명4+실제퇴장호출개발명356의 보류5 후보·원본AI근거는 별도 JSON. 사용자 실기 검수 전 표시·확률·모든전투노출을 확정하지 않음.')
p['next']='코스모 캐니언의 관련 지도를 전체 원본색인·연결로 식별하고 맵별 일본어와 현재 한글을 읽는다. 부겐하겐의 별·생명 설명, 레드/나나키의 두 말투와 세토를 원작·정식 시리즈의 실제 문구 및 맥락으로 대조하며 번역한다. 남은 후반·선택 분기·전투·UI 전체를 계속한다.'
p['next_evidence']='101전투30발행→누적628/보류5.필드6613=50.41%유지·출력101·획득234튜토360.곤가가11맵205필드완료·35전투위치분류/실제AI·조종표근거/네이티브6행확인남음.턱스공식명정정1발행+오래된입력2/부모해시검증완료·0커버리지.전체목표active.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a),('gongaga-battle-reading-plan-101.json',prep)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'gongaga-battle-review-101.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==6629
assert hashlib.sha256(last.read_bytes()).hexdigest()==before
print('PUBLISHED',name,'BATTLE',628,'FIELD',6613,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'HELD',len(held))
