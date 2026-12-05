from pathlib import Path
from hashlib import sha256
import json,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-131-proposals.json');c=L('events-batch-131-checks.json');plan=L('rocket-reading-plan-131.json');prev=L('events-batch-130-publication-checks.json')
assert len(p['outputs'])==130 and a['translated_unique_ids']==7773 and a['published_field_row_counter']==7784 and a['per_output_display_row_sum']==7789 and a['battle_reviewed_rows']==755 and p['unique_field_coverage']==a
assert len(rows)==47 and c['stats']=={'edit':33,'keep':14,'ask_calls':1}and c['acquisition']==0 and c['ask_calls']==1 and len(c['width_warnings'])==14
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==47 and keys=={(m,i)for m,ids in plan['selected_batch131_ids'].items()for i in ids}
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert len(indexed)==a['source_unique_ids']and keys<=indexed
for r in rows:assert r['apply']is False and r['original_references']
def code(t):
 import re
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t or'').replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-131-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조47개','','현재 열은 디스크1 추출 스냅샷이다. 이번 본문은 세 디스크가 같다. `␠`는 줄 첫 공백이며 JSON에는 실제 공백을 보존했다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);check=' · '.join(r['checks']);ctl=code(' '.join(r['controls']))+(' · '+check if check else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 공식 대조9행','','명칭·인물 어휘·배경의 연결을 구별해 참고했다. 원작과 같은 사건의 대사 전문으로 그대로 이식한 행은 이번에 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-131.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인14곳','','원작의 줄·페이지·조사와 정식 이름을 줄이지 않았다. 기존 최소 창을 넘는 추정은7곳이다. 실제 글꼴·창 및 사용자 지정 긴 이름은 검수로 남긴다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
assert sum(x[2]>x[3]for x in c['width_warnings'])==7
body+=['','## 범위와 다음 장면','','이번47개로 로켓 지역의 유효 직접 참조449개 중96개의 초안을 작성했고353개는 이어 다룬다. 비어 있는 직접 참조2개는 별도 확인 중이다. 유효 원문195개·현재149개를 읽었으며, 저장 텍스트의 미독해는 원문4135개·현재4181개다. 지역 전체의4330개 저장 텍스트와 실제 호출되는449개 비어 있지 않은 문자열을 혼동하지 않는다. 상세 ID는 `work/rocket-reading-plan-131.json`에 남겼다.','','필드 고유ID 누적은7820/13118개(59.61%)다. 전투755개·튜토리얼360개·획득 문구278개는 이번 작업으로 늘지 않았다. 이 비율은 추출된 원본 스크립트 참조 ID의 세 디스크 합집합 기준이며, 미추출85개 필드·전투·UI 전체까지 포함한 완료율이 아니다. 디스크1 전체와 전체 번역은 아직 끝나지 않았다. 다음은 시에라가 시드의 원망을 감내하는 이유와 과거 발사 사건을 원문으로 연결해 이어 작성한다.']
text='\n'.join(body)+'\n';assert text.count('| **')==47;name='131-시드의-첫-자기소개와-좌절된-꿈.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch131_maps']:plan['maps'][m]['published_new_ids131']=sorted(i for n,i in keys if n==m)
plan.update(published_batch131=True,published_output_131=name,published_nonempty_direct=96,pending_nonempty_direct=353,pending_empty_direct=2)
a.update(translated_unique_ids=7820,percent=round(7820/a['source_unique_ids']*100,2),published_field_row_counter=7831,per_output_display_row_sum=7836);a['per_output'][name]=47;a['legacy_row_counter_note']='출력별 표시행 합계7836. 기존 누적7831은35번에서08번 재수록5행을 제외하며 고유ID7820과 구별한다.'
p['outputs'].append({'name':name,'description':'타이니뒤뜰24+로켓첫시드23=47(수정33유지14),ASK1/획득0.원문/hex/refs/current본문/이벤트스크립트3디스크동일.試作3회/돈3회복원·기술완성てしまう문맥교정·부모이름/함장·빌려달라대답2문장·주판계산/꿈·오레사마와거친자조·시에라비난은발화주장.캐트시납니데이교정/빈센트망농담유지/동료대안반응구별.공식9/현대곤가가첫비행8행·비교6·同話者다른소개/배경구별.crew1/4참조CID화자흐름·이름입력menu6/char8확인/ASK원형.폭14중7초과추정·축약없음.지역직접96/449·353남음/빈참조2별도·원문195현재149독해.필드7820=59.61%·전투755튜토360획득278유지.'})
p['rocket_preparation_131'].update(published=True,output=str(dest),new_drafted=47,published_region_valid_direct=96,pending_region_valid_direct=353)
p['rocket_first_cid_review_131']={**c,'output':str(dest),'field_unique_after':7820,'field_percent_after':a['percent'],'acquisition_total_unchanged':278,'script_evidence':'work/rocket-first-cid-script-evidence-131.json','cross_edition_comparison':'work/rocket-cross-edition-comparison-131.json'}
p['outstanding_checks'].append('131 첫시드47초안.폭14중7초과추정(RCKTIN2/7·9·14·16·17·21·24),조사/정식이름/원문줄축약없음.crew1/4의무표시발화9는CID장면호출→menu이름입력8→명시CID/10의원본근거로읽되실제모델/구동미검수.함장/시에라관련작정식전문확인남음.후기발사/턱스대치11개는이번첫만남과구별해후속작성.지역직접96/449초안·353남음/비어있는참조2미결.새글리프인코딩·실제창미검수.')
p['next']='시드의 집 RKTSID와 과거 로켓 발사 장면을 원본 진행도·화자와 함께 읽어,시에라의 자기책임과 시드의 원망을 번역한다.동료들의 비판과 차/팔머 장면도 이어 쓰며,후기의실제탱크사건을미리사실로추가하지않는다.모든구간을끝낸뒤에만지휘자에게완료보고한다.'
p['next_evidence']='131 첫시드47발행→필드7820/13118=59.61%,출력131·전투755/튜토360/획득278유지.로켓지역유효직접96/449초안·353남음/빈참조2별도.원문195현재149독해·새글리프/실기미검수.기존130산출물불변·전체완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==L('completion-report-request.json')and sum(a['per_output'].values())==7836
notes=L('rocket-first-cid-decision-notes-131.json');notes.update(status='47개 수동 초안 검증·발행.세디스크원문/현재·화자근거대조.폭14중7초과추정/실기미검수.',output=str(dest))
dest.write_text(text,encoding='utf8');(w/'events-batch-131-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_first_cid_review_131']['output_sha256']=h
for n,o in [('rocket-reading-plan-131.json',plan),('rocket-first-cid-decision-notes-131.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in caches.items())
assert dest.read_bytes()==(w/'events-batch-131-review.md').read_bytes()and p['unique_field_coverage']==a
report={'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':47,'unique_field_coverage':7820,'percent':a['percent'],'field_legacy_counter':7831,'per_output_display_row_sum':7836,'battle_rows_unchanged':755,'acquisition_total_unchanged':278,'disc1_story_complete':False,'source_valid_read_region':195,'source_unread_region':4135,'current_read_region':149,'current_unread_region':4181,'region_direct_valid_drafted':96,'region_direct_valid_pending':353,'empty_original_direct_pending':2,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True};save('events-batch-131-publication-checks.json',report)
print('발행',name,'고유필드7820=59.61%','기존130문서·추출캐시불변','전투755/획득278유지·완료보고미전송')
