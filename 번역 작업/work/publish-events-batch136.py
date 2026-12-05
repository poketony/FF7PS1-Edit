from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-136-proposals.json');c=L('events-batch-136-checks.json');plan=L('rocket-reading-plan-136.json');prev=L('events-batch-135-publication-checks.json')
assert len(p['outputs'])==135 and p['unique_field_coverage']==a and a['translated_unique_ids']==7999 and a['per_output_display_row_sum']==8015 and a['published_field_row_counter']==8010 and a['battle_reviewed_rows']==784
assert len(rows)==31 and c['stats']=={'keep':10,'edit':21}and len(c['width_warnings'])==5 and sum(x[2]>x[3]for x in c['width_warnings'])==3 and len(c['current_variant_locations'])==4
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch136_ids'].items()for i in ids}and len(keys)==31 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
comparison=L('rocket-cross-edition-comparison-136.json');assert comparison['raw_exact_count']==1 and comparison['same_original_event_full_utterance_adopted']==0

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-136-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조31개','','현재 열은 디스크1 추출 스냅샷이다. 현재가 다른 네 위치의2·3 본문은 다음 표에 따로 실었고 JSON에 세 디스크 본문·바이트를 모두 보존했다. ␠는 줄 첫 공백이며 JSON에는 실제 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 현재 디스크별 변형4곳','','| 위치 | 디스크1 현재 추출 | 디스크2·3 현재 추출 | 제안 |','|---|---|---|---|']
for r in rows:
 if len(set(r['current_by_disc'].values()))==1:continue
 assert r['current_by_disc']['2']==r['current_by_disc']['3']
 body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['current_by_disc']['1']),code(r['current_by_disc']['2']),code(r['text'])])+' |')
body+=['','## 공식 대조8행','','같은 이름과 신음의 어휘 참고, 다른 화자의 비슷한 어구를 구별했다. 원작과 같은 사건의 대사 전문으로 인정한 행은 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-136.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인5곳','','기존 최소 창을 넘는 추정은 BAS1/70·TIN2/74·75의3곳이다. 문구·조사·이름을 줄이지 않고 실제 글꼴·창·사용자 지정 긴 이름으로 확인한다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 장면','','이번31개로 로켓 지역 유효 직접 참조449개 중306개를 초안으로 작성했고143개를 이어 다룬다. 빈 직접 참조2개는 별도 확인 중이다. 원문362개·현재306개를 읽었고 지역 저장 텍스트4330개 중 원문3968개·현재4024개는 아직 독해하지 않았다. 읽은 범위·미독해 ID·현재 변형은 `work/rocket-reading-plan-136.json`과 판단 메모에 남겼다.','','누적 필드 고유ID는8030/13118개(61.21%)다. 전투784개·튜토리얼360개·획득282개는 그대로다. 이 필드 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이며 미추출85개 필드·전투·UI까지 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 다음은 조종실의 휴지 마테리아·로켓 발사와 탈출, 산소통 구조 장면을 이어 확인한다. 모든 구간 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고한다.']
name='136-로켓-발사대의-대치와-선내-안내.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==31
for m,ids in plan['selected_batch136_ids'].items():plan['maps'][m]['published_new_ids136']=ids
plan.update(published_batch136=True,published_output_136=name,published_nonempty_direct=306,pending_nonempty_direct=143)
a.update(translated_unique_ids=8030,percent=round(8030/13118*100,2),published_field_row_counter=8041,per_output_display_row_sum=8046);a['per_output'][name]=31;a['legacy_row_counter_note']='출력별 표시행 합계8046. 기존 누적8041은35번에서08번 재수록5행을 제외하며 고유ID8030와 구별한다.'
p['outputs'].append({'name':name,'description':'발사대20+통로대치4+선내지도/시에라안내7=31(수정21유지10),ASK0/획득0.원문/hex/refs/이벤트스크립트9맵3동일·current4위치D1vsD2·3차이본문/hex보존.원문소유오레사마·71/73빌어먹을놈들때려쫓다반복·73누락욕복원·72기다림동사·75발사돼버리겠어·대장69반복·주민흥분2같은어구.루드과묵/임무선언/짧은익살·Cloud안됐네.공식8행·원시신음1別人크윽참고/동사건전문이식0·別レズリー/샘/排除어휘판단.참조ownercloud/line/CID와표시병사/시드/UI구분·메뉴버튼원형.덕트2동문·탈출포드명/시에라안내연결.폭5중3초과추정/축약없음.지역306/449·143남음/빈2·원문362현재306독해.필드8030=61.21%·전투784튜토360획득282유지.'})
p['rocket_preparation_136'].update(published=True,output=str(dest),new_drafted=31,published_region_valid_direct=306,pending_region_valid_direct=143)
p['rocket_platform_review_136']={**c,'output':str(dest),'field_unique_after':8030,'field_percent_after':a['percent'],'acquisition_total_unchanged':282,'decision_notes':'work/rocket-platform-decision-notes-136.json','script_evidence':'work/rocket-platform-script-evidence-136.json','cross_edition_comparison':'work/rocket-cross-edition-comparison-136.json'}
p['outstanding_checks'].append('136 발사대/선내31초안.현재4곳TIN1/4·TIN8/4덕트,TIN3/3선내통로·149시에라안내D1vsD2·3본문/hex보존.원문은3같고실제D1정상진행노출/화면오류검증아님.폭5중BAS1/70·TIN2/74·75기존창초과추정/조사/이름/줄축약없음.参照cloud/4の65警備兵/69隊長、line1~4の75CID、cid루틴10무표시UI구분.정식루드소개연결/8원시행·別人신음1채택은동사건판정아님.새글리프·실기미검수.지역306/449·143남음/빈2미결.')
p['next']='로켓 조종실의 휴지 마테리아·기술자/시드의 판단·팔머의 원격 발사와 탈출을 원문으로 이어 번역.로켓 내부 잠금 입력/시간 안내와 산소통 구조·탈출포드도 읽고 빈참조2를 원본으로 분류.모든 구간 최종 대조 뒤 지휘자에게만 완료 보고.'
p['next_evidence']='136 31발행→필드8030/13118=61.21%,출력136·전투784튜토360획득282유지.로켓직접306/449·143남음/빈2미결.원문362현재306독해.기존135문서·원본필드/전투캐시불변·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8046
notes=L('rocket-platform-decision-notes-136.json');notes.update(status='31개수동초안검증·발행.원문/현재변형4/원본참조화자/공식8행대조.폭5중3초과추정·실기미검수.',output=str(dest))
dest.write_text(text,encoding='utf8');(w/'events-batch-136-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_platform_review_136']['output_sha256']=h
for n,o in [('rocket-reading-plan-136.json',plan),('rocket-platform-decision-notes-136.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-136-review.md').read_bytes()
save('events-batch-136-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':31,'unique_field_coverage':8030,'percent':a['percent'],'field_legacy_counter':8041,'per_output_display_row_sum':8046,'battle_rows_unchanged':784,'acquisition_total_unchanged':282,'disc1_story_complete':False,'source_valid_read_region':362,'source_unread_region':3968,'current_read_region':306,'current_unread_region':4024,'region_direct_valid_drafted':306,'region_direct_valid_pending':143,'empty_original_direct_pending':2,'current_variant_locations':4,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('136발행 필드8030/13118=61.21%,지역306/449.전투784/획득282유지.기존135문서·원본캐시불변·완료보고미전송')
