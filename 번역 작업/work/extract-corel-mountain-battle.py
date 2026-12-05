from pathlib import Path
import json,sys
pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline");sys.path.insert(0,str(pipeline/"tools"))
from build.current import RELEASE
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene,review
formations={512,813};proof=[]
for filename in ["corel-mountain-original-flow-72.json","corel-switch-nest-original-flow-73.json"]:
 report=json.loads((Path("work")/filename).read_text(encoding="utf-8"))
 for info in report.values():
  for ids in info["1"]["active_encounter_tables"]:formations.update(ids)
assert formations==set(range(492,516))|{813}
for n in [1,2,3]:
 with image_path(pipeline.parent/"OriginalROM-JP",n).open("rb")as h:
  disc=Disc(h)
  for name,at,expected in [("MTCRL_2.DAT",0x083f,"70 00 2d 03"),("MTCRL_8.DAT",0x05e6,"70 00 00 02")]:
   lay=review.read_field(disc.file("FIELD",name)[1]);actual=bytes(lay.raw[28+at:28+at+4]);assert actual==bytes.fromhex(expected)
   proof.append({"disc":n,"field":name,"script_offset":f"0x{at:04x}","bytes":actual.hex(" ").upper()})
output=Path("work/corel-mountain-battle-74")
scene.export(pipeline.parent,output,read_glyph_source(dialogue_source(pipeline)),formations=sorted(formations),revision=pipeline.parent/RELEASE)
evidence={"selected_formations":sorted(formations),"raw_direct_calls_all3":proof,"input_scope":["corel-mountain-original-flow-72.json","corel-switch-nest-original-flow-73.json"],"conditional_note":"MTCRL_2/0x0645 checks f0:82 bit1 and may execute BTLON01 at0x064b. Selected stored encounter formations do not assert random combat in every story phase. MTCRL_8 direct512 follows taking treasure,813 is late Cid-party guard battle.","build_or_runtime":False}
Path("work/corel-mountain-battle-evidence-74.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
rows=[json.loads(l)for l in(output/"scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
from collections import Counter
print("EXPORTED_ROWS",len(rows),"BY_KIND",dict(Counter(r["kind"]for r in rows)),"SCENES",sorted({r["scene"]for r in rows}))
