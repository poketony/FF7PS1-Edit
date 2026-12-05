
from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-143-proposals.json');c=L('events-batch-143-checks.json');plan=L('wutai-reading-plan-143.json');prev=L('events-batch-142-publication-checks.json')
assert len(p['outputs'])==142 and p['unique_field_coverage']==a and a['translated_unique_ids']==8485 and a['per_output_display_row_sum']==8501 and a['published_field_row_counter']==8496 and a['battle_reviewed_rows']==784
assert len(rows)==60 and c['stats']=={'keep':9,'edit':51,'acquisition':2,'ask_calls':1}and c['held']==1 and len(c['width_warnings'])==14 and sum(x[2]>x[3]for x in c['width_warnings'])==5
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch143_ids'].items()for i in ids}and len(keys)==60 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
assert c['source_controls_newlines_punctuation_indent_trailing_spaces_english_numbers']and c['official_reference_rows_saved']==13

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-143-intro.md').read_text(encoding='utf8').rstrip(),'','## 翻訳 대조 60개'.replace('翻訳','번역'),'','현재 열은 디스크1 스냅샷이다. 디스크별 현재 한글과 hex·창·참조는 JSON에 각각 남겼다. ␠는 줄 첫 공백이고 JSON에는 실제 공백이다. 시드 5는 최종 문구 보류인 잠정안이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조 13행','','같은 고유명사와 캐릭터 말투·고향 동기를 확인하는 근거다. 문장 전문을 같은 사건의 정식 표현으로 이식한 행은 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('yuffie-house-official-references-143.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인 14곳','','기존 최소 창을 넘는 추정은 YUFY1/20, YUFY2/15·27·35·37의 다섯 곳이다. 조사나 공식 이름을 줄이지 않고 검수 대상으로 남겼다. YUFY1/1과 YUFY2/5는 추정치가 기존 창과 같아 여유가 없다. 실제 게임 인코딩·글꼴·창에서 본 검수는 아니다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 구간','','이번 60개로 우타이 관련 25맵의 직접 참조 729개 중 372개에 초안을 작성했고 357개가 남았다. 60개 안의 시드 1개는 위에 적은 원문 문제로 최종 문구 보류다. 원문은 399/2761개를 읽었으며 2362개는 아직 전문을 읽지 않았다. 현재 한글은 세 디스크의 384개 캐시 슬롯을 읽었고 2378개는 아직 전문을 읽지 않았다. 읽은 범위와 미독해 ID는 `work/wutai-reading-plan-143.json`에 있다.','','누적 필드 고유 ID는 8545/13118개(65.14%)다. 전투 784개·튜토리얼 360개는 유지했고 획득 문구는 두 경로의 2행을 더해 286개다. 이 비율은 추출된 원본 참조의 세 디스크 고유 ID 합집합 기준이며 미추출 85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 다음은 턱스가 쉬는 주점과 코르네오·다차오 추격, 탑과 관련 전투를 이어 확인한다. 모든 구간 번역과 최종 대조가 끝난 뒤에만 지정한 지휘자 채팅에 완료 보고한다.']
name='143-유피의-고향-이야기와-돌아온-마테리아.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==60
for m,ids in plan['selected_batch143_ids'].items():plan['maps'][m]['published_new_ids143']=ids
plan.update(published_batch143=True,published_output_143=name,published_nonempty_direct=372,pending_nonempty_direct=357)
a.update(translated_unique_ids=8545,percent=round(8545/13118*100,2),published_field_row_counter=8556,per_output_display_row_sum=8561);a['per_output'][name]=60;a['legacy_row_counter_note']='출력별 표시행 합계 8561. 기존 누적 8556은 35번에서 08번 재수록 5행을 제외하며 고유 ID 8545와 구별한다.'
p['outputs'].append({'name':name,'description':'유피 집 2맵 60개(수정 51·유지 9), ASK 1·획득 문구 2. 고향 상실감과 속임수를 구별하고 클라우드/티파/시드의 회수 원칙·말투 차이 보존. 왼쪽25/오른쪽24 놀림 분기 확인. 시드5 부정형과 문맥의 긴장으로 최종 문구 1개 보류. 같은 MP 선물의 두 경로·긴소리 획득문·소지 한도 정본·전단지6 원래 일본어 구별. 공식13행/침묵 원시후보2·동일사건 전문이식0. 폭14 중5초과. 필드8545=65.14%, 지역372/729. 전투784 유지, 획득286.'})
p['wutai_preparation_143']={'selected_draft_coordinates':60,'published':True,'manual_draft_written':True,'source_text_locations_read':399,'source_text_locations_unread':2362,'current_all3_cache_locations_read':384,'current_cache_unread':2378,'current_text_variant_count':2,'current_same_decoded_hex_variants':[],'reading_plan':'work/wutai-reading-plan-143.json','decision_notes':'work/yuffie-house-decision-notes-143.json','new_drafted':60,'output':str(dest),'published_region_valid_direct':372,'pending_region_valid_direct':357}
p['yuffie_house_review_143']={**c,'output':str(dest),'field_unique_after':8545,'field_percent_after':a['percent'],'acquisition_total_after':286,'decision_notes':'work/yuffie-house-decision-notes-143.json','cross_edition_comparison':'work/yuffie-house-cross-edition-comparison-143.json','script_evidence':'work/yuffie-house-script-evidence-143.json'}
p['outstanding_checks'].append('143 유피 집 60개 초안. 시드YUFY1/5 원문じゃねえよ의 부정형과 불평 문맥이 어긋나 문맥안을 잠정 제시, 최종 확정 보류. 원문에か삽입/오탈자확정 안 함. 폭14 중 YUFY1/20, YUFY2/15·27·35·37의5곳 창초과 추정. 공식 이름·조사 축약 없음. 실제 화면·새 인코딩 미검수. 원문399현재384독해, 지역372/729·357미초안.')
p['acquisition_wording']+=' 143번 MP 흡수 획득 문구17/22의 두 경로를 더해 누적286개. 같은 물품 두 개가 아닌 별도 표시 경로. 17의 手にいれたー!도 손에 넣었다ー!로 직접 분류.'
p['next']='UTAPB 주점의 턱스 휴가와 코르네오 납치 전후를 원문·현재·분기로 읽고 번역. 이어 사원/다차오/오강의 탑과 원본 전투 진형620·621 등을 확인. 시드5 원문 판단은 별도 보류. 전 구간 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고.'
p['next_evidence']='143 발행: 필드8545/13118=65.14%, 출력143·전투784튜토360유지획득286. 우타이25맵 직접372/729·357남음. 원문399/2761,현재384/2762독해. 기존142문서와22원본캐시불변. 지휘자 보고 미전송·디스크1전체 미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8561
notes=L('yuffie-house-decision-notes-143.json');notes.update(status='수동 60개 검증·발행. 시드5 최종 문구 보류, 다른 59개도 실기 전 초안. 공식13행/분기·반복·획득정본 대조. 폭14 중5초과 추정.',output=str(dest),official_reference_rows=13)
dest.write_text(text,encoding='utf8');(w/'events-batch-143-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['yuffie_house_review_143']['output_sha256']=h
for n,o in [('wutai-reading-plan-143.json',plan),('yuffie-house-decision-notes-143.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-143-review.md').read_bytes()
save('events-batch-143-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':60,'unique_field_coverage':8545,'percent':a['percent'],'field_legacy_counter':8556,'per_output_display_row_sum':8561,'battle_rows_unchanged':784,'acquisition_total_after':286,'disc1_story_complete':False,'source_valid_read_region':399,'source_unread_region':2362,'current_cache_read_region':384,'current_cache_unread_region':2378,'region_direct_valid_drafted':372,'region_direct_valid_pending':357,'region_maps':25,'original_stored_slots':2761,'cache_rows':2762,'current_text_variants':2,'current_same_decoded_hex_variants':[],'final_wording_provisional_locations':[['YUFY1.DAT',5]],'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('143발행:필드8545/13118=65.14%,우타이372/729·357남음.시드1최종보류.전투784유지획득286.기존142문서/22원본캐시불변·완료보고미전송')
