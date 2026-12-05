from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-137-proposals.json');c=L('events-batch-137-checks.json');plan=L('rocket-reading-plan-137.json');prev=L('events-batch-136-publication-checks.json')
assert len(p['outputs'])==136 and p['unique_field_coverage']==a and a['translated_unique_ids']==8030 and a['per_output_display_row_sum']==8046 and a['published_field_row_counter']==8041 and a['battle_reviewed_rows']==784
assert len(rows)==79 and c['stats']=={'edit':60,'keep':19} and len(c['width_warnings'])==20 and sum(x[2]>x[3]for x in c['width_warnings'])==6
assert c['current_selected_text_all3_equal'] and len(c['current_decoded_equal_but_hex_variants'])==16 and len(a['reviewed_nontext_reference_locations'])==2
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];request=copy.deepcopy(p['completion_report_request'])
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={(m,i)for m,ids in plan['selected_batch137_ids'].items()for i in ids}and len(keys)==79 and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
comparison=L('rocket-cross-edition-comparison-137.json');assert comparison['raw_exact_record_count']==18 and comparison['raw_whole_exact_count']==0 and comparison['same_event_official_full_utterance_transplants']==0

def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-137-intro.md').read_text(encoding='utf8').rstrip(),'','## 번역 대조79개','','현재 열은 디스크1 스냅샷이다. 읽힌 본문은 세 디스크가 같지만 원시hex16위치는 달라 JSON에 별도 보존했다. ␠는 줄 첫 공백이며 JSON에는 실제 공백이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+(' · '+' · '.join(r['checks'])if r['checks']else'')
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조14행','','정식 명칭·말투·지식 설명의 어휘 근거다. 같은 사건의 대사 전문 이식으로 인정한 행은 없다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-137.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인20곳','','기존 최소 창을 넘는 추정은104·106·110·115·138·140의6곳이다.123·148은 추정상 창 폭과 같다. 문구·조사·이름을 줄이지 않고 실제 글꼴·창·사용자 지정 긴 이름으로 확인한다. 현재 글꼴에 따른 추정치이며 제안문의 게임 인코딩을 완료한 검수가 아니다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 장면','','이번79개로 로켓 지역 비어 있지 않은 직접 참조449개 중385개를 초안으로 작성했고64개가 남았다. 남은 문장도 문맥을 위해 읽었으며, 현재·원문 모두449개 독해를 마쳤다. 지역 저장 유효텍스트4330개 중 직접 참조 밖3881개는 아직 전문 독해하지 않았다. 빈 직접 참조2개는 동적 시계창 바탕으로 분류했고 초안 수에 포함하지 않았다. 다음은 마테리아룸 입력 장치35개와 산소통 구조·탈출 포드29개다.','','누적 필드 고유ID는8109/13118개(61.82%)다. 전투784개·튜토리얼360개·획득282개는 그대로다. 필드 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합 기준이며 미추출85개 필드·전투·UI를 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료다. 모든 구간 번역과 최종 대조 뒤에만 지휘자 채팅에 완료 보고한다.']
name='137-로켓-조종실의-과학과-우주를-향한-꿈.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==79
for m,ids in plan['selected_batch137_ids'].items():plan['maps'][m]['published_new_ids137']=ids
plan.update(published_batch137=True,published_output_137=name,published_nonempty_direct=385,pending_nonempty_direct=64)
a.update(translated_unique_ids=8109,percent=round(8109/13118*100,2),published_field_row_counter=8120,per_output_display_row_sum=8125);a['per_output'][name]=79;a['legacy_row_counter_note']='출력별 표시행 합계8125. 기존 누적8120은35번에서08번 재수록5행을 제외하며 고유ID8109와 구별한다.'
p['outputs'].append({'name':name,'description':'과거추가7+후기발사/우주72=79(수정60유지19),ASK0획득0.시드99→100자기수정/과학의인간적힘과직업·꿈/143자기성찰의불확실성,고대지식지혜와33회상어휘연결·古代種추가없음.정식휴지마테리아7실문/공식14행·raw본문후보18別사건/전문이식0.캐트어쩌죠2·시드자칭/너희2등의도반복/팔머우효우효와물결보존.현재본문3동일/hex16상이별도.시계빈2원본FF/STTIM/WSPCL/MES로비대사분류·번역수0.폭20중6초과추정·축약없음.지역385/449·64남음/원문현재449독해,필드8109=61.82%·전투784획득282유지.'})
p['rocket_preparation_137'].update(published=True,output=str(dest),new_drafted=79,published_region_valid_direct=385,pending_region_valid_direct=64)
p['rocket_cockpit_review_137']={**c,'output':str(dest),'field_unique_after':8109,'field_percent_after':a['percent'],'acquisition_total_unchanged':282,'decision_notes':'work/rocket-cockpit-decision-notes-137.json','script_evidence':'work/rocket-cockpit-flashback-addendum-evidence-137.json','cross_edition_comparison':'work/rocket-cross-edition-comparison-137.json'}
p['outstanding_checks'].append('137 조종실79초안:과거추가7/후기72구분.현재읽기3같음이나hex16변형보존.폭20중104/106/110/115/138/140기존창초과추정,123/148창과같음.조사·공식어휘·이름·줄축약없음.원시본문18후보모두별사건/전문이식0.고대から의지식지혜에고대種추가없음.시계빈2동적창으로원본명령분류·새번역0.새글리프·실기미검수.지역385/449·64남음,全449원문/현재독해·참조밖3881미독해.')
p['next']='로켓 마테리아룸의 입력 장치35개를 번역하고, 산소통8번의 사고와 시에라 구조·탈출포드29개를 이어 번역.불확실한 입력 힌트를 정답으로 고치지 않으며 시드와 시에라의 과거/현재 대사 연결과 호칭·사과·신뢰를 살림.전체 완료 후에만 지휘자 보고.'
p['next_evidence']='137 79발행→필드8109/13118=61.82%,출력137·전투784튜토360획득282유지.로켓직접385/449·64남음·빈2는비대사해결/번역수0.원문현재449독해·지역참조밖3881미독해.기존136문서·원본필드/전투캐시불변·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==request and sum(a['per_output'].values())==8125
notes=L('rocket-cockpit-decision-notes-137.json');notes.update(status='79개수동초안검증·발행.과거7/후기72구분·공식14행대조·시드의희망과자기성찰/회상어휘연결.현재hex16보존.폭20중6초과추정·실기미검수.',output=str(dest))
dest.write_text(text,encoding='utf8');(w/'events-batch-137-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_cockpit_review_137']['output_sha256']=h
for n,o in [('rocket-reading-plan-137.json',plan),('rocket-cockpit-decision-notes-137.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and dest.read_bytes()==(w/'events-batch-137-review.md').read_bytes()
save('events-batch-137-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':79,'unique_field_coverage':8109,'percent':a['percent'],'field_legacy_counter':8120,'per_output_display_row_sum':8125,'battle_rows_unchanged':784,'acquisition_total_unchanged':282,'disc1_story_complete':False,'source_valid_read_region':449,'source_unread_region':3881,'current_read_region':449,'current_unread_region':3881,'region_direct_valid_drafted':385,'region_direct_valid_pending':64,'empty_original_direct_pending':0,'resolved_nontext_clock_bases':2,'nontext_new_translation_count':0,'current_decoded_equal_but_hex_variant_locations':16,'completion_report_request_preserved':request,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('137발행 필드8109/13118=61.82%,지역385/449.전투784/획득282유지.기존136문서·原캐시불변·보고未送信')
