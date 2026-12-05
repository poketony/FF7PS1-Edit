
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
data=json.loads((workspace/'events-extraction-wutai-disc1.json').read_text('utf-8'))
selection=json.loads((workspace/'wutai-reading-plan-145.json').read_text(encoding='utf8'))['selected_batch145_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-145.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-wutai-disc{d}.json')for d in (1,2,3)];plan=load('wutai-reading-plan-145.json')
refs=load('wutai-temple-official-references-145.json');ref_index={r['id']:r for r in refs};ref_ids={}
for m,ids in selection.items():
 for i in ids:
  jp=rows[m,i]['japanese']
  if 'ゴドー'in jp:ref_ids[m,i]=['$ev_pslm7_0510_0080_snn_0','$ev_pslm7_0940_0120_snn_0']
  if 'コルネオ'in jp:ref_ids.setdefault((m,i),[]).append('$name_cln')
for i in [5,6,10]:ref_ids['UTTMPIN4.DAT',i]=['$ev_slu5b_3730_0060_cln_0','$ev_slu5b_3730_0080_cln_0','$ev_slu5b_3730_0200_cln_0','$ev_slu5b_3740_0040_cln_0']
ref_ids['UTTMPIN4.DAT',8]=['$menu_Loading_Character_DonCorneo_Title','$GOLDE_QST_02_1000_1900_00_tif'];ref_ids['UTTMPIN4.DAT',14]=['$C2110_MAIN_1600_1600_00_eln'];ref_ids['UTTMPIN4.DAT',16]=['$item_elixir'];ref_ids['UTTMPIN2.DAT',18]=['$C2710_MAIN_4100_1600_00_yfi']
expected={(m,i)for m,ids in selection.items()for i in ids};assert set(plans)==expected and len(plans)==49
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
acq={('UTTMPIN4.DAT',15),('UTTMPIN4.DAT',16)}
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 punct_basis=jp.replace('ドン・コルネオ','돈 코르네오')
 assert punct(punct_basis)==punct(ko),(m,i,'부호',punct(punct_basis),punct(ko))
 spoken_jp=jp.replace('ポリーシー','ー')
 for lexical in ['ゴドー','ウータイ','イリーナ','グータラ','ポリシー','エリクサー']:spoken_jp=spoken_jp.replace(lexical,'')
 assert jp.count('〜')==ko.count('〜')and spoken_jp.count('ー')==ko.count('ー'),(m,i,'표현용늘임')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어',literal(jp),literal(ko))
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'숫자')
 if (m,i)in acq:
  assert '손에 넣었다!'in ko;stats['acquisition']+=1
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
  pages=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in (jp,ko)];start,end=raw[4:6];count=end-start+1;assert len(pages[0])-count==start
  assert [len(s)-len(s.lstrip(' '))for s in pages[0][-count:]]==[len(s)-len(s.lstrip(' '))for s in pages[1][-count:]]
  checks.append('ASK '+ask['bytes']+'.');stats['ask_calls']+=1
 by_disc={str(d+1):next(t for t in all_discs[d][m]if t['string_id']==i)for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 if len({v['korean']for v in by_disc.values()})>1:checks.append('현재 디스크별 추출이 다름. current_by_disc/hex를 별도 보존. 실제 화면 오류를 본 확인은 아님.')
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if proposed>display or (ko!=prev and proposed>display-16):warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 provisional=False
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/wutai-reading-plan-145.json','status':'draft-provisional'if provisional else'draft','final_wording_held':provisional,'apply':False})

lookup={(r['field'],r['string_id']):r for r in exports}
assert set(lookup)==expected and len(exports)==49 and stats['ask_calls']==3 and stats['acquisition']==2
assert len({lookup[m,0]['text']for m in ['UTTMPIN1.DAT','UTTMPIN2.DAT','UTTMPIN3.DAT']})==1
assert lookup['UTTMPIN3.DAT',4]['text'].count('부디 구해 주소서')==3 and '중얼중얼중얼' in lookup['UTTMPIN3.DAT',5]['text']
assert '틀어박혀'in lookup['UTTMPIN3.DAT',7]['text']and '우두머리'not in lookup['UTTMPIN3.DAT',7]['text']
assert '겁쟁이'in lookup['UTTMPIN2.DAT',8]['text']and '게을러빠진'in lookup['UTTMPIN2.DAT',18]['text']
assert '폴리시'in lookup['UTTMPIN2.DAT',15]['text']and '폴리ー시'in lookup['UTTMPIN2.DAT',16]['text']and '외국 말'in lookup['UTTMPIN2.DAT',17]['text']
assert lookup['UTTMPIN4.DAT',11]['text'].split('「')[1]==lookup['UTTMPIN4.DAT',12]['text'].split('「')[1]
assert '돈 코르네오!?'in lookup['UTTMPIN4.DAT',8]['text']and '손에 넣었구만'in lookup['UTTMPIN4.DAT',10]['text']
assert all('손에 넣었다!'in lookup['UTTMPIN4.DAT',i]['text']for i in [15,16])and '雷迅'in lookup['UTTMPIN4.DAT',15]['japanese']
variants=[{'field':r['field'],'string_id':r['string_id'],'current_by_disc':r['current_by_disc'],'current_hex_by_disc':r['current_hex_by_disc']}for r in exports if len(set(r['current_by_disc'].values()))>1]
hexvars=[[r['field'],r['string_id']]for r in exports if len(set(r['current_by_disc'].values()))==1 and len(set(r['current_hex_by_disc'].values()))>1]
assert variants==plan['current_text_variants145']==[]and hexvars==plan['current_same_decoded_hex_variants145']==[]
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-145-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
comp=load('wutai-temple-cross-edition-comparison-145.json')
checks={'direct_rows':49,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':2,'ask_calls':3,'ask_rows':3,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':True,'current_selected_hex_all3_equal':True,'current_variant_locations':variants,'current_same_decoded_hex_variants':hexvars,'current_selected_unmapped_glyphs':0,'source_controls_newlines_punctuation_indent_trailing_spaces_english_numbers':True,'same_official_full_proper_name_Don_Corneo_internal_dot_to_Korean_space':True,'original_expressive_long_vowels_waves_preserved':True,'Godo_extra_Porishy_long_vowel_distinguished_from_ordinary_loanword':True,'lexical_long_vowels_not_forced_into_Korean':['ゴドー','ウータイ','イリーナ','グータラ','ポリシー','エリクサー'],'three_rest_choices_ASK_order_indent_parameters_preserved':True,'same_source_temple_mapnames_and_two_people_reactions_consistent':True,'Godo_denial_not_diagnosed_amnesia':True,'later_Godo_strength_war_aim_context46_read_not_inserted_into_earlier_lines':True,'offscreen_Yuffie8_source_actor_YUFI3_confirmed':True,'Yuffie_call_Godo_lazy_not_outdated':True,'coward_not_physically_weak_and_tower_seclusion_not_leadership':True,'foreign_loanword_parent_child_joke_preserved':True,'prayer_triple_repetition_intended':True,'Cid_first_meeting_Corneo_not_changed_to_prior_acquaintance':True,'Elena_enemy_plain_colleague_polite_continues144':True,'Corneo_treating_women_as_objects_not_counted_as_system_acquisition':True,'acquisition_canonical2':True,'Raijin_source_迅_not_神_same_item_official_K_unverified':True,'raw_whole_field_or_closed_speech_official_exact_candidates':comp['raw_exact_record_count'],'raw_whole_field_official_exact_count':comp['raw_whole_exact_count'],'confirmed_same_event_official_full_utterances':0,'official_reference_rows_saved':len(refs),'source_valid_text_read_region':524,'source_unread_region':2237,'current_all3_cache_read_region':478,'current_cache_unread_region':2284,'region_valid_text_rows':2761,'region_direct_nonempty':729,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-145-proposals.json',exports),('events-batch-145-checks.json',checks)]:(workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('49초안',dict(stats),'ASK3/획득2/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns),'현재본문hex3같음')
for row in warns:print('폭',row)
