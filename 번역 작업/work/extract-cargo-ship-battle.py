from pathlib import Path
from struct import unpack_from
import json,sys
pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from build.current import RELEASE
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene,review
proof=[]
for n in [1,2,3]:
 with image_path(pipeline.parent/"OriginalROM-JP",n).open("rb")as h:
  d=Disc(h)
  for name,at,expected in [("SHPIN_3.DAT",0x12ba,"70 00 e8 01"),("SHPIN_2.DAT",0x0511,"71 01"),("SHIP_2.DAT",0x0504,"81 20 00 9f 01")]:
   lay=review.read_field(d.file("FIELD",name)[1]);actual=bytes(lay.raw[28+at:28+at+len(bytes.fromhex(expected))]);proof.append({"disc":n,"field":name,"offset":at,"hex":actual.hex(" ")})
   if name!="SHIP_2.DAT":assert actual==bytes.fromhex(expected),(n,name,actual)
report=json.loads(Path("work/cargo-ship-encounters.json").read_text(encoding="utf-8"))
formations={488}
for q in report["1"].values():
 for ids in q["active_encounter_tables"]:formations.update(ids)
assert formations==set(range(484,489))
evidence={"selected_formations":sorted(formations),"raw_control_sites_all3":proof,"encounter_scope":"SHPIN2 init compares story bank2:0 with0x019f using>=04. Before threshold BTLON01 disables randoms; at/after threshold skip disabling. SHIP2/0504 sets threshold after alarm. SHPIN3/11c5 and1341 disable during boss/aftermath. Stored normal encounter tables484–487, no BTLTB switching found. No runtime claim.","sources":["https://qhimm-modding.fandom.com/wiki/FF7/Field/Script/Opcodes/71_BTLON","https://ff7-mods.github.io/ff7-flat-wiki/FF7/Field/Script/Opcodes/14_IFUB"],"build_or_runtime":False}
Path("work/cargo-ship-battle-evidence-66.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
output=Path("work/cargo-ship-battle-66")
scene.export(pipeline.parent,output,read_glyph_source(dialogue_source(pipeline)),formations=sorted(formations),revision=pipeline.parent/RELEASE)
rows=[json.loads(l)for l in(output/"scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
for r in rows:print(r["discs"],r["scene"],r["kind"],r["slot"],r["entity_id"],repr(r["japanese"]),"=>",repr(r["korean"]),r["formations"])
print("ROWS",len(rows))
