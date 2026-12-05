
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
data=json.loads((workspace/"events-extraction-chocobo-prison-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in {'DESERT1.DAT','DESERT2.DAT','CRCIN_2.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-85.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'DESERT1.DAT':'사막에서 돌아오는 길','DESERT2.DAT':'사막 지도명','CRCIN_2.DAT':'초코보 대기실·첫 경주와 자유'}
stats=Counter()
warns=[]
out=[]
exports=[]
inline=lambda t:re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),t).replace("\n","↵")
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r"\{[^{}]*\}","",t))
for (name,sid), (proposal,note,*checks) in plans.items():
    r=rows[name,sid]
    jp=r["japanese"]
    prev=r["korean"]
    ko=prev if proposal=="@" else proposal.replace("↵","\n")
    if "手にいれた!" in jp or "手に入れた!" in jp:
        assert "손에 넣었다!" in ko,(name,sid,ko)
    assert tokens(jp)==tokens(ko),(name,sid,tokens(jp),tokens(ko))
    punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r"\{[^{}]*\}","",t).replace("、",",").replace("。",".").replace("・","·"))
    compared_jp=jp
    punctuation_exceptions={('CRCIN_2.DAT',23),('CRCIN_2.DAT',24),('CRCIN_2.DAT',26)}
    assert (name,sid) in punctuation_exceptions or punctuation(compared_jp)==punctuation(ko),(name,sid,punctuation(compared_jp),punctuation(ko))
    if (name,sid)in punctuation_exceptions:
        assert punctuation(compared_jp).count(',')==punctuation(ko).count(',')+1
        assert [c for c in punctuation(compared_jp)if c!=',']==[c for c in punctuation(ko)if c!=',']
        checks.append('한국어 문장의 자연스러운 호흡을 위해 원작 쉼표1개를 생략. 원문 열과 바이트는 그대로 보존하고 다른 부호·제어는 모두 대조.')
    assert jp.count("〜")==ko.count("〜"),(name,sid,"wave")
    assert [len(s)-len(s.lstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.lstrip(" ")) for s in ko.split("\n")],(name,sid,"indent")
    assert [len(s)-len(s.rstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.rstrip(" ")) for s in ko.split("\n")],(name,sid,"trailing spaces")

    assert literal(jp)==literal(ko),(name,sid,literal(jp),literal(ko))
    for ask in r["ask"]:
        raw=bytes.fromhex(ask["bytes"])
        assert raw[0]==0x48 and raw[3]==sid, (name,sid,raw)
        original,translated=(text.rsplit("{NEW}",1)[-1].removeprefix("\n").split("\n") for text in (jp,ko))
        start,end=raw[4:6]
        lines=end-start+1
        original_indent=[len(s)-len(s.lstrip(" ")) for s in original[-lines:]]
        translated_indent=[len(s)-len(s.lstrip(" ")) for s in translated[-lines:]]
        assert original_indent==translated_indent,(name,sid,original_indent,translated_indent)
        assert all(n>=3 for n in original_indent),(name,sid,original_indent)
        if len(original)-lines!=start:
            checks.append("원본 ASK 행 번호와 문자열에서 센 표시 줄은 차이가 있다. 원본 바이트와 들여쓰기를 모두 유지하고 커서 위치를 확인.")
        checks.append(f'ASK {ask["bytes"]}.')
        stats["ask"]+=1
    if jp.count("♥"):
        checks.append(f"원본 하트 D9 {jp.count('♥')}개 보존.")
    if r["unmapped_korean_glyphs"]:
        checks.append("현행 추출에서 미해석 글리프 있음.")
    if proposal!="@":
        widths_found=[w["width"] for w in r["patched_windows"]] or [win[1][2] for win in r["reference_windows"] if win]
        display=min(widths_found,default=320)
        proposed,current=width(ko),width(prev)
        if proposed>display-16 and proposed>current:
            warns.append((name,sid,proposed,display,current))
            checks.append(f"기본 이름 기준 글꼴 추정 {proposed}px / 현행 창 {display}px. 창 경계 확인.")
    if (not out or out[-1][0]!=name):
        out.append((name,[f"## {titles[name]} · {name}","",
            "| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |",
            "|---|---|---|---|---|---|"]))
    location=" · ".join(q["opcode"]+" "+q["script_offset"] for q in r["original_references"])
    control=code(" ".join(r["control_bytes"])) if r["control_bytes"] else "—"
    if checks:
        control+=" · "+" ".join(checks)
    assert ko != ""
    format_cell=lambda t:code(t) if t else "—"
    out[-1][1].append("| "+" | ".join([f"**{sid}** · {location}",format_cell(jp),format_cell(prev),format_cell(ko),note,control])+" |")
    stats["keep" if ko==prev else "edit"]+=1
    exports.append({'field':name,'discs':[1,2,3],'string_id':sid,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'status':'draft','apply':False})















expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==52 and stats['ask']==2,(len(plans),dict(stats),set(plans)^expected)
numeric_exceptions={('CRCIN_2.DAT',8)}
assert all((r['field'],r['string_id'])in numeric_exceptions or re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
assert re.findall(r'\d+',next(r['japanese']for r in exports if(r['field'],r['string_id'])==('CRCIN_2.DAT',8)))==['1']
assert'단 하루 만에'in next(r['text']for r in exports if(r['field'],r['string_id'])==('CRCIN_2.DAT',8))
lookup={(r['field'],r['string_id']):r for r in exports};diffs={};variants=[]
all_discs=[json.loads((workspace/f'events-extraction-chocobo-prison-disc{d}.json').read_text(encoding='utf-8'))for d in [1,2,3]]
for n,rs in data.items():
 ds=[x[n]for x in all_discs]
 for a,b,c in zip(*ds,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  key=(n,a['string_id'])
  if key in lookup:
   lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
   lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
  if len({q['korean']for q in [a,b,c]})>1:variants.append({'field':n,'string_id':a['string_id'],'current_by_disc':{str(i+1):d['korean']for i,d in enumerate([a,b,c])}})
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(ds[0],ds[1])if a['korean']!=b['korean']],'D2_vs_D3':[b['string_id']for b,c in zip(ds[1],ds[2])if b['korean']!=c['korean']]}
assert len(variants)==2 and diffs['CRCIN_2.DAT']['D1_vs_D2']==[0,46]
assert all(not d['D2_vs_D3']for d in diffs.values())
for r in exports:
 if r['field']=='DESERT2.DAT':r['status']='draft_needs_official_term_confirmation'
held=[]
for n,rs in data.items():
 for r in rs:
  if not r['original_references']:
   held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{str(d):next(x['korean']for x in all_discs[d-1][n]if x['string_id']==r['string_id'])for d in [1,2,3]},'text':'','status':'held_no_direct_mes_ask_reference','reason':'일본어·현재를 읽었으나 원본3판 직접 참조가 없어 적용 보류. 표시 경로 전체가 없다고 단정하지 않음. CRCIN_2/44·49의 임시 메시지와 개발용 선택지도 정상 진행 대사로 확정하지 않음.','apply':False})
assert len(held)==4
x=lambda i:lookup['CRCIN_2.DAT',i]['text']
assert'P．S．'in x(46)and'P.S.'not in x(46)
assert'SELECT'in x(26)and'SELECT'in x(39)and'START'in x(30)
assert all('에스터'not in r['text']and'죠'not in r['text']for r in exports)
assert'해·줄·게'in x(48)and'『라무』 마테리아를 손에 넣었다!'==x(50)
assert x(51)=='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'
assert all('체력'in x(i)for i in [28,29,30])
acq=[r for r in exports if'手にいれた!'in r['japanese']or'手に入れた!'in r['japanese']];assert len(acq)==1
unmapped=sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports)
checks={'count':52,'maps':3,'extracted_slots':56,'held':4,'ask_calls':2,'acquisition':1,'stats':dict(stats),'width_warnings':warns,'controls_indent_punctuation_original_latin_numbers':'passed_with_three_documented_comma_omissions','punctuation_exceptions':sorted(punctuation_exceptions),'source_strings_bytes_refs_all3':'identical','original_event_hashes_all3':'identical;flow85','current_basis':1,'current_by_disc_in_exports':True,'current_variants':variants,'current_differences':diffs,'unmapped_current_direct_glyphs':unmapped,'official_raw_rows_read':67,'modern_same_scene_full_codepoint_exact_verified':0,'P_S_fullwidth_dots_preserved':True,'original_latin_check_uses_raw_JP_not_NFKC_candidate':True,'original_button_names_SELECT_START_preserved':True,'same_capacity_body_51':'aligned14thlocation','numeric_semantic_exceptions':[['CRCIN_2.DAT',8,'1日→하루']],'new_field_unique':52,'field_total_after_publish':5732,'percent_after_publish':round(5732/13118*100,2),'battle_unchanged':598,'no_build_or_runtime':True}
for name,obj in [('events-batch-85-proposals.json',exports),('events-batch-85-held.json',held),('events-batch-85-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD',len(held),'UNMAPPED_CURRENT',unmapped)
for r in warns:print(r)
