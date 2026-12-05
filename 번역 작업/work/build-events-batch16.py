
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text


workspace=Path("work")
data=json.loads((workspace/"events-extraction-sector6.json").read_text(encoding="utf-8"))
data.update(json.loads((workspace/"events-extraction-pillar-collapse.json").read_text(encoding="utf-8")))
data.update(json.loads((workspace/"events-extraction-elmyra-extra.json").read_text(encoding="utf-8")))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-16.txt").read_text(encoding="utf-8-sig").splitlines():
    if line.startswith("["):
        section=line[1:-1]+".DAT"
    elif line.strip():
        sid,*columns=line.split("|")
        key=(section,int(sid))
        assert key not in plans, key
        plans[key]=columns
font=read_glyph_source(pipeline/"Work/Font-Dialogue")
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
    text=text.replace("{CLOUD}","클라우드").replace("{BARRET}","바레트").replace("{TIFA}","티파").replace("{AERITH}","에어리스")
    lines=re.sub(r"\{[^{}]*\}","",text).split("\n")
    return max(sum(widths.get(c,12) for c in line) for line in lines)
def tokens(t):
    return re.findall(r"\{[^{}]*\}|\n|[〇△☐✕♥]",t.replace("{NEW}\n","{NEW}"))
def code(text):
    text=re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),text)
    return chr(96)+text.replace("\n","↵")+chr(96)






titles = {
    "EALIN_1.DAT": "에어리스의 집 1층 · 장면이 나뉘는 호출",
    "EALIN_12.DAT": "에어리스의 집 1층 · 회상을 잇는 호출",
    "MDS7ST3.DAT": "역 회상 · 남편을 기다리며",
    "MDS7ST32.DAT": "역 회상 · 어린 에어리스와 친어머니",
    "EALIN_2.DAT": "에어리스의 집 2층 · 마린과 바레트",
}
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






expected = {key for key in rows if (
    (key[0]=="EALIN_1.DAT" and 34<=key[1]<=96)
    or (key[0]=="EALIN_12.DAT" and 35<=key[1]<=96)
    or (key[0]=="EALIN_2.DAT" and key[1] in {*range(8,16),21})
    or (key[0]=="MDS7ST3.DAT" and key[1] in {20,21})
    or key[0]=="MDS7ST32.DAT"
)}
assert set(plans)==expected
assert len(expected)==119 and stats["ask"]==1
for key in expected:
    if key[0] in {"MDS7ST3.DAT","MDS7ST32.DAT"}:
        indent = lambda text: [len(line)-len(line.lstrip(" ")) for line in text.splitlines()]
        jp = rows[key]["japanese"]
        ko = plans[key][0].replace("↵",chr(10))
        assert indent(jp) == indent(ko), (key, indent(jp), indent(ko))


import csv
with (pipeline/"원본자료/리메이크-리버스/Remake.csv").open(encoding="utf-8-sig",newline="") as handle:
    official={r["id"]:r for r in csv.DictReader(handle)}

for sid, ident, index, actor in (
    (46,"$ev_slu5b_4110_0010_elm_0",4,"エルミナ"),
    (49,"$ev_slu5b_4110_0050_elm_0",2,"エルミナ"),
):
    key=("EALIN_12.DAT",sid)
    ko=plans[key][0].replace("↵",chr(10))
    jp=rows[key]["japanese"]
    i=index if sid==49 else index-1
    original=jp.split("{NEW}")[0].splitlines()[i].removeprefix(" ").removesuffix("」")
    translated=ko.split("{NEW}")[0].splitlines()[i].removeprefix(" ").removesuffix("」")
    assert official[ident]["jp_text"]==original and official[ident]["jp_actor"]==actor
    assert official[ident]["kr_text"]==translated
    print("exact line",key,ident,translated)

for sid, ident, layout, actor in (
    (53,"$ev_slu5b_4120_0030_art_0","","エアリス"),
    (62,"$ev_slu5b_4120_0120_tsu_0","<br>","ツォン"),
):
    key=("EALIN_12.DAT",sid)
    jp=rows[key]["japanese"]
    source=bytes.fromhex(rows[key]["japanese_hex"])
    assert "E7" in rows[key]["control_bytes"]
    # Allow only the decoded line-break code and its one-character column indent.
    assert bytes.fromhex("E7 3F") in source
    ko=plans[key][0].replace("↵",chr(10))
    def first_body(text, wrap):
        name,phrase=text.split("{NEW}")[0].split(chr(10),1)
        return phrase.removeprefix("「").removesuffix("」").replace(chr(10)+" ",wrap)
    assert first_body(jp,layout)==official[ident]["jp_text"] and official[ident]["jp_actor"]==actor
    korean_wrap = " " if sid == 53 else layout
    assert first_body(ko,korean_wrap)==official[ident]["kr_text"]
    print("exact page",key,ident,first_body(ko,korean_wrap))
intro=(workspace/"events-batch-16-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-16-outro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=1950+len(plans),width=len(warns))
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+coverage+"\n"
(workspace/"events-batch-16-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats)
print("WIDTH",*warns,sep="\n")

