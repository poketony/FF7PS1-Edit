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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-182-publication-checks.json');assert len(p['outputs'])==182 and p['unique_field_coverage']==a and a['translated_unique_ids']==11407 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-183-underwater-reactor-suggestions.json'));ev=L('parallel-183-root-reading-evidence.json');wc=L('parallel-183-underwater-reactor-checks.json');v=wc;scope=ev['selection'];refs=L('parallel-183-underwater-reactor-official-references.json');D=[L(f'parallel-183-underwater-reactor-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update({Path(k).name:h for k,h in ev['source_cache_sha256'].items()});assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==90 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp.replace('その2つ','그 두')if(m,i)==('JUNIN3.DAT',8)else jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/underwater-reading-plan-183.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(r['current']);r['original_window_widths']=sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]});r['current_window_widths']=sorted({z['width']for v in by.values()for z in v['patched_windows']})
 if px>win or(ko!=r['current']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==r['current']else'edit']+=1
assert len(var)==0 and len(hx)==7 and len(asks)==1 and len(refs)==18 and dict(stat)=={'keep':22,'edit':68}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_reference_current_KO_full_read':True,'root_current_reference_basis_full_read':90,'root_all3_current_texts_equal':True,'independent_clone_audit':'work/parallel-184-root183-audit-review.md','root_form_independently_verified':True,'field_unique_after':11497,'acquisition_total_after':365}
intro=(w/'parallel-183-underwater-reactor-notes.md').read_text(encoding='utf-8-sig');intro+=f'\n\n최종 폭 경고{len(warn)}개/원본·현행최소폭초과{c["width_over_count"]}개.90문장원시서식대조실패0.정식원시18행.\n'
name='183-주논의-막힌-길과-해저마황로-회수전.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 행별표기 D1/D2 스냅샷이며 JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),'D'+str(r['current_basis_disc'])+' '+md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시18행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(11497/13118*100,2);body+=['',f'필드11497/13118개({percent}%)·전투968·튜토리얼360·고정획득문365개.이번15맵저장2291중90초안,이번독해패킷의지정밖2201은독해로세지않는다.기발행된다른시점문구가포함될수있다.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==90;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
assert not changes and all(len(set(r['current_by_disc'].values()))==1 for r in rows)
a['translated_unique_ids']=11497;a['percent']=percent;a['published_field_row_counter']+=90;a['per_output_display_row_sum']+=90;a['per_output'][name]=90;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유11497구별.'
p['outputs'].append({'name':name,'description':f'주논통로7/해저8맵90·수정68유지22·ASK1획득3.공식18행·본체원문작성+분신184재독5채택.포로탈출누락/후기해저시점구분·레노/개인질/동료유머유지.현행동일/hex7·폭{len(warn)}/초과{c["width_over_count"]}·독/ドッグ/루드/아이템잠정확인점.필드11497={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['underwater_reactor_review_183']={**c,'output':str(dest),'reading_manifest':ev['reading_by_map'],'adopted_independent_review':'work/parallel-183-root-adopted-audit184.json','literal_source_held':ev['original_expression_held']};p['acquisition_wording']+=' 183돌격나팔/청룡언월도/수신님의비늘3개손에넣었다!→누적365개.';p['next']='184본체90대사분신재검토기록발행후185잠수함142/186종반미드가르195/187ZMIND·ZZ185병렬계속.남은모든구간·미추출85·전투UI·최종대조후지휘자완료보고.';p['next_evidence']=f'183발행90:필드11497={percent}%·전투968고정획득365.전체미완료.';p['outstanding_checks'].append(f'183ドッグ원문/독정식일반어휘와전체시설이름구분·개인질말장난2·루드추격지시실제진행확인.직접전투763/768~771/780문구후속.폭{len(warn)}/초과{c["width_over_count"]}최소기준·실기미검수.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-183-review.md').write_text(text,encoding='utf8');(w/'events-batch-183-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-183.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'maps':ev['reading_by_map'],'stored':2291,'reference_ids_read':90,'draft_prose':90,'not_selected_not_read_in_this_pass':2201,'new_field_drafts':90,'independent_literary_clone_review':90,'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-183-proposals.json',rows),('events-batch-183-checks.json',c),('underwater-reading-plan-183.json',plan),('underwater-official-references-183.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-183-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':90,'unique_field_coverage':11497,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':365,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('183발행90·필드11497',percent,'폭',len(warn),c['width_over_count'],'전투968획득365·이전문서/캐시불변')
