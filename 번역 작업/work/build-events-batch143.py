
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
selection=json.loads((workspace/'wutai-reading-plan-143.json').read_text(encoding='utf8'))['selected_batch143_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-143.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-wutai-disc{d}.json')for d in (1,2,3)];plan=load('wutai-reading-plan-143.json')
refs=load('yuffie-house-official-references-143.json');ref_index={r['id']:r for r in refs};ref_ids={}
for i in [17,22]:ref_ids['YUFY1.DAT',i]=['$Item_M_SUP_005']
ref_ids['YUFY1.DAT',9]=['$name_cln'];ref_ids['YUFY1.DAT',11]=['$menu_Loading_Character_Takusu_Title']
for i in [1,2,3]:ref_ids['YUFY2.DAT',i]=['$pv_pslm7_0570_0070_yfi_0','$pv_pslm7_0580_0020_yfi_0','$pv_pslm7_0580_0030_yfi_0','$C2510_MAIN_2500_0500_00_yfi','$C2910_MAIN_7900_0200_00_yfi']
ref_ids['YUFY1.DAT',10]=['$C2710_MAIN_4100_1600_00_yfi'];ref_ids['YUFY2.DAT',4]=['$C2410_MAIN_2400_1000_00_cld']
ref_ids['YUFY2.DAT',37]=['$key_Plus_KameTsushin6','$key_Plus_KameTsushin6_help','$level_PSLM7_KameDourakuTusin_no_hint']
expected={(m,i)for m,ids in selection.items()for i in ids};assert set(plans)==expected and len(plans)==60
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
acq={('YUFY1.DAT',17),('YUFY1.DAT',22)}
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 assert punct(jp)==punct(ko),(m,i,'부호',punct(jp),punct(ko))
 spoken_jp=jp
 for lexical in ['タークス','ウータイ','レバー','ナンバー']:spoken_jp=spoken_jp.replace(lexical,'')
 assert jp.count('〜')==ko.count('〜')and spoken_jp.count('ー')==ko.count('ー'),(m,i,'표현용늘임')
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko),(m,i,'원래영어',literal(jp),literal(ko))
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'숫자')
 if (m,i)in acq:
  assert ('손에 넣었다ー!'if i==17 else'손에 넣었다!')in ko;stats['acquisition']+=1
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
 provisional=(m,i)==('YUFY1.DAT',5)
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/wutai-reading-plan-143.json','status':'draft-provisional'if provisional else'draft','final_wording_held':provisional,'apply':False})
lookup={(r['field'],r['string_id']):r for r in exports}
assert set(lookup)==expected and len(exports)==60 and stats['ask_calls']==1 and stats['acquisition']==2
assert lookup['YUFY1.DAT',21]['text']=='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'
assert lookup['YUFY1.DAT',22]['text']==next(r['text']for r in load('events-batch-142-proposals.json')if r['field']=='UTA_IM.DAT'and r['string_id']==2)
assert lookup['YUFY1.DAT',0]['text']==lookup['YUFY2.DAT',0]['text']
assert lookup['YUFY2.DAT',18]['text'].split('「')[1]==lookup['YUFY2.DAT',19]['text'].split('「')[1]
assert lookup['YUFY2.DAT',24]['text'].split('\n')[1]==lookup['YUFY2.DAT',25]['text'].split('\n')[1]
assert '돈의 힘'in lookup['YUFY2.DAT',27]['text']and '관심은 없어'in lookup['YUFY2.DAT',4]['text']
assert '제6호'in lookup['YUFY2.DAT',37]['text']and 'NO.'not in lookup['YUFY2.DAT',37]['text']and '거북 도락'in lookup['YUFY2.DAT',37]['text']
assert sum(r['final_wording_held']for r in exports)==1
variants=[{'field':r['field'],'string_id':r['string_id'],'current_by_disc':r['current_by_disc'],'current_hex_by_disc':r['current_hex_by_disc']}for r in exports if len(set(r['current_by_disc'].values()))>1]
hexvars=[[r['field'],r['string_id']]for r in exports if len(set(r['current_by_disc'].values()))==1 and len(set(r['current_hex_by_disc'].values()))>1]
assert variants==plan['current_text_variants143']and hexvars==plan['current_same_decoded_hex_variants143']==[]
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-143-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
comp=load('yuffie-house-cross-edition-comparison-143.json')
checks={'direct_rows':60,'stats':dict(stats),'held':1,'held_is_final_wording_not_no_draft':True,'held_locations':[['YUFY1.DAT',5]],'width_warnings':warns,'acquisition':2,'ask_calls':1,'ask_rows':1,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':False,'current_selected_hex_all3_equal':False,'current_variant_locations':variants,'current_same_decoded_hex_variants':hexvars,'current_selected_unmapped_glyphs':0,'source_controls_newlines_punctuation_indent_trailing_spaces_english_numbers':True,'original_expressive_long_vowels_waves_preserved':True,'lexical_long_vowels_not_forced_into_Korean':['タークス','ウータイ','レバー','ナンバー'],'same_MP_acquisition_text_as142':True,'acquisition_two_text_paths_not_two_physical_items':True,'elongated_acquisition17_manually_classified':True,'capacity_canonical21_exact':True,'same_source_internal_house_and_shriek_and_laugh_consistent':True,'lever_left25_right24_original_script_grounded':True,'Cid5_negative_source_not_silently_emended':True,'hometown_claim_not_declared_all_fake_due_to_later_trap':True,'Cloud_Tifa_Cid_leader_distinct_voices':True,'money_talks_idiom_not_money_conversation':True,'modern_political_backstory_not_imported':True,'poster37_No6_not_source_English':True,'raw_whole_field_or_closed_speech_official_exact_candidates':comp['raw_exact_record_count'],'raw_whole_field_official_exact_count':comp['raw_whole_exact_count'],'confirmed_same_event_official_full_utterances':0,'official_reference_rows_saved':len(refs),'source_valid_text_read_region':399,'source_unread_region':2362,'current_all3_cache_read_region':384,'current_cache_unread_region':2378,'region_valid_text_rows':2761,'region_direct_nonempty':729,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-143-proposals.json',exports),('events-batch-143-checks.json',checks)]:(workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('60초안',dict(stats),'최종문구보류1/ASK1/획득2/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns))
for row in warns:print('폭',row)
