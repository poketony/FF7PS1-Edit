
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
data=json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8'))
data={n:rs for n,rs in data.items()if n in {'SININ1_1.DAT','SININ1_2.DAT','SININ2_1.DAT','SININ2_2.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-116.txt").read_text(encoding="utf-8-sig").splitlines():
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
plan=load('nibel-reading-plan-116.json');read=plan['source_current_read_ids_added_116']
data={m:[r for r in rs if r['string_id']in read[m]]for m,rs in data.items()};rows={(m,r['string_id']):r for m,rs in data.items()for r in rs}
all_discs=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()}for d in [1,2,3]]
refs=load('nibel-official-references-116.json');ref_index={r['id']:r for r in refs}
ref_ids={('SININ1_1.DAT',167):['$menu_Loading_Character_Takusu_Title','$C3110_MAIN_5100_0900_00_hjo','$NIBLE_QST_03_1400_0500_00_hjo'],('SININ2_1.DAT',19):['$WORLD_CDV_01_0100_26900_00_chd']}
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']and r['string_id']not in plan['maps'][n]['published_before_114_ids']}
assert set(plans)==expected and len(plans)==23
stats=Counter();warns=[];exports=[];held=[];prior=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 assert punct(jp)==punct(ko),(m,i,'부호',punct(jp),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 nums=jp.replace('もう1まい','もう一まい')if(m,i)==('SININ1_1.DAT',167)else jp
 assert re.findall(r'\d+',nums)==re.findall(r'\d+',ko),(m,i,'숫자')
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'원시 일본어 전체와 화자·상대·사건을 개별 비교. 고유명사만 일치하는 경우 명칭만 채택하고 다른 문장을 그대로 이식하지 않음.','reading_evidence':'work/nibel-reading-plan-116.json','status':'draft','apply':False})

for m,rs in data.items():
 for r in rs:
  i=r['string_id']
  if not r['original_references']:
   held.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':[],'current_by_disc':{str(d+1):all_discs[d][m][i]['korean']for d in range(3)},'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','reason':'이번에 읽은 문구이지만 이 지도 직접 참조가 없어 보류.다른 지도에서 쓰이는 공유 문자열을 전역 미사용으로 단정하거나 이 지도에서 새로 활성화하지 않음.'})
  else:
   if i in plan['maps'][m]['published_before_114_ids']:prior.append([m,i])
assert len(held)==37 and len(prior)==2 and stats['acquisition']==6 and stats['ask_calls']==3 and stats['edit']+stats['keep']==23,stats
lookup={(r['field'],r['string_id']):r for r in exports}
old=next(r for r in load('events-batch-111-proposals.json')if r['field']=='COSMIN7.DAT'and r['string_id']==6);new=lookup['SININ2_2.DAT',15]
assert all(old[k]==new[k]for k in ['japanese','japanese_hex','text'])
old=next(r for r in load('events-extraction-junon-bars-disc1.json')['JUNPB_2.DAT']if r['string_id']==38);new=lookup['SININ2_1.DAT',0]
assert all(old[k]==new[k]for k in ['japanese','japanese_hex'])and new['text']=='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'
old=next(r for r in load('nibel-prior-proposal-disc-context-115.json')if r['field']=='NIV_TI2.DAT'and r['string_id']==35);new=lookup['SININ1_2.DAT',20]
a=new['japanese']
for s in ['✕','☐','△','〇','R1','L1']:a=a.replace(s+'ボタン',s)
assert a==old['japanese']and re.sub(r'([✕☐△〇]) 버튼',r'\1',new['text'])==old['text']
assert len(lookup['SININ1_1.DAT',168]['text'].split('\n')[-1])==5 and lookup['SININ1_1.DAT',168]['text'].split('\n')[-1].strip()==''
assert lookup['SININ2_1.DAT',20]['text']==' '*8 and lookup['SININ2_1.DAT',23]['text']=='\n'+' '*8+'눈금'
variants={}
for key in ['korean','patched_hex','patched_windows']:
 loc=[]
 for m,rs in data.items():
  for r in rs:
   vals=[d[m][r['string_id']][key]for d in all_discs]
   if any(v!=vals[0]for v in vals[1:]):loc.append([m,r['string_id']])
 variants[key]=loc
checks={'direct_rows':23,'stats':dict(stats),'held_read_without_local_reference':37,'already_published_reread_not_recounted':prior,'width_warnings':warns,'acquisition':6,'ask_calls':3,'raw_controls_newlines_punctuation_indent_english_checks':True,'numeric_display_exceptions':[{'field':'SININ1_1.DAT','string_id':167,'source':'もう1まい','text':'나머지 한 장','value_preserved':1}],'button_display_exception':{'field':'SININ1_2.DAT','string_id':20,'source':'と','text':'+','count':4,'reason':'이전32번의동시입력표시법과통일.입력코드변경아님.'},'current_variants_within_read62':variants,'all_read90_current_Korean_equal_all3':True,'source_new_read_records':90,'source_read_region_total':339,'source_unread_region_total':5434,'selected_maps_cached_records':508,'selected_maps_read_records':62,'selected_maps_unread_records':446,'next_vincent_context_read_records':28,'canonical_magicup_JP_hex_KO':True,'canonical_capacity_JP_hex_KO':True,'same_piano_notes_previous32_button_word_difference_only':True,'hidden_fourth_ASK_option_blank5_preserved':True,'empty_direct_8_spaces_preserved':True,'official_raw_rows':4,'modern_hojo_rows_read':48,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for name,obj in [('events-batch-116-proposals.json',exports),('events-batch-116-held.json',held),('events-batch-116-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토23',dict(stats),'맥락보류37','이전재독2·중복제외','폭',len(warns),'현재변형',variants)
for r in warns:print('폭',r)
