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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-180-publication-checks.json');assert len(p['outputs'])==180 and p['unique_field_coverage']==a and a['translated_unique_ids']==11141 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-181-mideel-shops-suggestions.json'));ev=L('parallel-181-mideel-shops-evidence.json');wc=L('parallel-181-mideel-shops-checks.json');v=L('parallel-181-mideel-shops-final-validation.json');scope=ev['scope'];refs=L('parallel-181-mideel-shops-official-references.json');D=[L(f'parallel-181-mideel-shops-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update({Path(k).name:h for k,h in ev['source_cache_sha256'].items()});assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==169 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 prior178=L('events-batch-178-proposals.json');canonical={z['japanese']:z for z in prior178 if z['field']=='ITOWN1B.DAT'and z['string_id']in[3,22,23,24,25,26,27,28,29,30,31,32,37]}
 if m in['ITOWN_I.DAT','ITOWN_M.DAT','ITOWN_W.DAT']and jp in canonical:
  same=canonical[jp];r['text']=same['text'];r['root_same_source_cross178']=['ITOWN1B.DAT',same['string_id']];r['reason']+=f' 본체가178 ITOWN1B/{same["string_id"]}와원문전문·같은상인/같은초코보UI상황을직접대조해어휘·조사·어미까지맞춤.'
 if(m,i)==('ITOWN_I.DAT',7):
  same=next(z for z in prior178 if(z['field'],z['string_id'])==('ITOWN1B.DAT',3));src=same['japanese'].split('\n')[:2];assert jp.split('\n')[:2]==src;r['text']='\n'.join(same['text'].split('\n')[:2]+r['text'].split('\n')[2:]);r['reason']+=' 본체는178 B3/I5와같은처음두인사를맞추고세번째부터달라지는품절농담전개는이원문대로남김.'
 assert r['current']==by[str(r['current_basis_disc'])]['korean'];r['root_reference_current_basis_read']=r['current_basis_disc']
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/mideel-reading-plan-181.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(r['current']);r['original_window_widths']=sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]});r['current_window_widths']=sorted({z['width']for v in by.values()for z in v['patched_windows']})
 if px>win or(ko!=r['current']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==r['current']else'edit']+=1
assert len(var)==143 and len(hx)==5 and len(asks)==12 and len(refs)==8 and dict(stat)=={'edit':162,'keep':7}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_reference_current_KO_full_read':True,'root_current_reference_basis_full_read':169,'root_D2_D3_texts_equal':True,'root_original_current_D1_field_identity_checked':ev['source_field_identity'],'root_form_independently_verified':True,'field_unique_after':11310,'acquisition_total_after':362}
intro=(w/'parallel-181-mideel-shops-notes.md').read_text(encoding='utf-8-sig');intro=re.sub(r'경고58개 중 최소 창 초과30개',f'경고{len(warn)}개 중 최소 창 초과{c["width_over_count"]}개',intro)
intro+='\n\n## 본체의 마지막 대조\n\n169개원문·대조기준현행·제안·이유와공식원시8행을직접재독했다.상점세맵D1은FIELD전체가원본JP와바이트같고D2/D3는같은한국어임을별도검증했다.이표는ITOWN2의D1,상점I/M/W의D2를현행대조기준으로명시하며JSON은D1해독문을포함한3장본문·hex·창을그대로보존한다.D1의해독문을정상적인한국어문장으로독해했다거나실기오류라고주장하지않는다.178 B3및초코보UI12좌표와원문전문/상황이대응되는181쪽37좌표를사람이읽고비교했다.한국어가달랐던16곳을178발행안으로맞추고I7첫두인사도연결했다.클라우드와티파/시드의다른동물대사는기계적으로덮지않았다.캐릭터말투와다른문구·부호는각원작에맞췄다.새번역169개이며서로다른위치의실제참조를세되기발행좌표중복은없다.\n'
name='181-미딜-상점의-농담과-분출-직후의-탈출.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 행별표기 D1/D2 스냅샷이며 JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),'D'+str(r['current_basis_disc'])+' '+md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시8행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(11310/13118*100,2);body+=['',f'필드11310/13118개({percent}%)·전투968·튜토리얼360·고정획득문362개.받았다류5개는별도이며이번手にいれた고정문구0이다.이번4맵저장170중169초안/ITOWN2 14미독해1.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==169;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
assert len(changes)==17 and sum('root_same_source_cross178'in r for r in rows)==37
a['translated_unique_ids']=11310;a['percent']=percent;a['published_field_row_counter']+=169;a['per_output_display_row_sum']+=169;a['per_output'][name]=169;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유11310구별.'
p['outputs'].append({'name':name,'description':f'미딜상점/분출직후169·수정162유지7·ASK12·받았다류5/고정손에넣었다0.공식8행·동일사건전문이식0.상점D1원본JP그대로/대조basis2·현재변이143/hex5.178동일JP37위치직접대조→16곳+I7인사정렬.폭{len(warn)}/초과{c["width_over_count"]}·14미독해1.필드11310={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['mideel_shops_review_181']={**c,'output':str(dest),'same_JP_cross178_coordinates':37,'cross178_actual_text_changes':16,'greeting_prefix_changes':1,'current_basis_choice':ev['current_basis_choice']};p['next']='182화이트후기·유년회고97최종검토/183해저마황로90분신184검토마침/본체통합대기.185잠수함142/186종반미드가르195/187기억맵185예정.전구간완료후최종대조·지휘자보고.';p['next_evidence']=f'181발행169:필드11310={percent}%·전투968고정획득362.전체미완료.';p['outstanding_checks'].append(f'181미딜/미매트/ふういん봉인/저주의반지직접공식KR미확보잠정·무명상인화자3곳문맥판단.폭{len(warn)}/초과{c["width_over_count"]}원본·현행최소기준·실기미검수.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-181-review.md').write_text(text,encoding='utf8');(w/'events-batch-181-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-181.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'maps':ev['reading_by_map'],'stored':170,'reference_ids_read':169,'draft_prose':169,'unread_stored':ev['unread_stored_ids'],'new_field_drafts':169,'current_basis':ev['current_basis_choice'],'source_field_identity':ev['source_field_identity'],'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-181-proposals.json',rows),('events-batch-181-checks.json',c),('mideel-reading-plan-181.json',plan),('mideel-official-references-181.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-181-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':169,'unique_field_coverage':11310,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':362,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('181발행169·필드11310',percent,'폭',len(warn),c['width_over_count'],'전투968획득362·이전문서/캐시불변')
