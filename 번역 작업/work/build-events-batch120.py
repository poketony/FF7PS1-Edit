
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
data={m:rs for m,rs in json.loads((workspace/'events-extraction-zack-escape-disc1.json').read_text('utf-8')).items()if m in {'ZTRUCK.DAT','MIDGAL.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-120.txt").read_text(encoding="utf-8-sig").splitlines():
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
refs=load('nibel-official-references-120.json');ref_index={r['id']:r for r in refs}
ref_ids={('ZTRUCK.DAT',29):['$C3010_MAIN_0700_1200_00_zax'],('ZTRUCK.DAT',33):['$C3010_MAIN_1000_0110_00_zax'],('ZTRUCK.DAT',38):['$C1910_MAIN_0200_0800_00_zax'],('ZTRUCK.DAT',40):['$C3010_MAIN_1000_0300_00_zax'],('MIDGAL.DAT',4):['$menu_EnemyBookText_EN0000_00_SecuritySoldier_Standard'],('MIDGAL.DAT',6):['$C3010_MAIN_0700_0200_00_zax']}
expected={(m,i)for m,rs in all_discs[0].items()for i,r in rs.items()if r['original_references']}
assert set(plans)==expected and len(expected)==38 and len(rows)==48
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'실제 일본어·화자·사건을 비교.이번현대원시자료는직업명/말투/관련상황참고이며문장전체일치로판정하지않음.CC정식한국어직접대본미확보.','reading_evidence':'work/nibel-reading-plan-120.json','status':'draft','apply':False})
assert stats=={'edit':37,'keep':1}
lookup={(r['field'],r['string_id']):r for r in exports}
for i in [29,33,40]:assert '해결사'in lookup['ZTRUCK.DAT',i]['text']and'만능'not in lookup['ZTRUCK.DAT',i]['text']
assert lookup['ZTRUCK.DAT',19]['text'].splitlines()[1]==lookup['ZTRUCK.DAT',34]['text'].splitlines()[1]
assert '우리는'in lookup['ZTRUCK.DAT',40]['text']and'보수만 맞으면'in lookup['ZTRUCK.DAT',33]['text']
assert lookup['ZTRUCK.DAT',9]['japanese']==lookup['ZTRUCK.DAT',9]['text']
for i in [33,36,38,40]:lookup['ZTRUCK.DAT',i].update(status='draft_pending_CC_official_direct_comparison',uncertainties=['원작/현대연결은검토했으나CC정식일본어·한국어대응원시본문은아직확보하지못함.인터넷재인용을완전일치근거로쓰지않음.'])
held=[]
for m,rs in all_discs[0].items():
 for i,r in rs.items():
  if not r['original_references']:held.append({'field':m,'string_id':i,'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_by_disc':{str(d+1):all_discs[d][m][i]['korean']for d in range(3)},'text':'','status':'held_not_called_here','reason':'원문·현재를읽었으나이지도직접호출없음.전체공유대사의전역미사용을뜻하지않고새번역완료로세지않음.','apply':False})
assert len(held)==10
variants={}
for key in ['korean','patched_hex','patched_windows']:
 loc=[]
 for m,rs in all_discs[0].items():
  for i,r in rs.items():
   vals=[d[m][i][key]for d in all_discs]
   if any(v!=vals[0]for v in vals[1:]):loc.append([m,i])
 variants[key]=loc
checks={'direct_rows':38,'stats':dict(stats),'acquisition':0,'ask_calls':0,'held_in_draft_maps':10,'prior_same_feeding_line_118_not_recounted':[['SININB35.DAT',3]],'source_current_records_read_draft_maps':48,'station_context_records_read_reserved_121':32,'outside_three_maps_read':80,'region_additional_shared_records_read':23,'region_source_valid_read':555,'region_source_verified_nontext':2,'region_source_unread':5216,'region_current_read':557,'original_all3_equal':True,'source_controls_newlines_punctuation_indent_english_numbers':True,'raw_official_refs':6,'comparison_pairs':3,'raw_full_entry_exact_official':0,'profession_mercenary_official_Korean':'해결사','same_JP_call_to_Cloud_19_34_Korean':True,'I_to_we_shift_preserved':True,'drivers_whatever_pun_and_mercenary_repetition_preserved':True,'source_reward_condition_preserved':True,'current_variants_within_read48':variants,'pending_CC_direct_comparison_ids':[33,36,38,40],'width_warnings':warns,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for name,obj in [('events-batch-120-proposals.json',exports),('events-batch-120-held.json',held),('events-batch-120-checks.json',checks)]: (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토38',dict(stats),'폭',len(warns),'보류10')
for r in warns:print('폭',r)
