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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-160-publication-checks.json');assert len(p['outputs'])==160 and p['unique_field_coverage']==a and a['translated_unique_ids']==9604 and a['battle_reviewed_rows']==842
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
D=[L(f'events-extraction-forgotten-altar-disc{d}.json')for d in(1,2,3)];scope=L('forgotten-altar-scope-161.json')['maps'];rows=copy.deepcopy(L('parallel-161-aerith-altar-suggestions.json'));ev=L('parallel-161-aerith-altar-evidence.json');worker=L('parallel-161-aerith-altar-checks.json');refs=ev['official_rows']
keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==37 and keys=={(m,i)for m,ids in scope.items()for i in ids}and len(refs)==13
prior=set()
for f in w.glob('events-batch-*-proposals.json'):
 x=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(x,list):prior|={(r.get('field'),r.get('string_id'))for r in x if isinstance(r,dict)}
assert not keys&prior
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
stat=Counter();var=[];hexvar=[];warnings=[];rootchanges=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(t for t in D[d][m]if t['string_id']==i)for d in range(3)};base=by['1'];jp=base['japanese'];old=r['text']
 assert all(r[k]==base[k]for k in['japanese','japanese_hex','original_references'])and base['original_references']
 if(m,i)==('ANCNT3.DAT',105):assert'내가 대체 뭐라는 건데!'in old;r['text']=old.replace('내가 대체 뭐라는 건데!','날 대체 뭐로 보는 거야!');r['reason']+=' 본체가 자기 말의 내용이 뭔지 묻는 중의를 피하고, 감정도 없다고 하는 상대에게 나를 무엇으로 보느냐고 반박하는 자연스러운 구어로 다듬음.'
 if old!=r['text']:rootchanges.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text']
 for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1
 assert not any(v['unmapped_korean_glyphs']for v in by.values())
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'codes/punctuation/English/numbers')
 assert jp.count('〜')==ko.count('〜')
 for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert not r['ask']
 r.update(current=base['korean'],current_basis_disc=1,current_by_disc={d:v['korean']for d,v in by.items()},current_hex_by_disc={d:v['patched_hex']for d,v in by.items()},current_windows_by_disc={d:v['patched_windows']for d,v in by.items()},current_references_by_disc={d:v['patched_references']for d,v in by.items()},root_reviewed=True,apply=False,reading_evidence='work/forgotten-altar-reading-plan-161.json')
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hexvar.append([m,i])
 r['checks']=[s for s in r['checks']if not any(z in s for z in['px','폭 추정','기본 이름 추정'])]
 wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(base['korean'])
 if px>win or(ko!=base['korean']and px>win-16):warnings.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 감정의 반복과 조사를 줄이지 않고 폭 확인.')
 stat['keep'if ko==base['korean']else'edit']+=1
assert len(var)==6 and not hexvar
q={(r['field'],r['string_id']):r for r in rows};assert q['ANCNT3.DAT',101]['text'].split('……')[1].rstrip('」')==q['ANCNT3.DAT',102]['text'].split('아픔은 ')[1].rstrip('」')=='어떻게 해야 하지?'
assert q['ANCNT3.DAT',100]['text'].count('않아')==4 and q['ANCNT2.DAT',89]['text'].count('ー')==2 and q['ANCNT4.DAT',108]['text'].startswith('제노바\n')and'크크크'in q['ANCNT3.DAT',106]['text']
plan={'maps':{},'source_valid_total':1140,'current_cache_total':1140,'source_text_read':37,'current_all3_read':37,'source_unread':1103,'current_unread':1103,'direct_reference_total':37,'direct_drafted':37,'direct_pending':0,'whole_region_read_claimed':False,'runtime_checked':False,'no_build_or_execution':True}
for m,rs in D[0].items():
 valid=[r['string_id']for r in rs if r['original_slot_exists']];assert all(r['original_slot_exists']for r in rs);plan['maps'][m]={'valid_source_ids':valid,'source_read_ids':scope[m],'current_all3_read_ids':scope[m],'source_unread_valid_ids':sorted(set(valid)-set(scope[m])),'current_unread_cache_ids':sorted({r['string_id']for r in rs}-set(scope[m])),'published_new_ids161':scope[m]}
assert sum(len(t['valid_source_ids'])for t in plan['maps'].values())==1140
c={'direct_rows':37,'stats':dict(stat),'root_edited_worker_rows':rootchanges,'current_text_variants':var,'current_same_decoded_hex_variants':hexvar,'original_all3_JP_hex_refs_equal':True,'source_controls_newlines_spaces_punctuation_English_numbers_waves':True,'intentional_negation_and_question_repetitions_preserved':True,'Jenova_source_header_preserved':True,'two_source_long_marks_Yuffie89_preserved':True,'Sephiroth_same_laugh_lexeme_106_preserved':True,'width_warnings':warnings,'official_reference_rows':13,'same_event_official_full_transplants':0,'source_read':37,'current_all3_read':37,'source_and_current_unread':1103,'runtime_checked':False,'proposed_encoding_checked':False,'apply':False,'no_build_or_execution':True}
def md(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
name='161-물의-제단과-클라우드의-상실.md';dest=Path('outputs')/name;assert not dest.exists();intro=(w/'parallel-161-aerith-altar-notes.md').read_text(encoding='utf-8-sig').rstrip();intro+='\n\n## 본체의 마지막 대조\n\n105는 내가 무슨 말을 했느냐는 중의가 남지 않게 '+md(rootchanges[0]['worker_text'])+'에서 '+md(rootchanges[0]['root_text'])+'로 다듬었다.100의 상실을 쌓는 부정과101·102의 같은 질문은 의도적인 반복이므로 그대로다.\n'
body=[intro,'','## 번역 대조','','현재 열은 디스크1 스냅샷이며 JSON에는 세 디스크 문구·hex·창·참조가 있다. ␠는 원문 줄 첫 공백이고↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시 대조13행','','같은 지명·시그니처와 다른 사건/추가 호명을 구별했다. 부호만의 차이를 다른 어휘로 쓸 이유로 삼지 않았으며 원작의 제노바 헤더를 현대 세피로스로 바꾸지 않았다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시와 범위','',f'ASK·획득은0개. 폭 경고{len(warnings)}개 중 기존 최소 창 초과 추정{sum(z[2]>z[3]for z in warnings)}개이며 문장의 조사·반복을 줄이지 않았다. 새 인코딩·실기 표시는 미검수다.','','| 위치 | 제안px | 최소 기존 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warnings:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
body+=['','물의 제단5맵 직접 참조37개는 초안을 작성했다. 저장1140개 중 실제 원문·현재 세 디스크 전문 대조는37개이며 나머지1103개는 미독해ID로 남긴다. 추출 전체를 읽거나 번역한 것으로 세지 않는다.','필드 고유ID9641/13118개(73.49%)·전투842개·튜토리얼360개·획득문구337개다. 필드 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합이며 전투/UI/미추출85필드까지 포함한 전체 완료율은 아니다. 아이시클 로지202개와 이후 모든 구간·최종 대조가 남아 있고 디스크1 전체도 아직 미완료다. 전체가 끝난 뒤 지정한 지휘자 채팅에 완료 보고한다. ROM 빌드·게임 실행은 하지 않았다.']
text='\n'.join(body)+'\n';assert text.count('| **')==37 and p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
a['translated_unique_ids']=9641;a['percent']=round(9641/13118*100,2);assert a['percent']==73.49;a['published_field_row_counter']+=37;a['per_output_display_row_sum']+=37;a['per_output'][name]=37;a['legacy_row_counter_note']='출력별 표시행합계9657.기존누적9652는35번재수록5행제외.고유ID9641와구별.'
p['outputs'].append({'name':name,'description':f'제단37개.수정{stat["edit"]}/유지{stat["keep"]},공식13행/대사전문이식0.손끝·입안·눈열감과상실부정/어떻게해야하지의도반복유지.105날대체뭐로보는거야로본체다듬음.제노바헤더·두장음·세피웃음/북행인용연결.현재변이6/hex단독0.폭{len(warnings)}중{sum(z[2]>z[3]for z in warnings)}초과.필드9641=73.49%·전투842획득337유지.'});p['unique_field_coverage']=copy.deepcopy(a);p['aerith_altar_review_161']={**c,'field_unique_after':9641,'acquisition_total_after':337,'full_history_clone':True,'root_JP_KO_full_read':True,'output':str(dest)}
p['next']='아이시클마을83(162)·가스트/이파르나기록과여관119(163)분신초안재독후발행.대빙하/가이아절벽/대공동/후기전체·미추출85필드·전투/UI계속.이파르나해설3회와칼름표기회고164도별도검토.전체최종대조후지휘자완료보고.';p['next_evidence']='161발행:출력161·필드9641/13118=73.49%·전투842튜토360획득337.제단37직접초안/保存1140중37독해.아이시클202개2분신진행.전체미완료/보고미전송.'.replace('保存','저장')
p['outstanding_checks'].append('161제단37초안.물의제단지명직접공식K미확인잠정.현재변이6/폭4중ANCNT2/92만창초과추정·조사축약없음.실기/새인코딩미검수.소스제노바와Seph의의지관계/Cloud감정없다주장은객관설정으로확정하지않음.')
dest.write_text(text,encoding='utf8');(w/'events-batch-161-review.md').write_text(text,encoding='utf8');(w/'events-batch-161-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m,ids in scope.items():
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-161.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
for n,o in[('events-batch-161-proposals.json',rows),('events-batch-161-checks.json',c),('forgotten-altar-reading-plan-161.json',plan),('altar-official-references-161.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==9657
save('events-batch-161-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':37,'unique_field_coverage':9641,'percent':73.49,'field_legacy_counter':9652,'per_output_display_row_sum':9657,'battle_rows_unchanged':842,'acquisition_total_after':337,'source_valid_read_region':37,'current_cache_read_region':37,'region_direct_valid_drafted':37,'region_direct_valid_pending':0,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
print('161발행:37초안',dict(stat),'필드9641=73.49%·전투842획득337유지·이전160문서/캐시불변')
