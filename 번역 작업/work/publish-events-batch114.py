from pathlib import Path
from hashlib import sha256
import copy,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
rows=load('events-batch-114-proposals.json');held=load('events-batch-114-held.json');c=load('events-batch-114-checks.json');p=load('event-translation-progress.json');a=load('translation-progress-audit.json');plan=load('nibel-reading-plan-114.json')
assert len(p['outputs'])==113 and a['translated_unique_ids']==7062 and a['published_field_row_counter']==7073 and a['per_output_display_row_sum']==7078
assert len(rows)==58 and len(held)==5 and c['stats']=={'edit':51,'keep':7,'acquisition':3,'ask_calls':4}and len(c['width_warnings'])==12
assert plan['previously_published_direct_ids']==351 and plan['pending_direct_before_114']==568 and plan['source_current_slots_read_this_review']==125
assert p['completion_report_request']['target_thread_id']=='01a23706-a72a-71f0-bf0e-3805702ae9a2'and p['completion_report_request']['sent']is False
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==58 and all(r['apply']is False for r in rows+held)
for m,i in keys:assert i not in plan['maps'][m]['published_before_114_ids']
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in plan['source_caches_sha256'].items())
ds=[load(f'events-extraction-nibel-revisit-disc{d}.json')for d in (1,2,3)]
for r in rows:
 for d in range(3):
  q=ds[d][r['field']][r['string_id']]
  for key in ['japanese','japanese_hex','original_references']:assert r[key]==q[key],(r['field'],d,key)
  assert r['current_by_disc'][str(d+1)]==q['korean']and r['current_hex_by_disc'][str(d+1)]==q['patched_hex']and r['current_windows_by_disc'][str(d+1)]==q['patched_windows']and r['current_references_by_disc'][str(d+1)]==q['patched_references']
lookup={(r['field'],r['string_id']):r for r in rows}
one=lookup['NIVINN_1.DAT',36];two=lookup['NIV_W.DAT',14];assert one['japanese']==two['japanese']and one['japanese_hex']==two['japanese_hex']and one['text']==two['text']
assert not c['punctuation_exceptions']and len(c['numeric_display_exceptions'])==2
assert len(c['current_variants']['korean']['locations'])==len(c['current_variants']['patched_hex']['locations'])==8 and len(c['current_variants']['patched_windows']['locations'])==2
assert '나는 당신 같은 사람은 몰라'in lookup['NIV_W.DAT',9]['text']and'기억'not in lookup['NIV_W.DAT',9]['text']
assert lookup['NIV_W.DAT',13]['current']==''and lookup['NIV_W.DAT',13]['current_by_disc']['2']
assert lookup['NIV_W.DAT',13]['text'].count('됐어요됐어요')==2 and lookup['NIV_W.DAT',13]['text'].count('끝이야')==3
assert all('손에 넣었다!'in r['text']for r in rows if '手にいれた!'in r['japanese']or'手に入れた!'in r['japanese'])
def code(t):
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-114-intro.md').read_text('utf-8').rstrip(),'','## 니블헤임 재방문과 후반의 주민 대화','','현재 열은 디스크1 기준이다. 다른 디스크의 값은 아래 변형 표와 제안 JSON에서 확인할 수 있다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 · 디스크1 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 개별 공식 대조 행','','같은 이름·어휘와 다른 사건 전체의 참고를 구별한다. 시드의 주어가 바뀌는 후보 등 배제 판단은 별도 비교 JSON에 원시 문구를 보관했다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 보류 슬롯','','직접 호출 없는 저장5개는 읽었지만 새로 활성화하지 않는다.34번의 が見てる라는 원문 표기도 임의로 고치지 않고 저장한다.','','| 위치 | 일본어 | 현재 디스크1 | 처리 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
body+=['','## 디스크별 현재 한글 변형','','이미34번에서 검토한 NIV_W/0~4도 현재 변형을 읽어 보관했다. 이것을 새 번역ID로 세지 않는다. 원본 정적 참조가 있다고 모든 디스크 정상 진행에서 같은 장면이 노출된다고 주장하지 않는다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 | 이번/기존 제안 |','|---|---|---|---|---|']
prior={(r['field'],r['string_id']):r for r in load('nibel-prior-proposal-disc-context-114.json')}
for m,i in c['current_variants']['korean']['locations']:
 r=lookup.get((m,i));values=r['current_by_disc']if r else {str(d+1):ds[d][m][i]['korean']for d in range(3)};ko=r['text']if r else prior[m,i]['text']+' (기존34번)'
 body.append('| '+' | '.join([f'{m}/{i}']+[code(values[str(d)])for d in [1,2,3]]+[code(ko)])+' |')
body+=['','## 디스크별 기존 창 차이','','제안 폭은 세 디스크의 가장 좁은 창을 기준으로 확인했다.','','| 위치 | 디스크1 창 폭px | 디스크2 창 폭px | 디스크3 창 폭px |','|---|---|---|---|']
for m,i in c['current_variants']['patched_windows']['locations']:
 r=lookup[m,i];f=lambda k:', '.join(str(v['width'])for v in r['current_windows_by_disc'][k])or'—'
 body.append(f"| {m}/{i} | {f('1')} | {f('2')} | {f('3')} |")
body+=['','## 표시 폭 확인 항목','','기본 이름 기준 추정이다. 조사·공식 이름·의도된 반복을 폭 때문에 줄이지 않았다. 새 글리프 매핑과 실제 표시는 별도 확인이 필요하다.','','| 위치 | 제안px | 세 디스크 최소 창px | 현행 디스크1 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==58
name='114-니블헤임의-부인하는-주민들.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_114=409,pending_direct_after_114=510,published_output=name);plan.setdefault('publications',{})['114']={'direct':58,'maps':plan['selected_batch_114_maps']}
for m in plan['selected_batch_114_maps']:plan['maps'][m]['published_new_ids_114']=sorted(i for n,i in keys if n==m)
count=a['translated_unique_ids']+58;assert count==7120
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7131,per_output_display_row_sum=7136)
a['per_output'][name]=58;a['legacy_row_counter_note']='출력별 표시행 합계7136. 기존 누적7131은35번에서08번 재수록5행을 제외하며 고유ID7120과 구별한다.'
p['outputs'].append({'name':name,'description':f'니블광장30/여관후기15/만물상13=58(수정51유지7)·ASK4·획득3·미참조5보류·기존25중복제외.기억과화재부인의차이/동료별추궁·동행어투/캐트시표시8·14·21의pc06/07공유미확정/시드후보주어반대배제·원작비밀유지고백vs현대요양소/회사월급·모른다는한계/반복2+3·검은망토더듬음·手にいれた일괄.공식14원시·현대문맥50·판단6쌍·같은검은망토/엘릭서원문hex한국어확인.3디스크원문동일·현재8/창2변형·후반D1공백은런타임오류단정안함·폭12.60맵인벤토리5773저장/919직접/기발행351+58=409/후속510·독해125미독해5648.고유필드7120={a["percent"]}%전투668튜토360획득254.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_114']=plan
p['nibel_return_residents_review_114']={'direct_reviewed':58,'stats':c['stats'],'stats_basis':c['stats_basis'],'held_locations':[[r['field'],r['string_id']]for r in held],'already_published_not_recounted':c['already_published_not_recounted'],'original_all3_equal':True,'current_variants':c['current_variants'],'raw_official_rows_read':14,'modern_arrival_rows_read':50,'comparison_pairs':6,'width_flags':12,'same_blackcloak_exclamation_JP_hex_KO':True,'same_elixir_111_JP_hex_KO':True,'blank_disc1_late_text_not_claimed_runtime_error':True,'party_PC06_PC07_shared_display_rows':[8,14,21],'punctuation_exceptions':[],'numeric_display_exceptions':c['numeric_display_exceptions'],'source_current_slots_read_this_review':125,'region_cached_slots':5773,'region_unread_slots_this_review':5648,'region_direct_published':409,'region_direct_total':919,'acquisition_total':254,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
p['acquisition_wording']+=' 114번 마인드 업/럭 업/엘릭서3개도 손에 넣었다!로 검토해 누적254개.'
p['outstanding_checks'].append('114 폭12곳·새글리프/실기미확인.현재한글/바이트8위치·창2위치세디스크값보관.후반NIV_W/13의D1공백은정상진행표시오류단정안함.캐트시표시8/14/21을pc07도공유하는원본호출불확실성.마인드업/럭업전체공식출전미확인.여관未참조5보류.니블60맵5773저장중이번125독해/5648미독해표시·직접919중409초안/510남음.'.replace('未참조','미참조'))
p['next']='니블헤임의 클라우드 집·티파 집·작은 남매가 살던 집의 현재 재방문과 후반 문구를 읽는다.주민 부인/재건 기록/잔간의 편지/피아노 분기를 원본 시점과 실제 호출로 구별해 번역하고 신라 저택·빈센트·산길과 후반 전반을 계속한다.'
p['next_evidence']=f'114번58발행→고유필드7120/13118={a["percent"]}%.출력114·전투668·튜토360·획득254.니블57문자열맵+3개0문자열맵인벤토리·5773저장/919직접/409발행.이번125독해·미독해5648.다음집들6+22+21=49새직접후보.완료보고는모든구간완료뒤지휘자채팅으로보내도록사용자승인기록.디스크1전체미완료·목표active.'
dest.write_text(text,encoding='utf-8');(w/'events-batch-114-review.md').write_text(text,encoding='utf-8')
h=sha256(dest.read_bytes()).hexdigest();p['nibel_return_residents_review_114']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-114.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-114-review.md').read_bytes()and p['unique_field_coverage']==a and sum(a['per_output'].values())==7136
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':113,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':plan['source_caches_sha256'],'new_field_coverage':58,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':254,'disc1_story_complete':False,'source_current_slots_read_this_review':125,'source_current_slots_unread_this_review':5648,'region_direct_published':409,'region_direct_total':919,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-114-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('保存'.replace('保存','저장'),name,'고유필드',count,'대조율',a['percent'],'기존113개불변','니블남은행',510)
