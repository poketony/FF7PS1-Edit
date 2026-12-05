
from pathlib import Path
from collections import Counter
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text


workspace=Path("work")
data={m:rs for m,rs in json.loads((workspace/'events-extraction-zack-escape-disc1.json').read_text('utf-8')).items()if m in {'MDS7ST33.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-121.txt").read_text(encoding="utf-8-sig").splitlines():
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

load=lambda n:json.loads((workspace/n).read_text(encoding='utf-8-sig'))
all_discs=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-zack-escape-disc{d}.json').items()if m in data}for d in [1,2,3]]
refs=load('nibel-official-references-121.json');ref_index={r['id']:r for r in refs};aval=next(r['id']for r in refs if r['jp_text']=='アバランチ')
ref_ids={('MDS7ST33.DAT',20):['$ev_slum7_0080_0150_cld_0'],('MDS7ST33.DAT',25):['$menu_Loading_Character_Soldier_Title','$C3010_MAIN_0700_1200_00_zax'],('MDS7ST33.DAT',26):['$C1910_MAIN_8100_1200_00_tif'],('MDS7ST33.DAT',28):['$C1910_MAIN_8100_1200_00_tif'],('MDS7ST33.DAT',29):['$C1910_MAIN_8100_0300_00_tif'],('MDS7ST33.DAT',31):[aval]}
expected={(m,i)for m,rs in all_discs[0].items()for i,r in rs.items()if r['original_references']};assert set(plans)==expected and len(expected)==32 and len(rows)==32
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·〜]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 assert punct(jp)==punct(ko),(m,i,'부호',punct(jp),punct(ko))
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'영어/숫자')
 assert '手にいれた'not in jp and not r['ask']
 by_disc={str(d+1):all_discs[d][m][i]for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·원작 줄을 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'원시일본어·화자·상대·시점을비교.이번공식행은명칭/말투/관련설정참고이며문장전체일치가아니다.5年/５年과추가절의실제차이도기록.','reading_evidence':'work/nibel-reading-plan-121.json','status':'draft','apply':False})
lookup={r['string_id']:r for r in exports}
assert lookup[2]['text'].splitlines()[1].startswith('「………어떻게 해야 할지 몰랐어.')and lookup[31]['text'].splitlines()[1].startswith('「……어떻게 해야 할지 몰랐어.')
assert lookup[8]['text']=='{TIFA}\n「괜찮으세요?」'
assert lookup[20]['text']=='{CLOUD}\n「5년 만이야」'and lookup[24]['text']=='{TIFA}\n「사실은 7년 만이었어」'
assert '알고 있을 법한'in lookup[28]['text']and'모를 법한'in lookup[28]['text']and'거짓말'not in lookup[28]['text']
assert all('얘기'in page for page in lookup[25]['text'].split('{NEW}'))and len(lookup[25]['text'].split('{NEW}')[-1].lstrip('\n').splitlines())==1
assert lookup[31]['text'].count(',')==2 and'잘 지켜보고 싶었거든'in lookup[31]['text']
assert lookup[0]['text'].splitlines()[0]=='{TIFA}'and lookup[0]['current_by_disc']['2'].splitlines()[0]=='{TIFA}   'and lookup[0]['current_by_disc']['3'].splitlines()[0]=='{TIFA} '
variants={}
for key in ['korean','patched_hex','patched_windows']:
 loc=[]
 for m,rs in all_discs[0].items():
  for i,r in rs.items():
   vals=[d[m][i][key]for d in all_discs]
   if any(v!=vals[0]for v in vals[1:]):loc.append([m,i])
 variants[key]=loc
checks={'direct_rows':32,'stats':dict(stats),'acquisition':0,'ask_calls':0,'held':0,'source_current_read':32,'original_all3_equal':True,'source_controls_newlines_punctuation_indent_english_numbers':True,'official_raw_rows':6,'modern_year_candidates_read':21,'modern_related_scene_rows_read':58,'comparison_pairs':5,'raw_official_full_entry_exact':0,'same_JP_did_not_know_what_to_do_2_31_KO':True,'Tifa_before_recognition_honorific_8_preserved':True,'years_5_versus_7_preserved':True,'reported_SOLDIER_status_not_objectivized':True,'epistemic_hazu_not_moral_obligation':True,'current_added_line_in_25_removed':True,'current_name_space_disc2_3_not_copied':True,'native_TRNAD51_to_station_all3_equal':True,'native_station_to_JUNBIN3_verified':True,'routing_search_attempted_fields':787,'routing_search_disassembled_fields':702,'routing_failed_fields_still_unresolved':85,'routing_search_not_counted_as_prose_reading':True,'source_valid_read_region_unchanged':555,'source_verified_nontext_region':2,'source_unread_region':5216,'current_read_region':557,'current_variants_within_read32':variants,'width_warnings':warns,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for fn,obj in [('events-batch-121-proposals.json',exports),('events-batch-121-held.json',[]),('events-batch-121-checks.json',checks)]: (workspace/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토32',dict(stats),'폭',len(warns),'현재변형',variants)
for r in warns:print('폭',r)
