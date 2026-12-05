from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,re,sys,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
D=[L(f'events-extraction-forgotten-capital-disc{d}.json')for d in(1,2,3)];scope=L('forgotten-capital-scope-157.json')['maps'];owners=L('parallel-work-ownership-forgotten157159.json')['owners']
config=[(157,'bone-sleeping','157-화석-발굴과-잠의-숲의-부탁.md',71,13,14),(158,'forgotten-homes','158-잊혀진-도시의-밤과-클라우드의-고백.md',135,5,1),(159,'forgotten-paths','159-북쪽을-향한-기억과-도시의-재방문.md',77,3,0)]
plan={'maps':{m:{'valid_source_ids':[r['string_id']for r in rs if r['original_slot_exists']],'cache_rows':len(rs),'direct_reference_ids':scope[m],'source_read_ids':[],'current_all3_read_ids':[]}for m,rs in D[0].items()},'physical_fields':17,'source_valid_total':2740,'current_cache_total':2740,'direct_reference_total':283,'extracted_does_not_mean_all_read':True,'runtime_checked':False,'no_build_or_execution':True}
assert sum(len(v['valid_source_ids'])for v in plan['maps'].values())==2740
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
def md(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
idx=set()
for line in(pipeline/'검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:idx.add((r['field'],r['string_id']))
assert len(idx)==13118
for batch,tag,name,count,acqcount,asks in config:
 p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L(f'events-batch-{batch-1}-publication-checks.json');assert len(p['outputs'])==batch-1 and p['unique_field_coverage']==a and a['battle_reviewed_rows']==817
 dest=Path('outputs')/name;assert not dest.exists()and not(w/f'events-batch-{batch}-proposals.json').exists()
 assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
 older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged'])
 for pat in['events-extraction-forgotten-altar-disc*.json','forgotten-altar-topology-disc*-161.json','forgotten-altar-event-scripts-disc*-161.json']:
  for f in w.glob(pat):caches.setdefault(f.name,sha256(f.read_bytes()).hexdigest())
 assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
 rows=copy.deepcopy(L(f'parallel-{batch}-{tag}-suggestions.json'));ev=L(f'parallel-{batch}-{tag}-evidence.json');worker=L(f'parallel-{batch}-{tag}-checks.json');refs=ev['official_rows'];keys={(r['field'],r['string_id'])for r in rows};expect={(m,i)for m,ids in owners[str(batch)]['fields'].items()for i in ids};assert keys==expect and len(rows)==count and keys<=idx
 used=set()
 for f in w.glob('events-batch-*-proposals.json'):
  x=json.loads(f.read_text(encoding='utf-8-sig'))
  if isinstance(x,list):used|={(r.get('field'),r.get('string_id'))for r in x if isinstance(r,dict)}
 assert not keys&used
 stat=Counter();warnings=[];var=[];hexvar=[];rootchanges=[]
 for r in rows:
  m=r['field'];i=r['string_id'];by={str(d+1):next(t for t in D[d][m]if t['string_id']==i)for d in range(3)};base=by['1'];jp=base['japanese'];old=r['text']
  assert all(r[k]==base[k]for k in['japanese','japanese_hex','original_references'])and base['original_references']
  if(batch,m,i)==(157,'SLFRST_1.DAT',168):assert'저 아가씨도'in r['text'];r['text']=r['text'].replace('저 아가씨도','저 아가씨에게도');r['reason']+=' 본체가 にも의 상대 방향을 아가씨에게도로 복원. 뒤의 위협 행동은 완성하지 않음.'
  if old!=r['text']:rootchanges.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
  ko=r['text']
  for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(batch,m,i,'code/punctuation/English/numbers')
  assert jp.count('〜')==ko.count('〜'),(m,i,'waves')
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in[jp,ko]];st,en=raw[4:6];n=en-st+1;assert len(pg[0])-n==st
   assert[len(s)-len(s.lstrip(' '))for s in pg[0][-n:]]==[len(s)-len(s.lstrip(' '))for s in pg[1][-n:]];stat['ask_calls']+=1
  r.update(current=base['korean'],current_basis_disc=1,current_by_disc={d:v['korean']for d,v in by.items()},current_hex_by_disc={d:v['patched_hex']for d,v in by.items()},current_windows_by_disc={d:v['patched_windows']for d,v in by.items()},current_references_by_disc={d:v['patched_references']for d,v in by.items()},root_reviewed=True,apply=False,reading_evidence=f'work/forgotten-capital-reading-plan-{batch}.json')
  if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
  elif len(set(r['current_hex_by_disc'].values()))>1:hexvar.append([m,i])
  r['checks']=[s for s in r['checks']if not any(z in s for z in['px','폭 추정','기본 이름 추정'])]
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(base['korean'])
  if px>win or(ko!=base['korean']and px>win-16):warnings.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 현행 최소 창 {win}px. 조사·정식명·원작호흡 축약 없이 폭 확인.')
  stat['keep'if ko==base['korean']else'edit']+=1
  if re.search(r'手に[い入]れた!|を入手!',jp):assert'손에 넣었다!'in ko;stat['acquisition']+=1
 assert stat['acquisition']==acqcount and stat['ask_calls']==asks and len(var)=={157:13,158:6,159:27}[batch]and not hexvar
 if batch==158:assert next(r['text']for r in rows if(r['field'],r['string_id'])==('LOSIN2.DAT',100))=='{CAIT SITH}\n「아니, 갑자기 격식을 차리시고.\n 무슨 일 있어요?」'
 for m,ids in owners[str(batch)]['fields'].items():plan['maps'][m]['source_read_ids']=list(ids);plan['maps'][m]['current_all3_read_ids']=list(ids);plan['maps'][m][f'published_ids{batch}']=list(ids)
 for m,t in plan['maps'].items():t['source_unread_ids']=sorted(set(t['valid_source_ids'])-set(t['source_read_ids']));t['current_unread_cache_ids']=sorted({r['string_id']for r in D[0][m]}-set(t['current_all3_read_ids']))
 read=sum(len(t['source_read_ids'])for t in plan['maps'].values());assert read==sum(q[3]for q in config if q[0]<=batch)
 plan.update(source_text_read=read,current_all3_read=read,source_unread=2740-read,current_unread=2740-read,direct_drafted=read,direct_pending=283-read,whole_region_read_claimed=False,published_batch=batch)
 unique=a['translated_unique_ids']+count;acqtotal={157:329,158:334,159:337}[batch];over=sum(z[2]>z[3]for z in warnings)
 c={'direct_rows':count,'stats':dict(stat),'root_edited_worker_rows':rootchanges,'current_text_variants':var,'current_same_decoded_hex_variants':hexvar,'original_all3_JP_hex_refs_equal':True,'current_unmapped_glyphs':0,'source_controls_newlines_spaces_punctuation_English_numbers_waves':True,'width_warnings':warnings,'official_reference_rows':len(refs),'raw_exact_same_event_full_utterances':0,'punctuation_only_official_wording_adoption':1 if batch==157 else 0,'normalization_as_sole_match_proof':False,'source_read_region':read,'source_unread_region':2740-read,'current_all3_read_region':read,'current_unread_region':2740-read,'region_direct_drafts':read,'region_direct_pending':283-read,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
 intro=(w/f'parallel-{batch}-{tag}-notes.md').read_text(encoding='utf-8-sig').rstrip()
 if rootchanges:intro+='\n\n## 본체의 최종 조정\n\n'+ '\n'.join('- '+z['field']+'/'+str(z['string_id'])+': '+md(z['worker_text'])+' → '+md(z['root_text'])for z in rootchanges)
 body=[intro,'','## 번역 대조','','현재 열은 디스크1 스냅샷이다. JSON에는 세 디스크 문구·hex·창·참조가 보존되어 있다. ␠는 원문 줄 첫 공백,↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
 for r in rows:
  loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
 body+=['','## 정식 대조표의 원시 근거','','같은 이름과 단순 공통 응답, 실제 사건 대응을 구별했다. 글자 단위로 정확한 같은 사건 전문 이식은0개이며,157의 세피로스를 맡기라는 문구는 실제 차이가 쉼표/표시 공백뿐임을 확인해 정식 어휘를 그대로 채택한 별도1건이다.159의 부겐하겐 웃음은 같은 인물의 시그니처이며 같은 사건 전체를 뜻하지 않는다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
 for q in refs:body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+md(q['id']),md(q['jp_text']),md(q['kr_text'])])+' |')
 body+=['','## 표시 폭과 읽기 범위','',f'ASK{asks}호출·획득{acqcount}개를 확인했다. 폭 경고{len(warnings)}개 중 기존 최소 창 초과 추정{over}개. 공식 명칭·조사·인물의 호흡을 줄이지 않았다. 새 문구 인코딩·실기 화면은 미검수다.','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
 for m,i,px,win,cur in warnings:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
 body+=['',f'지역17맵의 직접 참조283개 중 초안{read}개·미작성{283-read}개. 저장2740개 중 원문·현재 세 디스크를 읽은 것은 각각{read}개이며 나머지{2740-read}개는 미독해ID로 표시했다. 물의 제단5맵37개와 다른 미래/과거 장면은 별도 범위다.',f'필드 고유ID {unique}/13118개({unique/13118*100:.2f}%),전투817·튜토리얼360·획득문구{acqtotal}개. 이 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합이며 미추출85필드·전투/UI까지 포함한 전체 완료율은 아니다. 디스크1 전체와 모든 구간 번역은 미완료다. 모든 구간과 최종 대조가 끝난 뒤 지정한 지휘자 채팅에만 완료 보고한다. ROM 빌드·게임 실행은 하지 않았다.']
 text='\n'.join(body)+'\n';assert text.count('| **')==count and p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
 a['translated_unique_ids']=unique;a['percent']=round(unique/13118*100,2);a['published_field_row_counter']+=count;a['per_output_display_row_sum']+=count;a['per_output'][name]=count;a['legacy_row_counter_note']=f"출력별 표시행 합계{a['per_output_display_row_sum']}. 기존 누적{a['published_field_row_counter']}는35번 재수록5행제외. 고유ID{unique}와구별."
 p['outputs'].append({'name':name,'description':f'잊혀진도시권{count}개.수정{stat["edit"]}/유지{stat["keep"]},ASK{asks}/획득{acqcount},공식{len(refs)}행·정확동사건전문0(157부호차이공식어휘1별도).원작반복과사망전후/후기시점분리.폭{len(warnings)}중{over}초과.필드{unique}={a["percent"]}%,지역{read}/283.'})
 p[f'forgotten_capital_review_{batch}']={**c,'output':str(dest),'field_unique_after':unique,'acquisition_total_after':acqtotal,'full_history_clone':True,'root_full_JP_and_KO_read':True};p['unique_field_coverage']=copy.deepcopy(a)
 p['next']='신전직접전투25초안/내부2보류(160)와물의제단37(161)분신결과재독후발행.이어설원/가스트/대빙하/후기전구간·미추출85필드·전투/UI번역.모두끝난후지휘자완료보고.';p['next_evidence']=f'{batch}발행:필드{unique}/13118={a["percent"]}%,출력{batch},전투817튜토360획득{acqtotal}.지역17맵{read}/283직접초안·저장2740중{read}독해.다음160/161분신진행.전체미완료/보고미전송.'
 p['outstanding_checks'].append(f'{batch}도시권{count}초안.현재문변이{len(var)}·hex단독0.폭{len(warnings)}중{over}초과·잠정고유명사일부남음.새인코딩/실기미검수.143시드5/탑구호/내부전환보류유지.')
 dest.write_text(text,encoding='utf8');(w/f'events-batch-{batch}-review.md').write_text(text,encoding='utf8');(w/f'events-batch-{batch}-intro.md').write_text(intro+'\n',encoding='utf8')
 manual=[]
 for m in owners[str(batch)]['fields']:
  manual.append('['+m.removesuffix('.DAT')+']')
  for r in rows:
   if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
 (w/f'events-batch-{batch}.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
 for n,o in[(f'events-batch-{batch}-proposals.json',rows),(f'events-batch-{batch}-checks.json',c),(f'forgotten-capital-reading-plan-{batch}.json',plan),(f'forgotten-official-references-{batch}.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
 assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
 save(f'events-batch-{batch}-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':count,'unique_field_coverage':unique,'percent':a['percent'],'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_rows_unchanged':817,'acquisition_total_after':acqtotal,'region_direct_valid_drafted':read,'region_direct_valid_pending':283-read,'source_valid_read_region':read,'current_cache_read_region':read,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
 print(batch,count,dict(stat),'width',len(warnings),'over',over,'field',unique,a['percent'],'acq',acqtotal,'region',read,'refs',len(refs))
