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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-187-publication-checks.json')
assert len(p['outputs'])==187 and p['unique_field_coverage']==a and a['translated_unique_ids']==12019
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
assert (w/'parallel-189-root188-audit-review.md').exists(),'independent clone review required before publication'
rows=copy.deepcopy(L('parallel-188-prebattle-suggestions.json'));ev=L('parallel-188-root-reading-evidence.json');wc=L('parallel-188-prebattle-checks.json');scope=ev['selection'];refs=L('parallel-188-prebattle-official-references.json');D=[L(f'parallel-188-prebattle-disc{d}.json')for d in(1,2,3)]
caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update({Path(k).name:h for k,h in ev['source_cache_sha256'].items()});assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==74 and keys=={(m,i)for m,ids in scope.items()for i in ids}
remaining=L('whole-field-remaining-inventory-184.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];ko=r['text'];basis=2 if m.startswith('HILL')else 1
 assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references']
 assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references'])
 assert not any(v['unmapped_korean_glyphs']for v in by.values())
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_basis_disc']==basis and r['current']==by[str(basis)]['korean'];assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}
 assert not r['ask'];r['root_reviewed']=True;r['reading_evidence']='work/prebattle-reading-plan-188.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(r['current'])
 r['original_window_widths']=sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]});r['current_window_widths']=sorted({z['width']for v in by.values()for z in v['patched_windows']})
 if px>win or(ko!=r['current']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 조사를 줄이거나 원래 줄/창을 바꾸지 않고 표시 확인.')
 r['display_review_held']=any(z[:2]==[m,i]for z in warn);stat['keep'if ko==r['current']else'edit']+=1
assert len(var)==42 and len(hx)==2 and len(refs)==17 and sum(stat.values())==74
unique=12093;percent=round(unique/13118*100,2);acq=prev['acquisition_total_after'];battle=a['battle_reviewed_rows']
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_JP_current_basis_KO_full_read':True,'independent_clone_audit':'work/parallel-189-root188-audit-review.md','root_form_independently_verified':True,'field_unique_after':unique,'acquisition_total_after':acq}
intro=(w/'parallel-188-prebattle-notes.md').read_text(encoding='utf-8-sig').replace('이 문서는 준비 중 초안이며 발행 전에는 진도에 합산하지 않는다.','이 문서는 본체와 분신의 대조를 마친 번역 초안이다.')
intro+=f'\n\n최종 수정{stat["edit"]}·유지{stat["keep"]},폭 경고{len(warn)}개/최소폭초과{c["width_over_count"]}개.독립분신189의74줄문체검토를거쳤다.\n'
name='188-결전-전-두-사람과-크레이터의-상처.md';dest=Path('outputs')/name;assert not dest.exists()
body=[intro,'','## 번역 대조','','현재 기준은HILL/HILL2=D2,CRATER=D1이며세장JSON을보존한다.␠는줄첫공백,↵는줄전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),'D'+str(r['current_basis_disc'])+' '+md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시17행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
body+=['',f'필드{unique}/13118개({percent}%)·전투{battle}·튜토리얼360·고정획득문{acq}개.76저장중74초안+미참조JP문맥2.현재미참조2개미검토.전체작업진행중·완료보고미전송.ROM빌드/게임실행없음.']
text='\n'.join(body)+'\n';assert text.count('| **')==74;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
a['translated_unique_ids']=unique;a['percent']=percent;a['published_field_row_counter']+=74;a['per_output_display_row_sum']+=74;a['per_output'][name]=74;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유{unique}구별.'
p['outputs'].append({'name':name,'description':f'결전전HILL46/북쪽CRATER28=74·수정{stat["edit"]}유지{stat["keep"]}·ASK획득0.공식17·본체작성+분신189검토.관계/자립·분기확신차이·いさせて주체교정.현행42변이/hex2·폭{len(warn)}/초과{c["width_over_count"]}.필드{unique}={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['prebattle_review_188']={**c,'output':str(dest),'reading_manifest':ev['reading_by_map']};p['next']='189분신188교차검토기록통합,190대공동155/191최하부·최종172/192선택탐색46와남은미드가르·빙하·전투UI·미추출85계속.전체와최종대조완료후지휘자보고.';p['next_evidence']=f'188발행74:필드{unique}={percent}%·전투{battle}·고정획득{acq}.전체미완료.';p['outstanding_checks'].append(f'188크레이터시점·밤의분기조건전역산출/수치경계未검증·HILL미참조18/19초안제외.표시폭{len(warn)}/초과{c["width_over_count"]}·실기미검수.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
dest.write_text(text,encoding='utf8');(w/'events-batch-188-review.md').write_text(text,encoding='utf8');(w/'events-batch-188-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-188.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
for n,o in[('events-batch-188-proposals.json',rows),('events-batch-188-checks.json',c),('prebattle-reading-plan-188.json',ev),('prebattle-official-references-188.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
save('events-batch-188-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':74,'unique_field_coverage':unique,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':battle,'acquisition_total_after':acq,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
print('188발행74·필드',unique,percent,'폭',len(warn),c['width_over_count'],'이전문서/캐시불변')
