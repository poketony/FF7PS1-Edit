from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-110-proposals.json');held=load('events-batch-110-held.json');c=load('events-batch-110-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-110.json')
assert len(p['outputs'])==109 and a['translated_unique_ids']==6935 and a['published_field_row_counter']==6946 and a['per_output_display_row_sum']==6951
assert len(rows)==30 and len(held)==2 and c['stats']=={'edit':23,'ask_calls':6,'keep':7}and len(c['width_warnings'])==8
assert plan['current_human_read_slots']==364 and plan['published_direct']==322 and plan['remaining_direct']==127
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==30 and all(r['apply']is False for r in rows+held)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<110:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d][r['field']][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key],(r['field'],d,key)
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']
lookup={(r['field'],r['string_id']):r for r in rows}
old=next(r for r in load('events-batch-102-proposals.json')if r['field']=='COSIN1_1.DAT'and r['string_id']==12)
new=lookup['COSIN3.DAT',18];assert new['japanese']==old['japanese']and new['japanese_hex']==old['japanese_hex']and new['text']==old['text']
for x,y in [(2,4),(3,5)]:
 for k in ['japanese','text']:assert lookup['COSIN3.DAT',x][k].split('{NEW}')[0]==lookup['COSIN3.DAT',y][k].split('{NEW}')[0]
assert len({lookup['COSIN3.DAT',i]['text'].split('{NEW}')[1].split('」')[0]for i in range(1,6)})==1
assert {r['field']for r in held}=={'COSMO2.DAT','BUGIN3.DAT'}
assert c['punctuation_exceptions']==[]
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-110-intro.md').read_text('utf-8').rstrip(),'','## COSIN3·4·5.DAT · 디스크1~3 저장본','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','같은 명칭·어휘와 재해석된 본문의 차이를 구별한다. 원시 부호·공백·태그를 그대로 보인다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 연결 지도의 보류 슬롯','','실제 표시되지 않는 저장 텍스트일 수 있다. 이 지도에 직접 MES·ASK·지도명 호출이 없어 보류하며 새로 활성화하거나 전역 미사용으로 단정하지 않는다. 현재 열은 추출 결과다.','','| 위치 | 일본어 | 현재 디코딩값 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
body+=['','## 현재 디스크별 바이트·창 차이','','같은 한글 문구라도 바이트나 창 정보가 다르다. 각 원시값은 제안 JSON에 디스크별로 보존했다.','','| 위치 | 바이트 차이 | 디스크1 창 폭px | 디스크2·3 창 폭px |','|---|---|---|---|']
for m,i in sorted(set(map(tuple,c['current_byte_variant_locations']+c['current_window_variant_locations']))):
 r=lookup[m,i];f=lambda k:', '.join(str(v['width'])for v in r['current_windows_by_disc'][k])or'—'
 body.append(f"| {m}/{i} | "+('있음'if [m,i]in c['current_byte_variant_locations']else'없음')+f" | {f('1')} | {f('2')} |")
body+=['','## 표시 폭 확인 항목','','기본 이름 기준 추정이며 실제 글리프·표시는 별도 확인이 필요하다. 조사·원래 의미·공식 어휘를 폭 때문에 줄이지 않았다.','','| 위치 | 제안px | 세 디스크 최소 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','## 분기 근거','','여관의 캐릭터ID 분기·원래 ASK·100길 차감은 [원본 스크립트 근거](../work/cosmo-inn-context-evidence-110.json)에 기록했다. 실제 구동 상태의 모든 경우를 확인한 것은 아니다.','']
text='\n'.join(body)+'\n';assert text.count('| **')==30
name='110-스타렛-주점과-장로-부가의-전언.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=352,remaining_direct=97,published_output=name);plan['publications']['110']={'direct':30,'maps':['COSIN3.DAT','COSIN4.DAT','COSIN5.DAT']}
for m in ['COSIN3.DAT','COSIN4.DAT','COSIN5.DAT']:plan['maps'][m]['published_batch']=110
count=a['translated_unique_ids']+30;assert count==6965
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=6976,per_output_display_row_sum=6981)
a['per_output'][name]=30;a['legacy_row_counter_note']='출력별 표시행 합계6981. 기존 누적6976는35번에서08번 재수록5행을 제외하며 고유ID6965과 구별한다.'
p['outputs'].append({'name':name,'description':f'주점·여관·봉인된문3맵30(수정23유지7)·ASK6·보류연결2. 여관5가격공통/정중티파·무심시드·클라우드분기확인·부가반복/수다와아이들걱정·가스트거의30년/고대종오인→깨달음/전언불확실성·바텐더단서와위로·두칵테일/현대코스모캐니언명차이·5호원문광고와현대술병광고구별. 공식6행·관련작실드라어휘·전체명잠정·102동일전언전문/hex/KO검증. 제어부호예외0·현재문구3디스크동일/바이트5/창3변형·폭8. 코스모352/449·현재364읽음105미독해. 고유필드6965={a["percent"]}%전투628튜토360획득246.사용자재개요청에따라작업계속.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_110']=plan
p['cosmo_pub_inn_review_110']={'direct_reviewed':30,'stats':c['stats'],'held_locations':[[r['field'],r['string_id']]for r in held],'original_and_current_text_all3_equal':True,'current_byte_variant_locations':c['current_byte_variant_locations'],'current_window_variant_locations':c['current_window_variant_locations'],'raw_official_rows_used':6,'width_flags':8,'same_callback_102_verified':True,'same_inn_openings_verified':True,'all_five_prices_identical':True,'inn_party_id_branches_verified':[0,2,8],'current_slots_read_this_batch':32,'newly_read_region_slots':32,'region_current_read_total':364,'region_current_unread_slots':105,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['user_pause_after_current_file']['resumed']=True
p['user_resume_after_109']={'instruction':'이어서 계속 작업해 줘','observed_goal_status':'active','first_resumed_output':name,'prior_pause_honored':True}
p['outstanding_checks'].append('110 표시폭8곳·새글리프/실기미확인. 실드라·인/스타렛/부가 전체명직접공식근거미확인. 치유마테리아소문은내부보물명확정아님. 직접호출없는COSMO2/BUGIN3각1보류. 여관파티ID분기확인과실구동정렬검수구별. 가스트는부가의전언·기억범위유지.')
p['next']='코스모 상점·주거지의43직접대사와 코스모 캔들 앞54직접대사를 계속 검토한다. 남은 코스모97직접대사·현재105미독해 슬롯 및 동굴 활성조우·전투 문구 뒤 실제 니블헤임 재방문 등 디스크1 후반·전체후반·선택분기·전투·UI를 이어 간다.'
p['next_evidence']=f'110번30발행→고유필드6965/13118={a["percent"]}%.출력110·전투628·튜토360·획득246.코스모26맵449직접/352초안·97남음.현재364독해·105미독해.110폭8·글리프/실기미확인.이전정지이행후사용자재개요청으로목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-110-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_pub_inn_review_110']['output_sha256']=h
for filename,obj in [('cosmo-reading-plan-110.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-110-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==6981
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':109,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':30,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total_unchanged':246,'disc1_story_complete':False,'current_region_read_slots':364,'current_region_unread_slots':105,'resumed_by_user':True,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-110-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'발행전기존109개불변','코스모남은행',97)
