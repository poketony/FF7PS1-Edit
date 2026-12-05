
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
reading_plan=json.loads((workspace/'nibel-reading-plan-124.json').read_text(encoding='utf-8-sig'))
data={m:[r for r in rs if r['string_id']in reading_plan['selected_batch_124_ids'][m]]for m,rs in json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8')).items()if m in reading_plan['selected_batch_124_maps']}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-124.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()if m in data}for d in [1,2,3]]
refs=load('nibel-official-references-124.json');ref_index={r['id']:r for r in refs}
ref_ids={('NIV_TI3.DAT',5):['$C1910_MAIN_8900_0100_00_tif'],('NIV_TI4.DAT',23):['$C1910_MAIN_8900_0100_00_tif','$C1910_MAIN_8900_0300_00_tif'],('NIV_TI4.DAT',15):['$ev_town7_2250_0050_cld_0'],('NIV_TI4.DAT',26):['$ev_town7_2250_0080_tif_0'],('NIVL_E2.DAT',9):['$ev_town7_2250_0100_tif_0','$ev_town7_2250_0150_cld_0']}
expected={(m,i)for m,ids in reading_plan['selected_batch_124_ids'].items()for i in ids};assert set(plans)==set(rows)==expected and len(expected)==56
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·〜]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 punct_basis=ko
 assert punct(jp)==punct(punct_basis),(m,i,'부호',punct(jp),punct(ko))
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'영어/숫자')
 assert not r['ask']
 by_disc={str(d+1):all_discs[d][m][i]for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 표현·원작 줄을 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'원작과 현대의 실제 어구·화자·시점·말투를 대조. 친했던 관계와 신문·약속 모티프는 연결하되 다른 문구를 공식 완전 일치로 판정하지 않음.','reading_evidence':'work/nibel-reading-plan-124.json','status':'draft','apply':False})
lookup={(r['field'],r['string_id']):r for r in exports}
assert all(lookup['NIV_TI3.DAT',0][k]==lookup['NIV_TI4.DAT',0][k]for k in ['japanese','japanese_hex','text'])
assert lookup['NIV_TI4.DAT',30]['japanese'].count('」')==lookup['NIV_TI4.DAT',30]['text'].count('」')==2
assert '……'not in lookup['NIV_TI4.DAT',17]['text']
assert lookup['NIVL_E2.DAT',12]['text']=='{TIFA}\n「하지만, 너 자신은 믿지 못하고 있지……」'
variants={k:[[m,i]for m,i in rows if len({json.dumps(d[m][i][k],sort_keys=True)for d in all_discs})>1]for k in ['korean','patched_hex','patched_windows']}
assert variants['korean']==[['NIV_TI3.DAT',i]for i in [0,1,2,3,4,5,11]]
for r in exports:
 if r['field']=='NIV_TI3.DAT'and r['string_id']in [1,2]:r['uncertainties']=['익명 소년. 문맥과 내부 배우 참조를 구별하고 개인 이름을 확정하지 않음.']
 if r['field']=='NIV_TI4.DAT'and not r['japanese'].startswith('{'):
  r['checks'].append('원작 이름표 없는 형태 유지. 문맥상 목소리·내면 인용과 실제 표시 이름을 구별하며 실물 모델은 미검수.')
checks={'direct_rows':56,'stats':dict(stats),'acquisition':0,'ask_calls':0,'selected_source_current_all3':56,'source_current_newly_read_including_reserved_illusion':137,'reserved_illusion_context_not_published_here':81,'selected_maps_original_ref_total':56,'selected_maps_cached_records':88,'selected_maps_source_unread':32,'source_controls_newlines_punctuation_indent_english_numbers':True,'original_all3_equal':True,'source_valid_read_region':778,'source_verified_nontext_region':2,'source_unread_region':4993,'current_read_region':780,'official_raw_rows':6,'modern_related_scene_rows_read':22,'comparison_pairs':4,'raw_full_entry_exact_official':0,'same_JP_hex_KO_house_title':[['NIV_TI3.DAT',0],['NIV_TI4.DAT',0]],'intentional_repetitions':['NIV_TI4/6 ない/ない→없어/없어','NIV_TI4/9·13 바보→바보','NIV_TI4/11·12 어린애→어린애','NIV_TI4/16·17 어쩌면→어쩌면','NIVL_E2/11·12 티파의 믿음/클라우드 자신의 믿음 대조'],'source_extra_closing_quote_30_preserved':True,'current_variants_selected56':variants,'width_warnings':warns,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for fn,obj in [('events-batch-124-proposals.json',exports),('events-batch-124-held.json',[]),('events-batch-124-checks.json',checks)]: (workspace/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토56',dict(stats),'폭',warns,'현재본문차이',len(variants['korean']))
