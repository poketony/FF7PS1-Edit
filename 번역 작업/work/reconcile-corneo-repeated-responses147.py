
from pathlib import Path
from hashlib import sha256
import json,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
audit=L('corneo-repeated-question-retrospective-audit-147.json');protected=audit['protected_files_before_report_write'];assert len(protected)==11 and all(sha256(Path(f).read_bytes()).hexdigest()==h for f,h in protected.items())
ns={};exec((w/'build-events-batch146.py').read_text('utf8').split('load=lambda n:')[0],ns)
fix={40:'코르네오\n「호히〜! 틀렸어〜!」',41:'코르네오\n「호히〜! 정답〜!」',42:'코르네오\n「호히〜! 아까워라〜!」'};widths={i:ns['width'](t)for i,t in fix.items()}
files=[Path('outputs/15-코르네오의-저택과-세-갈래.md'),w/'events-batch-13-review.md',w/'events-batch-13.txt',w/'events-batch-13-corneo-tail.txt'];before={str(f):sha256(f.read_bytes()).hexdigest()for f in files};old=files[0].read_text('utf8');assert files[1].read_text('utf8')==old
reasons={40:'147번 재대조: DATIAO_6/55와 일본어·hex가 완전히 같다. 모음 반복으로 옮겼던 늘임을 원문 〜로 돌리고 같은 응답으로 맞춘다.',41:'147번 재대조: DATIAO_6/56과 일본어·hex가 완전히 같다. 짧은 정답 외침에서 불필요한 이로구나를 덜고 같은 응답으로 맞춘다.',42:'147번 재대조: DATIAO_6/57과 일본어·hex가 완전히 같다. 정식 어휘·어미 아까워라는 유지하고 두 원문 〜의 모양만 맞춘다.'}
lines=old.splitlines();source_cells={};found=[]
for j,line in enumerate(lines):
 ps=line.split(' | ')
 if len(ps)<6 or not any('ほひ'in v for v in ps[:2]):continue
 m=re.match(r'\| \*\*(40|41|42)\*\*',ps[0])
 if not m:continue
 i=int(m[1]);source_cells[i]=ps[1:3];ps[3]='`'+fix[i].replace('\n','↵')+'`';ps[4]+=' '+reasons[i]
 ps[5]=ps[5].replace('기본 이름 기준 글꼴 추정 146px / 현행 창 150px',f'147번 재추정 {widths[i]}px / 기존 현행 창 150px')
 if i==42:ps[5]=ps[5].replace('문체 교정 후 표시 폭 재확인.',f'147번 재추정 {widths[i]}px. 실제 인코딩·표시 폭 검수 미실시.')
 lines[j]=' | '.join(ps);found.append(i)
assert found==[40,41,42]
lines+=['','147번 재대조: COLNE_6/40·41·42와 DATIAO_6/55·56·57은 원문·hex가 같다. 분신의 좁은 감사와 본체의 원문 확인 뒤 세 응답의 말투·늘임 모양을 맞췄다. 40은 늘임 의미가 없어진 것이 아니라 기호 대신 모음을 반복한 형태였고, 41은 짧은 외침에 고풍 어미를 덧붙였던 부분이다. 42의 정식 어휘·어미는 유지했다. 원문·현재·제어·선택지는 보존했고 새 번역 좌표로 세지 않는다. 근거: work/corneo-repeated-question-retrospective-audit-147.json 및 work/corneo-repeated-response-parent-source-check-147.json.']
updated='\n'.join(lines)+'\n';assert updated.count('| **')==old.count('| **')
for line in updated.splitlines():
 ps=line.split(' | ')
 if len(ps)<6 or not any('ほひ'in v for v in ps[:2]):continue
 m=re.match(r'\| \*\*(40|41|42)\*\*',ps[0])
 if m:assert ps[1:3]==source_cells[int(m[1])]
planned={str(files[0]):updated,str(files[1]):updated};manual_changes=[]
for f in files[2:]:
 ls=f.read_text(encoding='utf-8-sig').splitlines();section=None;found=[]
 for j,line in enumerate(ls):
  if line.startswith('['):section=line[1:-1];continue
  if section!='COLNE_6'or not line:continue
  ps=line.split('|')
  if ps[0]not in ['40','41','42']:continue
  i=int(ps[0]);prior=ps[1];ps[1]=fix[i].replace('\n','↵');ps[2]+=' '+reasons[i]
  for k in range(3,len(ps)):ps[k]=ps[k].replace('기본 이름 기준 글꼴 추정 146px / 현행 창 150px',f'147번 재추정 {widths[i]}px / 기존 현행 창 150px')
  ls[j]='|'.join(ps);found.append(i);manual_changes.append({'file':str(f),'line':j+1,'field':'COLNE_6.DAT','string_id':i,'before':prior,'after':ps[1]})
 assert found==[40,41,42];planned[str(f)]='\n'.join(ls)+'\n'
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');cp=L('events-batch-146-publication-checks.json');name=files[0].name
assert p['unique_field_coverage']==a and a['translated_unique_ids']==8665 and len(p['outputs'])==146 and not p['completion_report_request']['sent']and cp['older_output_hashes'][name]==before[str(files[0])]
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in cp['older_output_hashes'].items())and sha256(Path('outputs',cp['new_output']).read_bytes()).hexdigest()==cp['output_sha256']
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cp['source_cache_hashes_unchanged'].items())
for f,t in planned.items():Path(f).write_text(t,encoding='utf8')
after={f:sha256(Path(f).read_bytes()).hexdigest()for f in before};new_hash=after[str(files[0])];assert files[0].read_bytes()==files[1].read_bytes()
for f,h in protected.items():
 if str(Path(f))not in before:assert sha256(Path(f).read_bytes()).hexdigest()==h,f
cp.setdefault('retrospective_output_hash_updates',[]).append({'output':name,'before':before[str(files[0])],'after':new_hash,'reason':'147 준비 중 같은 코르네오 응답3개의 말투·늘임 정렬. 원문·현재·제어 보존.','evidence':'work/corneo-repeated-question-reconciliation-147.json'});cp['older_output_hashes'][name]=new_hash
p['corneo_repeated_response_retrospective_147']={'report':'work/corneo-repeated-question-retrospective-audit-147.json','reconciliation':'work/corneo-repeated-question-reconciliation-147.json','parent_source_check':'work/corneo-repeated-response-parent-source-check-147.json','full_history_clone':True,'actual_existing_locations_refined':3,'semantic_style_refinements':2,'punctuation_shape_only_locations':1,'new_translation_coverage':0,'field_counters_unchanged':8665,'output15_sha256':new_hash};p['wutai_preparation_147']['previous15_same_JP_response_retro_audit_pending']=False
for o in p['outputs']:
 if o['name']==name:o['description']+=' 147번에 같은 원문·hex 응답40~42의 말투/늘임3개 재정렬. 새 좌표 증가0.'
notes=L('dachao-rescue-decision-notes-147.json');notes.update(old15_three_response_audit_pending=False,canonical_repeated_responses147={str(i+15):t for i,t in fix.items()},old15_reconciliation='work/corneo-repeated-question-reconciliation-147.json');save('dachao-rescue-decision-notes-147.json',notes)
comp=L('dachao-rescue-cross-edition-comparison-147.json');comp['repeat55_56_57_retro_audit']='분신·본체 확인 후 COLNE_6/40·41·42를 교정해 공통 정본으로 맞춤. 신규 DATIAO_6 초안은 아직 미작성.';save('dachao-rescue-cross-edition-comparison-147.json',comp)
save('events-batch-146-publication-checks.json',cp);save('event-translation-progress.json',p)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in cp['older_output_hashes'].items())and p['unique_field_coverage']==L('translation-progress-audit.json')
save('corneo-repeated-question-reconciliation-147.json',{'report':'work/corneo-repeated-question-retrospective-audit-147.json','parent_read_report_and_3_originals':True,'protected11_hashes_root_verified_before_edits':True,'changed_existing_files':[{'file':f,'before':before[f],'after':after[f]}for f in before],'manual_changes':manual_changes,'targets':{str(i):t for i,t in fix.items()},'estimated_widths':widths,'original_and_current_output_cells_unchanged':True,'other_outputs_in_latest_checkpoint_unchanged':True,'all22_source_caches_unchanged':True,'latest146_hash_checkpoint_updated_with_history':True,'prior_checkpoints_are_historical_not_rewritten':True,'new_translation_coverage':0,'field_unique_unchanged':8665,'acquisition_total_unchanged':298,'completion_report_unsent':True,'runtime_checked':False,'no_build_or_execution':True})
print('이전15 응답3 교정: 출력·검토본·수동2본 정렬/원문현재보존. 새좌표+0·필드8665유지·146해시이력갱신·원본22캐시불변·보고미전송')
