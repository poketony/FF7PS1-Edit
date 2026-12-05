from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-111-proposals.json');held=load('events-batch-111-held.json');c=load('events-batch-111-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-111.json')
assert len(p['outputs'])==110 and a['translated_unique_ids']==6965 and a['published_field_row_counter']==6976 and a['per_output_display_row_sum']==6981
assert len(rows)==43 and len(held)==6 and c['stats']=={'edit':37,'ask_calls':2,'keep':6,'acquisition':4}and len(c['width_warnings'])==20
assert plan['current_human_read_slots']==413 and plan['published_direct']==352 and plan['remaining_direct']==97
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==43 and all(r['apply']is False for r in rows+held)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<111:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d][r['field']][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key],(r['field'],d,key)
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']
lookup={(r['field'],r['string_id']):r for r in rows}
assert lookup['COSMIN2.DAT',0]['current']==''and lookup['COSMIN2.DAT',0]['text']=='마테리아 상점'
assert lookup['COSMIN4.DAT',1]['current_by_disc']['2']==lookup['COSMIN4.DAT',1]['current_by_disc']['3']==''
assert lookup['COSMIN4.DAT',6]['current']==' 'and lookup['COSMIN4.DAT',6]['text'].count('{NEW}')==1
cap=next(r for r in load('events-batch-108-proposals.json')if r['field']=='GIDUN_1.DAT'and r['string_id']==12);new=lookup['COSMIN7.DAT',8]
assert new['japanese']==cap['japanese']and new['japanese_hex']==cap['japanese_hex']and new['text']==cap['text']
for i in [8,9,10]:assert '껄껄껄'in lookup['COSMIN4.DAT',i]['text']and '호-호'not in lookup['COSMIN4.DAT',i]['text']
assert len(c['punctuation_exceptions'])==2 and len(c['numeric_display_exceptions'])==1
assert len(c['current_variants']['korean']['locations'])==len(c['current_variants']['patched_hex']['locations'])==11 and len(c['current_variants']['patched_windows']['locations'])==3
assert all('손에 넣었다!'in r['text']for r in rows if '手にいれた!'in r['japanese']or'手に入れた!'in r['japanese'])
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-111-intro.md').read_text('utf-8').rstrip(),'','## COSMIN2·3·4·6·7.DAT · 디스크1~3 저장본','','현재 열은 디스크1 기준이다. 다른 디스크의 값은 아래 변형 표와 제안 JSON에서 함께 확인할 수 있다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 · 디스크1 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','같은 이름·어휘와 다른 사건 전체의 참고를 구별한다. 원시 부호·공백·태그를 그대로 보인다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 보류 슬롯','','직접 호출 없는 저장 문구를 새로 활성화하거나 전역 미사용이라고 단정하지 않는다. 텔레포스톤·별도의 식사 선택지 등을 이번 활성 대사에 끌어들이지 않았다.','','| 위치 | 일본어 | 현재 디스크1 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
body+=['','## 디스크별 현재 한글 변형','','같은 일본어 원문이라도 기존 저장 한글은 다르다. 세 변형을 모두 읽어 보관했으며 원본에 따른 공통 제안은 위 표에 있다. 디코딩 결과의 차이를 실제 화면의 글리프 오류로 단정하지 않는다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
for m,i in c['current_variants']['korean']['locations']:
 r=lookup[m,i];body.append('| '+' | '.join([f'{m}/{i}']+[code(r['current_by_disc'][str(d)])for d in [1,2,3]])+' |')
body+=['','## 디스크별 기존 창 차이','','제안 폭은 세 디스크의 가장 좁은 창을 기준으로 확인했다.','','| 위치 | 디스크1 창 폭px | 디스크2 창 폭px | 디스크3 창 폭px |','|---|---|---|---|']
for m,i in c['current_variants']['patched_windows']['locations']:
 r=lookup[m,i];f=lambda k:', '.join(str(v['width'])for v in r['current_windows_by_disc'][k])or'—'
 body.append(f"| {m}/{i} | {f('1')} | {f('2')} | {f('3')} |")
body+=['','## 표시 폭 확인 항목','','기본 이름 기준 추정이며 실제 글리프·표시는 별도 확인이 필요하다. 조사나 의미를 폭 때문에 줄이지 않았다.','','| 위치 | 제안px | 세 디스크 최소 창px | 현행 디스크1 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==43
name='111-코스모-주민의-두려움과-할아버지의-웃음.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=395,remaining_direct=54,published_output=name);plan['publications']['111']={'direct':43,'maps':plan['selected_batch_111_maps']}
for m in plan['selected_batch_111_maps']:plan['maps'][m]['published_batch']=111
count=a['translated_unique_ids']+43;assert count==7008
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7019,per_output_display_row_sum=7024)
a['per_output'][name]=43;a['legacy_row_counter_note']='출력별 표시행 합계7024. 기존 누적7019는35번에서08번 재수록5행을 제외하며 고유ID7008과 구별한다.'
p['outputs'].append({'name':name,'description':f'상점·주거5맵43(디스크1기준수정37유지6)·ASK2호출·획득4·보류6. 잠꼬대/다녀왔습니다오역수정/졸린발음·게으른습관·16부터벌써10년·유피불평·캐트시존댓말/두사람머뭇거림·봉인뜻모르는아이·가르침과슬픔·나나키약속/부재/여행질문/긴침묵/껄껄껄3행연결. 실제누락3위치디스크별복원·엘릭서/성명학공식5행·풀케어등잠정·108같은보유제한전문/hex/KO확인. 제어보존/인사·호격쉼표예외2·사람수예외1·현재한글/바이트11위치변형·창3변형·폭20. 코스모395/449·현재413읽음56미독해.고유필드7008={a["percent"]}%전투628튜토360획득250.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_111']=plan
p['cosmo_shops_homes_review_111']={'direct_reviewed':43,'stats':c['stats'],'stats_basis':c['stats_basis'],'held_locations':[[r['field'],r['string_id']]for r in held],'original_all3_equal':True,'current_variants':c['current_variants'],'raw_official_rows_used':5,'width_flags':20,'same_capacity_108_verified':True,'restored_active_locations':c['restored_active_locations'],'punctuation_exceptions':c['punctuation_exceptions'],'numeric_display_exceptions':c['numeric_display_exceptions'],'current_slots_read_this_batch':49,'newly_read_region_slots':49,'region_current_read_total':413,'region_current_unread_slots':56,'acquisition_total':250,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['acquisition_wording']+=' 111번 활성 획득4개도 손에 넣었다!로 검토·통일해 누적250개. 호출 없는 텔레포스톤은 제외.'
p['outstanding_checks'].append('111 표시폭20곳·새글리프/실기미확인. 마테리아상점/COSMIN4/1과6의디스크별누락복원.현재한글/바이트변형11위치·창3위치값원시보존·D3디코딩차이실제화면오류로단정안함. 풀케어/매직업전체명직접공식확인남음.입력의오셨나효는졸린발음의도표기.호격/인사쉼표예외2·사람수예외1.보류6미적용.')
p['next']='코스모 캔들 앞 COS_BTM2.DAT의54직접대사와56저장슬롯을 이어 읽고 번역한다. 이로써 지역의 나머지 본문을 확인한 뒤 동굴 활성조우·전투 문구를 검토하고 실제 니블헤임 재방문 등 디스크1 후반·전체후반·선택분기·전투·UI를 계속한다.'
p['next_evidence']=f'111번43발행→고유필드7008/13118={a["percent"]}%.출력111·전투628·튜토360·획득250.코스모26맵449직접/395초안·54남음.현재413독해·56미독해(COS_BTM2).111폭20·글리프/실기미확인.디스크1전체미완료·전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-111-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_shops_homes_review_111']['output_sha256']=h
for filename,obj in [('cosmo-reading-plan-111.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-111-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==7024
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':110,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':43,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total':250,'disc1_story_complete':False,'current_region_read_slots':413,'current_region_unread_slots':56,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-111-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'발행전기존110개불변','코스모남은행',54)
