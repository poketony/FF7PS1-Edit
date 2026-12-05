from pathlib import Path
import json,sys
from collections import Counter
pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline");sys.path.insert(0,str(pipeline/"tools"))
from build.current import RELEASE
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene,review
calls=[("ZCOAL_2.DAT",0x04AB,808),("ZCOAL_2.DAT",0x04D4,809),("ZCOAL_2.DAT",0x04FD,810),("ZCOAL_2.DAT",0x0526,811),("ZCOAL_3.DAT",0x0753,812)]
proof=[]
for n in [1,2,3]:
 with image_path(pipeline.parent/"OriginalROM-JP",n).open("rb")as h:
  disc=Disc(h)
  for name,at,formation in calls:
   lay=review.read_field(disc.file("FIELD",name)[1]);actual=bytes(lay.raw[28+at:28+at+4]);expected=bytes([0x70,0,formation&255,formation>>8]);assert actual==expected
   proof.append({"disc":n,"field":name,"script_offset":f"0x{at:04x}","formation":formation,"bytes":actual.hex(" ").upper()})
output=Path("work/corel-train-battle-79");assert not output.exists()
scene.export(pipeline.parent,output,read_glyph_source(dialogue_source(pipeline)),formations=list(range(808,813)),revision=pipeline.parent/RELEASE)
evidence={"selected_formations":list(range(808,813)),"raw_direct_calls_all3":proof,"field_source":"work/corel-train-ride-original-flow-78.json","excluded_prior_reviewed_formation":813,"prior_output":74,"selected_only":"scene.export formation member filter;actual use of all stored abilities requires user runtime check","build_or_runtime":False}
Path("work/corel-train-battle-evidence-79.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
rows=[json.loads(l)for l in(output/"scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
print("EXPORTED_ROWS",len(rows),"BY_KIND",dict(Counter(r["kind"]for r in rows)),"SCENES",sorted({r["scene"]for r in rows}))
