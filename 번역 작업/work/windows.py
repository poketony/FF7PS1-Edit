
from pathlib import Path
import json,struct
d=json.loads(Path("work/audited.json").read_text(encoding="utf-8"))
for n, ids in {"MD1_1.DAT":[31,42],"NMKIN_1.DAT":[53,54],"NMKIN_3.DAT":[67,72],"NMKIN_4.DAT":[26],"NMKIN_5.DAT":[78,82,83,85,91],"MD8_4.DAT":[0]}.items():
    for i in ids:
        r=d[n]["rows"][str(i)]
        for loc in r["original_references"]:
            at=int(loc["script_offset"],16)
            w=loc["window"]
            nearby=[(a, c, x,struct.unpack("<hhhh",bytes.fromhex(x)[2:]) if c in {"wsizw","wsize"} else None) for a,c,x,_ in d[n]["script"] if at-64<=int(a,16)<at and c in {"wsizw","wsize","wrest","wspcl","wait"} and (c=="wait" or bytes.fromhex(x)[1]==w)]
            print(n,i,hex(at),w,nearby[-3:])

