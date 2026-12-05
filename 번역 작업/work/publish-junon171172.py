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
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-170-publication-checks.json');assert len(p['outputs'])==170 and p['unique_field_coverage']==a and a['translated_unique_ids']==10191 and a['battle_reviewed_rows']==968
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
caches=copy.deepcopy(prev['source_cache_hashes_unchanged']);remaining=L('whole-field-remaining-inventory-161.json')['remaining_ids_by_map'];punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
for n,stem,name,total,stored in[(171,'parallel-171-junon-captivity','171-주논-구금과-공개-처형.md',114,1673),(172,'parallel-172-junon-escape','172-주논-탈출과-공항의-후기-대화.md',65,1669)]:
 assert len(p['outputs'])==n-1;rows=copy.deepcopy(L(stem+'-suggestions.json'));ev=L(stem+'-evidence.json');wc=L(stem+'-checks.json');v=L(stem+'-final-validation.json');scope=ev['selection'];refs=copy.deepcopy(ev['official_rows']);cache=ev['source_cache_hashes']if n==171 else ev['cache_hashes'];caches.update(cache)
 assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in caches.items());D=[L(f'{stem}-extraction-disc{d}.json'if n==171 else f'{stem}-disc{d}.json')for d in(1,2,3)];keys={(r['field'],r['string_id'])for r in rows};assert len(rows)==len(keys)==total and keys=={(m,i)for m,ids in scope.items()for i in ids}and all(i in remaining[m]for m,i in keys)
 cannon=next(r for r in L('parallel-171-junon-captivity-evidence.json')['official_rows']if r['id']=='$C2210_MAIN_5500_1400_00_mfa')
 if n==172:refs.append(copy.deepcopy(cannon))
 stat=Counter();var=[];hx=[];warn=[];changes=[]
 for r in rows:
  m=r['field'];i=r['string_id'];by={str(d+1):next(x for x in D[d][m]if x['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];old=r['text']
  if(m,i)==('JUNAIR.DAT',39):
   r['text']=old.replace('이걸로 임무도 한숨 돌리겠군','이걸로 임무도 일단락되겠군');r['reason']+=' 본체 낭독에서 임무가 한숨 돌린다는 주술의 어색함을 일단락되겠군으로 바로잡아 ひと段落의 한고비 마무리를 자연스럽게 살림.'
  if n==172 and jp=='キャノン':
   assert old=='대포';r['text']='캐넌포';r['reason']='본체가171의 같은 주논 무기 キャノン砲와 용어를 정렬. Rebirth8200-JUNOE $C2210_MAIN_5500_1400_00_mfa는 같은 주논 상징 무기를 魔晄キャノン砲/마황 캐넌포라 부른다. 원작표제キャノン과 현대 전체철자는 다르므로 완전일치라 하지 않으며 원작에 없는 마황을 추가하지 않고 캐넌포 어휘만 채택. 버스터 캐넌 같은 별개 무기를 근거로 쓰지 않음.';r['official_reference_rows'].append(copy.deepcopy(cannon))
  if old!=r['text']:changes.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
  ko=r['text'];assert all(r[k]==b[k]for k in['japanese','japanese_hex','original_references'])and b['original_references'];assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert not any(v['unmapped_korean_glyphs']for v in by.values())
  assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'source form');assert not b['ask']and not r['ask']
  for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'structuralspaces')
  assert r['current_by_disc']=={d:v['korean']for d,v in by.items()}and r['current_hex_by_disc']=={d:v['patched_hex']for d,v in by.items()};r['root_reviewed']=True;r['reading_evidence']=f'work/junon-reading-plan-{n}.json'
  if len(set(r['current_by_disc'].values()))>1:var.append([m,i])
  elif len(set(r['current_hex_by_disc'].values()))>1:hx.append([m,i])
  r['checks']=[t for t in r['checks']if not any(z in t for z in['px','폭 추정','기본 이름 추정'])];wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
  if px>win or(ko!=b['korean']and px>win-16):warn.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사·반복·정식 표현을 줄이지 않고 표시 확인.')
  stat['keep'if ko==b['korean']else'edit']+=1
 assert len(var)==(4 if n==171 else 1)and len(hx)==(9 if n==171 else 3)
 if n==171:assert dict(stat)=={'edit':79,'keep':35}or dict(stat)=={'keep':35,'edit':79};assert len(warn)==37 and sum(z[2]>z[3]for z in warn)==16
 plan={'maps':ev['read_manifest_by_map']if n==171 else ev['reading_plan'],'stored_total':stored,'source_text_read':total,'current_all3_read':total,'stored_unread':stored-total,'direct_drafted':total,'direct_pending':0,'whole_region_read_claimed':False,'runtime_checked':False,'no_build_or_execution':True};c={'direct_rows':total,'stats':dict(stat),'root_full_JP_current_KO_reason_read':True,'full_history_clone':True,'root_changes_after_clone_final':changes,'parent_review_already_applied_by_clone':n==171,'source_all3_JP_hex_refs_equal':True,'current_text_variants':var,'current_same_decoded_hex_variants':hx,'ASK_calls':0,'acquisitions':0,'official_reference_rows':len(refs),'same_event_full_transplants':0,'source_codes_LF_pages_names_colors_buttons_English_numbers_spaces_punctuation_waves_preserved':True,'ordinary_Korean_internal_spacing_allowed':True,'width_warnings':warn,'width_over_count':sum(z[2]>z[3]for z in warn),'stored_unread':stored-total,'runtime_checked':False,'proposed_encoding_checked':False,'apply':False,'no_build_or_execution':True}
 intro=(w/(stem+'-notes.md')).read_text(encoding='utf-8-sig').rstrip()
 if n==172:
  intro=intro.replace('- キャノン은 현행 보통명사 대포를 유지했다. 현대의 다른 무기 버스터 캐넌·캐넌 볼을 이 지명의 직접 근거로 사용하지 않았다.','- 본체는 キャノン 표제를171의 같은 주논 무기와 캐넌포로 정렬했다. Rebirth $C2210_MAIN_5500_1400_00_mfa의 魔晄キャノン砲/마황 캐넌포는 같은 주논 상징 무기의 직접 용례다. 원작표제와 현대명칭의 전체철자는 다르며 마황을 추가하지 않았다. 별개 무기 버스터 캐넌/캐넌 볼은 근거로 쓰지 않았다.');intro+='\n\n## 본체 재독의 추가 교정\n\n임무도 한숨 돌리겠군은 일단락되겠군으로 주술을 바로잡았다. 캐ノン 표제3개는171의 캐넌포와 같은 무기를 가리키므로 정식 어휘를 함께 검토해 캐넌포로 정렬했다. 같은 장소/대상의 어휘 연결이며 원작표제 전체가 현대와 일치한다고 판정한 것은 아니다.\n'
 intro+=f'\n\n본체 통합의 최종 폭 경고는{len(warn)}개, 최소 창 초과 추정{c["width_over_count"]}개다. 문구를 폭 때문에 줄이거나 줄·창을 바꾸지 않았다.\n'
 body=[intro,'','## 본체 통합 대조','','원문·현재문·초안·근거 전체를 재독했다. 현재는 디스크1 스냅샷이며 JSON은 세 디스크 문구·hex·창·참조를 보존한다. ␠는 줄 첫 공백,↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
 for r in rows:
  loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
 body+=['','## 정식 원시 근거','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
 for r in refs:body.append('| '+' | '.join([r['edition']+' · '+r['file']+' / '+md(r['id']),md(r['jp_text']),md(r['kr_text'])])+' |')
 body+=['','## 표시 확인','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
 for m,i,px,win,cur in warn:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
 unique=a['translated_unique_ids']+total;percent=round(unique/13118*100,2);body+=['',f'필드{unique}/13118개({percent}%)·전투968·튜토리얼360·획득361개. 저장{stored}개 중 실제 독해/초안{total}개,미독해{stored-total}개를구별한다.필드비율은미추출85필드·전투/UI를포함한전체완료율이아니다.이후전구간/최종대조진행중·완료보고미전송.ROM빌드/게임실행없음.'];text='\n'.join(body)+'\n';assert text.count('| **')==total;dest=Path('outputs')/name;assert not dest.exists();older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']}
 a['translated_unique_ids']=unique;a['percent']=percent;a['published_field_row_counter']+=total;a['per_output_display_row_sum']+=total;a['per_output'][name]=total;a['legacy_row_counter_note']=f'표시행{a["per_output_display_row_sum"]}/기존누적{a["published_field_row_counter"]}/고유{unique}구별.';p['outputs'].append({'name':name,'description':f'{total}신규·수정{stat["edit"]}/유지{stat["keep"]}·ASK획득0·공식{len(refs)}행.원문3장같음·현재변이{len(var)}/hex{len(hx)}.폭{len(warn)}/초과{c["width_over_count"]}.읽는맛/상대별말투/관용구본체재독.필드{unique}={percent}%.'});p['unique_field_coverage']=copy.deepcopy(a);p[f'junon_late_review_{n}']={**c,'field_unique_after':unique,'acquisition_total_after':361,'output':str(dest)};p['next']='173하이데커해설6곳회고반영,174/175/176하이윈드128/108/193분신진행·177109대기.이후전구간/미추출85필드/전투UI/최종대조후완료보고.';p['next_evidence']=f'{n}발행:필드{unique}={percent}%·전투968획득361.주논후기초안{114 if n==171 else 179}개통합.하이윈드분담진행·전체미완료.';p['outstanding_checks'].append(f'{n}주논{total}초안·폭{len(warn)}/초과{c["width_over_count"]}추정.実機/新encoding未검수.'.replace('実機/新encoding未','실기/새인코딩미'))
 assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent'];dest.write_text(text,encoding='utf8');(w/f'events-batch-{n}-review.md').write_text(text,encoding='utf8');(w/f'events-batch-{n}-intro.md').write_text(intro+'\n',encoding='utf8');manual=[]
 for m in scope:
  manual.append('['+m.removesuffix('.DAT')+']')
  for r in rows:
   if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
 (w/f'events-batch-{n}.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
 for fn,o in[(f'events-batch-{n}-proposals.json',rows),(f'events-batch-{n}-checks.json',c),(f'junon-reading-plan-{n}.json',plan),(f'junon-official-references-{n}.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(fn,o)
 assert all(sha256(Path('outputs',f).read_bytes()).hexdigest()==h for f,h in older.items())and all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
 save(f'events-batch-{n}-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':total,'unique_field_coverage':unique,'percent':percent,'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_total_after':968,'acquisition_total_after':361,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True});print(n,'발행',dict(stat),'필드',unique,percent,'폭',len(warn),c['width_over_count'])
