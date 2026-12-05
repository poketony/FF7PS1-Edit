from pathlib import Path
import json,copy,re,sys
from hashlib import sha256
from collections import Counter
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-164-publication-checks.json');assert len(p['outputs'])==164 and a['translated_unique_ids']==9843 and p['unique_field_coverage']==a
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256'] and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
caches=copy.deepcopy(prev['source_cache_hashes_unchanged'])
for d in(1,2,3):
 for n in[f'events-extraction-glacier-cliff-disc{d}.json',f'glacier-cliff-topology-disc{d}-165.json',f'glacier-cliff-event-scripts-disc{d}-165.json']:caches[n]=sha256((w/n).read_bytes()).hexdigest()
D=[L(f'events-extraction-glacier-cliff-disc{d}.json')for d in(1,2,3)];remaining=L('whole-field-remaining-inventory-161.json')['remaining_ids_by_map'];read={m:[]for m in D[0]};acq_total=343
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
def md(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
notes166='''# 가이아의 절벽과 바레트의 성찰

GAIAFOOT·GAIA·GAIIN의12맵 직접 참조48개를 본체가 원문·현재 한글과 함께 읽고 번역했다. 대빙하 HYOU124개와 범위를 나눴다. 모든 제안 apply:false, ROM 빌드·게임 실행 없음.

## 바레트의 모순을 남기는 이유

GAIAFOOT/3~6은 ballet/4의 MES06c8→06db→06ee→0701로 이어진다. 자연을 대단하다고 느끼지만 이런 곳에서 살기는 사양할 자신, 그래도 살게 되면 궁리해서 편하게 만들 인간을 차례로 생각한다. 그 궁리의 끝이 미드가르인지 묻자, 신라의 모든 것을 나쁘다고 말하기 어려워지는 생각에 스스로 놀라 소리친다. 인간의 생존과 편의를 이해하는 순간이 신라의 착취와 폭력을 면죄하는 정답이 되는 것은 아니다. 반대로 이 망설임을 지워 바레트를 줄곧 같은 확신만 외치는 인물로 만들지도 않았다.

별이 우리 편이 아닌 듯하다는7은 ballet/1의 MES064f다. 바로 다음에 적도 아니라고 말하며 인간을 상대하지 않는 듯하다고 덧붙인다. 별을 위해 싸우는 인간의 목적과 별이 인간을 우선할 이유는 별개라는 느낌이다. 이는 원작 끝의 인간과 별의 관계를 다시 생각하게 하지만, 바레트가 결말의 판정을 이미 아는 것처럼 대사에 답을 넣지 않았다. 인물의 감각을 읽은 해석이며 제작진의 의도를 확정한 주장이 아니다.

3의 工夫를 궁리로 받아4와 연결했고,4의 긴 침묵4개·5의 포효·6의 자기 반박을 지켰다.5는 원문의 우+길어진 여섯 모음에 맞췄다. 현재 부히히히기기기는 현재 자료의 해독문이며 실기에서 그런 웃음이 출력된다고 단정하지 않는다.

## 동료의 목소리와 화면 문구

티파8은 끄떡없다고 말해야 버틸 수 있다는 지침을 드러낸다. 레드9는 절벽 너머에 대한 어린 호기심, 시드11은 날 수만 있다면 쉽게 넘을 텐데라는 조종사의 답답함과 허풍을 보인다. 캐트시13은 정보원다운 친근한 존대이며 실제さん은 씨로 남겼다. 무기명 비명에는 새 화자를 붙이지 않았다.

체온3문구는 원문6칸/개행/5칸과 度를 도로 옮긴 실제 단위다. 동적 숫자를 새로 넣거나 ℃로 바꾸지 않았다. 글자 없는 종단 경계와 구별해3개 원문ID의 초안으로 센다. 방향 선택의 순서와 ASK14호출, GAIIN5/3의 아니오→예 순서도 유지했다. 같은 세이브 안내2개·HP/MP 회복은 기발행 정본을 그대로 썼다.

## 명칭의 근거와 한계

정식 원시표의 리본·미드가르·루퍼스, 앞서 직접 확인한 엘릭서를 사용한다. 정식 근거의 일본어/한국어/판본/file/id는 아래에 남겼다. 재블린·인핸스 소드·스피드 업·라스트 엘릭서·열화의 팔찌와 가이아의 절벽/절벽 기슭/절벽 내부는 동일 대상의 공식 한국어 직접 출전을 확보하지 못한 잠정안이다. 부분명칭 엘릭서를 근거로 라스트 엘릭서 전체가 공식이라 하지 않았다. 두 CSV와 관련 공식 자료 검색에서 찾지 못했다는 범위만 말하며, 팬 명칭을 공식으로 채택하지 않았다.

조사·어미·늘임·원래 부호·공백·이름 삽입·선택/줄/페이지·원래 영어·수치를 보존했다. 창 폭을 맞추기 위해 조사를 덜거나 표현을 축약하지 않았다. 새 인코딩과 실제 화면은 미검수다.
'''
for n,stem,name,total in[(165,'parallel-165-great-glacier','165-대빙하와-동료들의-반응.md',124),(166,'parallel-166-gaia-root','166-가이아의-절벽과-바레트의-성찰.md',48)]:
 assert len(p['outputs'])==n-1;rows=copy.deepcopy(L(stem+'-suggestions.json'));ev=L(stem+'-evidence.json');keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==total and all(i in remaining[m]for m,i in keys)
 if n==165:
  allrefs=ev['voice_reference_rows']+[r for t in ev['terms'].values()for r in t.get('rows',[])]+[r for x in rows for r in x.get('official_reference_rows',[])];refmap={(r['edition'],r['file'],r['id']):r for r in allrefs};refs=list(refmap.values());intro=(w/(stem+'-notes.md')).read_text(encoding='utf-8-sig')
 else:
  refs=copy.deepcopy(L('parallel-166-gaia-root-exact-term-references.json')['rows']);refs+=copy.deepcopy(L('parallel-165-great-glacier-evidence.json')['terms']['エリクサー']['rows']);intro=notes166
 stat=Counter();var=[];hx=[];warn=[];asks=[];acqs=[];changes=[]
 for r in rows:
  m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];old=r['text']
  if n==165 and i==53:
   assert'☐버튼 눌러 봐!'in old;r['text']=old.replace('☐버튼 눌러 봐!','☐버튼으로 한번 봐!');r['reason']+=' 본체는 원문で見てみろ의 버튼으로 보는 동작을 직접 살리고 눌러의 생략된 조사를 피하도록 한번 봐로 다듬음.'
  if(m,i)==('GAIAFOOT.DAT',3):
   r['text']=old.replace('나는, 두말 않고 봐달라고\n 대답할 거야','나는, 두말 않고 그것만은\n 봐달라고 할 거야');r['reason']+=' 본체 낭독에서 거주 요구를 사양하는 カンベンしてくれ의 부탁을 그것만은 봐달라고로 자연스럽게 연결.'
  if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
  jp=b['japanese'];ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references']
  assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
  assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'source form');assert jp.count('〜')==ko.count('〜')
  for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  r['ask']=copy.deepcopy(b['ask']);r['controls']=copy.deepcopy(b['control_bytes'])
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;start,end=raw[4:6];page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>=end+1;asks.append({'field':m,'string_id':i,**ask})
  if re.search(r'手に[い入]れた',jp):assert'손에 넣었다'in ko;acqs.append([m,i])
  r.update(current=b['korean'],current_basis_disc=1,current_by_disc={d:v['korean']for d,v in by.items()},current_hex_by_disc={d:v['patched_hex']for d,v in by.items()},current_windows_by_disc={d:v['patched_windows']for d,v in by.items()},current_references_by_disc={d:v['patched_references']for d,v in by.items()},root_reviewed=True,apply=False,reading_evidence=f'work/glacier-cliff-reading-plan-{n}.json')
  if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
  elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
  r['checks']=[t for t in r['checks']if not any(z in t for z in['px','추정 폭','폭 추정','기본 이름 추정'])]
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
  if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사·정식 표현·원작 호흡을 줄이지 않고 표시 확인.')
  stat['keep'if ko==b['korean']else'edit']+=1;read[m].append(i)
 assert len(asks)==(2 if n==165 else 14)and len(acqs)==(6 if n==165 else 7);assert len(var)==(27 if n==165 else 10)and len(hx)==(12 if n==165 else 8)
 # 같은 일본어 전체 payload는 지역 안에서도 같은 제안으로 유지한다.
 groups={}
 for r in rows:groups.setdefault(r['japanese'],set()).add(r['text'])
 assert all(len(v)==1 for v in groups.values());scope={m:sorted(i for f,i in keys if f==m)for m in D[0]if any(f==m for f,i in keys)}
 plan={'maps':{},'stored_total':1422,'source_text_read':sum(map(len,read.values())),'current_all3_read':sum(map(len,read.values())),'direct_reference_total':172,'direct_drafted':sum(map(len,read.values())),'direct_pending':172-sum(map(len,read.values())),'source_unread':1422-sum(map(len,read.values())),'excluded_failed_HYOU14':'미판독 유지·대사0/분모제외 아님','whole_region_read_claimed':False,'runtime_checked':False,'no_build_or_execution':True}
 for m,rr in D[0].items():
  valid=[r['string_id']for r in rr if r['original_slot_exists']];assert len(valid)==len(rr);plan['maps'][m]={'valid_source_ids':valid,'source_read_ids':sorted(read[m]),'current_all3_read_ids':sorted(read[m]),'source_unread_valid_ids':sorted(set(valid)-set(read[m])),'current_unread_cache_ids':sorted(set(valid)-set(read[m])),'published_new_ids':scope.get(m,[])}
 acq_total+=len(acqs);unique=a['translated_unique_ids']+total;percent=round(unique/13118*100,2)
 c={'direct_rows':total,'stats':dict(stat),'ask_calls':asks,'acquisitions':acqs,'root_changes':changes,'root_JP_current_KO_full_read':True,'root_duplicate_groups_human_read_and_all124_coordinates_compared':n==165,'full_history_clone':n==165,'root_authored':n==166,'official_reference_rows':len(refs),'same_event_official_full_transplants':0,'current_text_variants':var,'current_same_decoded_hex_variants':hx,'source_all3_JP_hex_refs_equal':True,'controls_LF_pages_spaces_choices_English_punctuation_numbers_waves_preserved':True,'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'source_read_region':plan['source_text_read'],'stored_unread_region':plan['source_unread'],'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
 intro+='\n\n## 본체 통합\n\n원문·현재 세 디스크 문구와 제안을 재독·대조했다. '+('시드의53은 ☐버튼으로 한번 봐!로 다듬어 원문의 보는 동작과 조사를 살렸다.'if n==165 else'바레트3은 거주 요청을 거절하는 부탁의 한국어 연결을 다듬었다.')+f' 현재 계산의 폭 경고는{len(warn)}개, 최소 창 초과 추정은{c["width_over_count"]}개다. 표현을 줄이거나 창·줄을 변경하지 않았다.\n'
 body=[intro,'','## 번역 대조','','현재 열은 디스크1 스냅샷이며 JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
 for r in rows:
  loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
 body+=['','## 정식 원시 대조','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
 for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
 body+=['','## 표시 확인','','| 위치 | 제안px | 최소 기존 창px | 현재px |','|---|---:|---:|---:|']
 for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
 body+=['',f'대빙하·절벽30개 성공 맵은 저장1422개 중 누적{plan["source_text_read"]}개 원문·현재문을 읽었다. 직접 참조 초안{plan["direct_drafted"]}/172개, 나머지 저장{plan["source_unread"]}개는 미독해다. 실패HYOU14는 빈 맵으로 처리하지 않는다.',f'필드 원본 참조의 세 디스크 고유ID {unique}/13118개({percent}%). 전투842·튜토리얼360·획득문구{acq_total}개. 필드 비율은 미추출85필드·전투·UI까지 포함한 전체 완료율이 아니다. 전체 구간과 최종 대조가 남아 있으며 완료 보고는 미전송이다. ROM 빌드·게임 실행 없음.']
 text='\n'.join(body)+'\n';assert text.count('| **')==total;dest=Path('outputs')/name;assert not dest.exists();older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
 a['translated_unique_ids']=unique;a['percent']=percent;a['published_field_row_counter']+=total;a['per_output_display_row_sum']+=total;a['per_output'][name]=total;a['legacy_row_counter_note']=f'출력별 표시행합계{a["per_output_display_row_sum"]}.기존누적{a["published_field_row_counter"]}는35번재수록5행제외.고유ID{unique}와구별.'
 p['outputs'].append({'name':name,'description':f'{total}신규·수정{stat["edit"]}/유지{stat["keep"]}.ASK{len(asks)}·획득{len(acqs)}·공식{len(refs)}행.현재변이{len(var)}/hex단독{len(hx)},폭{len(warn)}/초과{c["width_over_count"]}.필드{unique}={percent}%.'});p['unique_field_coverage']=copy.deepcopy(a);p[f'glacier_cliff_review_{n}']={**c,'field_unique_after':unique,'acquisition_total_after':acq_total,'output':str(dest)}
 p['acquisition_wording']+=f' {n}번 획득{len(acqs)}개를 손에 넣었다!로 검토해 누적{acq_total}개.';p['next']='167빙하·절벽전투126초안/35보류재독,168미판독2필드진단보존,169/170회오리입구95·중심81분신진행.이후전체/미추출85필드/전투/UI계속·최종대조후지휘자보고.';p['next_evidence']=f'{n}발행:필드{unique}/13118={percent}%·전투842획득{acq_total}.빙하절벽직접{plan["direct_drafted"]}/172초안·저장1422중{plan["source_text_read"]}독해.전체미완료.'
 p['outstanding_checks'].append(f'{n} 빙하절벽{total}초안·폭{len(warn)}/초과{c["width_over_count"]}추정.미독해저장슬롯/실기/새인코딩미검수.미판독HYOU14제외근거없음.')
 assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
 dest.write_text(text,encoding='utf8');(w/f'events-batch-{n}-review.md').write_text(text,encoding='utf8');(w/f'events-batch-{n}-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
 for m in scope:
  manual.append('['+m.removesuffix('.DAT')+']')
  for r in rows:
   if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
 (w/f'events-batch-{n}.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
 for fn,o in[(f'events-batch-{n}-proposals.json',rows),(f'events-batch-{n}-checks.json',c),(f'glacier-cliff-reading-plan-{n}.json',plan),(f'glacier-cliff-official-references-{n}.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,o)
 assert all(sha256(Path('outputs',f).read_bytes()).hexdigest()==h for f,h in older.items())and all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
 save(f'events-batch-{n}-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':total,'unique_field_coverage':unique,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_rows_unchanged':842,'acquisition_total_after':acq_total,'source_valid_read_region':plan['source_text_read'],'current_cache_read_region':plan['current_all3_read'],'region_direct_valid_drafted':plan['direct_drafted'],'region_direct_valid_pending':plan['direct_pending'],'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
 print(n,'발행',total,dict(stat),'필드',unique,percent,'획득',acq_total,'폭',len(warn),c['width_over_count'])
