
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
data={n:rs for n,rs in data.items()if n in {'NIVL_3.DAT','NIVINN_1.DAT','NIV_W.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-114.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-nibel-revisit-disc{d}.json')for d in (1,2,3)];plan=load('nibel-reading-plan-114.json')
refs=load('nibel-official-references-114.json');ref_index={r['id']:r for r in refs}
ref_ids={('NIVL_3.DAT',0):['$C1910_MAIN_0700_2100_00_sep'],('NIVL_3.DAT',2):['$C3110_MAIN_0200_0500_00_tif'],('NIVINN_1.DAT',30):['$C3110_MAIN_0100_0100_00_cld'],('NIVINN_1.DAT',31):['$C3110_MAIN_0600_1400_00_mma','$C3110_MAIN_0600_1500_00_mma'],('NIV_W.DAT',13):['$C3110_MAIN_0600_1400_00_mma','$C3110_MAIN_0600_1500_00_mma','$C3340_MAIN_0500_0100_00_set'],('NIVINN_1.DAT',39):['$ev_slu5b_1390_0080_sep_0'],('NIVINN_1.DAT',36):['$C3110_MAIN_0300_0600_00_mnt'],('NIV_W.DAT',14):['$C3110_MAIN_0300_0600_00_mnt'],('NIV_W.DAT',16):['$item_elixir']}
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']and r['string_id']not in plan['maps'][n]['published_before_114_ids']}
assert set(plans)==expected and len(plans)==58
stats=Counter();warns=[];exports=[];held=[];numbers=[];prior=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 assert punct(jp)==punct(ko),(m,i,'부호',punct(jp),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 nums=jp
 if m=='NIVINN_1.DAT'and i in [25,35]:
  assert '1泊100'in jp and'하룻밤'in ko and'100길'in ko;nums=jp.replace('1泊','하룻밤');numbers.append({'field':m,'string_id':i,'source':'1泊','proposal':'하룻밤','reason':'한 밤이라는 수는 한국어로 보존하고100길은 그대로 유지.'})
 assert re.findall(r'\d+',nums)==re.findall(r'\d+',ko),(m,i,'숫자')
 if '手にいれた!'in jp or '手に入れた!'in jp:assert '손에 넣었다!'in ko;stats['acquisition']+=1
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
  pages=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in (jp,ko)];start,end=raw[4:6];count=end-start+1
  assert len(pages[0])-count==start
  assert [len(s)-len(s.lstrip(' '))for s in pages[0][-count:]]==[len(s)-len(s.lstrip(' '))for s in pages[1][-count:]]
  checks.append('ASK '+ask['bytes']+'.');stats['ask_calls']+=1
 by_disc={str(d+1):next(t for t in all_discs[d][m]if t['string_id']==i)for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:
  assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/nibel-reading-plan-114.json','status':'draft','apply':False})
for m,rs in data.items():
 for r in rs:
  if not r['original_references']:
   held.append({'field':m,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':[],'current':r['korean'],'current_by_disc':{str(d+1):all_discs[d][m][r['string_id']]['korean']for d in range(3)},'current_hex_by_disc':{str(d+1):all_discs[d][m][r['string_id']]['patched_hex']for d in range(3)},'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','reason':'保存 문구는 읽었으나 이 지도 직접 호출이 없어 보류.전역 미사용으로 단정하거나 원문·빈 현재를 새로 활성화하지 않음.'.replace('保存','저장')})
  elif r['string_id']in plan['maps'][m]['published_before_114_ids']:prior.append([m,r['string_id']])
assert len(held)==5 and len(prior)==25 and stats['acquisition']==3 and stats['ask_calls']==4 and stats['edit']+stats['keep']==58,stats
variants={}
for key in ['korean','patched_hex','patched_windows']:
 locations=[];pairs={}
 for m,rs in data.items():
  for r in rs:
   values=[d[m][r['string_id']][key]for d in all_discs]
   if any(v!=values[0]for v in values[1:]):locations.append([m,r['string_id']])
   for a,b in [(0,1),(1,2),(0,2)]:
    if values[a]!=values[b]:pairs.setdefault(f'{a+1}-{b+1}',[]).append([m,r['string_id']])
 variants[key]={'locations':locations,'pairs':pairs}
lookup={(r['field'],r['string_id']):r for r in exports};one=lookup['NIVINN_1.DAT',36];two=lookup['NIV_W.DAT',14]
assert one['japanese']==two['japanese']and one['japanese_hex']==two['japanese_hex']and one['text']==two['text']
old=next(r for r in load('events-batch-111-proposals.json')if r['field']=='COSMIN6.DAT'and r['string_id']==1);new=lookup['NIV_W.DAT',16]
assert old['japanese']==new['japanese']and old['japanese_hex']==new['japanese_hex']and old['text']==new['text']
assert lookup['NIV_W.DAT',13]['current']==''and lookup['NIV_W.DAT',13]['current_by_disc']['2']
checks={'direct_rows':58,'stats':dict(stats),'stats_basis':'디스크1 현재와 비교.2·3의 마인드 업 및 후반 상점 장문은 별도 현재 열에 보존.','held':5,'already_published_not_recounted':prior,'width_warnings':warns,'acquisition':3,'ask_calls':4,'original_all3_equal':True,'current_variants':variants,'all_disc_minimum_width_used':True,'controls_punctuation_indent_english_checks':True,'punctuation_exceptions':[],'numeric_display_exceptions':numbers,'raw_official_reference_count':len(refs),'individual_reference_uses':sum(len(r['official_reference_rows'])for r in exports),'same_blackcloak_exclamation_JP_hex_KO':True,'same_elixir_111_JP_hex_KO':True,'blank_current_original_reference_location':['NIV_W.DAT',13],'blank_disc1_late_text_not_claimed_runtime_error':True,'source_read_slots_region_this_review':125,'current_read_slots_region_this_review':125,'cached_slots_region':5773,'region_unread_slots_this_review':5648,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for name,obj in [('events-batch-114-proposals.json',exports),('events-batch-114-held.json',held),('events-batch-114-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토58',dict(stats),'보류5','기존25중복제외','폭',len(warns),'공식원시행',len(refs),'현재변형',{k:len(v['locations'])for k,v in variants.items()})
for row in warns:print('폭',row)
