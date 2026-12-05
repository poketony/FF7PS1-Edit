from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text('utf-8-sig'));save=lambda n,obj:(w/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');c=L('events-batch-126-checks.json');rows=L('events-batch-126-proposals.json');plan=L('nibel-reading-plan-126.json');prev=L('events-batch-125-publication-checks.json')
assert len(p['outputs'])==125 and a['translated_unique_ids']==7589 and a['published_field_row_counter']==7600 and a['per_output_display_row_sum']==7605 and p['unique_field_coverage']==a
assert len(rows)==40 and c['stats']=={'edit':33,'keep':7}and c['ask_calls']==c['acquisition']==0 and len(c['width_warnings'])==7
assert c['source_controls_newlines_punctuation_indent_english_numbers']and c['original_all3_equal']and len(L('nibel-official-references-126.json'))==5 and len(L('nibel-cross-edition-comparison-126.json'))==4 and len(L('nibel-photo-modern-scene-reading-126.json')['rows'])==25
assert p['completion_report_request']==L('completion-report-request.json')and p['completion_report_request']['sent']is False
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())and sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
old_hashes={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};cache_hashes=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
ds=[{m:{r['string_id']:r for r in rs}for m,rs in L(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]];keys={(r['field'],r['string_id'])for r in rows};assert len(keys)==40
for m,ids in plan['selected_batch_126_ids'].items():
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
body=[(w/'events-batch-126-intro.md').read_text('utf-8-sig').rstrip(),'','## 번역 대조40개','','현재 열은 디스크1 추출 스냅숏이며2·3의 다른 본문도 아래에 보관했다. `␠`는 행 첫 공백이고 JSON에는 실제 공백을 남겼다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ctl=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ctl+=' · '+' '.join(r['checks'])
 if r.get('uncertainties'):ctl+=' · 미확정: '+' '.join(r['uncertainties'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ctl])+' |')
body+=['','## 현재 본문의 세 디스크 차이33곳','','선정40개 중 이름 호명만 있는7개는 본문이 같다. 나머지33개는 다음과 같으며 실제 진행 중 표시 오류라고 단정하지 않는다.','','| 위치 | 디스크1 | 디스크2 | 디스크3 |','|---|---|---|---|']
for m,i in c['current_variants_selected40']['korean']:body.append('| '+' | '.join([m+'/'+str(i)]+[code(ds[d][m][i]['korean'])for d in range(3)])+' |')
body+=['','## 공식 원시 대조 행','','원작과 다른 사건의 어휘 용례를 발화 전체의 공식 대응과 구별한다. 소개문의 전직 솔저라는 문구는 실제 이력의 증거로 사용하지 않는다.','','| 원작 위치 | 판본 · 원시 파일/행ID | 일본어 | 정식 한국어 |','|---|---|---|---|']
for r in rows:
 for q in r['official_reference_rows']:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
anchors=L('nibel-photo-original-anchors-126.json');body+=['','## 원작 내부 근거와 같은 계급 명칭','','| 원작 위치 | 일본어 | 용도 |','|---|---|---|']
for q in anchors['ifalna_original']:body.append('| '+q['field']+'/'+str(q['string_id'])+' | '+code(q['japanese'])+' | 모방·과거 환영으로 접근했다는 별도 증언. 개별 인간의 출생 창조를 증명하지 않음 |')
q=anchors['rank_anchor'];body.append('| 98 · GONGAGA/31 | '+code(q['japanese'])+' | '+code(q['text'])+'의 명칭 솔저·클래스1ST를 재사용. 발화 전체 일치 주장은 아님 |')
native=L('nibel-photo-native-context-126.json');body+=['','## 조건부 회상의 기록 비트','','원본에서 같은 바이트·비트 쌍을 검사하고 기록하는 위치를 대조했다. 플래그 이름은 설명이며 게임의 공식 용어가 아니다.','','| 대사ID | 검사 위치 | 기록 위치 | 해석 범위 |','|---|---|---|---|']
for q in native['linked_record_bits']:body.append('| '+str(q['line'])+' | '+code(q['test'])+' | '+code(q['writer'])+' | '+q['use']+' |')
body+=['','호출 순서는60 → 조건부71~75 →76·77 →61·62·64~68 →69·70이다. 이는 해당 원본 루틴의 MES 순서이며 실제 선택 조합별 구동 검수는 하지 않았다.','','## 독해 범위','','| 지도 | 저장 | 직접 참조 독해 | 이전125 | 이번126 | 미독해 |','|---|---:|---:|---:|---:|---:|','| NIVL_B22 | 84 | 81 | 41 | 40 | 3 |','','미독해 ID는34·58·63이다. 지역 동시독해 수치는778유효+2종단경계+4993미독해=5773으로 유지하며, 근거 재검토를 새로운 번역 ID로 세지 않는다.','','## 표시 폭 확인7곳','','| 위치 | 제안px | 기존 창px | 현행 문구px |','|---|---:|---:|---:|']
for m,i,v,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {v} | {win} | {cur} |')
body+=['','전체 문구·영어·조사·원작 제어를 유지한 검수 대상이다. 원문 바이트·참조와 현재 세 디스크 바이트·창·참조는 제안 JSON에 보존했다.']
text='\n'.join(body)+'\n';assert text.count('| **')==40
name='126-사진과-솔저-이력의-의문.md';dest=Path('outputs')/name;assert not dest.exists()
for m in plan['selected_batch_126_maps']:plan['maps'][m]['published_new_ids_126']=sorted(i for n,i in keys if n==m)
plan.update(published_direct_after_126=824,pending_direct_after_126=95,published_output_126=name);plan.setdefault('publications',{})['126']={'direct':40,'maps':plan['selected_batch_126_maps']}
covered=pending=0
for m,q in plan['maps'].items():
 done=set()
 for k,v in q.items():
  if'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 direct={i for i,r in ds[0].get(m,{}).items()if r['original_references']};covered+=len(direct&done);pending+=len(direct-done)
assert covered==824 and pending==95
count=7629;a.update(translated_unique_ids=count,percent=round(count/a['source_unique_ids']*100,2),published_field_row_counter=7640,per_output_display_row_sum=7645);a['per_output'][name]=40;a['legacy_row_counter_note']='출력별 표시행 합계7645. 기존 누적7640은35번에서08번 재수록5행을 제외하며 고유ID7629와 구별한다.'
p['outputs'].append({'name':name,'description':f'사진·솔저이력40(수정33유지7),획득·ASK0.言動의행동복원/탓하다·생각하다대립/사진진위본인주장과해설구별/실제MES60→조건71~75→76·77→61~68/기록비트5원작대조·농담/편지완주조건구별/1ST영어·의도반복·미완절보존.현대전체25公式5比較4·원작이팔나2/기발행98계급명앵커.원시전체exact0.본문33곳D1vsD2/3보존.81직접참조125/126전부초안·3미독해.폭7중3창초과·최근4산출물경고누락0.지역778+경계2/4993미독해·824/919발행95남음.고유필드7629={a["percent"]}%전투668튜토360획득276.'})
p['unique_field_coverage']=copy.deepcopy(a);p['nibel_preparation_126']=plan
notes=L('nibel-illusion-photo-decision-notes-126.json');notes.update(status='126번40개초안발행. NIVL_B22의81개 직접 참조 초안 완료. 조건부 기록과 객관적 과거를 구별하며 폭7곳·실제구동은 검수로 남김.',published_output=str(dest),direct_stats=c['stats'],published_unique_field_coverage_after=count);notes.pop('published_unique_field_coverage_still',None);p['nibel_illusion_photo_preparation_126']=notes
p['nibel_illusion_photo_review_126']={**c,'new_field_coverage':40,'region_direct_published':824,'region_direct_total':919,'acquisition_total_after_publication':276,'recent_width_audit':L('width-overflow-inclusion-audit-126.json'),'no_build_or_execution':True}
p['outstanding_checks'].append('126 폭7중43약193/창185·46약169/창146·57약205/창198초과추정.원작목록·조사·영어·제어전체유지.기록비트5대조했지만실제선택조합구동미검수·기록과역사적사실구별.현행본문33곳D1vs2/3보존.니블환영81직접초안완료·34/58/63미독해.지역824/919발행95남음.최근123~126창초과경고누락0·이전번역변경0.글리프·실기미확인.')
p['next']='니블 지역의 남은 원작 참조95개(NIVGATE/NIVL_2/NIVL_B1/NIVL_B12)를 읽고 시점과 방문 조건을 확인해 번역한다. 이어 니블 전투와 남은 모든 구간을 계속하고 전체 완료 뒤에만 지휘자 보고를 보낸다.'
p['next_evidence']=f'126번40개발행→고유필드7629/13118={a["percent"]}%.출력126·전투668·튜토360·획득276.니블919직접중824발행95남음.778유효본문독해/2종단경계/4993일반미독해.기존125출력·추출캐시불변.전체완료후지휘자보고요청미전송·디스크1전체미완료·목표active.'
e={'status':'126번40개초안발행','output':str(dest),'web_primary_source':'https://jp.finalfantasy.com/titles/finalfantasy7/','interpretation':'클라우드의실험영향과이전부터의존재를구별하고,모방능력의서사근거와인간창조주장의기만을나눈다.사진이아닌기억을붙드는말은본인의항변으로옮긴다.원작루틴에서기억재현과계급질문의실제순서·기록비트를확인.번역자의연결해석과공식설명을별도표시.','official_raw_rows':5,'comparison_pairs':4,'modern_scene_rows_read':25,'raw_full_exact':0,'runtime_checked':False,'apply':False}
assert p['completion_report_request']==L('completion-report-request.json')
dest.write_text(text,encoding='utf-8');(w/'events-batch-126-review.md').write_text(text,encoding='utf-8');h=sha256(dest.read_bytes()).hexdigest();p['nibel_illusion_photo_review_126']['output_sha256']=h
for fn,obj in [('nibel-reading-plan-126.json',plan),('nibel-illusion-photo-decision-notes-126.json',notes),('nibel-context-evidence-126.json',e),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,obj)
assert p['unique_field_coverage']==a and sum(a['per_output'].values())==7645 and dest.read_bytes()==(w/'events-batch-126-review.md').read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in old_hashes.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
report={'new_output':name,'output_sha256':h,'older_output_count_unchanged_relative_to_publication':125,'older_output_hashes':old_hashes,'source_cache_hashes_unchanged':cache_hashes,'new_field_coverage':40,'unique_field_coverage':count,'percent':a['percent'],'battle_rows_unchanged':668,'acquisition_total':276,'disc1_story_complete':False,'source_valid_read_region':778,'source_verified_non_text_region':2,'source_unread_region':4993,'current_read_region':780,'region_direct_published':824,'region_direct_total':919,'NIVL_B22_original_direct_all81_drafted':True,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True}
save('events-batch-126-publication-checks.json',report);print('저장',name,'고유필드',count,'대조율',a['percent'],'기존125출력·캐시불변','니블후속',95)
