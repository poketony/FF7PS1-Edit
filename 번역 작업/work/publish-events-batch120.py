from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-120-checks.json');rows=L('events-batch-120-proposals.json');held=L('events-batch-120-held.json');plan=L('nibel-reading-plan-120.json')
assert len(p['outputs'])==119 and a['translated_unique_ids']==7371 and a['published_field_row_counter']==7382 and a['per_output_display_row_sum']==7387
assert len(rows)==38 and c['stats']=={'edit':37,'keep':1}and c['acquisition']==0 and c['ask_calls']==0 and len(held)==10 and len(c['width_warnings'])==11
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and c['source_current_records_read_draft_maps']==48
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']}
cache_hashes={**plan['source_caches_sha256'],**plan['outside_region_context_cache_sha256_118'],**plan['outside_region_zack_escape_cache_sha256_120']}
assert all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in L(f'events-extraction-zack-escape-disc{d}.json').items()}for d in [1,2,3]]
keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==38
oldkeys=set()
for name in old_hashes:
 for m,i in re.findall(r'\*\*([A-Z0-9_]+\.DAT)/(\d+)\*\*',Path('outputs',name).read_text(encoding='utf-8-sig')):oldkeys.add((m,int(i)))
assert not keys&oldkeys
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed
for r in rows:
 m=r['field'];i=r['string_id'];assert r['apply']is False
 for d in range(3):
  q=ds[d][m][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[k2]
assert all(r['text']==''and r['apply']is False and not r['original_references']for r in held)
assert plan['decoded_source_read_record_count']==555 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==5216 and 555+2+5216==5773
assert len(L('nibel-official-references-120.json'))==6 and len(L('nibel-cross-edition-comparison-120.json'))==3
for m in ['ZTRUCK.DAT','MIDGAL.DAT']:
 for i,r in ds[1][m].items():
  for k in ['korean','patched_hex','patched_windows']:assert r[k]==ds[2][m][i][k]

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-120-intro.md').read_text(encoding='utf-8-sig').rstrip(),'','## 번역 대조38개','','현재 열은 디스크1 추출 스냅숏이다. 같은 두 지도의 디스크2·3 현재 본문·바이트·창은 서로 같지만 디스크1과는 다르다. 그 차이를 아래에 보관하며 실제 구동 오류를 단정하지 않는다. `␠`는 행 첫 공백이고 제안 JSON에는 실제 공백이 들어 있다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 현재 한글의 디스크별 차이','','본문이 달라지는 모든 위치를 보관한다. 원본 일본어·바이트·호출은 세 디스크 모두 같다. 후반 전용 이벤트가 다른 디스크에서 깨져 추출된 사실을 정상 진행의 표시 오류와 동일시하지 않는다.','','| 위치 | 디스크1 | 디스크2·3 |','|---|---|---|']
for m,i in c['current_variants_within_read48']['korean']:body.append('| '+' | '.join([m+'/'+str(i),code(ds[0][m][i]['korean']),code(ds[1][m][i]['korean'])])+' |')
body+=['','## 공식 원시 대조 행','','이번6행은 명칭·말투·상태 참고 자료다. 문장 전체의 일본어가 완전히 일치한 것으로 표시하지 않는다. 크라이시스 코어의 대응 중요 대사4개는 직접 대조 출전 미확보로 남겨 두었다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 직접 호출 없는10개','','모두 원문·현재를 읽었으나 이번 지도에서 부르지 않아 새 초안 완료로 세지 않는다. 다른 지도에 저장된 같은 문구나 원래 사용 가능성을 전역 미사용이라고 단정하지 않는다. MIDGAL/7의 잭스 호명도 호출 없는 상태 그대로 남겼다.','','| 위치 | 일본어 | 디스크1 현재 | 디스크2·3 현재 | 처리 |','|---|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current_by_disc']['1']),code(r['current_by_disc']['2']),r['reason']])+' |')
body+=['','## 읽기 범위와 별도 예약','','| 구분 | 저장·독해 | 이번 새 초안 | 직접 호출 없어 보류 |','|---|---:|---:|---:|']
for m in ['ZTRUCK.DAT','MIDGAL.DAT']:body.append(f'| {m} | {len(ds[0][m])} | {sum(n==m for n,i in keys)} | {sum(r["field"]==m for r in held)} |')
body+=['| MDS7ST33.DAT | 32 | 0·121번 예약 | 0 |','| SININB34/35/36·NIVGATE4 | 24 | 0·먹이1개118번 기발행 | 23 |','','니블 지역 유효555 + 종단 경계2 + 일반 미독해5216 =5773. 현재557확인. 외부 세 지도80은 지역 합계에 합치지 않았고, 원본 실패85개 필드도 임의로 완료 처리하지 않았다. 니블 지역 직접 발행636/919·나머지283은 이번38개가 외부 지도이므로 바뀌지 않는다.','','## 표시 폭 확인11곳','','기본 글꼴 추정이며 실제 새 글리프 매핑이나 구동 검수를 대신하지 않는다. 원작 제어와 조사를 줄여 창에 맞추지 않았다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
text='\n'.join(body)+'\n';assert text.count('| **')==38
name='120-잭스와-클라우드의-탈출-회상.md';dest=Path('outputs')/name;assert not dest.exists()
plan.update(published_direct_after_120=636,pending_direct_after_120=283,published_output_120=name);plan.setdefault('publications',{})['120']={'direct':0,'outside_region_direct':38,'maps':['ZTRUCK.DAT','MIDGAL.DAT']};plan['outside_region_zack_escape_context_120'].update(published_now=38,published_120=38,station_reserved_121=32)
count=a['translated_unique_ids']+38;assert count==7409
a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7420,per_output_display_row_sum=7425);a['per_output'][name]=38;a['legacy_row_counter_note']='출力別表示行合計7425.기존누적7420은35번에서08번재수록5행을제외하며고유ID7409와구별한다.'
p['outputs'].append({'name':name,'description':f'잭스트럭35/미드가르근교병사3=38(수정37유지1)·ASK0획득0·직접미호출10별도.뭐든지→해결사말장난/보수조건/나는→우리는/친구동행약속/원작복수여자애들유지/지휘관의판단과객관적진단구별.공식6比較3·CC중요4직접정식대조미확보·현대생존과유언이식안함.원본연결0x030c·030f·0310·0312·030e·0131확인.추가3맵80독해/역32후속예약.니블555유효독해+경계2/미독해5216·636/919직접발행283남음.폭11·옷대사277/창246표시검수.고유필드7409={a["percent"]}%전투668튜토360획득268.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_120']=plan
p['nibel_zack_escape_review_120']={**c,'new_field_coverage':38,'region_direct_published':636,'region_direct_total':919,'outside_region_direct_published':38,'acquisition_total_unchanged':268,'no_build_or_execution':True}
p['outstanding_checks'].append('120 폭11곳·옷농담2번277px/창246px를문구/조사축약없이표시검수로남김.CC중요대사33/36/38/40의정식JP/KR직접대응본문미확보·공식일치주장안함.관련공식프로필과제작진인터뷰를맥락근거로사용.역티파회상32독해후121예약.추가지역공유23독해→555유효+경계2/5216미독해.외부80은지역5773에합치지않음.실기·글리프미확인.')
p['next']='별도 MDS7ST33의 티파·클라우드 역 재회 회상32개를121번으로 검토한다.현재Tifa복합독백의지나친종결반복·원문여운차이·5년/7년기억불일치·현재디스크별추가줄을확인하고리메이크/리버스와원작의동기차이를기록한다.이후니블산283남은직접대사와지역전투·모든후속구간을계속한다.'
p['next_evidence']=f'120번38발행→고유필드7409/13118={a["percent"]}%.출력120·전투668·튜토360·획득268.니블919직접중636발행283남음(이번외부38별도).555유효본문독해/2종단경계/5216일반미독해.전체완료후지휘자보고요청미전송.디스크1전체미완료·목표active.'
e=L('nibel-context-evidence-120.json');e.update(status='120번38개초안발행·CC대응과표시검수는명시한대로미확정',output=str(dest));notes={'status':'38개초안발행·직접미호출10별도·역회상32다음예약','output':str(dest),'character_reasoning':'work/events-batch-120-intro.md','official_raw_rows':6,'comparison_pairs':3,'pending_CC_direct_comparison_ids':[33,36,38,40],'width_flags':11,'older_outputs_modified':False,'no_build_or_execution':True}
assert p['completion_report_request']==L('completion-report-request.json')and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())
dest.write_text(text,encoding='utf-8');(w/'events-batch-120-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_zack_escape_review_120']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-120.json',plan),('nibel-context-evidence-120.json',e),('nibel-zack-escape-decision-notes-120.json',notes),('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7425 and dest.read_bytes()==(w/'events-batch-120-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==v for n,v in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==v for n,v in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':119,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':38,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total_unchanged':268,'disc1_story_complete':False,'source_valid_read_region':555,'source_verified_non_text_region':2,'source_unread_region':5216,'current_read_region':557,'region_direct_published':636,'region_direct_total':919,'outside_region_direct_published':38,'station_direct_reserved_121':32,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
(w/'events-batch-120-publication-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('저장',name,'고유필드',count,'대조율',a['percent'],'기존119산출물·원본캐시불변','다음역회상32')
