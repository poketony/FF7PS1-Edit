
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
data={n:rs for n,rs in data.items()if n in {'SETO1.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-109.txt").read_text(encoding="utf-8-sig").splitlines():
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
refs=load('cosmo-official-references-109.json');ref_index={r['id']:r for r in refs}
ref_ids={2:['$C2910_MAIN_7700_0100_00_bgh'],5:['$C2910_MAIN_7700_0300_00_red'],6:['$C2910_MAIN_7700_0100_00_bgh'],7:['$C2910_MAIN_7700_0100_00_bgh','$C2910_MAIN_7700_0400_00_bgh'],10:['$C2910_MAIN_7700_0600_00_red'],11:['$C2910_MAIN_7700_0700_00_bgh','$C2910_MAIN_7700_0710_00_bgh'],12:['$C2910_MAIN_7700_0710_00_bgh'],15:['$C2910_MAIN_7700_1400_00_bgh'],17:['$C2910_MAIN_7700_1600_00_bgh'],18:['$C2910_MAIN_7700_1700_00_bgh','$C2910_MAIN_7700_1900_00_bgh','$C2910_MAIN_7700_2000_00_bgh'],19:['$C2910_MAIN_7700_2000_00_bgh'],22:['$C2910_MAIN_7700_2200_00_bgh','$C2910_MAIN_7700_2300_00_bgh','$C2910_MAIN_7700_2400_00_bgh'],23:['$C2910_MAIN_7700_2100_00_red'],29:['$C2910_MAIN_7700_3000_00_red','$C2910_MAIN_7700_3100_00_red','$C3010_MAIN_3000_0300_00_red'],31:['$C2910_MAIN_8000_0500_00_red']}
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==32
stats=Counter();warns=[];exports=[];punct_ex=[];number_ex=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어')
 compare=jp
 if i==4:
  assert jp.count('見るがいいナナキ')==1;compare=jp.replace('見るがいいナナキ','見るがいい、ナナキ');punct_ex.append({'field':m,'string_id':i,'added_comma_count':1,'reason':'한국어에서 이름을 부르는 말의 호흡을 명확히 하는 호격 쉼표. 원래 좋은 현행의 부호 유지.'})
 if i==14:
  assert jp.count('わしら、2人')==1;compare=jp.replace('わしら、2人','わしら2人');punct_ex.append({'field':m,'string_id':i,'omitted_comma_count':1,'reason':'우리 둘이라는 한국어 명사구를 억지로 끊지 않음.'})
 if i==21:
  assert jp.count('ホーホーホウ、じゃ')==1;compare=jp.replace('ホーホーホウ、じゃ','ホーホーホウじゃ');punct_ex.append({'field':m,'string_id':i,'omitted_comma_count':1,'reason':'웃음 뒤 어미를 앞 문장을 포함한 노인 말투로 옮기고 새 뜻의 말을 억지로 보충하지 않음.'})
 assert punct(compare)==punct(ko),(m,i,'부호',punct(compare),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 number_jp=jp
 if i in [9,11,12,14]:
  src,dst={9:('たった1人','홀로'),11:('2人','두 사람'),12:('1人','혼자'),14:('2人','둘')}[i]
  assert src in jp and dst in ko;number_jp=jp.replace(src,dst);number_ex.append({'field':m,'string_id':i,'source':src,'proposal':dst,'reason':'자연스러운 사람 수 표현으로 뜻과 범위를 유지.'})
 assert re.findall(r'\d+',number_jp)==re.findall(r'\d+',ko),(m,i,'숫자')
 assert not r['ask']
 by_disc={str(d+1):next(t for t in all_discs[d][m]if t['string_id']==i)for d in range(3)}
 for k in ['japanese','japanese_hex','original_references','korean','patched_windows']:
  assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert by_disc['2']['patched_hex']==by_disc['3']['patched_hex']
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get(i,[])],'reading_evidence':'work/cosmo-reading-plan-109.json','status':'draft','apply':False})
assert stats=={'keep':12,'edit':20},stats
lookup={r['string_id']:r for r in exports}
assert lookup[17]['text'].split('「',1)[1].removesuffix('」')==ref_index['$C2910_MAIN_7700_1600_00_bgh']['kr_text']
assert ref_index['$C2910_MAIN_7700_3100_00_red']['kr_text']in lookup[29]['text']
old=next(r for r in load('events-batch-103-proposals.json')if r['field']=='BUGIN2.DAT'and r['string_id']==36)
assert '聞くのじゃ、ナナキ'in old['japanese']and '듣거라, 나나키'in old['text']
checks={'direct_rows':32,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':0,'ask_calls':0,'original_all3_equal':True,'current_text_all3_equal':True,'current_byte_variant_ids':[11],'current_windows_all3_equal':True,'current_discs2_3_equal':True,'all_disc_minimum_width_used':True,'controls_punctuation_indent_english_checks':True,'punctuation_exceptions':punct_ex,'numeric_display_exceptions':number_ex,'raw_official_reference_count':len(refs),'individual_reference_uses':sum(len(r['official_reference_rows'])for r in exports),'official_same_words_punctuation_only_locations':[17,29],'callback_103_phrase_verified':True,'original_read_slots_region':469,'current_read_slots_this_batch':32,'newly_read_region_slots':0,'current_region_slots_read':332,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for name,obj in [('events-batch-109-proposals.json',exports),('events-batch-109-held.json',[]),('events-batch-109-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토32',dict(stats),'보류0','폭',len(warns),'공식원시행',len(refs))
for row in warns:print('폭',row)
