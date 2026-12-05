from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-102-proposals.json');held=load('events-batch-102-held.json');c=load('events-batch-102-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-102.json')
assert len(p['outputs'])==101 and a['translated_unique_ids']==6613 and a['battle_reviewed_rows']==628
assert a['published_field_row_counter']==6624 and a['per_output_display_row_sum']==6629 and a['source_unique_ids']==13118
assert len(rows)==85 and len(held)==2 and c['stats']=={'keep':24,'edit':61,'ask':8}and len(c['width_warnings'])==23
assert len(c['punctuation_exceptions'])==3 and c['individual_reference_uses']>=20
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==85 and all(r['apply']is False for r in rows+held)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<102:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-102-intro.md').read_text('utf-8').rstrip()];last=None
for r in rows:
 if last!=r['field']:
  body+=['','## '+r['field']+' · 디스크1~3','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|'];last=r['field']
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','전체 대사 일치와 어휘·호칭·말투 참고를 구별한다. 일본어 원시행의 공백·부호·표시 태그를 그대로 보인다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:
  body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 이번 네 맵의 보류 슬롯','','직접 호출을 발견하지 못한 저장 슬롯이다. 전역 미사용이라고 단정하지 않는다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),'미적용·새 커버리지 제외'])+' |')
body+=['','## 표시 폭 확인 항목','','폭은 기본 이름을 넣은 추정값이며 실제 표시 검수가 아니다. 새 글리프 인코딩도 별도 확인이 필요하다.','','| 맵/ID | 제안px | 현행 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,x,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {x} | {win} | {cur} |')
body+=['','## 지역별 독해와 초안 진행','','원문 슬롯에는 참조 없는 보류도 포함한다. 현재 한글 독해와 초안 발행은 따로 센다.','','| 맵 | 원문 슬롯 | 직접 참조 | 현재 한글 전문 독해 | 이번 초안 |','|---|---:|---:|---|---:|']
for m,v in plan['maps'].items():body.append(f"| {m} | {v['slots']} | {v['direct']} | "+('완료'if v['current_all_slots_human_read']else'미독해')+f" | {sum(r['field']==m for r in rows)} |")
name='102-코스모-캐니언의-귀환과-약속의-땅.md';dest=Path('outputs')/name;assert not dest.exists()
text='\n'.join(body)+'\n';assert text.count('| **')==85
new_count=a['translated_unique_ids']+85;assert new_count==6698
plan.update(published_direct=85,remaining_direct=364,publications={'102':{'direct':85,'maps':plan['selected_batch_102_maps']}},published_output=name)
a.update(translated_unique_ids=new_count,percent=round(new_count/a['source_unique_ids']*100,2),published_field_row_counter=6709,per_output_display_row_sum=6714)
a['per_output'][name]=85;a['legacy_row_counter_note']='출력별 표시행 합계6714. 기존 누적6709는35번에서08번 재수록5행을 제외하며 고유ID6698과 구별한다.'
p['outputs'].append({'name':name,'description':'코스모 도착·장로의 방·연결지명4맵85(수정61유지24)·ASK8·보류2. 지역26맵469원문전문독해/449직접확인·현재87독해/나머지382미독해. 귀환 공식어휘와 원작부호·레드성인/나나키어린목소리·겁쟁이되물음·의도적반복·사례금수락반대뜻교정·약속의땅해석유보·지고의행복. 공식127원시행·반복2쌍·쉼표예외3행·폭23·관련작실드라어휘참고·잠정이름/글리프/구동미확인. 필드6698=51.06%전투628튜토360획득234.'})
p['unique_field_coverage']=copy.deepcopy(a)
p['cosmo_preparation_102']=plan
p['cosmo_arrival_elder_review_102']={'batch':102,'direct_reviewed':85,'stats':c['stats'],'held':2,'raw_official_rows_read':127,'width_flags':23,'punctuation_exceptions':c['punctuation_exceptions'],'unconfirmed_names':['쓸모없는 문','부겐','하고','코스모 캔들','스타렛','실드라·인'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'source_and_current_all3_equal':True,'source_reading_evidence':'work/cosmo-reading-plan-102.json','same_original_callbacks':'work/cosmo-original-callbacks-102.json','no_build_or_execution':True}
p['next']='코스모 캐니언의 부겐하겐 연구소·천문대와 주민·기족 동굴·세토·재방문364개를 차례로 검토한다. 지역 일본어469슬롯은 전문을 읽었고 현재 한글382슬롯 독해와 정식 대조를 계속한다. 남은 후반·선택 분기·전투·UI 전체 목표도 계속한다.'
p['next_evidence']='102번85발행→고유필드6698/13118=51.06%.출력102·전투628·튜토360·획득234.코스모26맵449직접/85초안·364남음.현재87독해·382미독해.폭23·잠정표기·새글리프·실기별도.전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-102-review.md').write_text(text,encoding='utf-8')
output_hash=sha256(dest.read_bytes()).hexdigest();p['cosmo_arrival_elder_review_102']['output_sha256']=output_hash
for fn,obj in [('cosmo-reading-plan-102.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-102-review.md').read_bytes()and p['unique_field_coverage']==a
assert len(p['outputs'])==102 and sum(a['per_output'].values())==6714
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())
report={'new_output':name,'output_sha256':output_hash,'older_output_count_unchanged':101,'older_output_hashes':older,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':85,'unique_field_coverage':6698,'percent':a['percent'],'battle_rows_unchanged':628,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-102-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',6698,'대조율',a['percent'],'기존101개변경없음','코스모남은행',364)
