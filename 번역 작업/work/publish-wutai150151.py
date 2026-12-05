from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def code(t):return '`'+(t or'').replace('\n','↵').replace('|',r'\|')+'`'
for batch in[150,151]:
 p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L(f'events-batch-{batch-1}-publication-checks.json');assert len(p['outputs'])==batch-1 and p['unique_field_coverage']==a and a['translated_unique_ids']==8902
 assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
 older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
 request=copy.deepcopy(p['completion_report_request']);assert request==L('completion-report-request.json')and not request['sent']
 if batch==150:
  rows=copy.deepcopy(L('parallel-150-wutai-battle-suggestions.json'));held=L('parallel-150-wutai-battle-held.json');c=L('parallel-150-wutai-battle-checks.json')
  assert len(rows)==33 and len(held)==6 and c['stats']=={'enemy':7,'keep':18,'ability':26,'edit':15}and c['AI_93_message_count_in_selected_formation_and_actor_scripts_only']==0 and c['ordinary_ability_names_AI_called']==26
  assert c['all3_source_scene_bytes_equal']and c['all3_selected_current_text_and_hex_equal']and not c['fixed_slot_overflows']and len(c['native_mapping_error_rows'])==2
  key=lambda r:tuple(r.get(k)for k in['scene','kind','slot','actor','script'])
  used=set()
  for f in w.glob('*proposals*.json'):
   x=json.loads(f.read_text(encoding='utf-8-sig'))
   if isinstance(x,list):used|={key(r)for r in x if isinstance(r,dict)and'scene'in r}
  assert not{key(r)for r in rows}&used and len({key(r)for r in rows+held})==39
  for r in rows:
   assert r['japanese']and r['japanese_hex']and r['text']and r['same_source_hex_formations_all3']and not r['apply']
   assert len(set(r['current_by_disc'].values()))==1 and len(set(r['current_hex_by_disc'].values()))==1
   r['root_reviewed']=True
   if r['entity_id']in[177,178,179,180,181,556,43,9,86]:r['review_status']='draft-provisional-official-full-name-unconfirmed'
  for n in['parallel-150-wutai-battle-source-evidence.json','parallel-150-wutai-battle-AI-evidence.json','parallel-150-wutai-battle-extraction/scene-lines.jsonl','parallel-150-wutai-battle-extraction/summary.json']:
   assert(w/n).exists();caches[n]=sha256((w/n).read_bytes()).hexdigest()
  name='150-우타이의-라프스와-오강성-전투문구.md';text=(w/'parallel-150-wutai-battle-review.md').read_text(encoding='utf-8-sig').rstrip()
  text+='\n\n## 본체 대조와 행별 번역 근거\n\n원문·현재·제안33개와 원시참조를 본체가 다시 읽어 검토했다. 아래는 초안의 판단 근거다. 고도의 내부 전환6개는 해제하지 않았고, 실제 게임에서 이름이 보이는지는 미확인이다.\n\n| 장면/종류/슬롯 | 원문 위치 | 제안 | 근거·확인 |\n|---|---|---|---|\n'
  for r in rows:
   u=r['source_usage_evidence'];calls=', '.join(z['offset_in_scene']for z in u['AI_calls']);loc=r.get('source_name_offset_in_scene','')
   text+='| '+' | '.join([f"{r['scene']}/{r['kind']}/{r['slot']} · ID{r['entity_id']}",f'장면내 이름 {loc} · AI {calls}',code(r['text']),r['reason']+' · '+' · '.join(r['checks'])])+' |\n'
  refs=L('parallel-150-wutai-battle-term-candidates.json')['exact_term_rows'];assert len(refs)==33
  text+='\n## 공식 원시 후보33행\n\n같은 이름·마법과 다른 적/분석 항목의 어휘 참고를 구분했다. 같은 적·같은 공격으로 확인된33개라는 뜻은 아니다.\n\n| 판본·파일·행ID | 일본어 | 정식 한국어 |\n|---|---|---|\n'
  for q in refs:text+='| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |\n'
  assert a['battle_reviewed_rows']==784;a['battle_reviewed_rows']=817
  p['wutai_battle_review_150']={'new':33,'held':6,'battle_total_after':817,'field_unique_unchanged':8902,'full_history_clone':True,'root_read_and_reviewed':True,'proposals':'work/wutai-battle-proposals-150.json','source_evidence':'work/parallel-150-wutai-battle-source-evidence.json','AI_evidence':'work/parallel-150-wutai-battle-AI-evidence.json','checks':'work/parallel-150-wutai-battle-checks.json','runtime_checked':False,'no_build_or_execution':True}
  p['outstanding_checks'].append('150전투33초안. 실제진형619/620/621/623/624/625/626/628만. 고도내부전환6라벨(ずる뜻/화면표시)보류. 셰이크셰/케알라알자동매핑미결2좌표,31이름32byte내계산/인코딩·실기미검수. 지역랜덤전투와세계지도유피첫조우진형은별도미확인. 잠정네인명/라프스/그라비라/미니멈/트라인등직접공식근거남음.')
  save('wutai-battle-proposals-150.json',rows);save('wutai-battle-held-150.json',held)
  description='실제8진형4장면39좌표독해. 적7·기술26 신규33(수정15유지18),고도내부전환6보류.일반기술26AI호출/선택AI메시지0.공식원시후보33과동일대상여부구분.기존동IDJPhex34행표기일치.셰/알자동매핑2미결·31고정명32내.전투817·필드8902유지.'
 else:
  name='151-우타이-고유명사와-변신-구호의-근거.md';text=(w/'parallel-151-wutai-terms-review.md').read_text(encoding='utf-8-sig').rstrip();q=L('parallel-151-wutai-terms-findings.json');assert len(q['findings'])==22
  text+='\n\n## 본체 채택 및 적용 범위\n\n148·149에서 이미 작성한 대사와150 전투 초안의 용어 판단을 다시 대조한 참고 문서다. 리바이어던을 정식 표기로 채택하고, 네 인명과 오강 계열·구호는 잠정 유지했다. 구호6줄과103·236의 지칭은 최종 문구 확인 대상으로 남겼다. 미확인 용어를 번역이 전혀 없는 고유명사라고 단정하지 않았다. 이번 문서의 신규 대사·전투 좌표는0개다.\n'
  p['wutai_official_terms_review_151']={'findings':22,'new_coverage':0,'full_history_clone':True,'root_reviewed':True,'review':'work/parallel-151-wutai-terms-review.md','findings':'work/parallel-151-wutai-terms-findings.json','evidence':'work/parallel-151-wutai-terms-evidence.json','applied_to_outputs':[148,149,150],'runtime_checked':False,'no_build_or_execution':True}
  description='고유명사22건참고/대사추가0. 리바이어던정식행직접확인,네인명·오강·구호·5아이템잠정. CC五聖동일시보류. 특이한자구호4종+고도5박계열정렬. 공식JP같은대상과KR직접표기근거구분. 원본24행3디스크JPhex확인,메시지→전투623~628정적근거·실제연출미관찰.'
 dest=Path('outputs')/name;assert not dest.exists();text+='\n\n누적 필드 고유ID8902/13118개(67.86%),전투817개·튜토리얼360개·획득문구299개다. 우타이25맵 직접 참조729개는 초안 작성했으나 관련 모든 랜덤전투·미추출85개 필드·UI까지 포함한 전체 완료율은 아니다. 신전419개와 남은 전 구간을 이어 번역하고 최종 대조 뒤 지정한 지휘자 채팅에 완료 보고한다. 디스크1 전체와 모든 구간은 아직 미완료이며 보고는 전송하지 않았다. ROM 빌드·게임 실행은 하지 않았다.\n'
 a['per_output'][name]=0;assert sum(a['per_output'].values())==8918
 p['outputs'].append({'name':name,'description':description});p['unique_field_coverage']=copy.deepcopy(a);p['next']='고대종의 신전419개:152입구/흑마테리아94,153미궁/시계102,154벽화/세피로스149,본체155캐트시/붕괴74로 분할 번역. 공식 라이프 스트림·흑 마테리아의 앞선 표기도 별도 대조. 전체완료뒤지휘자보고.';p['next_evidence']=f'{batch}발행/출력{batch}·필드8902=67.86%·전투817·튜토360·획득299.우타이직접729초안.신전3분신+본체분할/공용발행장부본체독점.전체미완료·보고미전송.'
 dest.write_text(text,encoding='utf8');(w/f'events-batch-{batch}-review.md').write_text(text,encoding='utf8');save('event-translation-progress.json',p);save('translation-progress-audit.json',a)
 assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and p['completion_report_request']==request
 save(f'events-batch-{batch}-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':0,'unique_field_coverage':8902,'percent':67.86,'field_legacy_counter':8913,'per_output_display_row_sum':8918,'new_battle_coverage':33 if batch==150 else 0,'battle_total_after':817,'acquisition_total_after':299,'held_internal_transition_labels':6,'completion_report_request_preserved':request,'runtime_checked':False,'no_build_or_execution':True})
 print(batch,'발행','필드8902/13118 67.86%','전투817','획득299','보류6','모든이전문서/캐시불변')
scope=L('ancients-temple-scope-152.json')['maps'];groups={152:['JTEMPL.DAT','JTEMPLB.DAT','JTMPIN1.DAT','JTMPIN2.DAT'],153:['KURO_1.DAT','KURO_2.DAT','KURO_3.DAT','KURO_4.DAT','KURO_5.DAT','KURO_6.DAT','KURO_7.DAT','KURO_10.DAT','KURO_11.DAT'],154:['KURO_8.DAT','KURO_82.DAT','KURO_9.DAT'],155:['JTEMPLC.DAT','KURO_12.DAT']}
assert sum(len(scope[m])for ms in groups.values()for m in ms)==419 and len({m for ms in groups.values()for m in ms})==18
save('parallel-work-ownership-temple152155.json',{'source':'work/ancients-temple-scope-152.json','full_history_forks':True,'rows':419,'no_overlap_verified':True,'ownership':{str(n):{'agent':{152:'/root/temple_entry152',153:'/root/temple_maze153',154:'/root/temple_murals154',155:'본체'}[n],'fields':{m:scope[m]for m in ms},'rows':sum(len(scope[m])for m in ms),'exclusive_write_prefix':f'work/parallel-{n}-'if n!=155 else'본체 전용155산출물'}for n,ms in groups.items()},'shared_outputs_and_progress_owner':'본체','pending_results_not_counted':True,'no_build_or_execution':True})
old=L('parallel-work-ownership-148-151.json');old.update(status='148~151본체검토발행완료;신전3분신+본체로이관',next_ownership='work/parallel-work-ownership-temple152155.json',active_agents=['/root/temple_entry152','/root/temple_maze153','/root/temple_murals154']);save('parallel-work-ownership-148-151.json',old)
