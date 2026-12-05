from pathlib import Path
import csv,json,re,runpy
w=Path("work")
outputs=Path("outputs")
name="13-월-마켓의-드레스-가발과-장식품.md"
state=runpy.run_path(str(w/"build-events-batch11.py"))
src=(w/"events-batch-11-review.md").read_text(encoding="utf-8")
fields=[row for row in src.splitlines() if row.startswith("| **")]
assert len(fields)==254 and src.count("ASK 48 ")==15 and "1508행" in src
assert all(len(row.split("|"))==8 for row in fields)
assert all(size<=width for _,_,size,width,_ in state["warns"])
r=state["rows"]
official=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스/Remake.csv")
with official.open(encoding="utf-8-sig",newline="") as f:
  refs={r["id"]:r for r in csv.DictReader(f)}
jselect=r["MKT_S3.DAT",4]["japanese"].splitlines()
kselect=state["plans"]["MKT_S3.DAT",4][0].split("↵")
for i,id in enumerate(["$key_ShodokuDrug","$key_ShoShuDrug","$key_ShokaDrug"]):
  assert jselect[i]=="    "+refs[id]["jp_text"]
  assert kselect[i]=="    "+refs[id]["kr_text"]
assert refs["$key_Coupon"]["jp_text"] in r["MKT_S2.DAT",16]["japanese"]
assert refs["$key_Coupon"]["kr_text"] in state["plans"]["MKT_S2.DAT",16][0]
assert "☐ 버튼, ✕ 버튼, 〇 버튼" in src and src.count("{NUM}")==9
assert "이번 행사는 여기까지입니다." in src and "빈 원문" in src
for p in re.findall(r"\]\((\d+[^)]+\.md)\)",src):
 assert (outputs/p).is_file(),p
out=outputs/name
out.write_text(src,encoding="utf-8")
assert out.read_text(encoding="utf-8")==src
path=w/"event-translation-progress.json"
x=json.loads(path.read_text(encoding="utf-8"))
assert not any(item["name"]==name for item in x["outputs"])
x["outputs"].append({"name":name,"description":"Wall Market dress/wig and optional cologne/tiara trees, shops across visits, battery seller and wire approach. 254 field rows, 15 ASK, empty timer slot preserved, five late missing Korean lines in item shop restored. Cumulative 1508 field, 165 battle, 39 tutorial commands."})
x["outstanding_checks"]+=["MKT_MENS/54 is the empty message for the timer special window. MKT_IA/6–10 were missing from the current Korean in the machine-repair branch. Official Korean counterpart for the PS1 same Premium Heart weapon has not been verified for the provisional 프리미엄 하트. Font buffer and control-display checks remain for manual runtime."]
x["next"]="Honeybee Inn optional interiors, then Don Corneo mansion, sewers, Sector 7 pillar, deferred Elmyra history."
x["next_evidence"]="ONNA_2, ONNA_4, ONNA_5, ONNA_52 and COLNE_2–6/B1/B3 already extracted in work/events-extraction-wall-market.json. Script at work/wall-market-script.json. Original direct scene sequence at https://www.yinza.com/Fandom/Script/JP/05.html and https://www.yinza.com/Fandom/Script/JP/06.html."
path.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(out.stat().st_size,len(fields),"verified")


