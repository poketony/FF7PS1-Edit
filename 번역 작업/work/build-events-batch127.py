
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
reading_plan=json.loads((workspace/'nibel-reading-plan-127.json').read_text(encoding='utf-8-sig'))
data={m:[r for r in rs if r['string_id']in reading_plan['selected_batch_127_ids'][m]]for m,rs in json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8')).items()if m in reading_plan['selected_batch_127_maps']}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-127.txt").read_text(encoding="utf-8-sig").splitlines():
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
refs=load('nibel-official-references-127.json');ref_index={r['id']:r for r in refs}
ref_ids={('NIVL_B12.DAT',4):['$C1910_MAIN_2600_0300_00_zng','$C1910_MAIN_7120_0100_00_zng'],('NIVL_B12.DAT',5):['$C1910_MAIN_7120_0200_00_zng'],('NIVL_B12.DAT',9):['$C1910_MAIN_7300_0100_00_mma']}
expected={(m,i)for m,ids in reading_plan['selected_batch_127_ids'].items()for i in ids};assert set(plans)==set(rows)==expected and len(expected)==37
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
 if proposed>display or (ko!=prev and proposed>display-16):
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 표현·원작 줄을 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'기발행35동일원문·바이트한국어와현대공식잔간·사진가발화를대조.실제어구가같고표시따옴표만다른쌍은한국어어구를맞추고원작형태를보존.','reading_evidence':'work/nibel-reading-plan-127.json','status':'draft','apply':False})
lookup={(r['field'],r['string_id']):r for r in exports}
source=load('events-extraction-nibel-revisit-disc1.json');b1={r['string_id']:r for r in source['NIVL_B1.DAT']};oldplans={};section=None
for l in (workspace/'events-batch-35.txt').read_text('utf-8-sig').splitlines():
 if l.startswith('['):section=l[1:-1]+'.DAT'
 elif section=='NIVL_B1.DAT'and'|'in l:
  i,*cols=l.split('|');oldplans[int(i)]=cols
published=next(Path('outputs').glob('35-*.md')).read_text('utf-8-sig');anchors=[]
for i in [0,2,3,4,5,6,7,8,9,10]:
 r=lookup['NIVL_B12.DAT',i];old=b1[i];cols=oldplans[i];ko=old['korean']if cols[0]=='@'else cols[0].replace('↵','\n');assert all(r[k]==old[k]for k in ['japanese','japanese_hex'])and r['text']==ko
 section=None;matched=[]
 for l in published.splitlines():
  if l.startswith('##')and'.DAT'in l:section=re.search(r'[A-Z0-9_]+\.DAT',l).group()
  if section=='NIVL_B1.DAT'and l.startswith(f'| **{i}**'):matched.append(l)
 assert len(matched)==1 and (ko.replace('\n','↵')in matched[0]or ko.replace('\n','↵').replace('↵ ','↵␠')in matched[0]),i
 anchors.append({'previous_output':35,'previous_field':'NIVL_B1.DAT','new_field':'NIVL_B12.DAT','string_id':i,'JP_hex_KO_equal':True})
for i in range(11,23):assert all(lookup['NIVL_B1.DAT',i][k]==lookup['NIVL_B12.DAT',i][k]for k in ['japanese','japanese_hex','text'])
a=lookup['NIVL_B1.DAT',23];b=lookup['NIVL_B12.DAT',23]
for k in ['japanese','text']:assert a[k].replace('{NEW}\n「','{NEW}\n ',1)==b[k]
aa=a['japanese_hex'].split();bb=b['japanese_hex'].split();diff=[(i,x,y)for i,(x,y)in enumerate(zip(aa,bb))if x!=y];assert len(aa)==len(bb)==52 and diff==[(29,'DD','3F')]
assert '이 정도일 줄은'in lookup['NIVL_B12.DAT',16]['text']and'대단'in lookup['NIVL_B12.DAT',16]['current']and'대단'not in lookup['NIVL_B12.DAT',16]['text']
assert lookup['NIVL_B12.DAT',24]['text']=='{CLOUD}\n「나는……」'
by_all=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]]
selected_variants={k:[[m,i]for m,i in rows if len({json.dumps(d[m][i][k],sort_keys=True)for d in all_discs})>1]for k in ['korean','patched_hex','patched_windows']}
all_refs=[(m,r['string_id'])for m in data for r in source[m]if r['original_references']]
all_variants={k:[[m,i]for m,i in all_refs if len({json.dumps(d[m][i][k],sort_keys=True)for d in by_all})>1]for k in ['korean','patched_hex','patched_windows']}
assert len(all_refs)==47 and len(selected_variants['korean'])==14 and len(all_variants['korean'])==16
checks={'direct_rows':37,'stats':dict(stats),'acquisition':0,'ask_calls':0,'selected_source_current_all3':37,'selected_maps_original_direct_total':47,'prior_direct_context_read_published35':10,'selected_maps_cached_records':49,'selected_maps_source_unread':2,'selected_maps_source_unread_ids':{'NIVL_B1.DAT':[1],'NIVL_B12.DAT':[1]},'source_controls_newlines_punctuation_indent_english_numbers':True,'original_all3_equal':True,'source_valid_read_region':825,'source_verified_nontext_region':2,'source_unread_region':4946,'current_read_region':827,'official_raw_rows':4,'official_selected_rows_read':4,'comparison_pairs':4,'raw_full_entry_exact_official':0,'previous35_JP_hex_KO_equal':anchors,'new_JP_hex_KO_equal_pairs':12,'new_same_words_different_quote_pair_23':True,'pair23_single_original_byte_difference':diff,'B12_memory_branch_original_stage04a0_to04a2_then0144_verified':True,'anonymous_names_not_added':True,'current_variants_selected37':selected_variants,'current_variants_read_direct47':all_variants,'width_warnings':warns,'all_estimated_overflows_included':True,'soft_margin_rule':'창초과는전부/변경문구는현행보다길어지지않아도여유16px미만표시','proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for fn,obj in [('events-batch-127-proposals.json',exports),('events-batch-127-held.json',[]),('events-batch-127-checks.json',checks)]: (workspace/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토37',dict(stats),'폭',warns,'기발행일치10·새쌍12+형태쌍1','현재차이선정14/독해16')
