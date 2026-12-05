from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
rows=load('events-batch-115-proposals.json');held=load('events-batch-115-held.json');c=load('events-batch-115-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('nibel-reading-plan-115.json')
assert len(p['outputs'])==114 and a['translated_unique_ids']==7120 and a['published_field_row_counter']==7131 and a['per_output_display_row_sum']==7136
assert len(rows)==49 and len(held)==5 and c['stats']=={'ask_calls':1,'edit':39,'keep':10,'acquisition':5}and len(c['width_warnings'])==14
assert plan['prior_published_after_114']==409 and plan['pending_direct_before_115']==510 and plan['source_current_slots_read_this_review']==249 and plan['source_current_slots_unread_this_review']==5524
assert p['completion_report_request']==load('completion-report-request.json')and p['completion_report_request']['sent']is False
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==49 and all(r['apply']is False for r in rows+held)
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
source=[load(f'events-extraction-nibel-revisit-disc{d}.json')for d in [1,2,3]];ds=[{m:{r['string_id']:r for r in rs}for m,rs in d.items()}for d in source]
for r in rows:
 assert r['string_id']not in plan['maps'][r['field']]['published_before_114_ids']
 for d in range(3):
  q=ds[d][r['field']][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key]
  for k,qk in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[qk]
lookup={(r['field'],r['string_id']):r for r in rows};prior_keys={tuple(k)for k in c['already_published_not_recounted']};old_lookup={}
for batch in range(1,115):
 f=w/f'events-batch-{batch}-proposals.json'
 if not f.exists():continue
 for r in json.loads(f.read_text(encoding='utf-8-sig')):
  k=(r.get('field'),r.get('string_id'))
  if k in prior_keys:old_lookup[k]={'batch':batch,'file':f.name,**r}
# Early batches published authoritative Markdown rather than proposal JSON.
for batch in [8,32]:
 review_text=(w/f'events-batch-{batch:02d}-review.md').read_text(encoding='utf-8-sig')
 matches=[item for item in p['outputs']if Path('outputs',item['name']).read_text(encoding='utf-8-sig')==review_text]
 assert len(matches)==1,(batch,len(matches))
 f=Path('outputs')/matches[0]['name'];section=None
 for line in f.read_text(encoding='utf-8-sig').splitlines():
  if line.startswith('## '):
   hit=re.search(r'([A-Z0-9_]+\.DAT)',line);section=hit.group(1)if hit else None
  elif section and line.startswith('| **'):
   cells=[x.strip()for x in re.split(r'(?<!\\)\|',line)[1:-1]]
   hit=re.match(r'\*\*(\d+)\*\*',cells[0])
   if not hit:continue
   k=(section,int(hit.group(1)))
   if k not in prior_keys:continue
   def uncode(cell):
    assert cell.startswith('`')and cell.endswith('`'),(batch,k,cell)
    return cell[1:-1].replace('↵','\n').replace('␠',' ').replace(r'\|','|')
   old_lookup[k]={'batch':batch,'file':str(f),'field':k[0],'string_id':k[1],'japanese':uncode(cells[1]),'text':uncode(cells[3])}
assert set(old_lookup)==prior_keys and len(old_lookup)==70
prior=[]
for k,r in sorted(old_lookup.items()):
 q=ds[0][k[0]][k[1]];assert r['japanese']==q['japanese'],k
 prior.append({'field':k[0],'string_id':k[1],'previous_batch':r['batch'],'previous_proposal_file':r['file'],'japanese':q['japanese'],'text':r['text'],'current_by_disc':{str(d+1):ds[d][k[0]][k[1]]['korean']for d in range(3)},'new_coverage':0})
assert 'WAIT 30' in old_lookup['NIV_TI2.DAT',32]['text']and old_lookup['NIV_TI2.DAT',32]['text']==old_lookup['NIV_TI2.DAT',32]['text'].replace('WAIT 50','WAIT 30')
assert len(c['current_variants']['korean']['locations'])==len(c['current_variants']['patched_hex']['locations'])==23 and len(c['current_variants']['patched_windows']['locations'])==6
assert all('손에 넣었다'in r['text']for r in rows if'手にいれた'in r['japanese'])
assert all(not lookup['NIV_TI2.DAT',i]['text'].endswith('!')for i in [21,29])
assert not c['punctuation_exceptions']and not c['numeric_display_exceptions']
assert lookup['NIV_TI1.DAT',6]['text'].count('11')==1 and lookup['NIV_TI1.DAT',10]['text'].count('5')==1
assert '내려와'in lookup['NIV_TI2.DAT',27]['text']and '갈고닦아'in lookup['NIV_TI2.DAT',28]['text']and '불타지'in lookup['NIV_TI2.DAT',37]['text']
assert len(load('nibel-cross-edition-comparison-115.json'))==7

def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-115-intro.md').read_text(encoding='utf-8-sig').rstrip(),'','## 번역 대조49개','','현재 열은 디스크1 추출 기준이며, 다른 디스크의 값은 아래 변형 표와 제안 JSON에 보관했다. `␠`는 행 첫 공백의 표시이며 제안 JSON에는 원래 공백이 들어 있다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 · 디스크1 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','고유명사만 같은 행과 같은 사건을 다시 말하는 행을 구별한다. 실제 문구 차이는 `nibel-cross-edition-comparison-115.json`의7쌍에서 원시 일본어와 함께 확인할 수 있다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 보류5개','','저장 문구를 읽었지만 직접 호출이 없어 새로 활성화하지 않는다. 빠진 `NIV_TI2/1`은 이 표와 별개의 빈 물리 슬롯이다.','','| 위치 | 일본어 | 현재 디스크1 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
body+=['','## 디스크별 현재 한글 차이23곳','','원본 세 디스크는 같은 일본어·바이트·정적 참조를 갖는다. 현재의 공백이나 의미 불명 추출을 정상 진행의 오류라고 단정하지 않는다. 기존 초안도 맥락 확인을 위해 표시하며 새로 세지 않는다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 | 이번/기존 제안 |','|---|---|---|---|---|']
for m,i in c['current_variants']['korean']['locations']:
 k=(m,i);r=lookup.get(k);old=old_lookup.get(k);values=[ds[d][m][i]['korean']for d in range(3)]
 ko=r['text']if r else(old['text']+f" (기존 배치{old['batch']:02d} · {Path(old['file']).name})"if old else'보류')
 body.append('| '+' | '.join([f'{m}/{i}']+[code(v)for v in values]+[code(ko)])+' |')
body+=['','## 디스크별 기존 창 차이6곳','','추정 폭은 세 디스크에서 가장 좁은 창을 기준으로 삼았다.','','| 위치 | 디스크1 창 폭px | 디스크2 창 폭px | 디스크3 창 폭px |','|---|---|---|---|']
for m,i in c['current_variants']['patched_windows']['locations']:
 values=[', '.join(str(v['width'])for v in ds[d][m][i]['patched_windows'])or'—'for d in range(3)];body.append('| '+' | '.join([f'{m}/{i}']+values)+' |')
body+=['','## 표시 폭 확인14곳','','기본 이름 기준 글꼴 추정이며 실제 구동 결과가 아니다. 조사·어휘·정식 명칭을 줄이지 않고 별도 검수로 남겼다.','','| 위치 | 제안px | 세 디스크 최소 창px | 현행 디스크1 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==49
name='115-고향집과-티파의-편지-피아노.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_115=458,pending_direct_after_115=461,published_output_115=name);plan.setdefault('publications',{})['115']={'direct':49,'maps':plan['selected_batch_115_maps']}
for m in plan['selected_batch_115_maps']:plan['maps'][m]['published_new_ids_115']=sorted(i for n,i in keys if n==m)
count=a['translated_unique_ids']+49;assert count==7169
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7180,per_output_display_row_sum=7185)
a['per_output'][name]=49;a['legacy_row_counter_note']='출력별 표시행 합계7185. 기존 누적7180은35번에서08번 재수록5행을 제외하며 고유ID7169와 구별한다.'
p['outputs'].append({'name':name,'description':f'고향집6/티파집1층6·2층16/과거남매집16·현재위층5=49(수정39유지10)·ASK1·획득5·미참조5보류·기존70중복제외.잔간구조·한계·방랑성미·노화와애정/신라보고서기간과인원/남매발음흉내·망토불완전발음/焼けなかった교정·문신11/5별배우.공식19원시·현대문맥19·판단7쌍·FFXIV공식파이널헤븐.3디스크원문동일·현재23/창6변형·폭14·원본빈생략9확인.지역독해249/5524미독해·458/919직접·후속461.고유필드7169={a["percent"]}%전투668튜토360획득259.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_115']=plan
p['nibel_homes_piano_letter_review_115']={'direct_reviewed':49,'stats':c['stats'],'held_locations':[[r['field'],r['string_id']]for r in held],'already_published_not_recounted':c['already_published_not_recounted'],'original_all3_equal':True,'current_variants':c['current_variants'],'raw_official_rows_read':19,'modern_context_rows_read':19,'comparison_pairs':7,'width_flags':14,'acquisition_total':259,'acquisition_without_exclamation':c['acquisition_without_exclamation'],'canonical_JP_hex_KO_matches':c['canonical_JP_hex_KO_matches'],'old_nibel_child_optional_scene_included':True,'unidentified_upstairs_people_not_asserted_old_children':True,'same_11_and_5_not_merged_separate_actors':True,'unburned_piano_not_inability_to_play':True,'letter_doctor_unnamed_preserved':True,'report_period_not_all_time':True,'source_read_new_records':124,'source_current_slots_region_read':249,'region_unread_slots':5524,'source_cached_region_records':5773,'source_physical_slots':5782,'empty_omitted_slots_verified':9,'region_direct_published':458,'region_direct_total':919,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['acquisition_wording']+=' 115번 에텔 터보/속성/파이널 헤븐/플래티넘 피스트/럭 업5개도 손에 넣었다로 검토해 누적259개.속성·최종오의의 원문 무느낌표2개 보존.'
p['outstanding_checks'].append('115 폭14곳·새글리프/실기미확인.현재한글/바이트23위치·창6위치세디스크값보관.원본빈생략9개확인·물리5782/추출5773구별.과거남매와현재익명망토정체확정안함.플래티넘피스트·럭업전체아이템/연구분류카피공식직접출전미확인.미호출5보류.지역독해249/미독해5524·직접919중458초안/461남음.')
p['next']='신라 저택 재방문과 빈센트·지하 기록·탈출 회상을 읽고 번역한다.이전에 검토한5년전 저택 회상은중복제외하고현재/후반/선택분기를원본호출로구별한다.이어서니블산길·후반전반·모든디스크와비필드문구를계속한다.'
p['next_evidence']=f'115번49발행→고유필드7169/13118={a["percent"]}%.출력115·전투668·튜토360·획득259.니블60맵919직접중458발행/461남음.읽음249/추출5773·빈생략9별도.모든구간완료후지휘자채팅보고요청은미전송보존.디스크1전체미완료·목표active.'
assert p['completion_report_request']==load('completion-report-request.json')
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
dest.write_text(text,encoding='utf-8');(w/'events-batch-115-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['nibel_homes_piano_letter_review_115']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-115.json',plan),('nibel-prior-proposal-disc-context-115.json',prior),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-115-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==7185
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':114,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':49,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':259,'disc1_story_complete':False,'source_current_slots_read_region':249,'source_current_slots_unread_region':5524,'region_direct_published':458,'region_direct_total':919,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-115-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'기존114개불변','니블남은행',461)
