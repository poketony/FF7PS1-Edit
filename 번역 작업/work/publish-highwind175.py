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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-174-publication-checks.json');assert len(p['outputs'])==174 and p['unique_field_coverage']==a and a['translated_unique_ids']==10498 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-175-highwind-bridge-suggestions.json'));ev=L('parallel-175-highwind-bridge-evidence.json');wc=L('parallel-175-highwind-bridge-checks.json');v=L('parallel-175-highwind-bridge-final-validation.json');scope=ev['scope'];refs=ev['official_rows'];D=[L(f'events-extraction-highwind-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update(ev['source_cache_hashes']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==108 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 if m=='FSHIP_23.DAT'and i in[58,61,62,63,67]:
  r['text']=old.replace('당신의','네').replace('당신과','너와').replace('당신이','네가').replace('당신밖에','너밖에').replace('당신을','너를')
  r['reason']+=' 본체는 あんた를 기계적으로 당신으로 대응시키지 않고 동료 시드에게 친근하게 다그치고 임무를 떠맡기는 바레트의 반말에 맞춰 너/네로 옮김. 빈센트의 거리를 둔 당신과 구분하며 원래 지목과 소유 관계는 유지.'
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/highwind-reading-plan-175.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
 if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==b['korean']else'edit']+=1
assert len(var)==78 and len(hx)==12 and len(asks)==3 and len(refs)==21 and dict(stat)=={'edit':103,'keep':5}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_current_D1_KO_full_read':True,'root_changed_current_D2_D3_full_read':78,'root_form_independently_verified':True,'field_unique_after':10606,'acquisition_total_after':361}
intro=(w/'parallel-175-highwind-bridge-notes.md').read_text(encoding='utf-8-sig')
intro+='\n\n## 본체의 마지막 대조\n\n108개 원문·현재D1·초안·이유와 현재D2/3의78변이 전문, 정식 원시21행을 직접 재독했다.58/61/62/63/67의 바레트는 동료 시드에게 임무를 맡기는 친근하고 거친 반말이므로 あんた를 너/네로 다듬었다.빈센트가 쓰는 당신과 구분했다.지목·소유관계·원문참조·제어·줄/페이지·부호는 보존하고 폭을 다시 산정했다.\n'
intro=intro.replace('폭 경고26곳 중 기존 최소 창 초과 추정은10곳',f'폭 경고{len(warn)}곳 중 기존 최소 창 초과 추정은{c["width_over_count"]}곳')
name='175-하이윈드의-수색과-시드의-리더-취임.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 디스크1 스냅샷, JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시21행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(10606/13118*100,2);body+=['',f'필드10606/13118개({percent}%)·전투968·튜토리얼360·획득361개.이번맵헤더117=108초안+8미독해+빈무참조60슬롯1개다.캐시116과구별한다.176/177미발행초안은진도에넣지않았다.필드비율은전투/UI/미추출85필드를포함한전체완료율이아니다.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==108;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
a['translated_unique_ids']=10606;a['percent']=percent;a['published_field_row_counter']+=108;a['per_output_display_row_sum']+=108;a['per_output'][name]=108;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유10606구별.'
p['outputs'].append({'name':name,'description':f'하이윈드FSHIP23 108·수정103유지5·ASK3획득0.공식21행/이식0.열차비유·바레트의귀환희망·시드의책임수락·빈센트의상처.본체바레트→시드너/네5교정.현재변이78/hex12·폭{len(warn)}/초과{c["width_over_count"]}·문구보류113.필드10606={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['highwind_bridge_review_175']={**c,'output':str(dest)};p['next']='176하이윈드193/LOVELESS공식인용재독후발행·177108초안/비문자1·178미딜129최종검토.180병원105/181상점169분신진행.모든구간/未추출85/전투UI/최종대조후완료보고.';p['next_evidence']=f'175발행108:필드10606={percent}%·전투968획득361.전체미완료.';p['outstanding_checks'].append(f'175 FSHIP23/113우리가보기/우리를보기해석보류.폭{len(warn)}/초과{c["width_over_count"]}추정·실기미검수.헤더117/캐시116/무참조빈60구별.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-175-review.md').write_text(text,encoding='utf8');(w/'events-batch-175-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-175.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'maps':ev['reading_by_map'],'header_slots':117,'selected_cached':116,'selected_source_and_current_read':108,'selected_unread':8,'empty_unreferenced_slot60':ev['empty_slot60_evidence'],'whole_packet_cache_stored':580,'new_field_drafts':108,'full_packet_read_claimed':False,'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-175-proposals.json',rows),('events-batch-175-checks.json',c),('highwind-reading-plan-175.json',plan),('highwind-official-references-175.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-175-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':108,'unique_field_coverage':10606,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':361,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('175발행108·필드10606',percent,'폭',len(warn),c['width_over_count'],'전투968획득361·이전문서/캐시불변')
