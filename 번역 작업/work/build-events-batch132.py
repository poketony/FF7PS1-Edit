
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
data=json.loads((workspace/'events-extraction-rocket-disc1.json').read_text('utf-8'))
selection=json.loads((workspace/'rocket-reading-plan-132.json').read_text(encoding='utf8'))['selected_batch132_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-132.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-rocket-disc{d}.json')for d in (1,2,3)];plan=load('rocket-reading-plan-132.json')
refs=load('rocket-official-references-132.json');ref_index={r['id']:r for r in refs}
ref_ids={('RKTSID.DAT',162):['$C3230_MAIN_7100_0770_00_cid'],('RKTSID.DAT',195):['$C3230_MAIN_7100_0770_00_cid'],('RCKTIN5.DAT',39):['$C2810_MAIN_2300_0700_00_cid']}
for sid in [177,179,181,182,183,186]:
 ref_ids['RKTSID.DAT',sid]=['$menu_Loading_Character_Palmer_Title','$C2630_MAIN_4900_1100_00_plm','$C2630_MAIN_5000_0100_00_plm']
for sid in [182,186]:
 ref_ids['RKTSID.DAT',sid]+=['$ev_sbil0_1730_0010_plm_1','$ev_sbil0_1730_0020_plm_0','$ev_sbil0_1730_0020_plm_1','$C2630_MAIN_3000_0600_00_plm']
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']and r['string_id']not in plan['maps'][n].get('published_before132_ids',[])}
assert set(plans)==expected and len(plans)==89
stats=Counter();warns=[];exports=[];held=[];numbers=[];prior=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 assert punct(jp.replace('タイニー・ブロンコ','타이니 브롱코'))==punct(ko),(m,i,'부호',punct(jp.replace('タイニー・ブロンコ','타이니 브롱코')),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:
  assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어')
 nums=jp
 if m=='NIVINN_1.DAT'and i in [25,35]:
  assert '1泊100'in jp and'하룻밤'in ko and'100길'in ko;nums=jp.replace('1泊','하룻밤');numbers.append({'field':m,'string_id':i,'source':'1泊','proposal':'하룻밤','reason':'한 밤이라는 수는 한국어로 보존하고100길은 그대로 유지.'})
 assert re.findall(r'\d+',nums)==re.findall(r'\d+',ko),(m,i,'숫자')
 if '手にいれた!'in jp or '手に入れた!'in jp:assert '손에 넣었다!'in ko;stats['acquisition']+=1
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
  pages=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in (jp,ko)];start,end=raw[4:6];count=end-start+1
  assert len(pages[0])-count==start
  assert [len(s)-len(s.lstrip(' '))for s in pages[0][-count:]]==[len(s)-len(s.lstrip(' '))for s in pages[1][-count:]]
  checks.append('ASK '+ask['bytes']+'.');stats['ask_calls']+=1
 by_disc={str(d+1):next(t for t in all_discs[d][m]if t['string_id']==i)for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:
  assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 assert len({v['korean']for v in by_disc.values()})==1,(m,i,'현재본문')
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if proposed>display or (ko!=prev and proposed>display-16):
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/rocket-reading-plan-132.json','status':'draft','apply':False})

lookup={(r['field'],r['string_id']):r for r in exports}
assert set(lookup)=={(m,i)for m,ids in selection.items()for i in ids}and len(exports)==89 and stats['ask_calls']==0 and stats['acquisition']==1
assert lookup['RKTSID.DAT',110]['text'].split('\n')[-1]==lookup['RKTSID.DAT',112]['text'].split('\n')[-1]==' ……함장님을 잘 부탁드려요」'
for sid in [160,163,164,165,167]:assert '늘'in lookup['RKTSID.DAT',sid]['text']
assert lookup['RKTSID.DAT',164]['text'].count('늘')==2 and lookup['RKTSID.DAT',167]['text'].count('늘')==2
for sid in [32,33]:assert '하지만'in lookup['RCKTIN6.DAT',sid]['text']
for sid in [47,48]:assert '조금만 더'in lookup['RCKTIN6.DAT',sid]['text']
for sid in [46,48]:assert '너, 죽는다고'in lookup['RCKTIN6.DAT',sid]['text']
for sid in [35,53]:assert '모두 정상'in lookup['RCKTIN5.DAT',sid]['text']
assert lookup['RKTSID.DAT',174]['text'].count('ー')==1 and lookup['RCKTIN5.DAT',57]['text'].count('ー')==6
assert '신경 쓰지 마시고'in lookup['RCKTIN6.DAT',43]['text']
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-132-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
checks={'direct_rows':89,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':1,'ask_calls':0,'ask_rows':0,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':True,'current_selected_unmapped_glyphs':0,'source_controls_newlines_punctuation_indent_english_numbers':True,'intended_repetitions_and_reply_echoes_preserved':True,'Shera_twice_self_identification_です_intentionally_repeated':True,'Cid_oxygen_tank_claim_not_narrator_fact':True,'Shera_self_blame_not_narrator_justification':True,'source_regular_launch_report_nominal_endings_intentionally_preserved':True,'Cait_Kansai_not_assigned_to_Korean_regional_dialect':True,'expressive_long_vowel_exact_source_counts':{'RKTSID.DAT/174':1,'RCKTIN5.DAT/57':6},'name_punctuation_exception':{'Japanese':'タイニー・ブロンコ','Korean':'타이니 브롱코','scope':'130과 같은 기체의 정식 한국어 어절 표기.이름 내부 가운데점만 예외.','locations':[[r['field'],r['string_id']]for r in exports if 'タイニー・ブロンコ'in r['japanese']]},'raw_full_official_identical_utterance_count':0,'raw_body_exact_candidate_records':21,'confirmed_same_event_official_utterances':0,'official_reference_rows_saved':9,'source_valid_text_read_region':248,'source_unread_region':4082,'current_text_read_region':188,'current_unread_region':4142,'region_valid_text_rows':4330,'empty_direct_rows_pending':[['RCKTIN4.DAT',71],['RCKTIN5.DAT',71]],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-132-proposals.json',exports),('events-batch-132-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('89초안',dict(stats),'ASK0/획득1/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns))
for row in warns:print('폭',row)
