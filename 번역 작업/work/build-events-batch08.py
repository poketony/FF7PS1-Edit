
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
data=json.loads((workspace/"events-extraction-sector5-current.json").read_text(encoding="utf-8"))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-08.txt").read_text(encoding="utf-8-sig").splitlines():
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
    "MDS5_3.DAT":"6번가 길목 · 밤을 보낸 뒤 에어리스와 재합류",
    "MDS5_1.DAT":"5번가 주민 · 파이프 앞과 월 마켓 안내",
    "MDS5_DK.DAT":"파이프 안 · 문신이 있는 남자",
    "MDS5_I.DAT":"아이템점 · 상인의 대사 변화",
    "MDS5_M.DAT":"마테리아점 · 장사와 냉동고",
    "MDS5_W.DAT":"무기점 · 무기 권유와 아이의 놀이",
    "EALS_1.DAT":"에어리스의 정원 · 획득물과 후속 방문 문구",
    "EALIN_1.DAT":"에어리스의 집 1층 · 첫 방문",
    "EALIN_12.DAT":"에어리스의 집 1층 · 별도 맵의 동일 장면",
    "EALIN_2.DAT":"에어리스의 집 2층 · 잠자리와 마린",
    "NIV_CL.DAT":"잠든 클라우드의 꿈 · 니블헤임의 집",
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



late={
    "EALIN_1.DAT":set(range(34,97)),
    "EALIN_12.DAT":set(range(35,97)),
    "NIV_CL.DAT":set(range(13,47)),
}
remaining=set(rows)-set(plans)
assert remaining and all(sid in late.get(name,set()) for name,sid in remaining),remaining
assert all((name,sid) in remaining for name,ids in late.items() for sid in ids if (name,sid) in rows)
r=rows["NIV_CL.DAT",6]
assert r["japanese"]=="「本当に立派になってぇ」"
assert plans["NIV_CL.DAT",6][0]=="「정말로 늠름해졌어」"
assert ["Remake","080-SLU5B_TxtRes.csv","$ev_slu5b_1430_0010_clm_0","クラウドの母","정말로 늠름해졌어"] in r["exact_body_candidates"]["本当に立派になってぇ"] or any(x[0]=="Remake" and x[2]=="$ev_slu5b_1430_0010_clm_0" and x[4]=="정말로 늠름해졌어" for x in r["exact_body_candidates"]["本当に立派になってぇ"])
assert any(x[0]=="Rebirth" and x[2]=="$C1910_MAIN_1810_0800_00_clm" and x[4]=="정말로 늠름해졌어" for x in r["exact_body_candidates"]["本当に立派になってぇ"])
intro=(workspace/"events-batch-08-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-08-outro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=890+len(plans),width=len(warns),deferred=len(remaining))
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+coverage+"\n"
(workspace/"events-batch-08-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats,"remaining",Counter(name for name,sid in remaining))
print("WIDTH",*warns,sep="\n")
