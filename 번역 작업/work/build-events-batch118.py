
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
data=json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8'))
data={n:rs for n,rs in data.items()if n in {'SININB32.DAT','SININB35.DAT','SININB42.DAT','SININB52.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-118.txt").read_text(encoding="utf-8-sig").splitlines():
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

load=lambda n:json.loads((workspace/n).read_text('utf-8-sig'))
plan=load('nibel-reading-plan-118.json')
data={m:[r for r in rs if r['string_id']in plan['maps'][m]['current_read_ids_this_review']]for m,rs in data.items()};rows={(m,r['string_id']):r for m,rs in data.items()for r in rs}
all_discs=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]]
refs=load('nibel-official-references-118.json');ref_index={r['id']:r for r in refs}
ref_ids={('SININB42.DAT',8):['$Item_M_MAG_012'],('SININB42.DAT',161):['$ev_slu5b_1390_0080_sep_0'],('SININB42.DAT',163):['$pv_sbil0_4170_0020_red_0','$C3340_MAIN_0500_0900_00_sep','$C3510_MAIN_0700_0200_00_sep'],('SININB42.DAT',164):['$pv_sbil0_4170_0020_red_0'],('SININB42.DAT',165):['$C2810_MAIN_0800_0400_00_mmk'],('SININB42.DAT',166):['$pv_sbil0_4170_0020_red_0','$ev_slu5b_1390_0080_sep_0'],('SININB52.DAT',68):['$ev_town8_0760_0080_jec_0'],('SININB52.DAT',69):['$menu_Loading_Character_Soldier_Title','$ev_mako5_8010_0030_pre_0','$ev_slu5b_2520_0250_cld_0'],('SININB52.DAT',71):['$C3010_MAIN_0700_0200_00_zax']}
expected={(m,r['string_id'])for m,rs in data.items()for r in rs if r['original_references']and r['string_id']not in plan['maps'][m]['published_before_114_ids']}
assert set(plans)==expected and len(plans)==22
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 pj=jp
 assert punct(pj)==punct(ko),(m,i,'부호',punct(pj),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'숫자')
 if '手にいれた'in jp or'手に入れた'in jp:
  assert '손에 넣었다'in ko
  if jp.endswith('!'):assert ko.endswith('!')
  else:assert not ko.endswith('!')
  stats['acquisition']+=1
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
  pages=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in (jp,ko)];start,end=raw[4:6];count=end-start+1
  assert len(pages[0])-count==start
  assert [len(s)-len(s.lstrip(' '))for s in pages[0][-count:]]==[len(s)-len(s.lstrip(' '))for s in pages[1][-count:]]
  checks.append('ASK '+ask['bytes']+'.');stats['ask_calls']+=1
 by_disc={str(d+1):all_discs[d][m][i]for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:
  assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'원시 일본어 전체와 화자·상대·사건을 개별 비교. 고유명사만 일치하는 경우 명칭만 채택하고 다른 문장을 그대로 이식하지 않음.','reading_evidence':'work/nibel-reading-plan-118.json','status':'draft','apply':False})


lookup={(r['field'],r['string_id']):r for r in exports}
assert stats.get('ask_calls',0)==0 and stats['acquisition']==1 and len(exports)==22
assert sum(len(rs)for rs in data.values())==22 and all(r['original_references']for rs in data.values()for r in rs)
old=next(r for r in load('events-batch-117-proposals.json')if r['field']=='SININB2.DAT'and r['string_id']==5)
map_keys=[('SININB32.DAT',5),('SININB42.DAT',6),('SININB52.DAT',5)]
for key in map_keys:assert all(lookup[key][k]==old[k]for k in ['japanese','japanese_hex','text']),key
old=next(r for r in load('events-batch-116-proposals.json')if r['field']=='SININ2_1.DAT'and r['string_id']==0)
assert all(lookup['SININB42.DAT',0][k]==old[k]for k in ['japanese','japanese_hex','text'])
for i in [64,66]:
 r=lookup['SININB32.DAT',i];assert r['text'].split('\n')[0]==r['japanese'].split('\n')[0]=='CーPROJ'and' ー 'in r['text'].split('\n')[1]
assert 'B(코드C)'in lookup['SININB32.DAT',64]['text']and'A(코드Z)'in lookup['SININB32.DAT',66]['text']
for i in [65,67]:assert lookup['SININB32.DAT',i]['text'].split('\n')[:2]==['「비커 안쪽에 손톱으로',' 긁은 자국이……']
term='하늘에서 내려온 재앙'
for i in [163,164,166]:assert term in lookup['SININB42.DAT',i]['text']and term in ref_index['$pv_sbil0_4170_0020_red_0']['kr_text']
assert '제노바는 리유니온하게 되어 있지.'in lookup['SININB42.DAT',163]['text']and'자각하게 된다면'in lookup['SININB42.DAT',165]['text']
assert '관찰되지 않았습니다'in lookup['SININB52.DAT',69]['text']and'제노바의 영향'in lookup['SININB52.DAT',69]['text']
assert all(name not in lookup['SININB52.DAT',i]['text']for i in [68,69,70,71]for name in ['클라우드','잭스'])
assert '것으로 보였으므로'in lookup['SININB52.DAT',71]['text']and'저희의 견해'in lookup['SININB52.DAT',71]['text']
variants={}
for key in ['korean','patched_hex','patched_windows']:
 loc=[]
 for m,rs in data.items():
  for r in rs:
   vals=[d[m][r['string_id']][key]for d in all_discs]
   if any(v!=vals[0]for v in vals[1:]):loc.append([m,r['string_id']])
 variants[key]=loc
feed=lookup['SININB35.DAT',3];feed['status']='draft_speaker_identity_not_fixed';feed['uncertainties']=['원문익명.내부cl배우이름을곧클라우드라는발화자로확정하지않음.먹이소개라는뜻은유지하되담당자의실명·직종은추정.']
checks={'direct_rows':22,'stats':dict(stats),'acquisition':1,'ask_calls':0,'held':0,'prior':0,'width_warnings':warns,'source_controls_newlines_punctuation_indent_english_numbers':True,'identifier_first_line_verbatim':'CーPROJ','identifier_U30FC_source_byte':'D0','sample_A_B_and_code_C_Z_preserved':True,'same_map_label_JP_hex_KO':[[m,i]for m,i in map_keys],'same_capacity_116_JP_hex_KO':True,'same_scratch_description_Korean':True,'official_calamity_phrase_consistent_ids':[163,164,166],'calamity_JP_difference':'원작厄災/리메이크災厄의차이를남기고같은제노바명칭으로공식한국어를채택.','report_A_B_not_expanded_to_names':True,'report_observation_and_authors_opinion_preserved':True,'feeding_speaker_identity_unconfirmed':['SININB35.DAT',3],'current_variants_within_read22':variants,'original_all3_equal':True,'official_raw_rows':11,'region_source_decoded_read':532,'region_source_verified_nontext':2,'region_source_unread':5239,'outside_region_context_read':27,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
official_width=[]
for i in [163,164,166]:
 r=lookup['SININB42.DAT',i];wins=[v['width']for d in r['current_windows_by_disc'].values()for v in d];win=min(wins,default=320);px=width(r['text']);line=next(l for l in r['text'].split('\n')if term in l)
 official_width.append({'field':r['field'],'string_id':i,'proposal_max_px':px,'calamity_line_px':width(line),'minimum_existing_window_px':win,'available_estimate_px':win-16,'official_phrase_unshortened':True,'raw_window_exceeded':px>win,'runtime_checked':False})
checks['official_calamity_width_checks']=official_width
for name,obj in [('events-batch-118-proposals.json',exports),('events-batch-118-held.json',[]),('events-batch-118-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토22',dict(stats),'폭',len(warns),'현재변형',variants)
for r in warns:print('폭',r)
