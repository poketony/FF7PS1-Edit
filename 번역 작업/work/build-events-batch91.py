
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
data=json.loads((workspace/"events-extraction-gold-night-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in {'BIGWHEEL.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-91.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'BIGWHEEL.DAT':'승강장과 귀환 대화'}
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
assert set(plans)==expected and len(plans)==35 and stats['ask']==4,(len(plans),dict(stats),set(plans)^expected)
lookup={(r['field'],r['string_id']):r for r in exports};all_discs=[json.loads((workspace/f'events-extraction-gold-night-disc{d}.json').read_text(encoding='utf-8'))for d in[1,2,3]]
held=[];variants=[]
for a,b,c in zip(*(d['BIGWHEEL.DAT']for d in all_discs),strict=True):
 for k in ['japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
 assert b['korean']==c['korean'];key='BIGWHEEL.DAT',a['string_id'];current={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
 if key in lookup:
  r=lookup[key];r['current_by_disc']=current;r['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
 else:held.append({'field':'BIGWHEEL.DAT','discs':[1,2,3],'string_id':a['string_id'],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'current':a['korean'],'current_by_disc':current,'text':'','apply':False,'status':'held_no_direct_mes_ask_reference','reason':'원문·현재를 읽었으나 직접 MES/ASK 참조가 없어 적용 보류. 특히24의 연출 설명을 실제 캐릭터 대사로 추가하지 않음.'})
 if a['korean']!=b['korean']:variants.append({'string_id':a['string_id'],'current_by_disc':current})
assert [r['string_id']for r in held]==[14,21,24]and len(variants)==1 and variants[0]['string_id']==29
numeric_exceptions={22,25,26,27,28,29,30}
for r in exports:
 if r['string_id']not in numeric_exceptions:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text']),(r['string_id'],r['text'])
assert'2인 전용'in lookup['BIGWHEEL.DAT',22]['text']and'한 분'in lookup['BIGWHEEL.DAT',22]['text']
lookup['BIGWHEEL.DAT',35]['status']='draft_original_name_official_Korean_unconfirmed_modern_name_different'
old=json.loads((workspace/'events-batch-88-proposals.json').read_text(encoding='utf-8'));old={(r['field'],r['string_id']):r for r in old}
echo=[]
for i,j in[(34,13),(36,15)]:
 a,b=lookup['BIGWHEEL.DAT',i],old['GHOTIN_1.DAT',j]
 assert all(a[k]==b[k]for k in['japanese','japanese_hex','text']);echo.append({'here':['BIGWHEEL.DAT',i],'prior':['GHOTIN_1.DAT',j],'JP_hex_KO_same':True})
for i,j in[(31,10),(32,11),(33,12)]:
 a,b=lookup['BIGWHEEL.DAT',i],old['GHOTIN_1.DAT',j]
 assert a['japanese']!=b['japanese']and a['text'].split('\n')[-1]==b['text'].split('\n')[-1]
 echo.append({'here':['BIGWHEEL.DAT',i],'prior':['GHOTIN_1.DAT',j],'full_JP_different':True,'last_KO_line_same':True,'original_JP':a['japanese'],'prior_JP':b['japanese']})
assert lookup['BIGWHEEL.DAT',5]['text'].removeprefix('{TIFA}')==lookup['BIGWHEEL.DAT',10]['text'].removeprefix('{AERITH}')
assert lookup['BIGWHEEL.DAT',17]['text'].count('「')==2 and lookup['BIGWHEEL.DAT',17]['text'].count('」')==1
assert lookup['BIGWHEEL.DAT',17]['text'].split('{NEW}')[0].count('\n')==3
assert'3GP'in lookup['BIGWHEEL.DAT',17]['text']and'고장 난 상태'in lookup['BIGWHEEL.DAT',37]['text']
flow=json.loads((workspace/'gondola-platform-original-flow-91.json').read_text(encoding='utf-8'));assert len({r['event_sha256']for r in flow.values()})==1
checks={'count':35,'read_slots':38,'held':3,'held_ids':[14,21,24],'ask_calls':4,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'source_JP_hex_refs_event_all3_identical':True,'current_D2_D3_same':True,'current_variant':variants,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'official_raw_rows_read':53,'numeric_semantic_exception_ids':sorted(numeric_exceptions),'punctuation_exceptions':[],'two_full_JP_hex_KO_pairs_with88':echo[:2],'three_different_JP_common_chase_lines_with88':echo[2:],'Tifa_Aerith_time_return_KO_same_JP_different_verb':True,'first_quote_page17_unclosed_and_second_opening_preserved':True,'regular3GP_vs_scripted_date_staff3_distinguished':True,'original_Round_vs_modern_Skywheel_name_distinguished':True,'provisional_name_rows':1,'actual_gondola_field':'BWHLIN;67slots61refs extracted separately not yet read/translated','new_field_rows':35,'field_total_after_publish':6162,'percent_after_publish':round(6162/13118*100,2),'battle_unchanged':598,'proposed_glyph_encoding_checked':False,'no_build_or_runtime':True}
for name,obj in [('events-batch-91-proposals.json',exports),('events-batch-91-held.json',held),('events-batch-91-checks.json',checks),('gondola-platform-echo-91.json',echo)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD',len(held),'CURRENT_VARIANT29')
for x in warns:print(x)
