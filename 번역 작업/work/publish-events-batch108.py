from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-108-proposals.json');held=load('events-batch-108-held.json');c=load('events-batch-108-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-108.json')
assert len(p['outputs'])==107 and a['translated_unique_ids']==6871 and a['published_field_row_counter']==6882 and a['per_output_display_row_sum']==6887
assert len(rows)==32 and len(held)==3 and c['stats']=={'keep':14,'edit':18,'ask_calls':4,'acquisition':7}and len(c['width_warnings'])==6
assert plan['current_human_read_slots']==332 and plan['published_direct']==258 and plan['remaining_direct']==191
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==32 and all(r['apply']is False for r in rows+held)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<108:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d][r['field']][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key],(r['field'],d,key)
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']
lookup={(r['field'],r['string_id']):r for r in rows}
cap=next(r for r in load('events-batch-100-proposals.json')if r.get('field')=='GONJUN1.DAT'and r.get('string_id')==10)
for pair in [('GIDUN_1.DAT',12),('GIDUN_3.DAT',7)]:assert lookup[pair]['japanese']==cap['japanese']and lookup[pair]['japanese_hex']==cap['japanese_hex']and lookup[pair]['text']==cap['text']
assert '돌아가는 것조차 거부하고' in lookup['GIDUN_1.DAT',3]['text']
assert all('손에 넣었다!'in r['text']for r in rows if '手にいれた!'in r['japanese'])
assert {r['string_id']for r in held}=={4,5,6}
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-108-intro.md').read_text('utf-8').rstrip(),'','## GIDUN_1·2·4·3.DAT · 디스크1~3 저장본','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','동일 아이템 이름·관련 어휘와 설정 차이의 참고를 구별한다. 원시 부호·공백·태그를 그대로 보인다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 보류 슬롯','','이 지도의 직접 호출이 없는 저장 문구이며 새로 활성화하거나 전역 미사용으로 단정하지 않는다.','','| 위치 | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']+' 미적용·새 커버리지 제외.'])+' |')
body+=['','## 디스크별 기존 바이트 차이','','현재 한글 문구와 창은 같지만 아래 세 곳의 저장 바이트는 다르다. 각 원시값은 제안 JSON에 디스크별로 보존했다.','','| 위치 | 디스크1 창 폭px | 디스크2·3 창 폭px |','|---|---|---|']
for m,i in c['current_byte_variant_locations']:
 r=lookup[m,i];f=lambda k:', '.join(str(v['width'])for v in r['current_windows_by_disc'][k])or'—'
 body.append(f"| {m}/{i} | {f('1')} | {f('2')} |")
body+=['','## 표시 폭 확인 항목','','기본 이름 기준 추정이며 실제 글리프·표시는 별도 확인이 필요하다. 조사나 어휘를 폭 때문에 줄이지 않았다.','','| 위치 | 제안px | 세 디스크 최소 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','## 세토 장면의 후속 대조','','SETO1.DAT32개는 원문·현재 한글을 읽었으며 이 산출물의32개 초안 수에는 포함하지 않았다. Rebirth의 해당 장면과 기족 배경을 [원시102개 행](../work/cosmo-seto-official-reading-109.json)으로 대조했다. 검색 후보에는 세토와 세트라의 부분일치가 섞여 있어 후보 수를 직접 대응 수로 쓰지 않는다.','']
text='\n'.join(body)+'\n';assert text.count('| **')==32
name='108-기족의-동굴과-어느-전사의-흔적.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=290,remaining_direct=159,published_output=name);plan['publications']['108']={'direct':32,'maps':['GIDUN_1.DAT','GIDUN_2.DAT','GIDUN_4.DAT','GIDUN_3.DAT']}
for m in plan['selected_batch_108_maps']:plan['maps'][m]['published_batch']=108
count=a['translated_unique_ids']+32;assert count==6903
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=6914,per_output_display_row_sum=6919)
a['per_output'][name]=32;a['legacy_row_counter_note']='출력별 표시행 합계6919. 기존 누적6914는35번에서08번 재수록5행을 제외하며 고유ID6903과 구별한다.'
p['outputs'].append({'name':name,'description':'기족동굴4맵32(수정18·유지14)·ASK4획득7·보류3. 어느전사/그전사미공개연결·원작기족귀환거부vs현대별의배제구별·정신/조차/죽어서도·미완대기비교·나나키웃음3/칭찬·공식에텔/터보·추가효과음식오마주와마테리아동일명증명구별·일부전체명잠정. 이전보유제한100전문/hex/KO동일·원래제어보존·홀로숫자예외1·말끝쉼표예외1. JP/current문구3디스크동일·current바이트3변형/창동일·폭6. 코스모290/449·현재332독해137미독해/세토32초안제외·현대102행독해. 고유필드6903=52.62%전투628튜토360획득246.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_108']=plan
p['cosmo_cave_review_108']={'direct_reviewed':32,'stats':c['stats'],'held_locations':[[r['field'],r['string_id']]for r in held],'original_and_current_text_all3_equal':True,'current_byte_variant_locations':c['current_byte_variant_locations'],'current_window_variant_locations':[],'raw_official_rows_read':8,'width_flags':6,'same_capacity_100_verified':True,'punctuation_exceptions':c['punctuation_exceptions'],'numeric_display_exceptions':c['numeric_display_exceptions'],'original_read_slots':469,'current_slots_read_this_batch':35,'region_current_read_total':332,'region_current_unread_slots':137,'acquisition_total':246,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['cosmo_seto_preparation_108'].update(official_reading_record='work/cosmo-seto-official-reading-109.json',candidate_rows_read=53,remaining_candidate_rows_unread=0,main_7700_scene_rows_read=46,gi_context_rows_read=10,deduplicated_raw_official_rows_read=102)
p['acquisition_wording']+=' 108번 동굴 획득7개를 손에 넣었다!로 맞춰 누적246개.'
p['outstanding_checks'].append('108 원작귀환거부와현대기족설정은구별해해설. 직접호출없는GIDUN_1/4~6미적용보류. 폭6·새글리프/실제표시미확인.홀로숫자표시/말끝쉼표예외각1.블랙메가폰·페어리링·엑스포션·중력·추가효과 전체명직접공식확인남음.필드직접전투551·553·554·555및지역활성조우의전투문구는별도검토필요.')
p['next']='세토 장면32개의 원작·정식 현대 표현과 원작에만 있는 운명/행동의 고민을 번역한다. 현대 원시102행을 읽었고 검색후보53개도 전부 읽었으나 직접대응은 개별판정한다. 코스모 남은159직접대사·동굴전투와 실제 니블헤임 재방문 등 디스크1 후반·전체후반·선택분기·전투·UI를 계속한다.'
p['next_evidence']='108번32발행→고유필드6903/13118=52.62%.출력108·전투628·튜토360·획득246.코스모26맵449직접/290초안·159남음.현재332독해·137미독해/세토선독해32미발행.108폭6·글리프/실기미확인.디스크1전체미완료·전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-108-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_cave_review_108']['output_sha256']=h
for filename,obj in [('cosmo-reading-plan-108.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-108-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==6919
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':107,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':32,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total':246,'disc1_story_complete':False,'current_region_read_slots':332,'current_region_unread_slots':137,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-108-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'발행전기존107개불변','코스모남은행',159)
