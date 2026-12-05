from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf8'));save=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');rows=L('events-batch-133-proposals.json');c=L('events-batch-133-checks.json');plan=L('rocket-reading-plan-133.json');prev=L('events-batch-132-publication-checks.json')
assert len(p['outputs'])==132 and p['unique_field_coverage']==a and a['translated_unique_ids']==7909 and a['per_output_display_row_sum']==7925 and a['published_field_row_counter']==7920 and a['battle_reviewed_rows']==755
assert len(rows)==13 and c['stats']=={'edit':7,'keep':6}and len(c['width_warnings'])==5 and sum(x[2]>x[3]for x in c['width_warnings'])==2
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={r['name']:sha256(Path('outputs',r['name']).read_bytes()).hexdigest()for r in p['outputs']};caches=prev['source_cache_hashes_unchanged'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert keys=={('RCKT32.DAT',i)for i in range(174,187)}and all(not r['apply']and r['original_references']for r in rows)
indexed=set()
for line in Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert keys<=indexed and len(indexed)==13118
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
body=[(w/'events-batch-133-intro.md').read_text(encoding='utf8').rstrip(),'','## 翻訳対照13개'.replace('翻訳対照','번역 대조'),'','현재 열은 디스크1 추출 스냅샷이며 이번 본문은 세 디스크가 같다. ␠는 줄 첫 공백이고 JSON에는 실제 공백으로 보존했다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(x['opcode']+' '+x['script_offset']for x in r['original_references']);ct=code(' '.join(r['controls']))+' · '+' · '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ct])+' |')
body+=['','## 공식 대조7행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for q in L('rocket-official-references-133.json'):body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |')
body+=['','## 표시 폭 확인5곳','','기존 최소 창을 넘는 추정은183·184의2곳이다. 단어나 조사를 줄이지 않고 실제 글꼴·창·사용자 지정 긴 이름 검수로 남긴다.','','| 위치 | 제안px | 최소 기존 창px | 현재 문구px |','|---|---:|---:|---:|']
for m,i,new,win,cur in c['width_warnings']:body.append(f'| {m}/{i} | {new} | {win} | {cur} |')
body+=['','## 범위와 남은 확인','','지역 직접 참조 초안은198/449개이며251개와 빈 직접 참조2개를 이어 확인한다. 원문264개·현재 세 디스크204개를 읽었고, 저장 텍스트4330개 중 원문4066개·현재4126개는 아직 독해하지 않았다. 읽기 위치는 `work/rocket-reading-plan-133.json`에 남겼다. 이번 밖의 문맥 확인 중 RCKTIN1/4와 RCKTIN3/3·149는 디스크1 현재 추출이2·3과 다름을 확인해 후속 번역에 기록했다. 글리프 미해석 항목이0이라는 사실만으로 자연스러운 한국어거나 실제 표시가 정상이라고 판정하지 않는다.','','누적 필드 고유ID는7922/13118개(60.39%)다. 전투755개·튜토리얼360개·획득279개는 그대로다. 이 수치는 원본 스크립트 참조가 추출된 세 디스크 고유ID 기준으로, 미추출85개 필드·전투·UI까지 포함한 전체 완료율이 아니다. 디스크1 전체와 전 구간 번역은 미완료이며, 모든 구간의 최종 대조 뒤 지휘자 채팅에 완료 보고한다.']
name='133-팔머의-기억과-타이니-브롱코-탈출.md';dest=Path('outputs')/name;text='\n'.join(body)+'\n';assert not dest.exists()and text.count('| **')==13
plan['maps']['RCKT32.DAT']['published_new_ids133']=list(range(174,187));plan.update(published_batch133=True,published_output_133=name,published_nonempty_direct=198,pending_nonempty_direct=251)
a.update(translated_unique_ids=7922,percent=round(7922/13118*100,2),published_field_row_counter=7933,per_output_display_row_sum=7938);a['per_output'][name]=13;a['legacy_row_counter_note']='출력별 표시행 합계7938. 기존 누적7933은35번에서08번 재수록5행을 제외하며 고유ID7922와 구별한다.'
p['outputs'].append({'name':name,'description':'타이니브롱코탈출RCKT32/174–186=13(수정7유지6).원문/hex/refs/current/이벤트스크립트3디스크동일.팔머우주개발부문총괄공식7행·기억회복원작사건·말더듬け3회복원·Cloud신경쓰지마올라타의결단·Cait한국지역말투교정·나나키무느낌표원형.원시전문/대사구간일치0·같은역할명과같은사건구별.원본0xce5진형600확인·전투별도.폭5중2초과추정/축약없음.지역198/449초안·251남음/빈2·원문264현재204독해.필드7922=60.39%·전투755튜토360획득279유지.'})
p['rocket_tiny_bronco_review_133']={**c,'output':str(dest),'field_unique_after':7922,'field_percent_after':a['percent'],'script_evidence':'work/rocket-tiny-bronco-script-evidence-133.json','cross_edition_comparison':'work/rocket-cross-edition-comparison-133.json'}
p['outstanding_checks'].append('133 필드13초안·팔머전투진형600은원본70 00 58 02로확인하고전투별도작성예정.폭5중RCKT32/183·184기존창초과추정/원문줄·조사축약없음.新글리프/실기미검수.문맥독해RCKTIN1/4 덕트·RCKTIN3/3 선내통로 및149시에라탈출안내의D1추출이D2·3과다름.문맥읽기만하였고이번13개초안에는포함하지않음.지역직접198/449·251남음/빈2미결.')
p['next']='로켓지역원본활성조우와직접진형600팔머의전투이름·기술·AI문구를추출해검토.이어상점·여관·후기재발사/산소통장면및지도명차이를원본과대조하여번역.모든구간최종대조후에만지휘자에게완료보고.'
p['next_evidence']='133 13발행→필드7922/13118=60.39%,출력133·전투755/튜토360/획득279유지.지역직접198/449·251남음/빈2별도.원문264현재204독해·실기/글리프미검수·기존132문서불변·완료보고pending·디스크1전체미완료·목표active.'
p['unique_field_coverage']=copy.deepcopy(a);assert p['completion_report_request']==L('completion-report-request.json')and sum(a['per_output'].values())==7938
dest.write_text(text,encoding='utf8');(w/'events-batch-133-review.md').write_text(text,encoding='utf8');h=sha256(dest.read_bytes()).hexdigest();p['rocket_tiny_bronco_review_133']['output_sha256']=h
for n,o in [('rocket-reading-plan-133.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
save('events-batch-133-publication-checks.json',{'new_output':name,'output_sha256':h,'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':13,'unique_field_coverage':7922,'percent':a['percent'],'field_legacy_counter':7933,'per_output_display_row_sum':7938,'battle_rows_unchanged':755,'acquisition_total_unchanged':279,'disc1_story_complete':False,'source_valid_read_region':264,'source_unread_region':4066,'current_read_region':204,'current_unread_region':4126,'region_direct_valid_drafted':198,'region_direct_valid_pending':251,'empty_original_direct_pending':2,'completion_report_request_preserved':p['completion_report_request'],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True})
print('133発行 フィールド7922/13118=60.39% 既存132文書と原本キャッシュ不変 完了報告未送信')
