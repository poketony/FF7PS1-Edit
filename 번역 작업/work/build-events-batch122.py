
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
reading_plan=json.loads((workspace/'nibel-reading-plan-122.json').read_text(encoding='utf-8-sig'))
data={m:[r for r in rs if r['string_id']in reading_plan['maps'][m]['source_read_ids_this_review']]for m,rs in json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8')).items()if m in reading_plan['selected_batch_122_maps']}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-122.txt").read_text(encoding="utf-8-sig").splitlines():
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
refs=load('nibel-official-references-122.json');ref_index={r['id']:r for r in refs};elixir=next(r['id']for r in refs if r['jp_text']=='エリクサー')
ref_ids={('MTNVL2.DAT',10):['$Item_E_ARM_2004'],('MTNVL2.DAT',11):['$Item_E_ACC_0027'],('MTNVL2.DAT',152):['$C2810_MAIN_1400_0210_00_tif'],('MTNVL2.DAT',153):['$C2810_MAIN_0800_0400_00_mmk'],('MTNVL2.DAT',154):['$C2810_MAIN_1400_0210_00_tif'],('MTNVL2.DAT',156):['$C2810_MAIN_1400_0600_00_tif'],('MTNVL2.DAT',157):['$C2810_MAIN_0800_0100_00_tif'],('NVDUN1.DAT',13):['$bt_Aps_Counter'],('NVDUN1.DAT',15):['$tk_slu5b_45_0261_0020_mbn_0'],('NVDUN2.DAT',18):[elixir],('NVDUN3.DAT',17):['$Item_M_SUP_002'],('NVDUN3.DAT',78):['$C2810_MAIN_1400_1700_00_tif']}
completed={}
for m in data:
 done=set()
 for k,v in reading_plan['maps'][m].items():
  if'published'in k and isinstance(v,list)and all(isinstance(i,int)for i in v):done.update(v)
 completed[m]=done
expected={(m,r['string_id'])for m,rs in data.items()for r in rs if r['original_references']and r['string_id']not in completed[m]}
assert set(plans)==expected and len(expected)==21 and len(rows)==44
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
 if'手にいれた'in jp or'手に入れた'in jp:assert '손에 넣었다!'in ko and jp.endswith('!')and ko.endswith('!');stats['acquisition']+=1
 assert not r['ask']
 by_disc={str(d+1):all_discs[d][m][i]for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·원작 줄을 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'원시일본어·화자·상대·시점을비교.같은명칭일치와다른장비의부분어휘용례를구별.어린시절/5년전기억회복을분리.','reading_evidence':'work/nibel-reading-plan-122.json','status':'draft','apply':False})
assert stats=={'keep':4,'edit':17,'acquisition':8}
lookup={(r['field'],r['string_id']):r for r in exports}
canon=load('event-translation-progress.json')['savepoint_identical_text_retrospective_107']['canonical_text'];old=next(r for r in load('events-batch-107-proposals.json')if r['field']=='COSIN1.DAT'and r['string_id']==5)
assert all(lookup['NVDUN1.DAT',21][k]==old[k]for k in ['japanese','japanese_hex','text'])and lookup['NVDUN1.DAT',21]['text']==canon
old=next(r for r in load('events-batch-118-proposals.json')if r['field']=='SININB42.DAT'and r['string_id']==0)
for m in ['NVDUN1.DAT','NVDUN3.DAT']:assert all(lookup[m,0][k]==old[k]for k in ['japanese','japanese_hex','text'])
old=next(r for r in load('events-batch-95-proposals.json')if r['field']=='GAMES_2.DAT'and r['string_id']==36)
assert all(lookup['NVDUN1.DAT',15][k]==old[k]for k in ['japanese','japanese_hex','text'])
assert '여럿이나 죽었거든'in lookup['MTNVL2.DAT',153]['text']and'죽었대'not in lookup['MTNVL2.DAT',153]['text']
assert lookup['MTNVL6B.DAT',37]['text']=='{TIFA}\n「그랬구나……{CLOUD}였네」'
assert '지켜봐 주고 있었네'in lookup['NVDUN3.DAT',78]['text']and'지켜줬어'not in lookup['NVDUN3.DAT',78]['text']
variants={}
for key in ['korean','patched_hex','patched_windows']:
 loc=[]
 for m,rs in data.items():
  for r in rs:
   i=r['string_id'];vals=[d[m][i][key]for d in all_discs]
   if any(v!=vals[0]for v in vals[1:]):loc.append([m,i])
 variants[key]=loc
for m,i in [('MTNVL2.DAT',10),('MTNVL2.DAT',11),('NVDUN1.DAT',14),('NVDUN4.DAT',16)]:lookup[m,i].update(status='draft_same_equipment_official_name_source_unverified',uncertainties=['동일장비전체이름의정식한국어직접출전미확인.다른장비부분어휘나공략을같은물품의공식표기증거로쓰지않음.'])
for i in [153,154]:lookup['MTNVL2.DAT',i].setdefault('uncertainties',[]).append('원작익명.어린시절일행중구체적인소년의이름을확정하지않음.')
checks={'direct_rows':21,'stats':dict(stats),'acquisition':8,'ask_calls':0,'held_within_read_direct44':0,'prior_direct_context_not_recounted':23,'source_current_read_selected_six_maps':44,'source_cached_selected_six_maps':1087,'source_unread_selected_six_maps':1043,'reactor_memory_3_read_reserved_for_later':[['NVMKIN1.DAT',i]for i in [147,148,149]],'source_valid_read_region':602,'source_verified_nontext_region':2,'source_unread_region':5169,'current_read_region':604,'original_all3_equal':True,'source_controls_newlines_punctuation_indent_english_numbers':True,'official_raw_rows':len(refs),'modern_child_related_scene_rows_read':50,'comparison_pairs':7,'raw_full_entry_exact_official':0,'canonical_save_JP_hex_KO_107_equal':True,'canonical_capacity_JP_hex_KO_118_equal':True,'canonical_All_acquisition_JP_hex_KO_95_equal':True,'source_CR_English_verbatim':True,'child_and_five_year_memory_scenes_separate':True,'source_assertion_not_added_hearsay_153':True,'watching_not_rescue_78':True,'same_equipment_full_official_name_unverified':[['MTNVL2.DAT',10],['MTNVL2.DAT',11],['NVDUN1.DAT',14],['NVDUN4.DAT',16]],'current_variants_within_read_direct44':variants,'width_warnings':warns,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for fn,obj in [('events-batch-122-proposals.json',exports),('events-batch-122-held.json',[]),('events-batch-122-checks.json',checks)]: (workspace/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토21',dict(stats),'폭',len(warns),'공식원시',len(refs),'현재본문차이',variants['korean'])
for r in warns:print('폭',r)
