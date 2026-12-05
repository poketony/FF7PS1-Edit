from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def code(t):return '`'+(t or'').replace('\n','↵').replace('|',r'\|')+'`'
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-166-publication-checks.json');assert len(p['outputs'])==166 and p['unique_field_coverage']==a and a['translated_unique_ids']==10015 and a['battle_reviewed_rows']==842
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);rows=copy.deepcopy(L('parallel-167-glacier-cliff-battle-suggestions.json'));held=L('parallel-167-glacier-cliff-battle-held.json');c=L('parallel-167-glacier-cliff-battle-checks.json');refs=L('parallel-167-glacier-cliff-battle-official-references.json');v=L('parallel-167-glacier-cliff-battle-final-validation.json')
assert len(rows)==126 and len(held)==35 and c['stats']=={'enemy':30,'keep':67,'edit':59,'ability':96}and len(refs)==22
assert c['all3_original_scene_bytes_equal']and c['all3_selected_source_ID_JP_hex_formations_equal']and c['all3_current_decoded_text_and_hex_equal']and not c['fixed_slot_overflows']and c['capacity_passed_rows']==133 and len(c['native_mapping_unresolved_rows'])==28
key=lambda r:tuple(r.get(k)for k in['scene','kind','slot','actor','script']);used=set()
for f in w.glob('*proposals*.json'):
 x=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(x,list):used|={key(r)for r in x if isinstance(r,dict)and'scene'in r}
assert len({key(r)for r in rows+held})==161 and not used&{key(r)for r in rows}
for n,h in c['source_input_sha256'].items():assert sha256((w/n).read_bytes()).hexdigest()==h;caches[n]=h
for n,h in v['file_sha256'].items():assert sha256((w/n).read_bytes()).hexdigest()==h
for r in rows:
 assert r['text']and r['japanese']and not r['apply'];assert len(set(r['current_by_disc'].values()))==len(set(r['current_hex_by_disc'].values()))==1;r['root_reviewed']=True
 assert re.findall(r'[A-Za-z]+',r['japanese'])==re.findall(r'[A-Za-z]+',r['text'])
assert any(r['entity_id']==83 and r['text']=='썩은 입김'for r in rows)and all(r['text']=='W실드 던지기'for r in rows if r['entity_id']==686)
for n in[167,168]:
 older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};assert len(older)==n-1
 if n==167:
  name='167-대빙하와-절벽의-전투-이름과-기술.md';text=(w/'parallel-167-glacier-cliff-battle-review.md').read_text(encoding='utf-8-sig').rstrip();text+='\n\n## 본체 최종 대조\n\n161좌표의 일본어·현재문·제안/보류와 원시 근거를 재독했다. 초안126개(적30·기술96)를 통합하고 보류35개는 완료 수에 넣지 않는다. 같은 몰볼 기술 臭い息/くさい息는 실제 표기 차이를 기록한 뒤 정식 썩은 입김을 채택했다. 동명이라도 다른 적의 카마이타치 등은 어휘 참고이며 동일 사건의 전문 이식으로 세지 않는다. 실제발생/이름노출/창폭은 미검수다.\n\n| 장면/종류/슬롯 | ID·원문 위치 | 현재 | 제안 | 근거·확인 |\n|---|---|---|---|---|\n'
  for r in rows:text+='| '+' | '.join([f"{r['scene']}/{r['kind']}/{r['slot']}",str(r['entity_id'])+' · '+str(r.get('source_name_or_message_offset_in_scene','')),code(r['korean']),code(r['text']),r['reason']+' · '+' · '.join(r['checks'])])+' |\n'
  text+='\n## 정식 원시22행\n\n| 판본·파일·ID | 일본어 | 정식 한국어 |\n|---|---|---|\n'
  for r in refs:text+='| '+' | '.join([r['edition']+' · '+r['file']+' / '+code(r['id']),code(r['jp_text']),code(r['kr_text'])])+' |\n'
  a['battle_reviewed_rows']=968;p['glacier_cliff_battle_review_167']={'new':126,'held':35,'battle_total_after':968,'stats':c['stats'],'full_history_clone':True,'root_full_JP_current_proposal_read':True,'direct_formations':c['direct_formations'],'configured_random_formations':c['configured_random_formations'],'conditional_message_held':8,'auxiliary_enemy_held':2,'ability_held':25,'capacity_passed_drafts':103,'mapping_unresolved_drafts':23,'official_reference_rows':22,'source':'work/parallel-167-glacier-cliff-battle-source-evidence.json','AI':'work/parallel-167-glacier-cliff-battle-AI-evidence.json','runtime_checked':False,'no_build_or_execution':True}
  desc='빙하절벽41설정진형·161좌표독해.초안126(적30/기술96,수정59/유지67)·보류35.몰볼썩은입김정식/한자차이기록.현재3장일치/기존중복0·동기술60일치.초안103용량통과/23매핑미결.전투968.';save('glacier-cliff-battle-proposals-167.json',rows);save('glacier-cliff-battle-held-167.json',held);save('events-batch-167-checks.json',c)
  p['outstanding_checks'].append('167초안126·조건부초코보8/좌우보조적2/미확인기술25보류.초안23자동매핑미결·실제글리프부재주장없음.고정용량검증103통과·화면폭/게임실행미검수.쿠알등이름직접공식KR미확인잠정.')
 else:
  name='168-미판독-빙하와-엔딩-필드-원본-확인.md';text=(w/'parallel-168-unread-fields-/review.md').read_text(encoding='utf-8-sig').rstrip();diagnosis=L('parallel-168-unread-fields-/checks.json');assert diagnosis['source_files_unchanged']and diagnosis['summary_failure_reproduced_all_six']and not diagnosis['empty_or_zero_text_claim_made']
  for fn in['evidence.json','checks.json','review.md']:
   rel='parallel-168-unread-fields-/'+fn;caches[rel]=sha256((w/rel).read_bytes()).hexdigest()
  text+='\n\n## 본체 통합 판단\n\n보고서와 체크를 읽고 두 필드를 미판독으로 유지했다. 이름·헤더·파일 크기와 실패 재현만으로 대사0개라고 결론 내리지 않는다. 추출 실패85개 목록·필드 분모·번역 진도는 바꾸지 않았다. 전체 raw근거는 work/parallel-168-unread-fields-/evidence.json에 있다.\n';desc='HYOU14/M_ENDO 원본3장 각2048·동명payload일치·빈파일아님.LZSS6/6실패재현·TRIGGER유사정황.이벤트/대사미판독유지,85실패/분모변경없음·신규0.'
  p['unread_fields_diagnosis_168']={'fields':['HYOU14.DAT','M_ENDO.DAT'],'classification':'미판독 유지','source_discs':[1,2,3],'bytes_each':2048,'new_coverage':0,'failed_field_count_unchanged':85,'root_reviewed':True,'full_history_clone':True,'diagnosis_folder':'work/parallel-168-unread-fields-','no_build_or_execution':True};save('events-batch-168-checks.json',diagnosis)
 text+='\n\n필드10015/13118개(76.35%)·전투968·튜토리얼360·획득356개다. 필드 비율은 전투/UI/미추출필드까지 포함한 전체 완료율이 아니다. 회오리 미궁·주논과 이후 모든 구간 및 최종 대조는 진행 중이며 완료 보고는 미전송이다. ROM 빌드·게임 실행 없음.\n'
 dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf8');(w/f'events-batch-{n}-review.md').write_text(text,encoding='utf8');a['per_output'][name]=0;p['outputs'].append({'name':name,'description':desc});p['unique_field_coverage']=copy.deepcopy(a)
 p['next']='169회오리입구95/170중심부81/171주논구금처형114를분신이진행·본체재독후통합.이후전구간·기존전투보류·미추출85필드·UI·최종대조계속.전체완료후지휘자보고.';p['next_evidence']=f'{n}발행:필드10015=76.35%·전투968·획득356.새전투126초안·35보류.미판독2필드진단신규0/실패85유지.169/170/171독점분담진행.'
 assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
 save('event-translation-progress.json',p);save('translation-progress-audit.json',a)
 assert all(sha256(Path('outputs',f).read_bytes()).hexdigest()==h for f,h in older.items())and all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
 save(f'events-batch-{n}-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':0,'unique_field_coverage':10015,'percent':76.35,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'new_battle_coverage':126 if n==167 else 0,'battle_total_after':968,'acquisition_total_after':356,'held_battle_coordinates':35,'unread_failed_fields_unchanged':85,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
 print(n,'발행·필드10015/전투968·이전출력/캐시불변·완료보고미전송')
