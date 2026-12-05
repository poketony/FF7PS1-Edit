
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
data=json.loads((workspace/"events-extraction-costa-port-disc1.json").read_text(encoding="utf-8"))

rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-67.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'DEL1.DAT':'일행의 도착과 항구 사람들의 재방문 대화','DEL12.DAT':'루퍼스의 하선과 하이데커의 문책'}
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
    if (name,sid)==('DEL1.DAT',0):
        assert punctuation(jp)==['·','·'] and punctuation(ko)==[]
        checks.append('원작 지명 중점2개를 공식 띄어쓰기로 표기.')
    elif (name,sid)==('DEL1.DAT',12):
        assert punctuation(jp)==['「','.',',','」','「',',','」'] and punctuation(ko)==['「','.',',','」','「','」']
        checks.append('あまり、遠くへは行くな의 쉼표1개를 한국어 명령문에서 생략.')
    else:
        assert punctuation(jp)==punctuation(ko),(name,sid,punctuation(jp),punctuation(ko))
    if (name,sid)==('DEL1.DAT',53):assert jp.count('ー!!')==ko.count('ー!!')==2
    assert jp.count("〜")==ko.count("〜"),(name,sid,"wave")
    assert [len(s)-len(s.lstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.lstrip(" ")) for s in ko.split("\n")],(name,sid,"indent")
    assert [len(s)-len(s.rstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.rstrip(" ")) for s in ko.split("\n")],(name,sid,"trailing spaces")

    assert r["original_latin"]==literal(ko),(name,sid,r["original_latin"],literal(ko))
    for ask in r["ask"]:
        raw=bytes.fromhex(ask["bytes"])
        assert raw[0]==0x48 and raw[3]==sid, (name,sid,raw)
        original,translated=(text.rsplit("{NEW}",1)[-1].removeprefix("\n").split("\n") for text in (jp,ko))
        start,end=raw[4:6]
        lines=end-start+1
        original_indent=[len(s)-len(s.lstrip(" ")) for s in original[-lines:]]
        translated_indent=[len(s)-len(s.lstrip(" ")) for s in translated[-lines:]]
        assert original_indent==translated_indent and all(n>=3 for n in original_indent),(name,sid,original_indent)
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











expected={(name,r['string_id'])for name,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==67 and stats['ask']==4
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
for r in exports:
    if (r['field'],r['string_id'])==('DEL12.DAT',37):
        assert re.findall(r'\d+',r['japanese'])==['1'] and '한 번만'in r['text']
        r['checks'].append('1度→한 번: 수량 하나의 의미를 한국어로 보존.')
    else:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
lookup={(r['field'],r['string_id']):r for r in exports}
assert '귀여웠' in lookup['DEL1.DAT',2]['text'] and '귀여웠' in lookup['DEL1.DAT',3]['text']
assert '{CLOUD} 씨'in lookup['DEL1.DAT',7]['text'] and '형씨'not in lookup['DEL1.DAT',7]['text']
assert '빨간 코'in lookup['DEL1.DAT',10]['text']
assert lookup['DEL12.DAT',28]['text'].count('{CLOUD}')==1
assert '자리는'in lookup['DEL12.DAT',37]['text'] and '우체통'not in lookup['DEL12.DAT',37]['text']
assert '으하하하하!!'in lookup['DEL12.DAT',24]['text']
assert '자네는 유능하군'in lookup['DEL12.DAT',35]['text']
diffs={}
for n,rs in data.items():
    d2=json.loads((workspace/'events-extraction-costa-port-disc2.json').read_text(encoding='utf-8'))[n];d3=json.loads((workspace/'events-extraction-costa-port-disc3.json').read_text(encoding='utf-8'))[n]
    for a,b,c in zip(rs,d2,d3,strict=True):
        for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
        assert b['korean']==c['korean'] and b['patched_hex']==c['patched_hex']
    diffs[n]=[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']]
assert diffs['DEL1.DAT']==[54] and len(diffs['DEL12.DAT'])==14
held=[]
for n,rs in data.items():
    for r in rs:
        if not r['original_references']:
            held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'status':'held_no_direct_reference','text':'','apply':False,'reason':'MES/ASK/지도명 직접 참조 없음. 활성 DEL1/DEL12와 비슷해도 원문·화자·제어 차이를 지우고 적용하지 않음.'})
assert len(held)==58
heldtable=['## 직접 참조 없는 보류58개','','이 표는 번역 완료·적용 대상으로 세지 않는다. 원문과 현재의 빈칸·끊긴 따옴표도 그대로 남긴다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:heldtable.append('| '+r['field']+'/'+str(r['string_id'])+' | '+code(r['japanese'])+' | '+(code(r['current'])if r['current']else '—')+' | 직접 참조 없음·미적용 |')
intro=(workspace/'events-batch-67-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

항구2개 지도125슬롯의 원문·현재를 모두 읽고 직접 참조 **67개**를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK4회다. 같은 하이데커 응답의 재호출과 단수 호명, 빨간 코/혀의 사본 차이, 원작 늘임·제어·공백을 대조했다. 글꼴 추정에 따른 경계 확인 후보는 {len(warns)}곳이다. 확인 전 문장을 줄여 확정하지 않는다.

필드 고유 ID는 **4,594/13,118개,35.02%**, 누적 필드 행 집계는4,605개다. 전투483개·튜토리얼360개·획득 알림132개는 변동 없다. 나머지 코스타7개 지도268슬롯·258직접 참조는 위치를 조사했지만 아직 전문 독해·번역 전이다. 다음에는 시가지와 해변의 일행, 여관, 별장, 가게를 읽고 시점별 분기를 구별한다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(heldtable)+'\n\n'+outro
(workspace/'events-batch-67-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-67-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-67-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':67,'maps':2,'read_slots':125,'held':58,'ask':stats['ask'],'acquisition':0,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed with documented DEL1/0 and DEL1/12 punctuation differences','source_strings_bytes_refs_three_discs':'identical','current_D2_D3':'identical','current_D1_vs_D2_ids':diffs,'current_basis_disc':1,'unmapped_current_glyphs':0,'raw_whole_string_official_match_claim':False,'source_active_red_nose':'DEL1/10 アカハナ','source_unreferenced_variant_tongue':'DEL12/10 した','original_same_reply_recalled':'DEL12/27 called twice;29 unreferenced','battle_rows_new':0}
(workspace/'events-batch-67-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held))
for row in warns:print(row)
