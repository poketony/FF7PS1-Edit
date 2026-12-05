
from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-147-proposals.json');c=L('events-batch-147-checks.json');plan=L('wutai-reading-plan-147.json');prev=L('events-batch-146-publication-checks.json')
assert len(p['outputs'])==146 and p['unique_field_coverage']==a and a['translated_unique_ids']==8665 and a['per_output_display_row_sum']==8681 and a['published_field_row_counter']==8676 and a['battle_reviewed_rows']==784
assert len(rows)==89 and c['stats']=={'edit':80,'keep':9,'ask_calls':1}and c['held']==0 and len(c['width_warnings'])==27 and sum(x[2]>x[3]for x in c['width_warnings'])==14 and c['official_reference_rows_saved']==33
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
assert p['corneo_repeated_response_retrospective_147']['actual_existing_locations_refined']==3 and len(prev['retrospective_output_hash_updates'])==1
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch147_ids'].items()for i in ids}and len(keys)==89 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
assert c['source_controls_newlines_indent_trailing_spaces_english_numbers']and c['unclosed_source_quotes27_36_60_preserved']and c['fake_choices78_MES_not_actual_player_ASK']
comp=L('dachao-rescue-cross-edition-comparison-147.json');comp.update(status='수동89개·공식33행과 원작 내부 반복 대조 완료',same_event_full_transplants=0,internal_reprise_via_prior15_official_full_first_page=1,official_reference_rows=33)

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-147-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조 89개','','현재 열은 디스크1 스냅샷이다. 디스크1/2·3 차이가 있는0·73도 JSON에 각 현재·hex·창을 보존했다. 원문 주소·바이트·제어와 선택지 명령도 남겼다. ␠는 줄 첫 공백이고 JSON에는 실제 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조 33행','','같은 이름·시그니처·말투와 저택 질문의 원래 대응을 보여 주는 근거다. 현대의 저택을 다차오와 직접 동일 사건으로 세지 않았다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('dachao-rescue-official-references-147.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인 27곳','','기존 최소 창을 넘는 추정은 DATIAO_6/24·39·53·54·63·67·74·78·80·82·83·91·94·96의14곳이다. 특히24의 정식 어휘를 이어 쓴 문구와82의 긴 비명도 조사·문구·늘임을 줄이지 않고 검수 대상으로 남겼다. 18·22·41 등도 여유가 작다. 실제 인코딩·글꼴·창을 게임에서 구동한 검수는 아니다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 구간','','이번89개로 우타이 관련25맵의 직접 참조729개 중581개에 초안을 작성했고, 오강의 탑148개가 남았다. 다차오8맵의 직접 참조115개는146·147로 모두 초안을 작성했다. 원문 독해는639/2761개, 현재 한글은 세 디스크593/2762개이며 이번89개는146에서 이미 읽은 문맥이므로 독해 수에 다시 더하지 않았다. 원문2122개와 현재2169개는 아직 전문을 읽지 않았다. 읽은 범위와 미독해ID는 `work/wutai-reading-plan-147.json`에 있다.','','누적 필드 고유ID는8754/13118개(66.73%)다. 전투784개·튜토리얼360개·획득 문구298개는 유지했다. 이 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이며 미추출85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 143번 시드5의 원문 판단 보류도 유지한다. 다음은 오강의 탑과 실제 진형619·620·621을 포함한 관련 전투를 확인한다. 모든 구간 번역과 최종 대조가 끝난 뒤 지정한 지휘자 채팅에 완료 보고한다.']
name='147-코르네오의-질문과-턱스의-대답.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==89
for m,ids in plan['selected_batch147_ids'].items():plan['maps'][m]['published_new_ids147']=ids
plan.update(published_batch147=True,published_output_147=name,published_nonempty_direct=581,pending_nonempty_direct=148)
a.update(translated_unique_ids=8754,percent=round(8754/13118*100,2),published_field_row_counter=8765,per_output_display_row_sum=8770);assert a['percent']==66.73;a['per_output'][name]=89;a['legacy_row_counter_note']='출력별 표시행 합계8770. 기존 누적8765는35번에서08번 재수록5행을 제외하며 고유ID8754와 구별한다.'
p['outputs'].append({'name':name,'description':'다차오 구조89개(수정80·유지9), ASK1·획득0. 원작15공식첫문구/세보기반복·같은JPhex응답55~57 정렬, 기발행15응답3도교정하되진도+0. 54ASK/78MES가짜보기·질문차이·루드일이지/일이니까반전. 캐트시모테/지독함·빈센트세련/질문·나와포박·유피혈류농담/Cid이름복원. 이름없는지도자제지·인질69여성파티조건·비번재량·사망단정없음. 공식33행/내부공식반복1·현대동사건전문0. 따옴표미폐3/76·86쉼표흡수/78특이부호·긴비명8모음/마지막7늘임보존. 라프스잠정. 폭27중14초과. 필드8754=66.73%, 지역581/729·탑148남음.전투784·획득298유지.'})
p['wutai_preparation_147'].update(published=True,manual_draft_written=True,new_translation_coverage=89,manual_draft_rows=89,output=str(dest),official_reference_rows_saved=33,published_region_valid_direct=581,pending_region_valid_direct=148)
p['dachao_rescue_review_147']={**c,'output':str(dest),'field_unique_after':8754,'field_percent_after':a['percent'],'acquisition_total_after':298,'decision_notes':'work/dachao-rescue-decision-notes-147.json','cross_edition_comparison':'work/dachao-rescue-cross-edition-comparison-147.json','script_evidence':'work/dachao-rescue-script-evidence-147.json','prior15_reconciliation':'work/corneo-repeated-question-reconciliation-147.json'}
p['outstanding_checks'].append('147構造89초안. 폭27 중 DATIAO_6/24·39·53·54·63·67·74·78·80·82·83·91·94·96의14초과추정.24공식어휘/82긴비명도축약없음. 라프스정식전체명미확인잠정. source78?、と특이부호/따옴표미폐27·36·60보존. 새인코딩·실기미검수. 실제진형619전투문구별도. 지역581/729·탑148남음. 원문639현재593독해수유지.143시드5최종보류유지.'.replace('構造','구조 '))
p['next']='오강의 탑5TOWER.DAT 직접참조148개의 대결과 부녀 결말을 원문·현재·조건별로 번역. 뒤 고도201~246은 원문만 이미 읽었고 현재·번역은 미완료. 이후 우타이 관련 원본전투619·620·621 및 탑진형을 확인. 전체 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고.'
p['next_evidence']='147발행:필드8754/13118=66.73%,출력147·전투784튜토360획득298유지.우타이25맵直接581/729·탑148남음.다차오8맵115직접참조초안완료/관련전투미검토.원문639/2761현재593/2762독해수유지.기발행15세응답교정은새좌표0·146최신해시이력갱신후기존146출력/22캐시불변.지휘자보고미전송·디스크1전체미완료·목표active.'.replace('直接','직접')
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8770
notes=L('dachao-rescue-decision-notes-147.json');notes.update(status='수동89개 검증·발행. 공식33행과 내부 반복·호칭/말투/뜻 교정. 선택지54와표시78구별·파티조건/89주장범위. 폭27중14초과추정.',output=str(dest),official_reference_rows=33,actual_punctuation_exceptions=[{'string_id':76,'source':'ルード、と','decision':'호명 종결에 합쳐 쉼표1생략'},{'string_id':86,'source':'あまえるなよ、と','decision':'한국어 -말라고에 합쳐 쉼표1생략'}],final_phone95_decision='회사 상대 정중 응대의 と를 덧붙임 네로 처리. 잘린 독립 인용이라고를 남기지 않음.',final_Yuffie100_decision='그〜건 됐〜으니까/내〜려〜줘〜어〜〜! 일곱늘임과끝연속두늘임 유지.',Corneo_final_death_not_inferred_from_execution_and_fall_alone=True)
dest.write_text(text,encoding='utf8');(w/'events-batch-147-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['dachao_rescue_review_147']['output_sha256']=h
for n,o in [('wutai-reading-plan-147.json',plan),('dachao-rescue-decision-notes-147.json',notes),('dachao-rescue-cross-edition-comparison-147.json',comp),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-147-review.md').read_bytes()
save('events-batch-147-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':89,'unique_field_coverage':8754,'percent':a['percent'],'field_legacy_counter':8765,'per_output_display_row_sum':8770,'battle_rows_unchanged':784,'acquisition_total_after':298,'disc1_story_complete':False,'source_valid_read_region':639,'source_unread_region':2122,'current_cache_read_region':593,'current_cache_unread_region':2169,'region_direct_valid_drafted':581,'region_direct_valid_pending':148,'region_maps':25,'original_stored_slots':2761,'cache_rows':2762,'current_text_variants':2,'current_same_decoded_hex_variants':[],'prior143_Cid5_final_wording_hold_preserved':True,'prior15_repeated_response_locations_refined':3,'prior15_refinement_new_coverage':0,'prior15_output_hash_checkpoint_history_preserved':True,'source_battle619_not_yet_translated':True,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('147발행:필드8754/13118=66.73%,우타이581/729·탑148남음.전투784획득298유지.기존146출력/22원본캐시불변·완료보고미전송')
