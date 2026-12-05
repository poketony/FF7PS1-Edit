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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-177-publication-checks.json');assert len(p['outputs'])==177 and p['unique_field_coverage']==a and a['translated_unique_ids']==10907 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-178-mideel-village-suggestions.json'));ev=L('parallel-178-mideel-village-evidence.json');wc=L('parallel-178-mideel-village-checks.json');v=L('parallel-178-mideel-village-final-validation.json');scope=ev['selection'];refs=ev['official_rows'];D=[L(f'parallel-178-mideel-village-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update(ev['source_cache_sha256']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==129 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 if(m,i)==('ITOWN1A.DAT',10):r['reason']=r['reason'].replace('なにしろ','なんちゅうても')+' 본체는설명에인용된표현을실제원문なんちゅうても로바로잡음.'
 if(m,i)==('ITOWN1A.DAT',24):r['reason']=r['reason'].replace('ドンピシャ','大当たり')+' 본체는적중의뜻을가리킨원문표현을大当たり로정확히기록.'
 if(m,i)==('ITOWN1A.DAT',39):
  r['text']=old.replace('너덜너덜한 열쇠','낡아 빠진 열쇠');r['reason']+=' 181의ITOWN_W/15~17사용뒤부러지는같은열쇠와낡아빠진열쇠로정렬.천/종이의찢어진모양을연상시키는너덜너덜보다금속물건의상태에자연스러운말.공식고유명사확정이아니라같은사물의문맥연결.'
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/mideel-reading-plan-178.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(b['korean']);r['original_window_widths']=sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]});r['current_window_widths']=sorted({z['width']for v in by.values()for z in v['patched_windows']})
 if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==b['korean']else'edit']+=1
assert len(var)==49 and len(hx)==8 and len(asks)==3 and len(refs)==25 and dict(stat)=={'edit':112,'keep':17}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_current_D1_KO_full_read':True,'root_changed_current_D2_D3_full_read':49,'root_form_independently_verified':True,'field_unique_after':11036,'acquisition_total_after':361}
intro=(w/'parallel-178-mideel-village-notes.md').read_text(encoding='utf-8-sig').split('|맵/ID|')[0]
intro=re.sub(r'기본 이름과 현재 글꼴로 추정한 경고는 35개, 그중 창 폭 초과는 17개다',f'원본·현행 최소 창과 기본 이름 기준 추정 경고는 {len(warn)}개, 그중 초과는 {c["width_over_count"]}개다',intro)
intro+='\n\n## 본체의 마지막 대조\n\n129개 원문·현재D1·제안·이유와현재D2/3변이49개,공식원시25행을직접재독했다.1A/39는181상점담당의사용·파손장면과낡아빠진열쇠로통일했다.1A/10해설의なにしろ를실제なんちゅうても로,24의ドンピシャ를실제大当たり로바로잡았다.제안의뜻을설명한비슷한일본어를원문자체로오인하지않도록교정했다.원문·현재인용·제어·줄/페이지·부호는보존했고공식원시행일치수치가사람의문맥대조를대신하지않는다.\n'
name='178-미딜의-발견과-기억에서-돌아온-사람들.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 디스크1 스냅샷, JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시25행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(11036/13118*100,2);body+=['',f'필드11036/13118개({percent}%)·전투968·튜토리얼360·획득361개.이번4맵저장129중129초안,이4맵의미독해0.미딜의다른맵은180/181담당이다.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==129;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
a['translated_unique_ids']=11036;a['percent']=percent;a['published_field_row_counter']+=129;a['per_output_display_row_sum']+=129;a['per_output'][name]=129;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유11036구별.'
p['outputs'].append({'name':name,'description':f'미딜ITHILL/ITOWN12/1A/1B129·수정112유지17·ASK3·고정획득0.공식25행·같은사건전문이식0.티파자기정정/바레트의심→사과/주민생활·181상인인사·낡아빠진열쇠연결.해설JP2교정.현행변이49/hex8·폭{len(warn)}/초과{c["width_over_count"]}·지명/미매트/봉인/스트롱거잠정.필드11036={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['mideel_village_review_178']={**c,'output':str(dest),'cross_worker_voice_connection':ev['cross_worker_voice_connection']};p['next']='179교차검토/63뱃멀미해설한정교정.180병원105/181상점169/182후기화이트·유년회고97분신진행.모든구간/미추출85/전투UI/최종대조후완료보고.';p['next_evidence']=f'178발행129:필드11036={percent}%·전투968획득361.전체미완료.';p['outstanding_checks'].append(f'178미딜/미매트의야채/봉인ふういん/라이프스트롱거직접공식KR미확보잠정.상인外国人풍말버릇네잠정.폭{len(warn)}/초과{c["width_over_count"]}원본·현행최소기준·실기미검수.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-178-review.md').write_text(text,encoding='utf8');(w/'events-batch-178-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-178.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'maps':ev['read_manifest_by_map'],'stored':129,'reference_ids_read':129,'draft_prose':129,'unread_stored':0,'new_field_drafts':129,'other_mideel_maps_not_counted_read':True,'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-178-proposals.json',rows),('events-batch-178-checks.json',c),('mideel-reading-plan-178.json',plan),('mideel-official-references-178.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-178-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':129,'unique_field_coverage':11036,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':361,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('178발행129·필드11036',percent,'폭',len(warn),c['width_over_count'],'전투968획득361·이전문서/캐시불변')
