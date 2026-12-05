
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
data=json.loads((workspace/'events-extraction-cosmo-disc1.json').read_text('utf-8'))
data={n:rs for n,rs in data.items()if n in {'COS_BTM2.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-112.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
refs=load('cosmo-official-references-112.json');ref_index={r['id']:r for r in refs}
ref_ids={24:['$C2910_MAIN_4200_0100_00_red','$C2910_MAIN_4200_0200_00_red'],27:['$C2910_MAIN_4200_0900_00_red','$C2910_MAIN_4200_1000_00_red'],28:['$C2910_MAIN_5000_0600_00_bgh'],29:['$C2910_MAIN_5000_0700_00_red'],30:['$C2910_MAIN_5000_0500_00_red'],16:['$C2910_MAIN_4500_0200_00_art'],18:['$C2910_MAIN_4500_0200_00_art','$C2910_MAIN_4500_2200_00_art']}
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==54
stats=Counter();warns=[];exports=[];held=[];punct_ex=[];number_ex=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 compare=jp
 if i==14:
  compare=jp.replace('だよね」','だよね?」');punct_ex.append({'field':m,'string_id':i,'added_question_count':1,'reason':'だよね의 확인을 한국어 맞지?로 옮기는 현행 물음표 유지.'})
 if i==44:
  assert '修理、'in jp;compare=jp.replace('修理、','修理');punct_ex.append({'field':m,'string_id':i,'omitted_comma_count':1,'reason':'한국어 버기 수리가 끝났나 봐에서 주어·서술어 사이 쉼표를 억지로 만들지 않는 현행 호흡 유지.'})
 assert punct(compare)==punct(ko),(m,i,'부호',punct(compare),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 nums=jp
 if i in [30,33]:
  term='혼자'if i==30 else'한 사람';assert '1人'in jp and term in ko;nums=jp.replace('1人',term);number_ex.append({'field':m,'string_id':i,'source':'1人','proposal':term,'reason':'한 명이라는 수를 자연스러운 한국어로 보존.'})
 assert re.findall(r'\d+',nums)==re.findall(r'\d+',ko),(m,i,'숫자')
 if '手にいれた!'in jp or '手に入れた!'in jp:assert '손에 넣었다!'in ko;stats['acquisition']+=1
 assert not r['ask']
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get(i,[])],'reading_evidence':'work/cosmo-reading-plan-112.json','status':'draft','apply':False})
for m,rs in data.items():
 for r in rs:
  if not r['original_references']:
   held.append({'field':m,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':[],'current':r['korean'],'current_by_disc':{str(d+1):all_discs[d][m][r['string_id']]['korean']for d in range(3)},'current_hex_by_disc':{str(d+1):all_discs[d][m][r['string_id']]['patched_hex']for d in range(3)},'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','reason':'保存 문구는 읽었으나 이 지도의 직접 호출이 없어 보류. 전역 미사용이라고 단정하거나 빈 현재 본문에 원문을 새로 활성화하지 않음.'.replace('保存','저장')})
assert len(held)==2 and stats['acquisition']==1 and stats['edit']+stats['keep']==54,stats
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
cap=next(r for r in load('events-batch-103-proposals.json')if r['field']=='BUGIN2.DAT'and r['string_id']==44);new=next(r for r in exports if r['string_id']==51)
assert new['japanese']==cap['japanese']and new['japanese_hex']==cap['japanese_hex']and new['text']==cap['text']
checks={'direct_rows':54,'stats':dict(stats),'stats_basis':'디스크1 현재와 비교. 현재 한글은 세 디스크가 같음.','held':2,'width_warnings':warns,'acquisition':1,'ask_calls':0,'original_all3_equal':True,'current_variants':variants,'all_disc_minimum_width_used':True,'controls_punctuation_indent_english_checks':True,'punctuation_exceptions':punct_ex,'numeric_display_exceptions':number_ex,'raw_official_reference_count':len(refs),'individual_reference_uses':sum(len(r['official_reference_rows'])for r in exports),'same_acquisition_103_verified':True,'original_read_slots_region':469,'current_read_slots_this_batch':56,'newly_read_region_slots':56,'current_region_slots_read':469,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for name,obj in [('events-batch-112-proposals.json',exports),('events-batch-112-held.json',held),('events-batch-112-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토54',dict(stats),'보류2','폭',len(warns),'공식원시행',len(refs),'현재변형',{k:len(v['locations'])for k,v in variants.items()})
for row in warns:print('폭',row)
