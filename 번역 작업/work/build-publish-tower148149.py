from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,sys,copy
w=Path('work')
L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline')
sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig')
exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
D=[L(f'events-extraction-wutai-disc{d}.json')for d in(1,2,3)]
S={(m,r['string_id']):r for m,rs in D[0].items()for r in rs}
configs=[(148,'lower',[1,*range(101,176)],'148-오강의-탑-네-도전자와-아버지의-결투.md',8754,714,669,657),(149,'upper',[*range(176,247),251],'149-우타이를-지킬-힘과-뜻.md',8830,740,741,729)]
changes={148:{139:('공교롭게도 불장난은 아주 좋아해','안됐지만 불장난은 아주 좋아하거든'),167:('봐주지 마.','봐주지 마라.'),111:('힘의 화신이여 오라!','역변화초래!'),128:('속도의 화신이여 오라!','속변화초래!'),142:('마법의 화신이여 오라!','마변화초래!'),155:('무예의 화신이여 오라!','무변화초래!')},149:{206:('하지만 전쟁에 지고, 생각했네……','하지만 전쟁에 지고, 생각해 보았다……'),208:('필요한 것은 둘 다였네……','필요한 것은 둘 다였구나……')}}
intro148='''# 오강의 탑: 네 도전자와 아버지의 결투

5TOWER.DAT/1,101~175의76개 초안이다. 고리키는 유피에게 예를 갖추는 무인, 셰이크는 어른임을 우기며 도발하는 인물, 체호프는 단수 자칭인 이 몸을 쓰는 고풍스러운 인물, 스타니프는 자신을 사실상의 마지막 관문으로 여기는 무인으로 구별했다. 실제 나이·이름의 작가 모티브를 여기서 확정하지 않았다.

112는 칭찬이 아니라 패배 인정,127은 참전이 아니라 입회,153은 위층 사람이 입회하는 관례와 본인의 불패 자부심,160은 체호프 자신이 졌다는 뜻이다.153 두 번째 페이지의 빠진 여는 인용도 고치지 않았다.170의 なまぐさボウズ는 영감이라는 호칭이 아니므로 땡중으로 옮겼고,175는 웃음이 아니라 결투 뒤의 숨이다.117·130은 의도된 반복을 줄이지 않았다.

103의 それがしたちは 문답 결과와 후반236의 용례상 상대 일행으로 읽었으나 표준 이인칭·오타라고 단정하지 않는다. [쇼가쿠칸 사전](https://kotobank.jp/word/某-486627)은 자칭·불정칭을 제시한다. [生臭坊主의 사전 뜻](https://kotobank.jp/word/生臭坊主-589552)은 욕설의 어휘 근거다.

고리키·셰이크·체호프·스타니프, 오강의 탑·오강성·각 강성은 정식 한국어 직접 근거 미확인 잠정안이다. 구호는 원문의 한자 술법명과 고도의 다섯 박자를 한 계열로 묶어 역변화초래·속변화초래·마변화초래·무변화초래 / 총! 변! 화! 초! 래로 잠정 통일했다. 화신이여 오라로 풀어 외부 존재 소환이라는 뜻을 더하지 않았다. 역은 力이지 逆이 아니다. 공식 명칭이나 실제 독음·변신 연출을 직접 확인했다는 주장은 하지 않는다.103과 구호6줄은 최종 문구 보류다. 필드 구호와 전투 내부 상태 전환 라벨은 별도 자료다. 자세한 대안과 근거는 parallel-148-lower-tower-evidence.json 및 parallel-151-wutai-terms-review.md에 있다.
'''
intro149='''# 우타이를 지킬 힘과 뜻

5TOWER.DAT/176~246,251의72개 초안이다. 부녀는 결투 뒤 서로의 실력을 인정하며 웃는다. 유피는 힘을 가진 채 탑에 틀어박힌 어른들과 관광지가 된 우타이를 비난한다. 고도는 힘을 과시하는 강자가 다른 강자를 불러 전쟁이 된다고 말하고, 그 방식이 신라와 같아질 수 있음을 묻는다. 이는 무력을 영구히 포기하라는 교훈으로 단정할 장면이 아니다.208은 뜻이 없는 힘의 무의미함과 힘이 없는 뜻의 실현 불가능함을 구별하고, 고도 자신도 둘 다 필요하다고 깨닫는다. 리메이크의 임시정부·소논의 사정은 원작에 덧붙이지 않았다.

184는 소지 한도를 본 관찰이며 마테리아를 많이 지니지 말라는 명령이 아니다.236의 見そめられる는 쫓기다가 아니라 눈에 듦이다. それがしたち의 지칭은103과 함께 그대들로 읽되 어법 판단은 보류했다.232 힌트에 몬스터의 이름이나 획득법을 덧붙이지 않았다.

생환을 당부한 뒤 마테리아를 가지고 돌아오라는 농담, 마테에서 멈추고 소중히 하라는 말로 돌리는245, 마테를 꺼내려다 유피를 잘 부탁한다는246을 구별했다. 화해가 부녀의 마테리아 욕심까지 지웠다는 해석으로 미화하지 않았다.226과245의 같은 세 문장은 같은 한국어다. 파티원 반응은 서로 다른 선택 인물의 대사이며 한 사람이 연속해서 말하는 문장으로 보지 않았다.

고도·아빠 호칭은 로컬 정식 대조표를 따랐다.251의 소환 마테리아는 Remake Resident_TxtRes.csv/$Item_M_SUM_004의 원시 일본어 リヴァイアサン과 정식 한국어 리바이어던을 직접 대조했다. 수신님이라는 호칭을 모든 줄에서 리바이어던으로 바꾸지는 않았다. 같은 소환 마테리아 이름의 채택이며 장면 전체의 직접 대응은 아니다. 네 도전자·오강성 등은 전반과 같은 잠정 표기다.
'''
def md(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
indexed=set()
for line in (pipeline/'검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:indexed.add((r['field'],r['string_id']))
assert len(indexed)==13118
for batch,tag,ids,name,before,jread,kread,region in configs:
 p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L(f'events-batch-{batch-1}-publication-checks.json')
 assert len(p['outputs'])==batch-1 and p['unique_field_coverage']==a and a['translated_unique_ids']==before
 dest=Path('outputs')/name;assert not dest.exists()and not(w/f'events-batch-{batch}-proposals.json').exists()
 assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
 assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
 older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged'])
 for pattern in ['events-extraction-ancients-temple-disc*.json','ancients-temple-topology-disc*-152.json','ancients-temple-event-scripts-disc*-152.json']:
  for f in w.glob(pattern):caches.setdefault(f.name,sha256(f.read_bytes()).hexdigest())
 assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
 rows=copy.deepcopy(L(f'parallel-{batch}-{tag}-tower-suggestions.json'));assert len(rows)==len(ids)and[r['string_id']for r in rows]==ids
 used=set()
 for f in w.glob('events-batch-*-proposals.json'):
  x=json.loads(f.read_text(encoding='utf-8-sig'))
  if isinstance(x,list):used|={(r.get('field'),r.get('string_id'))for r in x if isinstance(r,dict)}
 assert not used&{('5TOWER.DAT',i)for i in ids}
 stats=Counter();warn=[];refs={};var=[];hexvar=[];held=[];root=[]
 for r in rows:
  m=r['field'];i=r['string_id'];base=S[m,i]
  assert all(r[k]==base[k]for k in ['japanese','japanese_hex','original_references'])and(m,i)in indexed
  worker=r['text']
  if i in changes[batch]:
   old,new=changes[batch][i];assert old in r['text'];r['text']=r['text'].replace(old,new)
   r['reason']+=' 본체 재검토: '+('구호를 한자 술법명 계열로 통일. 외부 화신 소환 의미를 덧붙이지 않는 잠정안.'if i in [111,128,142,155]else'인물의 어조와 대사 호흡을 원문 문맥에 맞게 다듬음.')
  if batch==149 and i==206:r['text']=r['text'].replace('하고 말이네……','하고 말이다……')
  if worker!=r['text']:root.append({'string_id':i,'worker_text':worker,'root_text':r['text']})
  jp=r['japanese'];ko=r['text'];by={str(d+1):next(t for t in D[d][m]if t['string_id']==i)for d in range(3)}
  for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(batch,i,'control/punctuation/literal')
  assert jp.count('〜')==ko.count('〜'),(batch,i,'waves')
  for fn in [lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(i,'space')
  r['checks']=[s for s in r['checks']if not any(z in s for z in ['px','폭 추정','폰트 폭'])]
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in[jp,ko]];st,en=raw[4:6];n=en-st+1
   assert len(pg[0])-n==st and[len(s)-len(s.lstrip(' '))for s in pg[0][-n:]]==[len(s)-len(s.lstrip(' '))for s in pg[1][-n:]];stats['ask_calls']+=1
  r.update(current=by['1']['korean'],current_basis_disc=1,current_by_disc={d:v['korean']for d,v in by.items()},current_hex_by_disc={d:v['patched_hex']for d,v in by.items()},current_windows_by_disc={d:v['patched_windows']for d,v in by.items()},current_references_by_disc={d:v['patched_references']for d,v in by.items()},reading_evidence=f'work/wutai-reading-plan-{batch}.json',root_reviewed=True,apply=False)
  if len(set(r['current_by_disc'].values()))>1:var.append(i)
  elif len(set(r['current_hex_by_disc'].values()))>1:hexvar.append(i)
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z]
  win=min(wins,default=320);px=width(ko);cur=width(r['current'])
  if px>win or(ko!=r['current']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 세 디스크 최소 현행 창 {win}px. 조사·문구 축약 없이 폭 확인 필요.')
  r['final_wording_held']=(batch==148 and i in[103,111,128,142,155,172,174])or(batch==149 and i==236)
  if r['final_wording_held']:r['status']='draft-provisional';held.append(i)
  for q in r['official_reference_rows']:refs[q['edition'],q['file'],q['id']]=q
  stats['keep'if ko==r['current']else'edit']+=1
  if batch==149 and i==251:assert ko=='『리바이어던』 마테리아를 손에 넣었다!';stats['acquisition']+=1
 assert(stats['ask_calls'],stats['acquisition'])==((5,0)if batch==148 else(0,1))
 if batch==148:assert var==[1,104,136,153,158,163,167]and hexvar==[]
 else:assert var==hexvar==[]
 plan=copy.deepcopy(L(f'wutai-reading-plan-{batch-1}.json'));m=plan['maps']['5TOWER.DAT']
 m['source_read_ids']=sorted(set(m['source_read_ids'])|set(ids));m['current_all3_read_ids']=sorted(set(m['current_all3_read_ids'])|set(ids));m['source_unread_valid_ids']=sorted(set(m['valid_text_ids'])-set(m['source_read_ids']));m['current_unread_cache_ids']=sorted(set(range(m['raw_cache_rows']))-set(m['current_all3_read_ids']));m[f'published_new_ids{batch}']=ids
 plan['source_text_locations_read']=sum(len(v['source_read_ids'])for v in plan['maps'].values());plan['current_all3_cache_locations_read']=sum(len(v['current_all3_read_ids'])for v in plan['maps'].values());assert(plan['source_text_locations_read'],plan['current_all3_cache_locations_read'])==(jread,kread)
 plan.update({f'selected_batch{batch}_ids':{'5TOWER.DAT':ids},f'published_batch{batch}':True,f'published_output_{batch}':name,f'current_text_variants{batch}':var,f'current_same_decoded_hex_variants{batch}':hexvar,'published_nonempty_direct':region,'pending_nonempty_direct':729-region})
 unique=before+len(rows);acq=298+(batch==149);over=sum(z[2]>z[3]for z in warn)
 c={'direct_rows':len(rows),'stats':dict(stats),'held_final_wording_ids':held,'root_edited_worker_rows':root,'width_warnings':warn,'current_text_variants':var,'current_same_decoded_hex_variants':hexvar,'original_selected_source_hex_refs_all3_equal':True,'controls_newlines_spaces_punctuation_English_numbers_and_waves_preserved':True,'official_reference_rows_saved':len(refs),'confirmed_same_event_full_transplants':0,'normalization_as_sole_match_proof':False,'source_valid_read_region':jread,'source_unread_region':2761-jread,'current_all3_cache_read_region':kread,'current_cache_unread_region':2762-kread,'region_direct_drafted':region,'region_direct_pending':729-region,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
 intro=intro148 if batch==148 else intro149
 body=[intro.rstrip(),'','## 번역 대조','','현재 열은 디스크1 스냅샷이다. JSON에는 세 디스크 문구·hex·창·참조를 보존했다. ␠는 줄 첫 공백,↵는 원래 줄 전환이다.','','| 지도/ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
 for r in rows:
  loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
 body+=['','## 정식 대조표 근거','','이름·호칭·말투 참고와 같은 이름 채택의 근거다. 같은 사건의 대사 전문을 이식한 경우는0개다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
 for q in refs.values():body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+md(q['id']),md(q['jp_text']),md(q['kr_text'])])+' |')
 body+=['','## 표시와 범위 확인','',f'ASK {stats["ask_calls"]}개·획득 {stats["acquisition"]}개. 폭 경고{len(warn)}곳 중 기존 최소 창 초과 추정{over}곳. 조사·공식 문구를 줄이지 않고 확인점으로 남겼다. 새 문구 인코딩·실기 화면은 미검수다.','','| 위치 | 제안px | 최소 현행 창px | 현재px |','|---|---:|---:|---:|']
 for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
 body+=['',f'우타이25맵 직접 참조729개 중 초안{region}개·미작성{729-region}개다. 원문 독해{jread}/2761·현재 세 디스크{kread}/2762개이며, 미독해 원문{2761-jread}개·현재{2762-kread}개를 읽기 계획에 표시했다. 추출과 독해·번역은 다르다.',f'누적 필드 고유ID {unique}/13118개({unique/13118*100:.2f}%). 전투784·튜토리얼360·획득문구{acq}개다. 이 비율은 추출된 세 디스크 원본 참조 고유ID 기준이며 전투/UI/미추출85필드까지 포함한 전체 완료율이 아니다. 디스크1 전체·모든 구간 번역은 미완료다.143/5 원문 판단 보류도 유지한다. 전체 번역과 최종 대조가 끝난 뒤 지정한 지휘자 채팅에 완료 보고한다. ROM 빌드·게임 실행은 하지 않았다.']
 text='\n'.join(body)+'\n';assert text.count('| **')==len(rows)
 assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
 a['translated_unique_ids']=unique;a['percent']=round(unique/13118*100,2);a['published_field_row_counter']+=len(rows);a['per_output_display_row_sum']+=len(rows);a['per_output'][name]=len(rows)
 a['legacy_row_counter_note']=f"출력별 표시행 합계{a['per_output_display_row_sum']}. 기존 누적{a['published_field_row_counter']}는35번 재수록5행 제외. 고유ID{unique}와 구별."
 p['outputs'].append({'name':name,'description':f'오강의 탑{len(rows)}개. 수정{stats["edit"]}/유지{stats["keep"]},ASK{stats["ask_calls"]}/획득{stats["acquisition"]},공식{len(refs)}행·같은사건전문0.본체말투재검토,최종보류{held},폭{len(warn)}중{over}초과.필드{unique}={a["percent"]}%,우타이{region}/729.'})
 p[f'wutai_tower_review_{batch}']={**c,'output':str(dest),'field_unique_after':unique,'acquisition_total_after':acq,'full_history_clone':True,'shared_ledger_root_only':True};p['unique_field_coverage']=copy.deepcopy(a)
 p['next']='우타이 실제진형8개의 전투33개 본체 통합, 내부전환6라벨 보류 근거 기록. 고대종의 신전419개를 겹치지 않는 맵별 분신 범위로 번역. 모든 구간 완료와 최종 대조 후 지휘자 채팅에 보고.'
 p['next_evidence']=f'{batch}발행:필드{unique}/13118={a["percent"]}%,출력{batch}.우타이{region}/729직접참조초안.전투784·튜토360·획득{acq}.원문{jread}/2761현재{kread}/2762독해.보고미전송·전체미완료.'
 p['outstanding_checks'].append(f'{batch}탑{len(rows)}초안.잠정네인명/오강성/강성,103·236지칭과6구호최종판단보류.폭{len(warn)}중{over}초과.새인코딩/실기미검수.143시드5원문보류유지.8진형전투별도통합.')
 dest.write_text(text,encoding='utf8');(w/f'events-batch-{batch}-review.md').write_text(text,encoding='utf8');(w/f'events-batch-{batch}-intro.md').write_text(intro,encoding='utf8')
 manual=['[5TOWER]']+[str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else'')for r in rows]
 (w/f'events-batch-{batch}.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
 for n,o in[(f'events-batch-{batch}-proposals.json',rows),(f'events-batch-{batch}-checks.json',c),(f'wutai-reading-plan-{batch}.json',plan),(f'tower-official-references-{batch}.json',list(refs.values())),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
 assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
 save(f'events-batch-{batch}-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':len(rows),'unique_field_coverage':unique,'percent':a['percent'],'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_rows_unchanged':784,'acquisition_total_after':acq,'region_direct_valid_drafted':region,'region_direct_valid_pending':729-region,'source_valid_read_region':jread,'current_cache_read_region':kread,'held_final_wording_ids':held,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
 print(batch,'rows',len(rows),dict(stats),'width',len(warn),'over',over,'field',unique,a['percent'],'region',region,'JP/read',jread,'KR/read',kread,'refs',len(refs),'held',held)
