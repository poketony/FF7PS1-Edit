
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text


workspace=Path("work")
data=json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8'))
data={n:rs for n,rs in data.items()if n in {'NIV_CL.DAT','NIV_TI1.DAT','NIV_TI2.DAT','NVMIN1_1.DAT','NVMIN1_2.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-115.txt").read_text(encoding="utf-8-sig").splitlines():
    if line.startswith("["):
        section=line[1:-1]+".DAT"
    elif line.strip():
        sid,*columns=line.split("|")
        key=(section,int(sid))
        assert key not in plans, key
        plans[key]=columns
font=read_glyph_source(dialogue_source(pipeline))
with image_path(pipeline.parent/"OriginalROM-JP",1).open("rb") as j, image_path(pipeline.parent/"OriginalROM",1).open("rb") as k:
    jwin=Disc(j).file("INIT","WINDOW.BIN")[1]
    kwin=Disc(k).file("INIT","WINDOW.BIN")[1]
    metrics=native_fonts(kwin)[0]
    native=field_edits.native_codes(kwin,jwin,font)[0]
for rune in "『』「」!?、, .:〜…":
    try:
        native.setdefault(rune,ff7text.encode(rune,True,True)[:-1])
    except ValueError:
        pass
offsets={}
base=0
for label,*_,size in NATIVE_BANKS:
    offsets[b"" if label=="base" else bytes.fromhex(label)]=base
    base+=size
widths=dict(zip(font[0],font[2],strict=True))
for c,raw in native.items():
    if raw[:-1] in offsets:
        widths[c]=ff7text.charWidth(offsets[raw[:-1]]+raw[-1],False,metrics)
def width(text):
    text=text.replace("{CLOUD}","클라우드").replace("{BARRET}","바레트").replace("{TIFA}","티파").replace("{AERITH}","에어리스").replace("{RED XIII}","레드 XIII").replace("{CID}","시드").replace("{YUFFIE}","유피").replace("{VINCENT}","빈센트").replace("{CAIT SITH}","캐트시")
    lines=re.sub(r"\{[^{}]*\}","",text).split("\n")
    return max(sum(widths.get(c,12) for c in line) for line in lines)
def tokens(t):
    return re.findall(r"\{[^{}]*\}|\n|[〇△☐✕♥]",t.replace("{NEW}\n","{NEW}"))
def code(text):
    text=re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),text)
    return chr(96)+text.replace("\n","↵")+chr(96)







load=lambda n:json.loads((workspace/n).read_text('utf-8-sig'))
source_discs=[load(f'events-extraction-nibel-revisit-disc{d}.json')for d in (1,2,3)]
all_discs=[{m:{r['string_id']:r for r in rs}for m,rs in d.items()}for d in source_discs]
plan=load('nibel-reading-plan-115.json');refs=load('nibel-official-references-115.json');ref_index={r['id']:r for r in refs}
ref_ids={
 ('NIV_CL.DAT',46):['$menu_Loading_Tips_SinraCompany_Title'],
 ('NIV_TI1.DAT',7):['$item_hiatel'],('NIV_TI1.DAT',8):['$ev_slu5b_1390_0080_sep_0'],('NIV_TI1.DAT',9):['$ev_slu5b_1390_0080_sep_0'],
 ('NIV_TI2.DAT',19):['$C1910_MAIN_2200_0300_00_tif'],('NIV_TI2.DAT',21):['$Item_M_SUP_002'],
 ('NIV_TI2.DAT',24):['$NIBLE_QST_02_1700_2200_00_tif'],('NIV_TI2.DAT',25):['$C1910_MAIN_2200_0100_00_tif'],
 ('NIV_TI2.DAT',26):['$C1910_MAIN_8800_1200_00_tif','$C1910_MAIN_2600_0700_00_zng','$C1910_MAIN_2600_0900_00_zng'],
 ('NIV_TI2.DAT',27):['$ev_sbil0_2470_0190_pre_0','$M_MAG_001_heal001','$ev_town8_0760_0080_jec_0'],
 ('NIV_TI2.DAT',28):['$C1910_MAIN_2600_0300_00_zng','$C1910_MAIN_2750_0200_00_zng','$bt_PC0002_Limit001_help'],
 ('NIV_TI2.DAT',42):['$ev_sbil0_2470_0190_pre_0','$ev_slu5b_1390_0080_sep_0'],
 ('NVMIN1_1.DAT',1):['$menu_Loading_Tips_SinraCompany_Title'],('NVMIN1_1.DAT',6):['$menu_Loading_Character_Soldier_Title'],('NVMIN1_1.DAT',7):['$menu_Loading_Character_Soldier_Title']}
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']and r['string_id']not in plan['maps'][n]['published_before_114_ids']}
assert set(plans)==expected and len(plans)==49
stats=Counter();warns=[];exports=[];held=[];prior=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 assert punct(jp)==punct(ko),(m,i,'부호',punct(jp),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'숫자')
 if '手にいれた'in jp or'手に入れた'in jp:
  assert '손에 넣었다'in ko
  if jp.endswith('!'):assert ko.endswith('!')
  else:assert not ko.endswith('!')
  stats['acquisition']+=1
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
  pages=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in (jp,ko)];start,end=raw[4:6];count=end-start+1
  assert len(pages[0])-count==start
  assert [len(s)-len(s.lstrip(' '))for s in pages[0][-count:]]==[len(s)-len(s.lstrip(' '))for s in pages[1][-count:]]
  checks.append('ASK '+ask['bytes']+'.');stats['ask_calls']+=1
 by_disc={str(d+1):all_discs[d][m][i]for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:
  assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'원시 일본어 전체와 화자·상대·사건을 개별 비교. 고유명사만 일치하는 경우 명칭만 채택하고 다른 문장을 그대로 이식하지 않음.','reading_evidence':'work/nibel-reading-plan-115.json','status':'draft','apply':False})
for m,rs in data.items():
 for r in rs:
  i=r['string_id']
  if not r['original_references']:
   reason='문구를 읽었으나 이 지도 직접 MES/ASK 호출이 없어 보류.전역 미사용으로 단정하거나 새로 활성화하지 않음.'
   if(m,i)==('NVMIN1_1.DAT',11):reason+='세피로스와 아이들을 언급하는 미호출 문구는 읽었으나 현재 위층 인물들의 정체를 확정하는 근거로 사용하지 않음.'
   held.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':[],'current':r['korean'],'current_by_disc':{str(d+1):all_discs[d][m][i]['korean']for d in range(3)},'current_hex_by_disc':{str(d+1):all_discs[d][m][i]['patched_hex']for d in range(3)},'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','reason':reason})
  elif i in plan['maps'][m]['published_before_114_ids']:prior.append([m,i])
assert len(held)==5 and len(prior)==70 and stats['acquisition']==5 and stats['ask_calls']==1 and stats['edit']+stats['keep']==49,stats
variants={}
for key in ['korean','patched_hex','patched_windows']:
 locations=[];pairs={}
 for m,rs in data.items():
  for r in rs:
   i=r['string_id'];values=[d[m][i][key]for d in all_discs]
   if any(v!=values[0]for v in values[1:]):locations.append([m,i])
   for a,b in [(0,1),(1,2),(0,2)]:
    if values[a]!=values[b]:pairs.setdefault(f'{a+1}-{b+1}',[]).append([m,i])
 variants[key]={'locations':locations,'pairs':pairs}
lookup={(r['field'],r['string_id']):r for r in exports}
def oldrow(batch,m,i):return next(r for r in load(f'events-batch-{batch}-proposals.json')if r['field']==m and r['string_id']==i)
canonicals=[(('NIV_TI1.DAT',5),oldrow(114,'NIVINN_1.DAT',36)),(('NIV_TI2.DAT',38),oldrow(114,'NIVINN_1.DAT',36)),(('NIV_TI1.DAT',7),oldrow(108,'GIDUN_4.DAT',6)),(('NVMIN1_2.DAT',5),oldrow(114,'NIVINN_1.DAT',38))]
for key,old in canonicals:
 new=lookup[key]
 for k in ['japanese','japanese_hex','text']:assert old[k]==new[k],(key,k)
assert '불타지'in lookup['NIV_TI2.DAT',37]['text']and all('치지 못했던'in lookup['NIV_TI2.DAT',37]['current_by_disc'][str(d)]for d in [2,3])
assert lookup['NIV_TI2.DAT',19]['text'].split('\n')[-1].startswith('  ')
assert lookup['NVMIN1_1.DAT',6]['text']!=lookup['NVMIN1_1.DAT',7]['text']and lookup['NVMIN1_1.DAT',16]['text']!=lookup['NVMIN1_1.DAT',17]['text']
checks={'direct_rows':49,'stats':dict(stats),'stats_basis':'디스크1 현재와 비교.2·3의 편지·피아노·아이 말장난·후반 문구는 별도 현재 열에 보존.','held':5,'already_published_not_recounted':prior,'width_warnings':warns,'acquisition':5,'acquisition_without_exclamation':[list(k)for k in [('NIV_TI2.DAT',21),('NIV_TI2.DAT',29)]],'ask_calls':1,'original_all3_equal':True,'current_variants':variants,'all_disc_minimum_width_used':True,'raw_controls_newlines_punctuation_indent_english_numbers_checks':True,'punctuation_exceptions':[],'numeric_display_exceptions':[],'raw_official_reference_count':len(refs),'individual_reference_uses':sum(len(r['official_reference_rows'])for r in exports),'canonical_JP_hex_KO_matches':[list(k)for k,_ in canonicals],'same_11_and_5_not_merged_separate_actors':True,'source_read_new_records':124,'source_current_slots_region_read':249,'source_current_slots_region_unread':5524,'cached_slots_region':5773,'raw_source_physical_slots':5782,'both_empty_unreferenced_omissions_verified':9,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for name,obj in [('events-batch-115-proposals.json',exports),('events-batch-115-held.json',held),('events-batch-115-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토49',dict(stats),'보류5','기존70중복제외','폭',len(warns),'공식원시행',len(refs),'현재변형',{k:len(v['locations'])for k,v in variants.items()})
for row in warns:print('폭',row)
