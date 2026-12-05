
from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-146-proposals.json');c=L('events-batch-146-checks.json');plan=L('wutai-reading-plan-146.json');prev=L('events-batch-145-publication-checks.json')
assert len(p['outputs'])==145 and p['unique_field_coverage']==a and a['translated_unique_ids']==8639 and a['per_output_display_row_sum']==8655 and a['published_field_row_counter']==8650 and a['battle_reviewed_rows']==784
assert len(rows)==26 and c['stats']=={'edit':18,'keep':8,'acquisition':3}and c['held']==0 and len(c['width_warnings'])==8 and sum(x[2]>x[3]for x in c['width_warnings'])==5 and c['official_reference_rows_saved']==7
assert c['current_selected_text_all3_equal']and c['current_selected_hex_all3_equal']and c['source_controls_newlines_indent_trailing_spaces_english_numbers']
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch146_ids'].items()for i in ids}and len(keys)==26 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
parent=L('bath-word-retrospective-parent-check-146.json');audit=L('bath-word-retrospective-audit-146.json');assert parent['protected426_hashes_verified_by_root_before_publication']and audit['additional_correction_count']==0

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-146-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조 26개','','현재 열은 디스크1 스냅샷이다'+'. 선택한 현재 본문·hex는 세 디스크가 같으며 JSON에 각각 남겼다. 원문 주소·바이트·제어와 창도 보존했다. ␠는 줄 첫 공백이고 JSON에는 실제 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조 7행','','같은 이름과 어휘·말투의 근거다. 훔치기의 정식 표기는 전체 추가로 훔치기 마테리아의 공식 명칭을 증명하지 않는다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('dachao-path-official-references-146.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인 8곳','','기존 최소 창을 넘는 추정은 DATIAO_1/5, DATIAO_4/5, DATIAO_7/6, DATIAO_8/10·12의 다섯 곳이다. 조사나 이름·선택한 말투를 폭에 맞춰 줄이지 않고 검수 대상으로 남겼다. DATIAO_1/3도 추정치가 198px로 200px 창에 거의 닿는다. 실제 인코딩·글꼴·창을 게임에서 구동한 검수는 아니다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 구간','','이번 26개로 우타이 관련 25맵의 직접 참조 729개 중 492개에 초안을 작성했고 237개가 남았다. 원문은 구조 장면 89개를 포함해 639/2761개를 읽었으며 2122개는 아직 전문을 읽지 않았다. 현재 한글은 세 디스크의 593개 캐시 슬롯을 읽었고 2169개는 아직 전문을 읽지 않았다. 읽은 범위와 미독해 ID는 `work/wutai-reading-plan-146.json`에 있다. DATIAO_6의 89개는 독해만 했으며 아직 번역한 것으로 세지 않았다.','','누적 필드 고유 ID는 8665/13118개(66.05%)다. 전투 784개·튜토리얼 360개는 유지했고 획득 문구는 3개를 더해 298개다. 이 비율은 추출된 원본 참조의 세 디스크 고유 ID 합집합 기준이며 미추출 85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 143번 시드 5의 원문 판단 보류도 유지한다. 이어 코르네오와 턱스의 구조 89개, 탑 148개 및 관련 전투를 확인한다. 모든 구간 번역과 최종 대조가 끝난 뒤 지정한 지휘자 채팅에 완료 보고한다.']
name='146-다차오의-수색길과-불길-앞의-반응.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==26 and 'である'not in text
for m,ids in plan['selected_batch146_ids'].items():plan['maps'][m]['published_new_ids146']=ids
plan.update(published_batch146=True,published_output_146=name,published_nonempty_direct=492,pending_nonempty_direct=237)
a.update(translated_unique_ids=8665,percent=round(8665/13118*100,2),published_field_row_counter=8676,per_output_display_row_sum=8681);assert a['percent']==66.05;a['per_output'][name]=26;a['legacy_row_counter_note']='출력별 표시행 합계 8681. 기존 누적 8676은 35번에서 08번 재수록 5행을 제외하며 고유 ID 8665와 구별한다.'
p['outputs'].append({'name':name,'description':'다차오 수색길7맵26개(수정18·유지8), ASK0·획득3. 레노 임시 불가침·이거지/인용어미 기능별, 원문 쉼표2개 예외 명시. 같은 수색 재촉 정렬·敵さん 저쪽 양반·수상한 길/멀리 못 갔을 추정 구별. 불길의Cloud새까맣게/Tifa불가/Cid목욕 농담:フロ≠プロ. 기발행 목욕/프로 분신 감사 추가오독0, 본체5문맥/426해시확인. 정식7행·전체문구이식0. 이름전체/부분훔치기구별·소지한도정본. 폭8중5초과. 필드8665=66.05%, 지역492/729. 전투784유지획득298.'})
p['wutai_preparation_146']={'selected_draft_coordinates':26,'published':True,'manual_draft_written':True,'source_text_locations_read':639,'source_text_locations_unread':2122,'current_all3_cache_locations_read':593,'current_cache_unread':2169,'current_text_variant_count':0,'current_same_decoded_hex_variants':[],'reading_plan':'work/wutai-reading-plan-146.json','decision_notes':'work/dachao-path-decision-notes-146.json','new_drafted':26,'output':str(dest),'published_region_valid_direct':492,'pending_region_valid_direct':237,'additional_context89_read_not_drafted':True}
p['dachao_path_review_146']={**c,'output':str(dest),'field_unique_after':8665,'field_percent_after':a['percent'],'acquisition_total_after':298,'decision_notes':'work/dachao-path-decision-notes-146.json','cross_edition_comparison':'work/dachao-path-cross-edition-comparison-146.json'}
p['bath_professional_retrospective_146']={'report':'work/bath-word-retrospective-audit-146.json','parent_check':'work/bath-word-retrospective-parent-check-146.json','full_history_clone':True,'focused_semantic_contexts':5,'outputs_searched':145,'additional_actual_corrections':0,'protected_files_verified_by_root':426,'new_translation_coverage':0}
p['outstanding_checks'].append('146 수색길26개 초안. 폭8 중 DATIAO_1/5,4/5,7/6,8/10·12의5곳 창초과 추정. 수신님의비늘·드래군랜스·종이학무기·추가로훔치기 전체 공식명 미확인 잠정. 소지한도정본/획득3적용. 목욕/프로 기발행감사0수정·번역수미가산. 새인코딩/실기 미검수. 원문639현재593독해, 지역492/729·237미초안. 구조89는 독해만 함. 143시드5 확정 보류 유지.')
p['acquisition_wording']+=' 146번 드래군 랜스·종이학·추가로 훔치기3개를 손에 넣었다!로 맞춰 누적298개. 현재247느낌표 복원·전체명 미확정 상태 구별.'
p['next']='DATIAO_6의 코르네오와 턱스 구조89개를 번역. 명대사/같은 질문 되받기·54ASK와78MES가짜선택지·경어/적대변화·루드仕事だ/仕事だからだ를 문맥 대조. 이어 오강의 탑148개와 관련 원본 전투. 전체 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고.'
p['next_evidence']='146 발행: 필드8665/13118=66.05%, 출력146·전투784튜토360유지획득298. 우타이25맵 직접492/729·237남음=구조89+탑148. 원문639/2761,현재593/2762독해. 기존145문서와22원본캐시불변. 분신목욕/프로감사추가수정0·426파일본체해시확인. 지휘자 보고 미전송·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8681
notes=L('dachao-path-decision-notes-146.json');notes.update(status='수동26개 검증·발행. 공식7행·목욕농담/적호칭/임시거래·같은문구정렬. 분신기발행감사수정0본체426해시확인. 폭8중5초과 추정.',output=str(dest),official_reference_rows=7)
dest.write_text(text,encoding='utf8');(w/'events-batch-146-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['dachao_path_review_146']['output_sha256']=h
for n,o in [('wutai-reading-plan-146.json',plan),('dachao-path-decision-notes-146.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-146-review.md').read_bytes()
save('events-batch-146-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':26,'unique_field_coverage':8665,'percent':a['percent'],'field_legacy_counter':8676,'per_output_display_row_sum':8681,'battle_rows_unchanged':784,'acquisition_total_after':298,'disc1_story_complete':False,'source_valid_read_region':639,'source_unread_region':2122,'current_cache_read_region':593,'current_cache_unread_region':2169,'region_direct_valid_drafted':492,'region_direct_valid_pending':237,'region_maps':25,'original_stored_slots':2761,'cache_rows':2762,'current_source_hex_refs_all3_equal':True,'prior143_Cid5_final_wording_hold_preserved':True,'rescue89_read_not_counted_as_translation':True,'prior_bath_professional_audit_actual_corrections':0,'prior_bath_professional_audit_root_hashes_verified':426,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('146 발행: 필드8665/13118=66.05%, 우타이492/729·237남음. 전투784유지·획득298. 기존145문서/22원본캐시불변·완료보고미전송')
