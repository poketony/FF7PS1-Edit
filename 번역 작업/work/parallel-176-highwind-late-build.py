from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,re,csv,sys
base=Path(r'C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업');w=base/'work';prefix='parallel-176-highwind-late-'
load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
put=lambda n,o:(w/(prefix+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
hashfile=lambda p:sha256(p.read_bytes()).hexdigest()
assignment=load('parallel-translation-assignments-174.json'); ids=assignment['next_highwind_jobs']['176']['maps']['FSHIP_25.DAT']
data={d:{r['string_id']:r for r in load(f'events-extraction-highwind-disc{d}.json')['FSHIP_25.DAT']} for d in (1,2,3)}
P={}
for lab in 'abc':
 for line in (w/(prefix+f'draft-{lab}.txt')).read_text('utf-8-sig').splitlines():
  i,t,n=line.split('|',2);i=int(i);assert i not in P;P[i]={'text':t.replace('↵','\n'),'reason':n}
assert set(P)==set(ids) and len(P)==193
pipeline=Path(r'C:\Users\JO\Desktop\FF7PS1-Edit\Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text('utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t.replace('{NEW}\n','{NEW}'))
stripcodes=lambda t:re.sub(r'\{[^{}]*\}','',t)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',stripcodes(t).replace('、',',').replace('。','.').replace('・','·'))
latin=lambda t:re.findall(r'[A-Za-z]+',stripcodes(t))
margins=lambda t:[(len(l)-len(l.lstrip(' ')),len(l)-len(l.rstrip(' '))) for l in t.replace('{NEW}\n','{NEW}').split('\n')]
refsroot=pipeline/'원본자료'/'리메이크-리버스';refs=[];refcounts={};refhash={}
for ed in ['Remake','Rebirth']:
 p=refsroot/(ed+'.csv');refhash[ed]=hashfile(p)
 with p.open(encoding='utf-8-sig',newline='') as f: rs=list(csv.DictReader(f))
 refcounts[ed]=len(rs)
 refs += [dict(edition=ed,csv_record=i,**r) for i,r in enumerate(rs,2)]
refids=['$C2210_MAIN_0500_0200_00_cld', '$C2210_MAIN_0500_0300_00_cld', '$C2910_MAIN_2400_0100_00_cld', '$C1910_MAIN_6700_0200_00_sep', '$C1910_MAIN_7000_0800_00_sep', '$C2910_MAIN_0600_0100_00_red', '$C2910_MAIN_0900_0600_00_mma', '$JNONT_NPC_10_0100_5000_00_skm', '$C2210_MAIN_0800_1200_00_rgs', '$C2510_MAIN_1500_0100_00_ruf', '$menu_Loading_Location_Midgal_Title', '$name_elm', '$ev_slum7_0080_0055_tif_0', '$GRASE_QST_04_0500_0400_00_cld', '$C2910_MAIN_5000_0600_00_bgh', '$C2910_MAIN_7700_3100_00_red', '$menu_Loading_Tips_LimitBreak_Title', '$menu_Manual_Battle_LimitBreak_Title', '$menu_Tutorial_Btl_0090_01', '$tk_slum7_8060_0010_mbn_0', '$C3410_MAIN_1800_2900_00_cld', '$C1920_MAIN_0100_0100_00_cld', '$C2910_MAIN_7500_0100_00_bgh', '$WORLD_CDV_01_0400_0500_00_cld', '$ev_town8_0100_0160_blt_0', '$ev_town8_0710_0010_blt_1', '$CORLE_QST_05_0900_0600_00_blt', '$tk_slu5b_40_5910_0030_6m10_0', '$en_Rufus_Standard', '$name_ruf', '$C2510_MAIN_1500_0510_00_hjo', '$C2510_MAIN_2800_0700_00_red', '$C3340_MAIN_0500_0100_00_set', '$C3340_MAIN_0500_0110_00_set', '$tk_slum7_6623_0020_dh20_0', '$ev_mako5_8010_0140_blt_0']
# Preserve raw rows. Performance fragments below are manually evaluated, not normalized exact-match evidence.
official=[r for r in refs if r['id'] in set(refids) or 'C3230_MAIN_1770_' in r['id'] or 'C3230_MAIN_0800_0100' in r['id'] or r['id']=='$tk_slum7_8060_0010_mbn_0']
lookup={r['id']:r for r in official}
def byid(frag):
 rs=[r for r in official if frag in r['id']];assert rs,frag;return rs
R040=byid('1770_0400')[0];R070=byid('1770_0700')[0];R080=byid('1770_0800')[0];R081=byid('1770_0810')[0];R110=byid('1770_1100')[0];R120=byid('1770_1200')[0]
quote_evidence=[
 {'string_id':202,'source_utterance':'どうしても行くの?','reference_ids':[r['id'] for r in official if any(t in r['id'] for t in ['1770_0400','1770_0500','1770_0600'])],'pairs':[{'source_japanese':'どうしても行くの?','modern_japanese':R040['jp_text'],'official_korean':R040['kr_text'],'proposed_korean':'꼭 가야 해?','raw_equal':False,'difference':'ASCII ?와 전각？ 및 인용용 겹낫표만 다름. 실제 어휘·조사·종결은 같음.'}],'role_context':'원작 시드가 회상하는 여주인공이 떠나려는 연인에게 묻는 말 / 리버스 루자가 알프리드에게 같은 이별 질문. 역 배우의 실제 정체와 극중 역할을 구별.'},
 {'string_id':204,'source_utterance':'約束だから。\n 大好きな人たちが待ってるんだ','reference_ids':[R070['id']],'pairs':[{'source_japanese':'約束だから。','modern_japanese':None,'official_korean':None,'proposed_korean':'약속했으니까.','raw_equal':False,'difference':'리버스 이 구간에 없는 원작의 실제 첫 문장. 삭제하거나 후대의 다른 약속 문장으로 대체하지 않음.'},{'source_japanese':'大好きな人たちが待ってるんだ','modern_japanese':R070['jp_text'],'official_korean':R070['kr_text'],'proposed_korean':'사랑하는 사람들이 기다리고 있어','raw_equal':True,'difference':'공백·부호 정규화 없는 원시 부분 문구가 글자 단위로 완전히 같음.'}],'role_context':'떠나는 남자 연인의 설명. 현대 공연의 실재 문구와 같은 둘째 문장만 정식 한국어 사용.'},
 {'string_id':205,'source_utterance':'…………わからない。\n わからないけど……でも、絶対に死なないで','reference_ids':[r['id'] for r in official if any(t in r['id'] for t in ['1770_0800','1770_0810','1770_0900','1770_0910','1770_1000','1770_1010'])],'pairs':[{'source_japanese':'…………わからない。','modern_japanese':'わからない','modern_row_raw':R080['jp_text'],'official_korean':'난 잘 모르겠어','proposed_korean':'…………난 잘 모르겠어.','raw_equal':False,'difference':'첫 조각에 원작의 긴 침묵과 마침표 추가. 리버스 첫 <br> 앞 조각의 한국어를 그대로 사용.'},{'source_japanese':'わからないけど……でも、','modern_japanese':'わからないけど……でも','modern_row_raw':R080['jp_text'],'official_korean':'모르겠지만…… 그래도','proposed_korean':'모르겠지만…… 그래도,','raw_equal':False,'difference':'둘째 조각의 실제 어휘는 같고 원작 뒤 쉼표만 복원. 리버스는 다음 별도 행 앞에서 끊음.'},{'source_japanese':'絶対に死なないで','modern_japanese':R081['jp_text'],'official_korean':R081['kr_text'],'proposed_korean':'절대로 죽지 마','raw_equal':False,'difference':'絶対に 뒤 표시용 전각 공백 한 칸. 원작의 한 문장을 리버스 두 행으로 분할. 실제 어휘·조사·부정·명령은 같음.'}],'role_context':'떠나는 연인의 안부를 바라는 여주인공. 세 배우의 루자 대사를 각각 읽고 같은 한국어임을 확인.'},
 {'string_id':206,'source_utterance':'もちろん……ここに帰ってくるよ。\n 約束なんかなくても待っていてくれる\n 人がいること、俺は知ってるから','reference_ids':[R110['id'],R120['id']],'pairs':[{'source_japanese':'もちろん……ここに帰ってくるよ。','modern_japanese':R110['jp_text'],'official_korean':R110['kr_text'],'proposed_korean':'물론……여기로 돌아올 거야.','raw_equal':False,'difference':'원작 말줄임·마침표 / 현대 전각 공백. 정식 물론,의 쉼표는 원작 말줄임으로 복원하며 어휘와 어미는 그대로.'},{'source_japanese':'約束なんかなくても待っていてくれる\n 人がいること、俺は知ってるから','modern_japanese':R120['jp_text'],'official_korean':R120['kr_text'],'proposed_korean':'약속하지 않아도 기다려 주는\n 사람이 있다는 사실을, 나도 잘 아니까','raw_equal':False,'difference':'원작 LF·들여쓰기·쉼표와 현대 <br>·전각 공백의 위치만 다름. 실제 어휘가 같아 정식 한국어 나도까지 보존. 두 언어의 행별 대응은 어순 때문에 다르지만 완성 발화의 어휘·조사·어미는 공식과 일치.'}],'role_context':'돌아와 기다릴 사람이 있다는 남자 연인의 답. 원작의 귀환과 시드 개인의 이해를 분리. 후대 공연 전체의 동일 판본 확정은 아님.'}
]
assert P[202]['text']=='『꼭 가야 해?』'
assert P[204]['text']=='『약속했으니까.\n 사랑하는 사람들이 기다리고 있어』'
assert P[205]['text']=='『…………난 잘 모르겠어.\n 모르겠지만…… 그래도, 절대로 죽지 마』'
assert P[206]['text']=='『물론……여기로 돌아올 거야.\n 약속하지 않아도 기다려 주는\n 사람이 있다는 사실을, 나도 잘 아니까』'
checks={'direct_rows':193,'stats':dict(Counter('keep' if P[i]['text']==data[1][i]['korean'] else 'edit' for i in ids)),'ask_calls':[],'control_failures':[],'punctuation_failures':[],'margin_failures':[],'english_failures':[],'number_failures':[],'wave_failures':[],'width_warnings':[],'width_missing_metric_characters':[], 'acquisitions':0}
rows=[]
for i in ids:
 r=data[1][i];t=P[i]['text'];jp=r['japanese'];current={str(d):data[d][i]['korean'] for d in data}
 for key,fn in [('control_failures',tokens),('punctuation_failures',punct),('margin_failures',margins),('english_failures',latin)]:
  if fn(jp)!=fn(t):checks[key].append({'id':i,'source':fn(jp),'proposal':fn(t)})
 jpnumbers=jp.replace('壱番','1番') if i==60 else jp
 if re.findall(r'\d+',stripcodes(jpnumbers))!=re.findall(r'\d+',stripcodes(t)):checks['number_failures'].append(i)
 if jp.count('〜')!=t.count('〜'):checks['wave_failures'].append(i)
 assert all(data[d][i]['japanese']==jp and data[d][i]['japanese_hex']==r['japanese_hex'] and data[d][i]['original_references']==r['original_references'] for d in data),i
 assert all(not data[d][i]['unmapped_korean_glyphs'] for d in data),i
 asks=[dict(string_id=i,**x) for x in r.get('ask',[])];checks['ask_calls']+=asks
 windows=[x['width'] for x in r.get('patched_windows',[])]+[x[1][2] for x in r.get('reference_windows',[]) if x and x[1]];win=min(windows) if windows else 320;px=width(t)
 rowchecks=[]
 if px>win or (t!=r['korean'] and px>win-16):
  warning=dict(string_id=i,estimated_max_line_px=px,window_width=win);checks['width_warnings'].append(warning);rowchecks.append(f'폭 추정 {px}px / 현재 최소 창 {win}px: 문자열 확정·폭 맞춤 축약 보류. 사용자 화면 검수 필요.')
 if len(set(current.values()))>1:rowchecks.append('현재 한글이 디스크별로 다름. current_by_disc 원형 보존. 실제 화면 오류로 단정하지 않음.')
 if i in [76,85,174,175,193]:rowchecks.append('직접 확인한 정식 한국어가 없는 관련 용어가 포함됨: notes의 잠정 용어 근거 참조.')
 if i==60:rowchecks.append('壱番→1번: 한자 수사 1의 뜻을 유지하고 정식 마황로 호칭에 맞춘 표기 예외.')
 if i==188:rowchecks.append('둘째 페이지 여는「가 원문부터 없음. 새로 넣지 않음.')
 if i in [4,209]:rowchecks.append('일부러 어색한 초보 존대. 원문 코미디를 살린 초안이며 자연스러운 정상 존대로 평탄화하지 않음.')
 if i in [202,204,205,206]:rowchecks.append('LOVELESS 수동 문구 대조 확인. 전체 raw payload exact와 부분·부호·표시 차이 대응을 별도 기록.')
 applicable=[]
 for ref in official:
  if i in [199,201,202,203,204,205,206,207,208] and ('C3230_MAIN_' in ref['id']):
   if i in [202,204,205,206]:
    if ref['id'] in next(z for z in quote_evidence if z['string_id']==i)['reference_ids']:applicable.append(ref)
   elif i in [199,201] and '0800_0100' in ref['id']:applicable.append(ref)
  if i not in [202,204,205,206] and ref['id'] in refids and len(ref['jp_text'])>1 and ref['jp_text'] in jp:applicable.append(ref)
 term_reference_ids={'ハイウインド':['$C2210_MAIN_0500_0200_00_cld','$C2210_MAIN_0500_0300_00_cld'],'ルーファウス':['$name_ruf'],'ウェポン':['$C2510_MAIN_2800_0700_00_red'],'メテオ':['$C3340_MAIN_0500_0100_00_set'],'ブーゲンハーゲン':['$C2910_MAIN_2400_0100_00_cld'],'ブーゲン':['$C2910_MAIN_2400_0100_00_cld'],'コスモキャニオン':['$C2910_MAIN_0600_0100_00_red','$C2910_MAIN_0900_0600_00_mma'],'ガスト':['$C1910_MAIN_6700_0200_00_sep'],'ヒュージマテリア':['$C2210_MAIN_0800_1200_00_rgs'],'海底魔晄炉':['$JNONT_NPC_10_0100_5000_00_skm'],'ミッドガル':['$menu_Loading_Location_Midgal_Title'],'エルミナ':['$name_elm'],'マリン':['$ev_slum7_0080_0055_tif_0'],'ナナキ':['$GRASE_QST_04_0500_0400_00_cld'],'セト':['$C2910_MAIN_7700_3100_00_red'],'リミットブレイク':['$menu_Tutorial_Btl_0090_01']}
 for term,rids in term_reference_ids.items():
  if term in jp:
   applicable.extend(ref for ref in official if ref['id'] in rids and ref not in applicable)
 if i in [61,94,95]:
  applicable.extend(ref for ref in official if ref['id'] in ['$ev_town8_0100_0160_blt_0','$CORLE_QST_05_0900_0600_00_blt'] and ref not in applicable)
  rowchecks.append('바레트 현대 대사는 대의/개인 동기·말투 참고. 실제 일본어와 사건이 달라 동일 문구 이식 근거가 아님.')
 rows.append(dict(field='FSHIP_25.DAT',discs=[1,2,3],string_id=i,japanese=jp,japanese_hex=r['japanese_hex'],original_references=r['original_references'],current_basis_disc=1,current=current['1'],current_by_disc=current,current_hex_by_disc={str(d):data[d][i]['patched_hex'] for d in data},current_windows_by_disc={str(d):data[d][i]['patched_windows'] for d in data},current_references_by_disc={str(d):data[d][i]['patched_references'] for d in data},text=t,reason=P[i]['reason'],checks=rowchecks,controls=r['control_bytes'],ask=r['ask'],official_reference_rows=applicable,reading_evidence=prefix+'evidence.json',status='draft',speaker_review_held=False,final_wording_held=bool(rowchecks and any('폭 추정' in q for q in rowchecks)),apply=False))
checks['raw_lf_failures']=[r['string_id'] for r in rows if r['japanese'].count('\n')!=r['text'].count('\n')]
checks['hard_width_warning_count']=sum(z['estimated_max_line_px']>z['window_width'] for z in checks['width_warnings'])
checks['ask_row_count']=len({r['string_id'] for r in checks['ask_calls']});checks['ask_call_count']=len(checks['ask_calls']);checks['source_all3_JP_hex_refs_equal']=True
checks['current_text_variant_ids']=[i for i in ids if len({data[d][i]['korean'] for d in data})>1]
checks['same_current_text_but_hex_variant_ids']=[i for i in ids if len({data[d][i]['korean'] for d in data})==1 and len({data[d][i]['patched_hex'] for d in data})>1]
checks['width_missing_metric_characters']=sorted(set(c for r in rows for c in stripcodes(r['text']) if c not in widths and c not in '\n'))
checks['number_language_exceptions']=[{'id':60,'source':'壱番','proposal':'1번','numeric_value':1,'reason':'일본어 한자 숫자와 한국어 정식 시설 호칭의 표기 차이.'}]
checks['source_cache_hashes_match_assignment']={n:hashfile(w/n)==h for n,h in assignment['cache_hashes'].items()};assert all(checks['source_cache_hashes_match_assignment'].values())
shared=load('parallel-174-highwind-main-suggestions.json');sharedidx={(r['field'],r['string_id']):r for r in shared};cross=[]
for i,field,sid in [(0,'FSHIP_1.DAT',0),(110,'FSHIP_2.DAT',12),(111,'FSHIP_2.DAT',14),(112,'FSHIP_2.DAT',15),(113,'FSHIP_2.DAT',16)]:
 q=sharedidx[field,sid];cross.append({'own_id':i,'other_field':field,'other_id':sid,'raw_japanese_equal':data[1][i]['japanese']==q['japanese'],'korean_equal':P[i]['text']==q['text']})
assert all(r['raw_japanese_equal'] and r['korean_equal'] for r in cross)
script=load('highwind-event-scripts-disc1-174.json')['FSHIP_25.DAT'];scriptlines=script.splitlines();excerpts={}
for i in [4,13,14,15,58,59,60,62,63,67,68,69,85,86,90,91,92,94,95,99,104,128,129,130,131,132,137,138,139,140,174,188,199,200,201,202,203,204,205,206,207,208]:
 snippets=[]
 for ref in data[1][i]['original_references']:
  off=ref['script_offset'][2:].lower();idx=next((k for k,l in enumerate(scriptlines) if l.lower().startswith(off+':')),None)
  if idx is not None:snippets.append({'ref':ref,'surrounding_disassembly':'\n'.join(scriptlines[max(0,idx-7):idx+9])})
 excerpts[str(i)]=snippets
allstored=set(data[1]);unread=sorted(allstored-set(ids));top={str(d):load(f'highwind-topology-disc{d}-174.json')['FSHIP_25.DAT'] for d in data}
# Whole payload candidate search is only candidate generation, never an event/semantic identity claim.
body=lambda t:re.sub(r'^\{[^{}]*\}\n','',t).removeprefix('「').removesuffix('」')
rawmatches=[]
for i in ids:
 b=body(data[1][i]['japanese'])
 rs=[r for r in refs if r['jp_text']==b and re.search('[가-힣]',r['kr_text'])]
 if rs:rawmatches.append({'id':i,'raw_body':b,'candidates':rs,'decision':'0은 같은 비공정 명칭. 37은 다른 사건의 일반 문구로 장면 동일성 없음.'})
evidence={'task':'176 / FSHIP_25.DAT 독점 193 원본 참조 ID','read_ids':ids,'stored_slots':len(allstored),'excluded_unread_slots':unread,'unread_count':len(unread),'all193_JP_and_D1_current_read':True,'D2_D3_current_variant_groups_read':True,'all193_final_proposals_and_reasons_reread':True,'source_current_triplet_provenance':top,'readonly_cache_sha256':{n:hashfile(w/n) for n in assignment['cache_hashes']},'modern_reference_files':{'paths':{ed:str(refsroot/(ed+'.csv')) for ed in refcounts},'records_scanned':refcounts,'sha256':refhash,'all_records_literary_read':False,'raw_selected_rows_read':official},'whole_body_raw_candidates':rawmatches,'LOVELESS_manual_correspondences':quote_evidence,'same_JP_cross174':cross,'cross174_file_sha256':hashfile(w/'parallel-174-highwind-main-suggestions.json'),'cross174_partial_cases':[{'own_id':115,'other':'FSHIP_2.DAT/18','same_first_page':True,'korean_first_page_equal':P[115]['text'].split('{NEW}')[0]==sharedidx['FSHIP_2.DAT',18]['text'].split('{NEW}')[0]},{'own_id':104,'other':'FSHIP_2.DAT/4','difference':'声をかけて/声、かけて 및 ?/!?의 실제 차이를 기록. 같은 핵심 말을 정렬.'},{'own_id':108,'other':'FSHIP_2.DAT/10','difference':'帰ってきて/来て와 なんなのだ/なんだ 실제 차이를 기록.'},{'own_id':117,'other':'FSHIP_2.DAT/20,21','difference':'같은 귀환 사건. とこ/ところ·持ってかれる/持っていかれる·LF/! 차이를 보존하며 실제 같은 핵심 한국어 정렬.'}],'script_read_scope':{'whole_disassembly_chars':len(script),'whole_disassembly_human_read':False,'read_selected_reference_surroundings':excerpts,'state_variables_completely_semantically_decoded':False},'web_sources_read':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','scope':'공식 원작 개요 및 인물 소개. 본문 대사를 대신하는 근거가 아니라 원작 인물 동기 정합성 확인.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/caitsith.html','scope':'현대판 캐트시 기계 몸·화술·정보망. 원작에 없는 생명/백업 설정을 대사에 넣지 않음.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/barret.html','scope':'현대판 별·마린을 위한 목적. 폭파의 후대 사건 변경을 원작 책임 논쟁에 넣지 않음.'}],'not_obtained':['CC 정식 한국어 LOVELESS 인용 전문','홀리·루크레치아·대공동 직접 공식 한국어 행','실제 화면 자산·게임 구동·확정 인코딩 검사'],'publication_basis_check':{'basis_output':173,'inventory_sha256':hashfile(w/'whole-field-remaining-inventory-173.json'),'all193_unpublished_in_basis173':set(ids).issubset(load('whole-field-remaining-inventory-173.json')['remaining_ids_by_map']['FSHIP_25.DAT'])},'width_user_notice':{'id':206,'estimated_px':224,'existing_window_px':210,'root_reported_user_notified':True,'wording_or_line_or_window_change_approved':False,'action':'정식 문구와 원문 줄/기존 창을 유지하고 사용자 표시 검수 보류로 남김.'},'no_build_or_game_execution':True,'apply':False}
put('suggestions.json',rows);put('official-references.json',official);put('evidence.json',evidence);put('checks.json',checks)
print(json.dumps({'rows':len(rows),'stats':checks['stats'],'failures':{k:v for k,v in checks.items() if k.endswith('failures')},'ask_rows':checks['ask_row_count'],'ask_calls':checks['ask_call_count'],'current_variants':len(checks['current_text_variant_ids']),'same_text_hex_variants':len(checks['same_current_text_but_hex_variant_ids']),'width_warnings':len(checks['width_warnings']),'metric_missing':checks['width_missing_metric_characters'],'official_rows':len(official),'unread':unread,'shared174':cross},ensure_ascii=False,indent=2))
