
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
selection=json.loads((workspace/'rocket-reading-plan-137.json').read_text(encoding='utf8'))['selected_batch137_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-137.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-rocket-disc{d}.json')for d in (1,2,3)];plan=load('rocket-reading-plan-137.json')
refs=load('rocket-official-references-137.json');ref_index={r['id']:r for r in refs}
ref_ids={}
huge=[r['id']for r in refs if 'ヒュージマテリア'in r['jp_text']]
for i in [97,133,134,135,136,137,138]:ref_ids['RCKTIN5.DAT',i]=huge.copy()
ref_ids['RCKTIN5.DAT',97]+=[r['id']for r in refs if r['id']not in huge and r['jp_actor']in ['レッドXIII','ブーゲンハーゲン','セフィロス']]
for i in [109,111,114,116]:ref_ids['RCKTIN5.DAT',i]=[r['id']for r in refs if r['id']=='$menu_Loading_Character_Palmer_Title' or r['jp_actor']=='パルマー']
expected={(m,i)for m,ids in selection.items()for i in ids}
assert set(plans)==expected and len(plans)==79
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
 if len({v['korean']for v in by_disc.values()})>1:checks.append('현재 디스크별 추출이 다름. current_by_disc/hex를 별도 보존하고 일본어 원문에 맞춰 번역. 실제 화면 오류를 본 확인은 아님.')
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if proposed>display or (ko!=prev and proposed>display-16):
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/rocket-reading-plan-137.json','status':'draft','apply':False})

lookup={(r['field'],r['string_id']):r for r in exports}
assert set(lookup)==expected and len(exports)==79 and stats['ask_calls']==0 and stats['acquisition']==0
assert lookup['RCKTIN5.DAT',72]['text'].count('나는')==2 and '이 몸은'in lookup['RCKTIN5.DAT',72]['text']
assert all('휴지 마테리아'in lookup['RCKTIN5.DAT',i]['text']for i in [97,133,134,135,136,137,138])
assert '고대종'not in lookup['RCKTIN5.DAT',97]['text']and '지식, 지혜'in lookup['RCKTIN5.DAT',97]['text']
assert '『힘』'in lookup['RCKTIN5.DAT',102]['text']and '구할지도 몰라'in lookup['RCKTIN5.DAT',102]['text']
assert lookup['RCKTIN5.DAT',121]['text'].count('어쩌죠!')==2 and lookup['RCKTIN5.DAT',144]['text'].count('너희')==2
assert '옳다'not in lookup['RCKTIN5.DAT',144]['text']and '걸어 보고 싶어'in lookup['RCKTIN5.DAT',100]['text']and '지도 몰라'in lookup['RCKTIN5.DAT',143]['text']
assert 'OK'in lookup['RCKTIN5.DAT',87]['text']and lookup['RCKTIN5.DAT',116]['text'].count('〜')==5
variants=[{'field':r['field'],'string_id':r['string_id'],'current_by_disc':r['current_by_disc'],'current_hex_by_disc':r['current_hex_by_disc']}for r in exports if len(set(r['current_hex_by_disc'].values()))>1]
assert len(variants)==16 and all(len(set(r['current_by_disc'].values()))==1 for r in exports)
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-137-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
checks={'direct_rows':79,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':0,'ask_calls':0,'ask_rows':0,'past_addendum':7,'late_launch_and_orbit':72,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':True,'current_selected_hex_all3_equal':False,'current_decoded_equal_but_hex_variants':variants,'current_selected_unmapped_glyphs':0,'source_controls_newlines_punctuation_indent_english_numbers':True,'original_intended_repetitions_preserved':['과거72나는2회와오레사마사이의동요','94자2회','121어쩌죠2회','144너희2회'],'Cid_science_self_correction_99_100_and_tentative_102_143_preserved':True,'materia_knowledge_echo_not_added_ancient_race':True,'huge_materia_official_name_refs':len(huge),'reference_owner_not_automatically_speaker':True,'raw_whole_field_or_closed_speech_official_exact_candidates':load('rocket-cross-edition-comparison-137.json')['raw_exact_record_count'],'raw_whole_field_official_exact_count':0,'confirmed_same_event_official_full_utterances':0,'official_reference_rows_saved':len(refs),'source_valid_text_read_region':449,'source_unread_region':3881,'current_text_read_region':449,'current_unread_region':3881,'region_valid_text_rows':4330,'empty_direct_rows_pending':[],'resolved_nontext_clock_bases':[['RCKTIN4.DAT',71],['RCKTIN5.DAT',71]],'nontext_resolution_new_translation_count':0,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-137-proposals.json',exports),('events-batch-137-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('79초안',dict(stats),'ASK0/획득0/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns),'현재읽기동일/hex변형16')
for row in warns:print('폭',row)
