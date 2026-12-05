
from pathlib import Path
from struct import unpack_from
import csv,json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline))
from common.disc import Disc,image_path
from font.psx_pages import read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text

opening=pipeline/"Work/Opening-Review/field/field-lines.jsonl"
src={(x['field'],x['string_id']):x for x in map(json.loads,opening.open(encoding="utf-8")) if 1 in x["discs"]}
cases={
    "NMKIN_1.DAT":{62:["제시\n「잠금 해제」"],63:["빅스\n「잠금 해제」"]},
    "ELEVTR1.DAT":{46:["제시\n「자, 거기 있는\n 버튼을 눌러 줘!」","제시\n「자, 거기\n 버튼 눌러 줘!」"]},
    "NMKIN_5.DAT":{89:["{CLOUD}\n「자, 탈출이다」","{CLOUD}\n「탈출이다」"]},
    "MD8_1.DAT":{
        0:["{BARRET}\n「자, 철수한다」"],1:["{BARRET}\n「집결지는 8번가역!\n 각자 움직여서 열차에 타!」","{BARRET}\n「8번가역에서 모인다!\n 각자 열차에 올라타!」"],
        2:["{CLOUD}\n「이, 이봐!」"],3:["{BARRET}\n「돈 얘긴 무사히\n 아지트에 돌아가서 해」"],4:["8번가"]
    },
}
names={bytes([0xEA]):"클라우드",bytes([0xEB]):"바레트"}
windows={}
counts=0
for disc in (1,2,3):
    with image_path(pipeline.parent/"OriginalROM-JP",disc).open("rb") as s:
        d=Disc(s)
        if disc==1:
            jpwindow=d.file("INIT","WINDOW.BIN")[1]
        for name, ids in cases.items():
            field=review.read_field(d.file("FIELD",name)[1])
            for sid in ids:
                row=src[name,sid]
                refs=field.references[sid]
                assert refs==row["original_references"],(disc,name,sid)
                raw=review.join_bytes(field.strings[sid])
                assert raw==row["japanese_hex"],(disc,name,sid)
                if disc==1:
                    windows[name,sid]=[review.adjacent_window(field,r) for r in refs]
                    print(name,sid, refs,windows[name,sid],row["japanese_hex"])
                    if name=="MD8_1.DAT":
                        diag=field.raw
                        at=field.pointers[4]-field.pointers[0]+28
                        print("    script layout + gateway",unpack_from("<H",diag,at+56+18)[0])
                counts+=1
with image_path(pipeline.parent/"OriginalROM",1).open("rb") as s:
    ko=Disc(s)
    ko_widths,_=native_fonts(ko.file("INIT","WINDOW.BIN")[1])
    font=read_glyph_source(pipeline/"Work/Font-Dialogue")
    native,_=field_edits.native_codes(ko.file("INIT","WINDOW.BIN")[1],jpwindow,font)
    planned=dict(zip(font[0],font[2],strict=True))
    for rune in "『』「」!?、, .":
        try:
            native.setdefault(rune,ff7text.encode(rune,True,True)[:-1])
        except ValueError:
            pass
    offsets={}
    base=0
    for key, *_, count in NATIVE_BANKS:
        offsets[b"" if key=="base" else bytes.fromhex(key)]=base
        base+=count
    def advance(raw):
        return ff7text.charWidth(offsets[raw[:-1]]+raw[-1],False,ko_widths)
    def compute(ko_text):
        origin=set()
        def glyph(c):
            raw=native.get(c)
            if raw is not None:
                origin.add("native")
                return advance(raw)
            if c not in planned:
                origin.add("unknown")
                return 12
            origin.add("extended")
            return planned[c]
        for key,value in names.items():
            ko_text=ko_text.replace(review.render([(key,False)]),value)
        return [sum(glyph(c) for c in row) for row in ko_text.splitlines()],origin
    for n,ids in cases.items():
        for sid,candidates in ids.items():
            current=src[n,sid]["korean"]
            print("WIDTH",n,sid,windows[n,sid],"CURRENT",compute(current),repr(current))
            if n=="MD8_1.DAT":
                f=review.read_field(ko.file("FIELD",n)[1])
                print("base WSIZE",[review.adjacent_window(f,r) for r in f.references[sid]])
            for proposal in candidates:
                print("  PROPOSAL",compute(proposal),repr(proposal))
print("ROM matches",counts)

for edition in ("Remake","Rebirth"):
    path=pipeline/f"text/Reference/{edition}.csv"
    with path.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    for sid in cases["MD8_1.DAT"]:
        row=src["MD8_1.DAT",sid]
        jp=row["japanese"]
        body="".join(re.findall("「([^」]*)」",jp)) or jp
        body=body.replace("\n ","<br>")
        matches=[(x["file"],x["id"],x["jp_actor"],x["kr_text"]) for x in rows if x["jp_text"] in [jp,body]]
        print("EXACT",edition,sid,matches)

