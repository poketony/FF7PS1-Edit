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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-176-publication-checks.json');assert len(p['outputs'])==176 and p['unique_field_coverage']==a and a['translated_unique_ids']==10799 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-177-highwind-root-suggestions.json'));ev=L('parallel-177-highwind-root-evidence.json');wc=L('parallel-177-highwind-root-checks.json');v=wc;scope={m:[i for i in ids if (m,i)!=('FSHIP_4.DAT',61)]for m,ids in ev['selection'].items()};refs=ev['official_rows'];D=[L(f'events-extraction-highwind-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update(ev['cache_hashes']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==108 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/highwind-reading-plan-177.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(b['korean']);r['original_window_widths']=sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]});r['current_window_widths']=sorted({z['width']for v in by.values()for z in v['patched_windows']})
 if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==b['korean']else'edit']+=1
assert len(var)==73 and len(hx)==7 and len(asks)==6 and len(refs)==12 and dict(stat)=={'keep':2,'edit':106}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_current_D1_KO_full_read':True,'root_changed_current_D2_D3_full_read':73,'root_form_independently_verified':True,'field_unique_after':10907,'acquisition_total_after':361}
intro=(w/'parallel-177-highwind-root-notes.md').read_text(encoding='utf-8-sig')
intro+=f'\n\n최종 폭 경고{len(warn)}개/최소 창 초과{c["width_over_count"]}개.원문서식검사실패0.\n'
name='177-되찾은-자신과-동료의-목소리.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 디스크1 스냅샷, JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시12행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(10907/13118*100,2);body+=['',f'필드10907/13118개({percent}%)·전투968·튜토리얼360·획득361개.이번4맵저장120=108초안+빈참조1+미독해11.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==108;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
empty={'field':'FSHIP_4.DAT','string_id':61,'classification':'empty_transition_window_no_prose_to_translate','evidence':'work/parallel-177-empty-transition-evidence.json','new_translation_coverage':0}
for d in D:
 er=next(z for z in d['FSHIP_4.DAT']if z['string_id']==61);assert not er['japanese']and not er['korean']and not er['japanese_hex']and er['original_references']
assert empty not in a['reviewed_nontext_reference_locations'];a['reviewed_nontext_reference_locations'].append(empty)
a['translated_unique_ids']=10907;a['percent']=percent;a['published_field_row_counter']+=108;a['per_output_display_row_sum']+=108;a['per_output'][name]=108;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유10907구별.'
p['outputs'].append({'name':name,'description':f'하이윈드4맵109참조독해→108초안+빈전환61비문자1.수정106유지2·ASK6획득0·공식12.본체초안+분신179교차검토6채택.현행변이73/hex7·폭{len(warn)}/초과{c["width_over_count"]}·52어휘보류.필드10907={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['highwind_root_review_177']={**c,'output':str(dest),'independent_clone_audit':'work/parallel-179-root-voice-audit-review.md','root_adopted_six':'work/parallel-177-root-adopted-audit179.json','nontext_resolution':empty};p['highwind_full_packet_accounting_177']={'physical_header_slots':581,'cached_slots':580,'draft_prose':537,'indexed_empty_transition':1,'empty_unreferenced_omitted_from_cache':1,'unread_stored':42,'total_reference_coordinates':538,'unread_not_claimed_read':True};p['next']='178미딜129재독후발행.179교차검토/63뱃멀미해설한정교정.180병원105/181상점169/182기억회복97분신진행.모든구간/미추출85/전투UI/최종대조후완료보고.';p['next_evidence']=f'177발행108:필드10907={percent}%·전투968획득361.비문자분류3곳은번역진도아님.전체미완료.';p['outstanding_checks'].append(f'177 FSHIP4/52につまってんの?막막함/정리됨어의최종보류.폭{len(warn)}/초과{c["width_over_count"]}원본·현행최소기준.실기미검수.チョコぼう/합성목장명잠정.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-177-review.md').write_text(text,encoding='utf8');(w/'events-batch-177-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-177.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'maps':ev['reading_by_map'],'stored':120,'reference_ids_read':109,'draft_prose':108,'empty_nontext':1,'unread_stored':11,'new_field_drafts':108,'full_packet_read_claimed':False,'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-177-proposals.json',rows),('events-batch-177-checks.json',c),('highwind-reading-plan-177.json',plan),('highwind-official-references-177.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-177-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':108,'unique_field_coverage':10907,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':361,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('177발행108·필드10907',percent,'폭',len(warn),c['width_over_count'],'전투968획득361·이전문서/캐시불변')
