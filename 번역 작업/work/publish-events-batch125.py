from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text('utf-8-sig'));save=lambda n,obj:(w/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-125-checks.json');rows=L('events-batch-125-proposals.json');plan=L('nibel-reading-plan-125.json');prev=L('events-batch-124-publication-checks.json')
assert len(p['outputs'])==124 and a['translated_unique_ids']==7548 and a['published_field_row_counter']==7559 and a['per_output_display_row_sum']==7564 and p['unique_field_coverage']==a
assert len(rows)==41 and c['stats']=={'edit':40,'keep':1}and c['ask_calls']==c['acquisition']==0 and len(c['width_warnings'])==6
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and len(L('nibel-official-references-125.json'))==4 and len(L('nibel-cross-edition-comparison-125.json'))==4 and len(L('nibel-official-candidates-125.json'))==7
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())and sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in L(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]];keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==41
for m,ids in plan['selected_batch_125_ids'].items():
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
assert plan['decoded_source_read_record_count']==778 and plan['source_verified_non_text_record_count']==2 and plan['source_unread_record_count']==4993 and plan['current_read_record_count']==780 and 778+2+4993==5773
assert sum(len(q['source_read_ids_this_review'])for q in plan['maps'].values())==778 and sum(len(q['source_unread_ids_this_review'])for q in plan['maps'].values())==4993

def code(t):
 if t is None:return '—(유효 본문 없음)'
 if not t:return '—(추출값 비어 있음)'
 return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-125-intro.md').read_text('utf-8-sig').rstrip(),'','## 번역 대조41개','','현재 열은 디스크1 추출 스냅숏이다. `␠`는 행 첫 공백이며 제안 JSON에는 실제 공백을 남겼다. 현재2·3의 읽기 가능한 본문은 아래 별도 표에 보관했다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 현재 본문의 세 디스크 차이40곳','','현재 추출값의 차이이며, 실제 구동 오류라고 단정하지 않는다. 선정41개 중 /33의 이름 호명만 본문이 같고 나머지40개가 다르다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
for m,i in c['current_variants_selected41']['korean']:body.append('| '+' | '.join([m+'/'+str(i)]+[code(ds[d][m][i]['korean'])for d in range(3)])+' |')
body+=['','## 공식 원시 대조 행','','명사 어휘와 발화 전체의 일치를 구별한다. 동일 대상·동일 사건·동일 일본어 문장으로 확인되지 않은 행을 그대로 인용한 원작 공식 대사라고 쓰지 않는다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
anchor=L('nibel-greeting-anchor-125.json');body+=['','## 인사 인용의 앞선 원작 근거','','| 위치 | 일본어 | 한국어 |','|---|---|---|','| 121 · MDS7ST33/23 | '+code(anchor['prior_121_original'])+' | '+code(anchor['prior_121_text'])+' |','| 이번125 · NIVL_B22/37의 인용 | `『{CLOUD}、ひさしぶりね』` | `『{CLOUD}, 오랜만이네』` |','','실제 강조어와 호명 차이를 남기며, 바이트까지 같은 반복이라고 판정하지 않는다.','','## 독해와 유보 범위','','| 지도 | 저장 | 직접 참조 독해 | 새 초안 | 후속 예약 | 미독해 |','|---|---:|---:|---:|---:|---:|','| NIVL_B22 | 84 | 81 | 41 | 40 | 3 |','','미독해 ID는34·58·63이며 이번 선정41개에는 포함하지 않았다. 후속40개는 읽은 맥락이며 이번 번역 ID 증가에 합치지 않는다. 전체 루트의 구동·분기별 표시 검수는 수행하지 않았다.','','## 표시 폭 확인6곳','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','전체 문구·조사·원작 제어를 유지한 검수 대상이다. 원문 바이트·참조, 현재 세 디스크 바이트·창·참조는 제안 JSON에 보존했다.']
text='\n'.join(body)+'\n';assert text.count('| **')==41
name='125-세피로스의-환영과-흔들리는-정체.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch_125_maps']:plan['maps'][m]['published_new_ids_125']=sorted(i for n,i in keys if n==m)
plan.update(published_direct_after_125=784,pending_direct_after_125=135,published_output_125=name);plan.setdefault('publications',{})['125']={'direct':41,'maps':plan['selected_batch_125_maps']}
covered=pending=0
for m,q in plan['maps'].items():
 done=set()
 for k,v in q.items():
  if'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 direct={i for i,r in ds[0].get(m,{}).items()if r['original_references']};covered+=len(direct&done);pending+=len(direct-done)
assert covered==784 and pending==135
count=7589;a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7600,per_output_display_row_sum=7605);a['per_output'][name]=41;a['legacy_row_counter_note']='출력별 표시행 합계7605. 기존 누적7600은35번에서08번 재수록5행을 제외하며 고유ID7589와 구별한다.'
p['outputs'].append({'name':name,'description':f'세피로스환영0~41중직접41(수정40유지1),획득·ASK0.파티12개대체반응nativeprtyq/MES확인·성격별걱정/주장이해와동의구별/호조실험과거짓출생서사구별/인형·실패작다른현대문구/いつか과거시간/정체반복·미완절·시간요청보존.121재회ほんとうに없는인용37차이유지.공식후보7·선정4比較4·원시전체exact0.コピー・インコンプリート정식한국어전체명미확인잠정.현행본문40곳D1vsD2/3보존.84중81독해·41발행40후속3미독해.폭6중2현행창초과.지역778+경계2/4993미독해·784/919발행135남음.고유필드7589={a["percent"]}%전투668튜토360획득276.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_125']=plan
notes=L('nibel-illusion-decision-notes-125.json');notes.update(status='125번41개초안발행. 동일 지도 남은40개는 후속 검토. 복합 이름 정식 한국어 출전과 폭6곳은 미확정으로 남김.',not_published=False,published_output=str(dest),direct_stats=c['stats']);p['nibel_illusion_preparation_125']=notes
p['nibel_illusion_review_125']={**c,'new_field_coverage':41,'region_direct_published':784,'region_direct_total':919,'acquisition_total_after_publication':276,'no_build_or_execution':True}
p['outstanding_checks'].append('125 폭6중16약193/창183·23약181/창151초과추정·전체문구제어그대로.24セフィロス・コピー・インコンプリート한국어정식복합명직접출전미확인·잠정세피로스·카피·인컴플리트.공식일본명과한국어공식표기구별.현재본문40곳D1vs2/3보존·실기오류단정안함.동일지도뒤40개독해후속예약·3개미독해.니블784/919발행135남음.글리프·실기미확인.')
p['next']='NIVL_B22의 이미 읽은 남은40개(42~83중58·63제외)를 검토한다. 제노바의 모방 능력 주장과 사진·솔저 이력의 증거를 구별하고 클라우드의 기억 방어가 무너지는 흐름을 번역한다. 이후 니블과 남은 모든 구간을 계속하며 전체 완료 뒤에만 지휘자 보고를 보낸다.'
p['next_evidence']=f'125번41개발행→고유필드7589/13118={a["percent"]}%.출력125·전투668·튜토360·획득276.니블919직접중784발행135남음.778유효본문독해/2종단경계/4993일반미독해.기존124출력·추출캐시불변.전체완료후지휘자보고요청미전송·디스크1전체미완료·목표active.'
e={'status':'125번41개초안발행','output':str(dest),'web_primary_source':'https://jp.finalfantasy.com/titles/finalfantasy7/','interpretation':'클라우드의상처·기억방어와티파의확신/두려움사이를세피로스가이용한다.실험의실재와자아전체를나중에창조했다는주장을구별.원작장면독해에따른번역자해석과공식인물설명을별도로표시.','official_raw_rows':4,'comparison_pairs':4,'raw_full_exact':0,'compound_official_Korean_name_unverified':['セフィロス・コピー・インコンプリート'],'runtime_checked':False,'apply':False}
assert p['completion_report_request']==L('completion-report-request.json')
dest.write_text(text,encoding='utf-8');(w/'events-batch-125-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_illusion_review_125']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-125.json',plan),('nibel-illusion-decision-notes-125.json',notes),('nibel-context-evidence-125.json',e),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,obj)
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7605 and dest.read_bytes()==(w/'events-batch-125-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':124,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':41,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':276,'disc1_story_complete':False,'source_valid_read_region':778,'source_verified_non_text_region':2,'source_unread_region':4993,'current_read_region':780,'region_direct_published':784,'region_direct_total':919,'reserved_illusion_context_not_new_coverage':40,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
save('events-batch-125-publication-checks.json',report);print('저장',name,'고유필드',count,'대조율',a['percent'],'기존124출력·캐시불변','니블후속',135)
