from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-105-proposals.json');held=load('events-batch-105-held.json');c=load('events-batch-105-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-105.json')
assert len(p['outputs'])==104 and a['translated_unique_ids']==6780 and a['published_field_row_counter']==6791 and a['per_output_display_row_sum']==6796
assert a['battle_reviewed_rows']==628 and len(rows)==52 and len(held)==1 and c['stats']=={'keep':17,'edit':35}and len(c['width_warnings'])==16
assert c['current_window_variant_ids']==[2,7,8,10,11,15,16,18,19,22,33,44,47]and c['all_disc_minimum_width_equals_basis_disc1']
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==52 and all(r['apply']is False for r in rows+held)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<105:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d]['BUGIN1A.DAT'][r['string_id']]
  for k in ('japanese','japanese_hex','original_references'):assert r[k]==q[k]
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']
for d in (1,2):
 assert [r['string_id']for r,q in zip(ds[0]['BUGIN1A.DAT'],ds[d]['BUGIN1A.DAT'])if r['patched_hex']!=q['patched_hex']]==[1,2,10,11,12,23,28,45]
lookup={r['string_id']:r for r in rows};old=next(r for r in load('events-batch-102-proposals.json')if r['field']=='COS_BTM.DAT'and r['string_id']==61)
assert lookup[13]['japanese']==old['japanese']and lookup[13]['japanese_hex']==old['japanese_hex']and lookup[13]['text']==old['text']
assert lookup[7]['japanese'].split('{NEW}')[:2]==lookup[8]['japanese'].split('{NEW}')[:2]and lookup[7]['text'].split('{NEW}')[:2]==lookup[8]['text'].split('{NEW}')[:2]
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-105-intro.md').read_text('utf-8').rstrip(),'','## BUGIN1A.DAT · 디스크1~3 저장본','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','전체 대사 대응과 용어·관련 사건 참고는 구별한다. 원시 부호·공백·태그를 그대로 보인다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 보류 슬롯','','직접 호출이 없는 저장 문구다. 새로 활성화하거나 전역 미사용이라고 단정하지 않는다.','','| ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([str(r['string_id']),code(r['japanese']),code(r['current']),'미적용·새 커버리지 제외'])+' |')
body+=['','## 현재 디스크별 바이트·창 차이','','문구는 같아도 바이트나 창 치수가 다르다. 각 원시값은 제안 JSON에 모두 보존했다.','','| ID | 바이트 차이 | 디스크1 창 폭px | 디스크2·3 창 폭px |','|---|---|---|---|']
for i in sorted(set(c['current_byte_variant_ids']+c['current_window_variant_ids'])):
 r=lookup[i];f=lambda k:', '.join(str(v['width'])for v in r['current_windows_by_disc'][k])or'—'
 body.append(f"| {i} | "+('있음'if i in c['current_byte_variant_ids']else'없음')+f" | {f('1')} | {f('2')} |")
body+=['','## 표시 폭 확인 항목','','기본 이름 기준 추정이다. 현재보다 넓어진 곳을 표시하며 새 글리프·실제 창 표시는 별도 확인이 필요하다.','','| ID | 제안px | 현행 최소 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==52
name='105-천문대의-에어리스-회상과-별의-부름.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=219,remaining_direct=230,published_output=name);plan['publications']['105']={'direct':52,'maps':['BUGIN1A.DAT']}
a.update(translated_unique_ids=6832,percent=round(6832/13118*100,2),published_field_row_counter=6843,per_output_display_row_sum=6848)
a['per_output'][name]=52;a['legacy_row_counter_note']='출력별 표시행 합계6848. 기존 누적6843는35번에서08번 재수록5행을 제외하며 고유ID6832과 구별한다.'
p['outputs'].append({'name':name,'description':'천문대하층52(수정35유지17)·보류40한곳. 원문사건/시점구별·클라우드에어리스회고의의도된정정3대기/행동과말·미완/현재무지·일곱목소리·부겐참여·섬불확실성·여행초대102동일본문·정식메테오/휴지마테리아·조용한곳부탁미완. 공식11원시행·현대음악제작코멘트보조·현재문구동일/바이트8/창13변형·폭16. 코스모219/449·현재249독해220미독해·보관실24독해후검토중. 필드6832=52.08%전투628튜토360획득235.디스크1전체미완료별도확인.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_105']=plan
p['cosmo_lower_observatory_review_105']={'direct_reviewed':52,'stats':c['stats'],'held_ids':[40],'current_byte_variant_ids':c['current_byte_variant_ids'],'current_window_variant_ids':c['current_window_variant_ids'],'current_text_all3_equal':True,'raw_official_rows_read':11,'width_flags':16,'original_read_slots':469,'current_read_slots_this_batch':77,'region_current_read_total':249,'region_current_unread_slots':220,'same_callback_102_verified':True,'same_7_8_opening_verified':True,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
status=load('disc1-status-check-105.json')
for e in status['representative_unfinished_disc1_maps'].values():e['unreviewed_source_ids']=sorted(set(e['unreviewed_source_ids']))
status['checked_at_output_count']=105;status['field_review_percent_at_check']=a['percent']
p['disc1_story_status']=status
p['next']='보관실 BUGIN1B24개는 일본어·현재 한글을 읽었으며 마테리아 융합의 기능·고유명사·정식 표기를 대조한 뒤 번역한다. 이어 코스모 주민·기족 동굴·세토와 남은230직접대사, 디스크1 후반을 포함한 전체 후반·선택 분기·전투·UI를 계속한다. 디스크1 전체는 아직 미완료다.'
p['next_evidence']='105번52발행→고유필드6832/13118=52.08%.출력105·전투628·튜토360·획득235.코스모26맵449직접/219초안·230남음.현재249독해·220미독해.105폭16·새글리프/실기미확인.디스크1未完了の原文呼出IDを別記.전체목표active.'.replace('未完了の原文呼出IDを別記','미완료 원문 호출ID를 별도 기록')
dest.write_text(text,encoding='utf-8');(w/'events-batch-105-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_lower_observatory_review_105']['output_sha256']=h
for fn,obj in [('cosmo-reading-plan-105.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a),('disc1-status-check-105.json',status)]:
 (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-105-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==6848
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged':104,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':52,'unique_field_coverage':6832,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total_unchanged':235,'disc1_story_complete':False,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-105-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',6832,'대조율',a['percent'],'기존104개변경없음','코스모남은행',230,'디스크1전체미완료')
