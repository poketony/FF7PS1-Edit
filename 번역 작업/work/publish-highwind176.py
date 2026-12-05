from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,re,copy,sys
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def md(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-175-publication-checks.json');assert len(p['outputs'])==175 and p['unique_field_coverage']==a and a['translated_unique_ids']==10606 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-176-highwind-late-suggestions.json'));ev=L('parallel-176-highwind-late-evidence.json');wc=L('parallel-176-highwind-late-checks.json');v=L('parallel-176-highwind-late-final-validation.json');scope={'FSHIP_25.DAT':ev['read_ids']};refs=L('parallel-176-highwind-late-official-references.json');D=[L(f'events-extraction-highwind-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update(ev['readonly_cache_sha256']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==193 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 if i==4:
  r['text']=old.replace('가, 가는 겁니까요?','가, 갈까요?').replace('가는 겁니다요','갈 거예요').replace('안 갈 거예요','안 갈 거예요')
  r['text']=r['text'].replace('안 갈 거예요','안 갈 거예요')
  r['reason']='서투른 行くです/行かないです는 한국어에 겹어미 비문을 억지로 만들기보다 말더듬과 친근한 거예요체로 옮김.5의 정상 격식체 갑니다/안 갑니다와 구별.견습에서 자신감 넘치는 반말로 변하는 뒤 단계까지 연결하며 LV8·ASK보기순서·원문부호를 보존.'
 if i==108:r['text']=old.replace('놀란 얼굴은','놀란 표정은');r['reason']+=' 본체는174/10의같은驚いた顔어구와놀란표정으로정렬.帰ってきて의차이는돌아오다로유지.'
 if i==208:r['text']=old.replace('그렇게 할 거야','그렇게 하겠어');r['reason']+=' 본체는하선의반복다짐을유지하되거야종결의기계적반복을하겠어로다듬음.'
 if i==117:r['reason']=r['reason'].replace('배멀미','뱃멀미')
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp.replace('壱番','1번')if i==60 else jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/highwind-reading-plan-176.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
 if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==b['korean']else'edit']+=1
assert len(var)==88 and len(hx)==22 and len(asks)==12 and len(refs)==52 and dict(stat)=={'edit':166,'keep':27}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_current_D1_KO_full_read':True,'root_changed_current_D2_D3_full_read':88,'root_form_independently_verified':True,'field_unique_after':10799,'acquisition_total_after':361}
intro=(w/'parallel-176-root-final-intro.md').read_text(encoding='utf-8-sig').replace('폭 경고85개, 기존 최소 창 초과48개',f'폭 경고{len(warn)}개, 기존 최소 창 초과{c["width_over_count"]}개')
name='176-별과-개인의-싸움-그리고-LOVELESS.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 디스크1 스냅샷, JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시52행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(10799/13118*100,2);body+=['',f'필드10799/13118개({percent}%)·전투968·튜토리얼360·획득361개.이번맵저장211중193초안/18미독해다.177/178미발행초안은진도에넣지않았다.필드비율은전투/UI/미추출85필드를포함한전체완료율이아니다.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==193;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
a['translated_unique_ids']=10799;a['percent']=percent;a['published_field_row_counter']+=193;a['per_output_display_row_sum']+=193;a['per_output'][name]=193;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유10799구별.'
p['outputs'].append({'name':name,'description':f'FSHIP25 193·수정166유지27·ASK12/11좌표·획득0.공식52행·LOVELESS4인용직접대응/실제문자차기록·174전문동일5.현행변이88/hex22·폭{len(warn)}/초과{c["width_over_count"]}·206표시보류/고지.본체4조정.필드10799={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['highwind_late_review_176']={**c,'output':str(dest),'LOVELESS_manual_correspondences':ev['LOVELESS_manual_correspondences'],'width_user_notice':ev['width_user_notice']};p['next']='177본체108/비문자1·178미딜129최종검토후발행.180병원105/181상점169분신진행.모든구간/미추출85/전투UI/최종대조후완료보고.';p['next_evidence']=f'176발행193:필드10799={percent}%·전투968획득361.전체미완료.';p['outstanding_checks'].append(f'176 LOVELESS206공식224px/창210px유지.사용자고지/변경승인없음.폭{len(warn)}/초과{c["width_over_count"]}추정·실기미검수.홀리/루크레치아/대공동직접공식출전미확보잠정.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-176-review.md').write_text(text,encoding='utf8');(w/'events-batch-176-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-176.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'field':'FSHIP_25.DAT','stored':211,'read_ids':ev['read_ids'],'source_and_current_read':193,'unread_ids':ev['excluded_unread_slots'],'new_field_drafts':193,'full_packet_read_claimed':False,'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-176-proposals.json',rows),('events-batch-176-checks.json',c),('highwind-reading-plan-176.json',plan),('highwind-official-references-176.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-176-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':193,'unique_field_coverage':10799,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':361,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('176발행193·필드10799',percent,'폭',len(warn),c['width_over_count'],'전투968획득361·이전문서/캐시불변')
