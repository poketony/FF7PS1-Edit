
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
selection=json.loads((workspace/'rocket-reading-plan-135.json').read_text(encoding='utf8'))['selected_batch135_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-135.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-rocket-disc{d}.json')for d in (1,2,3)];plan=load('rocket-reading-plan-135.json')
refs=load('rocket-official-references-135.json');ref_index={r['id']:r for r in refs}
signature_ids=['$ev_mako1_0090_0040_cld_0','$pv_town7_0180_0100_cld_0','$ev_slu5b_2010_0150_cld_0','$tk_slu5b_20_5270_0270_cld_0','$C2910_MAIN_4200_1200_00_cld','$WORLD_QST_01_0600_1100_00_cld']
ref_ids={('RKTINN1.DAT',33):signature_ids,('RKTINN1.DAT',36):signature_ids,('RKT_W.DAT',16):['$Item_E_ARM_3005']}
expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']and r['string_id']not in plan['maps'][n].get('published_before135_ids',[])}
assert set(plans)==expected and len(plans)==77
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
 if (m,i)==('RKTINN1.DAT',40):
  assert '1杯'in jp and '한 잔'in ko;nums=jp.replace('1杯','한 잔');numbers.append({'field':m,'string_id':i,'source':'1杯','proposal':'한 잔','reason':'수1의 뜻을 한국어 수관형사 한으로 보존.'})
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/rocket-reading-plan-135.json','status':'draft','apply':False})

lookup={(r['field'],r['string_id']):r for r in exports}
assert set(lookup)=={(m,i)for m,ids in selection.items()for i in ids}and len(exports)==77 and stats['ask_calls']==6 and stats['acquisition']==3
assert lookup['RKTINN1.DAT',29]['text'].replace('100','300')==lookup['RKTINN1.DAT',95]['text']
assert lookup['RKTINN1.DAT',33]['text'].split('\n')[-1]==lookup['RKTINN1.DAT',36]['text'].split('\n')[-1]=='    관심 없어'
assert lookup['RKTINN1.DAT',36]['text'].split('\n')[0]==lookup['RKTINN1.DAT',138]['text'].split('\n')[0]
assert lookup['RKTMIN2.DAT',127]['text'].replace('{PARTY #2}','{PARTY #3}')==lookup['RKTMIN2.DAT',128]['text']
assert lookup['RKTINN1.DAT',82]['text'].count('궁금해서')==2 and lookup['RKTMIN2.DAT',131]['text'].count('정진')==2
assert lookup['RKTINN1.DAT',59]['text'].count('ー')==3 and lookup['RKTMIN1.DAT',108]['text'].count('ー')==1
assert '고물 로켓에 마테리아 폭탄을'in lookup['RKTMIN2.DAT',120]['text']and '젊은 사장 루퍼스'in lookup['RKTMIN2.DAT',120]['text']
assert lookup['RKTMIN2.DAT',119]['text'].count('{PAUSE}')==1 and lookup['RKTMIN2.DAT',120]['text'].count('{PAUSE}')==2
assert '과장(함장)'in lookup['RKTMIN2.DAT',122]['text']
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-135-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
for r in exports:
 if r['field']=='RKTMIN2.DAT'and r['string_id']in [119,120,122]:
  r['status']='draft_wordplay_localization_source_images_and_changes_recorded'
  r['wordplay_judgment_file']='work/rocket-village-decision-notes-135.json'
checks={'direct_rows':77,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':3,'ask_calls':6,'ask_rows':6,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':True,'current_selected_unmapped_glyphs':0,'source_controls_newlines_punctuation_indent_english_numbers':True,'numeric_word_exception':numbers,'same_hotel_greeting_only_price_diff':True,'same_Cloud_signature_choice_33_36':True,'same_bartender_offer_36_138_but_different_original_choices':True,'dynamic_party_same_inner_line127_128':True,'original_intended_repetitions_preserved':['궁금해서2','정진2'],'expressive_long_vowel_counts':{'RKTINN1.DAT/59':3,'RKTMIN1.DAT/108':1},'speaker_register_read_with_original_reference_owner':True,'NPC_luck_assessment_not_narrator_fact':True,'wordplay_localization_proposals_with_literal_source_gloss':[119,120,122],'materia_bomb_not_omitted':True,'raw_whole_field_or_closed_speech_official_exact_count':0,'raw_ASK_after_exact_display_indent_candidates':214,'raw_signature_candidate_records':16,'valid_Korean_signature_candidates':12,'empty_debug_signature_candidates_excluded_from_adoption':4,'confirmed_same_event_official_full_utterances':0,'official_reference_rows_saved':7,'source_valid_text_read_region':341,'source_unread_region':3989,'current_text_read_region':281,'current_unread_region':4049,'region_valid_text_rows':4330,'empty_direct_rows_pending':[['RCKTIN4.DAT',71],['RCKTIN5.DAT',71]],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-135-proposals.json',exports),('events-batch-135-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('77초안',dict(stats),'ASK6/획득3/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns))
for row in warns:print('폭',row)
