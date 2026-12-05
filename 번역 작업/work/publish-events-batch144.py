
from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-144-proposals.json');c=L('events-batch-144-checks.json');plan=L('wutai-reading-plan-144.json');prev=L('events-batch-143-publication-checks.json')
assert len(p['outputs'])==143 and p['unique_field_coverage']==a and a['translated_unique_ids']==8545 and a['per_output_display_row_sum']==8561 and a['published_field_row_counter']==8556 and a['battle_reviewed_rows']==784
assert len(rows)==45 and c['stats']=={'edit':42,'keep':3,'acquisition':7}and c['held']==0 and len(c['width_warnings'])==17 and sum(x[2]>x[3]for x in c['width_warnings'])==6 and c['official_reference_rows_saved']==13
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch144_ids'].items()for i in ids}and len(keys)==45 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
assert c['source_controls_newlines_indent_trailing_spaces_english_numbers']and len(c['source_punctuation_human_exception'])==2

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-144-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조 45개','','현재 열은 디스크1 스냅샷이다. 디스크1의 현재 19는 빈 문자열이며, 디스크2·3의 전문은 JSON의 current_by_disc에 남겼다. 원문 주소·각 디스크 hex·창도 JSON에 각각 보존했다. ␠는 줄 첫 공백이고 JSON에는 실제 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조 13행','','인물 명칭·말버릇·선후배 관계와 같은 상호의 근거다. 현대의 야근 거절과 원작의 휴가 논쟁은 같은 문구·사건의 전문으로 채택하지 않았다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('wutai-pub-official-references-144.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인 17곳','','기존 최소 창을 넘는 추정은 UTAPB/7·9·11·14·15·21의 여섯 곳이다. 조사나 공식 이름을 줄이지 않고 검수 대상으로 남겼다. 특히 14는 디스크1 창이 238×57인 반면 디스크2·3은 짧은 인사에 맞춘 120×25다. 원본 두 페이지를 복원한 이번 제안은 디스크2·3의 창 폭과 높이를 함께 확인해야 한다. 대사를 줄여 한 줄 인사로 바꾸지 않았다. 실제 게임 인코딩·글꼴·창을 구동한 검수는 아니다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 구간','','이번 45개로 우타이 관련 25맵의 직접 참조 729개 중 417개에 초안을 작성했고 312개가 남았다. 원문은 사원·숨겨진 방의 문맥 확인을 포함해 458/2761개를 읽었으며 2303개는 아직 전문을 읽지 않았다. 현재 한글은 세 디스크의 429개 캐시 슬롯을 읽었고 2333개는 아직 전문을 읽지 않았다. 읽은 범위와 미독해 ID는 `work/wutai-reading-plan-144.json`에 있다.','','누적 필드 고유 ID는 8590/13118개(65.48%)다. 전투 784개·튜토리얼 360개는 유지했고 획득 문구는 7개를 더해 293개다. 이 비율은 추출된 원본 참조의 세 디스크 고유 ID 합집합 기준이며 미추출 85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 143번 시드 5의 원문 판단 보류도 유지한다. 이어 사원·코르네오 납치와 다차오 추격, 탑과 관련 전투를 확인한다. 모든 구간 번역과 최종 대조가 끝난 뒤 지정한 지휘자 채팅에 완료 보고한다.']
name='144-우타이-주점의-휴가와-턱스의-프로-의식.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==45
for m,ids in plan['selected_batch144_ids'].items():plan['maps'][m]['published_new_ids144']=ids
plan.update(published_batch144=True,published_output_144=name,published_nonempty_direct=417,pending_nonempty_direct=312)
a.update(translated_unique_ids=8590,percent=round(8590/13118*100,2),published_field_row_counter=8601,per_output_display_row_sum=8606);a['per_output'][name]=45;a['legacy_row_counter_note']='출력별 표시행 합계 8606. 기존 누적 8601은 35번에서 08번 재수록 5행을 제외하며 고유 ID 8590과 구별한다.'
p['outputs'].append({'name':name,'description':'우타이 주점 45개(수정42·유지3), ASK0·획득7. 이리나 적 반말/선배 존대·레노 휴가와 프로 기준·루드 동료 건배와 침묵. 원수와 친교는 구별. 병사 추격 대상 코르네오는 사원 원문 확인. 레노 인용형/이거지/자기 논평 기능별, 쉼표3·11 각1 생략 명시. 현재0공백/14단축/19디스크1빈슬롯은 원본·현재 파일을 읽어 캐시해시 확인. 정식13행·전체문장 이식0. 획득 손에 넣었다!7, 같은 물품명7은 공식 직접 출전 미확인 잠정. 폭17 중6초과·14 창 높이도 확인. 필드8590=65.48%, 지역417/729, 전투784유지, 획득293.'})
p['wutai_preparation_144']={'selected_draft_coordinates':45,'published':True,'manual_draft_written':True,'source_text_locations_read':458,'source_text_locations_unread':2303,'current_all3_cache_locations_read':429,'current_cache_unread':2333,'current_text_variant_count':3,'current_same_decoded_hex_variants':[],'reading_plan':'work/wutai-reading-plan-144.json','decision_notes':'work/wutai-pub-decision-notes-144.json','new_drafted':45,'output':str(dest),'published_region_valid_direct':417,'pending_region_valid_direct':312}
p['wutai_pub_review_144']={**c,'output':str(dest),'field_unique_after':8590,'field_percent_after':a['percent'],'acquisition_total_after':293,'decision_notes':'work/wutai-pub-decision-notes-144.json','cross_edition_comparison':'work/wutai-pub-cross-edition-comparison-144.json','source_current_disc_variant_evidence':'work/wutai-pub-disc-variant-source-check-144.json'}
p['outstanding_checks'].append('144 주점45개 초안. 폭17 중 UTAPB/7·9·11·14·15·21의6곳 창초과 추정. 14 디스크1창238×57/2·3창120×25로 원문 전문 복원 시 폭·높이 확인 필요. 19 디스크1현재 빈슬롯/2·3전문, 원본세디스크 전문을 파일로 확인. 새 인코딩·실기 미검수. 수신님의 비늘과 획득 물품명7의 같은 대상 공식 직접 근거 미확인 잠정. 원문458현재429독해, 지역417/729·312미초안. 143시드5 확정 보류 유지.')
p['acquisition_wording']+=' 144번 주점의 7개 보상 문구를 모두 손에 넣었다!로 맞춰 누적293개. 각 전체 물품명의 공식 출전 미확인 상태는 별도 유지.'
p['next']='사원 네 필드와 숨겨진 방의 고도·유피·코르네오 납치 전후를 원문·현재·분기로 읽고 번역. 이어 다차오 추격/오강의 탑과 원본 전투 진형620·621 등을 확인. 전체 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고.'
p['next_evidence']='144 발행: 필드8590/13118=65.48%, 출력144·전투784튜토360유지획득293. 우타이25맵 직접417/729·312남음. 원문458/2761, 현재429/2762독해. 기존143문서와22원본캐시불변. 지휘자 보고 미전송·디스크1전체 미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8606
notes=L('wutai-pub-decision-notes-144.json');notes.update(status='수동45개 검증·발행. 공식13행·미확정 물품명7·수신 전설·레노 말버릇 기능별. 원본/현재 필드 읽기 확인. 폭17 중6초과 추정, 14 높이도 검수 필요.',output=str(dest),official_reference_rows=13)
dest.write_text(text,encoding='utf8');(w/'events-batch-144-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['wutai_pub_review_144']['output_sha256']=h
for n,o in [('wutai-reading-plan-144.json',plan),('wutai-pub-decision-notes-144.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-144-review.md').read_bytes()
save('events-batch-144-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':45,'unique_field_coverage':8590,'percent':a['percent'],'field_legacy_counter':8601,'per_output_display_row_sum':8606,'battle_rows_unchanged':784,'acquisition_total_after':293,'disc1_story_complete':False,'source_valid_read_region':458,'source_unread_region':2303,'current_cache_read_region':429,'current_cache_unread_region':2333,'region_direct_valid_drafted':417,'region_direct_valid_pending':312,'region_maps':25,'original_stored_slots':2761,'cache_rows':2762,'current_text_variants':3,'current_same_decoded_hex_variants':[],'prior143_Cid5_final_wording_hold_preserved':True,'current_field_matches_source_cache_verified_readonly':True,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('144 발행: 필드8590/13118=65.48%, 우타이417/729·312남음. 전투784유지·획득293. 기존143문서/22원본캐시불변·완료보고미전송')
