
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
data={n:rs for n,rs in data.items()if n in {'BUGIN1B.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-106.txt").read_text(encoding="utf-8-sig").splitlines():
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
refs=load('cosmo-official-references-106.json');ref_index={r['id']:r for r in refs}
huge=['$C2510_MAIN_1500_0100_00_ruf','$C2510_MAIN_1500_1300_00_scr']
kind={7:'$menu_Manual_Materia_Ability_Title',8:'$menu_Manual_Materia_Magic_Title',9:'$menu_DlcMenu_Category_SummonMateria'}
ref_ids={i:huge for i in [1,3,4,5,6,23]}
ref_ids.update({i:[key]for i,key in kind.items()})
ref_ids.update({10:['$Item_M_SUM_005'],11:[kind[7]],12:[kind[8]],13:[kind[9]],14:[kind[7],'$Item_M_COM_001','$Item_M_COM_002'],18:['$Item_M_SUM_005']+[r['id']for r in refs if 'バハムート改'in r['jp_text']]})
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==24,(len(plans),set(plans)^expected)
exports=[];warns=[];stats=Counter();comma_exceptions=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어')
 compare_jp=jp
 if i in [14,16,17]:
  assert jp.count('ひとつ、')==1
  compare_jp=jp.replace('ひとつ、','ひとつ')
  comma_exceptions.append({'field':m,'string_id':i,'omitted_comma_count':1,'reason':'수량 부사어 하나 손에 넣습니다의 자연스러운 연결. 다른 부호는 보존.'})
 assert punct(compare_jp)==punct(ko),(m,i,'부호',punct(compare_jp),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어',literal(jp),literal(ko))
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'숫자')
 if '手にいれた!'in jp:assert '손에 넣었다!'in ko;stats['acquisition']+=1
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
  pages=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in (jp,ko)]
  start,end=raw[4:6];count=end-start+1
  assert all(len(t)>=count for t in pages)
  assert [len(s)-len(s.lstrip(' '))for s in pages[0][-count:]]==[len(s)-len(s.lstrip(' '))for s in pages[1][-count:]]
  assert len(pages[0])-count==start,(i,'ASK시작행')
  checks.append('ASK '+ask['bytes']+'.');stats['ask_calls']+=1
 by_disc={str(d+1):next(t for t in all_discs[d][m]if t['string_id']==i)for d in range(3)}
 for k in ['japanese','japanese_hex','original_references','korean']:
  assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 for k in ['patched_hex','patched_windows']:assert by_disc['2'][k]==by_disc['3'][k],(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get(i,[])],'reading_evidence':'work/cosmo-reading-plan-106.json','status':'draft','apply':False})
checks={'direct_rows':24,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':stats['acquisition'],'ask_calls':stats['ask_calls'],'original_all3_equal':True,'current_text_all3_equal':True,'current_byte_variant_ids':[i for i in range(24)if all_discs[0]['BUGIN1B.DAT'][i]['patched_hex']!=all_discs[1]['BUGIN1B.DAT'][i]['patched_hex']],'current_window_variant_ids':[i for i in range(24)if all_discs[0]['BUGIN1B.DAT'][i]['patched_windows']!=all_discs[1]['BUGIN1B.DAT'][i]['patched_windows']],'current_discs2_3_equal':True,'all_disc_minimum_width_used':True,'controls_punctuation_indent_english_numeric_checks':True,'punctuation_exceptions':comma_exceptions,'raw_official_reference_count':len(refs),'individual_reference_uses':sum(len(r['official_reference_rows'])for r in exports),'original_read_slots_region':469,'current_read_slots_this_batch':24,'newly_read_region_slots':0,'current_region_slots_read':249,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
assert stats['acquisition']==4 and stats['ask_calls']==7 and stats['edit']==18 and stats['keep']==6,stats
for name,obj in [('events-batch-106-proposals.json',exports),('events-batch-106-held.json',[]),('events-batch-106-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토24',dict(stats),'보류0','폭',len(warns),'공식원시행',len(refs))
for row in warns:print('폭',row)
