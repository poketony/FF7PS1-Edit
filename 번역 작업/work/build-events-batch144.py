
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
selection=json.loads((workspace/'wutai-reading-plan-144.json').read_text(encoding='utf8'))['selected_batch144_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-144.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-wutai-disc{d}.json')for d in (1,2,3)];plan=load('wutai-reading-plan-144.json')
refs=load('wutai-pub-official-references-144.json');ref_index={r['id']:r for r in refs};ref_ids={}
for i in [3,7,11,21,23,25,30,34,35]:ref_ids['UTAPB.DAT',i]=['$ev_slum7_8010_0030_ren_0','$ba_slu5b_10_5010_1010_0010_ren_0','$ev_slu5b_0210_0030_ren_0','$C3320_MAIN_0500_1000_00_ren']
for i in [1,2,4,6,8,10,13,29,31,33]:ref_ids['UTAPB.DAT',i]=['$C2110_MAIN_1600_1900_00_eln','$CHADL_QST_04_1700_0200_00_eln','$CHADL_QST_04_2600_0100_00_eln']
for i in [9,12,32]:ref_ids['UTAPB.DAT',i]=['$menu_Loading_Character_Rude_Title']
for i in [0,37,38]:ref_ids['UTAPB.DAT',i]=['$level_PSLM7_KameDourakuTusin_no_hint','$key_Plus_KameTsushin6_help']
expected={(m,i)for m,ids in selection.items()for i in ids};assert set(plans)==expected and len(plans)==45
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
acq={('UTAPB.DAT',i)for i in range(39,46)}
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 punct_basis=jp.replace('うるさいぞ、と','うるさいぞ')if (m,i)==('UTAPB.DAT',3)else jp.replace('ルード、と。','ルード。')if (m,i)==('UTAPB.DAT',11)else jp
 assert punct(punct_basis)==punct(ko),(m,i,'부호',punct(punct_basis),punct(ko))
 spoken_jp=jp
 for lexical in ['イリーナ','ルード','タークス','ウータイ','ラストエリクサー','パワーアップ','ガードアップ','スピードアップ']:spoken_jp=spoken_jp.replace(lexical,'')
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/wutai-reading-plan-144.json','status':'draft-provisional'if provisional else'draft','final_wording_held':provisional,'apply':False})

lookup={(r['field'],r['string_id']):r for r in exports}
assert set(lookup)==expected and len(exports)==45 and stats['ask_calls']==0 and stats['acquisition']==7
assert all('손에 넣었다!'in lookup['UTAPB.DAT',i]['text']for i in range(39,46))
assert lookup['UTAPB.DAT',0]['text']=='주점「거북 도락」'
assert all('거북 도락'in lookup['UTAPB.DAT',i]['text']for i in [0,37,38])
assert '뒤치다꺼리'in lookup['UTAPB.DAT',23]['text']and '그 차림'in lookup['UTAPB.DAT',25]['text']and '짝을 이룬'in lookup['UTAPB.DAT',11]['text']
assert lookup['UTAPB.DAT',30]['text'].split('{NEW}')[0].endswith('착각하지 말라고, 이 말이지」')
prior142=load('events-batch-142-proposals.json');assert '착각하지 말라고, 이 말이지'in next(r['text']for r in prior142 if r['field']=='UUTAI2.DAT'and r['string_id']==12)
assert '手にいれた!'in lookup['UTAPB.DAT',39]['japanese']and '희생해야 프로가 되는 건 아니거든' in lookup['UTAPB.DAT',30]['text']
variants=[{'field':r['field'],'string_id':r['string_id'],'current_by_disc':r['current_by_disc'],'current_hex_by_disc':r['current_hex_by_disc']}for r in exports if len(set(r['current_by_disc'].values()))>1]
hexvars=[[r['field'],r['string_id']]for r in exports if len(set(r['current_by_disc'].values()))==1 and len(set(r['current_hex_by_disc'].values()))>1]
assert variants==plan['current_text_variants144']and hexvars==plan['current_same_decoded_hex_variants144']==[]
assert [v['string_id']for v in variants]==[0,14,19]
evidence=load('wutai-pub-disc-variant-source-check-144.json');assert all(r['original_matches_cache']and r['current_matches_cache']for r in evidence)
assert evidence[0]['current19_token_bytes']==''and all(r['current19_token_bytes']for r in evidence[1:])and all(r['source19_token_bytes']for r in evidence)
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-144-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
comp=load('wutai-pub-cross-edition-comparison-144.json')
checks={'direct_rows':45,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':7,'ask_calls':0,'ask_rows':0,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':False,'current_selected_hex_all3_equal':False,'current_variant_locations':variants,'current_same_decoded_hex_variants':hexvars,'current_selected_unmapped_glyphs':0,'source_controls_newlines_indent_trailing_spaces_english_numbers':True,'source_punctuation_preserved_except3_11_one_quote_comma_each':True,'source_punctuation_human_exception':load('wutai-pub-decision-notes-144.json')['punctuation_exception'],'original_expressive_long_vowels_waves_preserved':True,'lexical_long_vowels_not_forced_into_Korean':['イリーナ','ルード','タークス','ウータイ','ラストエリクサー','パワーアップ','ガードアップ','スピードアップ'],'soldiers_target_Corneo_confirmed_in_UTTMPIN3_1':True,'Elena_enemy_plain_colleague_polite_distinguished':True,'Reno_warning_phrase_same_as142':True,'Reno_work_and_leisure_is_character_ethic_not_violence_absolution':True,'Rude_silence_not_expanded_to_unspoken_conviction':True,'current_disc1_empty19_verified_readonly_original_all3_nonempty':True,'current_disc2_3_short14_verified_readonly_original_all3_full':True,'acquisition_canonical7':True,'acquisition_full_item_names_not_officially_verified_marked_provisional':True,'turtle_same_brand_different_modern_campaign':True,'raw_whole_field_or_closed_speech_official_exact_candidates':comp['raw_exact_record_count'],'raw_whole_field_official_exact_count':comp['raw_whole_exact_count'],'confirmed_same_event_official_full_utterances':0,'official_reference_rows_saved':len(refs),'source_valid_text_read_region':458,'source_unread_region':2303,'current_all3_cache_read_region':429,'current_cache_unread_region':2333,'region_valid_text_rows':2761,'region_direct_nonempty':729,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-144-proposals.json',exports),('events-batch-144-checks.json',checks)]:(workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('45초안',dict(stats),'ASK0/획득7/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns),'현재차이3')
for row in warns:print('폭',row)
