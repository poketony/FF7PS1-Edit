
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
data={n:rs for n,rs in data.items()if n in {'SININB2.DAT','SININB1.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-117.txt").read_text(encoding="utf-8-sig").splitlines():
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
plan=load('nibel-reading-plan-117.json')
data={m:[r for r in rs if r['string_id']in plan['maps'][m]['current_read_ids_this_review']]for m,rs in data.items()};rows={(m,r['string_id']):r for m,rs in data.items()for r in rs}
all_discs=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]]
refs=load('nibel-official-references-117.json');ref_index={r['id']:r for r in refs}
ref_ids={('SININB2.DAT',11):['$C3110_MAIN_5400_0200_00_vin'],('SININB2.DAT',12):['$C3110_MAIN_5400_0400_00_vin'],('SININB2.DAT',57):['$C1910_MAIN_7000_0800_00_sep','$C1910_MAIN_6700_0700_00_sep'],('SININB2.DAT',70):['$C3110_MAIN_5400_3100_00_vin'],('SININB2.DAT',76):['$tk_slu5b_45_2112_0010_mbn_0','$level_locationtitle_jp_140_540','$menu_EnemyBookText_EB0003_00_Reno_Standard'],('SININB2.DAT',77):['$C3110_MAIN_6200_0300_00_cat'],('SININB2.DAT',78):['$menu_EnemyBookText_EB0003_00_Reno_Standard'],('SININB2.DAT',79):['$menu_EnemyBookText_EB0003_00_Reno_Standard'],('SININB2.DAT',80):['$menu_EnemyBookText_EB0003_00_Reno_Standard'],('SININB2.DAT',81):['$C3110_MAIN_6200_0300_00_cat'],('SININB2.DAT',83):['$menu_Loading_Character_Soldier_Title'],('SININB2.DAT',84):['$JNONT_NPC_10_0200_14500_00_mma','$tk_slu5a_45_1481_0010_mbn_0'],('SININB2.DAT',85):['$menu_Loading_Tips_Avalanche_Title'],('SININB2.DAT',86):['$pv_sbil0_1555_0030_ppro_0'],('SININB2.DAT',102):['$C1910_MAIN_7000_0800_00_sep','$C1910_MAIN_6700_0200_00_sep'],('SININB2.DAT',117):['$C3110_MAIN_5500_0300_00_vin'],('SININB1.DAT',136):['$C3110_MAIN_6200_0300_00_cat']}
expected={(m,r['string_id'])for m,rs in data.items()for r in rs if r['original_references']and r['string_id']not in plan['maps'][m]['published_before_114_ids']}
assert set(plans)==expected and len(plans)==126
stats=Counter();warns=[];exports=[];held=[];prior=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 pj=jp.replace('ジェノバ・プロジェクト','ジェノバ プロジェクト')if(m,i)in[('SININB2.DAT',57),('SININB2.DAT',102)]else jp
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'원시 일본어 전체와 화자·상대·사건을 개별 비교. 고유명사만 일치하는 경우 명칭만 채택하고 다른 문장을 그대로 이식하지 않음.','reading_evidence':'work/nibel-reading-plan-117.json','status':'draft','apply':False})

for m,rs in data.items():
 for r in rs:
  i=r['string_id']
  if not r['original_references']:
   boundary=i==164
   reason='원본세디스크에서종단오프셋이본문끝경계와같고디코딩본문이없음을확인.빈대사나복원된대사로세지않고새번역을넣지않음.'if boundary else'읽은공유문구이지만이 지도 직접 MES/ASK 호출이 없어 보류.다른지도에서사용되는문구까지전역미사용이라고단정하거나이장소에서활성화하지않음.'
   held.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':[],'current_by_disc':{str(d+1):all_discs[d][m][i]['korean']for d in range(3)},'current_hex_by_disc':{str(d+1):all_discs[d][m][i]['patched_hex']for d in range(3)},'text':'','apply':False,'status':'held_verified_non_text_terminal_boundary'if boundary else'held_no_local_direct_mes_ask_reference','reason':reason})
  elif i in plan['maps'][m]['published_before_114_ids']:prior.append([m,i])
assert len(held)==67 and len(prior)==1 and stats.get('acquisition',0)==0 and stats['ask_calls']==3 and stats['edit']+stats['keep']==126,stats
lookup={(r['field'],r['string_id']):r for r in exports}
assert lookup['SININB2.DAT',11]['text']=='「……'+ref_index['$C3110_MAIN_5400_0200_00_vin']['kr_text']+'」'
assert lookup['SININB2.DAT',117]['text']=='{VINCENT}\n「'+ref_index['$C3110_MAIN_5500_0300_00_vin']['kr_text']+'……」'
assert not any(k in lookup['SININB2.DAT',70]['text']for k in ['아무래도','것 같'])and'늘고 말았군'in lookup['SININB2.DAT',70]['text']
body=lambda t:t.split('\n',1)[1]if t.startswith('{')and'\n'in t else t
pairs=[(('SININB2.DAT',50),('SININB2.DAT',52)),(('SININB2.DAT',54),('SININB2.DAT',56)),(('SININB2.DAT',73),('SININB2.DAT',75)),(('SININB2.DAT',78),('SININB2.DAT',79)),(('SININB2.DAT',79),('SININB2.DAT',80)),(('SININB2.DAT',89),('SININB2.DAT',91)),(('SININB2.DAT',103),('SININB2.DAT',104)),(('SININB2.DAT',104),('SININB2.DAT',105)),(('SININB1.DAT',121),('SININB1.DAT',123)),(('SININB1.DAT',137),('SININB1.DAT',139))]
for a,b in pairs:
 assert body(lookup[a]['japanese'])==body(lookup[b]['japanese'])and body(lookup[a]['text'])==body(lookup[b]['text']),(a,b)
source=all_discs[0]['SININB1.DAT'][5];new=lookup['SININB2.DAT',5]
assert source['japanese']==new['japanese']and source['japanese_hex']==new['japanese_hex']and new['text']=='신라 저택 지하'
assert lookup['SININB2.DAT',38]['text'].count('「')==1 and lookup['SININB2.DAT',38]['text'].count('」')==0
assert len(lookup['SININB2.DAT',101]['text'].split('\n'))==2 and not lookup['SININB2.DAT',101]['text'].endswith(' ')
assert all(lookup['SININB2.DAT',i]['text'].endswith('못했다」')for i in [106,107])
variants={}
for key in ['korean','patched_hex','patched_windows']:
 loc=[]
 for m,rs in data.items():
  for r in rs:
   vals=[d[m][r['string_id']][key]for d in all_discs]
   if any(v!=vals[0]for v in vals[1:]):loc.append([m,r['string_id']])
 variants[key]=loc
callback_width=[]
for i in [11,117]:
 r=lookup['SININB2.DAT',i];wins=[v['width']for d in r['current_windows_by_disc'].values()for v in d];win=min(wins,default=320);px=width(r['text']);callback_width.append({'field':r['field'],'string_id':i,'proposal_px':px,'minimum_existing_window_px':win,'available_estimate_px':win-16,'exceeds_estimated_content_area':px>win-16,'official_Korean_unshortened':True,'runtime_checked':False})
checks={'direct_rows':126,'stats':dict(stats),'acquisition':0,'ask_calls':3,'held_read_without_local_reference':67,'held_verified_non_text_boundaries':[['SININB1.DAT',164],['SININB2.DAT',164]],'already_published_reread_not_recounted':prior,'width_warnings':warns,'official_callback_width_checks':callback_width,'raw_controls_newlines_indent_english_numbers_checks':True,'proper_name_punctuation_exceptions':[{'field':'SININB2.DAT','string_id':i,'source':'ジェノバ・プロジェクト','text':'제노바 프로젝트','reason':'같은공식명칭의한국어공백을따름.원문실제표기차이기록.문장부호전체를일괄정규화하지않음.'}for i in [57,102]],'same_source_body_same_Korean_pairs':[[list(a),list(b)]for a,b in pairs],'current_variants_within_read194':variants,'original_all3_equal':True,'new_decoded_source_read_records':164,'source_decoded_read_region':503,'source_verified_non_text_region':2,'source_unread_region':5268,'current_read_region':505,'official_raw_rows':19,'modern_first_meeting_rows_read':76,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for r in exports:
 k=(r['field'],r['string_id']);pending=[]
 if k in [('SININB2.DAT',26),('SININB2.DAT',112)]:pending.append('직접상대와동료방백의여지가남아초안의말높임선택을확정판정하지않음.')
 if k in [('SININB2.DAT',87),('SININB2.DAT',88),('SININB2.DAT',92),('SININB2.DAT',102),('SININB1.DAT',127)]:pending.append('루크레치아전체이름의정식한국어직접출전미확인.현행잠정표기.')
 if pending:r['uncertainties']=pending;r['status']='draft_pending_recorded_checks'
checks['recorded_uncertain_locations']=[[r['field'],r['string_id']]for r in exports if r.get('uncertainties')]
for name,obj in [('events-batch-117-proposals.json',exports),('events-batch-117-held.json',held),('events-batch-117-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토126',dict(stats),'보류67(본문없는경계2포함)','이전1중복제외','폭',len(warns),'현재변형',{k:len(v)for k,v in variants.items()})
for r in warns:print('폭',r)
print('공식문구폭',callback_width)
