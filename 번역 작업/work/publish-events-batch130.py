from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-130-proposals.json');c=L('events-batch-130-checks.json');plan=L('rocket-reading-plan-130.json');prev=L('nibel-battle-publication-checks-129.json')
assert len(p['outputs'])==129 and a['translated_unique_ids']==7724 and a['published_field_row_counter']==7735 and a['per_output_display_row_sum']==7740 and a['battle_reviewed_rows']==755 and p['unique_field_coverage']==a
assert len(rows)==49 and c['stats']=={'keep':13,'acquisition':2,'edit':36,'ask_calls':4}and c['acquisition']==2 and c['ask_calls']==4 and len(c['width_warnings'])==18
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes_unchanged'].items())and sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_names=[f'events-extraction-rocket-disc{d}.json'for d in [1,2,3]]+[f'rocket-{kind}-disc{d}-130.json'for kind in ['topology','event-scripts']for d in [1,2,3]];caches={n:sha256((w/n).read_bytes()).hexdigest()for n in cache_names}
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==49
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert len(indexed)==a['source_unique_ids']and keys<=indexed
assert not any(r['field'].startswith(('RCKT','RKT'))for f in w.glob('*proposals*.json')if f.name!='events-batch-130-proposals.json'for r in (json.loads(f.read_text(encoding='utf-8-sig'))if isinstance(json.loads(f.read_text(encoding='utf-8-sig')),list)else[])if isinstance(r,dict)and'field'in r)
for r in rows:assert r['apply']is False and r['original_references']
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t or'').replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-130-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조49개','','현재 열은 디스크1의 추출 스냅샷이며 세 디스크의 이번 본문은 같다. `␠`는 줄 첫 공백이고 JSON에는 실제 공백을 보존했다. 같은 ID의 여러 호출은 하나로 센다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);checks=' · '.join(r['checks']);ctl=code(' '.join(r['controls']))+(' · '+checks if checks else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 공식 대조11행','','같은 명칭·인물 말투·배경의 연결과 같은 사건의 대사 전문을 구별한다. 정식 한국어를 원작의 동일 대사로 그대로 이식한 행은 이번에 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-130.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인18곳','','원작의 줄·페이지와 조사, 공식 명칭을 유지했다. 실제 기존 창을 넘는 추정은7곳이며, 나머지는 여유가 적은 곳이다. 실제 화면·사용자 지정 긴 이름은 별도 검수다.','','| 위치 | 제안px | 기존 최소 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,current in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {current} |')
assert sum(q[2]>q[3]for q in c['width_warnings'])==7
body+=['','## 읽은 범위와 다음 구간','','| 지도 | 유효 저장 | 원문 독해 | 현재 세 디스크 독해 | 이번 초안 | 원문 미독해 |','|---|---:|---:|---:|---:|---:|']
for m,v in plan['maps'].items():body.append(f"| {m} | {len(v['valid_text_ids'])} | {len(v['source_read_ids'])} | {len(v['current_all3_read_ids'])} | {sum(n==m for n,i in keys)} | {len(v['source_unread_valid_ids'])} |")
body+=['','원문195개·현재102개를 읽었다. 미독해 목록은 `work/rocket-reading-plan-130.json`에 남겼다. 유효한 직접 참조449개 중49개의 초안을 썼고400개는 이어 작성한다. 비어 있는 직접 참조2개는 별도 확인 중이다. 저장4330개의 미독해 숫자를 미번역 이벤트 숫자로 바꾸어 설명하지 않는다.','','이번49개를 더한 필드 고유ID는7773/13118개(59.25%)다. 전투755개·튜토리얼360개는 그대로이며 획득 문구는278개다. 필드 비율은 추출된 원본 스크립트 참조 ID의 세 디스크 합집합에 대한 수치다. 원래 추출하지 못한85개 필드와 전투·UI 전체를 포함한 진행률은 아니다. 디스크1 전체와 모든 구간의 번역은 아직 끝나지 않았다. 다음은 뒤뜰의 시에라·동료들의 반응·시드의 첫 자기소개와 꿈을 이어 검토한다.']
text='\n'.join(body)+'\n';assert text.count('| **')==49;name='130-로켓마을의-주민과-사라진-로켓.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch130_maps']:plan['maps'][m]['published_new_ids130']=sorted(i for n,i in keys if n==m)
plan.update(published_batch130=True,published_output_130=name,published_nonempty_direct=49,pending_nonempty_direct=400,pending_empty_direct=2)
a.update(translated_unique_ids=7773,percent=round(7773/a['source_unique_ids']*100,2),published_field_row_counter=7784,per_output_display_row_sum=7789);a['per_output'][name]=49;a['legacy_row_counter_note']='출력별 표시행 합계7789. 기존 누적7784는35번에서08번 재수록5행을 제외하며 고유ID7773과 구별한다.'
p['outputs'].append({'name':name,'description':'로켓마을 RCKT/RCKT2 직접49(수정36/유지13),획득2/ASK3행4호출·원문/hex/refs/current본문3디스크동일.84/85/맵명0의JP·hex·KO동일연결/주겠네→기쁘겠구먼/시드기대좌절·우주/하늘대구·루퍼스의회사은혜·노인로켓애착과새취미.공식11행·현대Cid42행·비교6/おやおや원시본문동일하지만산토별개사건제외.팔머·브롱코·휴지마테리아공식·시에라/함장/무기명잠정.폭18중7초과추정·문구축약없음.21맵4332추출/4330유효·451직접중빈참조2미결·원문195현재102독해/유효직접400남음.필드7773=59.25%,전투755튜토360획득278.'})
p['rocket_preparation_130'].update(published=True,output=str(dest),new_drafted=49,pending_valid_direct=400,pending_empty_direct=2)
p['rocket_town_review_130']={**c,'output':str(dest),'field_unique_after':7773,'field_percent_after':a['percent'],'acquisition_total_after':278,'comparison_file':'work/rocket-cross-edition-comparison-130.json','script_evidence':'work/rocket-context-script-evidence-130.json'}
p['outstanding_checks'].append('130 로켓마을49초안·21맵유효직접400남음/빈원문참조RCKTIN4/71·RCKTIN5/71별도미결.원문195현재102만독해.무츠노카미요시유키/비너스고스펠·시에라·함장전문공식직접표기미확인잠정.폭18중7창초과추정;특히무기획득223/창181.조사·정식명칭·원작줄을줄이지않음.새글리프연결/선택지실기·원작진행도별도달성은미검수.코드·영어·숫자·원문부호보존,기체이름내부점만정식한국어어절표기예외기록.')
p['next']='로켓마을 뒤뜰의 시에라·동료 첫 반응과 로켓 내부 시드의 자기소개·실패한 꿈을 이어 작성한다.정식 표기 미확인인 이름은 잠정 표시하고 실제 일본어 어구·화자·상대·사건을 대조한다.모든 구간이 끝날 때까지 계속하며 최종 대조 완료 뒤에만 지휘자 채팅에 완료 보고한다.'
p['next_evidence']='130 로켓마을49발행→고유필드7773/13118=59.25%,출력130·전투755/튜토360/획득278.21맵4330유효중원문195현재102독해·직접49/449초안·400남음/빈참조2별도.기존129산출물불변·전체완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==L('completion-report-request.json')and sum(a['per_output'].values())==7789
# Review artifacts only. No Pipeline, ROM or patch mutation.
dest.write_text(text,encoding='utf8');(w/'events-batch-130-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_town_review_130']['output_sha256']=h
for n,o in [('rocket-reading-plan-130.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
assert dest.read_bytes()==(w/'events-batch-130-review.md').read_bytes()and p['unique_field_coverage']==a
report={'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':49,'unique_field_coverage':7773,'percent':a['percent'],'field_legacy_counter':7784,'per_output_display_row_sum':7789,'battle_rows_unchanged':755,'acquisition_total':278,'disc1_story_complete':False,'source_valid_read_region':195,'source_unread_region':4135,'current_read_region':102,'current_unread_region':4228,'region_direct_valid_drafted':49,'region_direct_valid_pending':400,'empty_original_direct_pending':2,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True};save('events-batch-130-publication-checks.json',report)
print('발행',name,'고유필드7773=59.25%','전투755유지/획득278','기존129문서불변·완료보고미전송')
