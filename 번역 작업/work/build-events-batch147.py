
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
selection=json.loads((workspace/'wutai-reading-plan-147.json').read_text(encoding='utf8'))['selected_batch147_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-147.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-wutai-disc{d}.json')for d in (1,2,3)];plan=load('wutai-reading-plan-147.json')
refs=load('dachao-rescue-official-references-147.json');ref_index={r['id']:r for r in refs};ref_ids={}
ref_ids['DATIAO_6.DAT',0]=['$pv_pslm7_0562_0010_yfi_0','$C3110_MAIN_3850_0300_00_yfi']
for i in [15,16,17,19,21,22,24,28,32,36,42,43,47,48,49,50,54,55,56,57,60,69,70,72,74,75,79,81,82]:ref_ids['DATIAO_6.DAT',i]=['$name_cln']
for i in [15,16,21,24]:ref_ids.setdefault(('DATIAO_6.DAT',i),[]).extend(['$ev_slu5b_3730_0060_cln_0','$ev_slu5b_3730_0080_cln_0','$ev_slu5b_3730_0200_cln_0','$ev_slu5b_3740_0040_cln_0'])
for i in [71,73,76,78,80,83,86,95,97,99]:ref_ids['DATIAO_6.DAT',i]=['$menu_Loading_Character_Reno_Title','$C3320_MAIN_0500_1000_00_ren']
for i in [77,84]:ref_ids['DATIAO_6.DAT',i]=['$menu_Loading_Character_Rude_Title','$ba_slu5b_5020_2010_0020_lud_0']
for i in [18,58,85,87,96]:ref_ids['DATIAO_6.DAT',i]=['$C2110_MAIN_1600_1600_00_eln']
ref_ids['DATIAO_6.DAT',38]=[next(r['id']for r in refs if r['jp_text']=='ミッドガル')]
ref_ids['DATIAO_6.DAT',46]=[r['id']for r in refs if r['jp_text']=='興味ないね'and r['kr_text']]
ref_ids['DATIAO_6.DAT',48].extend(['$en_Aps_Standard','$ev_undg6_8110_0360_cln_0'])
ref_ids['DATIAO_6.DAT',50].append('$ev_slu5b_3780_0280_cln_0');ref_ids['DATIAO_6.DAT',51]=['$ev_slu5b_3780_0290_cld_0']
for i in [54,78]:ref_ids.setdefault(('DATIAO_6.DAT',i),[]).extend(['$ev_slu5b_3780_0300_cln_0','$ev_slu5b_3780_0310_cln_0','$ev_slu5b_3780_0310_cln_1','$ev_slu5b_3780_9001_cut1_0','$ev_slu5b_3780_9002_cut2_0','$ev_slu5b_3780_9003_cut3_0'])
for i,key in [(55,'0350'),(56,'0370'),(57,'0390')]:ref_ids['DATIAO_6.DAT',i].append(f'$ev_slu5b_3780_{key}_cln_0')
expected={(m,i)for m,ids in selection.items()for i in ids};assert set(plans)==expected and len(plans)==89
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
acq=set()
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 punct_basis=jp.replace('ルード、と','ルード')if i==76 else jp.replace('あまえるなよ、と','あまえるなよ')if i==86 else jp
 assert punct(punct_basis)==punct(ko),(m,i,'부호',punct(punct_basis),punct(ko))
 spoken_jp=jp
 for lexical in ['ウータイ','イリーナ','ルード','タークス','スマート','てめー','どー','いー','わりー']:spoken_jp=spoken_jp.replace(lexical,'')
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/wutai-reading-plan-147.json','status':'draft-provisional'if provisional else'draft','final_wording_held':provisional,'apply':False})



lookup={(r['field'],r['string_id']):r for r in exports};assert set(lookup)==expected and len(exports)==89 and stats['ask_calls']==1 and stats['acquisition']==0
q=lambda i:lookup['DATIAO_6.DAT',i]
assert q(0)['text']=='우타이 다차오상'and '{CID} 영감' in q(31)['text']
assert all(q(i)['text'].split('「')[1].split('!')[0]=='으헉'for i in [29,30,31])
assert all(q(i)['japanese'].count('」')==q(i)['text'].count('」')==0 for i in [27,36,60])
assert '세련되지는 못하군'in q(40)['text']and '인기를 얻고 싶으면'in q(41)['text']and '주문'not in q(41)['text']
assert '지독한 짓'in q(67)['text']and '피가 쏠려'in q(59)['text']and '밧줄 탈출'in q(20)['text']
assert '관심 없어!'in q(46)['text']and '{YUFFIE} 일행을'in q(46)['text']and '아프스'in q(48)['text']
assert q(54)['text'].split('{NEW}')[0]=='코르네오\n「금방 끝나니까 들어 보라고」'
oldlines=Path('outputs/15-코르네오의-저택과-세-갈래.md').read_text('utf8').splitlines();canon=load('dachao-rescue-decision-notes-147.json')['canonical_repeated_responses147']
for i in [55,56,57]:assert q(i)['text']==canon[str(i)]
assert '    1 죽음을 각오했을 때\n    2 승리를 확신했을 때\n    3 영문을 알 수 없을 때'in q(54)['text']
assert ' 1 죽음을 각오했을 때\n 2 승리를 확신했을 때\n 3 영문을 알 수 없을 때'in q(78)['text']
assert q(78)['ask']==[]and q(78)['original_references'][0]['opcode']=='mes'and q(54)['original_references'][0]['opcode']=='ask'
assert q(77)['text']=='루드\n「……일이지」'and q(84)['text']=='루드\n「……일이니까」'
assert '고맙다고 해야\n 하는 건가'in q(93)['text']and q(88)['text']=='{TIFA}\n「아……고마워」'
assert q(82)['japanese'].count('い')==3 and q(82)['japanese'].count('ぃ')==5 and q(82)['text'].count('이')==8
assert q(100)['text'].count('〜')==q(100)['japanese'].count('〜')==7 and '〜〜!'in q(100)['text']
variants=[{'field':r['field'],'string_id':r['string_id'],'current_by_disc':r['current_by_disc'],'current_hex_by_disc':r['current_hex_by_disc']}for r in exports if len(set(r['current_by_disc'].values()))>1]
hexvars=[[r['field'],r['string_id']]for r in exports if len(set(r['current_by_disc'].values()))==1 and len(set(r['current_hex_by_disc'].values()))>1]
assert variants==plan['current_text_variants147']and hexvars==plan['current_same_decoded_hex_variants147']==[]
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-147-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
comp=load('dachao-rescue-cross-edition-comparison-147.json')
checks={'direct_rows':89,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':0,'ask_calls':1,'ask_rows':1,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':False,'current_selected_hex_all3_equal':False,'current_variant_locations':variants,'current_same_decoded_hex_variants':hexvars,'current_selected_unmapped_glyphs':0,'source_controls_newlines_indent_trailing_spaces_english_numbers':True,'punctuation_preserved_except76_86_one_quote_comma_each':True,'unclosed_source_quotes27_36_60_preserved':True,'source78_question_comma_oddity_preserved':True,'lexical_long_vowels_not_forced_into_Korean':['ウータイ','イリーナ','ルード','タークス','スマート','てめー','どー','いー','わりー'],'name_macro_Cid31_restored_from_source':True,'same_JP_reaction29_30_31_same_Korean':True,'same_JP_and_hex_response55_56_57_matches_reconciled15':True,'first_question_phrase54_official_exact_via_original_reprise15':True,'fake_choices78_MES_not_actual_player_ASK':True,'all_three_choice_contents_same_as15':True,'punishment_question_vs_original15_truth_question_not_confused':True,'Cait_women_popularity_not_ordering_women':True,'smart_means_elegant_not_intelligent':True,'rope_escape_not_generic_trap_escape':True,'eerie_cruel_not_admired_as_bold':True,'Vincent93_question_not_decision':True,'same_source_extra_vowel82_8_Korean_i_preserved':True,'last_Yuffie7_waves_including_double_last_preserved':True,'Elena_enemy_plain_colleague_polite':True,'all_female_party_condition69_grounded_in_PRtYQ':True,'original_Rapps619_battle_reference_only_not_new_battle_translation':True,'original_Aps_kill_word_preserved_despite_modern_event_changes':True,'phone_formal_then_dayoff_discretion_not_rewritten_as_consistency_fix':True,'raw_whole_field_or_closed_speech_official_exact_candidates':comp['raw_exact_record_count'],'raw_whole_field_official_exact_count':comp['raw_whole_exact_count'],'confirmed_same_event_official_full_utterances':0,'internal_reprise_from_prior_official_adopted54_first_page':1,'official_reference_rows_saved':len(refs),'source_valid_text_read_region':639,'source_unread_region':2122,'current_all3_cache_read_region':593,'current_cache_unread_region':2169,'region_valid_text_rows':2761,'region_direct_nonempty':729,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-147-proposals.json',exports),('events-batch-147-checks.json',checks)]:(workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('89초안',dict(stats),'ASK1/획득0/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns),'공식33/현재차이2')
for row in warns:print('폭',row)
