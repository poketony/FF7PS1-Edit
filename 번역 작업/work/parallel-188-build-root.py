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
D=[L(f'parallel-188-prebattle-disc{d}.json')for d in(1,2,3)];scope=L('parallel-188-root-scope.json')['maps'];expected={(m,i)for m,ids in scope.items()for i in ids};plans={};m=None
for line in(w/'parallel-188-root-plan.txt').read_text(encoding='utf-8-sig').splitlines():
 if line.startswith('['):m=line[1:-1]+'.DAT'
 elif line:
  i,text,reason,*checks=line.split('|');key=(m,int(i));assert key not in plans;plans[key]=(text.replace('↵','\n'),reason,checks)
assert len(plans)==74 and set(plans)==expected
refs=[];allmodern=[];idset={'$ev_town7_2250_0100_tif_0', '$C2910_MAIN_3100_0410_00_tif', '$ev_town7_2250_0100_tif_1', '$C2810_MAIN_1400_2310_00_cld', '$ev_town7_2250_0120_tif_0', '$C2910_MAIN_3100_0500_00_tif', '$ev_town7_2250_0100_tif_2', '$C2910_MAIN_3100_0400_00_tif', '$ev_town7_2250_0150_cld_0', '$menu_EnemyBookText_SU0002_01_Shiva_Boss', '$C2810_MAIN_1400_2800_00_tif', '$C3230_MAIN_1770_1200_00_cld', '$C2810_MAIN_1400_1900_00_cld', '$WORLD_CDV_02_0300_1200_00_chd', '$C1920_MAIN_0400_0600_00_cld', '$C2810_MAIN_1400_1800_00_tif', '$C2810_MAIN_1400_1700_00_tif'};csvhash={};csvcount={}
for ed in['Remake','Rebirth']:
 f=pipeline/'원본자료/리메이크-리버스'/(ed+'.csv');csvhash[ed]=sha256(f.read_bytes()).hexdigest()
 with f.open(encoding='utf-8-sig',newline='')as fp:
  rr=list(csv.DictReader(fp));csvcount[ed]=len(rr)
  for i,r in enumerate(rr,2):
   row={'edition':ed,'csv_record':i,**r};allmodern.append(row)
   if r['id']in idset and r['kr_text']and r['kr_text']!=r['id']:refs.append(row)
assert len(refs)==17
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));rows=[];fails=[];warnings=[];stat=Counter();var=[];hx=[];asks=[];exact=[]
ref_terms={'約束':['$ev_town7_2250_0100_tif_0','$ev_town7_2250_0100_tif_1','$ev_town7_2250_0100_tif_2','$ev_town7_2250_0120_tif_0','$ev_town7_2250_0150_cld_0'],'ライフストリーム':['$C2910_MAIN_3100_0400_00_tif','$C2910_MAIN_3100_0410_00_tif','$C2910_MAIN_3100_0500_00_tif'],'信じて':['$C2810_MAIN_1400_2310_00_cld'],'クレーター':['$WORLD_CDV_02_0300_1200_00_chd'],'傷':['$menu_EnemyBookText_SU0002_01_Shiva_Boss']}
for(m,i),(ko,reason,checks)in plans.items():
 by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];basis=2 if m in ['HILL.DAT','HILL2.DAT']else 1;current=by[str(basis)]['korean'];jp=r['japanese'];assert all(len({json.dumps(x[k],ensure_ascii=False,sort_keys=True)for x in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert r['original_references']and not any(x['unmapped_korean_glyphs']for x in by.values())
 tests={'codes_LF':tokens(jp)==tokens(ko),'punct':punct(jp)==punct(ko),'original_English':latin(jp)==latin(ko),'digits':re.findall(r'\d+',jp)==re.findall(r'\d+',ko),'waves':jp.count('〜')==ko.count('〜')}
 for label,fn in[('leading',lambda t:len(t)-len(t.lstrip(' '))),('trailing',lambda t:len(t)-len(t.rstrip(' ')))]:tests[label]=list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n')))
 bad=[k for k,v in tests.items()if not v]
 if bad:fails.append({'field':m,'string_id':i,'failed':bad,'source_punct':punct(jp),'proposal_punct':punct(ko),'source_tokens':tokens(jp),'proposal_tokens':tokens(ko)})
 now={d:v['korean']for d,v in by.items()};hexs={d:v['patched_hex']for d,v in by.items()}
 if len(set(now.values()))>1:var.append([m,i])
 elif len(set(hexs.values()))>1:hx.append([m,i])
 for ask in r['ask']:asks.append({'field':m,'string_id':i,**ask})
 wins=[z['width']for v in by.values()for z in v['patched_windows']]+[z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]];win=min(wins,default=320);px=width(ko);cur=width(current)
 if px>win or(ko!=current and px>win-16):warnings.append([m,i,px,win,cur]);checks.append(f'기본 이름 글꼴 추정 {px}px / 원본·현행 최소 창 {win}px. 표현·조사·반복을 줄이지 않고 표시 확인.')
 chosen={rid for term,ids in ref_terms.items()if term in jp for rid in ids};refrows=[x for x in refs if x['id']in chosen];candidates=[x for x in allmodern if x['kr_text']and x['kr_text']!=x['id']and x['jp_text']in[jp]+re.findall(r'「([^」]*)」',jp)]
 if candidates:exact.append({'field':m,'string_id':i,'rows':candidates})
 rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':basis,'current':current,'current_by_disc':now,'current_hex_by_disc':hexs,'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':refrows,'status':'draft','final_wording_held':False,'original_window_widths':sorted({z[1][2]for v in by.values()for z in v['reference_windows']if z and z[1]}),'current_window_widths':sorted({z['width']for v in by.values()for z in v['patched_windows']}),'root_authored':True,'apply':False})
 stat['keep'if ko==current else'edit']+=1
save('parallel-188-prebattle-suggestions.json',rows);c={'draft_rows':74,'indexed_ref_rows_read':74,'source_nontext':[],'stats':dict(stat),'form_check_failures':fails,'ASK_calls':asks,'ASK_call_count':len(asks),'acquisition':0,'current_text_variants':var,'current_same_decoded_hex_variants':hx,'source_all3_JP_hex_refs_equal':True,'width_warnings':warnings,'width_over_count':sum(z[2]>z[3]for z in warnings),'official_reference_rows':len(refs),'raw_exact_candidates':exact,'same_event_official_full_transplants':0,'private_draft_not_published':True,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True};save('parallel-188-prebattle-checks.json',c);save('parallel-188-prebattle-official-references.json',refs)
print('188 private74',dict(stat),'ASK',len(asks),'変異'.replace('変異','변이'),len(var),len(hx),'폭',len(warnings),c['width_over_count'],'서식실패',len(fails));print(json.dumps(fails,ensure_ascii=False))
