from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-103-proposals.json');c=load('events-batch-103-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('cosmo-reading-plan-103.json')
assert len(p['outputs'])==102 and a['translated_unique_ids']==6698 and a['battle_reviewed_rows']==628
assert a['published_field_row_counter']==6709 and a['per_output_display_row_sum']==6714
assert len(rows)==51 and c['stats']=={'edit':38,'keep':13}and c['held']==0 and c['acquisition']==1 and len(c['width_warnings'])==12
assert len(c['numeric_display_exceptions'])==2 and not c['punctuation_exceptions']
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==51 and all(r['apply']is False for r in rows)
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<103:assert not keys&{(r.get('field'),r.get('string_id'))for r in json.loads(f.read_text('utf-8-sig'))},f.name
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d]['BUGIN2.DAT'][r['string_id']]
  assert r['japanese']==q['japanese']and r['japanese_hex']==q['japanese_hex']and r['original_references']==q['original_references']
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']
for d in (1,2):
 assert [r['string_id']for r,q in zip(ds[0]['BUGIN2.DAT'],ds[d]['BUGIN2.DAT'])if r['korean']!=q['korean']]==[19,47]
 assert [r['string_id']for r,q in zip(ds[0]['BUGIN2.DAT'],ds[d]['BUGIN2.DAT'])if r['patched_hex']!=q['patched_hex']]==[2,19,22,24,25,32,36,37,38,47]
x=ds[0]['BUGIN2.DAT'][44];y=ds[0]['COS_BTM2.DAT'][51];assert x['japanese']==y['japanese']and x['japanese_hex']==y['japanese_hex']
plan['same_original_callbacks'].append({'first':['BUGIN2.DAT',44],'second':['COS_BTM2.DAT',51],'japanese':x['japanese'],'japanese_hex':x['japanese_hex'],'identical_original_text_and_bytes':True,'proposal':'『리미티드 문』을 손에 넣었다!','later_proposal_must_match':True})
def code(t):
 if t=='':return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-103-intro.md').read_text('utf-8').rstrip(),'','## BUGIN2.DAT · 디스크1~3','','| ID · 원본 주소 | 일본어 | 현재 한글 디스크1 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','원시 일본어의 공백·부호를 그대로 보인다. 전체 문구 일치와 부분 어휘·호칭 참고는 행별 근거에서 구별한다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 현재 한글의 디스크 차이','','| ID | 디스크1 | 디스크2·3 |','|---|---|---|']
for r in rows:
 if r['string_id']in (19,47):
  assert r['current_by_disc']['2']==r['current_by_disc']['3']
  body.append('| '+' | '.join([str(r['string_id']),code(r['current_by_disc']['1']),code(r['current_by_disc']['2'])])+' |')
body+=['','## 표시 폭 확인 항목','','새 글리프 인코딩·실제 창 표시·원래 이름 변경 시 폭은 별도 확인이 필요하다. 문장을 줄여 맞추지는 않았다.','','| ID | 제안px | 현행 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==51
name='103-부겐하겐의-연구소와-나나키의-작별.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct=136,remaining_direct=313,published_output=name);plan['publications']['103']={'direct':51,'maps':['BUGIN2.DAT']}
a.update(translated_unique_ids=6749,percent=round(6749/13118*100,2),published_field_row_counter=6760,per_output_display_row_sum=6765)
a['per_output'][name]=51;a['legacy_row_counter_note']='출력별 표시행 합계6765. 기존 누적6760는35번에서08번 재수록5행을 제외하며 고유ID6749과 구별한다.'
p['outputs'].append({'name':name,'description':'부겐 연구소51(수정38유지13)·획득1·보류0. 어린나나키와노인의첫대화/후반작별·공식수명이길다네·背伸び반복과도시비유·별의비명현대반론수입안함·지속관찰과전승·끊긴웃음/미완보존. 현재문구2/바이트10변형·47침묵복원·나이15,6→15,16표시예외2·공식58원시행·폭12·리미티드문잠정. 코스모136/449·현재138독해331미독해. 필드6749=51.45%전투628튜토360획득235.'})
p['unique_field_coverage']=copy.deepcopy(a);p['cosmo_preparation_103']=plan
p['cosmo_laboratory_review_103']={'direct_reviewed':51,'stats':c['stats'],'acquisition':1,'current_text_variants':[19,47],'current_byte_variants':c['current_byte_variant_ids'],'current_read_slots':51,'region_current_read_total':138,'region_current_unread_slots':331,'raw_official_rows_read':58,'width_flags':12,'numeric_display_exceptions':c['numeric_display_exceptions'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'unconfirmed_names':['부겐의 연구소','부겐','하고','리미티드 문'],'no_build_or_execution':True}
p['acquisition_wording']+=' 103번 연구소의 리미티드 문1개를 더해235개. 원작 手にいれた!는 손에 넣었다!로 보존.'
p['next']='코스모 천문대의 생명·정신 에너지와 라이프 스트림 강의를 다음으로 검토한다. BUGIN1C·BUGIN1A/B의 현재 한글 전문과 변형을 읽고 정식 장면을 대조한다. 지역 남은313직접대사·현재331미독해와 주민·기족 동굴·세토·재방문, 전체 후반·선택 분기·전투·UI를 계속한다.'
p['next_evidence']='103번51발행→고유필드6749/13118=51.45%.출력103·전투628·튜토360·획득235.코스모26맵449직접/136초안·313남음.현재138독해·331미독해.103폭12·잠정무기/약칭·글리프/실기미확인.전체목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-103-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['cosmo_laboratory_review_103']['output_sha256']=h
for fn,obj in [('cosmo-reading-plan-103.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-103-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==6765
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in older.items())
(w/'events-batch-103-publication-checks.json').write_text(json.dumps({'new_output':name,'output_sha256':h,'older_output_count_unchanged':102,'older_output_hashes':older,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':51,'unique_field_coverage':6749,'percent':a['percent'],'battle_rows_unchanged':628,'acquisition_total':235,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',6749,'대조율',a['percent'],'기존102개변경없음','코스모남은행',313)
