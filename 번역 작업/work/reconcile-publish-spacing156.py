from pathlib import Path
from hashlib import sha256
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
audit=L('parallel-156-lifestream-spacing-audit.json');p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-155-publication-checks.json');assert len(p['outputs'])==155 and p['unique_field_coverage']==a and a['translated_unique_ids']==9321 and a['battle_reviewed_rows']==817
assert audit['total_recommended_files']==10 and audit['total_recommended_line_changes']==13 and audit['total_recommended_term_occurrences']==16 and audit['actual_proposed_dialogue_locations_to_change']==0 and audit['source_or_current_quote_locations_to_change']==0
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in prev['source_cache_hashes_unchanged'].items())
user131=Path('outputs/131-시드의-첫-자기소개와-좌절된-꿈.md');userhash=sha256(user131.read_bytes()).hexdigest();assert userhash=='1909bcb3d52ab97c7dd2881f9fb0435ff24989d53bfc00d1add84349513be7b2'
prepared=[]
for item in audit['recommended_changes']:
 f=Path(item['path']);raw=f.read_bytes();assert sha256(raw).hexdigest()==item['sha256_before'];s=raw.decode('utf-8-sig');lines=s.splitlines(keepends=True);changes=item['line_changes']
 assert sum(z['occurrences']for z in changes)==item['term_occurrences']
 for z in changes:
  assert not z['actual_proposed_dialogue_cell']and not z['source_or_current_quotation'];k=z['line']-1;old=lines[k].rstrip('\r\n');assert old==z['old_line']and z['new_line']==old.replace('라이프스트림','라이프 스트림')
  end=lines[k][len(old):];lines[k]=z['new_line']+end
 out=''.join(lines).encode('utf8');out=(b'\xef\xbb\xbf'+out)if item['utf8_bom']else out;prepared.append((f,raw,out,item))
assert len(prepared)==10
oldouts={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
for f,old,new,item in prepared:f.write_bytes(new)
changed=[]
for f,old,new,item in prepared:
 assert f.read_bytes()==new
 if item['role']=='published_output':
  name=f.name;before=sha256(old).hexdigest();after=sha256(new).hexdigest();assert prev['older_output_hashes'][name]==before;prev['older_output_hashes'][name]=after;changed.append({'output':name,'before':before,'after':after,'reason':'라이프 스트림 공식 띄어쓰기 해설만 동기화','proposal_current_source_unchanged':True,'new_coverage':0})
assert len(changed)==4
prev.setdefault('retrospective_output_hash_updates',[]).extend(changed);save('events-batch-155-publication-checks.json',prev)
for outname,mirrorname in[('05-세븐스-헤븐과-급수탑-약속.md','events-batch-03-review.md'),('08-5번-마황로와-에어-버스터.md','events-batch-06-review.md'),('114-니블헤임의-부인하는-주민들.md','events-batch-114-review.md')]:assert Path('outputs',outname).read_bytes()==(w/mirrorname).read_bytes()
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in oldouts.items()if n not in{z['output']for z in changed})and sha256(user131.read_bytes()).hexdigest()==userhash
report={'root_applied':True,'files':10,'changed_lines':13,'term_occurrences':16,'published_output_files':4,'published_output_term_occurrences':8,'actual_dialogue_cells_changed':0,'original_or_current_changed':0,'new_field_coverage':0,'new_battle_coverage':0,'hash_history':changed,'latest155_checkpoint_updated_only_for_four_older_hashes':True,'historical_before_hashes_preserved':True,'user131_edit_unchanged':True,'source_cache_hashes_unchanged':True,'no_build_or_execution':True};save('lifestream-spacing-reconciliation-156.json',report)
name='156-라이프-스트림-공식-표기-회고-대조.md';dest=Path('outputs')/name;assert not dest.exists();text=(w/'parallel-156-lifestream-spacing-review.md').read_text(encoding='utf-8-sig').rstrip()+'\n\n## 본체 반영 결과\n\n위 분신의 읽기 전용 검토 뒤 본체가 해당13줄만 적용했다. 출력4파일의 해설8회와 지원6파일의8회,총10파일·16회이며 대사 제안·원문·현재 인용은0개 변경이다. 사용자가 고친131/151의 반드시도 그대로다. 최신155 검증 기록의4개 이전 문서 해시만 변경 이력을 붙여 갱신했고 다른151문서와 원본 캐시는 보존했다.\n\n누적 필드9321/13118개(71.06%)·전투817개·튜토리얼360개·획득문구316개는 그대로다. 출력156개 중 용어 참고문서이므로 새 번역 좌표0개다. 신전419개 직접 참조는 초안이 있고 다음 본 빌리지·잠의 숲·잊혀진 도시283개를 세 분신이 나눠 번역 중이다. 전체 번역과 최종 대조는 아직 미완료이며 지휘자 완료 보고는 전송하지 않았다. ROM 빌드·게임 실행은 하지 않았다.\n'
older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};dest.write_text(text,encoding='utf8');(w/'events-batch-156-review.md').write_text(text,encoding='utf8')
a['per_output'][name]=0;p['outputs'].append({'name':name,'description':'전수붙임검색/정식52행재검증.라이프 스트림해설8회만출력4+지원6파일13줄16회동기화.실제제안·현재·원문변경0/새진도0.흑 마테리아붙임오류0.131사용자반드시유지.최신155해시4이력갱신,다른151문서·원본캐시불변.'});p['unique_field_coverage']=copy.deepcopy(a);p['lifestream_spacing_retrospective_156']={**report,'audit':'work/parallel-156-lifestream-spacing-audit.json','official_evidence':'work/parallel-156-lifestream-spacing-evidence.json','full_history_clone':True,'output':str(dest)}
p['outstanding_checks'].append('기존해설08의 칼름 및01의 미딜 등 다른고유명사도 해당지역 공식원시근거를 바탕으로 최종용어대조 필요. 이번156에서는 라이프 스트림8회만 수정했고 대사변경0.')
p['next']='본빌리지/잠의숲71(157)·잊혀진도시실내135(158)·길과호수77(159)의 분신초안을 순서대로 본체 재검토·발행. 신전전투 및 후기전체/미추출85필드/UI를 이어 번역. 모든구간 및최종대조가 끝나면 지휘자 완료보고.';p['next_evidence']='156해설용어대조발행+새진도0.필드9321=71.06%,전투817튜토360획득316,신전419직접초안.현재3분신다음283개진행.전체미완료·보고미전송.'
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];save('event-translation-progress.json',p);save('translation-progress-audit.json',a)
save('events-batch-156-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':prev['source_cache_hashes_unchanged'],'new_field_coverage':0,'unique_field_coverage':9321,'percent':71.06,'field_legacy_counter':9332,'per_output_display_row_sum':9337,'battle_rows_unchanged':817,'acquisition_total_after':316,'retro_updated_outputs':changed,'actual_dialogue_changed':0,'user131_preserved_sha256':userhash,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
scope=L('forgotten-capital-scope-157.json')['maps'];groups={157:['BONEVIL.DAT','BONEVIL2.DAT','SLFRST_1.DAT','SLFRST_2.DAT'],158:['LOSIN1.DAT','LOSIN2.DAT','LOSIN3.DAT','LOSINN.DAT'],159:['LOST1.DAT','LOST2.DAT','LOST3.DAT','LOSLAKE1.DAT','LOSLAKE2.DAT','LOSLAKE3.DAT','SANGO1.DAT','SANGO2.DAT','SANGO3.DAT']};assert len({m for ms in groups.values()for m in ms})==17 and sum(len(scope[m])for ms in groups.values()for m in ms)==283
save('parallel-work-ownership-forgotten157159.json',{'full_history_forks':True,'shared_publication_and_ledgers_owner':'本体'.replace('本体','본체'),'rows':283,'no_overlap_verified':True,'owners':{str(n):{'agent':{157:'/root/bone_sleeping157',158:'/root/forgotten_homes158',159:'/root/forgotten_paths159'}[n],'fields':{m:scope[m]for m in ms},'rows':sum(len(scope[m])for m in ms)}for n,ms in groups.items()},'root_concurrent_work':'신전전투 원문범위준비/직전초안최종대조','pending_worker_results_not_counted':True,'no_build_or_execution':True})
print('156발행:해설8회(지원포함16)/10파일·13줄.대사0·새진도0.필드9321=71.06%,전투817·획득316.다음283개서로겹침0.')
