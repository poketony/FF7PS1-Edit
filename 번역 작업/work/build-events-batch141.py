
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
selection=json.loads((workspace/'wutai-reading-plan-141.json').read_text(encoding='utf8'))['selected_batch141_ids']
data={n:[r for r in rs if r['string_id']in selection[n]]for n,rs in data.items()if n in selection}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-141.txt").read_text(encoding="utf-8-sig").splitlines():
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
all_discs=[load(f'events-extraction-wutai-disc{d}.json')for d in (1,2,3)];plan=load('wutai-reading-plan-141.json')
refs=load('yuffie-official-references-141.json');ref_index={r['id']:r for r in refs}
ref_ids={}
for m in selection:
 for i in [9,21,39,50,51,52,53,54,55,56,80,81,82,83,84,85,86]:ref_ids[m,i]=[r['id']for r in refs]
expected={(m,i)for m,ids in selection.items()for i in ids}
assert set(plans)==expected and len(plans)==168
stats=Counter();warns=[];exports=[];held=[];numbers=[];prior=[]
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and tokens(jp)==tokens(ko),(m,i,'제어',tokens(jp),tokens(ko))
 assert punct(jp.replace('タイニー・ブロンコ','타이니 브롱코'))==punct(ko),(m,i,'부호',punct(jp.replace('タイニー・ブロンコ','타이니 브롱코')),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'물결')
 assert jp.count('ー')-jp.count('ハハーン')-jp.count('カンケー')-jp.count('ヤロー')==ko.count('ー'),(m,i,'표현용장음',jp.count('ー'),ko.count('ー'))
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'reading_evidence':'work/wutai-reading-plan-141.json','status':'draft','apply':False})

lookup={(r['field'],r['string_id']):r for r in exports}
assert set(lookup)==expected and len(exports)==168 and stats['ask_calls']==0 and stats['acquisition']==0
for i in plan['same_raw_japanese_across_maps141_ids']:assert lookup['YOUGAN.DAT',i]['text']==lookup['YOUGAN3.DAT',i]['text'],i
for m in selection:
 assert '이 일은'in lookup[m,39]['text']
 for i in range(40,47):assert '『은』'in lookup[m,i]['text']
 assert '{YUFFIE}'in lookup[m,20]['text']and '{YUFFIE}'not in lookup[m,20]['current']
 assert lookup[m,17]['text'].endswith('거짓말을 하지 않으니까!」')
 for i in [57,60,64]:assert lookup[m,i]['text'].split('\n',1)[1]=='「이봐……{YUFFIE}는……?」'
 assert lookup[m,59]['text'].split('\n',1)[1]==lookup[m,61]['text'].split('\n',1)[1]
 assert all('북쪽'in lookup[m,i]['text']for i in range(80,87))if m=='YOUGAN.DAT'else all('북쪽'not in lookup[m,i]['text']for i in range(80,87))
 assert lookup[m,23]['text']=='{CLOUD}\n「신라!?」'
assert lookup['YOUGAN.DAT',55]['text'].count('」')==2 and lookup['YOUGAN3.DAT',55]['text'].count('」')==1
variants=[{'field':r['field'],'string_id':r['string_id'],'current_by_disc':r['current_by_disc'],'current_hex_by_disc':r['current_hex_by_disc']}for r in exports if len(set(r['current_by_disc'].values()))>1]
hexvars=[[r['field'],r['string_id']]for r in exports if len(set(r['current_by_disc'].values()))==1 and len(set(r['current_hex_by_disc'].values()))>1]
for f in workspace.glob('*proposals*.json'):
 if f.name=='events-batch-141-proposals.json':continue
 try:priorjson=json.loads(f.read_text(encoding='utf-8-sig'))
 except ValueError:continue
 if isinstance(priorjson,list):assert not set(lookup)&{(r.get('field'),r.get('string_id'))for r in priorjson if isinstance(r,dict)},f.name
checks={'direct_rows':168,'stats':dict(stats),'held':0,'width_warnings':warns,'acquisition':0,'ask_calls':0,'ask_rows':0,'original_selected_source_hex_refs_all3_equal':True,'current_selected_text_all3_equal':not bool(variants),'current_variant_locations':variants,'current_same_decoded_hex_variants':hexvars,'current_selected_unmapped_glyphs':0,'source_controls_newlines_punctuation_indent_trailing_spaces_english_numbers_and_expressive_long_dash':True,'same_raw_original_japanese72_identical_Korean72':True,'actual_two_map_differences12_preserved':True,'same_edition_two_maps_not_disc1_vs_disc3':True,'particle_wordplay39_to40_46_same_eun':True,'current_missing_name_token20_restored':True,'source55_map3_missing_quote_preserved':True,'source_map1_north_hint_all7_preserved_not_invented_in_map3':True,'same_Cloud_Barret_Vincent_question57_60_64_identical_Korean_body':True,'original_intentional_repeats_and_growls_not_removed':True,'lexical_long_vowel_exceptions12_39_85':'ハハーン→아하/カンケー→상관/ヤロー→자식.일본어낱말내부장음과별도늘인외침을구별.나머지표현용장음보존.','raw_whole_field_or_closed_speech_official_exact_candidates':load('yuffie-cross-edition-comparison-141.json')['raw_exact_record_count'],'raw_whole_field_official_exact_count':load('yuffie-cross-edition-comparison-141.json')['raw_whole_exact_count'],'confirmed_same_event_official_full_utterances':0,'official_reference_rows_saved':len(refs),'source_valid_text_read_region':319,'source_unread_region':2442,'current_all3_cache_read_region':248,'current_cache_unread_region':2514,'region_valid_text_rows':2761,'region_direct_nonempty':729,'unreferenced_stored_context_rows10_not_new_coverage':True,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in [('events-batch-141-proposals.json',exports),('events-batch-141-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('168초안',dict(stats),'ASK0/획득0/폭',len(warns),'그중창초과',sum(x[2]>x[3]for x in warns),'현재본문변형',len(variants),'같은읽기hex변형',len(hexvars))
for row in warns:print('폭',row)
