from pathlib import Path
import json,copy,hashlib,re
w=Path('work')
def read(n):return json.loads((w/n).read_text('utf-8'))
rows=read('events-batch-100-proposals.json');held=read('events-batch-100-held.json');c=read('events-batch-100-checks.json');p=read('event-translation-progress.json');a=read('translation-progress-audit.json')
assert len(rows)==79 and len(held)==916 and c['stats']=={'edit':70,'keep':9,'ask':3}
assert a['translated_unique_ids']==6534 and len(p['outputs'])==99 and a['published_field_row_counter']==6545 and a['per_output_display_row_sum']==6550
assert c['acquisition']==3 and len(c['punctuation_exceptions'])==6 and c['current_direct_variant_count']==13
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==79 and all(r['apply']is False for r in rows)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<100:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8'))},f
older={n:hashlib.sha256(Path('outputs',n).read_bytes()).hexdigest()for n in [p['outputs'][-2]['name'],p['outputs'][-1]['name']]}
intro=(w/'events-batch-100-intro.md').read_text('utf-8')
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip()];last=None
for r in rows:
 if last!=r['field']:
  body+=['','## '+r['field'],'','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|'];last=r['field']
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 개별 공식 대조 행','','아래는 문구·호칭·용어의 참고 범위다. 대사 전체의 엄격한 일치 판정과 구별한다. 원시행의 일본어 표기를 그대로 표시한다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:
  body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['japanese']),code(q['korean'])])+' |')
body+=['','## 이 다섯 맵에서 직접 참조가 없어 적용을 보류한 범위','','916개 전체 원문·현재·다른 곤가가 맵 참조는 [보류 JSON](../work/events-batch-100-held.json)에 있다. 다음은 빠짐을 확인하기 위한ID 범위다. 다른 지도에서의 실제 사용 여부까지 미사용으로 단정하지 않는다.','','| 맵 | 보류ID | 개수 |','|---|---|---:|']
for n in sorted({r['field']for r in held}):
 ids=sorted(r['string_id']for r in held if r['field']==n);ranges=[];start=prev=ids[0]
 for i in ids[1:]+[None]:
  if i is not None and i==prev+1:prev=i;continue
  ranges.append(str(start)if start==prev else f'{start}–{prev}')
  if i is not None:start=prev=i
 body.append('| '+n+' | '+', '.join(ranges)+' | '+str(len(ids))+' |')
body+=['','## 현행 디스크1과2·3의 다른 추출','','아래13곳은 활성 원본 ID의 현재 추출 차이다. 글리프 미해석0을 올바른 한국어라는 뜻으로 해석하지 않으며 실제 화면은 미확인이다.','','| 맵/ID | 현재 디스크1 | 현재 디스크2·3 |','|---|---|---|']
for r in rows:
 if r['current_by_disc']['1']!=r['current_by_disc']['2']:
  assert r['current_by_disc']['2']==r['current_by_disc']['3']
  body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['current_by_disc']['1']),code(r['current_by_disc']['2'])])+' |')
body+=['','## 표시 폭 확인 항목','','| 맵/ID | 제안px | 현행 창px | 현행 문구px |','|---|---:|---:|---:|']
for n,i,x,win,cur in c['width_warnings']:body.append(f'| {n}/{i} | {x} | {win} | {cur} |')
text='\n'.join(body)+'\n';name='100-곤가가-턱스와-마황로-촌장의-물음.md';dest=Path('outputs')/name;assert not dest.exists()
a.update(translated_unique_ids=6613,percent=round(6613/13118*100,2),published_field_row_counter=6624,per_output_display_row_sum=6629);a['per_output'][name]=79;a['legacy_row_counter_note']='출력별 표시행 합계6629. 기존 누적6624는35번에서08번 재수록5행을 제외하며 고유ID6613과 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'GONJUN1/2·GNMK/F·GOSON 5맵79(수정70유지9)·ASK3획득3保留916. 누락촌장집7발견/11맵205직접전체/현재2189동일+차이독해·100새97/현재디스크변형13. 레드두목소리진행분기·루드실제화자vsreno객체·레노고말버릇/쉼표예외6·연애대상/일제대로한다교정·빅라지휴즈공식소재차이·스칼렛클라우드반복·청침묵두호출·예산배분/제작추측·촌장시대물음해석기록. 공식119·잠정이름3·폭24·인코딩/구동미확인. 필드6613=50.41%전투598튜토360획득234.'})
meta=read('gongaga-reading-plan-98.json');meta.update(region_published_direct_total=205,remaining_region_direct_rows=0,region_publications={'98':71,'99':55,'100':79});meta['planned_publication_groups'][2]['published_batch']=100;p['gongaga_preparation_98']=meta
p['gongaga_preparation_100'].update(published=True,new_field_coverage=79,remaining='필드79초안발행.폭24·잠정이름3·새글리프인코딩·실기검수및지역전투문구/AI는별도미확인.')
p['gongaga_jungle_reactor_mayor_review_100']={'batch':100,'direct_reviewed':79,'stats':c['stats'],'held':916,'read_slots_this_batch':995,'region_maps':11,'region_direct_rows':205,'region_current_slots_read':2189,'new_current_strings_read_this_batch':97,'current_variant_ids_by_map':c['current_D1_vs_D2_D3_variant_ids'],'selected_route_evidence':'work/gongaga-reading-evidence-100.json','raw_official_rows_consulted_including_reuse':119,'punctuation_exceptions':c['punctuation_exceptions'],'width_flags':24,'unconfirmed_names':['필살','화이트 메가폰','멜트다운 마황로'],'proposed_glyph_encoding_checked':False,'no_build_or_execution':True}
p['acquisition_wording']+=' 100번 곤가가의 필살·타이탄·화이트 메가폰3개를 더해 手にいれた/手に入れた 계열234개. 모두 손에 넣었다!. 원래 느낌표 개수 유지.'
p['next']='곤가가의 원본 활성 조우와 턱스 실제진형539의 전투 문구·AI를 확인한다. 이후 코스모 캐니언과 남은 전후반·선택 분기·전투·UI를 계속한다. 곤가가 필드11맵205개 초안은98~100에 저장했으며 실기·글리프·폭·잠정 표기는 계속 구별한다.'
p['next_evidence']='100번79발행,필드6613/13118=50.41%,전투598튜토360획득234.곤가가11맵JP199공통/현재2189슬롯독해완료·205직접초안/폭24미확인.실제batle001b02=539관찰/지역전투·AI아직별도검토필요.전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-100-review.md').write_text(text,encoding='utf-8')
p['gongaga_jungle_reactor_mayor_review_100']['output_sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
for fn,obj in [('gongaga-reading-plan-98.json',meta),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-100-review.md').read_bytes()and p['unique_field_coverage']==a
assert dest.read_text('utf-8').count('| **')==79 and sum(a['per_output'].values())==6629
assert all(hashlib.sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())
print('PUBLISHED',name,'FIELD',6613,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'ACQUISITION',234)
