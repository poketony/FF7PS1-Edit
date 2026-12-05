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
D=[L(f'events-extraction-highwind-disc{d}.json')for d in(1,2,3)];assignment=L('parallel-translation-assignments-174.json');scope=assignment['next_highwind_jobs']['177']['maps'];expected={(m,i)for m,ids in scope.items()for i in ids}-{('FSHIP_4.DAT',61)};plans={};m=None
for line in(w/'parallel-177-highwind-root-plan.txt').read_text(encoding='utf-8-sig').splitlines():
 if line.startswith('['):m=line[1:-1]+'.DAT'
 elif line:
  i,text,reason,*checks=line.split('|');key=(m,int(i));assert key not in plans;plans[key]=(text.replace('↵','\n'),reason,checks)
assert len(plans)==108 and set(plans)==expected
refs=[];allmodern=[];idset={'$C2210_MAIN_0500_0200_00_cld','$C2910_MAIN_2400_0100_00_cld','$C2910_MAIN_1800_0200_00_bgh','$C2510_MAIN_2400_0300_00_blt','$C2510_MAIN_1700_0200_00_elm','$menu_Loading_Character_Heidegger_Title','$name_hyd','$menu_Loading_Location_Midgal_Title','$C2010_MAIN_4700_0300_00_tif','$C2010_MAIN_0900_0510_00_gro','$C2010_MAIN_1700_2400_00_gro','$C2010_MAIN_1300_1200_00_tif'};csvhash={};csvcount={}
for ed in['Remake','Rebirth']:
 f=pipeline/'원본자료/리메이크-리버스'/(ed+'.csv');csvhash[ed]=sha256(f.read_bytes()).hexdigest()
 with f.open(encoding='utf-8-sig',newline='')as fp:
  rr=list(csv.DictReader(fp));csvcount[ed]=len(rr)
  for i,r in enumerate(rr,2):
   row={'edition':ed,'csv_record':i,**r};allmodern.append(row)
   if r['id']in idset and r['kr_text']and r['kr_text']!=r['id']:refs.append(row)
assert len(refs)==12
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));rows=[];fails=[];warnings=[];stat=Counter();var=[];hx=[];asks=[];exact=[]
ref_terms={'ハイウインド':['$C2210_MAIN_0500_0200_00_cld'],'ブーゲンハーゲン':['$C2910_MAIN_2400_0100_00_cld'],'ホーホーホウ':['$C2910_MAIN_1800_0200_00_bgh'],'コレル魔晄炉':['$C2510_MAIN_2400_0300_00_blt'],'ザックス':['$C2510_MAIN_1700_0200_00_elm'],'ハイデッカー':['$menu_Loading_Character_Heidegger_Title','$name_hyd'],'ミッドガル':['$menu_Loading_Location_Midgal_Title'],'チョコボ':['$C2010_MAIN_4700_0300_00_tif'],'グリン&グリングリン牧場':['$C2010_MAIN_0900_0510_00_gro','$C2010_MAIN_1700_2400_00_gro','$C2010_MAIN_1300_1200_00_tif']}
for(m,i),(ko,reason,checks)in plans.items():
 by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];assert all(len({json.dumps(x[k],ensure_ascii=False,sort_keys=True)for x in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert r['original_references']and not any(x['unmapped_korean_glyphs']for x in by.values())
 tests={'codes_LF':tokens(jp)==tokens(ko),'punct':punct(jp)==punct(ko),'original_English':latin(jp)==latin(ko),'digits':re.findall(r'\d+',jp)==re.findall(r'\d+',ko),'waves':jp.count('〜')==ko.count('〜')}
 for label,fn in[('leading',lambda t:len(t)-len(t.lstrip(' '))),('trailing',lambda t:len(t)-len(t.rstrip(' ')))]:tests[label]=list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n')))
 bad=[k for k,v in tests.items()if not v]
 if bad:fails.append({'field':m,'string_id':i,'failed':bad,'source_punct':punct(jp),'proposal_punct':punct(ko),'source_tokens':tokens(jp),'proposal_tokens':tokens(ko)})
 now={d:v['korean']for d,v in by.items()};hexs={d:v['patched_hex']for d,v in by.items()}
 if len(set(now.values()))>1:var.append([m,i])
 elif len(set(hexs.values()))>1:hx.append([m,i])
 for ask in r['ask']:asks.append({'field':m,'string_id':i,**ask})
 wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
 if px>win or(ko!=r['korean']and px>win-16):warnings.append([m,i,px,win,cur]);checks.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 표현·조사·반복을 줄이지 않고 표시 확인.')
 if(m,i)==('FSHIP_4.DAT',36):checks.append('FIXED 고정 배열의 원문 공백 수를 보존했으나 한국어 항목명 길이가 달라 열 정렬/커서·실제 창 표시 확인 필요.')
 if(m,i)==('FSHIP_4.DAT',52):checks.append('につまる의문맥독해잠정.문화청2007년도조사는결론도달/막힘양독해의세대차이를보이지만1997의이대사용례를확정하는증거는아님.막막한거야/생각이정리됐어의독해비교필요.')
 chosen={rid for term,ids in ref_terms.items()if term in jp for rid in ids};refrows=[x for x in refs if x['id']in chosen];candidates=[x for x in allmodern if x['kr_text']and x['kr_text']!=x['id']and x['jp_text']in[jp]+re.findall(r'「([^」]*)」',jp)]
 if candidates:exact.append({'field':m,'string_id':i,'rows':candidates})
 rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':now,'current_hex_by_disc':hexs,'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':refrows,'status':'draft','final_wording_held':(m,i)==('FSHIP_4.DAT',52),'root_authored':True,'apply':False})
 stat['keep'if ko==r['korean']else'edit']+=1
save('parallel-177-highwind-root-suggestions.json',rows);c={'draft_rows':108,'indexed_ref_rows_read':109,'source_nontext':[{'field':'FSHIP_4.DAT','string_id':61,'evidence':'work/parallel-177-empty-transition-evidence.json'}],'stats':dict(stat),'form_check_failures':fails,'ASK_calls':asks,'ASK_call_count':len(asks),'acquisition':0,'current_text_variants':var,'current_same_decoded_hex_variants':hx,'source_all3_JP_hex_refs_equal':True,'width_warnings':warnings,'width_over_count':sum(z[2]>z[3]for z in warnings),'official_reference_rows':12,'raw_exact_candidates':exact,'same_event_official_full_transplants':0,'private_draft_not_published':True,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True};save('parallel-177-highwind-root-checks.json',c);save('parallel-177-highwind-root-official-references.json',refs)
print('177 private108',dict(stat),'ASK',len(asks),'変異'.replace('変異','변이'),len(var),len(hx),'폭',len(warnings),c['width_over_count'],'서식실패',len(fails));print(json.dumps(fails,ensure_ascii=False))
