from pathlib import Path
from hashlib import sha256
import json,re,sys,copy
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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-168-publication-checks.json');assert len(p['outputs'])==168 and p['unique_field_coverage']==a and a['translated_unique_ids']==10015 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
ev=L('parallel-169-whirlwind-entrance-evidence.json');wc=L('parallel-169-whirlwind-entrance-checks.json');rows=copy.deepcopy(L('parallel-169-whirlwind-entrance-suggestions.json'));D=[L(f'parallel-169-whirlwind-entrance-disc{d}.json')for d in(1,2,3)];scope=ev['selection'];refs=L('parallel-169-whirlwind-entrance-official-references.json');keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==95 and keys=={(m,i)for m,ids in scope.items()for i in ids}
caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update(ev['cache_hashes']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());remaining=L('whole-field-remaining-inventory-161.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
def md(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
stat=Counter();var=[];hx=[];warn=[];asks=[];acqs=[];changes=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 if(m,i)in[('TRNAD_2.DAT',4),('TRNAD_4.DAT',27)]:
  assert'』의 마테리아'in old;r['text']=old.replace('』의 마테리아','』 마테리아');r['reason']+=' 본체:명칭을 붙이는 の는 소유격 의로 일대일 치환하지 않고 기발행 전체화/알렉산더와 같은 한국어 명명 구문으로 정렬. 조사를 무조건 줄인 것이 아니라 명칭과 물품의 관계를 바로 옮김.'
 if(m,i)==('TRNAD_1.DAT',13):r['reason']='도움을 청하는 두 요청을 유지하고 우리를로 부탁의 호흡을 남김. 같은 명령 반복은 원문 부탁의 중첩이며 우릴 같은 자연스러운 축약형 자체를 오류로 단정하지 않음.'
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)
 digits_jp=jp.replace('1人','혼자')if(m,i)==('TRNAD_1.DAT',25)else jp;assert re.findall(r'\d+',digits_jp)==re.findall(r'\d+',ko);assert jp.count('〜')==ko.count('〜')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n')))
 assert r['ask']==b['ask']
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;start,end=raw[4:6];page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>=end+1;asks.append({'field':m,'string_id':i,**ask})
 if re.search(r'手に[い入]れた',jp):assert'손에 넣었다'in ko;acqs.append([m,i])
 r.update(current=b['korean'],current_by_disc={d:v['korean']for d,v in by.items()},current_hex_by_disc={d:v['patched_hex']for d,v in by.items()},root_reviewed=True,reading_evidence='work/whirlwind-entrance-reading-plan-169.json')
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 r['checks']=[t for t in r['checks']if not any(z in t for z in['px','폭 추정','기본 이름 추정'])]
 wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
 if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사·정식 이름·원작 호흡을 폭 때문에 줄이지 않고 표시 확인.')
 stat['keep'if ko==b['korean']else'edit']+=1
assert len(asks)==2 and len(acqs)==5 and len(var)==1 and len(hx)==2
plan=copy.deepcopy(ev['reading_plan']);plan.update(source_text_read=95,current_all3_read=95,stored_total=107,stored_unread=12,direct_drafted=95,direct_pending=0,whole_region_read_claimed=False,runtime_checked=False,no_build_or_execution=True)
held=[[r['field'],r['string_id']]for r in rows if r.get('speaker_review_held')or r.get('final_wording_held')];assert len(held)==7
c={'direct_rows':95,'stats':dict(stat),'ask_calls':asks,'acquisitions':acqs,'root_changes':changes,'source_all3_JP_hex_refs_equal':True,'root_full_JP_current_KO_read':True,'current_text_variants':var,'current_same_decoded_hex_variants':hx,'official_reference_rows':len(refs),'official_full_line_adoption':0,'linguistic_exceptions':wc['exceptions'],'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'speaker_review_held':held,'source_read':95,'current_all3_read':95,'stored_unread':12,'new_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
intro=(w/'parallel-169-whirlwind-entrance-notes.md').read_text(encoding='utf-8-sig').replace('수정52/유지43','수정51/유지44').replace('폭 경고12개 중','폭 경고10개 중').replace('정식 **바하무트ㆍ개** 획득문도 창 여유가 작아 경고했지만 공식 이름이나 문장을 줄이지 않았다.','정식 **바하무트ㆍ개** 이름은 그대로 쓰고 한국어 획득 구문을 정렬했다.')
intro+='\n\n## 본체 재독\n\n95개 원문·현재문·제안과 근거를 재독했다. 두 획득문의 のマテリア를 소유격으로 붙이지 않고 『바하무트ㆍ개』 마테리아/『MP 터보』 마테리아로 맞췄다. 이는 폭 맞춤 축약이 아니라 같은 명명 구문의 한국어 정렬이다. 정식 이름의 ㆍ는 그대로다. 원문의 1人은 레드의 두려움을 말하는 혼자로 옮긴 언어 예외를 유지했다. 원본 화자 불확실성7곳은 헤더를 추가하지 않고 남겼다.\n'
name='169-회오리-미궁과-흑-마테리아의-위임.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 디스크1 스냅샷, JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시 근거','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
unique=10110;percent=round(unique/13118*100,2);body+=['',f'新規95개를 더해 필드{unique}/13118개({percent}%)·전투968·튜토리얼360·획득361개. 필드 비율은 미추출85필드/전투/UI까지 포함한 전체 완료율이 아니다. 회오리중심/주논/이후전체와최종대조 진행 중이며 완료보고미전송.ROM빌드·게임실행없음.'.replace('新規','신규')];text='\n'.join(body)+'\n';assert text.count('| **')==95
older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};a['translated_unique_ids']=unique;a['percent']=percent;a['published_field_row_counter']+=95;a['per_output_display_row_sum']+=95;a['per_output'][name]=95;a['legacy_row_counter_note']=f'표시행합계{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유{unique}구별.'
p['outputs'].append({'name':name,'description':f'회오리입구95·수정{stat["edit"]}/유지{stat["keep"]},ASK2획득5.바하무트ㆍ개정식/1人혼자예외.명명の는의직역회피.공식11행전문이식0.화자보류7·폭{len(warn)}/초과{c["width_over_count"]}.필드{unique}={percent}%.'});p['unique_field_coverage']=copy.deepcopy(a);p['whirlwind_entrance_review_169']={**c,'field_unique_after':unique,'acquisition_total_after':361,'full_history_clone':True,'output':str(dest)};p['acquisition_wording']+=' 169번획득5개손에넣었다검토→누적361개.';p['next']='170회오리중심81·171주논구금처형114·172주논탈출65분신진행.하이데커해설2회한정회고후속예정.이후모든구간·미추출85·전투/UI·최종대조계속.전체완료후지휘자보고.';p['next_evidence']=f'169발행·필드{unique}={percent}%/전투968/획득361.회오리입구95초안·저장107중95독해/12미독해.170/171/172독점진행·전체미완료.'
p['outstanding_checks'].append('169무명화자7보류·폭10/초과3추정.공식바하무트ㆍ개 이름유지,1人혼자언어예외.카이저너클/포이즌링/MP터보/회오리미궁직접공식미확인.실기/새인코딩미검수.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
dest.write_text(text,encoding='utf8');(w/'events-batch-169-review.md').write_text(text,encoding='utf8');(w/'events-batch-169-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-169.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
for n,o in[('events-batch-169-proposals.json',rows),('events-batch-169-checks.json',c),('whirlwind-entrance-reading-plan-169.json',plan),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
save('events-batch-169-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':95,'unique_field_coverage':unique,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':361,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
print('169発行'.replace('発行','발행'),dict(stat),'필드',unique,percent,'획득361·폭',len(warn),c['width_over_count'],'화자보류7·이전문서/캐시불변')
