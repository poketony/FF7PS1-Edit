from pathlib import Path
import json,re,sys,copy
from hashlib import sha256
from collections import Counter
w=Path('work'); L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');assert len(p['outputs'])==161 and p['unique_field_coverage']==a and a['translated_unique_ids']==9641
prev=L('events-batch-161-publication-checks.json');assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
caches=copy.deepcopy(prev['source_cache_hashes_unchanged'])
for d in(1,2,3):
 for n in[f'events-extraction-icicle-gast-disc{d}.json',f'icicle-gast-topology-disc{d}-162.json',f'icicle-gast-event-scripts-disc{d}-162.json']: caches[n]=sha256((w/n).read_bytes()).hexdigest()
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
D=[L(f'events-extraction-icicle-gast-disc{d}.json')for d in(1,2,3)];fullscope=L('icicle-gast-scope-162.json')['maps'];remaining=L('whole-field-remaining-inventory-161.json')['remaining_ids_by_map']
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
def md(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
read={m:[]for m in fullscope};acq_total=337
for n,stem,name,total in[(162,'parallel-162-icicle-village','162-아이시클-마을과-눈밭의-사람들.md',83),(163,'parallel-163-gast-inn','163-가스트의-기록과-가족의-목소리.md',119)]:
 assert len(p['outputs'])==n-1
 rows=copy.deepcopy(L(stem+'-suggestions.json'));ev=L(stem+'-evidence.json');wc=L(stem+'-checks.json');refs=ev['official_rows'];keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==total
 assert all(i in remaining[m]for m,i in keys)
 stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[];acqs=[]
 for r in rows:
  m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];old=r['text']
  if(m,i)==('SNINN_B1.DAT',7):
   r['text']=old.replace('그런데라니, 대체','많았는데라니, 대체');r['reason']+=' 본체 재독:3의 아는 게 아주 많았는데 말이야… 중 많았는데를 직접 되받도록 많았는데라니로 맞춤. 원문けどな의 연결을 번역문에서도 들리게 함.'
  if(m,i)==('SNMAYOR.DAT',19):
   r['text']=old.replace('오랫동안 정들었던 땅에서','오랜 세월 정든 땅에서');r['reason']+=' 본체 낭독에서 長年親しんだ의 오랜 친숙함을 오랜 세월 정든으로 자연스럽게 다듬음.'
  if(m,i)==('SNW_W.DAT',2):
   r['final_wording_held']=True;r['checks'].append('본체:아이가 할아버지를 깨우는3과 선행reqew를 함께 확인. 현행 드르렁도 잠든 연출의 문맥 근거가 있으므로 오역으로 단정하지 않음. 웅얼웅얼은 잠정이며 실제 소리/연출 최종 확인 필요.');r['reason']+=' 본체는3의 깨우기 및 선행reqew를 확인해 현행 코고는 소리 독해도 열어 두며 잠정안을 확정하지 않음.'
  if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
  jp=b['japanese'];ko=r['text']
  assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references']
  assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references'])
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  jp_punct=jp.replace('コスタ・デル・ソル','コスタデルソル')if(m,i)==('SNINN_1.DAT',8)else jp
  assert tokens(jp)==tokens(ko)and punct(jp_punct)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'source form')
  assert jp.count('〜')==ko.count('〜')
  for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]: assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;start,end=raw[4:6];page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>=end+1;asks.append({'field':m,'string_id':i,**ask})
  if re.search(r'手に[い入]れた',jp):assert'손에 넣었다'in ko;acqs.append([m,i])
  r.update(current=b['korean'],current_basis_disc=1,current_by_disc={d:v['korean']for d,v in by.items()},current_hex_by_disc={d:v['patched_hex']for d,v in by.items()},current_windows_by_disc={d:v['patched_windows']for d,v in by.items()},current_references_by_disc={d:v['patched_references']for d,v in by.items()},root_reviewed=True,apply=False,reading_evidence=f'work/icicle-gast-reading-plan-{n}.json')
  if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
  elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
  r['checks']=[t for t in r['checks']if not any(z in t for z in['px','폭 추정','기본 이름 추정'])]
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
  if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사·정식 표현·원작 호흡을 줄이지 않고 표시 확인.')
  stat['keep'if ko==b['korean']else'edit']+=1;read[m].append(i)
 assert len(asks)==(8 if n==162 else 6)and len(acqs)==(4 if n==162 else 2)
 assert len(var)==(1 if n==162 else 0)and len(hx)==(11 if n==162 else 21)
 scope={m:sorted(i for f,i in keys if f==m)for m in fullscope if any(f==m for f,i in keys)}
 plan={'maps':{},'stored_total':206,'source_text_read':sum(map(len,read.values())),'current_all3_read':sum(map(len,read.values())),'direct_reference_total':202,'direct_drafted':sum(map(len,read.values())),'direct_pending':202-sum(map(len,read.values())),'source_unread':206-sum(map(len,read.values())),'whole_region_read_claimed':False,'runtime_checked':False,'no_build_or_execution':True}
 for m,rr in D[0].items():
  valid=[r['string_id']for r in rr if r['original_slot_exists']];assert len(valid)==len(rr);plan['maps'][m]={'valid_source_ids':valid,'source_read_ids':sorted(read[m]),'current_all3_read_ids':sorted(read[m]),'source_unread_valid_ids':sorted(set(valid)-set(read[m])),'current_unread_cache_ids':sorted(set(valid)-set(read[m])),'published_new_ids':scope.get(m,[])}
 held=[[r['field'],r['string_id']]for r in rows if r.get('final_wording_held')];acq_total+=len(acqs)
 c={'direct_rows':total,'stats':dict(stat),'ask_calls':asks,'acquisitions':acqs,'root_edited_worker_rows':changes,'root_JP_current_KO_full_read':True,'root_context_echo_reviewed':True,'official_reference_rows':len(refs),'same_event_official_full_transplants':0,'current_text_variants':var,'current_same_decoded_hex_variants':hx,'source_all3_JP_hex_refs_equal':True,'controls_LF_pages_spaces_choices_English_punctuation_numbers_waves_preserved':True,'official_Costa_name_punctuation_exception':n==163,'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'final_wording_held':held,'source_text_read_in_region':plan['source_text_read'],'current_all3_read_in_region':plan['current_all3_read'],'stored_unread_in_region':plan['source_unread'],'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
 intro=(w/(stem+'-notes.md')).read_text(encoding='utf-8-sig').rstrip()
 if n==163:
  intro=intro.replace('그래서 그런데라니, 대체/무슨 일이 있었는데?로','본체는3의 많았는데를 직접 되받는 많았는데라니, 대체/무슨 일이 있었는데?로');intro+='\n\n본체는19의 長年親しんだ를 오랜 세월 정든으로 낭독 교정했고, 주점7은3의 말끝을 실제 한국어에서도 되받도록 많았는데라니로 맞췄다.'
 else:intro+='\n\n본체는 무기 상점2를 세 번째 최종 문구 보류로 추가했다. 아이가 할아버지를 깨우는3과 선행reqew가 있으므로 현행 드르렁에도 문맥 근거가 있다. 웅얼웅얼은 잠정안이며 현재안을 오역이라고 확정하지 않는다.'
 unique=a['translated_unique_ids']+total;percent=round(unique/13118*100,2);intro+=f'\n\n## 본체 통합\n\n이번{total}개 원문·현재문·초안·근거를 재독했다. 직접 호출{total}개 신규 초안이며 지역 저장206개 중 누적{plan["source_text_read"]}개를 읽었다. 나머지{plan["source_unread"]}개는 미독해로 표시했다. 신규 인코딩·게임 구동은 하지 않았다.\n'
 body=[intro,'','## 번역 대조','','현재 열은 디스크1 스냅샷이며 JSON은 세 디스크의 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
 for r in rows:
  loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
 body+=['','## 정식 원시 대조','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
 for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
 body+=['','## 표시 확인','','| 위치 | 제안px | 최소 기존 창px | 현재px |','|---|---:|---:|---:|']
 for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
 body+=['',f'필드 원본 참조의 세 디스크 고유ID {unique}/13118개({percent}%). 전투842·튜토리얼360·획득문구{acq_total}개. 필드 비율은 미추출85필드·전투·UI까지 포함한 전체 완료율이 아니다. 전체 구간과 최종 대조가 남아 있으며, 모두 마친 뒤 지정한 지휘자 채팅에 완료 보고한다. ROM 빌드·게임 실행 없음.']
 text='\n'.join(body)+'\n';assert text.count('| **')==total;dest=Path('outputs')/name;assert not dest.exists();older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
 a['translated_unique_ids']=unique;a['percent']=percent;a['published_field_row_counter']+=total;a['per_output_display_row_sum']+=total;a['per_output'][name]=total;a['legacy_row_counter_note']=f'출력별 표시행합계{a["per_output_display_row_sum"]}.기존누적{a["published_field_row_counter"]}는35번재수록5행제외.고유ID{unique}와구별.'
 p['outputs'].append({'name':name,'description':f'{total}개 신규.수정{stat["edit"]}/유지{stat["keep"]}.ASK{len(asks)}·획득{len(acqs)}.공식{len(refs)}행/전문이식0.현재변이{len(var)}/hex단독{len(hx)}.폭경고{len(warn)}중{c["width_over_count"]}초과추정.최종문구보류{len(held)}.필드{unique}={percent}%.'});p['unique_field_coverage']=copy.deepcopy(a);p[f'icicle_gast_review_{n}']={**c,'full_history_clone':True,'field_unique_after':unique,'acquisition_total_after':acq_total,'output':str(dest)}
 p['acquisition_wording']+=f' {n}번 획득{len(acqs)}개를 손에 넣었다!로 검토해 누적{acq_total}개.'
 p['next']='164정식표기한정회고검토,165대빙하124·166가이아절벽48·167전투·168미판독진단·169회오리입구95와이후전체구간계속.최종대조후지휘자완료보고.';p['next_evidence']=f'{n}발행:필드{unique}/13118={percent}%,전투842획득{acq_total}.아이시클8맵직접참조누적{plan["direct_drafted"]}/202초안,저장206중{plan["source_text_read"]}전문독해.전체미완료/보고미전송.'
 p['outstanding_checks'].append(f'{n} 아이시클계열{total}초안.폭경고{len(warn)}/초과{c["width_over_count"]},최종보류{held}.원본부호·コード保存、実機未確認.'.replace('コード保存、実機未確認','제어보존·실기미검수'))
 assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
 dest.write_text(text,encoding='utf8');(w/f'events-batch-{n}-review.md').write_text(text,encoding='utf8');(w/f'events-batch-{n}-intro.md').write_text(intro+'\n',encoding='utf8')
 manual=[]
 for m in scope:
  manual.append('['+m.removesuffix('.DAT')+']')
  for r in rows:
   if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
 (w/f'events-batch-{n}.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
 for fn,o in[(f'events-batch-{n}-proposals.json',rows),(f'events-batch-{n}-checks.json',c),(f'icicle-gast-reading-plan-{n}.json',plan),(f'icicle-gast-official-references-{n}.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,o)
 assert all(sha256(Path('outputs',f).read_bytes()).hexdigest()==h for f,h in older.items())and all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in caches.items())
 assert sum(a['per_output'].values())==a['per_output_display_row_sum']and p['unique_field_coverage']==a
 save(f'events-batch-{n}-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':total,'unique_field_coverage':unique,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_rows_unchanged':842,'acquisition_total_after':acq_total,'source_valid_read_region':plan['source_text_read'],'current_cache_read_region':plan['current_all3_read'],'region_direct_valid_drafted':plan['direct_drafted'],'region_direct_valid_pending':plan['direct_pending'],'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
 print(n,'발행',total,dict(stat),'필드',unique,percent,'획득',acq_total,'폭',len(warn),c['width_over_count'],'보류',held)
