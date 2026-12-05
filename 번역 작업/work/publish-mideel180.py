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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-179-publication-checks.json');assert len(p['outputs'])==179 and p['unique_field_coverage']==a and a['translated_unique_ids']==11036 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-180-mideel-hospital-suggestions.json'));ev=L('parallel-180-mideel-hospital-evidence.json');wc=L('parallel-180-mideel-hospital-checks.json');v=L('parallel-180-mideel-hospital-final-validation.json');scope=ev['scope'];refs=L('parallel-180-mideel-hospital-official-references.json');D=[L(f'parallel-180-mideel-hospital-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update(ev['readonly_cache_sha256']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==105 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 prior178=L('events-batch-178-proposals.json')
 if(m,i)in[('ITHOS.DAT',68),('ITMIN1.DAT',5)]:
  j=16 if m=='ITHOS.DAT'else 36
  same=next(z for z in prior178 if(z['field'],z['string_id'])==('ITOWN1B.DAT',j));assert jp==same['japanese'];r['text']=same['text'];r['reason']+=f' 본체는기발행178 ITOWN1B/{j}와일본어전문일치/같은인물의반복인사를직접확인해한국어어휘·조사·종결까지일치시킴.'
 if(m,i)==('ITHOS.DAT',67):r['text']=old.replace('잠깐 여기서','좀 여기서');r['reason']+=' 본체는178 ITOWN1B/15의같은간호사휴식권유와좀쉬었다가세요를연결하고원문も/ここで차이는여러분도/여기서로남김.'
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/mideel-reading-plan-180.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(b['korean']);r['original_window_widths']=sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]});r['current_window_widths']=sorted({z['width']for v in by.values()for z in v['patched_windows']})
 if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==b['korean']else'edit']+=1
assert len(var)==17 and len(hx)==7 and len(asks)==1 and len(refs)==85 and dict(stat)=={'keep':23,'edit':82}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_current_D1_KO_full_read':True,'root_changed_current_D2_D3_full_read':17,'root_form_independently_verified':True,'field_unique_after':11141,'acquisition_total_after':362}
intro=(w/'parallel-180-root-final-intro.md').read_text(encoding='utf-8-sig');intro+=f'\n\n최종 폭 경고{len(warn)}개/원본·현행최소폭초과{c["width_over_count"]}개.105문장 서식 대조 실패0.\n'
name='180-미딜-치료소의-돌봄과-민가의-일상.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 디스크1 스냅샷, JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시85행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(11141/13118*100,2);body+=['',f'필드11141/13118개({percent}%)·전투968·튜토리얼360·획득362개.이번3맵저장106중105초안/ITHOS65미독해1.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==105;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
a['translated_unique_ids']=11141;a['percent']=percent;a['published_field_row_counter']+=105;a['per_output_display_row_sum']+=105;a['per_output'][name]=105;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유11141구별.'
p['outputs'].append({'name':name,'description':f'미딜병원/민가105·수정82유지23·ASK1·획득1.공식85행·동일병원전문이식0.티파자발잔류/소진·추억/정체의심·엘릭서유머.본체178동일JP두인사정렬/휴식변형어휘연결.현행변이17/hex7·폭{len(warn)}/초과{c["width_over_count"]}·65미독해.필드11141={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['mideel_hospital_review_180']={**c,'output':str(dest),'same_JP_cross178_checked':[['ITHOS.DAT',68,'ITOWN1B.DAT',16],['ITMIN1.DAT',5,'ITOWN1B.DAT',36]]};p['acquisition_wording']+=' 180번ITMIN2/2엘릭서획득1개손에넣었다!→누적362개.';p['next']='181상점169/182화이트후기·유년회고97분신진행.본체183해저마황로90초안은분신184교차검토후통합.이후잠수함/기억회복/종반미드가르/대공동등계속.';p['next_evidence']=f'180발행105:필드11141={percent}%·전투968획득362.전체미완료.';p['outstanding_checks'].append(f'180미딜치료소전체명/제노기어스직접공식KR未확보잠정.ITHOS65이번미독해.폭{len(warn)}/초과{c["width_over_count"]}원본·현행최소기준·실기미검수.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-180-review.md').write_text(text,encoding='utf8');(w/'events-batch-180-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-180.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'maps':ev['scope'],'stored':106,'reference_ids_read':105,'draft_prose':105,'unread_stored':ev['excluded_unread_slots'],'new_field_drafts':105,'neighbor_context_read_not_counted_as_new':ev['neighbor_context_only'],'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-180-proposals.json',rows),('events-batch-180-checks.json',c),('mideel-reading-plan-180.json',plan),('mideel-official-references-180.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-180-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':105,'unique_field_coverage':11141,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':362,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('180발행105·필드11141',percent,'폭',len(warn),c['width_over_count'],'전투968획득362·이전문서/캐시불변')
