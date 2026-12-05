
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
data={n:rs for n,rs in data.items()if n in {'BUGIN1C.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-104.txt").read_text(encoding="utf-8-sig").splitlines():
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
evidence=load('cosmo-reading-plan-104.json');refs=load('cosmo-official-references-104.json')
ref_index={r['id']:r for r in refs}
ref_ids={('BUGIN1C.DAT',1):['$C2910_MAIN_2200_0100_00_art'],('BUGIN1C.DAT',6):['$C2910_MAIN_2100_0100_00_bgh','$C2910_MAIN_2100_0200_00_bgh'],('BUGIN1C.DAT',7):['$C2910_MAIN_2200_0300_00_art'],('BUGIN1C.DAT',18):['$C2910_MAIN_2200_0800_00_bgh','$C2910_MAIN_2200_0900_00_bgh','$C2910_MAIN_2200_1000_00_bgh','$C2910_MAIN_2200_1010_00_bgh'],('BUGIN1C.DAT',19):['$C2910_MAIN_2200_1100_00_bgh'],('BUGIN1C.DAT',21):['$C2910_MAIN_2200_1300_00_bgh','$C2910_MAIN_2200_1400_00_bgh','$C2910_MAIN_2200_1500_00_bgh'],('BUGIN1C.DAT',26):['$C2910_MAIN_2200_1800_00_bgh'],('BUGIN1C.DAT',27):['$C2910_MAIN_2200_1900_00_bgh'],('BUGIN1C.DAT',29):['$C2910_MAIN_2200_0500_00_bgh','$C2910_MAIN_2300_0100_00_bgh'],('BUGIN1C.DAT',31):['$C2910_MAIN_2300_0400_00_bgh'],('BUGIN1C.DAT',32):['$C2910_MAIN_2300_0200_00_cld'],('BUGIN1C.DAT',33):['$C2910_MAIN_2300_0400_00_bgh','$C2910_MAIN_2300_0410_00_bgh','$C2910_MAIN_2300_0500_00_tif','$C2910_MAIN_2300_0600_00_tif']}
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==31,(len(plans),set(plans)^expected)
stats=Counter();warns=[];exports=[];held=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 if i==23:
  assert punct(jp).count(',')==punct(ko).count(',')+1
  assert [v for v in punct(jp)if v!=',']==[v for v in punct(ko)if v!=',']
 else:assert punct(jp)==punct(ko),(m,i,'부호',punct(jp),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for text_label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,text_label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'숫자')
 if '手にいれた!'in jp or '手に入れた!'in jp:assert '손에 넣었다!'in ko
 for q in r['ask']:
  raw=bytes.fromhex(q['bytes']);assert raw[0]==0x48 and raw[3]==i
  parts=[t.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for t in (jp,ko)]
  start,end=raw[4:6];count=end-start+1
  assert all(len(t)>=count for t in parts)
  assert [len(s)-len(s.lstrip(' '))for s in parts[0][-count:]]==[len(s)-len(s.lstrip(' '))for s in parts[1][-count:]]
  if len(parts[0])-count!=start:checks.append('원본 ASK 행 번호와 표시 줄 수가 다름. 원래 바이트·선택지·들여쓰기 보존. 실제 커서 확인 필요.')
  checks.append('ASK '+q['bytes']+'.');stats['ask']+=1
 if ko!=prev:
  wins=[v['width']for v in r['patched_windows']]or[v[1][2]for v in r['reference_windows']if v]
  display=min(wins,default=320);proposed=width(ko);current=width(prev)
  if proposed>display-16 and proposed>current:
   warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 by_disc={str(d+1):next(t for t in all_discs[d][m]if t['string_id']==i)for d in range(3)}
 for k in ('japanese','japanese_hex','original_references','korean','patched_hex'):assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not r['unmapped_korean_glyphs']
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:q['korean']for d,q in by_disc.items()},'current_hex_by_disc':{d:q['patched_hex']for d,q in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[s]for s in ref_ids.get((m,i),[])],'reading_evidence':'work/cosmo-reading-plan-104.json','status':'draft','apply':False})
for m,rs in data.items():
 for r in rs:
  if not r['original_references']:held.append({'field':m,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','reason':'이 지도에서 직접 대사·지도명 호출이 없는 저장 슬롯. 미사용으로 전역 단정하거나 새로 활성화하지 않음.'})
assert len(held)==3
checks={'direct_rows':31,'stats':dict(stats),'held':3,'width_warnings':warns,'acquisition':0,'original_and_current_text_and_bytes_all3_equal':True,'controls_punctuation_indent_english_numeric_checks':True,'punctuation_exceptions':[{'field':'BUGIN1C.DAT','string_id':23,'omitted_comma_count':1,'reason':'때가 되어 죽으면을 한국어 한 절로 연결. 원래 그리고, 및 다른 부호·제어 보존.'}],'raw_official_reference_count':len(refs),'individual_reference_uses':sum(len(r['official_reference_rows'])for r in exports),'original_read_slots_region':469,'current_read_slots_this_batch':34,'current_region_slots_read':172,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for fn,obj in [('events-batch-104-proposals.json',exports),('events-batch-104-held.json',held),('events-batch-104-checks.json',checks)]:
 (workspace/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토31',dict(stats),'보류',len(held),'폭',len(warns),'공식원시행',len(refs))
for v in warns:print('폭',v)
