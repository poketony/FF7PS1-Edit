from pathlib import Path
import json,re,runpy
w=Path("work")
o=Path("outputs")
name="10-5번가-슬럼과-에어리스의-집.md"
state=runpy.run_path(str(w/"build-events-batch08.py"))
source=(w/"events-batch-08-review.md").read_text(encoding="utf-8")
assert sum(line.startswith("| **") for line in source.splitlines())==158
assert source.count("ASK 48 ")==5
assert all(len(line.split("|"))==8 for line in source.splitlines() if line.startswith("| **"))
for path in re.findall(r"\]\((0[^)]+\.md)\)",source):
 assert (o/path).is_file(),path
r=state["rows"]["NIV_CL.DAT",6]
actual=state["width"](state["plans"]["NIV_CL.DAT",6][0])
limit=min(w["width"] for w in r["patched_windows"])
assert actual<=limit-16,(actual,limit)
assert "정말로 늠름해졌어" in source and "1048행" in source and "139행" in source
assert "48 05 00 0B 02 03 0A" in source and "48 05 02 0B 02 03 0A" in source
assert "1F" in source and "2F" in source
assert all(size<=width for _,_,size,width,_ in state["warns"]),state["warns"]
now=json.loads((w/"events-extraction-sector5-current.json").read_text(encoding="utf-8"))
prior=json.loads((w/"events-extraction-sector5.json").read_text(encoding="utf-8"))
names=set(now)&set(prior)
assert len(names)==10
for field in names:
 before,after=({row["string_id"]:(row["japanese_hex"],row["korean"],row["original_references"]) for row in outer[field]} for outer in (prior,now))
 assert before==after,field
out=o/name
out.write_text(source,encoding="utf-8")
assert out.read_text(encoding="utf-8")==source
path=w/"event-translation-progress.json"
progress=json.loads(path.read_text(encoding="utf-8"))
assert all(r["name"]!=name for r in progress["outputs"])
progress["outputs"].append({"name":name,"description":"Disc 1 sector 5 residents and shops across visits, patient with number 2 tattoo, Aerith home first stay and 2F Marlene, Nibelheim memory, Sector 6 entry. 158 fields, five ASK calls, Claudia strict official match validated against Remake and Rebirth. Cumulative 1048 fields, 154 battle rows and 39 tutorial commands."})
progress["outstanding_checks"]+=["Later Elmyra recounting and Marlene custody: EALIN_1/34–96 and EALIN_12/35–96 are 105 called rows deferred to the post-pillar event. NIV_CL/13–46 is Kalm and Nibelheim revisits, 34 called rows. EALS_1/1 かばう is translated 감싸기 based on the Remake move label, the same named PS1 materia's official Korean counterpart is unverified."]
progress["baseline"]="C:/Users/JO/Desktop/FF7PS1-Edit/실행판-개정2 from batch 10 onward, after moved tool and reference folder layout. Local re-extraction confirms ten overlapping maps have identical old and new Korean and Japanese evidence."
progress["next"]="Sector 6 road and Wall Market entry, dress, wig, optional accessories and Corneo route. Later Sector 7 pillar, then deferred Elmyra scenes."
progress["next_evidence"]="MDS5_3 0x02DD jumps to field 191. Current extractor is work/extract-events-current.py and audit-current.py after read-only source reorganization. PS1 direct transcription https://www.yinza.com/Fandom/Script/JP/05.html. Original mini-scene alternatives will be inspected against JP stock maps and current Korean patch."
path.write_text(json.dumps(progress,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(out.stat().st_size,"verified","official width",actual,limit)

