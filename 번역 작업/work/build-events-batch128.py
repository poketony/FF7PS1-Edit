
from pathlib import Path
from collections import Counter
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text


workspace=Path("work")
reading_plan=json.loads((workspace/'nibel-reading-plan-128.json').read_text(encoding='utf-8-sig'))
data={m:[r for r in rs if r['string_id']in reading_plan['selected_batch_128_ids'][m]]for m,rs in json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8')).items()if m in reading_plan['selected_batch_128_maps']}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-128.txt").read_text(encoding="utf-8-sig").splitlines():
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

load=lambda n:json.loads((workspace/n).read_text(encoding='utf-8-sig'))
all_discs=[{m:{r['string_id']:r for r in rs}for m,rs in load(f'events-extraction-nibel-revisit-disc{d}.json').items()if m in data}for d in [1,2,3]]
refs=load('nibel-official-references-128.json');ref_index={r['id']:r for r in refs}
ref_ids={('NIVGATE2.DAT',1):['$C1910_MAIN_1000_0200_00_sep'],('NIVGATE2.DAT',2):['$C1910_MAIN_1000_0100_00_sep'],('NIVGATE2.DAT',3):['$C1910_MAIN_1000_0200_00_sep','$C1910_MAIN_1000_0210_00_sep'],('NIVGATE2.DAT',4):['$C1910_MAIN_1000_0300_00_cld'],('NIVGATE2.DAT',5):['$C1910_MAIN_1000_0400_00_sep','$C1910_MAIN_1000_0410_00_sep','$C1910_MAIN_1000_0500_00_sep'],('NIVGATE2.DAT',6):['$C1910_MAIN_1000_0800_00_sep'],('NIVGATE2.DAT',7):['$C1910_MAIN_1000_0810_00_sep'],('NIVGATE2.DAT',29):['$C1910_MAIN_8100_1200_00_tif'],('NIVGATE2.DAT',33):['$ev_town7_2250_0050_cld_2']}
expected={(m,i)for m,ids in reading_plan['selected_batch_128_ids'].items()for i in ids};assert set(plans)==set(rows)==expected and len(expected)==58
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·〜]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 punct_basis=ko
 assert punct(jp)==punct(punct_basis),(m,i,'부호',punct(jp),punct(ko))
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'영어/숫자')
 assert not r['ask']
 by_disc={str(d+1):all_discs[d][m][i]for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if proposed>display or (ko!=prev and proposed>display-16):
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 표현·원작 줄을 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'기발행30가족대사·127안심/시시함·123인식변화와현대공식대사를직접대조.실제어구·시점·상대·표시형태차이를보존.','reading_evidence':'work/nibel-reading-plan-128.json','status':'draft','apply':False})
lookup={(r['field'],r['string_id']):r for r in exports}
anchors=load('nibel-gate-original-anchors-128.json');published=next(Path('outputs').glob('30-*.md')).read_text('utf-8-sig');reused=[]
for a in anchors[:7]:
 i=a['string_id'];r=lookup['NIVGATE2.DAT',i];old=a['previous_text'];expected=old if i!=5 else old.replace('제노바다.\n ','제노바다」{NEW}\n「',1);assert r['text']==expected,(i,r['text'],expected)
 section=None;matched=[]
 for l in published.splitlines():
  if l.startswith('##')and'.DAT'in l:section=re.search(r'[A-Z0-9_]+\.DAT',l).group()
  if section=='NIVGATE.DAT'and l.startswith(f'| **{i}**'):matched.append(l)
 assert len(matched)==1 and (old.replace('\n','↵')in matched[0]or old.replace('\n','↵').replace('↵ ','↵␠')in matched[0])
 reused.append({'previous_output':30,'string_id':i,'wording_equal':True,'JP_hex_KO_exact':i!=5,'only_original_presentation_change':i==5})
assert '환각인 걸 알고 있으면\n 아무것도 두렵지 않아'in lookup['NIVGATE.DAT',27]['text']
a=next(r for r in anchors if r.get('previous_output')==127 and r.get('string_id')==23);assert '환상인 걸 알고 있으면\n 아무것도 두렵지 않아'in a['text']
assert '시시해'in lookup['NIVGATE.DAT',37]['text']and'시시한 환각'in next(r for r in anchors if r.get('previous_output')==127 and r.get('string_id')==20)['text']
assert '내 기억으론'not in lookup['NIVGATE2.DAT',29]['text']and'솔저로'not in lookup['NIVGATE2.DAT',29]['text']
assert lookup['NIVL_2.DAT',4]['text']=='{CLOUD}\n「마황로로! 5년 전의 마황로로!」'
lookup['NIVGATE2.DAT',2].update(status='draft_official_text_preserved_layout_pending',uncertainties=['공식 한국어와 원작 한 줄을 유지하면215px/현행최소창183px추정.축약·줄추가없음.실제창·폰트검수후레이아웃조정판단필요.'])
variants={k:[[m,i]for m,i in rows if len({json.dumps(d[m][i][k],sort_keys=True)for d in all_discs})>1]for k in ['korean','patched_hex','patched_windows']};assert len(variants['korean'])==7
checks={'direct_rows':58,'stats':dict(stats),'acquisition':0,'ask_calls':0,'selected_source_current_all3':58,'new_source_current_records_read':32,'selected_previously_read_115_records':26,'selected_maps_cached_records':91,'selected_maps_phase_source_read':69,'selected_maps_source_unread':22,'source_controls_newlines_punctuation_indent_english_numbers':True,'original_all3_equal':True,'source_valid_read_region':857,'source_verified_nontext_region':2,'source_unread_region':4914,'current_read_region':859,'official_raw_rows':11,'modern_related_scene_rows_read':31,'additional_remake_term_row_read':1,'comparison_pairs':9,'raw_full_entry_exact_official':0,'official_text_layout_pending':[['NIVGATE2.DAT',2]],'previous30_reused':reused,'source5_presentation_diff_not_word_change':True,'fear_sentence_echo_with127_preserved':True,'kudaranai_lexical_echo_with127_preserved':True,'Tifa_arrival_denial_not_rewritten_from_future_knowledge':True,'source48_any_event_not_surprising_preserved':True,'intentional_repetitions':['NIVGATE/26 왜/왜','NIVGATE2/1·3 같은 질문','NIVL_2/2 어디로/어디로','NIVL_2/4 마황로로/마황로로'],'shared_family_routine_full_dynamic_reachability_and_models_unverified':True,'current_variants_selected58':variants,'width_warnings':warns,'all_estimated_overflows_included':True,'soft_margin_rule':'창초과전부/변경문구는현행대비길이증가무관여유16px미만표시','proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for fn,obj in [('events-batch-128-proposals.json',exports),('events-batch-128-held.json',[]),('events-batch-128-checks.json',checks)]: (workspace/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토58',dict(stats),'폭',warns,'공식11·기발행6동일+1표시차이','현재차이7')
