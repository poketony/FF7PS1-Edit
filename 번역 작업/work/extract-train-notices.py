from pathlib import Path
import json,sys,re
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(p))
from common.disc import Disc, PatchedDisc, image_path
from text import review, field_edits
from font.psx_pages import read_glyph_source
from font.field_runtime import glyph_characters
from font.stage import dialogue_slots,packed_dialogue_repertoire
checks={
 "TIN_2.DAT":{2:(1,1)},
 "TIN_4.DAT":{2:(2,2),5:(3,3)},
 "TIN_3.DAT":{2:(4,4)},
}
font=read_glyph_source(p/"Work/Font-Dialogue")
w=Path("work")
with image_path(p.parent/"OriginalROM-JP",1).open("rb") as j,image_path(p.parent/"OriginalROM",1).open("rb") as k:
    jp=Disc(j)
    base=Disc(k)
    ko=PatchedDisc(k,(p/"Work/Opening-Translation-Test/FF7-Korean-Revision-Disc1.ppf").read_bytes())
    jwin=jp.file("INIT","WINDOW.BIN")[1]
    cwin=ko.file("INIT","WINDOW.BIN")[1]
    swin=base.file("INIT","WINDOW.BIN")[1]
    _,known=field_edits.native_codes(swin,jwin,font)
    slots={bytes.fromhex(code):value for code,value in dialogue_slots(swin,packed_dialogue_repertoire(font)).items()}
    shared={raw:review.render([(raw,True)]) for raw in review.identical_glyphs(jwin,swin)}
    font_info=(shared|slots|known|review.D_ROP_READINGS,glyph_characters(font,field_edits.with_japanese_capitals(font,jwin)))
    eq=review.identical_glyphs(jwin,cwin)
    matches=review.load_references(p/"text/Reference")
    entries=[]
    for name, ids in checks.items():
        raw=jp.file("FIELD",name)[1]
        other=ko.file("FIELD",name)[1]
        for r in review.review_lines(name,[1],raw,other,eq,matches,font=font_info):
            n=r["string_id"]
            if n not in ids:
                continue
            assert not r["original_references"],r
            a,b=ids[n]
            proposal=[]
            for line,speech in zip(r["japanese"].splitlines(),(f"경계 레벨 {a}",f"{b}번 칸을 잠급니다"),strict=True):
                original_groups=re.fullmatch(r"( *)(.*?)( *)",line)
                proposal.append(original_groups[1]+speech+original_groups[3])
            entries.append((name,n,r,"↵".join(proposal)))
assert len(entries)==4
def fmt(s):
    if not s:
        return "—"
    return chr(96)+"↵".join(re.sub(r"^ +",lambda m:"␠"*len(m[0]),line) for line in s.replace("↵","\n").split("\n"))+chr(96)
head=[
    "## 잠금 예고 문자열 · 표시 경로 확인",
    "",
    "일본판 문자열 테이블에서 아래 네 줄을 직접 읽었다. 공개 전사에는 비상 검문 안내의 앞부분으로 제시되지만 원본 스크립트에서 일반 메시지와 선택지 호출을 찾지 못했다. 화면에서 실제로 표시되는 경우에 대비해 번역을 붙였다. 176행의 직접 호출 집계에는 포함하지 않았다. [PS1 열차 장면의 공개 전사](https://www.yinza.com/Fandom/Script/JP/03.html)",
    "",
    "| 맵 · ID | 일본어 | 현재 한글 | 번역안 |",
    "|---|---|---|---|",
]
for name,n,r,ko in entries:
    head.append(f'| {name} · {n} | {fmt(r["japanese"])} | {fmt(r["korean"])} | {fmt(ko)} |')
(w/"events-batch-05-notice-refs.md").write_text("\n".join(head)+"\n",encoding="utf-8")

