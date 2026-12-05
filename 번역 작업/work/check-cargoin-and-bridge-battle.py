
from pathlib import Path
from struct import unpack_from
import sys,json
pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline))
from common.disc import Disc,PatchedDisc,image_path
from common import scene_data
from text import review,scene,kernel
from font.psx_pages import read_glyph_source
with image_path(pipeline.parent/"OriginalROM-JP",1).open("rb") as j,image_path(pipeline.parent/"OriginalROM",1).open("rb") as k:
    jp=Disc(j)
    ko=PatchedDisc(k,(pipeline/"Work/Opening-Translation-Test/FF7-Korean-Revision-Disc1.ppf").read_bytes())
    ks,reading=scene.battle_codes(ko.file("INIT","WINDOW.BIN")[1],jp.file("INIT","WINDOW.BIN")[1],read_glyph_source(pipeline/"Work/Font-Dialogue"))
    fo=review.read_field(jp.file("FIELD","CARGOIN.DAT")[1])
    event=fo.raw[28:fo.table]
    _,actors,_,_,ex=unpack_from("<HBBHH",event)
    names=[event[32+i*8:40+i*8].rstrip(b"\0").decode("ascii","replace") for i in range(actors)]
    print("Actors",names)
    scripts=json.loads(Path("work/audited.json").read_text(encoding="utf-8"))
    for at,op,raw,labels in scripts["CARGOIN.DAT"]["script"]:
        b=bytes.fromhex(raw)
        if b[0] in range(1,4) and b[1]==names.index("cloud"):
            print("Cloud request",at,op,b[-1]&31,raw,labels)
        if b[0]==7:
            print("Self request",at,raw,labels)
    raw, pat=(scene_data.archive(d.file("BATTLE","SCENE.BIN")[1])[2][82] for d in (jp,ko))
    for form in (328,329,330):
        print("formation",form,list(unpack_from("<H",raw,0x118+(form%4)*96+16*k)[0] for k in range(6)))
    a,b=map(scene.lines,(raw,pat))
    for key in [("enemy",0,None,None),("ability",0,None,None),("ability",1,None,None)]:
        source=a[key].display_entry()
        target=b[key].display_entry()
        print("text",key,kernel.original_text(source),kernel.show(target,reading),source.raw.hex(" ").upper() if hasattr(source,"raw") else a[key].raw.hex(" ").upper())

