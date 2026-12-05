from pathlib import Path
import json,re,runpy
w=Path("work")
outputs=Path("outputs")
name="12-꿀벌의-집-앞과-코르네오-저택-대문.md"
state=runpy.run_path(str(w/"build-events-batch10-entry.py"))
src=(w/"events-batch-10-entry-review.md").read_text(encoding="utf-8")
fields=[line for line in src.splitlines() if line.startswith("| **")]
assert len(fields)==72 and src.count("ASK 48 ")==7 and "1254행" in src
assert all(len(row.split("|"))==8 for row in fields)
assert "들어갈 것인가…… {PAUSE}말 것인가?" in src
assert "␠␠␠␠␠50길짜리" in src and "{NUM}길입니다" in src
assert all(size<=width for _,_,size,width,_ in state["warns"])
for path in re.findall(r"\]\((\d+[^)]+\.md)\)",src):
 assert (outputs/path).is_file(),path
out=outputs/name
out.write_text(src,encoding="utf-8")
assert out.read_text(encoding="utf-8")==src
p=w/"event-translation-progress.json"
x=json.loads(p.read_text(encoding="utf-8"))
assert all(i["name"]!=name for i in x["outputs"])
x["outputs"].append({"name":name,"description":"Disc 1 Wall Market Honeybee Inn exterior, Johnny dialogue, membership and Aerith wait alternatives, Corneo gate and entry, hotel counter and vending choices. 72 field rows, 7 ASK. Cumulative field 1254, battle 165, tutorial commands 39."})
x["outstanding_checks"]+=["MRKT3 ASK in 1/17/22/27/41 and the two MKTINN ASK operands are preserved. Some MRKT3 ASK line indices differ from raw visible line count; check cursor in actual PS1 during integration. PS1 draft currency continues 길, official Remake/Rebirth display is GIL."]
x["next"]="Wall Market dress / wig branching supplies, restaurant and pharmacy, materia shop and gym, optional Honeybee Inn interiors, then Corneo mansion and sewers, pillar, deferred Elmyra story."
x["next_evidence"]="All Wall Market shops and interior branches pre-extracted in work/events-extraction-wall-market.json; read-only original script audit work/wall-market-script.json. MRKT4 (14) still separate in work/events-extraction-sector6.json. Original direct scene sequence at https://www.yinza.com/Fandom/Script/JP/05.html and recent modern rows in work/sector6-modern-focused.txt."
p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(out.stat().st_size,len(fields),"verified")

