from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text('utf-8-sig'));save=lambda n,obj:(w/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-127-checks.json');rows=L('events-batch-127-proposals.json');plan=L('nibel-reading-plan-127.json');prev=L('events-batch-126-publication-checks.json')
assert len(p['outputs'])==126 and a['translated_unique_ids']==7629 and a['published_field_row_counter']==7640 and a['per_output_display_row_sum']==7645 and p['unique_field_coverage']==a
assert len(rows)==37 and c['stats']=={'edit':33,'keep':4}and c['ask_calls']==c['acquisition']==0 and len(c['width_warnings'])==7
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and len(L('nibel-official-references-127.json'))==4 and len(L('nibel-cross-edition-comparison-127.json'))==4 and c['official_selected_rows_read']==4
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())and sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in L(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]];keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==37
for m,ids in plan['selected_batch_127_ids'].items():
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
assert plan['decoded_source_read_record_count']==825 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==4946 and plan['current_read_record_count']==827 and 825+2+4946==5773
assert sum(len(q['source_read_ids_this_review'])for q in plan['maps'].values())==825 and sum(len(q['source_unread_ids_this_review'])for q in plan['maps'].values())==4946

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
assert len(c['previous35_JP_hex_KO_equal'])==10 and c['new_JP_hex_KO_equal_pairs']==12 and c['new_same_words_different_quote_pair_23']
body=[(w/'events-batch-127-intro.md').read_text('utf-8-sig').rstrip(),'','## 번역 대조37개','','현재 열은 디스크1 추출 스냅숏이다. `␠`는 행 첫 공백이고 제안 JSON에는 실제 공백을 보존했다. 원작에 없는 화자 이름표를 보충하지 않았다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 읽은47개 중 현재 본문 차이16곳','','B1/2·3은 기발행35번의 맥락이며 이번 새37개에 세지 않는다. 비어 있는 현재 본문·디코딩 차이만으로 실제 진행 오류라고 단정하지 않는다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
for m,i in c['current_variants_read_direct47']['korean']:body.append('| '+' | '.join([m+'/'+str(i)]+[code(ds[d][m][i]['korean'])for d in range(3)])+' |')
body+=['','## 공식 원시 대조 행','','공식 이름과 말투·핵심 표현의 근거를 남기되 다른 일본어 명령을 원작에 새로 넣지 않는다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 원작 내부 재사용 확인','','| 대상 | 확인 |','|---|---|','| B12/0·2~10 ↔ 기발행35 B1/같은ID | 일본어·바이트·한국어10개 일치 |','| B1/11~22 ↔ B12/11~22 | 일본어·바이트·한국어12쌍 일치 |','| B1/23 ↔ B12/23 | 실제 어구·어미와 한국어 어구 일치. 두 번째 페이지 첫 문자「/공백 차이만 보존 |','','23번의 원작 전체52바이트 중 오프셋29만 DD/3F로 다르다. 자동 정규화의 일치 결과만으로 판정하지 않고 실제 두 원문을 함께 읽었다.','','## 후반 별도 분기','','B12/0x060e의 진행값04a0 분기는 /24를 표시하고0x068b에서04a2로 갱신한 뒤0x0690에서0144로 이동한다. 원본 바이트와 공개 역분석 이름표의 증거를 구별했다. 다른 초기·환영 분기의 공통 대사까지 후반 실제 기억 하나로 합치지 않는다.','','## 독해 범위','','| 지도 | 저장 | 직접 참조 독해 | 새 초안 | 기발행 맥락 | 미독해 |','|---|---:|---:|---:|---:|---:|']
for m in plan['selected_batch_127_maps']:
 q=plan['maps'][m];read=len(q['source_read_ids_this_review']);new=sum(n==m for n,i in keys);body.append(f"| {m} | {q['slots']} | {read} | {new} | {read-new} | {len(q['source_unread_ids_this_review'])} |")
body+=['','각 지도 /1은 읽지 않았으며 직접 참조가 없다는 사실만으로 전체 실행에서 절대 쓰이지 않는다고 확정하지 않는다. 지역 동시독해는825유효+2종단경계+4946미독해=5773이다.','','## 표시 폭 확인7곳','','변경 문구는 현행보다 길어지지 않아도 여유16px 미만이면 표시했다. 창 초과 추정은 모두 포함한다. 전체 문구·조사·원작 제어를 유지한 검수 대상이다.','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','원문 바이트·참조와 세 디스크 현재 바이트·창·참조는 제안 JSON에 함께 보관했다.']
text='\n'.join(body)+'\n';assert text.count('| **')==37
name='127-불타는-마을의-회상과-환영.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch_127_maps']:plan['maps'][m]['published_new_ids_127']=sorted(i for n,i in keys if n==m)
plan.update(published_direct_after_127=861,pending_direct_after_127=58,published_output_127=name);plan.setdefault('publications',{})['127']={'direct':37,'maps':plan['selected_batch_127_maps']}
covered=pending=0
for m,q in plan['maps'].items():
 done=set()
 for k,v in q.items():
  if'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 direct={i for i,r in ds[0].get(m,{}).items()if r['original_references']};covered+=len(direct&done);pending+=len(direct-done)
assert covered==861 and pending==58
count=7666;a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7677,per_output_display_row_sum=7682);a['per_output'][name]=37;a['legacy_row_counter_note']='출력별 표시행 합계7682. 기존 누적7677은35번에서08번 재수록5행을 제외하며 고유ID7666과 구별한다.'
p['outputs'].append({'name':name,'description':f'불타는마을회상·환영37(수정33유지4),획득·ASK0.B12/0·2~10은35동일JP·hex·KO10재사용/새11~22동일12쌍/23은원작52바이트중29DD/3F하나차이·한국어말그대로형태만보존/유피スゴイ참상감탄/바레트코렐·빈센트잠맥락/후반04a0→24→04a2→0144별도연결.공식4比較4·원시전체exact0.원문47직접독해중10기발행맥락·49저장중2미독해.현재차이선정14/독해16.폭7중2창초과.지역825+경계2/4946미독해·861/919발행58남음.고유필드7666={a["percent"]}%전투668튜토360획득276.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_127']=plan
notes=L('nibel-fire-revisit-decision-notes-127.json');notes.update(status='127번37개초안발행. 같은 원문 재사용과23의형태 차이 및후반 별도경로를확인. 폭7곳·게임표시와지도이동은실기미검수.',published_output=str(dest),direct_stats=c['stats']);p['nibel_fire_revisit_preparation_127']=notes
p['nibel_fire_revisit_review_127']={**c,'new_field_coverage':37,'region_direct_published':861,'region_direct_total':919,'acquisition_total_after_publication':276,'no_build_or_execution':True}
p['outstanding_checks'].append('127 폭7중B12/6약180/창152·B12/10약127/창117초과추정.기존35동일한국어·원작제어전체유지.37선정본문차이14/47독해중16·실기오류단정안함.후반04a0→24→04a2→0144코드확인/이름대응은공개역분석표참고.각지도1은미독해·절대미사용단정안함.지역861/919발행58남음·글리프·실기미검수.')
p['next']='니블 지역의 남은 직접 참조58개(NIVGATE28개/NIVGATE2 26개/NIVL_2 4개)를 읽고 방문·후반 분기와 인물 말투를 대조한다. 이어 니블 전투와 남은 모든 구간을 계속하고 전체 완료 뒤에만 지휘자 보고를 보낸다.'
p['next_evidence']=f'127번37개발행→고유필드7666/13118={a["percent"]}%.출력127·전투668·튜토360·획득276.니블919직접중861발행58남음.825유효본문독해/2종단경계/4946일반미독해.기존126출력·추출캐시불변.전체완료후지휘자보고요청미전송·디스크1전체미완료·목표active.'
e={'status':'127번37개초안발행','output':str(dest),'primary_character_context':'https://jp.finalfantasy.com/titles/finalfantasy7/','technical_field_id_reference':'https://wiki.ffrtt.ru/index.php/FF7/Field/Field_ID','interpretation':'실제였던광경과그안에나올인물에대한예측·환각을보여주는의도를클라우드가나누어방어한다.원작세맥락의분기를구별하며동일대사는한국어를일관되게재사용한다.유피는참상에놀라며칭찬으로옮기지않는다.공식성격설명·원본코드·공개역분석명칭표·번역자의독해를각각표시.','official_raw_rows':4,'comparison_pairs':4,'raw_full_exact_official':0,'runtime_checked':False,'apply':False}
assert p['completion_report_request']==L('completion-report-request.json')
dest.write_text(text,encoding='utf-8');(w/'events-batch-127-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_fire_revisit_review_127']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-127.json',plan),('nibel-fire-revisit-decision-notes-127.json',notes),('nibel-context-evidence-127.json',e),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,obj)
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7682 and dest.read_bytes()==(w/'events-batch-127-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':126,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':37,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':276,'disc1_story_complete':False,'source_valid_read_region':825,'source_verified_non_text_region':2,'source_unread_region':4946,'current_read_region':827,'region_direct_published':861,'region_direct_total':919,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
save('events-batch-127-publication-checks.json',report);print('저장',name,'고유필드',count,'대조율',a['percent'],'기존126출력·캐시불변','니블후속',58)
