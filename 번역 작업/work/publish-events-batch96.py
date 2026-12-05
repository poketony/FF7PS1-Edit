from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-96-proposals.json').read_text('utf-8'));held=json.loads((w/'events-batch-96-held.json').read_text('utf-8'));c=json.loads((w/'events-batch-96-checks.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'));a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'))
assert len(rows)==59 and c['stats']=={'edit':47,'keep':12,'ask':4}and c['unmapped_current_direct_glyphs']==0
assert a['translated_unique_ids']==6325 and len(p['outputs'])==95
retro=json.loads((w/'gold-repeated-text-retrospective-96.json').read_text('utf-8'))
assert retro['new_field_rows']==0 and len(retro['changes'])==4
for q in retro['changed_files']:assert hashlib.sha256(Path(q['path']).read_bytes()).hexdigest()==q['after_sha256'],q['path']
for fn,digest in retro['source_snapshots_all3_verified'].items():assert hashlib.sha256(Path(fn).read_bytes()).hexdigest()==digest,fn
for q in retro['changes']:
 r=next(r for r in json.loads((w/f"events-batch-{q['batch']}-proposals.json").read_text('utf-8'))if r['field']==q['field']and r['string_id']==q['string_id'])
 assert r['text']==q['after']and r['current']==q['current_unchanged']and r['japanese']==q['japanese']and r['japanese_hex']==q['japanese_hex']and r['original_references']==q['original_references']
for q in retro['progress_updates_for_parent']:
 k=q['path']
 if k=='outputs[79].description':
  assert p['outputs'][79]['name'].startswith('80-')and p['outputs'][79]['description'].count(q['find'])==1
  p['outputs'][79]['description']=p['outputs'][79]['description'].replace(q['find'],q['replace'])
 elif k=='gold_entry_review':
  assert p[k].count(q['find'])==1;p[k]=p[k].replace(q['find'],q['replace'])
 else:
  top,sub=k.split('.');assert sub=='output_sha256'and p[top][sub]==q['before_sha256'];p[top][sub]=q['after_sha256']
intro=(w/'events-batch-96-intro.md').read_text('utf-8')
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip()];last_map=None
for r in rows:
 if last_map!=r['field']:
  body+=['','## '+r['field'],'','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|'];last_map=r['field']
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 직접 참조가 없어 적용을 보류한 슬롯','','| ID | 일본어 | 현재 한글 | 판단 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
text='\n'.join(body)+'\n';name='96-스피드-스퀘어와-디오의-질문.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'events-batch-96-intro.md').write_text(intro,encoding='utf-8');(w/'events-batch-96-review.md').write_text(text,encoding='utf-8')
a.update(translated_unique_ids=6384,percent=round(6384/13118*100,2),published_field_row_counter=6395,per_output_display_row_sum=6400);a['per_output'][name]=59;a['legacy_row_counter_note']='출력별 표시행 합계6400. 기존 누적6395는35번에서08번 재수록5행을 제외하며 고유ID6384와 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'JET/JETIN1 66슬롯전문·직접59(47수정12유지)보류7·ASK4획득5·JPhexrefsevents3같음/현재D1D3같고D2의4·7차이독해. 디오소년호칭무시코미디·남자→자기소개표시·공식지배인/흑마테리아/스피드스퀘어·원작친근별칭잠정·번호1정체유보·미완성수식. 공식28원시참고/Dio142후보중20이범위독해·나머지122전체읽음주장않음. 효과음해요체·5페이지·하트복원·개인상위3개·10GP·고장vs수리·과거점수vs현재·열린인용·FIXED공백·기존추격4GP1원문hexKO연결·폭14. 기존GP2유피2좁은재정렬0증가. 필드6384=48.67%전투598튜토360획득230.'})
p['gold_shooting_review_96']={'batch':96,'read_slots':66,'direct_reviewed':59,'stats':c['stats'],'held':7,'ask_calls':4,'acquisition':5,'source_JP_hex_refs_event_all3':'same','current_D1_D3_identical':True,'current_D2_variant_ids':c['current_D2_variant_ids'],'official_raw_rows_consulted':28,'Dio_first_encounter_read':20,'Dio_total142_not_claimed_fully_read':True,'Dio_nickname_pending_review':True,'width_flags':14,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
p['gold_repeated_text_review_96']={'changed_locations':[[q['batch'],q['field'],q['string_id']]for q in retro['changes']],'protected_source_current_and_controls':True,'changed_files':19,'new_field_rows':0,'80stats':[120,20],'retrospective':'work/gold-repeated-text-retrospective-96.json'}
p['acquisition_wording']+=' 96번 슈팅시설의5개를 더해 手にいれた/手に入れた 계열230개. 원작!!보존, 일반대사もらう는받다로구별.'
prep=json.loads((w/'gold-games-reading-plan-94.json').read_text('utf-8'))
for n in ['JET.DAT','JETIN1.DAT']:prep[n]['source_current_full_read']=True;prep[n]['published_batch']=96
(w/'gold-games-reading-plan-94.json').write_text(json.dumps(prep,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');p['gold_games_preparation_94']['maps']=prep;p['gold_games_preparation_94']['source_current_full_read']=True;p['gold_games_preparation_94']['current_JETIN1_D1_D3_identical']=True
p['next']='원작 모그 하우스 등 내장 미니게임 본문·도움말을 찾아 공식 회상과 대조한다. 이후 곤가가부터 전체 여정·후기 분기·전투·내장 설명을 계속한다.'
p['next_evidence']='94~96게임장·슈팅4맵168슬롯154직접검토완료/보류14. 필드6384=48.67%. 내부미니게임본문은아직미완료. 모그하우스현대직접회상·모그/마그/쿠뽀열매공식근거68행은95번보존. 다음원본내장영역확인. 전체목표active.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-96-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6384,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'RETRO_LOCATIONS',4,'NEW_THIS_TURN',154)
