from pathlib import Path
import json,copy,hashlib,re
w=Path('work')
def read(n):return json.loads((w/n).read_text('utf-8'))
rows=read('events-batch-98-proposals.json');held=read('events-batch-98-held.json');c=read('events-batch-98-checks.json');p=read('event-translation-progress.json');a=read('translation-progress-audit.json')
assert len(rows)==71 and len(held)==327 and c['stats']=={'edit':57,'keep':14,'ask':2}
assert c['unmapped_current_direct_glyphs']==0 and c['route_condition_notes_recorded'] and not c['parent_question_and_party_routes_need_human_reading_evidence']
assert a['translated_unique_ids']==6408 and len(p['outputs'])==97 and a['published_field_row_counter']==6419 and a['per_output_display_row_sum']==6424
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==71 and all(r['apply']is False for r in rows)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<98:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8'))},f
intro=(w/'events-batch-98-intro.md').read_text('utf-8')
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
body+=['','## 이 두 맵에서 직접 참조가 없어 적용을 보류한 범위','','327개 전체 원문·현재·다른 곤가가 맵 참조는 [보류 JSON](../work/events-batch-98-held.json)에 있다. 다음은 빠짐을 확인하기 위한ID 범위다. 다른 지도에서의 실제 사용 여부까지 미사용으로 단정하지 않는다.','','| 맵 | 보류ID | 개수 |','|---|---|---:|']
for n in sorted({r['field']for r in held}):
 ids=sorted(r['string_id']for r in held if r['field']==n);ranges=[];start=prev=ids[0]
 for i in ids[1:]+[None]:
  if i is not None and i==prev+1:prev=i;continue
  ranges.append(str(start)if start==prev else f'{start}–{prev}')
  if i is not None:start=prev=i
 body.append('| '+n+' | '+', '.join(ranges)+' | '+str(len(ids))+' |')
text='\n'.join(body)+'\n';name='98-곤가가-마을과-잭스의-집.md';dest=Path('outputs')/name;assert not dest.exists()
# 모든 자료를 준비한 뒤 발행·진행률을 함께 갱신한다.
meta=read('gongaga-reading-plan-98.json');meta.update(new_field_coverage=71,published_batch=98,published_direct_rows=71,translation_draft_98_status='published_71_with_source_routes_and_checks',drafted_direct_rows=71,remaining_in_first71=0,remaining_in_first71_ids=[],draft_note='GONGAGA51+GOMIN20의71개를98번으로 발행. 두맵 held327. 다른8맵 직접127개는 미번역.',draft_review_remaining='현재 첫71개의 분기·제어·공식 대응 검토 완료. 폭8·새 글리프 인코딩·게임 화면은 미확인.',remaining_region_direct_rows=127)
a.update(translated_unique_ids=6479,percent=round(6479/13118*100,2),published_field_row_counter=6490,per_output_display_row_sum=6495);a['per_output'][name]=71;a['legacy_row_counter_note']='출력별 표시행 합계6495. 기존 누적6490은35번에서08번 재수록5행을 제외하며 고유ID6479와 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'GONGAGA51+GOMIN20 총71(수정57유지14)·ASK2·보류327. 공통JP199와두맵현재398전문독해,3디스크JPhexrefsevents현재동일. 부모질문공유/에어리스티파반응분기/조건추가대사/신전후재방문근거. 공식첫사랑구절공원연결·라이프스트림띄어쓰기·공식이름·1ST/선택지/원CYAN3WHITE2·92쉼표예외1·폭8·글리프/구동미확인. 필드6479=49.39%전투598튜토360획득230.'})
p['gongaga_preparation_98']=meta
p['gongaga_village_house_review_98']={'batch':98,'maps':['GONGAGA.DAT','GOMIN.DAT'],'direct_reviewed':71,'stats':c['stats'],'held':327,'source_current_full_human_read_slots':398,'shared_JP_full_human_read':199,'source_JP_hex_refs_event_current_all3_same':True,'selected_route_reading_evidence':'work/gongaga-reading-evidence-98.json','raw_official_distinct_rows_consulted_including_reuse':101,'unusable_official_KR_rows_excluded':c['unusable_official_KR_rows_excluded'],'first_love_original_park_phrase_and_KR_connected':True,'width_flags':8,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(text.encode('utf-8')).hexdigest(),'no_build_or_execution':True}
p['next']='곤가가 가게3맵과여관GNINN의 현재 한글을 전문 독해하고 직접55개를 번역한다. 신전 사건 뒤 클라우드의 기억·책임·열차 중도하차의 되풀이를 앞선 원작 및 공식 시리즈와 대조한다. 이후 정글·마황로72개, 남은 지역·전투·UI를 계속한다.'
p['next_evidence']='98번71개발행,필드6479/13118=49.39%.곤가가공통JP199/두맵현재398전문,선택분기근거기록·폭8미확인.다른8맵현재전문아직미독/직접127개남음.전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-98-review.md').write_text(text,encoding='utf-8')
p['gongaga_village_house_review_98']['output_sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
for fn,obj in [('gongaga-reading-plan-98.json',meta),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-98-review.md').read_bytes()and p['unique_field_coverage']==a
assert hashlib.sha256(dest.read_bytes()).hexdigest()==p['gongaga_village_house_review_98']['output_sha256']
assert sum(a['per_output'].values())==a['per_output_display_row_sum']
print('PUBLISHED',name,'FIELD',6479,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'HELD',len(held))
