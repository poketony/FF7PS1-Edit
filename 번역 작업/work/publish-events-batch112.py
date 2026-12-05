from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-112-proposals.json');held=load('events-batch-112-held.json');c=load('events-batch-112-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-112.json')
assert len(p['outputs'])==111 and a['translated_unique_ids']==7008 and a['published_field_row_counter']==7019 and a['per_output_display_row_sum']==7024
assert len(rows)==54 and len(held)==2 and c['stats']=={'edit':34,'keep':20,'acquisition':1}and len(c['width_warnings'])==8
assert plan['current_human_read_slots']==469 and plan['published_direct']==395 and plan['remaining_direct']==54
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==54 and all(r['apply']is False for r in rows+held)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<112:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d][r['field']][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key],(r['field'],d,key)
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']
lookup={r['string_id']:r for r in rows}
cap=next(r for r in load('events-batch-103-proposals.json')if r['field']=='BUGIN2.DAT'and r['string_id']==44);new=lookup[51]
assert new['japanese']==cap['japanese']and new['japanese_hex']==cap['japanese_hex']and new['text']==cap['text']
assert len(c['punctuation_exceptions'])==2 and len(c['numeric_display_exceptions'])==2
assert not c['current_variants']['korean']['locations']and len(c['current_variants']['patched_hex']['locations'])==6 and len(c['current_variants']['patched_windows']['locations'])==8
assert lookup[1]['text'].count('{PAUSE}')==2 and '이 별을 지키기 위해서'in lookup[1]['text']
assert '우리는…… 나는……'in lookup[2]['text']and '용서해 줄까?'in lookup[2]['text']
assert '내가…… 우리가 있잖아?'in lookup[17]['text']and '정말\n 정말'in lookup[14]['text']
assert '하하하……하하……하……'in lookup[53]['text']and '세토'not in lookup[28]['text']
assert lookup[27]['japanese'].count('\n')==lookup[27]['text'].count('\n')and lookup[27]['current'].count('\n')==lookup[27]['text'].count('\n')+1
assert all('손에 넣었다!'in r['text']for r in rows if '手にいれた!'in r['japanese']or'手に入れた!'in r['japanese'])
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-112-intro.md').read_text('utf-8').rstrip(),'','## COS_BTM2.DAT · 디스크1~3 저장본','','현재 한글은 세 디스크가 같다. 바이트·창의 디스크별 값은 제안 JSON에 별도로 보관한다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','[문구 차이8쌍](../work/cosmo-cross-edition-comparison-112.json)에 원문의 실제 차이·상대·사건을 기록했다. 원시 부호·공백·태그를 그대로 보이며 자동 정규화 후보를 일치의 근거로 쓰지 않았다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 보류 슬롯','','9번의 반응과45번의 명단은 저장 문구를 읽었지만 직접 MES/ASK 참조가 없다. 파티 편성 메뉴 호출은 본문33의 근거에 따로 기록했다. 새로 활성화하거나 전역 미사용이라고 단정하지 않는다.','','| 위치 | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
body+=['','## 디스크별 기존 창 차이','','제안 폭은 세 디스크의 가장 좁은 창을 기준으로 확인했다.','','| 위치 | 디스크1 창 폭px | 디스크2 창 폭px | 디스크3 창 폭px |','|---|---|---|---|']
for m,i in c['current_variants']['patched_windows']['locations']:
 r=lookup[i];f=lambda k:', '.join(str(v['width'])for v in r['current_windows_by_disc'][k])or'—'
 body.append(f"| {m}/{i} | {f('1')} | {f('2')} | {f('3')} |")
body+=['','## 표시 폭 확인 항목','','기본 이름 기준 추정이며 실제 글리프·표시는 별도 확인이 필요하다. 조사나 의미·공식 어휘를 폭 때문에 줄이지 않았다.','','| 위치 | 제안px | 세 디스크 최소 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==54
name='112-코스모-캔들-앞의-기억과-이별.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=449,remaining_direct=0,published_output=name,unread_note='원문·현재 한글469개를 모두 읽었다.449개 직접 참조 초안 발행.직접 호출 없는20슬롯은 읽었지만 활성 초안에 임의 추가하지 않는다.지역 전투·실기·원래 전체 미해석85필드의 완료를 뜻하지 않는다.');plan['publications']['112']={'direct':54,'maps':['COS_BTM2.DAT']};plan['maps']['COS_BTM2.DAT']['published_batch']=112
count=a['translated_unique_ids']+54;assert count==7062
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7073,per_output_display_row_sum=7078)
a['per_output'][name]=54;a['legacy_row_counter_note']='출력별 표시행 합계7078. 기존 누적7073은35번에서08번 재수록5행을 제외하며 고유ID7062와 구별한다.'
p['outputs'].append({'name':name,'description':f'코스모캔들54(수정34유지20)·획득1·보류2.바레트자책/우리는→나는/용서/별→사람/난할거야/재결성반복·티파5년전질문/본当に반복·에어리스마지막세트라고립/내가→우리가·유피/캐트시·나나키부모분노/세토이름미공개·후반여행선물/잦아드는웃음3→2→1/감사.리버스원시9행/문구차이8쌍·103동일획득원문hex한글확인·제어보존/부호2예외/사람수2예외·현재바이트6창8변형·폭8.지역필드449/449직접/469슬롯독해(지역전투미완).고유필드7062={a["percent"]}%전투628튜토360획득251.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_112']=plan
p['cosmo_candle_review_112']={'direct_reviewed':54,'stats':c['stats'],'held_locations':[['COS_BTM2.DAT',9],['COS_BTM2.DAT',45]],'original_all3_equal':True,'current_variants':c['current_variants'],'raw_official_rows_used':9,'cross_edition_comparison_pairs':8,'width_flags':8,'same_acquisition_103_verified':True,'punctuation_exceptions':c['punctuation_exceptions'],'numeric_display_exceptions':c['numeric_display_exceptions'],'current_slots_read_this_batch':56,'newly_read_region_slots':56,'region_current_read_total':469,'region_current_unread_slots':0,'region_direct_published':449,'region_direct_total':449,'region_battle_complete':False,'acquisition_total':251,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['acquisition_wording']+=' 112번 리미티드 문 획득도103과 같은 손에 넣었다!로 검토해 누적251개.'
p['outstanding_checks'].append('112 폭8곳·새글리프/실기미확인.현재바이트6위치·창8위치디스크별보관.리미티드문전체명직접공식출전미확인잠정.호격6쉼표는원작에있어예외아님.14확인물음표유지/44한국어내부쉼표생략의2예외·1人→혼자/한사람2예외.코스모26맵449직접/469저장독해달성이나지역활성조우·전투문구별도미완료.')
p['next']='코스모 지역 동굴 원본의 활성조우·직접전투 호출을 검증하고 실제 등장하는 적·기술·메시지 및 세 디스크 현재문구를 검토한다. 이후 실제 니블헤임 재방문·로켓마을 등 디스크1 후반·전체후반·선택분기·전투·UI를 계속한다.'
p['next_evidence']=f'112번54발행→고유필드7062/13118={a["percent"]}%.출력112·전투628·튜토360·획득251.코스모26맵449직접초안/469원문·현재독해.직접없는20별도.전투는활성조우확인부터남음.112폭8·실기미확인.디스크1전체미완료·전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-112-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_candle_review_112']['output_sha256']=h
for filename,obj in [('cosmo-reading-plan-112.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-112-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==7078
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':111,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':54,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total':251,'disc1_story_complete':False,'current_region_read_slots':469,'current_region_unread_slots':0,'region_direct_published':449,'region_direct_total':449,'region_battle_complete':False,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-112-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'이전111개산출물불변','지역직접449개초안')
