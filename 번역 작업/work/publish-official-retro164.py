from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-163-publication-checks.json');audit=L('parallel-164-official-terms-audit.json');ev=L('parallel-164-official-terms-evidence.json')
assert len(p['outputs'])==163 and p['unique_field_coverage']==a and a['translated_unique_ids']==9843
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
changes=audit['recommended_changes'];assert len(changes)==17 and sum(len(f['line_changes'])for f in changes)==27
staged=[]
for f in changes:
 path=Path(f['path']);raw=path.read_bytes();assert sha256(raw).hexdigest()==f['sha256_before'];bom=raw.startswith(b'\xef\xbb\xbf');txt=raw.decode('utf-8-sig');lines=txt.splitlines(keepends=True);oldlines=lines[:]
 for c in f['line_changes']:
  i=c['line']-1;assert lines[i].rstrip('\r\n')==c['old_line'];ending=lines[i][len(c['old_line']):]
  expected=c['old_line'].replace('이팔나','이파르나').replace('칼름','캄').replace('표본으로서는','샘플로서는').replace('그 표본도','그 샘플도').replace('에어리스를 표본이라','에어리스를 샘플이라')
  assert expected==c['new_line'];lines[i]=c['new_line']+ending
  if c['field']=='BLIN66_2.DAT'and c['old_line'].startswith('|'):
   assert c['old_line'].split('|')[2:4]==c['new_line'].split('|')[2:4], 'original/current protected'
 new=(b'\xef\xbb\xbf'if bom else b'')+''.join(lines).encode('utf8');assert len(lines)==len(oldlines)
 staged.append((path,raw,new,{'path':str(path),'sha256_before':sha256(raw).hexdigest(),'sha256_after':sha256(new).hexdigest(),'line_changes':copy.deepcopy(f['line_changes'])}))
# 163 본체의 인용 반문 교정 뒤 폭 경고가 43에서42로 줄었으므로 설명 세 사본만 정정한다.
reportfix=[]
for rel in['outputs/'+prev['new_output'],'work/events-batch-163-review.md','work/events-batch-163-intro.md']:
 path=Path(rel);raw=path.read_bytes();txt=raw.decode('utf-8-sig');old='폭 경고는43곳, 그중';new='폭 경고는42곳, 그중';assert txt.count(old)==1;updated=txt.replace(old,new).encode('utf8');reportfix.append((path,raw,updated))
protected={n:sha256(Path('outputs',n).read_bytes()).hexdigest()for n in prev['older_output_hashes']if n.startswith(('114-','131-'))};all_before={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
assert len(ev['official_ifalna_rows'])==5 and len(ev['official_sample_rows'])==12 and audit['official_kalm_actual_Korean_rows']==44
for path,raw,new,_ in staged: assert path.read_bytes()==raw;path.write_bytes(new)
for path,raw,new in reportfix: assert path.read_bytes()==raw;path.write_bytes(new)
changed_outputs={path.name for path,_,_,_ in staged if path.parent.name=='outputs'}|{prev['new_output']}
for q in staged:assert q[0].read_bytes()==q[2]
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in protected.items())
for n,h in all_before.items():
 if n not in changed_outputs:assert sha256(Path('outputs',n).read_bytes()).hexdigest()==h
history=[]
for n in sorted(changed_outputs):
 after=sha256(Path('outputs',n).read_bytes()).hexdigest();history.append({'output':n,'sha256_before':all_before[n],'sha256_after':after,'reason':'164공식명/샘플회고 또는163폭경고설명수치정정'})
 if n==prev['new_output']:prev['output_sha256']=after
 else:prev['older_output_hashes'][n]=after
prev.setdefault('later_reconciliation_history',[]).extend(history);save('events-batch-163-publication-checks.json',prev)
report={'actual_existing_dialogue_coordinates':[['BLIN66_2.DAT',90],['BLIN66_2.DAT',92]],'name_only_dialogue_cells':0,'existing_files':17,'line_changes':27,'new_field_coverage':0,'changes':[q[3]for q in staged],'additional163_report_correction':{'files':3,'from':43,'to':42,'reason':'7의한국어인용반문이짧아져경계경고1개감소·초과16유지'},'user114_131_hashes_unchanged':protected,'source_current_cells_controls_numbers_unchanged':True,'source_cache_hashes_unchanged':True,'no_build_or_execution':True}
save('official-terms-reconciliation-164.json',report)
name='164-정식-이름과-호조의-샘플-표현-회고.md';dest=Path('outputs')/name;assert not dest.exists()
intro=(w/'parallel-164-official-terms-review.md').read_text(encoding='utf-8-sig');intro+='\n\n## 본체 반영 결과\n\n위의 두 범주를 모두 채택했다. 기존17파일27줄만 교정했다. 이파르나·캄 해설의 이름6회와 대응 지원파일12회, 호조의 실제 기존 대사2좌표 및 소개만 맞췄다. 표본을 전역 치환하지 않았다. 샘플로서는은 ㄹ받침에 맞는 조사다. 원문·현재 한글·부호·제어·수치는 보존했고 사용자114·131의 수정은 그대로다. 신규 번역 좌표0개다.\n\n별도로163에서 본체가 인용 반문을 다듬은 뒤 폭 경고가43→42개로 줄어든 설명 수치만 출력·review·intro에 정정했다. 창 초과 추정16개는 그대로다.\n'
def md(t):return '`'+t.replace('\n','↵').replace('|',r'\|')+'`'
body=[intro,'','## 실제 정식 원시 근거','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
refs=ev['official_ifalna_rows']+ev['official_kalm_rows']+ev['official_sample_rows']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','필드9843/13118개(75.03%)·전투842·튜토리얼360·획득343개 유지. 전체 번역은 진행 중이며 완료 보고는 미전송이다. ROM 빌드·게임 구동 없음.']
text='\n'.join(body)+'\n';older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};dest.write_text(text,encoding='utf8');(w/'events-batch-164-review.md').write_text(text,encoding='utf8')
a['per_output'][name]=0;p['outputs'].append({'name':name,'description':'공식 이파르나·캄 해설과 호조サンプル2대사 교정.17파일27줄,원문/current보존·사용자114/131보존.추가163폭경고설명43→42정정.신규ID0.'});p['unique_field_coverage']=copy.deepcopy(a);p['official_terms_retrospective_164']={**report,'field_unique_after':9843,'acquisition_total_after':343,'full_history_clone':True,'root_reviewed':True};p['next_evidence']='164회고반영·신규0.필드9843=75.03%·전투842·획득343.165/166빙하필드172개재독후통합,167전투126초안/35보류검토,169회오리입구진행.'
for n,o in[('event-translation-progress.json',p),('translation-progress-audit.json',a),('events-batch-164-checks.json',report)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
save('events-batch-164-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':0,'unique_field_coverage':9843,'percent':75.03,'battle_rows_unchanged':842,'acquisition_total_after':343,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'prior_output_changes':history,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
print('164반영:17파일27줄·기존대사2·신규0.163폭보고42로동기화.필드9843/전투842/획득343.사용자수정·원문·캐시보존.')
