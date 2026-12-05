from pathlib import Path
from struct import unpack_from
import json
import sys

workspace=Path("work")
pipeline=Path.cwd().parent/"Pipeline"
sys.path.insert(0,str(pipeline/"tools"))
from build.current import RELEASE
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from text import review,scene

calls={
    "BLINELE.DAT":(0x14E7,0x1528,0x1569,0x15AA,0x15EB,0x162C,0x166D,0x16AE,0x16EF,0x1730,0x1771,0x17B2,0x17F3,0x1834,0x1875,0x18B6),
    "BLIN59.DAT":(0xE3D,0xEAD),
    "BLIN60_1.DAT":(0x1880,),
    "ELEOUT.DAT":(0xA50,),
}
formations=set()
with image_path(pipeline.parent/"OriginalROM-JP",1).open("rb") as handle:
    disc=Disc(handle)
    for name, offsets in calls.items():
        field=review.read_field(disc.file("FIELD",name)[1])
        group=set()
        for offset in offsets:
            opcode,mode,formation=unpack_from("<BBH",field.raw,28+offset)
            assert opcode==0x70 and mode==0x00,(name,offset)
            group.add(formation)
        formations.update(group)
        print(name,sorted(group))
assert formations=={416,417,419,420,422,423,424,425,427,436,460}
out=workspace/"shinra-ascent-battle"
scene.export(pipeline.parent,out,read_glyph_source(dialogue_source(pipeline)),formations=sorted(formations-{416,417,419}),revision=pipeline.parent/RELEASE)
rows=[json.loads(line) for line in (out/"scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
rows=[r for r in rows if 1 in r["discs"]]
(workspace/"shinra-ascent-battle.txt").write_text("\n".join(" | ".join(str(r[k]) for k in ("scene","kind","slot","entity_id","status","formations","japanese","korean","modern_candidates")) for r in rows)+"\n",encoding="utf-8")
print(len(rows))

