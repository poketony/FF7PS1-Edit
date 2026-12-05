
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
selection=json.loads((workspace/'wutai-reading-plan-140.json').read_text(encoding='utf8'))['selected_batch140_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-140.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-wutai-disc{d}.json')for d in (1,2,3)];plan=load('wutai-reading-plan-140.json')
refs=load('yuffie-official-references-140.json');ref_index={r['id']:r for r in refs}
ref_ids={}
for i in [32]:ref_ids['YOUGAN2.DAT',i]=['$C2410_MAIN_6610_0610_00_yfi','$C2410_MAIN_2400_1000_00_cld','$ev_slu5b_2010_0150_cld_0']
ref_ids['YOUGAN2.DAT',37]=['$C2410_MAIN_6610_1500_00_yfi']
for i in [38,39,40]:ref_ids['YOUGAN2.DAT',i]=['$C2410_MAIN_6610_1510_00_yfi','$C2410_MAIN_6610_1600_00_yfi']
ref_ids['YOUGAN2.DAT',42]=['$C2410_MAIN_6610_2300_00_yfi']
for i in [54,55,56]:ref_ids['YOUGAN2.DAT',i]=['$C2410_MAIN_6700_0900_00_yfi','$C2410_MAIN_6700_1000_00_yfi']
ref_ids['YOUGAN2.DAT',54]+=['$C2410_MAIN_6700_1400_00_cld','$C2410_MAIN_6700_1800_00_cld']
ref_ids['YOUGAN2.DAT',57]=['$C2410_MAIN_6610_2900_00_yfi']
ref_ids['YOUGAN2.DAT',65]=['$ev_pslm7_0010_0060_yfi_0','$C2120_MAIN_3200_0500_00_yfi']
expected={(m,i)for m,ids in selection.items()for i in ids}
assert set(plans)==expected and len(plans)==68
stats=Counter();warns=[];exports=[];held=[];numbers=[];prior=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 if i==57:
  assert ko=='「아, 그러셔?\n 됐어, 마음대로 해!」';checks.append('정식 리버스 한국어 내부 부호를 그대로 채택한 명시적 예외. 일본어 실제 발화 어휘는 같고 부호·표시만 다름. 원문 줄바꿈은 보존.')
 else:assert punct(jp)==punct(ko),(m,i,'부호',punct(jp),punct(ko))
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
 linked_prefix={}
 if i in [51,52,53,58,59,60]:
  prefix_sid=14 if i in [51,52,53]else 69
  linked_prefix={d:{'string_id':prefix_sid,'text':next(t for t in all_discs[int(d)-1][m]if t['string_id']==prefix_sid)['korean'],'hex':next(t for t in all_discs[int(d)-1][m]if t['string_id']==prefix_sid)['patched_hex'],'references':next(t for t in all_discs[int(d)-1][m]if t['string_id']==prefix_sid)['patched_references']}for d in by_disc}
  checks.append(f'현재 {prefix_sid}번 별도MES 도입 뒤 현재 {i}번ASK. 같은ID한글만으로 전체페이지누락이라 판단하지 않음. 원본 전체 초안과 분리된 현재 위치를 함께 보존.')
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=max([width(prev)]+[width(v['text'])for v in linked_prefix.values()])
 if proposed>display or (ko!=prev and proposed>display-16):
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'current_linked_prefix_by_disc':linked_prefix,'current_single_slot_is_not_full_dialogue':bool(linked_prefix),'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/wutai-reading-plan-140.json','status':'draft','apply':False})

lookup={(r['field'],r['string_id']):r for r in exports}
assert set(lookup)==expected and len(exports)==68 and stats['ask_calls']==15 and stats['acquisition']==0
assert lookup['YOUGAN2.DAT',1]['text'].endswith('게임의 상태를 저장할 수 없습니다.')
for ids in [[38,39,40],[51,52,53],[54,55,56],[58,59,60]]:
 bodies=[lookup['YOUGAN2.DAT',i]['text'].rsplit('\n    ',2)[0]for i in ids];assert len(set(bodies))==1,ids
assert '관심 없어'in lookup['YOUGAN2.DAT',32]['text'] and lookup['YOUGAN2.DAT',32]['text'].count('1번')==2
assert lookup['YOUGAN2.DAT',57]['text']=='「아, 그러셔?\n 됐어, 마음대로 해!」'
assert all(len(lookup['YOUGAN2.DAT',i]['current_linked_prefix_by_disc'])==3 for i in [51,52,53,58,59,60])
assert all(lookup['YOUGAN2.DAT',i]['text'].count('{NEW}')==3 for i in [51,52,53])and all(lookup['YOUGAN2.DAT',i]['text'].count('{NEW}')==2 for i in [58,59,60])
assert all('{YUFFIE}'not in lookup['YOUGAN2.DAT',i]['text']for i in range(31,65))
variants=[{'field':r['field'],'string_id':r['string_id'],'current_by_disc':r['current_by_disc'],'current_hex_by_disc':r['current_hex_by_disc']}for r in exports if len(set(r['current_by_disc'].values()))>1]
hexvars=[[r['field'],r['string_id']]for r in exports if len(set(r['current_by_disc'].values()))==1 and len(set(r['current_hex_by_disc'].values()))>1]
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-140-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
checks={'direct_rows':68,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':0,'ask_calls':stats['ask_calls'],'ask_rows':15,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':not bool(variants),'current_variant_locations':variants,'current_same_decoded_hex_variants':hexvars,'current_selected_unmapped_glyphs':0,'source_controls_newlines_indent_trailing_spaces_english_numbers':True,'source_punctuation_preserved_except_official_adoption57':True,'official_internal_Korean_punctuation_exception_ids':[57],'same_spoken_words_punctuation_layout_only_manual_adoption_ids':[57],'raw_whole_field_or_closed_speech_official_exact_candidates':load('yuffie-cross-edition-comparison-140.json')['raw_exact_record_count'],'raw_whole_field_official_exact_count':0,'same_event_whole_raw_exact_transplants':0,'normalizer_used_as_sole_proof':False,'official_reference_rows_saved':len(refs),'original_fake_savepoint_negative_preserved':True,'leader_variants_0_2_8_Cloud_Tifa_Cid_source_if_confirmed':True,'identical_yuffie_speech_sets_identical_Korean':True,'unintentional_ending_repetition_reviewed_separately_from_original_refrains':True,'name_not_added_before_original_name_insertion':True,'current_six_dialogues_split_intro_not_missing':True,'current_split_evidence':'work/yuffie-current-split-dialogue-evidence-140.json','current_linked_prefix_slots':[14,69],'no_extra_coverage_for_original_unused14_current_extra69':True,'source_valid_text_read_region':plan['source_text_locations_read'],'current_all3_cache_read_region':70,'region_valid_text_rows':plan['valid_text_rows'],'region_direct_nonempty':729,'region_original_stored_slots':2761,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-140-proposals.json',exports),('events-batch-140-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('68초안',dict(stats),'ASK15/획득0/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns),'현재본문변형',len(variants),'같은읽기hex변형',hexvars)
for row in warns:print('폭',row)
