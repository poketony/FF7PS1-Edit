from pathlib import Path
import json,re,runpy
w=Path("work")
outputs=Path("outputs")
name="11-6번가-공원과-월-마켓-진입.md"
b=runpy.run_path(str(w/"build-events-batch09.py"))
src=(w/"events-batch-09-review.md").read_text(encoding="utf-8")
fields=[line for line in src.splitlines() if line.startswith("| **")]
battle=[line for line in src.splitlines() if re.match(r"\| 95 · (enemy|ability)",line)]
assert len(fields)==134 and len(battle)==11
assert src.count("ASK 48 ")==1 and "48 05 00 02 03 04 07" in src
assert "1ST(퍼스트)다" in src and "1182행" in src and "165행" in src
assert "원작 창 200×57px, 현행 100×25px" in src
assert all(len(row.split("|"))==8 for row in fields+battle)
assert {(m,sid) for m,sid,size,width,_ in b["warns"] if size>width}=={("MRKT2.DAT",33)}
for path in re.findall(r"\]\((\d+[^)]+\.md)\)",src):
 assert (outputs/path).is_file(),path
out=outputs/name
out.write_text(src,encoding="utf-8")
assert out.read_text(encoding="utf-8")==src
progress=w/"event-translation-progress.json"
x=json.loads(progress.read_text(encoding="utf-8"))
assert not any(r["name"]==name for r in x["outputs"])
x["outputs"].append({"name":name,"description":"Disc 1 Sector 6 route and park across initial and post-pillar visits, First Class and first love dialogue, Tifa's carriage and Wall Market residents plus membership card. 134 field lines, 1 ASK, 11 battle name/ability lines. Cumulative 1182 field, 165 battle, 39 tutorials."})
x["outstanding_checks"]+=["MRKT2/33 restored Japanese save point help needs three lines. Estimated 189px vs 100x25 current window; Japanese original window 200x57. MDS6_1/0 has no speaker label. MDS6_22/20 direct quotation should match PILLAR_3/53 when drafted."]
x["next"]="Wall Market accessory quests and optional paths, Honeybee Inn, and Corneo's Mansion; next the pillar and Elmyra follow-up. Keep the original all-discs event scope."
x["next_evidence"]="In work/events-extraction-sector6.json, MRKT3 (44), MRKT4 (14) and COLNE_1 (21) are already extracted, with script at work/sector6-script.json. PS1 direct transcript JP/05.html. Need shops, Honeybee Inn interior, case-determined bedroom branches and match inventory key item terms. Reorganized project tools must be imported from Pipeline/tools."
progress.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(out.stat().st_size,len(fields),len(battle),"verified")

