from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-106-proposals.json');c=load('events-batch-106-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-106.json')
assert len(p['outputs'])==105 and a['translated_unique_ids']==6832 and a['published_field_row_counter']==6843 and a['per_output_display_row_sum']==6848
assert a['battle_reviewed_rows']==628 and len(rows)==24 and c['stats']=={'keep':6,'edit':18,'ask_calls':7,'acquisition':4}and len(c['width_warnings'])==5
assert c['current_byte_variant_ids']==[4,5,6,13]and c['current_window_variant_ids']==[2,5,7,8,19,20,22]and c['all_disc_minimum_width_used']
assert plan['current_human_read_slots']==249 and plan['published_direct']==219 and plan['remaining_direct']==230
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==24 and all(r['apply']is False for r in rows)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<106:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d]['BUGIN1B.DAT'][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key],(d,key)
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']
lookup={r['string_id']:r for r in rows}
assert lookup[1]['japanese'].split('{NEW}')[0].count('」')==lookup[1]['text'].split('{NEW}')[0].count('」')==0
for i in [11,12,13]:
 for key in ['japanese','text']:assert lookup[i][key].startswith('\n')and lookup[i][key].endswith('\n')
for i in [14,16,17]:assert lookup[i]['text'].count('MAX')==2 and lookup[i]['text'].endswith('하나 손에 넣습니다.')
for i in [19,20,21,22]:assert lookup[i]['text'].endswith('손에 넣었다!')
assert 'ㆍ'in lookup[18]['text']and '·'not in lookup[18]['text']
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-106-intro.md').read_text('utf-8').rstrip(),'','## BUGIN1B.DAT · 디스크1~3 저장본','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','전체 대사 일치와 같은 고유명사·종류명 적용을 구별한다. 원시 부호·공백·태그를 그대로 보인다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 디스크별 기존 바이트·창 차이','','같은 한글 문구라도 바이트·창 크기는 다르다. 원시값은 제안 JSON에 디스크별로 보존했다.','','| ID | 바이트 차이 | 디스크1 창 폭px | 디스크2·3 창 폭px |','|---|---|---|---|']
for i in sorted(set(c['current_byte_variant_ids']+c['current_window_variant_ids'])):
 r=lookup[i];f=lambda k:', '.join(str(v['width'])for v in r['current_windows_by_disc'][k])or'—'
 body.append(f"| {i} | "+('있음'if i in c['current_byte_variant_ids']else'없음')+f" | {f('1')} | {f('2')} |")
body+=['','## 표시 폭 확인 항목','','기본 이름 기준 글꼴 추정이다. 최소 창에서 여백을 고려한 경계를 넘고 현행보다 넓어진 다섯 곳을 표시한다. 이를 이유로 공식명·조사·획득 문구를 바꾸지 않았다. 새 글리프와 실제 표시 검수는 남아 있다.','','| ID | 제안px | 세 디스크 최소 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==24
name='106-천문대의-휴지-마테리아와-융합.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=243,remaining_direct=206,published_output=name);plan['publications']['106']={'direct':24,'maps':['BUGIN1B.DAT']}
plan['maps']['BUGIN1B.DAT']['published_batch']=106
count=a['translated_unique_ids']+24
assert count==6856
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=6867,per_output_display_row_sum=6872)
a['per_output'][name]=24;a['legacy_row_counter_note']='출력별 표시행 합계6872. 기존 누적6867는35번에서08번 재수록5행을 제외하며 고유ID6856과 구별한다.'
p['outputs'].append({'name':name,'description':'마테리아 보관실24(수정18·유지6)·ASK7호출·획득4. 부겐의경탄/지식의추측·클라우드관찰/혼잣말선택지·의도적반복·원래MAX·원래닫히지않은따옴표·빈줄/앞뒤공백보존. 일곱커맨드와소비/결과구별·원본3디스크MENU0x16/17네쌍확인·네이티브한도미확인. 공식12원시행·바하무트ㆍ개/훔치기/간파·마스터전체명등잠정·영식사용자지정채택/관련작영문수록확인. 현재문구동일/바이트4·창7변형·세디스크최소창/폭5·수량쉼표예외3. 코스모243/449·현재249독해220미독해. 고유필드6856=52.26%·전투628·튜토360·획득239. 디스크1전체는미완료.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_106']=plan
p['cosmo_materia_storage_review_106']={'direct_reviewed':24,'stats':c['stats'],'held_ids':[],'current_byte_variant_ids':c['current_byte_variant_ids'],'current_window_variant_ids':c['current_window_variant_ids'],'all_disc_minimum_width_used':True,'current_text_all3_equal':True,'raw_official_rows_read':12,'width_flags':5,'acquisition_total':239,'punctuation_exceptions':c['punctuation_exceptions'],'original_read_slots':469,'current_slots_reread_this_batch':24,'newly_read_region_slots':0,'region_current_read_total':249,'region_current_unread_slots':220,'original_menu_pairs_verified':True,'native_inventory_capacity_verified':False,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['acquisition_wording']+=' 106번19~22 네 획득 알림도 손에 넣었다!로 통일해 누적239개.14·16·17의 手にいれます는 높임 안내문 하나 손에 넣습니다로 맞췄다.'
p['outstanding_checks'].append('106 BUGIN1B 표시폭5곳(1·15·19·20·22)과 새 글리프/실제 창 미확인. 마스터3종·일부커맨드·바하무트영식 전체명의 정식한국어 직접근거 미확인. 14·16·17 수량쉼표 예외3 기록. 기존MAX·제어·선택지·원문닫힘누락 보존. 네이티브 중복소지/인벤토리 한도 미검증.')
p['next']='코스모 주민·상점·주점과 기족 동굴·세토의 남은206직접대사를 원문·현재 한글·말투·공식 대조로 이어 간다. 이어 실제 니블헤임 재방문·로켓 마을·고대종의 신전·잊혀진 도시를 포함한 디스크1 후반과 전체 후반·선택 분기·전투·UI를 계속한다. 디스크1 전체는 아직 미완료다.'
p['next_evidence']='106번24발행→고유필드6856/13118=52.26%.출력106·전투628·튜토360·획득239.코스모26맵449직접/243초안·206남음.현재249독해·220미독해(보관실24재독해중복누적안함).폭5·새글리프/실기미확인.전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-106-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_materia_storage_review_106']['output_sha256']=h
for filename,obj in [('cosmo-reading-plan-106.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-106-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==6872
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged':105,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':24,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total':239,'disc1_story_complete':False,'current_region_read_slots':249,'current_region_unread_slots':220,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-106-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'기존105개변경없음','코스모남은행',206,'디스크1전체미완료')
