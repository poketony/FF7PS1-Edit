from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-104-proposals.json');held=load('events-batch-104-held.json');c=load('events-batch-104-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-104.json')
assert len(p['outputs'])==103 and a['translated_unique_ids']==6749 and a['battle_reviewed_rows']==628
assert a['published_field_row_counter']==6760 and a['per_output_display_row_sum']==6765 and a['source_unique_ids']==13118
assert len(rows)==31 and len(held)==3 and c['stats']=={'keep':10,'edit':21}and len(c['width_warnings'])==3
assert len(c['punctuation_exceptions'])==1 and c['individual_reference_uses']>=20
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==31 and all(r['apply']is False for r in rows+held)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<104:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-104-intro.md').read_text('utf-8').rstrip()];last=None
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
body+=['','## 이 맵의 보류 슬롯','','직접 호출을 발견하지 못한 저장 슬롯이다. 전역 미사용이라고 단정하지 않는다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),'미적용·새 커버리지 제외'])+' |')
body+=['','## 표시 폭 확인 항목','','폭은 기본 이름을 넣은 추정값이며 실제 표시 검수가 아니다. 새 글리프 인코딩도 별도 확인이 필요하다.','','| 맵/ID | 제안px | 현행 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,x,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {x} | {win} | {cur} |')
body+=['','## 지역별 독해와 초안 진행','','원문 슬롯에는 참조 없는 보류도 포함한다. 현재 한글 독해와 초안 발행은 따로 센다.','','| 맵 | 원문 슬롯 | 직접 참조 | 현재 한글 전문 독해 | 이번 초안 |','|---|---:|---:|---|---:|']
for m,v in plan['maps'].items():body.append(f"| {m} | {v['slots']} | {v['direct']} | "+('완료'if v['current_all_slots_human_read']else'미독해')+f" | {sum(r['field']==m for r in rows)} |")
name='104-천문대의-생명-순환과-정신-에너지.md';dest=Path('outputs')/name;assert not dest.exists()
text='\n'.join(body)+'\n';assert text.count('| **')==31
new_count=a['translated_unique_ids']+31;assert new_count==6780
plan.update(published_direct=167,remaining_direct=282,published_output=name);plan['publications']['104']={'direct':31,'maps':['BUGIN1C.DAT']}
a.update(translated_unique_ids=new_count,percent=round(new_count/a['source_unique_ids']*100,2),published_field_row_counter=6791,per_output_display_row_sum=6796)
a['per_output'][name]=31;a['legacy_row_counter_note']='출력별 표시행 합계6796. 기존 누적6791는35번에서08번 재수록5행을 제외하며 고유ID6780과 구별한다.'
p['outputs'].append({'name':name,'description':'천문대31(수정21유지10)·보류3·획득0. 원문우주범위/예외·생명순환과정신에너지·정식어휘/표기차이와실제道/流れ차이구별·현재하지만추가교정·현대티파반론수입안함·시스템명·의도적감탄/미완보존. 공식34원시행·쉼표예외1·폭3·구동미확인. 코스모167/449·현재172독해297미독해. 필드6780=51.68%전투628튜토360획득235.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_104']=plan
p['cosmo_planetarium_review_104']={'direct_reviewed':31,'stats':c['stats'],'held_ids':[4,9,14],'raw_official_rows_read':34,'width_flags':3,'punctuation_exceptions':c['punctuation_exceptions'],'source_and_current_all3_equal':True,'original_read_slots':469,'current_read_slots':34,'region_current_read_total':172,'region_current_unread_slots':297,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['next']='천문대 하층 BUGIN1A와 휴지 마테리아 보관·융합 BUGIN1B의 현재 한글 전문을 읽고 공식 용어·후반 회상을 검토한다. 코스모 남은282직접대사·현재297미독해, 주민·기족 동굴·세토·재방문, 전체 후반·선택 분기·전투·UI를 계속한다.'
p['next_evidence']='104번31발행→고유필드6780/13118=51.68%.출력104·전투628·튜토360·획득235.코스모26맵449직접/167초안·282남음.현재172독해·297미독해.104폭3·새글리프/실기미확인.전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-104-review.md').write_text(text,encoding='utf-8')
output_hash=sha256(dest.read_bytes()).hexdigest();p['cosmo_planetarium_review_104']['output_sha256']=output_hash
for fn,obj in [('cosmo-reading-plan-104.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-104-review.md').read_bytes()and p['unique_field_coverage']==a
assert len(p['outputs'])==104 and sum(a['per_output'].values())==6796
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())
report={'new_output':name,'output_sha256':output_hash,'older_output_count_unchanged':103,'older_output_hashes':older,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':31,'unique_field_coverage':6780,'percent':a['percent'],'battle_rows_unchanged':628,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-104-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',6780,'대조율',a['percent'],'기존103개변경없음','코스모남은행',282)
