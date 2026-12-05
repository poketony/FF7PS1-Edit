from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text('utf-8-sig'));save=lambda n,obj:(w/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-128-checks.json');rows=L('events-batch-128-proposals.json');plan=L('nibel-reading-plan-128.json');prev=L('events-batch-127-publication-checks.json')
assert len(p['outputs'])==127 and a['translated_unique_ids']==7666 and a['published_field_row_counter']==7677 and a['per_output_display_row_sum']==7682 and p['unique_field_coverage']==a
assert len(rows)==58 and c['stats']=={'keep':18,'edit':40}and c['ask_calls']==c['acquisition']==0 and len(c['width_warnings'])==11
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and len(L('nibel-official-references-128.json'))==11 and len(L('nibel-cross-edition-comparison-128.json'))==9 and len(L('nibel-gate-modern-scene-reading-128.json')['rows'])==31
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())and sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in L(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]];keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==58
for m,ids in plan['selected_batch_128_ids'].items():
 done=set()
 for k,v in plan['maps'][m].items():
  if 'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 assert not set(ids)&done
indexed=set()
for l in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 q=json.loads(l)
 if q['original_references']:indexed.add((q['field'],q['string_id']))
assert keys<=indexed
for r in rows:
 m=r['field'];i=r['string_id'];assert r['apply']is False
 for d in range(3):
  q=ds[d][m][i]
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k]
  for k,k2 in [('current_by_disc','korean'),('current_hex_by_disc','patched_hex'),('current_windows_by_disc','patched_windows'),('current_references_by_disc','patched_references')]:assert r[k][str(d+1)]==q[k2]
assert plan['decoded_source_read_record_count']==857 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==4914 and plan['current_read_record_count']==859 and 857+2+4914==5773
assert sum(len(q['source_read_ids_this_review'])for q in plan['maps'].values())==857 and sum(len(q['source_unread_ids_this_review'])for q in plan['maps'].values())==4914

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
assert len(c['previous30_reused'])==7 and sum(q['JP_hex_KO_exact']for q in c['previous30_reused'])==6 and c['source5_presentation_diff_not_word_change']
body=[(w/'events-batch-128-intro.md').read_text('utf-8-sig').rstrip(),'','## 번역 대조58개','','현재 열은 디스크1 추출 스냅숏이다. `␠`는 행 첫 공백이고 JSON에는 실제 공백을 보존했다. 같은 ID의 여러 MES 호출은 하나의 문자열로 센다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 현재 본문의 세 디스크 차이7곳','','다른 줄·페이지와 비어 있거나 의미 불명인 추출값도 보존했다. 실제 진행 중 표시 오류로 단정하지 않는다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
for m,i in c['current_variants_selected58']['korean']:body.append('| '+' | '.join([m+'/'+str(i)]+[code(ds[d][m][i]['korean'])for d in range(3)])+' |')
body+=['','## 공식 원시 대조 행','','같은 원문의 그대로 쓰는 기준, 어구가 같은데 표시만 다른 경우, 실제 발화·상대·시점이 다른 용례를 구별해 사용했다. 단순 정규화 후보를 판단 근거로 삼지 않았다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 앞선 초안과의 연결','','| 이번 위치 | 앞선 위치 | 확인 |','|---|---|---|','| GATE2/1·2·3·4·6·7 | 30 · GATE/같은ID | 일본어·바이트·한국어6개 동일 |','| GATE2/5 | 30 · GATE/5 | 실제 어구 동일. 어머니 이름 뒤 표시만 닫힘·페이지·다음 열림으로 반영 |','| GATE/27 | 127 · B1·B12/23 | 幻覚/幻와 は 차이 기록. 알고 있으면·아무것도 두렵지 않아를 연결 |','| GATE/37 | 127 · B1·B12/20 | くだらない를 시시해/시시한으로 연결 |','| GATE2/30 | 123 · NVMKIN22/79·80 | 오지 않았다는 인식이 와 줬다는 인식으로 바뀌는 흐름. 부정과 긍정·시점 차이를 지우지 않음 |','','## 원본 분기 확인','','GATE2는0466·04a0 비교 뒤 여러 제어 루틴으로 나뉘며,1~7은cefiros/4 안에서도 표시된다. 그 안의4는 원작 CLOUD 이름 삽입이므로 루틴 소유자와 표시 화자를 혼동하지 않았다. 전체 호출 도달성과 모델의 실물까지 확인한 것은 아니다. NIVL_2는049e로 갱신하고0144로 이동한다. 수치만으로 이야기를 확정하지 않고 실제 대사와 앞뒤를 함께 읽었다.','','## 지역 재검토 독해 범위','','| 지도 | 저장 | 이번지역재검토누적 | 이번선정 | 미독해 |','|---|---:|---:|---:|---:|']
for m in plan['selected_batch_128_maps']:
 q=plan['maps'][m];body.append(f"| {m} | {q['slots']} | {len(q['source_read_ids_this_review'])} | {sum(n==m for n,i in keys)} | {len(q['source_unread_ids_this_review'])} |")
body+=['','857유효+2종단경계+4914미독해=5773은114번부터의 동시 재검토 수치다. 앞선 초안 전부의 독해 누계와 같지 않으며, 미독해 레코드 수를 미번역 이벤트 수로 바꾸어 해석하지 않는다. 상세 ID는 읽기 계획에 남겼다.','','## 표시 폭 확인11곳','','공식 문구·조사·원작 줄을 유지했다. GATE2/2는 공식 문구 보존·레이아웃 미결로 표시했고 창·폰트 검수 전에는 축약이나 추가 줄을 확정하지 않는다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','원문 바이트·참조와 세 디스크 현재 바이트·창·참조는 제안 JSON에 보관했다. 새 글리프 매핑·실제 구동 검수는 수행하지 않았다.']
text='\n'.join(body)+'\n';assert text.count('| **')==58
name='128-니블헤임-입구의-환영과-기억-확인.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch_128_maps']:plan['maps'][m]['published_new_ids_128']=sorted(i for n,i in keys if n==m)
metric_note='source_read_ids_this_review와857/4914는114번부터의원문·현재동시재검토범위.기발행30~35등전체의역사적독해누계나미번역이벤트총수와같지않음.원작직접참조초안유무919ID와구별.'
plan.update(published_direct_after_128=919,pending_direct_after_128=0,published_output_128=name,reading_metric_note=metric_note);plan.setdefault('publications',{})['128']={'direct':58,'maps':plan['selected_batch_128_maps']}
covered=pending=0
for m,q in plan['maps'].items():
 done=set()
 for k,v in q.items():
  if'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 direct={i for i,r in ds[0].get(m,{}).items()if r['original_references']};covered+=len(direct&done);pending+=len(direct-done)
assert covered==919 and pending==0
count=7724;a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7735,per_output_display_row_sum=7740);a['per_output'][name]=58;a['legacy_row_counter_note']='출력별 표시행 합계7740. 기존 누적7735는35번에서08번 재수록5행을 제외하며 고유ID7724와 구별한다.'
p['outputs'].append({'name':name,'description':f'니블입구·기억확인58(수정40유지18),획득·ASK0.30가족6쌍JP·hex·KO동일/5어구동일페이지차이만/127안심·시시하다되받기/티파의부재단언과후반인식변화·리버스의한정/상대/시점구별/나제·부정확인·何起きても不思議なし의미보존.公式11·현대31比較9·원시전체exact0.현재본문7곳차이보관.폭11중4창초과/공식GATE2/2문구그대로215/183레이아웃미결.지역동시재검토857+경계2/4914미독해는기발행독해누계와구별.니블919/919직접참조ID초안·전투/미참조전부완료의미아님.고유필드7724={a["percent"]}%전투668튜토360획득276.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_128']=plan;p['nibel_reading_metric_note_128']=metric_note
notes=L('nibel-gate-memory-decision-notes-128.json');notes.update(status='128번58개초안발행. 지역 원작 직접 참조919ID 초안이 모두 있음. 공식 문구1곳 레이아웃 미결·표시폭11·모델과동적도달성·실기는검수로남김.',published_output=str(dest),direct_stats=c['stats'],published_unique_field_coverage_after=count);notes.pop('published_unique_field_coverage_still',None);p['nibel_gate_memory_preparation_128']=notes
p['nibel_gate_memory_review_128']={**c,'new_field_coverage':58,'region_direct_published':919,'region_direct_total':919,'acquisition_total_after_publication':276,'reading_metric_note':metric_note,'no_build_or_execution':True}
p['nibel_field_reference_coverage_128']={'scope':'니블60개캐시지도중원문스크립트직접참조문자열ID','original_direct_ids':919,'drafted_ids':919,'pending_direct_ids':0,'source_reading_plan_maps':len(plan['maps']),'physical_maps_cached':60,'current_review_source_read':857,'current_review_nontext_verified':2,'current_review_source_unread':4914,'reading_metric_note':metric_note,'does_not_mean_whole_story_battle_or_all_stored_text_complete':True,'runtime_checked':False,'apply':False}
p['outstanding_checks'].append('128 폭11중GATE/48약203/창192,GATE2/2公式215/183,GATE2/28 198/196,NIVL2/2 172/164초과추정.公式GATE2/2문구·원작한줄그대로레이아웃미결·축약줄추가안함.공유가족루틴전체동적도달성/모델미확인CLOUD보존.니블원작직접참조919ID초안있음·전투/전체저장문구/디스크1전체완료아님.857+경계2/4914는이번지역동시재검토이지역사적독해누계가아님.글리프·실기미검수.')
p['next']='니블산·신라저택의원본조우표와전투호출을세디스크에서확인해실제사용진형·적·메시지·기술명의번역범위를잡는다.이미번역한전투ID중복을제외하고새초안을작성한다.이후아직초안없는모든구간을계속하며전체완료뒤에만지휘자에게보고한다.'
p['next_evidence']=f'128번58개발행→고유필드7724/13118={a["percent"]}%.출력128·전투668·튜토360·획득276.니블원문직접참조919/919초안있음.857유효동시재검토/2종단경계/4914이번재검토미독해는전체번역누계와구별.기존127출력·추출캐시불변.니블전투범위확인다음.전체완료후지휘자보고요청미전송·디스크1전체미완료·목표active.'
e={'status':'128번58개초안발행','output':str(dest),'primary_character_context':'https://jp.finalfantasy.com/titles/finalfantasy7/','interpretation':'고향이없다는세피로스의말과두사람이같은고향을기억한다는안심,말하기를두려워하던티파의단언과나중의인식정정을구별.이야기속주장·자기방어와서술자의사실판정을혼동하지않음.원작과리버스의필러/청자/한정/정보공개시점차이를기록.','official_raw_rows':11,'modern_full_scenes_rows_read':31,'comparison_pairs':9,'raw_full_exact_official':0,'official_text_layout_pending':c['official_text_layout_pending'],'reading_metric_note':metric_note,'runtime_checked':False,'apply':False}
assert p['completion_report_request']==L('completion-report-request.json')
dest.write_text(text,encoding='utf-8');(w/'events-batch-128-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_gate_memory_review_128']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-128.json',plan),('nibel-gate-memory-decision-notes-128.json',notes),('nibel-context-evidence-128.json',e),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,obj)
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7740 and dest.read_bytes()==(w/'events-batch-128-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':127,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':58,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':276,'disc1_story_complete':False,'source_valid_read_region':857,'source_verified_non_text_region':2,'source_unread_region':4914,'current_read_region':859,'reading_metric_note':metric_note,'region_direct_published':919,'region_direct_total':919,'official_text_layout_pending':c['official_text_layout_pending'],'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
save('events-batch-128-publication-checks.json',report);print('저장',name,'고유필드',count,'대조율',a['percent'],'기존127출력·캐시불변','니블원작참조초안',919,'미발행',pending)
