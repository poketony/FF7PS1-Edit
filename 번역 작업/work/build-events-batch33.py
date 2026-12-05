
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
data=json.loads((workspace/"events-extraction-nibel-route.json").read_text(encoding="utf-8"))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-33.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles = {'MTNVL2.DAT': '산으로 향하는 회상 자막', 'MTNVL3.DAT': '산길과 교량', 'MTNVL4.DAT': '추락 뒤의 판단', 'NVDUN2.DAT': '마황으로 물든 동굴', 'NVDUN3.DAT': '마황 샘', 'NVDUN31.DAT': '마테리아와 고대종의 지식', 'NVDUN1.DAT': '산길 공용 지명', 'NVDUN4.DAT': '동굴 공용 지명', 'MTNVL5.DAT': '우회 산길', 'MTNVL6.DAT': '마황로 지명', 'MTNVL6B.DAT': '마황로 입구와 경비', 'NVMKIN1.DAT': '마황로 내부 지명', 'NVMKIN21.DAT': '실험체와 존재에 대한 의심'}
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






expected_ids={'MTNVL2.DAT': [7, 150, 151], 'MTNVL3.DAT': [2, 26, 27, 28, 29], 'MTNVL4.DAT': [2, 30, 31, 32], 'NVDUN2.DAT': [4, 140, 141, 142], 'NVDUN3.DAT': [4, 143, 144, 145, 146], 'NVDUN31.DAT': [4, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158], 'NVDUN1.DAT': [2], 'NVDUN4.DAT': [4], 'MTNVL5.DAT': [7], 'MTNVL6.DAT': [3], 'MTNVL6B.DAT': [3, 28, 29, 30, 31, 32, 33, 34, 35], 'NVMKIN1.DAT': [9], 'NVMKIN21.DAT': [1, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61]}
expected={(n,i) for n,ids in expected_ids.items() for i in ids}
assert set(plans)==expected,(expected-set(plans),set(plans)-expected)
assert len(expected)==73 and stats["ask"]==0,stats
assert sum(len(v) for v in data.values())==144
assert "JENOVA" in plans["NVMKIN21.DAT",38][0]
assert "………" in plans["NVMKIN21.DAT",43][0]
assert plans["MTNVL6B.DAT",33][0]=="세피로스↵「아가씨를 지켜 줘」"
assert plans["MTNVL6B.DAT",35][0]=="{TIFA}↵「잘 지켜 줘!」"
intro = (workspace / "events-batch-33-intro.md").read_text(encoding="utf-8-sig").rstrip()
outro = (workspace / "events-batch-33-outro.md").read_text(encoding="utf-8-sig").rstrip()
outro = outro.format(count=len(plans), keep=stats["keep"], edit=stats["edit"], ask=stats["ask"], field=3181+len(plans), width=len(warns))
result = intro + "\n\n" + "\n\n".join("\n".join(lines) for _, lines in out) + "\n\n" + (workspace/"events-batch-33-battle.md").read_text(encoding="utf-8").rstrip() + "\n\n" + outro + "\n"
(workspace / "events-batch-33-review.md").write_text(result, encoding="utf-8")
print(len(plans), stats)
print("WIDTH", *warns, sep="\n")
