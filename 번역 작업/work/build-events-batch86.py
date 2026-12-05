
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

data={n:rs for n,rs in data.items()if n=='CRCIN_1.DAT'}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-86.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'CRCIN_1.DAT':'초코보 시설·투표와 재방문'}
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
    punctuation_exceptions=set()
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
assert set(plans)==expected and len(plans)==94 and stats['ask']==17,(len(plans),dict(stats),set(plans)^expected)
assert all(r['string_id']==35 or re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={r['string_id']:r for r in exports};assert'한 번 더'in lookup[35]['text']
all_discs=[json.loads((workspace/f'events-extraction-chocobo-prison-disc{d}.json').read_text(encoding='utf-8'))['CRCIN_1.DAT']for d in [1,2,3]]
for a,b,c in zip(*all_discs,strict=True):
 for k in ['string_id','japanese','japanese_hex','original_references','korean','patched_windows']:assert a[k]==b[k]==c[k],(a['string_id'],k)
 if a['string_id']in lookup:
  lookup[a['string_id']]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
  lookup[a['string_id']]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
held=[]
for r in data['CRCIN_1.DAT']:
 if not r['original_references']:
  held.append({'field':'CRCIN_1.DAT','discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'text':'','apply':False,'status':'held_no_direct_mes_ask_reference','reason':'원본3판 직접 참조가 없어 번역 적용 보류. 현재 공란과 원문의 정상 의미를 구별하고 경험치 업85도 보상이라고 추측해 추가하지 않음.'})
assert[r['string_id']for r in held]==[15,24,37,69,85]
assert all('관심 없는데'in lookup[i]['text']for i in [6,8,14,18])
assert'관심 없어'in lookup[25]['text']and'축 고정'in lookup[8]['text']and'축 고정'in lookup[9]['text']
assert lookup[35]['text'].count('{NEW}')==5 and lookup[98]['text'].count('{NEW}')==11
assert'SELECT'in lookup[98]['text']and'START'in lookup[98]['text']
acq=[r for r in exports if'手にいれた!'in r['japanese']or'手に入れた!'in r['japanese']];assert len(acq)==25
provisional={23,43,44,45,46,48,49,51,52,57,58,59,60,61,62,63,66}
for r in exports:
 if r['string_id']in provisional:r['status']='draft_needs_official_term_confirmation'
# Repeated instructions preserve meaning when kana/kanji or final particles differ.
p85=json.loads((workspace/'events-batch-85-proposals.json').read_text(encoding='utf-8'));prior={r['string_id']:r for r in p85 if r['field']=='CRCIN_2.DAT'}
pages=lambda s:s.split('{NEW}\n')
strip=lambda s:s.split('\n',1)[1]if s.startswith('에스트\n')else s
pairs=json.loads((workspace/'chocobo-riding-instructions-echo-86.json').read_text(encoding='utf-8'))
for x in pairs:
 a=pages(lookup[98]['text'])[x['facility98page']-1];b=strip(pages(prior[x['waitroom_id']]['text'])[x['waitroom_page']-1]);assert a==b,(x,a,b)
old=json.loads((workspace/'events-batch-81-proposals.json').read_text(encoding='utf-8'))
old=next(r for r in old if r['field']=='COLOSS.DAT'and r['string_id']==23)
assert old['japanese']==lookup[43]['japanese']and old['japanese_hex']==lookup[43]['japanese_hex']and old['text']==lookup[43]['text']
checks={'count':94,'maps':1,'read_slots':99,'held_ids':[15,24,37,69,85],'ask_calls':17,'ask_string_ids':16,'acquisition':25,'stats':dict(stats),'width_warnings':warns,'source_current_JP_hex_refs_windows_all3_identical':True,'current_basis_disc':1,'current_variants':0,'unmapped_current_direct_glyphs':sum(bool(rows['CRCIN_1.DAT',r['string_id']]['unmapped_korean_glyphs'])for r in exports),'controls_indent_punctuation_original_latin':'passed','numeric_semantic_exception':[35,'1度→한 번'],'recurring_instruction_pages':{'rawJP_same':8,'orthography_or_final_particle_differ':2,'all10KO_same':True,'facility_total_pages':12,'extra_current_loan_chocobo_pages_removed':2},'same_hermes_acquisition_source_bytes_KO_with81':True,'official_raw_rows_read':13,'provisional_name_rows':17,'new_field_rows':94,'field_total_after_publish':5826,'percent_after_publish':round(5826/13118*100,2),'battle_unchanged':598,'no_build_or_runtime':True}
for name,obj in [('events-batch-86-proposals.json',exports),('events-batch-86-held.json',held),('events-batch-86-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD5','ACQ25')
for x in warns:print(x)
