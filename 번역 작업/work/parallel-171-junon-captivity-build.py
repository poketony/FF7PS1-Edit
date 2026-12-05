from pathlib import Path
import json,re,csv,copy,sys
from collections import Counter,defaultdict
from hashlib import sha256
w=Path('work');pre='parallel-171-junon-captivity-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/(pre+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
D=[L(pre+f'extraction-disc{d}.json')for d in(1,2,3)];names=list(D[0]);sel=L('whole-field-remaining-inventory-161.json')['remaining_ids_by_map'];selection={m:sel[m]for m in names};keys={(m,i)for m in names for i in selection[m]};assert len(keys)==114
cache_files=[pre+f'{kind}-disc{d}.json'for d in(1,2,3)for kind in['extraction','topology','scripts']];before={n:sha256((w/n).read_bytes()).hexdigest()for n in cache_files}
refs_all=[];counts={};csvhash={}
for ed in['Remake','Rebirth']:
 path=pipeline/f'원본자료/리메이크-리버스/{ed}.csv';csvhash[str(path)]=sha256(path.read_bytes()).hexdigest()
 with path.open(encoding='utf-8-sig',newline='')as f:
  rr=list(csv.DictReader(f));counts[ed]=len(rr)
 for i,r in enumerate(rr,2):refs_all.append({'edition':ed,'csv_row':i,**r})
ids={'$menu_Loading_Character_Heidegger_Title','$name_hyd','$en__Scarlet_Standard','$name_scr','$en_Rufus_Standard','$name_ruf','$Item_M_MAG_011','$C2210_MAIN_5500_1400_00_mfa','$C2510_MAIN_2800_0700_00_red','$C3340_MAIN_0500_0100_00_set','$C3340_MAIN_0500_0110_00_set','$C2710_MAIN_6100_0300_00_scr','$C2710_MAIN_5900_0600_00_scr','$ev_psbl0_0430_0280_scr_0','$pv_psbl0_1300_0030_scr_0','$C2510_MAIN_1500_1800_00_scr','$ev_tnnl4_0240_0030_hyd_0','$tk_mako5_10_8170_0010_hyd_0','$ev_sbil0_7750_0010_hyd_0','$C2210_MAIN_5800_0200_00_hyd','$C3230_MAIN_6250_0900_00_ruf','$C3110_MAIN_5200_0500_00_cat','$C3340_MAIN_1200_1910_00_cat','$pv_pslm7_0625_0040_snn_0'}
refs=[r for r in refs_all if r['id']in ids and r['kr_text']];assert len(refs)==24;rix={(r['edition'],r['id']):r for r in refs}
ref_for=defaultdict(list)
for m,i in keys:
 if any('ハイデッカー'in r['japanese']for r in D[0][m]if r['string_id']==i):ref_for[m,i]+=[r for r in refs if r['id']in['$menu_Loading_Character_Heidegger_Title','$name_hyd']]
 if any('スカーレット'in r['japanese']for r in D[0][m]if r['string_id']==i):ref_for[m,i]+=[r for r in refs if r['id']=='$name_scr']
 if any('ルーファウス'in r['japanese']for r in D[0][m]if r['string_id']==i):ref_for[m,i]+=[r for r in refs if r['id']=='$name_ruf']
for i in[222,223,232]:ref_for['JUNBIN22.DAT',i]+=[r for r in refs if r['id']=='$C2210_MAIN_5500_1400_00_mfa']
for i,rsids in {96:['$Item_M_MAG_011'],102:['$C2510_MAIN_2800_0700_00_red'],108:['$C2510_MAIN_2800_0700_00_red'],115:['$C2510_MAIN_2800_0700_00_red'],129:['$C3340_MAIN_0500_0100_00_set'],140:['$C3340_MAIN_0500_0100_00_set']}.items():ref_for['JUNBIN3.DAT',i]+=[r for r in refs if r['id']in rsids]
for i,rsids in {155:['$pv_pslm7_0625_0040_snn_0'],156:['$C2710_MAIN_6100_0300_00_scr'],177:['$C2710_MAIN_5900_0600_00_scr','$C2710_MAIN_6100_0300_00_scr'],188:['$C3110_MAIN_5200_0500_00_cat'],190:['$C3340_MAIN_1200_1910_00_cat','$C3110_MAIN_5200_0500_00_cat'],195:['$C3110_MAIN_5200_0500_00_cat']}.items():ref_for['JUNBIN4.DAT',i]+=[r for r in refs if r['id']in rsids]
plans={}
for line in(w/(pre+'plan.txt')).read_text(encoding='utf-8-sig').splitlines():
 key,text,reason=line.split('|',2);m,sid=key.rsplit('/',1);key=(m,int(sid));assert key not in plans;plans[key]=(text.replace('↵','\n'),reason)
assert set(plans)==keys
prior=set()
for f in w.glob('events-batch-*-proposals.json'):
 data=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(data,list):prior|={(r.get('field'),r.get('string_id'))for r in data if isinstance(r,dict)}
assert not keys&prior
punc=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
rows=[];stats=Counter();variants=[];hexonly=[];warnings=[];exact=[];asks=[]
for m,ids0 in selection.items():
 for i in ids0:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,why=plans[m,i];checks=[]
  assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert r['original_references']
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  assert tokens(jp)==tokens(ko)and punc(jp)==punc(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'form',punc(jp),punc(ko))
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  assert jp.count('〜')==ko.count('〜'),(m,i,'waves')
  expressive=jp
  for word in['ハイデッカー','スカーレット','ルーファウス','セーブポイント','セーブ','メニュー','ゲーム','クレーター','ガスルーム','ワンパターン','モンスター']:expressive=expressive.replace(word,'')
  assert expressive.count('ー')==ko.count('ー'),(m,i,'expressive long',expressive.count('ー'),ko.count('ー'))
  matched=[q for q in refs_all if q['jp_text']==jp];closed=re.findall(r'「([^」]*)」',jp)
  for body in closed:
   matched +=[q for q in refs_all if q['jp_text']==body]
  if matched:exact.append({'field':m,'string_id':i,'rows':matched})
  currents={d:v['korean']for d,v in by.items()};hexes={d:v['patched_hex']for d,v in by.items()}
  if len(set(currents.values()))>1:variants.append([m,i]);checks.append('현재 해독문이 디스크별로 달라 current_by_disc에 각각 보존. 실기 오류로 확정하지 않음.')
  elif len(set(hexes.values()))>1:hexonly.append([m,i]);checks.append('현재 한글은 같지만 디스크별 hex가 다름. 문구와 바이트 동일성을 구별.')
  for ask in r['ask']:asks.append({'field':m,'string_id':i,**ask})
  if(m,i)==('JUNBIN4.DAT',156):checks.append('원문 キャハハハハハ! / Rebirth キャハハハハハ！:문구는 같고 느낌표 전각만 다르다. 주논/곤가가 별개사건. 정식 웃음 어휘 꺄하하하하하!를 참고하고 원래 반각! 유지.')
  if(m,i)==('JUNBIN4.DAT',177):checks.append('원문 キャ+ハ4의 웃음으로156의 キャ+ハ5보다 한 박자 짧다. 공식 참조의 다른 웃음 길이를 강제하지 않음.')
  if(m,i)==('JUNBIN3.DAT',140):checks.append('おはらいばこの主語는 이 줄에서 명시되지 않음. 클라우드/분신의 이용 가치라는 문맥 읽기이며 새 주어 삽입 없음.')
  if(m,i)in[('JUNBIN4.DAT',178),('JUNBIN5.DAT',173)]:checks.append('원문 의도 반복과 공백/버튼 배열을 유지. 반복 종결을 피하라는 기준으로 원문 반복을 지우지 않음.')
  win0=[x['width']for v in by.values()for x in v['patched_windows']]or[x[1][2]for v in by.values()for x in v['reference_windows']if x];win=min(win0,default=320);px=width(ko);oldpx=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warnings.append([m,i,px,win,oldpx]);checks.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 표현·조사·줄·창은 폭 때문에 바꾸지 않았고 실제 화면 미검수.')
  stats['keep'if ko==r['korean']else'edit']+=1
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':currents,'current_hex_by_disc':hexes,'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':why,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':ref_for[m,i],'status':'draft','final_wording_held':False,'apply':False})
assert len(rows)==114 and not asks and not exact
idx={(r['field'],r['string_id']):r for r in rows};assert idx['JUNBIN22.DAT',224]['text'].count('ー')==17 and idx['JUNBIN4.DAT',185]['text'].count('ー')==3 and idx['JUNBIN5.DAT',176]['text'].count('ー')==5
assert idx['JUNBIN4.DAT',156]['text'].split('!')[0].count('하')==5 and idx['JUNBIN4.DAT',177]['text'].split('\n')[-1].count('하')==4
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in before.items())and all(sha256(Path(n).read_bytes()).hexdigest()==h for n,h in csvhash.items())
manifest={}
for m,rs in D[0].items():
 valid=[r['string_id']for r in rs if r['original_slot_exists']];assert len(valid)==len(rs);manifest[m]={'valid_original_slots':valid,'JP_and_current_all3_read':selection[m],'unread_stored_slots':sorted(set(valid)-set(selection[m]))}
scripts=L(pre+'scripts-disc1.json');context={}
for m,sids in{'JUNBIN3.DAT':[63,69,81,137,139,140,145,146],'JUNBIN4.DAT':[150,154,183,184,188,190,195,200],'JUNBIN5.DAT':[160,163,164,165,170,171,172,173,174,175,176]}.items():
 lines=scripts[m].splitlines();context[m]={}
 for i in sids:
  rr=idx[m,i];item={'refs':rr['original_references'],'excerpts':[]}
  for ref in rr['original_references'][:1]:
   off=ref['script_offset'][2:].lower()
   for j,t in enumerate(lines):
    if t.lower().startswith(off+':'):item['excerpts'].append('\n'.join(lines[max(0,j-4):j+5]))
  context[m][i]=item
checks={'rows':114,'fields':7,'stats':dict(stats),'ASK_calls':0,'acquisition':0,'original_JP_hex_refs_all3_equal':True,'current_text_variants':variants,'current_same_decoded_hex_variants':hexonly,'current_unmapped_glyphs':0,'source_controls_LF_NEW_names_colors_buttons_English_numbers_leading_trailing_structural_spaces_punctuation_waves_expressive_long_marks_preserved':True,'ordinary_Korean_sentence_internal_spacing_distinguished_from_structural_spaces':[['JUNBIN22.DAT',229],['JUNBIN22.DAT',236],['JUNBIN22.DAT',238],['JUNBIN4.DAT',178],['JUNBIN4.DAT',179]],'parent_review_applied':['221대포로수단조사','219공격해도되겠습니까상관허가','229236숫자단위앞공백','238178179독립문장공백','69자기정정말투'],'source45_47_fragment_echo_and_63_69_self_correction_preserved':True,'Scarlet_source_laugh_lengths5_and4_preserved':True,'same_event_full_utterance_transplants':0,'exact_whole_or_closed_speech_candidates':exact,'official_reference_rows':len(refs),'width_warnings':warnings,'width_over_count':sum(z[2]>z[3]for z in warnings),'proposed_encoding_checked':False,'runtime_checked':False,'full_human_JP_and_current114_read':True,'stored_total':sum(map(len,D[0].values())),'stored_unread':sum(map(len,D[0].values()))-114,'source_cache_hashes_unchanged':before,'reference_CSV_hashes_unchanged':csvhash,'existing_published_overlap':0,'apply':False,'no_build_or_execution':True}
evidence={'selection':selection,'read_manifest_by_map':manifest,'reference_table_rows':counts,'official_rows':refs,'official_Heidegger_two_direct_rows':[r for r in refs if r['id']in['$menu_Loading_Character_Heidegger_Title','$name_hyd']],'source_cache_hashes':before,'reference_csv_sha256':csvhash,'source_index_sha256':sha256((pipeline/'검수·보관/Text-Review/field-lines.jsonl').read_bytes()).hexdigest(),'script_context':context,'speaker_warning':'호출 엔트리와 실제 화자를 같다고 보지 않음. JUNBIN5/164는ti/13에서MES되어도원문헤더스칼렛유지. 무기명포격/병사/경보에새화자헤더없음.','source_and_modern_links':{'Scarlet_laugh156':{'original':'キャハハハハハ!','modern':'キャハハハハハ！','modern_id':'$C2710_MAIN_6100_0300_00_scr','difference':'느낌표전각만차이.같은시그니처/같은발화길이,사건은원작주논/현대곤가가로다름.','KO':'꺄하하하하하!','full_same_event_transplant':False},'Junon_cannon':{'original':'キャノン砲','modern':'魔晄キャノン砲','modern_id':'$C2210_MAIN_5500_1400_00_mfa','KO':'캐넌포','difference':'같은주논무기이지만현대마황수식과원작웨폰포격사건을구별.같은전체JP이름원시일치아님.'},'AirBuster_public_execution':{'modern_id':'$menu_EnemyBookText_EB0002_00_AirBuster_Standard','difference':'기업의공개처형이라는연결은있지만원작후기주논처형과다른사건.직접대사복사근거아님.'}},'narrative_reading':{'Barret':'63의안심을69에서본인이거둔다.116의루퍼스인정을146에서취소한다.자기모순과배려의서투름을살리고무지한사실을전지적해설로바꾸지않는다.','Tifa':'눈부심·허기로클라우드질문을피하다무섭다고말한다.살아있기를바라는마음은확인된생존정보가아니다.가스실에서는타인의구조기다림과함께스스로판단하고손발을움직인다.','Scarlet':'기자에게과장된응대/카메라유도,포로에게반말위협,희생양논리와대중의잔혹한취향주장을분리.그녀의평가를작품이보증한객관판정으로만들지않는다.','Rufus':'위기대응에유능함을보여도그가포로를쓸모와공개처형역할로평가하는태도가사라지지않는다.','Cait':'신라소속이라는의심을넘어사형반대/개인적싫음/구조행동을직접말한다.임의로순수희생의영웅이나완전배신자로단정하지않는다.'},'primary_web_context':[{'url':'https://www.jp.square-enix.com/ffvii_remake/character/scarlet.html','read':'병기개발책임과능력/외양의공식소개.원작가스실의사실을현대설정으로수정하는근거아님.'},{'url':'https://www.jp.square-enix.com/ffvii_remake/character/heidegger.html','read':'부하에게엄격하고목적에희생을꺼리지않는공식소개.원작포격발화의상관/부하말투참고.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/caitsith.html','read':'가벼운말재주와독자정보망.로봇의영혼/의식전송을증명하지않음.'}],'excluded_web_results':'검색에나온미검증미래제목Revelation관련결과및팬공략은채택하지않음.','official_terms_not_extended_without_basis':True,'new_translation_coverage_unpublished':0,'no_existing_output_or_shared_ledger_written':True,'apply':False,'no_build_or_execution':True}
for n,o in[('suggestions.json',rows),('checks.json',checks),('evidence.json',evidence),('official-references.json',refs)]:save(n,o)
print('171 draft',len(rows),dict(stats),'stored',checks['stored_total'],'unread',checks['stored_unread'],'variant',len(variants),'hexonly',len(hexonly),'width',len(warnings),checks['width_over_count'],'official',len(refs))
