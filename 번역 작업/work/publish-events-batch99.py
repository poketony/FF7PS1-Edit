from pathlib import Path
import json,copy,hashlib,re
w=Path('work')
def read(n):return json.loads((w/n).read_text('utf-8'))
rows=read('events-batch-99-proposals.json');held=read('events-batch-99-held.json');c=read('events-batch-99-checks.json');p=read('event-translation-progress.json');a=read('translation-progress-audit.json')
assert len(rows)==55 and len(held)==741 and c['stats']=={'edit':46,'keep':9,'ask':7}
assert a['translated_unique_ids']==6479 and len(p['outputs'])==98 and a['published_field_row_counter']==6490 and a['per_output_display_row_sum']==6495
assert c['unmapped_current_direct_glyphs']==0 and c['acquisition']==1 and c['punctuation_exceptions']==[]
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==55 and all(r['apply']is False for r in rows)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<99:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8'))},f
old98=Path('outputs/98-곤가가-마을과-잭스의-집.md');old98hash=hashlib.sha256(old98.read_bytes()).hexdigest()
assert old98hash==p['gongaga_village_house_review_98']['output_sha256']
intro=(w/'events-batch-99-intro.md').read_text('utf-8')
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
body+=['','## 이 네 맵에서 직접 참조가 없어 적용을 보류한 범위','','741개 전체 원문·현재·다른 곤가가 맵 참조는 [보류 JSON](../work/events-batch-99-held.json)에 있다. 다음은 빠짐을 확인하기 위한ID 범위다. 다른 지도에서의 실제 사용 여부까지 미사용으로 단정하지 않는다.','','| 맵 | 보류ID | 개수 |','|---|---|---:|']
for n in sorted({r['field']for r in held}):
 ids=sorted(r['string_id']for r in held if r['field']==n);ranges=[];start=prev=ids[0]
 for i in ids[1:]+[None]:
  if i is not None and i==prev+1:prev=i;continue
  ranges.append(str(start)if start==prev else f'{start}–{prev}')
  if i is not None:start=prev=i
 body.append('| '+n+' | '+', '.join(ranges)+' | '+str(len(ids))+' |')
text='\n'.join(body)+'\n';name='99-곤가가-상점과-여관의-동료들.md';dest=Path('outputs')/name;assert not dest.exists()
a.update(translated_unique_ids=6534,percent=round(6534/13118*100,2),published_field_row_counter=6545,per_output_display_row_sum=6550);a['per_output'][name]=55;a['legacy_row_counter_note']='출력별 표시행 합계6550. 기존 누적6545는35번에서08번 재수록5행을 제외하며 고유ID6534와 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'곤가가GON_I/WA1/WA2각5+GNINN40=55(수정46유지9)·ASK7획득1보류741. 공통JP199기독/현재796슬롯동일근거+새70/변형1전문독해. 사고67~69세맵JPhexKO연결·공통메뉴/80vs300요금·실제랜덤/후기분기. 세피로스접근주체175/티파믿음187교정·怖い/いやだ/引き返す반복·열차후기원문직접참조대조및공식FFBE연결·현대10행·엑스포션잠정·제어부호전부/예외0·폭13. 필드6534=49.81%전투598튜토360획득231.'})
meta=read('gongaga-reading-plan-98.json');meta['region_published_direct_total']=126;meta['remaining_region_direct_rows']=72;meta['region_publications']={'98':71,'99':55};meta['planned_publication_groups'][0]['published_batch']=98;meta['planned_publication_groups'][1]['published_batch']=99
p['gongaga_preparation_98']=meta
p['gongaga_shops_inn_review_99']={'batch':99,'maps':['GON_I.DAT','GON_WA1.DAT','GON_WA2.DAT','GNINN.DAT'],'direct_reviewed':55,'stats':c['stats'],'held':741,'current_full_read_slots':796,'new_current_texts_printed_read':70,'current_variant_read':[{'field':'GON_I.DAT','string_id':0,'scope':'held'}],'shared_JP199_previously_read':True,'direct_source_current_all3_same':True,'reading_evidence':'work/gongaga-reading-evidence-99.json','selected_raw_official_rows_read':10,'train_original_later_echoes_recorded':True,'official_FFBE_motif_link':'https://www.jp.square-enix.com/FFBE/blog/2024/12/um-column-01.html','unconfirmed_item':'엑스포션','width_flags':13,'proposed_glyph_encoding_checked':False,'no_build_or_execution':True}
p['acquisition_wording']+=' 99번 곤가가 여관의1개를 더해 手にいれた/手に入れた 계열231개. 손에 넣었다! 유지. 인물의 흑 마테리아 설명176은 플레이어 획득 안내로 세지 않음.'
p['next']='곤가가의 정글·터크스·마황로 GONJUN1/2·GNMK·GNMKF 네 맵 현재를 읽고 직접72개를 번역한다. 실제 분기에 따른 루드의 고백과 레노의 말투, 스칼렛의 마테리아 설명을 원작·공식 표현과 대조한다. 이후 코스모 캐니언 및 남은 전후반·선택분기·전투·UI를 계속한다.'
p['next_evidence']='99번55개발행.필드6534/13118=49.81%.곤가가10맵공통JP199독해/현재6맵완료/4맵현재미독/직접72개미번역.열차미래세원본ID연결·현대10행·폭13/인코딩미확인.전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-99-review.md').write_text(text,encoding='utf-8')
p['gongaga_shops_inn_review_99']['output_sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
for fn,obj in [('gongaga-reading-plan-98.json',meta),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-99-review.md').read_bytes()and p['unique_field_coverage']==a
assert dest.read_text('utf-8').count('| **')==55 and sum(a['per_output'].values())==6550
assert hashlib.sha256(old98.read_bytes()).hexdigest()==old98hash
print('PUBLISHED',name,'FIELD',6534,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'ACQUISITION',231)
