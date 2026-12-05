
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
data={n:rs for n,rs in data.items()if n in {'GIDUN_1.DAT','GIDUN_2.DAT','GIDUN_3.DAT','GIDUN_4.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-108.txt").read_text(encoding="utf-8-sig").splitlines():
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
refs=load('cosmo-official-references-108.json');ref_index={r['id']:r for r in refs}
laugh=['$C2910_MAIN_1700_0200_00_bgh','$C2910_MAIN_7700_4000_00_bgh']
ref_ids={('GIDUN_1.DAT',1):laugh,('GIDUN_1.DAT',3):['$C3010_MAIN_2000_0400_00_ntk','$C3010_MAIN_2500_0600_00_ntk','$COSME_QST_04_1100_3200_00_red'],('GIDUN_1.DAT',11):['$tk_slu5b_45_0552_0010_mbn_0'],('GIDUN_2.DAT',5):['$item_atel'],('GIDUN_4.DAT',6):['$item_hiatel']}
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==32
stats=Counter();warns=[];exports=[];held=[];punct_ex=[];number_ex=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어')
 compare=jp
 if(m,i)==('GIDUN_4.DAT',3):
  assert jp.count('あと少し、じゃな')==1;compare=jp.replace('あと少し、じゃな','あと少しじゃな');punct_ex.append({'field':m,'string_id':i,'omitted_comma_count':1,'reason':'말끝 앞 쉼표를 한국어 문장 안에서 억지로 끊지 않기 위해 생략.'})
 assert punct(compare)==punct(ko),(m,i,'부호',punct(compare),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 number_jp=jp
 if(m,i)==('GIDUN_4.DAT',1):
  assert jp.count('1人')==1 and '홀로'in ko;number_jp=jp.replace('1人','홀로');number_ex.append({'field':m,'string_id':i,'source':'1人','proposal':'홀로','reason':'자연스러운 사람 수 표현. 뜻과 범위는 유지.'})
 assert re.findall(r'\d+',number_jp)==re.findall(r'\d+',ko),(m,i,'숫자')
 if '手にいれた!'in jp:assert '손에 넣었다!'in ko;stats['acquisition']+=1
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
  pages=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in (jp,ko)];start,end=raw[4:6];count=end-start+1
  assert len(pages[0])-count==start
  assert [len(s)-len(s.lstrip(' '))for s in pages[0][-count:]]==[len(s)-len(s.lstrip(' '))for s in pages[1][-count:]]
  checks.append('ASK '+ask['bytes']+'.');stats['ask_calls']+=1
 by_disc={str(d+1):next(t for t in all_discs[d][m]if t['string_id']==i)for d in range(3)}
 for k in ['japanese','japanese_hex','original_references','korean']:
  assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 for k in ['patched_hex','patched_windows']:assert by_disc['2'][k]==by_disc['3'][k]
 assert by_disc['1']['patched_windows']==by_disc['2']['patched_windows']
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/cosmo-reading-plan-108.json','status':'draft','apply':False})
for m,rs in data.items():
 for r in rs:
  if not r['original_references']:
   held.append({'field':m,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':[],'current':r['korean'],'current_by_disc':{str(d+1):all_discs[d][m][r['string_id']]['korean']for d in range(3)},'current_hex_by_disc':{str(d+1):all_discs[d][m][r['string_id']]['patched_hex']for d in range(3)},'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','reason':'이 지도에서 직접 호출이 없는 저장 문구.4·5의 설명은 다음 지도2/1에서 확장해 실제 호출된다. 전역 미사용 단정·새 활성화 없이 보류.'})
assert stats=={'keep':14,'edit':18,'ask_calls':4,'acquisition':7}and len(held)==3,stats
cap=next(r for r in load('events-batch-100-proposals.json')if r.get('field')=='GONJUN1.DAT'and r.get('string_id')==10)
for pair in [('GIDUN_1.DAT',12),('GIDUN_3.DAT',7)]:
 row=next(r for r in exports if(r['field'],r['string_id'])==pair);assert row['japanese']==cap['japanese']and row['japanese_hex']==cap['japanese_hex']and row['text']==cap['text']
checks={'direct_rows':32,'stats':dict(stats),'held':3,'width_warnings':warns,'acquisition':7,'ask_calls':4,'original_all3_equal':True,'current_text_all3_equal':True,'current_byte_variant_locations':[['GIDUN_1.DAT',3],['GIDUN_1.DAT',11],['GIDUN_2.DAT',1]],'current_window_variant_locations':[],'current_discs2_3_equal':True,'all_disc_minimum_width_used':True,'controls_punctuation_indent_english_checks':True,'punctuation_exceptions':punct_ex,'numeric_display_exceptions':number_ex,'raw_official_reference_count':len(refs),'individual_reference_uses':sum(len(r['official_reference_rows'])for r in exports),'original_read_slots_region':469,'current_read_slots_this_batch':35,'newly_read_region_slots':35,'current_region_slots_read':332,'same_capacity_100_verified':True,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for name,obj in [('events-batch-108-proposals.json',exports),('events-batch-108-held.json',held),('events-batch-108-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토32',dict(stats),'보류3','폭',len(warns),'공식원시행',len(refs))
for row in warns:print('폭',row)
