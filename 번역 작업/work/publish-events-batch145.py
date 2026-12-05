
from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-145-proposals.json');c=L('events-batch-145-checks.json');plan=L('wutai-reading-plan-145.json');prev=L('events-batch-144-publication-checks.json')
assert len(p['outputs'])==144 and p['unique_field_coverage']==a and a['translated_unique_ids']==8590 and a['per_output_display_row_sum']==8606 and a['published_field_row_counter']==8601 and a['battle_reviewed_rows']==784
assert len(rows)==49 and c['stats']=={'edit':42,'ask_calls':3,'keep':7,'acquisition':2}and c['held']==0 and len(c['width_warnings'])==13 and sum(x[2]>x[3]for x in c['width_warnings'])==3 and c['official_reference_rows_saved']==12
assert c['current_selected_text_all3_equal']and c['current_selected_hex_all3_equal']and c['source_controls_newlines_punctuation_indent_trailing_spaces_english_numbers']
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch145_ids'].items()for i in ids}and len(keys)==49 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-145-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조 49개','','현재 열은 디스크1 스냅샷이다. 이 범위의 현재 본문과 hex는 세 디스크가 같으며 JSON에 각각 보존했다. 원문 주소·바이트·제어와 선택지 명령도 JSON에 남겼다. ␠는 줄 첫 공백이고 JSON에는 실제 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조 12행','','같은 고유명사와 인물의 시그니처·어휘를 확인하는 근거다. 현대의 코르네오 침실이나 유피의 대사를 원작 같은 사건의 전문으로 채택하지 않았다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('wutai-temple-official-references-145.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인 13곳','','기존 최소 창을 넘는 추정은 UTTMPIN2/14·20과 UTTMPIN3/7의 세 곳이다. 조사나 공식 이름을 줄이지 않고 검수 대상으로 남겼다. UTTMPIN2/1·13은 추정치가 기존 창과 같고, UTTMPIN1/3도 여유가 작다. 실제 게임 인코딩·글꼴·창을 구동한 검수는 아니다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 구간','','이번 49개로 우타이 관련 25맵의 직접 참조 729개 중 466개에 초안을 작성했고 263개가 남았다. 원문은 뒤의 고도 대사 46개를 포함해 524/2761개를 읽었으며 2237개는 아직 전문을 읽지 않았다. 현재 한글은 세 디스크의 478개 캐시 슬롯을 읽었고 2284개는 아직 전문을 읽지 않았다. 읽은 범위와 미독해 ID는 `work/wutai-reading-plan-145.json`에 있다. 고도 후반 대사는 문맥을 읽은 상태이며 아직 번역한 것으로 세지 않았다.','','누적 필드 고유 ID는 8639/13118개(65.86%)다. 전투 784개·튜토리얼 360개는 유지했고 획득 문구는 2개를 더해 295개다. 이 비율은 추출된 원본 참조의 세 디스크 고유 ID 합집합 기준이며 미추출 85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 143번 시드 5의 원문 판단 보류도 유지한다. 이어 다차오의 추격과 구조, 탑과 관련 전투를 확인한다. 모든 구간 번역과 최종 대조가 끝난 뒤 지정한 지휘자 채팅에 완료 보고한다.']
name='145-총본산의-부녀-다툼과-코르네오의-납치.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==49
for m,ids in plan['selected_batch145_ids'].items():plan['maps'][m]['published_new_ids145']=ids
plan.update(published_batch145=True,published_output_145=name,published_nonempty_direct=466,pending_nonempty_direct=263)
a.update(translated_unique_ids=8639,percent=round(8639/13118*100,2),published_field_row_counter=8650,per_output_display_row_sum=8655);a['per_output'][name]=49;a['legacy_row_counter_note']='출력별 표시행 합계 8655. 기존 누적 8650은 35번에서 08번 재수록 5행을 제외하며 고유 ID 8639와 구별한다.'
p['outputs'].append({'name':name,'description':'총본산 네 필드49개(수정42·유지7), ASK3·획득2. 고도 딸 부정/신라 회피·유피 겁쟁이/게으름 비난과 센스/폴리시 세대 농담. 후반 고도46개 원문 독해: 과시가 전쟁을 부름/뜻과 힘의 양립, 앞 대사에 미삽입. 폴리시 추가 장음·코고는소리·기도3회·이름창없는 유피 참조 확인. 탑에 틀어박힘을 우두머리로 읽던 현행 교정. 코르네오 알아보는Cloud/Tifa·처음보는Cid 구별, 이리나 적 반말. 정식12행·돈 코르네오/엘릭서/호히·물품뇌신은雷迅/공식K미확인 잠정. 원문/현재 본문hex3같음. 폭13 중3초과. 필드8639=65.86%, 지역466/729, 전투784유지·획득295.'})
p['wutai_preparation_145']={'selected_draft_coordinates':49,'published':True,'manual_draft_written':True,'source_text_locations_read':524,'source_text_locations_unread':2237,'current_all3_cache_locations_read':478,'current_cache_unread':2284,'current_text_variant_count':0,'current_same_decoded_hex_variants':[],'reading_plan':'work/wutai-reading-plan-145.json','decision_notes':'work/wutai-temple-decision-notes-145.json','new_drafted':49,'output':str(dest),'published_region_valid_direct':466,'pending_region_valid_direct':263}
p['wutai_temple_review_145']={**c,'output':str(dest),'field_unique_after':8639,'field_percent_after':a['percent'],'acquisition_total_after':295,'decision_notes':'work/wutai-temple-decision-notes-145.json','cross_edition_comparison':'work/wutai-temple-cross-edition-comparison-145.json'}
p['outstanding_checks'].append('145 총본산49개 초안. 폭13 중 UTTMPIN2/14·20,UTTMPIN3/7 세곳 창초과 추정. 총본산/오강의탑 전체 명칭과 뇌신(雷迅)의 동일 물품 공식K직접 출전 미확인 잠정. 새 인코딩·실기 미검수. 뒤 고도201~246 원문46개는 문맥 독해만 했고 번역수에 미합산. 원문524현재478독해, 지역466/729·263미초안. 143시드5 확정 보류 유지.')
p['acquisition_wording']+=' 145번 뇌신·엘릭서2개를 손에 넣었다!로 맞춰 누적295개. 코르네오가 여자를 손에 넣었다는 인물 대사는 시스템 획득으로 세지 않음.'
p['next']='다차오 DATIAO_1~8의 추격·분기·코르네오와 턱스의 구조 장면을 원문·현재로 읽고 번역. 이어 오강의 탑148개와 관련 원본 전투 진형 확인. 전체 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고.'
p['next_evidence']='145 발행: 필드8639/13118=65.86%, 출력145·전투784튜토360유지획득295. 우타이25맵 직접466/729·263남음. 원문524/2761,현재478/2762독해. 기존144문서와22원본캐시불변. 지휘자 보고 미전송·디스크1전체 미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8655
notes=L('wutai-temple-decision-notes-145.json');notes.update(status='수동49개 검증·발행. 공식12행·부녀의 말투/외래어 농담/기도 반복·원문 대조. 고도 후반46개 원문 독해만 기록. 폭13 중3초과 추정.',output=str(dest),official_reference_rows=12)
dest.write_text(text,encoding='utf8');(w/'events-batch-145-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['wutai_temple_review_145']['output_sha256']=h
for n,o in [('wutai-reading-plan-145.json',plan),('wutai-temple-decision-notes-145.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-145-review.md').read_bytes()
save('events-batch-145-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':49,'unique_field_coverage':8639,'percent':a['percent'],'field_legacy_counter':8650,'per_output_display_row_sum':8655,'battle_rows_unchanged':784,'acquisition_total_after':295,'disc1_story_complete':False,'source_valid_read_region':524,'source_unread_region':2237,'current_cache_read_region':478,'current_cache_unread_region':2284,'region_direct_valid_drafted':466,'region_direct_valid_pending':263,'region_maps':25,'original_stored_slots':2761,'cache_rows':2762,'current_source_hex_refs_all3_equal':True,'prior143_Cid5_final_wording_hold_preserved':True,'later_Godo_46_JP_read_not_counted_as_translation':True,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('145 발행: 필드8639/13118=65.86%, 우타이466/729·263남음. 전투784유지·획득295. 기존144문서/22원본캐시불변·완료보고미전송')
