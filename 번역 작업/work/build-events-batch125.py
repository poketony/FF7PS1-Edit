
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
reading_plan=json.loads((workspace/'nibel-reading-plan-125.json').read_text(encoding='utf-8-sig'))
data={m:[r for r in rs if r['string_id']in reading_plan['selected_batch_125_ids'][m]]for m,rs in json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8')).items()if m in reading_plan['selected_batch_125_maps']}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-125.txt").read_text(encoding="utf-8-sig").splitlines():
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
refs=load('nibel-official-references-125.json');ref_index={r['id']:r for r in refs}
ref_ids={('NIVL_B22.DAT',0):['$C3510_MAIN_5400_2100_00_cld'],('NIVL_B22.DAT',17):['$C3510_MAIN_3100_2400_00_sep','$C3330_MAIN_4200_1200_00_sep'],('NIVL_B22.DAT',22):['$C3110_MAIN_5130_0300_00_hjo']}
expected={(m,i)for m,ids in reading_plan['selected_batch_125_ids'].items()for i in ids};assert set(plans)==set(rows)==expected and len(expected)==41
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
 if ko!=prev and proposed>display-16 and proposed>current:
  warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 표현·원작 줄을 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'공식 인형·실패작의 어휘와 원작 인물·사건을 구별. 다른 발화의 인과·수식·정식성까지 확장하지 않는다.','reading_evidence':'work/nibel-reading-plan-125.json','status':'draft','apply':False})
lookup={(r['field'],r['string_id']):r for r in exports}
lookup['NIVL_B22.DAT',24].update(status='draft_compound_official_Korean_name_source_unverified',uncertainties=['세피로스·카피·인컴플리트의 정식 한국어 직접 출전 미확인. 일본 공식 포털의セフィロス・コピー는 일본어 개념 증거이며 한국어 전체 이름의 증거는 아님.'])
assert lookup['NIVL_B22.DAT',37]['text'].count('오랜만이네')==1 and '정말'not in lookup['NIVL_B22.DAT',37]['text']
assert lookup['NIVL_B22.DAT',38]['text'].endswith('나는……」')and lookup['NIVL_B22.DAT',41]['text'].count('시간을')==2
assert '예전에 그랬던 것처럼'in lookup['NIVL_B22.DAT',21]['text']and'번호 없음.'in lookup['NIVL_B22.DAT',24]['text']
variants={k:[[m,i]for m,i in rows if len({json.dumps(d[m][i][k],sort_keys=True)for d in all_discs})>1]for k in ['korean','patched_hex','patched_windows']}
assert len(variants['korean'])==40
checks={'direct_rows':41,'stats':dict(stats),'acquisition':0,'ask_calls':0,'selected_source_current_all3':41,'map_original_direct_total':81,'prior_direct_context_read_reserved_later':40,'map_cached_records':84,'map_source_unread':3,'map_source_unread_ids':[34,58,63],'source_controls_newlines_punctuation_indent_english_numbers':True,'original_all3_equal':True,'source_valid_read_region':778,'source_verified_nontext_region':2,'source_unread_region':4993,'current_read_region':780,'official_raw_rows':4,'modern_term_candidate_rows_read':7,'comparison_pairs':4,'raw_full_entry_exact_official':0,'propername_whole_official_Korean_unverified':['NIVL_B22/24 セフィロス・コピー・インコンプリート'],'party_conditional_native_block_verified':True,'source_greeting_emphasis_difference_preserved':True,'source38_unfinished_predicate_preserved':True,'intentional_parallel_repetition':['17 心·痛みの否定','37 나는/나는·소꿉친구야/클라우드야','41 시간을/시간을'],'current_variants_selected41':variants,'width_warnings':warns,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for fn,obj in [('events-batch-125-proposals.json',exports),('events-batch-125-held.json',[]),('events-batch-125-checks.json',checks)]: (workspace/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토41',dict(stats),'폭',warns,'현재본문차이',len(variants['korean']))
