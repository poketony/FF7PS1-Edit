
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
data=json.loads((workspace/"events-extraction-nibel-manor.json").read_text(encoding="utf-8"))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-34.txt").read_text(encoding="utf-8-sig").splitlines():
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
    text=text.replace("{CLOUD}","클라우드").replace("{BARRET}","바레트").replace("{TIFA}","티파").replace("{AERITH}","에어리스").replace("{RED XIII}","레드 XIII").replace("{CID}","시드")
    lines=re.sub(r"\{[^{}]*\}","",text).split("\n")
    return max(sum(widths.get(c,12) for c in line) for line in lines)
def tokens(t):
    return re.findall(r"\{[^{}]*\}|\n|[〇△☐✕♥]",t.replace("{NEW}\n","{NEW}"))
def code(text):
    text=re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),text)
    return chr(96)+text.replace("\n","↵")+chr(96)






titles = {'NIV_W.DAT': '회상 속 만물상', 'SININ1_1.DAT': '저택 1층 지명', 'SININ1_2.DAT': '저택 1층 다른 방', 'SININ2_1.DAT': '저택 2층 지명', 'SININ2_2.DAT': '사라진 세피로스를 찾는 경비병', 'SININ3.DAT': '비밀 계단', 'SININB1.DAT': '저택 지하 지명', 'SININB31.DAT': '기록의 분류와 날짜', 'SININB41.DAT': '기록과 자기 출생', 'SININB51.DAT': '세트라와 인류를 가르는 연설'}
stats=Counter()
warns=[]
out=[]
inline=lambda t:re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),t).replace("\n","↵")
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r"\{[^{}]*\}","",t))
for (name,sid), (proposal,note,*checks) in plans.items():
    r=rows[name,sid]
    jp=r["japanese"]
    prev=r["korean"]
    ko=prev if proposal=="@" else proposal.replace("↵","\n")
    if "手にいれた!" in jp:
        assert "손에 넣었다!" in ko,(name,sid,ko)
    assert tokens(jp)==tokens(ko),(name,sid,tokens(jp),tokens(ko))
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






expected_ids={'NIV_W.DAT': [0, 1, 2, 3, 4], 'SININ1_1.DAT': [7], 'SININ1_2.DAT': [6], 'SININ2_1.DAT': [5], 'SININ2_2.DAT': [4, 18, 19], 'SININ3.DAT': [2], 'SININB1.DAT': [5], 'SININB31.DAT': [6, 92, 93, 94, 95, 102], 'SININB41.DAT': [6, 96, 97, 98, 100, 101, 121, 122, 123, 124], 'SININB51.DAT': [6, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120]}
expected={(n,i) for n,ids in expected_ids.items() for i in ids}
assert set(plans)==expected,(expected-set(plans),set(plans)-expected)
assert len(expected)==48 and stats["ask"]==0,stats
assert sum(len(v) for v in data.values())==284
assert "지고의 행복" in plans["SININB51.DAT",106][0]
assert plans["SININB41.DAT",98][0]=="세피로스↵「혼자 있게 해다오」"
assert list(plans)[-4:]==[("SININB41.DAT",i) for i in range(121,125)]
intro = (workspace / "events-batch-34-intro.md").read_text(encoding="utf-8-sig").rstrip()
outro = (workspace / "events-batch-34-outro.md").read_text(encoding="utf-8-sig").rstrip()
outro = outro.format(count=len(plans), keep=stats["keep"], edit=stats["edit"], ask=stats["ask"], field=3254+len(plans), width=len(warns))
result = intro + "\n\n" + "\n\n".join("\n".join(lines) for _, lines in out) + "\n\n" + outro + "\n"
(workspace / "events-batch-34-review.md").write_text(result, encoding="utf-8")
print(len(plans), stats)
print("WIDTH", *warns, sep="\n")
