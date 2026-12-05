from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,sys,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
basewidth=width;longest=max(['클라우드','바레트','티파','에어리스','레드 XIII','유피','캐트시','빈센트','시드'],key=basewidth)
def width(t):return basewidth(t.replace('{PARTY #3}',longest))
D=[L(f'events-extraction-ancients-temple-disc{d}.json')for d in(1,2,3)];scope=L('ancients-temple-scope-152.json')['maps'];owners=L('parallel-work-ownership-temple152155.json')['ownership']
configs=[(152,'temple-entry','152-신전의-목소리와-흔들리는-클라우드.md',94,2),(153,'temple-maze','153-신전의-미궁과-시간의-파수꾼.md',102,13),(154,'temple-murals','154-별의-상처와-단-하나의-캐트시.md',149,1),(155,'root','155-캐트시의-작별-점괘와-돌아온-2호기.md',74,1)]
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
def md(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m[0]),t).replace('\n','↵').replace('|',r'\|')+'`'
index=set()
for line in(pipeline/'검수·보관/Text-Review/field-lines.jsonl').open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['original_references']:index.add((r['field'],r['string_id']))
assert len(index)==13118
for batch,tag,name,count,acqcount in configs:
 p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L(f'events-batch-{batch-1}-publication-checks.json')
 assert len(p['outputs'])==batch-1 and p['unique_field_coverage']==a and a['battle_reviewed_rows']==817
 dest=Path('outputs')/name;assert not dest.exists()
 assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
 older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged'])
 for pattern in['events-extraction-forgotten-capital-disc*.json','forgotten-capital-topology-disc*-157.json','forgotten-capital-event-scripts-disc*-157.json']:
  for f in w.glob(pattern):caches.setdefault(f.name,sha256(f.read_bytes()).hexdigest())
 assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
 if batch==155:
  rows=copy.deepcopy(L('events-batch-155-proposals.json'));worker=L('events-batch-155-checks.json');refs=L('temple-cait-official-references-155.json')
 else:
  rows=copy.deepcopy(L(f'parallel-{batch}-{tag}-suggestions.json'));worker=L(f'parallel-{batch}-{tag}-checks.json');ev=L(f'parallel-{batch}-{tag}-evidence.json');refs=ev['official_reference_rows']if batch==152 else ev['official_rows']
 keys={(r['field'],r['string_id'])for r in rows};expected={(m,i)for m,ids in owners[str(batch)]['fields'].items()for i in ids};assert keys==expected and len(rows)==count and keys<=index
 used=set()
 for f in w.glob('events-batch-*-proposals.json'):
  if f.name==f'events-batch-{batch}-proposals.json':continue
  x=json.loads(f.read_text(encoding='utf-8-sig'))
  if isinstance(x,list):used|={(r.get('field'),r.get('string_id'))for r in x if isinstance(r,dict)}
 assert not keys&used
 stats=Counter();warnings=[];variants=[];hexvars=[];rootchanges=[];held=[]
 for r in rows:
  m=r['field'];i=r['string_id'];by={str(d+1):next(t for t in D[d][m]if t['string_id']==i)for d in range(3)};base=by['1'];jp=base['japanese'];old=r['text']
  assert all(r[k]==base[k]for k in['japanese','japanese_hex','original_references'])and base['original_references']
  if batch==153 and(m,i)==('KURO_4.DAT',0):r['text']='시간의 공동';r['reason']+=' 본체는 장소 이름으로 자연스러운 현행 시간의 공동을 잠정 유지. 큰 구멍의 의미 번역이며 다른 大空洞과 일본어가 같다는 주장은 하지 않음.'
  if batch==154:
   if(m,i)==('KURO_9.DAT',34):r['text']=r['text'].replace('녀석들은,','녀석들에게는,');r['reason']+=' 본체가 한국어의 대수롭지 않음이 누구에게 그런지 드러나게 녀석들에게는으로 정리.'
   if(m,i)==('KURO_82.DAT',13):r['text']=r['text'].replace('하는 거였지','하는 거지');r['reason']+=' 원문은 현재의 방법 질문이므로 과거 기억을 먼저 단정하는 거였지를 덜어 냄.'
   if(m,i)in[('KURO_8.DAT',41),('KURO_82.DAT',9),('KURO_82.DAT',10),('KURO_82.DAT',33)]:r['text']=r['text'].replace('큭큭큭','크크크');r['reason']+=' 같은 신전 시퀀스152/세피로스B24의 クックックッ 웃음 어휘와 정렬. 클라우드에게 옮겨 붙은 같은 웃음도 같은 한국어. フッフッフ/ウヘヘヘヘ는 별개로 구별.'
  if old!=r['text']:rootchanges.append({'field':m,'string_id':i,'worker_text':old,'root_text':r['text']})
  ko=r['text']
  for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  punctjp=jp
  if(batch,m,i)==(154,'KURO_9.DAT',15):assert'ク・ロ・マ'in jp;punctjp=jp.replace('ク・ロ・マ','クロ・マ');r['checks'].append('クロ2음절→흑1음절로 해독되어 가운데점1개 축소. 원문 자체는 보존하며 최종문구 보류. 일본어 소리 크로를 남겨 해독 의미를 잃게 하지 않음.')
  assert tokens(jp)==tokens(ko)and punct(punctjp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(batch,m,i,'codes/punctuation/literal')
  assert jp.count('〜')==ko.count('〜'),(m,i,'wave')
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'space')
  if(m,i)==('KURO_4.DAT',1):assert jp.count('ー')==ko.count('ー')==4
  r['checks']=[s for s in r['checks']if not any(z in s for z in['px','폭 추정','기본 이름 추정'])]
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in[jp,ko]];st,en=raw[4:6];n=en-st+1;assert len(pg[0])-n==st
   assert[len(s)-len(s.lstrip(' '))for s in pg[0][-n:]]==[len(s)-len(s.lstrip(' '))for s in pg[1][-n:]];stats['ask_calls']+=1
  r.update(current=base['korean'],current_basis_disc=1,current_by_disc={d:v['korean']for d,v in by.items()},current_hex_by_disc={d:v['patched_hex']for d,v in by.items()},current_windows_by_disc={d:v['patched_windows']for d,v in by.items()},current_references_by_disc={d:v['patched_references']for d,v in by.items()},root_reviewed=True,apply=False,reading_evidence=f'work/ancients-temple-reading-plan-{batch}-published.json')
  if len(set(r['current_by_disc'].values()))>1:variants.append([m,i])
  elif len(set(r['current_hex_by_disc'].values()))>1:hexvars.append([m,i])
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(base['korean'])
  if px>win or(ko!=base['korean']and px>win-16):warnings.append([m,i,px,win,cur]);r['checks'].append(f'기본 이름/파티 기본 최장 이름 추정 {px}px / 기존 최소 창 {win}px. 조사·정식명·호흡을 줄이지 않고 폭 확인.')
  ish=(batch in[152,155]and m in['JTEMPLB.DAT','JTEMPLC.DAT']and i in[25,28,29,30,31])or(batch==153 and(m,i)==('KURO_4.DAT',0))or(batch==154 and m=='KURO_9.DAT'and i in[10,15])
  r['final_wording_held']=ish
  if ish:held.append([m,i]);r['status']='draft-provisional'
  stats['keep'if ko==base['korean']else'edit']+=1
  if'手にいれた!'in jp:assert'손에 넣었다!'in ko;stats['acquisition']+=1
 assert len(rows)==count and stats['acquisition']==acqcount and stats['ask_calls']=={152:0,153:9,154:5,155:0}[batch]
 if batch==152:assert variants==[]and hexvars==[['JTEMPL.DAT',3],['JTMPIN1.DAT',14]]
 if batch==153:assert len(variants)==58 and not hexvars
 if batch==154:assert len(variants)==27 and hexvars==[['KURO_9.DAT',6],['KURO_9.DAT',14],['KURO_9.DAT',40],['KURO_9.DAT',43]]
 if batch==155:assert not variants and not hexvars
 plan=copy.deepcopy(L('ancients-temple-reading-plan-152.json')if batch==152 else L(f'ancients-temple-reading-plan-{batch-1}-published.json'))
 for m,ids in owners[str(batch)]['fields'].items():
  t=plan['maps'][m];t['source_read_ids']=sorted(set(t['source_read_ids'])|set(ids));t['current_all3_read_ids']=sorted(set(t['current_all3_read_ids'])|set(ids));t[f'published_new_ids{batch}']=ids
 if batch==155:plan['maps']['JTEMPLB.DAT']['source_read_ids']=sorted(set(plan['maps']['JTEMPLB.DAT']['source_read_ids'])|{33})
 for m,t in plan['maps'].items():t['source_unread_valid_ids']=sorted(set(t['valid_source_ids'])-set(t['source_read_ids']));t['current_unread_cache_ids']=sorted(set(range(t['cache_rows']))-set(t['current_all3_read_ids']))
 jr=sum(len(t['source_read_ids'])for t in plan['maps'].values());kr=sum(len(t['current_all3_read_ids'])for t in plan['maps'].values());region=sum(config[3]for config in configs if config[0]<=batch)
 plan.update(source_text_read=jr,current_all3_read=kr,source_valid_unread=448-jr,current_cache_unread=448-kr,published_direct_drafts=region,pending_direct_drafts=419-region,whole_region_read_claimed=False,new_translation_coverage=count)
 totalacq={152:301,153:314,154:315,155:316}[batch];unique=a['translated_unique_ids']+count;over=sum(v[2]>v[3]for v in warnings)
 c={'direct_rows':count,'stats':dict(stats),'held_final_wording_locations':held,'root_edited_worker_rows':rootchanges,'width_warnings':warnings,'current_text_variants':variants,'current_same_decoded_hex_variants':hexvars,'original_all3_JP_hex_refs_equal':True,'current_unmapped_glyphs':0,'source_controls_newlines_spaces_English_numbers_waves':True,'punctuation_preserved_except154_KURO9_15_one_syllable_dot':True,'official_reference_rows':len(refs),'same_event_official_full_transplants':0,'normalization_as_sole_match_proof':False,'source_read_region':jr,'current_all3_read_region':kr,'region_direct_drafts':region,'region_direct_pending':419-region,'runtime_checked':False,'proposed_encoding_checked':False,'apply':False,'no_build_or_execution':True}
 if batch!=155:intro=(w/f'parallel-{batch}-{tag}-notes.md').read_text(encoding='utf-8-sig').rstrip()
 else:intro='''# 캐트시의 작별 점괘와 돌아온2호기

JTEMPLC52개와KURO_12 22개,총74개다. KURO12는 작별 인사를 어려워하는 클라우드, 분위기를 바꾸어 점을 부탁하는 에어리스, 스파이인 자신을 믿어 준 데 감사하고 다음에 자신을 불러 달라는 캐트시를 따라간다. 멋진 미래가 약속되었다는 것은 캐트시의 점괘이며 미래의 객관적 보장으로 바꾸지 않았다. 이후 KURO82/47이 에어리스의 힘내를 받아 기뻐하는 문구와 연결한다. ほんまに 두 번은 진심을 거듭 말하는 의도적인 반복이라 정말로를 두 번 썼다.

캐트시의 교체 가능한 몸과 이번 나만의 관계·경험은 구별된다. KURO9의 단 하나의 자기 주장, 작별 뒤 곧바로2호기가 등장하는 어긋난 익살을 무의미한 희생이라는 설정으로 단정하지 않는다. [리버스 공식 캐트시 소개](https://www.jp.square-enix.com/ffvii_rebirth/character/caitsith.html)는 점술 로봇·가벼운 말솜씨·정보망을, [EC 공식 소개](https://jp.ffviiec.com/character/cait_sith)는 익살스러운 마스코트의 면을 설명한다. 두 소개가 기체별 의식·영혼·백업 방식까지 입증하는 것은 아니다. 이 대사의 자기 동일성은 원작의 실제 발화에 근거해 읽은 해석이다.

JTEMPLC는 B와 같은 대사 다수를 원시 문구별로 연결했다.6·14·22·41은 주로 첫 페이지 닫는 인용 대신 마침표 또는 인용 누락이 다르므로 어휘는 같게 하고 원형 부호를 지켰다.55·56은 あかん/こりゃ순서,たいへん/えらい,ほな와 다른 말끝·느낌표가 실제로 다르다.57의 なにしてまんねん도 B의 なにしとんや와 차이를 기록했다. C33은 B에 같은 저장 문자열이 있지만 이번에는 C의 직접 참조이므로 신규 대사로 작성했다.

에어리스의 위로는 몸의 행위를 부정하는 객관 해설이 아니다. 클라우드의 끊기는 내적 발화와 이름 반복, 세 장음표를 유지했고 구체적인 목소리 주체는 확정하지 않았다. 부호를 새로 정리하거나 조사를 잘라 길이를 맞추지 않았다. 현대판 캐트시는 같은 밝은 존대를 참고했으며 임의의 한국 지방 사투리로 고정하지 않았다.
'''
 if rootchanges:intro+='\n\n## 본체의 최종 대조\n\n'+'\n'.join('- '+z['field']+'/'+str(z['string_id'])+': '+md(z['worker_text'])+' → '+md(z['root_text'])for z in rootchanges)
 body=[intro,'','## 번역 대조','','현재 열은 디스크1 스냅샷이며 JSON에는 세 디스크 문구·hex·창·참조가 있다. ␠는 원래 줄 첫 공백,↵는 줄 전환이다.','','| 지도/ID · 원문 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어·확인 |','|---|---|---|---|---|---|']
 for r in rows:
  loc=', '.join(z['opcode']+' '+z['script_offset']for z in r['original_references']);body.append('| '+' | '.join([f"**{r['field']}/{r['string_id']}** · {loc}",md(r['japanese']),md(r['current']),md(r['text']),r['reason'],md(' '.join(r['controls']))+' · '+' · '.join(r['checks'])])+' |')
 body+=['','## 정식 대조표의 원시 근거','','이름·어휘·말투와 대응 장면을 실제 원문 차이에 따라 검토했다. 같은 사건 전문을 통째로 이식한 경우는0개다.','','| 판본·파일·행ID | 일본어 | 정식 한국어 |','|---|---|---|']
 for q in refs:body.append('| '+' | '.join([q['edition']+' · '+q['file']+' / '+md(q['id']),md(q['jp_text']),md(q['kr_text'])])+' |')
 body+=['','## 표시 폭과 진행 범위','',f'ASK{stats["ask_calls"]}호출·획득{stats["acquisition"]}개. 폭 경고{len(warnings)}개 중 기존 최소 창 초과 추정{over}개다. 정식 명칭·조사·대사의 호흡을 줄이지 않았으며 새 문구 인코딩·실기 표시는 미검수다.','','| 위치 | 제안px | 기존 최소 창px | 현재px |','|---|---:|---:|---:|']
 for m,i,px,win,cur in warnings:body.append(f'| {m}/{i} | {px} | {win} | {cur} |')
 body+=['',f'신전18맵의 직접 참조419개 중 초안{region}개·미작성{419-region}개다. 저장448개 중 원문{jr}개·현재 세 디스크{kr}개를 전문 대조했고, 원문{448-jr}개·현재{448-kr}개는 미독해ID를 별도로 남겼다. C33의 근거로 읽은 B33은 source 문맥만 추가했으며 신규 번역으로 세지 않았다.'if batch==155 else f'신전18맵 직접 참조419개 중 초안{region}개·미작성{419-region}개. 저장448개 중 원문{jr}개·현재 세 디스크{kr}개를 전문 대조했으며 원문{448-jr}개·현재{448-kr}개는 미독해로 표시했다.',f'필드 고유ID {unique}/13118개({unique/13118*100:.2f}%),전투817·튜토리얼360·획득문구{totalacq}개. 이 비율은 추출된 원본 참조의 세 디스크 고유ID 합집합이며 전투/UI/미추출85필드까지 포함한 전체 완료율은 아니다. 디스크1 전체와 모든 구간은 미완료다.143시드5와 우타이 잠정 구호·화자, 내부 전환 라벨 등의 보류도 유지한다. 모든 번역과 최종 대조 뒤 지정한 지휘자 채팅에 완료 보고한다. ROM 빌드·게임 실행은 하지 않았다.']
 text='\n'.join(body)+'\n';assert text.count('| **')==count and not p['completion_report_request']['sent']and p['completion_report_request']==L('completion-report-request.json')
 a['translated_unique_ids']=unique;a['percent']=round(unique/13118*100,2);a['published_field_row_counter']+=count;a['per_output_display_row_sum']+=count;a['per_output'][name]=count;a['legacy_row_counter_note']=f"출력별 표시행 합계{a['per_output_display_row_sum']}. 기존 누적{a['published_field_row_counter']}는35번의재수록5행제외. 고유ID{unique}와구별."
 p['outputs'].append({'name':name,'description':f'신전{count}개.수정{stats["edit"]}/유지{stats["keep"]},ASK{stats["ask_calls"]}/획득{stats["acquisition"]},공식{len(refs)}행/동사건전문이식0,본체문체/내부반복검토.최종보류{held},폭{len(warnings)}중{over}초과.필드{unique}={a["percent"]}%,신전{region}/419.'})
 p[f'ancients_temple_review_{batch}']={**c,'output':str(dest),'field_unique_after':unique,'acquisition_total_after':totalacq,'full_history_clone':batch!=155,'root_full_text_reviewed':True};p['unique_field_coverage']=copy.deepcopy(a)
 p['next']='공식 라이프 스트림 해설8곳의 잠정검토결과를 최소동기화. 본빌리지/잠의숲71·잊혀진도시실내135·길과호수77의3분신초안을재검토. 미추출85필드와후기전체/전투/UI계속. 모두끝난뒤지휘자에게완료보고.';p['next_evidence']=f'{batch}발행:필드{unique}/13118={a["percent"]}%,출력{batch},전투817튜토360획득{totalacq}.신전{region}/419직접초안,원문{jr}/448현재{kr}/448전문.다음17맵283개3분신진행.전체미완료/보고미전송.'
 p['outstanding_checks'].append(f'{batch}신전{count}초안,폭{len(warnings)}중{over}초과・현재변이{len(variants)}/같은글자hex변이{len(hexvars)}보존.최종보류{held}.새인코딩실기미검수.구호/143시드5및전투내부label보류유지.')
 dest.write_text(text,encoding='utf8');(w/f'events-batch-{batch}-review.md').write_text(text,encoding='utf8');(w/f'events-batch-{batch}-intro.md').write_text(intro+'\n',encoding='utf8')
 manual=[]
 for m in owners[str(batch)]['fields']:
  manual.append('['+m.removesuffix('.DAT')+']')
  for r in rows:
   if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
 (w/f'events-batch-{batch}.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
 for n,o in[(f'events-batch-{batch}-proposals.json',rows),(f'events-batch-{batch}-checks.json',c),(f'ancients-temple-reading-plan-{batch}-published.json',plan),(f'temple-official-references-{batch}.json',refs),('event-translation-progress.json',p),('translation-progress-audit.json',a)]:save(n,o)
 assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==a['per_output_display_row_sum']
 save(f'events-batch-{batch}-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':count,'unique_field_coverage':unique,'percent':a['percent'],'field_legacy_counter':a['published_field_row_counter'],'per_output_display_row_sum':a['per_output_display_row_sum'],'battle_rows_unchanged':817,'acquisition_total_after':totalacq,'region_direct_valid_drafted':region,'region_direct_valid_pending':419-region,'source_valid_read_region':jr,'current_cache_read_region':kr,'held_final_wording_locations':held,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
 print(batch,count,dict(stats),'width',len(warnings),'over',over,'field',unique,a['percent'],'acq',totalacq,'Temple',region,'original read',jr,'current read',kr,'variants',len(variants),'hexonly',len(hexvars),'refs',len(refs))
