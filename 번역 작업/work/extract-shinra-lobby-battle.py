from pathlib import Path
from struct import unpack_from
import json,sys

p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(p/"tools"))
from build.current import RELEASE
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source, read_glyph_source
from text import scene,review
from text.ff7tools import field

def encounter_tables(lay):
    start=28+lay.pointers[5]-lay.pointers[0]
    end=28+lay.pointers[6]-lay.pointers[0]
    section=lay.raw[start:end]
    assert len(section)==48
    return [
        sorted({entry & 0x3FF for entry in unpack_from("<11H",section,base+2) if entry >> 10})
        for base in (0,24) if section[base]
    ]

tables={}
with image_path(p.parent/"OriginalROM-JP",1).open("rb") as handle:
    d=Disc(handle)
    for name in ("WCRIMB_1.DAT", "WCRIMB_2.DAT", "SINBIL_1.DAT", "SINBIL_2.DAT", "BLIN1.DAT", "BLIN2.DAT", "BLIN2_I.DAT", "BLIN3_1.DAT"):
        lay=review.read_field(d.file("FIELD",name)[1])
        tables[name]=encounter_tables(lay)
        print(name, tables[name])
    lay=review.read_field(d.file("FIELD","BLIN1.DAT")[1])
    assert bytes(lay.raw[28+0x1F40:28+0x1F44])==bytes.fromhex("70 00 9F 01")
formations=sorted({415} | {f for v in tables.values() for t in v for f in t})
print(formations)

out=Path("work/shinra-lobby-battle")
scene.export(p.parent,out,read_glyph_source(dialogue_source(p)),formations=formations,revision=p.parent/RELEASE)
seen=set()
lines=[]
for line in (out/"scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    r=json.loads(line)
    key=tuple(r[k] for k in ("scene","kind","slot","actor","script","japanese","korean"))
    if key in seen:
        continue
    seen.add(key)
    mods=";".join(x["edition"]+" "+x["id"]+" "+x["korean"] for x in r["modern_candidates"][:3])
    lines.append(" | ".join(str(cell) for cell in (*key,r["formations"],mods)))
out.with_suffix(".txt").write_text(chr(10).join(lines)+chr(10),encoding="utf-8")
print(len(lines))

