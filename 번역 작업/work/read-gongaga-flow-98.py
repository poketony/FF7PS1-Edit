from pathlib import Path
from struct import unpack_from
from hashlib import sha256
import sys,json,csv
pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from text import review
from text.ff7tools import field
maps=["GONGAGA.DAT","GOMIN.DAT","GON_I.DAT","GON_WA1.DAT","GON_WA2.DAT","GNINN.DAT","GONJUN1.DAT","GONJUN2.DAT","GNMK.DAT","GNMKF.DAT"]
all_flow={}
for d in [1,2,3]:
 all_flow[str(d)]={}
 with image_path(pipeline.parent/"OriginalROM-JP",d).open("rb") as h:
  disc=Disc(h)
  for name in maps:
   lay=review.read_field(disc.file("FIELD",name)[1])
   ev=lay.raw[28:28+lay.pointers[1]-lay.pointers[0]]
   _,cnt,_,table,extra=unpack_from("<HBBHH",ev)
   pos=32+cnt*8+extra*4;first=pos+cnt*64
   names=[ev[32+i*8:40+i*8].rstrip(b"\0").decode("ascii") for i in range(cnt)]
   entries={n:list(unpack_from("<32H",ev,pos+i*64))for i,n in enumerate(names)}
   script=field.disassemble(ev[first:table],first)
   all_flow[str(d)][name]={"event_sha256":sha256(ev).hexdigest(),"names":names,"entries":entries,"disassembly":script}
   if d==1:Path("work/"+name[:-4].lower()+"-scripts-98.txt").write_text(script,encoding="utf-8")
for n in maps:assert len({all_flow[str(d)][n]["event_sha256"]for d in [1,2,3]})==1
Path("work/gongaga-original-flow-98.json").write_text(json.dumps(all_flow,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("GONGAGA10_FLOW_ALL3_SAME",True)
