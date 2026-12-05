from pathlib import Path
import json,re,copy,csv,sys
from hashlib import sha256
from collections import Counter,defaultdict
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
D=[L(f'parallel-183-underwater-reactor-disc{d}.json')for d in(1,2,3)];scope=L('parallel-translation-assignments-180183.json')['root183'];expected={(m,i)for m,ids in scope.items()for i in ids};plans={};m=None
for line in(w/'parallel-183-root-plan.txt').read_text(encoding='utf-8-sig').splitlines():
 if line.startswith('['):m=line[1:-1]+'.DAT'
 elif line:
  i,text,reason,*checks=line.split('|');key=(m,int(i));assert key not in plans;plans[key]=(text.replace('↵','\n'),reason,checks)
assert len(plans)==90 and set(plans)==expected
refs=[];allmodern=[];idset={'$en_GuardHound_Standard','$ev_slu5b_8020_0020_ren_0','$ev_slu5b_8030_0040_ren_0','$TEMPL_BOS_20_1100_1600_00_ren','$CHADL_QST_06_1600_0200_00_cld','$JNONT_NPC_10_0100_5000_00_skm','$CHADL_QST_04_1900_0600_00_tsu','$C2710_MAIN_0800_0500_00_blt','$C2710_MAIN_1600_0900_00_blt','$ev_sbil0_2830_0310_blt_1','$C2210_MAIN_0800_1200_00_rgs','$C2510_MAIN_2400_0300_00_blt','$C2210_MAIN_4220_2000_00_snk','$name_ren','$name_lud','$name_scr','$name_jun','$name_ruf','$menu_map_journal_0001_0004'};csvhash={};csvcount={}
for ed in['Remake','Rebirth']:
 f=pipeline/'원본자료/리메이크-리버스'/(ed+'.csv');csvhash[ed]=sha256(f.read_bytes()).hexdigest()
 with f.open(encoding='utf-8-sig',newline='')as fp:
  rr=list(csv.DictReader(fp));csvcount[ed]=len(rr)
  for i,r in enumerate(rr,2):
   row={'edition':ed,'csv_record':i,**r};allmodern.append(row)
   if r['id']in idset and r['kr_text']and r['kr_text']!=r['id']:refs.append(row)
assert len(refs)>=16
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));rows=[];fails=[];warnings=[];stat=Counter();var=[];hx=[];asks=[];exact=[]
ref_terms={'ガードハウンド':['$en_GuardHound_Standard'],'潜水艦':['$CHADL_QST_06_1600_0200_00_cld'],'海底魔晄炉':['$JNONT_NPC_10_0100_5000_00_skm'],'エアポート':['$CHADL_QST_04_1900_0600_00_tsu'],'神羅のイヌ':['$C2710_MAIN_0800_0500_00_blt','$C2710_MAIN_1600_0900_00_blt','$ev_sbil0_2830_0310_blt_1'],'ヒュージマテリア':['$C2210_MAIN_0800_1200_00_rgs'],'コレル魔晄炉':['$C2510_MAIN_2400_0300_00_blt'],'コンドルフォート':['$C2210_MAIN_4220_2000_00_snk'],'レノ':['$name_ren','$ev_slu5b_8020_0020_ren_0','$ev_slu5b_8030_0040_ren_0','$TEMPL_BOS_20_1100_1600_00_ren'],'ルード':['$name_lud'],'スカーレット':['$name_scr'],'ルーファウス':['$name_ruf']}
for(m,i),(ko,reason,checks)in plans.items():
 by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];assert all(len({json.dumps(x[k],ensure_ascii=False,sort_keys=True)for x in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert r['original_references']and not any(x['unmapped_korean_glyphs']for x in by.values())
 tests={'codes_LF':tokens(jp)==tokens(ko),'punct':punct(jp)==punct(ko),'original_English':latin(jp)==latin(ko),'digits':re.findall(r'\d+',jp.replace('その2つ','그 두'))==re.findall(r'\d+',ko),'waves':jp.count('〜')==ko.count('〜')}
 for label,fn in[('leading',lambda t:len(t)-len(t.lstrip(' '))),('trailing',lambda t:len(t)-len(t.rstrip(' ')))]:tests[label]=list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n')))
 bad=[k for k,v in tests.items()if not v]
 if bad:fails.append({'field':m,'string_id':i,'failed':bad,'source_punct':punct(jp),'proposal_punct':punct(ko),'source_tokens':tokens(jp),'proposal_tokens':tokens(ko)})
 now={d:v['korean']for d,v in by.items()};hexs={d:v['patched_hex']for d,v in by.items()}
 if len(set(now.values()))>1:var.append([m,i])
 elif len(set(hexs.values()))>1:hx.append([m,i])
 for ask in r['ask']:asks.append({'field':m,'string_id':i,**ask})
 wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
 if px>win or(ko!=r['korean']and px>win-16):warnings.append([m,i,px,win,cur]);checks.append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 표현·조사·반복을 줄이지 않고 표시 확인.')
 chosen={rid for term,ids in ref_terms.items()if term in jp for rid in ids};refrows=[x for x in refs if x['id']in chosen];candidates=[x for x in allmodern if x['kr_text']and x['kr_text']!=x['id']and x['jp_text']in[jp]+re.findall(r'「([^」]*)」',jp)]
 if candidates:exact.append({'field':m,'string_id':i,'rows':candidates})
 rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':now,'current_hex_by_disc':hexs,'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':refrows,'status':'draft','final_wording_held':(m,i)in[('JUNSBD1.DAT',1),('JUNSBD1.DAT',3)],'original_window_widths':sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]}),'current_window_widths':sorted({z['width']for v in by.values()for z in v['patched_windows']}),'root_authored':True,'apply':False})
 stat['keep'if ko==r['korean']else'edit']+=1
save('parallel-183-underwater-reactor-suggestions.json',rows);c={'draft_rows':90,'indexed_ref_rows_read':90,'source_nontext':[],'stats':dict(stat),'form_check_failures':fails,'ASK_calls':asks,'ASK_call_count':len(asks),'acquisition':3,'current_text_variants':var,'current_same_decoded_hex_variants':hx,'source_all3_JP_hex_refs_equal':True,'width_warnings':warnings,'width_over_count':sum(z[2]>z[3]for z in warnings),'official_reference_rows':len(refs),'raw_exact_candidates':exact,'same_event_official_full_transplants':0,'private_draft_not_published':True,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True};save('parallel-183-underwater-reactor-checks.json',c);save('parallel-183-underwater-reactor-official-references.json',refs)
print('183 private90',dict(stat),'ASK',len(asks),'変異'.replace('変異','변이'),len(var),len(hx),'폭',len(warnings),c['width_over_count'],'서식실패',len(fails));print(json.dumps(fails,ensure_ascii=False))
