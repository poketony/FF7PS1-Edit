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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-181-publication-checks.json');assert len(p['outputs'])==181 and p['unique_field_coverage']==a and a['translated_unique_ids']==11310 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
rows=copy.deepcopy(L('parallel-182-memory-return-suggestions.json'));ev=L('parallel-182-memory-return-evidence.json');wc=L('parallel-182-memory-return-checks.json');v=L('parallel-182-memory-return-final-validation.json');scope=ev['selection'];refs=L('parallel-182-memory-return-official-references.json');D=[L(f'parallel-182-memory-return-disc{d}.json')for d in(1,2,3)];caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);caches.update({Path(k).name:h for k,h in ev['source_cache_sha256'].items()});assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items());keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==97 and keys=={(m,i)for m,ids in scope.items()for i in ids};remaining=L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'];assert all(i in remaining[m]for m,i in keys)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stat=Counter();var=[];hx=[];warn=[];changes=[];asks=[]
for r in rows:
 m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
 if m in['WHITE1.DAT','WHITE2.DAT','WHITEBG3.DAT']:
  topo=[L(f'parallel-182-memory-return-topology-disc{d}.json')[m]for d in(1,2,3)];assert topo[0]['current_field_sha256']==topo[0]['original_field_sha256']and topo[1]['current_field_sha256']==topo[2]['current_field_sha256'];r['worker_current_basis_disc']=r['current_basis_disc'];r['current_basis_disc']=2;r['current']=by['2']['korean']
 if(m,i)==('WHITE1.DAT',85):r['text']=old.replace('에 분명……','에 아마……');r['reason']+=' 본체는たしか의기억더듬는유보를아마로남겨확신으로읽히는정도를낮춤.원문·위치·제어·줄은불변.'
 assert r['current']==by[str(r['current_basis_disc'])]['korean'];r['root_reference_current_basis_read']=r['current_basis_disc']
 if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
 ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
 digits=jp
 assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',digits)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()}and r['ask']==b['ask'];r['root_reviewed']=True;r['reading_evidence']='work/white-late-reading-plan-182.json'
 if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
 elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i;page=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(page)>raw[5];asks.append({'field':m,'string_id':i,**q})
 r['checks']=[t for t in r['checks']if'px'not in t];wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(r['current']);r['original_window_widths']=sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]});r['current_window_widths']=sorted({z['width']for v in by.values()for z in v['patched_windows']})
 if px>win or(ko!=r['current']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 조사를 줄이거나 공식 어휘·원래 줄/창을 바꾸지 않고 표시 확인.')
 stat['keep'if ko==r['current']else'edit']+=1
assert len(var)==94 and len(hx)==0 and len(asks)==0 and len(refs)==97 and dict(stat)=={'keep':20,'edit':77}
c={**copy.deepcopy(wc),'stats':dict(stat),'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'root_changes_after_clone_final':changes,'root_JP_reference_current_KO_full_read':True,'root_current_reference_basis_full_read':97,'root_D2_D3_texts_equal':True,'root_original_current_D1_field_identity_checked':'work/parallel-182-memory-return-field-byte-equality.json','root_form_independently_verified':True,'field_unique_after':11407,'acquisition_total_after':362}
intro=(w/'parallel-182-memory-return-notes.md').read_text(encoding='utf-8-sig').split('|맵/ID|')[0];intro=intro.replace('경고41개 중 초과16개',f'경고{len(warn)}개 중 초과{c["width_over_count"]}개')
intro+='\n\n## 본체의 마지막 대조\n\n97개원문·제안·이유·대조용현행및D2변이94개전문,정식원시97행을직접재독했다.후기화이트3맵D1은원본JP바이트그대로이고D2/D3는서로같은한국어필드라표대조기준을D2로정했다.전체3장본문·hex·창은그대로보존하며LIFE/LIFE2는D1이다.D1글리프해독문을정상한국어로독해했다거나실기오류를확인했다고주장하지않는다.D2기준77수정/20유지로재산정했다.WHITE1/85たしか는기억을더듬는아마로미세하게다듬었다.원문같음이확인되는별의빛·끝났어·우리들·웃음의연결은유지한다.WHITEBG3/163실제원본참조tcl/1 @03c0을본체도재확인했지만그호출을화자확정증거로쓰지않았고새이름헤더는없다.2024년공식개발자인터뷰원문도직접확인해판본의새요소/세밀한묘사와원작그대로인용을구별했다.\n'
name='182-잊혀진-도시의-기도와-니블산의-회고.md';dest=Path('outputs')/name;assert not dest.exists();body=[intro,'','## 번역 대조','','현재는 행별표기 D1/D2 스냅샷이며 JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백, ↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),'D'+str(r['current_basis_disc'])+' '+md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
body+=['','## 정식 원시97행','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
percent=round(11407/13118*100,2);body+=['',f'필드11407/13118개({percent}%)·전투968·튜토리얼360·고정획득문362개.이번5맵저장523중97초안,별도JP문맥4개/JP미독해422·현행미검토및비번역426을구별한다.전체진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==97;older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
assert len(changes)==1 and all(r['current_by_disc']['2']==r['current_by_disc']['3']for r in rows)
a['translated_unique_ids']=11407;a['percent']=percent;a['published_field_row_counter']+=97;a['per_output_display_row_sum']+=97;a['per_output'][name]=97;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유11407구별.'
p['outputs'].append({'name':name,'description':f'화이트후기/니블산회고/LIFE97·D2기준수정77유지20·ASK/획득0.공식97행·부겐웃음6연결/동일사건전문이식0.에어리스기도/우리들정정/아이의주관적죄책감구분.현행변이94/hex0·원본JP그대로D1/D2대조.85아마교정·163화자보류.폭{len(warn)}/초과{c["width_over_count"]}.필드11407={percent}%.'})
p['unique_field_coverage']=copy.deepcopy(a);p['forgotten_city_late_review_182']={**c,'output':str(dest),'reading_manifest':ev['read_manifest_by_map'],'speaker_warning':ev['speaker_warning'],'D1_JP_field_identity_evidence':'work/parallel-182-memory-return-field-byte-equality.json'};p['next']='183해저마황로90·분신184교차검토5채택후통합대기.185잠수함142/186종반미드가르195/187기억맵185진행/인계.전체구간·미추출85·전투UI·최종대조후지휘자완료보고.';p['next_evidence']=f'182발행97:필드11407={percent}%·전투968고정획득362.전체미완료.';p['outstanding_checks'].append(f'182홀리/백마테리아직접관련작공식KR미확보잠정.163화자표시없고tcl호출이라문맥추정/원문헤더보존.폭{len(warn)}/초과{c["width_over_count"]}원본·현행최소기준·실기미검수.')
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/'events-batch-182-review.md').write_text(text,encoding='utf8');(w/'events-batch-182-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
for m in scope:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-182.txt').write_text('\n'.join(manual)+'\n',encoding='utf8');plan={'maps':ev['read_manifest_by_map'],'stored':523,'reference_ids_read':97,'draft_prose':97,'JP_context_only_read':4,'JP_unread_stored':422,'current_unreviewed_and_not_translated_stored':426,'new_field_drafts':97,'basis':{'WHITE1.DAT':2,'WHITE2.DAT':2,'WHITEBG3.DAT':2,'LIFE.DAT':1,'LIFE2.DAT':1},'runtime_checked':False,'no_build_or_execution':True}
for n,o in[('events-batch-182-proposals.json',rows),('events-batch-182-checks.json',c),('white-late-reading-plan-182.json',plan),('white-late-official-references-182.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum'];save('events-batch-182-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':97,'unique_field_coverage':11407,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':362,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print('182발행97·필드11407',percent,'폭',len(warn),c['width_over_count'],'전투968획득362·이전문서/캐시불변')
