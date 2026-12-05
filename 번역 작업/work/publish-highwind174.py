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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-173-publication-checks.json');assert len(p['outputs'])==173 and p['unique_field_coverage']==a and a['translated_unique_ids']==10370 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-174-highwind-main-suggestions.json'));ev=L('parallel-174-highwind-main-evidence.json');wc=L('parallel-174-highwind-main-checks.json');v=L('parallel-174-highwind-main-final-validation.json');scope=ev['selection'];refs=ev['official_rows'];D=[L(f'events-extraction-highwind-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update(ev['cache_hashes']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==128 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 if(m,i)==('FSHIP_2.DAT',4):r['text']=old.replace('왜 말,','왜 말을,');r['reason']+=' 본체는 말 걸어 주다의 목적격을 말을로 살려 쉼이 있는 문장에서도 조사를 불필요하게 줄이지 않음.'
 if(m,i)==('FSHIP_2.DAT',10):r['text']=old.replace('그 놀란 얼굴은','그 놀란 표정은');r['reason']+=' 본체는 얼굴 상태를 가리키는 말을 자연스러운 표정으로 다듬고11의 얼굴/표정 연결도 함께 살림.'
 if(m,i)==('FSHIP_2.DAT',17):r['text']=old.replace('{YUFFIE}가,','{YUFFIE}는,');r['reason']+=' 본체는 다 모였다는16을 바로잡는 대조 화제는으로 말의 관계를 분명히 함.'
 if(m,i)==('FSHIP_24.DAT',0):r['text']='함교';r['reason']='비공정의 조종·지휘 공간 ブリッジ를 일반 선박 용어 함교로 번역.같은 공간을 부르는177의조작안내/승무원말과정렬.특정장소의직접정식한국어확인이라는주장은아님.'
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp.replace('壱番','1번')if(m,i)==('FSHIP_24.DAT',31)else jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/highwind-reading-plan-174.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
 if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==b['korean']else'edit']+=1
assert len(var)==97 and not hx and len(asks)==2 and len(refs)==31 and dict(stat)=={'edit':118,'keep':10}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_current_D1_KO_full_read':True,'root_changed_current_D2_D3_full_read':97,'root_form_independently_verified':True,'field_unique_after':10498,'acquisition_total_after':361}
intro=(w/'parallel-174-highwind-main-notes.md').read_text(encoding='utf-8-sig').replace('브리지·대공동의 같은 장소에 대한 직접 정식 한국어 출전은 확인하지 못해 잠정이다.','함교는 일반 선박 용어로 번역해 같은177 안내의 함교와 맞췄다.대공동의 같은 장소에 대한 직접 정식 한국어 출전은 미확인 잠정이다.');intro=re.sub(r'폭 경고40개, 초과 추정16개',f'폭 경고{len(warn)}개, 초과 추정{c["width_over_count"]}개',intro)
intro+='\n\n## 본체의 마지막 대조\n\n128개 원문·현재D1·초안·이유와 현재D2/3의97변이 전문을 재독했다.2/4는 말을의 목적격을 복원하고,2/10은 놀란 표정으로 자연스럽게 다듬어11의 표정과 연결했다.2/17은 다 모였다는 말을 바로잡는 는으로 화제를 표시했다.24/0은 같은 공간의177안내와 함교로 정렬했다.원문·현재 인용·제어·줄/페이지·부호는 유지했다.\n'
name='174-하이윈드의-귀환과-리브의-목소리.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 디스크1 스냅샷, JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시31행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(10498/13118*100,2);body+=['',f'필드10498/13118개({percent}%)·전투968·튜토리얼360·획득361개.이번5맵저장133중128초안,5미독해를남긴다.다른6맵은175/176/177담당이며미발행초안은진도에넣지않았다.필드비율은전투/UI/미추출85필드까지포함한전체완료율이아니다.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==128;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
a['translated_unique_ids']=10498;a['percent']=percent;a['published_field_row_counter']+=128;a['per_output_display_row_sum']+=128;a['per_output'][name]=128;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유10498구별.';p['outputs'].append({'name':name,'description':f'하이윈드5맵128·수정118유지10·ASK2획득0.공식31행/전문이식0.마음/미소/정체의관계·캐트시와리브의말투전환유지.본체4교정/함교정렬.현재변이97/hex0·폭{len(warn)}/초과{c["width_over_count"]}·문구보류2.필드10498={percent}%.'});p['unique_field_coverage']=copy.deepcopy(a);p['highwind_main_review_174']={**c,'output':str(dest)};p['next']='175하이윈드108재독후발행·176193대사및LOVELESS공식인용·177본체108초안/비문자1분신179재독·178미딜129분신진행.이후모든구간/미추출85/전투UI/최종대조후완료보고.';p['next_evidence']=f'174발행:필드10498={percent}%·전투968획득361.하이윈드5맵128통합·후속409문장+빈참조1진행(원본538참조중).전체미완료.';p['outstanding_checks'].append(f'174 FSHIP2/51結문맥독해·24/22말고침최종보류2.폭{len(warn)}/초과{c["width_over_count"]}추정·새인코딩/실기미검수.함교일반번역/대공동잠정.');p['official_width_notice_176']={'field':'FSHIP_25.DAT','string_id':206,'official_LOVELESS_wording_kept':True,'estimated_px':224,'current_window_px':210,'user_notified_in_commentary':True,'approval_for_wording_layout_change_received':False,'wording_LF_window_changed':False,'runtime_checked':False}
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-174-review.md').write_text(text,encoding='utf8');(w/'events-batch-174-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-174.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'maps':ev['reading_manifest_by_field'],'selected_stored':133,'selected_source_and_current_read':128,'selected_unread':5,'whole_packet_cache_stored':580,'other_fields_not_in_this_report':447,'new_field_drafts':128,'full_packet_read_claimed':False,'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-174-proposals.json',rows),('events-batch-174-checks.json',c),('highwind-reading-plan-174.json',plan),('highwind-official-references-174.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-174-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':128,'unique_field_coverage':10498,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':361,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('174발행128·필드10498',percent,'폭',len(warn),c['width_over_count'],'전투968획득361·이전문서/캐시불변')
