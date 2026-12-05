from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
import json,re,csv,sys
w=Path('work');pre='parallel-186-midgar-late-'
L=lambda n:json.loads((w/(pre+n)).read_text(encoding='utf-8-sig'))
def save(n,o):(w/(pre+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assignment=w/'parallel-translation-assignments-185187.json';scope=json.loads(assignment.read_text(encoding='utf-8-sig'))['jobs']['186']['maps'];assert len(scope)==14 and sum(map(len,scope.values()))==195
D={d:L(f'disc{d}.json')for d in[1,2,3]};T={d:L(f'topology-disc{d}-186.json')for d in[1,2,3]};S={d:L(f'scripts-disc{d}-186.json')for d in[1,2,3]}
P={}
for l in(w/(pre+'plan.txt')).read_text(encoding='utf-8').splitlines():
 if l.startswith('['):f=l[1:-1]+'.DAT'
 elif l:
  i,t,n=l.split('|',2);k=f,int(i);assert k not in P;P[k]=(t.replace('↵','\n'),n)
assert set(P)=={(f,i)for f,ids in scope.items()for i in ids}
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import review,field_edits
from text.ff7tools import ff7text
h=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(h[h.index('font=read_glyph_source'):h.index('load=lambda n:')])
cachehash={str(p):sha256(p.read_bytes()).hexdigest()for d in[1,2,3]for p in[w/(pre+f'disc{d}.json'),w/(pre+f'topology-disc{d}-186.json'),w/(pre+f'scripts-disc{d}-186.json')]}
refbase=pipeline/'원본자료/리메이크-리버스';refs=[];refcounts={};refhash={}
for ed in['Remake','Rebirth']:
 p=refbase/(ed+'.csv');refhash[ed]=sha256(p.read_bytes()).hexdigest()
 with p.open(encoding='utf-8-sig',newline='')as f:rr=list(csv.DictReader(f))
 refcounts[ed]=len(rr);refs += [{'edition':ed,'csv_record':i+2,**r}for i,r in enumerate(rr)]
need={'$level_locationtitle_jp_040_010','$level_locationtitle_jp_140_010','$menu_Loading_Location_Midgal_Title','$en_ProudClod_Standard','$en_ProudClod_Plus','$item_elixir','$C2210_MAIN_0800_1200_00_rgs','$C1910_MAIN_7000_0800_00_sep','$CF_Materia_Buff_Barrier','$ev_mako5_0110_0040_hyd_0','$ev_mako5_0110_0050_hyd_0','$C2710_MAIN_5900_0600_00_scr','$ev_psbl0_0310_0140_scr_0','$ev_sbil0_2720_0070_hjo_0','$ev_sbil0_2470_0320_hjo_1','$ev_slum7_8010_0030_ren_0','$ba_slu5b_10_5010_1010_0010_ren_0','$ev_slu5b_8020_0020_ren_0','$ba_slu5b_5020_2010_0020_lud_0','$C2110_MAIN_1600_0600_00_lud','$ev_sbil0_8250_0015_ruf_0','$pv_sbil0_1545_0020_rpro_0','$C2710_MAIN_0100_0400_00_riv','$C2110_MAIN_1600_2000_00_lud','$C2210_MAIN_4220_2000_00_snk','$C2410_MAIN_6300_0400_00_jny'}
selected=[r for r in refs if r['id']in need and r['kr_text']and not r['kr_text'].startswith('$')];refkeys={r['id']:r for r in selected};assert set(refkeys)==need,(need-set(refkeys))
prior=[];prior_coords=set();prior_by_jp=defaultdict(list)
for p in w.glob('events-batch-*-proposals.json'):
 a=json.loads(p.read_text(encoding='utf-8-sig'))
 if isinstance(a,list):
  for r in a:
   if isinstance(r,dict)and'japanese'in r:
    prior_coords.add((r.get('field'),r.get('string_id')));prior_by_jp[r['japanese']].append({'source':p.name,'field':r.get('field'),'string_id':r.get('string_id'),'text':r.get('text')})
assert not set(P)&prior_coords
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
renofolds={71,77,83,85,87,90,92}
lexical_longs=sorted(['セーブポイント','セーブ','メニュー','ゲーム','ルーファウス','リーブ','ハイデッカー','スカーレット','イリーナ','ルード','タークス','シスター・レイ','セフィロス・コピー','エネルギー','クレーター','ヒュージマテリア','コンドルフォート','ラストエリクサー','エリクサー','ミスティール','スターライトホン','ガードアップ','パワーアップ','オペレーター'],key=len,reverse=True)
provisional_items=['ミスティール','マキシマムレイ','エイジスの腕輪','スターライトホン','ミッシングスコア','Wアイテム','マジックアップ','マインドアップ','パワーアップ','ガードアップ','ラストエリクサー']
# Exact original slot checks for cache-omitted slots; not additional prose coverage.
empty=[];header_sum=0
for disc in[1,2,3]:
 with image_path(pipeline.parent/'OriginalROM-JP',disc).open('rb')as j,image_path(pipeline.parent/'OriginalROM',disc).open('rb')as k:
  jd=Disc(j);kd=PatchedDisc(k,(pipeline.parent/RELEASE/f'FF7-Korean-Revision-Disc{disc}.ppf').read_bytes())
  for f,ids in scope.items():
   cached={r['string_id']for r in D[disc][f]};missing=set(range(T[disc][f]['original_string_count']))-cached
   if disc==1:header_sum+=T[disc][f]['original_string_count']
   if not missing:continue
   jo=review.read_field(jd.file('FIELD',f)[1]);ko=review.read_field(kd.file('FIELD',f)[1])
   for i in sorted(missing):
    assert jo.strings[i]==[] and ko.strings[i]==[],(disc,f,i)
    empty.append({'disc':disc,'field':f,'string_id':i,'source_tokens':[],'current_tokens':[],'references':[],'classification':'valid empty unreferenced slot omitted by review cache','new_translation_coverage':0})
rows=[];stats=Counter();var=[];v23=[];hexvar=[];unmapped=[];asks=[];acqs=[];warn=[];rawexact=[];norm=[];exceptions=[];held=[];priorlinks=[]
for f,ids in scope.items():
 for i in ids:
  B={str(d):next(r for r in D[d][f]if r['string_id']==i)for d in[1,2,3]};r=B['1'];jp=r['japanese'];ko,reason=P[f,i];current=B['2']['korean']
  for name in['japanese','japanese_hex','original_references']:assert len({json.dumps(b[name],sort_keys=True,ensure_ascii=False)for b in B.values()})==1,(f,i,name)
  assert not any(b['unmapped_korean_glyphs']for b in B.values()),(f,i)
  basis=jp;ex=[]
  if f=='MD8BRDG2.DAT'and i in[108,109]:assert'プラウド・クラッド'in basis;basis=basis.replace('プラウド・クラッド','プラウドクラッド');ex.append('공식 기본명 프라우드 클래드의 공백: 원문 이름 중점1개를 KR공백으로 옮김. 영호기와 다른 원작 개체에 접미 미삽입.')
  if f=='CANON_2.DAT'and i==136:assert'ジェノバ・プロジェクト'in basis;basis=basis.replace('ジェノバ・プロジェクト','ジェノバプロジェクト');ex.append('동일 프로젝트의 공식 제노바 프로젝트 공백 표기. 해당 Rebirth 화자의 가스트/기원 해석은 옮기지 않음.')
  if f=='TUNNEL_6.DAT'and i in renofolds:assert basis.count('、と')==1;basis=basis.replace('、と','と');ex.append('레노 と앞 마지막쉼표1개를 한국어 인용어미/자연한 말끝에 흡수. 147 및 본체192와 같은 원칙; 다른 쉼·부호·LF 보존.')
  if ex:exceptions.append({'field':f,'string_id':i,'basis':ex})
  assert tokens(jp)==tokens(ko),(f,i,'tokens');assert punct(basis)==punct(ko),(f,i,'punct',punct(basis),punct(ko));assert latin(jp)==latin(ko),(f,i,'English');assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(f,i,'digits');assert jp.count('〜')==ko.count('〜'),(f,i,'waves')
  body=jp
  for word in lexical_longs:body=body.replace(word,'')
  assert body.count('ー')==ko.count('ー'),(f,i,'expressive longs',body,ko)
  for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(f,i,'edge whitespace')
  if f=='BLIN66_6.DAT'and i==1:assert jp.endswith('      」')and ko.endswith('      」')
  if len({b['korean']for b in B.values()})>1:var.append([f,i])
  elif len({b['patched_hex']for b in B.values()})>1:hexvar.append([f,i])
  if B['2']['korean']!=B['3']['korean']:v23.append([f,i])
  checks=list(ex);refs_for=[]
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;lo,hi=raw[4:6];count=hi-lo+1
   pages=[t.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for t in[jp,ko]]
   assert all(len(p)>=hi+1 for p in pages)
   assert [len(x)-len(x.lstrip(' '))for x in pages[0][lo:hi+1]]==[len(x)-len(x.lstrip(' '))for x in pages[1][lo:hi+1]]
   asks.append({'field':f,'string_id':i,**ask,'choice_rows_zero_based':[lo,hi],'choice_count':count});checks.append('ASK '+ask['bytes']+'; 싸움/비전투 보기 순서와4칸 유지.')
  if '手にいれた'in jp:assert'손에 넣었다!'in ko;acqs.append([f,i])
  if 'ミッドガル'in jp:refs_for+=['$menu_Loading_Location_Midgal_Title']
  if '神羅ビル'in jp:refs_for+=['$level_locationtitle_jp_140_010']
  if jp=='螺旋トンネル':refs_for+=['$level_locationtitle_jp_040_010']
  if 'プラウド・クラッド'in jp:refs_for+=['$en_ProudClod_Standard','$en_ProudClod_Plus']
  if 'ヒュージマテリア'in jp:refs_for+=['$C2210_MAIN_0800_1200_00_rgs']
  if 'ジェノバ・プロジェクト'in jp:refs_for+=['$C1910_MAIN_7000_0800_00_sep']
  if 'バリア'in jp:refs_for+=['$CF_Materia_Buff_Barrier'];checks.append('バリア→배리어 어휘만 참고. 마법 마테리아와 대공동 장벽을 동일 개체라 하지 않음.')
  if 'エリクサー'in jp and'ラストエリクサー'not in jp:refs_for+=['$item_elixir']
  if 'ハイデッカー'in jp or('ガハハ'in jp):refs_for+=['$ev_mako5_0110_0040_hyd_0','$ev_mako5_0110_0050_hyd_0']
  if 'スカーレット'in jp or'キャハハ'in jp:refs_for+=['$C2710_MAIN_5900_0600_00_scr','$ev_psbl0_0310_0140_scr_0']
  if jp.startswith('宝条\n'):refs_for+=['$ev_sbil0_2720_0070_hjo_0','$ev_sbil0_2470_0320_hjo_1']
  if jp.startswith('レノ\n'):refs_for+=['$ev_slum7_8010_0030_ren_0','$ba_slu5b_10_5010_1010_0010_ren_0']
  if jp.startswith('ルード\n'):refs_for+=['$ba_slu5b_5020_2010_0020_lud_0','$C2110_MAIN_1600_0600_00_lud']
  if jp.startswith('ルーファウス\n'):refs_for+=['$ev_sbil0_8250_0015_ruf_0']
  if jp.startswith('リーブ\n'):refs_for+=['$pv_sbil0_1545_0020_rpro_0','$C2710_MAIN_0100_0400_00_riv']
  if 'コレル'in jp:refs_for+=['$C2410_MAIN_6300_0400_00_jny']
  if 'コンドルフォート'in jp:refs_for+=['$C2210_MAIN_4220_2000_00_snk']
  provisional=[]
  if any(t in jp for t in provisional_items):provisional.append('해당 원작 아이템/마테리아의 직접 공식 같은 한국어 명칭 미확보. 기존 획득 표기와 관련 공식 자료를 구별하고 잠정 표기 유지.')
  if 'シスター・レイ'in jp or'魔晄キャノン'in jp:provisional.append('시스터·레이/마황 캐논의 같은 전체 명칭 공식 KR직접 미확보. source명명/일반표제 구별.')
  if f=='MD8BRDG2.DAT'and i==107:provisional.append('役不足의 문맥상 상대 부족 과시 독해. 원문 오용이나力不足로 교정 확정 안함.')
  if f=='CANON_2.DAT'and i==153:provisional.append('유피가 불쌍해하는 대상은 source에서 생략되어 확정하지 않음.')
  speaker={'status':'explicit printed header'if '\n「'in jp and not jp.startswith('「')else'system or unnamed','source_printed_header':jp.split('\n',1)[0]if'\n「'in jp and not jp.startswith('「')else None}
  inferred={('MD8BRDG2.DAT',102):'하이데커:뒤본인대사/웃음',('MD8BRDG2.DAT',103):'스칼렛:뒤본인대사/웃음',('MD8_52.DAT',60):'웨폰공격의시민/전후원문',('MD8_52.DAT',61):'웨폰공격의시민/전후원문',('TUNNEL_6.DAT',69):'이리나:호출/전후자기대사',('BLIN66_6.DAT',2):'루퍼스:과제정리뒤질문',('BLIN66_6.DAT',5):'하이데커:웃음/보고',('BLIN66_6.DAT',6):'간부보고,화자미확정',('BLIN66_6.DAT',7):'간부보고,화자미확정',('BLIN66_6.DAT',8):'하이데커:웃음/호출',('BLIN66_6.DAT',10):'하이데커:자기앞보고연결',('BLIN66_6.DAT',12):'스칼렛:마테리아설명연결',('BLIN66_6.DAT',13):'스칼렛:웃음/설명',('BLIN66_6.DAT',14):'스칼렛:작전설명',('BLIN66_6.DAT',15):'스칼렛:작전설명',('BLIN66_6.DAT',23):'리브추정:본체쪽연락지시',('BLIN66_6.DAT',27):'스칼렛:냉각시간설명연결',('BLIN66_6.DAT',28):'조작상태보고자,화자미확정',('BLIN66_6.DAT',34):'하이데커:리브명령거부연결',('BLIN66_6.DAT',39):'스칼렛:웃음/신병기사용연결',('BLIN70_4.DAT',5):'스칼렛:출력조정대사연결',('BLIN70_4.DAT',10):'스칼렛:사정거리질문응답',('BLIN70_4.DAT',11):'스칼렛:병기명명문답',('BLIN70_4.DAT',12):'스칼렛:병기명명문답'}
  if(f,i)in inferred:speaker={'status':'inferred; no header added','basis':inferred[f,i],'certainty':'높은문맥근거'if'미확정'not in inferred[f,i]else'화자미확정'};checks.append('무명 발화의 추정과 표기상 확인을 분리. 원문에 없는 이름 헤더 추가 안함.')
  if speaker.get('certainty')=='화자미확정':provisional.append('무명 발화자의 정확한 신원 미확정')
  if provisional:checks+=provisional;held.append([f,i])
  if f=='BLIN66_6.DAT'and i==37:checks.append('루퍼스 사망은 하이데커의 현장 인식/권력 선언으로 보존. 작품 전체나 후속작 생사 확정으로 해설 안함.')
  if f=='BLIN70_4.DAT'and i==6:checks.append('세피로스 제거→메테오 소멸은 간부의 작전 낙관. 세계의 확정 인과 법칙으로 설명 안함.')
  if f=='BLIN66_6.DAT'and i==12:checks.append('source330超倍 어순/문자를 그대로 보관. KR은330배 초과 의미, 임의전사교정 안함.')
  exact=[]
  for label,part in[('whole_payload',jp)]+[('closed_quote_body',z)for z in re.findall(r'「([^「」]*)」',jp)]:
   for q in refs:
    if q['jp_text']==part and q['kr_text']and not q['kr_text'].startswith('$'):
     item={'comparison_scope':label,'source_part':part,**{k:q[k]for k in['edition','csv_record','file','id','jp_actor','kr_actor','jp_text','kr_text']}};exact.append(item);rawexact.append({'field':f,'string_id':i,**item})
  norm += [{'field':f,'string_id':i,**q}for q in r['modern_candidates']]
  prev=prior_by_jp.get(jp,[])
  if prev:
   category='same_system_or_item_payload'if jp.startswith('【セーブポイント】')or jp.startswith('これいじょうマテリア')or'手にいれた!'in jp else'nonverbal_or_other_context_candidate; full scene correspondence not assumed'
   priorlinks.append({'field':f,'string_id':i,'japanese':jp,'category':category,'prior':prev,'proposal':ko,'same_kr_present':any(q['text']==ko for q in prev)})
   if category=='same_system_or_item_payload':assert any(q['text']==ko for q in prev),(f,i,'prior repeat wording')
  ow=[q[1][2]for b in B.values()for q in b['reference_windows']if q];cw=[q['width']for b in B.values()for q in b['patched_windows']];omin=min(ow)if ow else None;cmin=min(cw)if cw else None;bound=min(ow+cw)if ow+cw else 320;px=width(ko)
  if px>bound or(ko!=current and px>bound-16):warn.append({'field':f,'string_id':i,'proposed_px':px,'original_min_width':omin,'current_min_width':cmin,'minimum_source_or_current_width':bound,'over_minimum':px>bound,'current_basis_px':width(current),'default_320_used':not bool(ow+cw)});checks.append(f'기본 이름 글꼴 추정 {px}px / 원본 최소 {omin}px / 현행 최소 {cmin}px. 양측최소 {bound}px로 경고. 문구·공식표현·줄·창을 폭맞춤으로변경하지않음.')
  rows.append({'field':f,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':2,'current':current,'current_by_disc':{d:b['korean']for d,b in B.items()},'current_hex_by_disc':{d:b['patched_hex']for d,b in B.items()},'original_windows_by_disc':{d:b['reference_windows']for d,b in B.items()},'current_windows_by_disc':{d:b['patched_windows']for d,b in B.items()},'current_references_by_disc':{d:b['patched_references']for d,b in B.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[refkeys[k]for k in dict.fromkeys(refs_for)],'raw_exact_candidates':exact,'speaker_evidence':speaker,'status':'draft-provisional'if provisional else'draft','final_wording_held':bool(provisional),'apply':False})
  stats['keep'if ko==current else'edit']+=1
assert len(rows)==195 and len(exceptions)==10 and len(var)==185 and len(v23)==9 and len(asks)==1 and len(acqs)==14
reading={f:{'header_slots_by_disc':{str(d):T[d][f]['original_string_count']for d in[1,2,3]},'cached_ids':[r['string_id']for r in D[1][f]],'selected195_read_ids':ids,'all3_current_read_ids':ids,'unread_cached_ids':[r['string_id']for r in D[1][f]if r['string_id']not in ids],'empty_uncached_ids_directly_checked':[v['string_id']for v in empty if v['disc']==1 and v['field']==f]}for f,ids in scope.items()}
identity={f:{'original_field_sha256_by_disc':{str(d):T[d][f]['original_field_sha256']for d in[1,2,3]},'current_field_sha256_by_disc':{str(d):T[d][f]['current_field_sha256']for d in[1,2,3]},'all3_original_field_sha_equal':len({T[d][f]['original_field_sha256']for d in[1,2,3]})==1,'current_equals_original_by_disc':{str(d):T[d][f]['current_field_sha256']==T[d][f]['original_field_sha256']for d in[1,2,3]}}for f in scope}
assert all(sha256(Path(k).read_bytes()).hexdigest()==v for k,v in cachehash.items())
checks={'rows':195,'maps':14,'stats':dict(stats),'all_selected_JP_hex_refs_equal3':True,'current_basis_disc':2,'all3_current_text_hex_read_and_preserved':True,'current_text_variants':var,'current_D2_D3_text_variants':v23,'same_text_hex_only_variants':hexvar,'unmapped_current_glyphs':0,'source_header_slots':header_sum,'source_cached_slots':sum(len(r)for r in D[1].values()),'selected_prose_read':195,'unread_cached_slots':sum(len(v['unread_cached_ids'])for v in reading.values()),'direct_empty_uncached_slots':len(empty)//3,'empty_by_disc':empty,'controls_LF_NEW_names_English_digits_edge_spaces_waves_expressive_long_marks_preserved':True,'punctuation_preserved_except_explicit_10':True,'punctuation_exceptions':exceptions,'form_check_failures':[],'ASK_calls':asks,'acquisitions':acqs,'width_warnings':warn,'width_over_count':sum(q['over_minimum']for q in warn),'width_method':'기본 이름 글꼴 추정. original reference_windows와 current patched_windows 별도 보존. 양측최소값 경고.','raw_exact_candidates':rawexact,'official_same_name_title_adoptions':3,'same_scene_full_dialogue_transplants':0,'normalization_as_sole_exact_proof':False,'official_reference_rows':len(selected),'reading_by_map':reading,'source_field_identity':identity,'source_cache_sha256':cachehash,'reference_csv_sha256':refhash,'source_and_reference_hashes_unchanged':True,'published_coordinate_overlap':0,'final_wording_held':held,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
evidence={'scope':scope,'source_read_count':195,'all3_current_read_count_per_disc':195,'reading_by_map':reading,'empty_omitted_slots':empty,'source_field_identity':identity,'current_basis':'全14maps D2기준.13maps D1FIELD원본JP동일. BLIN66_6 D1은일부한글이지만여러선택행은JP바이트한글읽기표면이므로전체를정상KR로취급안함.세장모두표면문자/hex/windows보존;실제화면오류판정안함.','source_cache_sha256':cachehash,'reference_table_rows':refcounts,'reference_csv_sha256':refhash,'official_selected_rows':selected,'raw_exact_candidates':rawexact,'modern_candidates_for_manual_review':norm,'normalization_as_sole_match_evidence':False,'prior_payload_matches':priorlinks,'Reno_shared_phrase':{'prior':'147 DATIAO_6/86','prior_JP':'レノ\n「イリーナ。\n あまえるなよ、と」{NEW}\n「お前もタークスの一員なんだぜ、と」','new':'186 TUNNEL_6/71','actual_difference':'새원문은……イリーナ로시작하고다음페이지가없음.같은이리나상대훈계의부분원문 あまえるなよ、と는직접같음.','shared_KR':'응석 부리지 말라고','same_raw_full_payload_claimed':False},'punctuation_exceptions':exceptions,'lexical_long_vowel_words':lexical_longs,'provisional_item_terms':provisional_items,'speaker_certainty_separate':True,'whole_maps_all_prose_claimed_read':False,'whole_scripts_claimed_read':False,'web_primary_sources':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','use':'바레트복수/책임전환·빈센트죄책감·시드리더십·레드어린본모습참고.개별화자추정이나대사정답확정근거와구분.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/rude.html','use':'임무/상부명령중심직업태도참고.원작후기회사의붕괴와다른단계.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/reno.html','use':'능청스러운태도와직무전문성참고.한국어고정문장자체는로컬대조행우선.'}],'related_works_search_limit':{'result':'아이템/캐논의같은전체이름관련공식KR직접미확보는잠정.아직읽지않은정식작품에그표기가없다고주장하지않음.','proven_base_name':'Remake프라우드클래드영호기의기본이름어휘만원작에적용;영호기모형접미미삽입.','project':'Rebirth제노바프로젝트명만채택.가스트기원에대한세피로스의해당발언인식은호조고백에이식하지않음.'},'narrative_decisions':{'timeline':'14maps에는휴지회수회의/캐논가동/웨폰공격/후기미드가르재진입/턱스조건별대립과퇴각/호조대면이섞임.ID순단일스토리아님.','Cloud':'이름을기억하라→나는CLOUD라는말은자기정체성을회복한사람이실험물취급에항변하는행위.이후속죄해석은클라우드의추측이며호조가직접부정.','Hojo':'아들의힘필요라는말을온정적부성애로닫지않음.142과학자욕망직접부정/145~147자기실험과결과집착.여성을제공했다는발언에후대루크레치아의동의/강제경위덧씌우지않음.','Vincent':'자기징벌의잠→호조가잠들어야했다→영원히잠들라는동사연결.자신이잘못된사람이었다는비문으로번역안함.','Turks':'명령과직업정체성/회사붕괴뒤자율판단/기묘한공조관계·목숨우선의조건부선택을분리.회사전문성만으로면죄하거나언제나맹종한다고단순화안함.','Reeve':'도시/시민위험을우선하는리브와사적원한으로군을움직이는간부대비.やない/や/なんや등과25직접말투지적에근거해제한적인격식변화.특정한국사투리/경박한개그/모든케이트시말투일괄화안함.','leaders_claims':'66/37사장사망은하이데커인식.70/6세피로스사망시메테오소멸은작전주장.세계관확정서술로전환안함.','Barret':'신라에분노하면서미드가르를집처럼느끼는모순을지우지않음.사적복수와지금도시를구하려는책임이함께있음.','Bugen_counterpoint':'앞177의기계지식찬탄과함께읽어과학일반을악으로선언하는철학으로호조집착을일반화하지않음.','330':'원문330超倍그대로보존/KR330배초과.명백오자/정상화된전사로고치지않음.'},'full_history_clone':True,'root_only_outputs_and_progress':True,'apply':False,'no_build_or_execution':True}
save('suggestions.json',rows);save('checks.json',checks);save('evidence.json',evidence);save('official-references.json',selected)
print('186',len(rows),'maps',len(scope),dict(stats),'ASK',len(asks),'acq',len(acqs),'width',len(warn),sum(q['over_minimum']for q in warn),'currentvariants',len(var),'D23',len(v23),'hexonly',len(hexvar),'exceptions',len(exceptions),'header',header_sum,'cache',sum(len(r)for r in D[1].values()),'empty',len(empty)//3,'official',len(selected),'rawexact',len(rawexact))
