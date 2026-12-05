from pathlib import Path
from hashlib import sha256
import json,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-172-publication-checks.json');audit=L('parallel-173-heidegger-retro-audit.json');assert len(p['outputs'])==172 and p['unique_field_coverage']==a and a['translated_unique_ids']==10370
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items());before={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());staged=[]
for f in audit['recommended_changes']:
 path=Path(f['path']);raw=path.read_bytes();assert sha256(raw).hexdigest()==f['sha256_before'];bom=raw.startswith(b'\xef\xbb\xbf');lines=raw.decode('utf-8-sig').splitlines(keepends=True)
 for c in f['line_changes']:
  i=c['line']-1;assert lines[i].rstrip('\r\n')==c['old_line']and c['old_line'].replace('하이데거','하이데커')==c['new_line'];lines[i]=c['new_line']+lines[i][len(c['old_line']):]
 new=(b'\xef\xbb\xbf'if bom else b'')+''.join(lines).encode('utf8');staged.append((path,raw,new))
assert len(staged)==4
for path,raw,new in staged:assert path.read_bytes()==raw;path.write_bytes(new)
changed=[x for x in staged if x[0].parent.name=='outputs'];assert len(changed)==1;out=changed[0][0].name;newhash=sha256(changed[0][2]).hexdigest();hist={'output':out,'sha256_before':before[out],'sha256_after':newhash,'reason':'173정식하이데커해설2곳·대사변경0'};prev['older_output_hashes'][out]=newhash;prev.setdefault('later_reconciliation_history',[]).append(hist);save('events-batch-172-publication-checks.json',prev)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in before.items()if n!=out)
report={'files':4,'lines':6,'actual_dialogue_proposal_changes':0,'new_field_coverage':0,'only_official_name_in_exposition_and_reason_changed':True,'changes':[{'path':str(path),'sha256_before':sha256(raw).hexdigest(),'sha256_after':sha256(new).hexdigest()}for path,raw,new in staged],'official_rows':audit['official_rows'],'source_current_controls_numbers_untouched':True,'user114_131_unchanged':True,'no_build_or_execution':True};save('heidegger-name-reconciliation-173.json',report)
name='173-하이데커-정식-표기-해설-회고.md';dest=Path('outputs')/name;assert not dest.exists();text='''# 하이데커 이름의 해설 회고

Remake Resident의 $menu_Loading_Character_Heidegger_Title와 $name_hyd는 모두 ハイデッカー→하이데커다. 기억에 따른 하이데거가 남아 있던08번 해설·판단 근거2곳과 대응06 intro/review/수동 정본을 교정했다.4파일6줄이며 실제 제안 대사와 원문·현재 한글은 바꾸지 않았다. 신규 번역ID0개다.

| 판본·파일·ID | 일본어 | 정식 한국어 |
|---|---|---|
| Remake Resident_TxtRes.csv / $menu_Loading_Character_Heidegger_Title | ハイデッカー | 하이데커 |
| Remake Resident_TxtRes.csv / $name_hyd | ハイデッカー | 하이데커 |

그 외 문장·해석·부호·제어·수치를 유지했고 사용자114·131 수정도 보존했다. 파일별 이전/이후 해시와 정확한 교정 줄은 work/parallel-173-heidegger-retro-audit.json 및 work/heidegger-name-reconciliation-173.json에 있다.

필드10370/13118개(79.05%)·전투968·튜토리얼360·획득361개 유지. 필드 비율은 미추출85개·전투/UI를 포함한 전체 완료율이 아니다. 하이윈드와 이후 모든 구간·최종 대조가 진행 중이며 완료 보고는 미전송이다. ROM 빌드·게임 실행 없음.
''';older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};dest.write_text(text,encoding='utf8');(w/'events-batch-173-review.md').write_text(text,encoding='utf8');a['per_output'][name]=0;p['outputs'].append({'name':name,'description':'정식하이데커해설명누락4파일6줄교정·실제대사/원문/current변경0·신규ID0.필드10370=79.05%·전투968/획득361유지.'});p['unique_field_coverage']=copy.deepcopy(a);p['heidegger_name_retrospective_173']=report;p['next_evidence']='173이름해설교정·신규0.필드10370=79.05%,전투968/획득361.174/175/176하이윈드128/108/193진행·177109대기.전체미완료/완료보고미전송.'
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];save('event-translation-progress.json',p);save('translation-progress-audit.json',a);save('events-batch-173-checks.json',report)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-173-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':0,'unique_field_coverage':10370,'percent':79.05,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':361,'prior_output_changes':[hist],'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('173반영4파일6줄·실제대사0·필드10370/전투968유지·사용자수정과캐시보존')
