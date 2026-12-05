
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
for name in ("train-sector7","fifth-train","tunnels-reactor5","tunnels-sector4","sector4-approach"):
    data.update(json.loads((workspace/f"events-extraction-{name}.json").read_text(encoding="utf-8")))
rows={(name,row["string_id"]):row for name, block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-05.txt").read_text(encoding="utf-8-sig").splitlines():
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
    text=text.replace("{CLOUD}","클라우드").replace("{BARRET}","바레트").replace("{TIFA}","티파")
    lines=re.sub(r"\{[A-Z ]+\}","",text).split("\n")
    return max(sum(widths.get(c,12) for c in line) for line in lines)
def tokens(t):
    return re.findall(r"\{[^{}]*\}|\n|[〇△☐✕♥]",t.replace("{NEW}\n","{NEW}"))
def code(text):
    text=re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),text)
    return chr(96)+text.replace("\n","↵")+chr(96)

titles={
    "TIN_1.DAT":"첫째 칸 · 신라 과장과 이른 경보",
    "TIN_2.DAT":"둘째 칸 · 2번 작전과 승객",
    "TIN_4.DAT":"셋째·넷째 칸 · 소매치기와 문 잠금",
    "TIN_3.DAT":"마지막 칸 · 변장과 하차",
    "TUNNEL_1.DAT":"나선 터널 · 하차 결과별 첫 대화",
    "TUNNEL_3.DAT":"나선 터널 · 반대편의 신라 경비병",
    "TUNNEL_2.DAT":"나선 터널 · 경보 센서와 덕트",
    "4SBWY_1.DAT":"플레이트 내부 · 첫 연결 통로",
    "4SBWY_2.DAT":"플레이트 내부 · 연결 통로",
    "4SBWY_5.DAT":"플레이트 하부 · 웨지",
    "4SBWY_3.DAT":"플레이트 내부 · 제시",
    "4SBWY_4.DAT":"플레이트 하부 · 연결 통로",
    "4SBWY_6.DAT":"플레이트 하부 · 빅스",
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
        indent=lambda lines:[i for i,line in enumerate(lines) if line.startswith("    ")]
        positions=indent(original)
        assert positions==indent(translated) and len(positions)==raw[5]-raw[4]+1,(name,sid,positions)
        if positions!=list(range(raw[4],raw[5]+1)):
            assert (name,sid)==("MDS7ST3.DAT",11),(name,sid,positions)
            checks.append("원본과 현행 ASK가 모두 01–02이며, 원본 마지막 페이지에서 들여쓴 두 선택지는 0부터 세면 2–3번 줄이다. 원본 배치와 바이트를 유지하고 실제 커서 위치 확인.")
        checks.append(f'ASK {ask["bytes"]}.')
        stats["ask"]+=1
    if r["unmapped_korean_glyphs"]:
        checks.append("현행 추출에서 미해석 글리프 있음.")
    if r["patched_windows"] and proposal!="@":
        display=min(w["width"] for w in r["patched_windows"])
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

intro=(workspace/"events-batch-05-intro.md").read_text(encoding="utf-8-sig")
coverage=(workspace/"events-batch-05-outro.md").read_text(encoding="utf-8-sig")
coverage=coverage.format(count=len(plans), keep=stats["keep"], edit=stats["edit"], ask=stats["ask"], exact=stats["exact"], field=468+len(plans), width=len(warns))
battle=(workspace/"events-batch-05-battle.md").read_text(encoding="utf-8")
notice=(workspace/"events-batch-05-notice-refs.md").read_text(encoding="utf-8")
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+battle+"\n\n"+notice+"\n\n"+coverage
(workspace/"events-batch-05-review.md").write_text(result,encoding="utf-8")
print(stats)
print("WIDTH",*warns,sep="\n")
