
from pathlib import Path
from collections import defaultdict
import csv, json, re, sys, struct
project=Path("C:/Users/JO/Desktop/FF7PS1-Edit")
pipeline=project/"Pipeline"
sys.path.insert(0,str(pipeline))
from common.disc import Disc,image_path
from common import scene_data
from text import review, scene
data=json.loads(Path("work/audited.json").read_text(encoding="utf-8"))
modern=defaultdict(list)
for edition in ("Remake","Rebirth"):
    with (pipeline/f"text/Reference/{edition}.csv").open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            modern[row["jp_text"]].append((edition,row["file"],row["id"],row["jp_actor"],row["kr_text"]))
for name,fielddata in data.items():
    for sid,r in fielddata["rows"].items():
        if not r["original_references"] or not r["japanese"].strip():
            continue
        jp=r["japanese"]
        speech=re.findall("「([^」]*)」",jp)
        keys=[jp]+[re.sub(r"\n ?", "<br>",s) for s in speech]
        for key in dict.fromkeys(keys):
            found=modern.get(key,[])
            if found: print("STRICT",name,sid,repr(key),len(found),[m for m in found if m[1].startswith(("010-","020-","Resident"))][:16])
for disc in (1,2,3):
    with image_path(project/"OriginalROM-JP",disc).open("rb") as f:
        d=Disc(f)
        fs=d.directory(*d.root["FIELD"])
        qdata=d.file("BATTLE","SCENE.BIN")[1]
        if disc==1:
            scenes=scene_data.archive(qdata)[2]
            for name in data:
                l=review.read_field(d.read(*fs[name]))
                p=[i-l.pointers[0]+28 for i in l.pointers]
                enc=l.raw[p[5]:p[6]]
                tr=l.raw[p[4]:p[5]]
                print("ENC",name,enc.hex(" "), "TR",repr(tr[:10]), [struct.unpack_from("<H",tr,i+18)[0] for i in range(56,56+12*24,24)] if len(tr)>=344 else [])
            for i in range(75,83):
                s=scenes[i]
                print("SCENE",i,"formation ids",[[struct.unpack_from("<H",s,0x118+96*j+16*k)[0] for k in range(6)] for j in range(4)])
        else:
            print("BATTLE SAME",disc,qdata==stock)
        stock=qdata
        count=0
        for name,data1 in data.items():
            lay=review.read_field(d.read(*fs[name]))
            equal=0
            for sid,r in data1["rows"].items():
                if r["original_references"]:
                    equal+=review.join_bytes(lay.strings[int(sid)])==r["japanese_hex"] and lay.references.get(int(sid))==r["original_references"]
                    count+=1
            print("FIELD SAME",disc,name,equal,sum(bool(r["original_references"]) for r in data1["rows"].values()),lay.warning)
        print("FIELD COUNT",disc,count)

