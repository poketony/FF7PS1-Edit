from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-139-proposals.json');c=L('events-batch-139-checks.json');plan=L('rocket-reading-plan-139.json');prev=L('events-batch-138-publication-checks.json')
assert len(p['outputs'])==138 and p['unique_field_coverage']==a and a['translated_unique_ids']==8144 and a['per_output_display_row_sum']==8160 and a['published_field_row_counter']==8155 and a['battle_reviewed_rows']==784
assert len(rows)==29 and c['stats']=={'edit':21,'keep':8} and len(c['width_warnings'])==5 and sum(x[2]>x[3]for x in c['width_warnings'])==4
assert c['current_selected_text_all3_equal']and len(c['current_same_decoded_hex_variants'])==3 and len(a['reviewed_nontext_reference_locations'])==2
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch139_ids'].items()for i in ids}and len(keys)==29 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
comparison=L('rocket-cross-edition-comparison-139.json');assert comparison['raw_exact_record_count']==0 and comparison['same_event_official_full_utterance_transplants']==0
regional=[]
for m,info in plan['maps'].items():
 done=set(info.get('published_before130_ids',[]))
 for k,v in info.items():
  if k.startswith('published_new_ids'):done.update(v)
 done.update(plan['selected_batch139_ids'].get(m,[]));wanted=set(info['direct_nonempty_ids']);assert done==wanted,m
 regional.append({'field':m,'source_direct_nonempty_ids':sorted(wanted),'drafted_unique_ids':sorted(done),'count':len(wanted),'missing':[]})
assert sum(r['count']for r in regional)==449 and len(regional)==21

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-139-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조29개','','현재 열은 디스크1 스냅샷이다. 읽힌 한글은 세 디스크가 같지만3위치의hex는 달라 JSON에 별도 보존했다. ␠는 줄 첫 공백이며 JSON에는 실제 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조4행','','다른 인물·사건의 거친 사과 어휘를 참고한 행이다.원작すまねぇ와 현대すまねえ의 차이도 보존했다. 같은 사건의 전문 이식은0건이다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-139.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인5곳','','기존 최소 창을 넘는 추정은TIN6/206·209·210과TIN7/154의4곳이며, TIN6/193도 여유가 작다. 명칭·조사·줄을 줄이지 않고 실제 글꼴·창에서 확인한다. 새 문구의 게임 인코딩·실기 검수는 하지 않았다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 로켓 지역 직접 참조 대조','','| 맵 | 비어 있지 않은 원본 직접 참조 | 초안 고유ID | 남은 개수 |','|---|---:|---:|---:|']
for r in regional:body.append(f"| {r['field']} | {r['count']} | {r['count']} | 0 |")
body+=['','21개 맵449개 문구와 빈 동적 시계창2개를 각각 대조했다. 실제 일반 진행에서 모든 대사를 본 검수는 아니다. 원문·현재449개는 읽었고, 지역 저장 유효텍스트4330개 중 참조 밖3881개는 아직 전문을 읽지 않았다. 읽은 범위와 미확인 범위를 구별해 기록했다.','','누적 필드 고유ID는8173/13118개(62.30%)다. 전투784개·튜토리얼360개·획득283개는 유지했다. 이 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이며, 미추출85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 로켓 지역 이후의 전체 미번역 목록을 이어 확인한다. 모든 구간 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고한다.']
name='139-산소통-사고와-탈출-포드의-신뢰.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==29
for m,ids in plan['selected_batch139_ids'].items():plan['maps'][m]['published_new_ids139']=ids
plan.update(published_batch139=True,published_output_139=name,published_nonempty_direct=449,pending_nonempty_direct=0,regional_direct_prose_drafts_complete=True,regional_nontext_bases_reviewed=2)
a.update(translated_unique_ids=8173,percent=round(8173/13118*100,2),published_field_row_counter=8184,per_output_display_row_sum=8189);a['per_output'][name]=29;a['legacy_row_counter_note']='출력별 표시행 합계8189. 기존 누적8184는35번에서08번 재수록5행을 제외하며 고유ID8173와 구별한다.'
p['outputs'].append({'name':name,'description':'산소통구조21+탈출포드8=29(수정21유지8),ASK0획득0.시드8번산소통명사2회/과거검사오판인정·195시에라신경쓰지말라대응·211클라우드대상원본호출순서확인/바보2의도반복·204천하의멍청아강조사전참고·212사과前대기2보존.시에라후기일본어평서/이름호명→반말6발화,구조/포드분리주도·자신의점검→시드안심→시에라감사응답주체확인.캐트어어쩌죠/유피힘으로는/빈센트군중복교정.현재본문3같음/hex3변형별도,공식사과4別事件·표기差/원시전문후보0.폭5중4초과추정/축약없음.지역21맵449/449직접초안+시계2비대사확인·참조밖3881미독해.필드8173=62.30%전투784획득283유지.'})
p['rocket_preparation_139'].update(published=True,output=str(dest),new_drafted=29,published_region_valid_direct=449,pending_region_valid_direct=0)
p['rocket_rescue_review_139']={**c,'output':str(dest),'field_unique_after':8173,'field_percent_after':a['percent'],'acquisition_total_unchanged':283,'decision_notes':'work/rocket-rescue-decision-notes-139.json','script_evidence':'work/rocket-rescue-script-evidence-139.json','cross_edition_comparison':'work/rocket-cross-edition-comparison-139.json'}
p['outstanding_checks'].append('139 구조/포드29초안.폭5中TIN6/206·209·210,TIN7/154의4초과추정/193근접·축약없음.후기시에라の平叙語尾/名前呼びを한국어반말로연결/원문근거기록.211수신클라우드/157화자시에라·원본응답검증,212사과범위과대해석없음.현재읽기3같음/hex3변형보존.시에라명공식관련작품동일인물한국어직접근거미확인.새글리프·실기미검수.로켓21맵449/449직접초안·빈시계2비대사분류완료·참조밖3881미독해.')
p['rocket_region_direct_reference_audit_139']={'maps':21,'direct_reference_total':451,'nonempty_prose_drafted':449,'missing_prose':0,'resolved_empty_clock_bases':2,'unreferenced_valid_stored_texts_not_human_read':3881,'audit':'work/rocket-region-direct-reference-audit-139.json','does_not_mean_disc1_or_whole_task_complete':True}
p['next']='로켓지역449개직접대사초안과빈시계2분류를마침.전체고유ID미번역목록과미추출필드목록을읽어다음지역작업을이어감.시에라등잠정고유명사는공식관련작품의직접한국어근거를계속찾고전체최종대조때판단.모든구간번역과최종대조뒤에만지휘자보고.'
p['next_evidence']='139 29발행→필드8173/13118=62.30%,출력139·전투784튜토360획득283유지.로켓21맵449/449직접초안·빈2비대사분류/번역수0.원문현재449독해·참조밖3881미독해.기존138문서·원본캐시불변·완료보고pending·디스크1전체미완료·目標active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8189
notes=L('rocket-rescue-decision-notes-139.json');notes.update(status='29개수동초안검증·발행.시에라말투전환/산소통반복/시드오판인정과신뢰/응답순서와수신확인.현재hex3변형보존.폭5중4초과추정·실기미검수.',output=str(dest))
dest.write_text(text,encoding='utf8');(w/'events-batch-139-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_rescue_review_139']['output_sha256']=h
for n,o in [('rocket-reading-plan-139.json',plan),('rocket-rescue-decision-notes-139.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-139-review.md').read_bytes()
save('rocket-region-direct-reference-audit-139.json',{'maps':regional,'direct_nonempty_unique':449,'missing_prose_ids':[],'resolved_nontext_bases':a['reviewed_nontext_reference_locations'],'direct_reference_total':451,'source_and_current_read':449,'stored_valid_texts':4330,'unreferenced_stored_valid_texts_unread':3881,'ordinary_runtime_exposure_checked':False,'disc1_or_whole_translation_complete':False,'no_build_or_execution':True})
save('events-batch-139-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':29,'unique_field_coverage':8173,'percent':a['percent'],'field_legacy_counter':8184,'per_output_display_row_sum':8189,'battle_rows_unchanged':784,'acquisition_total_unchanged':283,'disc1_story_complete':False,'source_valid_read_region':449,'source_unread_region':3881,'current_read_region':449,'current_unread_region':3881,'region_direct_valid_drafted':449,'region_direct_valid_pending':0,'region_maps':21,'empty_original_direct_pending':0,'resolved_nontext_clock_bases':2,'current_text_variant_locations':0,'current_same_decoded_hex_variants':c['current_same_decoded_hex_variants'],'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('139발행:필드8173/13118=62.30%,로켓449/449문구+비대사시계2.전투784획득283유지.기존138출력/원본캐시불변·보고미전송')
