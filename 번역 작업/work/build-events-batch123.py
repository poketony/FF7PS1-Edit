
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
reading_plan=json.loads((workspace/'nibel-reading-plan-123.json').read_text(encoding='utf-8-sig'))
data={m:[r for r in rs if r['string_id']in reading_plan['selected_batch_123_ids'][m]]for m,rs in json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8')).items()if m in reading_plan['selected_batch_123_maps']}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-123.txt").read_text(encoding="utf-8-sig").splitlines():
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
refs=load('nibel-official-references-123.json');ref_index={r['id']:r for r in refs}
ref_ids={('NVMKIN22.DAT',44):['$C1910_MAIN_5800_0200_00_sep'],('NVMKIN22.DAT',49):['$C1910_MAIN_5800_0400_00_sep'],('NVMKIN22.DAT',56):['$C1910_MAIN_5800_0900_00_cld'],('NVMKIN22.DAT',127):['$C1910_MAIN_7800_0400_00_tif'],('NVMKIN32.DAT',73):['$C1910_MAIN_7900_0800_00_cld','$C1910_MAIN_7900_0810_00_cld'],('NVMKIN32.DAT',74):['$C1910_MAIN_7900_1200_00_cld'],('NVMKIN1.DAT',147):['$C1910_MAIN_7900_0400_00_cld']}
expected={(m,i)for m,ids in reading_plan['selected_batch_123_ids'].items()for i in ids}
assert set(plans)==set(rows)==expected and len(expected)==30
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·〜]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 punct_basis=ko.replace('아, 맞다!','아 맞다!')if(m,i)==('NVMKIN22.DAT',44)else ko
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
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'실제 어구·어미와 화자·상대·사건을 직접 대조. 여운·줄·표시 틀 차이만인127은 공식 표현을 재사용하고,73의返せ와74의존경·동경은 현대의 다른 문구로 바꾸지 않는다.','reading_evidence':'work/nibel-reading-plan-123.json','status':'draft','apply':False})
lookup={(r['field'],r['string_id']):r for r in exports}
# Match the already published drafts, not just a newly re-created translation.
source=load('events-extraction-nibel-revisit-disc1.json');oldmap={r['string_id']:r for r in source['NVMKIN21.DAT']};oldplans={}
for batch in [33,35]:
 section=None
 for line in (workspace/f'events-batch-{batch}.txt').read_text('utf-8-sig').splitlines():
  if line.startswith('['):section=line[1:-1]+'.DAT'
  elif section=='NVMKIN21.DAT'and'|'in line:
   sid,*cols=line.split('|');oldplans[int(sid)]=(batch,cols)
reused=[]
for i in [44,47,49,51,52,56,59,127]:
 r=lookup['NVMKIN22.DAT',i];old=oldmap[i];batch,cols=oldplans[i];text=old['korean']if cols[0]=='@'else cols[0].replace('↵','\n')
 assert r['japanese']==old['japanese']and r['japanese_hex']==old['japanese_hex']and r['text']==text
 published=next(Path('outputs').glob(f'{batch:02}-*.md')).read_text('utf-8-sig');section=None;matched=[]
 for l in published.splitlines():
  if l.startswith('##')and'.DAT'in l:section=l.split()[-1]
  if section=='NVMKIN21.DAT'and l.startswith(f'| **{i}**'):matched.append(l)
 assert len(matched)==1,(batch,i,matched)
 line=matched[0]
 assert text.replace('\n','↵')in line or text.replace('\n','↵').replace('↵ ','↵␠')in line
 reused.append({'old_output':batch,'old_field':'NVMKIN21.DAT','new_field':'NVMKIN22.DAT','string_id':i,'JP_hex_KO_equal':True})
for i in [73,74]:lookup['NVMKIN32.DAT',i]['uncertainties']=['원작 이름표 없음. 문맥상 클라우드의 발화로 해석하되 별도 표시 이름을 추가하지 않음. 실물 모델·게임 구동 미검수.']
for i in [44,47,49,51,52,56,59]:lookup['NVMKIN22.DAT',i]['uncertainties']=['저장된 원본 cl 루틴의 MES 참조를 포함. 이 발화의 전체 동적 도달성과 실제 모델은 미확인. 원작 CLOUD 삽입 그대로 보존.']
variants={k:[[m,i]for m,i in rows if len({json.dumps(d[m][i][k],sort_keys=True)for d in all_discs})>1]for k in ['korean','patched_hex','patched_windows']}
assert not variants['korean']
checks={'direct_rows':30,'stats':dict(stats),'acquisition':0,'ask_calls':0,'selected_source_current_all3':30,'prior_direct_context_read':12,'selected_maps_original_ref_total':42,'unread_direct_within_selected_maps':0,'source_controls_newlines_punctuation_indent_english_numbers':True,'original_all3_equal':True,'source_valid_read_region':641,'source_verified_nontext_region':2,'source_unread_region':5130,'current_read_region':643,'official_raw_rows':8,'modern_related_scene_rows_read':35,'comparison_pairs':6,'raw_full_entry_exact_official':0,'manually_confirmed_same_lexical_speech_different_presentation':[127,56],'prior_published_JP_hex_KO_equal':reused,'explicit_Korean_punctuation_exception':[{'field':'NVMKIN22.DAT','string_id':44,'note':'기존33 초안의 아, 맞다!에서 감탄사 뒤 한국어 쉼표1개를 함께 재사용. 원문 쉼표·느낌표·여운·줄은 모두 보존. 공식 한국어 완전 일치 사례가 아님.'}],'intentional_parallel_endings':['NVMKIN32/74 존경했는데/동경했는데: 원작 のに/のに'],'current_variants_selected30':variants,'width_warnings':warns,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for fn,obj in [('events-batch-123-proposals.json',exports),('events-batch-123-held.json',[]),('events-batch-123-checks.json',checks)]: (workspace/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('검토30',dict(stats),'폭',warns,'동일기발행',len(reused))
