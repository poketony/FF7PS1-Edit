from pathlib import Path
from struct import unpack_from
from hashlib import sha256
import sys,json,csv
pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from text import review
from text.ff7tools import field
maps=["GAMES_1.DAT","GAMES_2.DAT","JET.DAT","JETIN1.DAT"]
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
   if d==1:Path("work/"+name[:-4].lower()+"-scripts-94.txt").write_text(script,encoding="utf-8")
for n in maps:assert len({all_flow[str(d)][n]["event_sha256"]for d in [1,2,3]})==1
Path("work/games-original-flow-94.json").write_text(json.dumps(all_flow,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
terms=["ポーション","エクスポーション","エーテル","エーテルターボ","フェニックスの尾","エリクサー","ラストエリクサー","ギルアップ","経験値アップ","けいけんちアップ","カラブの実","メガずもう","ワンダーキャッチャー","ゴールドチケット"]
bundle={"exact_name_rows":[],"term_counts":{}}
for edition in ["Remake","Rebirth"]:
 with (pipeline/f"원본자료/리메이크-리버스/{edition}.csv").open(encoding="utf-8-sig",newline="")as f:rows=list(csv.DictReader(f))
 for term in terms:
  hit=[r for r in rows if r["jp_text"]==term]
  bundle["term_counts"][edition+":"+term]=len(hit)
  bundle["exact_name_rows"].extend(dict(edition=edition,**r)for r in hit)
Path("work/games-official-terms-94.json").write_text(json.dumps(bundle,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("FLOW",len(maps),"ALL3_SAME",True,"OFFICIAL_ROWS",len(bundle["exact_name_rows"]))
