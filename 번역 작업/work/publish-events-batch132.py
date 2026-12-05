from pathlib import Path
from hashlib import sha256
import json,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-132-proposals.json');c=L('events-batch-132-checks.json');plan=L('rocket-reading-plan-132.json');prev=L('events-batch-131-publication-checks.json')
assert len(p['outputs'])==131 and a['translated_unique_ids']==7820 and a['published_field_row_counter']==7831 and a['per_output_display_row_sum']==7836 and a['battle_reviewed_rows']==755 and p['unique_field_coverage']==a
assert len(rows)==89 and c['stats']=={'edit':68,'keep':21,'acquisition':1}and c['acquisition']==1 and c['ask_calls']==0 and len(c['width_warnings'])==23
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==89 and keys=={(m,i)for m,ids in plan['selected_batch132_ids'].items()for i in ids}
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert len(indexed)==a['source_unique_ids']and keys<=indexed
for r in rows:assert r['apply']is False and r['original_references']
comparison=L('rocket-cross-edition-comparison-132.json');assert comparison['raw_body_exact_record_count']==21 and comparison['whole_exact_count']==0 and comparison['same_event_full_utterance_official_transplants']==0

def code(t):
 import re
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t or'').replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-132-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조89개','','현재 열은 디스크1 추출 스냅샷이다. 이번 선택 본문은 세 디스크가 같다. `␠`는 줄 첫 공백이며 JSON에는 실제 공백을 보존했다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);check=' · '.join(r['checks']);ctl=code(' '.join(r['controls']))+(' · '+check if check else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 공식 대조9행','','전체 문장 이식과 명칭·인물 어휘의 참고를 구분했다. 같은 사건에 대응하는 정식 대사 전문을 그대로 이식한 행은 이번에 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-132.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인23곳','','조사·원작의 줄·정식 이름을 줄이지 않았다. 기존 최소 창을 넘는 추정은8곳이다. 실제 글꼴·창 및 사용자 지정 긴 이름은 검수로 남긴다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
assert sum(x[2]>x[3]for x in c['width_warnings'])==8
body+=['','## 범위와 다음 장면','','이번89개로 로켓 지역의 유효 직접 참조449개 중185개의 초안을 작성했고264개는 이어 다룬다. 비어 있는 직접 참조2개는 별도 확인 중이다. 유효 원문248개·현재188개를 읽었으며, 저장 텍스트의 미독해는 원문4082개·현재4142개다. 지역의4330개 저장 텍스트와 실제 호출되는449개 비어 있지 않은 문자열을 혼동하지 않는다. 상세 ID는 `work/rocket-reading-plan-132.json`에 남겼다.','','필드 고유ID 누적은7909/13118개(60.29%)다. 전투755개·튜토리얼360개는 이번 작업으로 늘지 않았고, 획득 문구는1개를 더해279개다. 이 비율은 추출된 원본 스크립트 참조 ID의 세 디스크 합집합 기준이며, 미추출85개 필드·전투·UI 전체까지 포함한 완료율이 아니다. 디스크1 전체와 전체 번역은 아직 끝나지 않았다. 다음은 루퍼스의 요구·팔머 전투·타이니 브롱코 탈출과, 지역의 상점·여관·후기 로켓 장면을 이어 다룬다.','','BLACKBGB 공통 UI0–2는27번에서 보류된 별도 과제로 최종 대조 목록에 남아 있다. 이번 회상 영상 분기에 메시지가 없다는 사실로 공통 UI 전체를 검토 완료 처리하지 않았다. RCKTIN8/4 ダクト의 현재 한글은 디스크1 고크트,2·3 덕트라는 추출 차이가 있어 지도명 후속 검토에 기록했다. 이번89개에는 포함하지 않았다.']
text='\n'.join(body)+'\n';assert text.count('| **')==89;name='132-시에라의-설명과-멈춘-로켓-발사.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch132_maps']:plan['maps'][m]['published_new_ids132']=sorted(i for n,i in keys if n==m)
plan.update(published_batch132=True,published_output_132=name,published_nonempty_direct=185,pending_nonempty_direct=264,pending_empty_direct=2)
a.update(translated_unique_ids=7909,percent=round(7909/a['source_unique_ids']*100,2),published_field_row_counter=7920,per_output_display_row_sum=7925);a['per_output'][name]=89;a['legacy_row_counter_note']='출력별 표시행 합계7925. 기존 누적7920은35번에서08번 재수록5행을 제외하며 고유ID7909와 구별한다.'
p['outputs'].append({'name':name,'description':'시에라의집53+과거엔진실14+통로정비사7+조종실15=89(수정68유지21),획득1/ASK0.원문/hex/refs/current3디스크동일.늘/하지만/조금만더/죽는다고/모두정상반복연결·Cloud149배려명료·티파상대별호칭·캐트시지역말투교정.시에라자책과시드원망은발화주장·발사정지와계획축소단계·정비사우리꿈/감사·점검7완료8남음·후기21JP문맥독해.공식9/원시구간후보21전문0/동사건이식0·팔머돼지기름/라드판본차이·이름/함장/드릴암잠정.원본회상경로와영상분기메시지없음확인·영상/실기미검수.폭23중8초과추정·표현장음1/6원형.지역직접185/449·264남음/빈2별도·필드7909=60.29%·전투755튜토360유지/획득279.'})
p['rocket_preparation_132'].update(published=True,output=str(dest),new_drafted=89,published_region_valid_direct=185,pending_region_valid_direct=264)
p['rocket_shera_review_132']={**c,'output':str(dest),'field_unique_after':7909,'field_percent_after':a['percent'],'acquisition_total_after':279,'script_evidence':'work/rocket-shera-script-route-evidence-132.json','cross_edition_comparison':'work/rocket-cross-edition-comparison-132.json'}
p['outstanding_checks'].append('132 시에라와발사89초안.폭23중8초과추정(RKTSID143·152·173/RCKTIN6 43·46/RCKTIN5 41·53·57),조사/정식어휘/줄축약없음.表現長音RKTSID174ー1/RCKTIN5 57ー6원형·읽기/글꼴검수남음.시에라/함장/드릴암같은대상정식관련작직접근거미확보.원시구간21후보는4일반어구의다른장면·동사건정식전문이식0.지역직접185/449초안·264남음/빈참조2미결.현재ダクト지도명D1고크트/D2·3덕트차이별도후속.새글리프/실기미검수.')
p['next']='루퍼스의타이니브롱코요구와팔머/탈출후비행기장면을원문으로이어번역.로켓지역상점·여관·후기재발사/산소통장면도뒤이어처리.현재추출과원본각디스크차이를보존하고모든구간최종대조후에만지휘자에게완료보고.'
p['next_evidence']='132 89발행→필드7909/13118=60.29%,출력132·전투755/튜토360유지·획득279.지역직접185/449초안·264남음/빈2별도.원문248현재188독해·실기/새글리프미검수.기존131산출물불변·완료보고pending·디스크1전체미완료·목표active.'
p['acquisition_wording']+=' 132번 드릴 암 획득1개를 더해 누적279개.手にいれた!는 손에 넣었다!로 통일하고 이름은 같은 대상의 정식 한국어 직접 확인을 남겼다.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==L('completion-report-request.json')and sum(a['per_output'].values())==7925
notes=L('rocket-shera-decision-notes-132.json');notes.update(status='89개 수동 초안 검증·발행.세 디스크 원문/현재·회상 경로·공식 후보 구간 대조.폭23중8초과추정/실기미검수.',output=str(dest),cross_edition_comparison='work/rocket-cross-edition-comparison-132.json')
dest.write_text(text,encoding='utf8');(w/'events-batch-132-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_shera_review_132']['output_sha256']=h
for n,o in [('rocket-reading-plan-132.json',plan),('rocket-shera-decision-notes-132.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in caches.items())
assert dest.read_bytes()==(w/'events-batch-132-review.md').read_bytes()and p['unique_field_coverage']==a
report={'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':89,'unique_field_coverage':7909,'percent':a['percent'],'field_legacy_counter':7920,'per_output_display_row_sum':7925,'battle_rows_unchanged':755,'acquisition_total_after':279,'disc1_story_complete':False,'source_valid_read_region':248,'source_unread_region':4082,'current_read_region':188,'current_unread_region':4142,'region_direct_valid_drafted':185,'region_direct_valid_pending':264,'empty_original_direct_pending':2,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True};save('events-batch-132-publication-checks.json',report)
print('발행',name,'고유필드7909=60.29%','기존131문서·추출캐시불변','전투755유지/획득279·완료보고미전송')
