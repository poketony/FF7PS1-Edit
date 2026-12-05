from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-107-proposals.json');held=load('events-batch-107-held.json');c=load('events-batch-107-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-107.json')
assert len(p['outputs'])==106 and a['translated_unique_ids']==6856 and a['published_field_row_counter']==6867 and a['per_output_display_row_sum']==6872
assert len(rows)==15 and len(held)==1 and c['stats']=={'keep':3,'edit':12,'ask_calls':1}and len(c['width_warnings'])==1
assert plan['current_human_read_slots']==297 and plan['published_direct']==243 and plan['remaining_direct']==206
assert c['current_region_slots_read']==297 and c['newly_read_region_slots']==48 and c['additional_seto_current_read_slots']==32
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==15 and all(r['apply']is False for r in rows+held)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<107:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
for name,h in p['savepoint_identical_text_retrospective_107']['current_output_sha256'].items():assert sha256(Path(name).read_bytes()).hexdigest()==h
assert p['cosmo_materia_storage_review_106']['bahamut_zero_name']=='바하무트 영식'
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d][r['field']][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key],(r['field'],d,key)
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']
canonical=p['savepoint_identical_text_retrospective_107']['canonical_text'];lookup={(r['field'],r['string_id']):r for r in rows}
assert lookup['COSIN1.DAT',5]['text']==canonical
assert held[0]['field']=='COSIN1.DAT'and held[0]['string_id']==4 and held[0]['text']==''
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-107-intro.md').read_text('utf-8').rstrip(),'','## COSIN1.DAT·COSIN2.DAT · 디스크1~3 저장본','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','상호·웃음·관련 장면의 연결과 전체 일본어 일치를 구별한다. 원시 부호·공백·태그를 그대로 보인다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 보류 슬롯','','이 지도의 직접 호출이 없는 저장 문구이며 새로 활성화하거나 전역 미사용으로 단정하지 않는다.','','| 위치 | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']+' 미적용·새 커버리지 제외.'])+' |')
body+=['','## 디스크별 기존 창 차이','','이 두 지도의 현재 문구와 바이트는 같다. 창 정보 차이는 다음 한 곳이다. 원시값은 제안 JSON에 디스크별로 보존했다.','','| 위치 | 디스크1 창 폭px | 디스크2·3 창 폭px |','|---|---|---|']
for m,i in c['current_window_variant_locations']:
 r=lookup[m,i];f=lambda k:', '.join(str(v['width'])for v in r['current_windows_by_disc'][k])or'—'
 body.append(f"| {m}/{i} | {f('1')} | {f('2')} |")
body+=['','## 표시 폭 확인 항목','','기본 이름 기준 추정이며 실제 글리프·표시는 별도 확인이 필요하다. 같은 세이브 안내의 조사·문구를 줄이지 않았다.','','| 위치 | 제안px | 세 디스크 최소 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','## 다음 구간 독해','','세토 장면 SETO1.DAT의 원문·현재 한글32개도 선독해했다. 이번15개 초안과 커버리지에는 포함하지 않았다. 현대 대조 후보는 일부만 읽었으며 [선독해 기록](../work/cosmo-seto-preparation-108.json)에 읽은 범위와 남은 판단을 표시했다.','']
text='\n'.join(body)+'\n';assert text.count('| **')==15
name='107-코스모의-무기점과-봉인된-문.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=258,remaining_direct=191,published_output=name);plan['publications']['107']={'direct':15,'maps':['COSIN1.DAT','COSIN2.DAT']}
for m in ['COSIN1.DAT','COSIN2.DAT']:plan['maps'][m]['published_batch']=107
count=a['translated_unique_ids']+15;assert count==6871
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=6882,per_output_display_row_sum=6887)
a['per_output'][name]=15;a['legacy_row_counter_note']='출력별 표시행 합계6887. 기존 누적6882는35번에서08번 재수록5행을 제외하며 고유ID6871과 구별한다.'
p['outputs'].append({'name':name,'description':'무기점·봉인된문2맵15(수정12·유지3)·ASK1·획득0·보류COSIN1/4. 모조품상인의너스레/도둘/웃음5번·원작구인4호vs현대연애4호구별·공식거북도락·원작번호/부호/들여쓰기·봉인접착제와자석/물결2·나나키가족말투·부겐능청/의도적들어가반복·쓸모없는문102연결. 공식원시5·동일세이브82전문/바이트검증·과거63/72교정별기. 원문/현재문구/현재바이트3디스크동일·창1곳변형·폭1·제어/부호예외0·구동미확인. 코스모258/449·현재297독해172미독해/세토32선독해초안제외. 고유필드6871=52.38%전투628튜토360획득239.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_107']=plan
p['cosmo_weapon_door_review_107']={'direct_reviewed':15,'stats':c['stats'],'held_locations':[['COSIN1.DAT',4]],'original_and_current_text_and_bytes_all3_equal':True,'current_window_variant_locations':c['current_window_variant_locations'],'raw_official_rows_read':5,'width_flags':1,'same_savepoint_82_verified':True,'original_read_slots':469,'current_slots_read_this_batch':48,'selected_map_slots':16,'additional_seto_slots_read':32,'region_current_read_total':297,'region_current_unread_slots':172,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['cosmo_seto_preparation_108']={'reading_record':'work/cosmo-seto-preparation-108.json','original_current_slots_read':32,'current_text_all3_equal':True,'current_byte_variant_ids':[11],'new_translation_coverage':0,'official_candidate_count_not_exact_matches':53,'candidate_rows_read':16,'remaining_candidate_rows_unread':37}
p['outstanding_checks'].append('107 COSIN1/5 세이브안내 폭195px/창200px의 실제표시·새글리프 미확인. 직접호출없는COSIN1/4는미적용보류. 같은원문을가지고있는63/72교정과82보존을별도보고서로검증. 원작4호와현대4호광고의전문은다름.')
p['next']='기족 동굴과 세토 장면의 원작 사건·현대 대사 대응을 검토하고 코스모의 남은191직접대사를 계속한다. 세토32개는 일본어와 현재 한글을 선독해했으며 정식 원시 후보53중16행만 읽었으므로 나머지를 확인한 뒤 번역한다. 실제 니블헤임 재방문·로켓 마을·신전·잊혀진 도시를 포함한 디스크1 후반과 전체 후반·선택 분기·전투·UI도 남아 있다.'
p['next_evidence']='107번15발행→고유필드6871/13118=52.38%.출력107·전투628·튜토360·획득239.코스모26맵449직접/258초안·191남음.현재297독해·172미독해/세토선독해32초안제외.107폭1·새글리프/실기미확인.바하무트영식사용자지정반영.전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-107-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_weapon_door_review_107']['output_sha256']=h
for filename,obj in [('cosmo-reading-plan-107.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-107-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==6887
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':106,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':15,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total_unchanged':239,'disc1_story_complete':False,'current_region_read_slots':297,'current_region_unread_slots':172,'prior_savepoint_corrections_report':'work/savepoint-identical-text-parent-checks-107.json','prior_bahamut_user_decision_report':'work/user-name-decision-bahamut-zero-107.json','proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-107-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'발행전기존106개변경없음','코스모남은행',191,'디스크1전체미완료')
