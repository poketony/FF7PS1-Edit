
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline))
from common.disc import Disc,image_path
from font.psx_pages import read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text


workspace=Path("work")
data={}
for name in ("church","sector5"):
    data.update(json.loads((workspace/f"events-extraction-{name}.json").read_text(encoding="utf-8")))
scope={"CHRIN_1A.DAT","CHRIN_1B.DAT","CHRIN_2.DAT","CHRIN_3A.DAT","CHRIN_3B.DAT","CHURCH.DAT","MDS5_4.DAT","MDS5_2.DAT"}
rows={(name,row["string_id"]):row for name, block in data.items() if name in scope for row in block}
plans={}
for line in (workspace/"events-batch-07.txt").read_text(encoding="utf-8-sig").splitlines():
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


titles={
    "CHRIN_1B.DAT":"꽃밭에서 깨어남 · 마테리아 · 에어리스의 의뢰",
    "CHRIN_1A.DAT":"레노와의 첫 대치 · 교회에 돌아왔을 때의 아이들",
    "CHRIN_2.DAT":"교회 안쪽에서의 추격 · 배럴과 전투 분기",
    "CHRIN_3A.DAT":"교회 지붕 밑 통로",
    "CHRIN_3B.DAT":"교회 지붕 아래의 탈출구",
    "CHURCH.DAT":"교회 지붕 위 · 턱스에 관한 대화",
    "MDS5_4.DAT":"지붕을 건너며 · 눈과 솔저",
    "MDS5_2.DAT":"슬럼 첫 진입 · 주민의 소문과 재방문",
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
        original_indent=[len(s)-len(s.lstrip(" ")) for s in original[start:end+1]]
        translated_indent=[len(s)-len(s.lstrip(" ")) for s in translated[start:end+1]]
        assert original_indent==translated_indent and all(n>=3 for n in original_indent),(name,sid,original_indent)
        checks.append(f'ASK {ask["bytes"]}.')
        stats["ask"]+=1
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
    assert ko
    out[-1][1].append("| "+" | ".join([f"**{sid}** · {location}",code(jp),code(prev),code(ko),note,control])+" |")
    stats["keep" if ko==prev else "edit"]+=1


assert set(rows)==set(plans)
assert len(plans)==173 and stats["ask"]==11
r=rows["CHRIN_1B.DAT",40]
assert r["japanese"]=="「わたしも持ってるんだ」" and r["korean"]=="「나도 갖고 있어」"
assert r["exact_body_candidates"]["わたしも持ってるんだ"]==[["Remake","080-SLU5B_TxtRes.csv","$ev_slu5b_0020_0160_art_0","エアリス","나도 갖고 있어"]]
intro=(workspace/"events-batch-07-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-07-outro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=717+len(plans),width=len(warns))
battle=(workspace/"events-batch-07-battle.md").read_text(encoding="utf-8").rstrip()
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+battle+"\n\n"+coverage+"\n"
(workspace/"events-batch-07-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats)
print("WIDTH",*warns,sep="\n")
