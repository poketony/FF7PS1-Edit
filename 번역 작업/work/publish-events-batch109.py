from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-109-proposals.json');c=load('events-batch-109-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-109.json')
assert len(p['outputs'])==108 and a['translated_unique_ids']==6903 and a['published_field_row_counter']==6914 and a['per_output_display_row_sum']==6919
assert len(rows)==32 and c['stats']=={'keep':12,'edit':20}and len(c['width_warnings'])==8
assert plan['current_human_read_slots']==332 and plan['published_direct']==290 and plan['remaining_direct']==159
assert c['current_region_slots_read']==332 and c['newly_read_region_slots']==0
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==32 and all(r['apply']is False for r in rows)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<109:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d][r['field']][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key],(r['field'],d,key)
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']
assert [r['string_id']for r,q in zip(ds[0]['SETO1.DAT'],ds[1]['SETO1.DAT'])if r['patched_hex']!=q['patched_hex']]==[11]
lookup={r['string_id']:r for r in rows};ref={r['id']:r for r in load('cosmo-official-references-109.json')}
assert lookup[17]['text']=='부겐하겐\n「'+ref['$C2910_MAIN_7700_1600_00_bgh']['kr_text']+'」'
assert ref['$C2910_MAIN_7700_3100_00_red']['kr_text']in lookup[29]['text']
assert lookup[6]['text'].count('계속')==2 and lookup[7]['text'].count('계속')==2 and lookup[27]['text'].count('끝까지 지켜')==2
assert '별의 일원, 아니, 별의 일부'in lookup[19]['text']and '충분히'in lookup[26]['text']
assert lookup[24]['text'].count('부겐하겐')==2 and lookup[27]['text'].count('{RED XIII}')==2
assert len(c['punctuation_exceptions'])==3 and len(c['numeric_display_exceptions'])==4
comparison=load('cosmo-seto-cross-edition-comparison-109.json');assert len(comparison['cases'])==3 and comparison['normalization_as_sole_evidence']is False
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-109-intro.md').read_text('utf-8').rstrip(),'','## SETO1.DAT · 디스크1~3 저장본','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','같은 구절·호칭과 실제 문장이 바뀐 장면의 참고를 구별한다. 원시 부호·공백·태그를 그대로 보인다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 구절별 판본 차이 확인','','[원시 비교 기록](../work/cosmo-seto-cross-edition-comparison-109.json)에 일본어의 실제 차이·화자·상대·사건을 남겼다. 이 표를 정규화 점수의 일치라고 읽지 않는다.','','| 원작 ID | 원작 구절 | 현대 일본어 | 정식 한국어 | 판단 |','|---|---|---|---|---|']
for e in comparison['cases']:
 q=e['modern_row'];body.append('| '+' | '.join([str(e['original_location'][1]),code(e['original_japanese_segment']),code(q['jp_text']),code(q['kr_text']),e['difference']])+' |')
body+=['','## 현재 디스크별 바이트 차이','','현재 한글 문구와 창 정보는 같지만11의 바이트는 디스크1과2/3이 다르다. 각 디스크의 원시값은 제안 JSON에 보존했다.','','## 표시 폭 확인 항목','','기본 이름 기준 추정이며 실제 글리프·표시는 별도 확인이 필요하다. 공식 구절과 조사·의도된 반복을 폭 때문에 줄이지 않았다.','','| ID | 제안px | 세 디스크 최소 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {i} | {v} | {win} | {cur} |')
body+=['','## 작업 상태','','사용자 요청에 따라 이 파일을 마무리한 뒤 일시정지한다. 다음 구간의 신규 번역·추출은 시작하지 않았다. ROM 빌드나 게임 실행은 하지 않았다.','']
text='\n'.join(body)+'\n';assert text.count('| **')==32
name='109-세토의-벽과-나나키의-다짐.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=322,remaining_direct=127,published_output=name);plan['publications']['109']={'direct':32,'maps':['SETO1.DAT']};plan['maps']['SETO1.DAT']['published_batch']=109
count=a['translated_unique_ids']+32;assert count==6935
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=6946,per_output_display_row_sum=6951)
a['per_output'][name]=32;a['legacy_row_counter_note']='출력별 표시행 합계6951. 기존 누적6946는35번에서08번 재수록5행을 제외하며 고유ID6935과 구별한다.'
p['outputs'].append({'name':name,'description':'세토의벽32(수정20·유지12)·보류0·획득0. 전사의평판/행동과계속·석화양보/현재지킴·부겐개인회의→자기반문/별의일원→일부·충분히산수용·할아버지생존/끝까지지켜보고귀환보고약속·이름/미완보존. 공식19원시행/배경102읽음·듣거라나나키와전사선언직접대조·일본어구절별부호차이3건/실제문장차이구별·103같은구절연결. 제어/반복이름표보존·사람수표시예외4·쉼표생략2/호격보충1·현재문구/창동일/11바이트변형·폭8. 코스모322/449·현재332읽음137미독해·고유필드6935=52.87%·전투628튜토360획득246.사용자요청에따라여기서일시정지.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_109']=plan
p['cosmo_seto_review_109']={'direct_reviewed':32,'stats':c['stats'],'held_ids':[],'original_and_current_text_all3_equal':True,'current_byte_variant_ids':[11],'current_windows_all3_equal':True,'raw_official_rows_used':19,'background_official_rows_read':102,'width_flags':8,'callback_103_phrase_verified':True,'cross_edition_comparison_record':'work/cosmo-seto-cross-edition-comparison-109.json','punctuation_exceptions':c['punctuation_exceptions'],'numeric_display_exceptions':c['numeric_display_exceptions'],'current_slots_reread_this_batch':32,'newly_read_region_slots':0,'region_current_read_total':332,'region_current_unread_slots':137,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['outstanding_checks'].append('109 SETO1/7·11·12·18·22·25·27·29 표시폭8곳·새글리프/실제표시미확인. 사람수표시4·쉼표생략2/호격보충1별도기록. 일본어부호차이구절과정식한글적용근거확인.원작운명/행동고민을현대의다른고백과혼동하지않음.')
p['next']='사용자 요청에 따라109번 파일 뒤 일시정지. 재개하면 코스모의 남은127직접대사와 동굴 활성조우·전투 문구를 검토하고 실제 니블헤임 재방문 등 디스크1 후반·전체후반·선택분기·전투·UI를 이어 간다.'
p['next_evidence']='109번32발행→고유필드6935/13118=52.87%.출력109·전투628·튜토360·획득246.코스모26맵449직접/322초안·127남음.현재332독해·137미독해.109폭8·글리프/실기미확인.디스크1전체미완료.사용자요청으로109마무리뒤일시정지.'
p['user_pause_after_current_file']={'requested':True,'finished_output':name,'status':'현재 파일 저장·검증 뒤 일시정지','new_section_started_after_request':False,'resume_scope_unchanged':True}
dest.write_text(text,encoding='utf-8');(w/'events-batch-109-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_seto_review_109']['output_sha256']=h
for filename,obj in [('cosmo-reading-plan-109.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-109-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==6951
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':108,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':32,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total_unchanged':246,'disc1_story_complete':False,'current_region_read_slots':332,'current_region_unread_slots':137,'pause_after_this_file_requested':True,'new_section_started_after_request':False,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-109-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'발행전기존108개불변','코스모남은행',127,'요청대로이파일뒤일시정지')
