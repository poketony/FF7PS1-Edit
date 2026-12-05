from pathlib import Path
import json,re
w=Path("work")
outputs=Path("outputs")
name="09-에어리스의-교회와-지붕-탈출.md"
source=(w/"events-batch-07-review.md").read_text(encoding="utf-8")
fields=[row for row in source.splitlines() if row.startswith("| **")]
battle=[row for row in source.splitlines() if re.match(r"\| 93 · (enemy|ability)",row)]
assert len(fields)==173 and len(battle)==6
assert source.count("ASK 48 ")==11
assert sum("글꼴 추정 " in row for row in fields)==14
assert "{GRAY} 『……괜찮아?』{GRAY}" in source
assert source.count("{WAIT 30}")==3
assert "데이트, 한 번!" in source and "104px / 현행 창 103px" in source
assert "나도 갖고 있어" in source and "$ev_slu5b_0020_0160_art_0" in source
assert "890행" in source and "154행" in source
assert all(len(row.split("|"))==8 for row in fields+battle)
for path in re.findall(r"\]\((0[^)]+\.md)\)",source):
 assert (outputs/path).is_file(),path
out=outputs/name
out.write_text(source,encoding="utf-8")
assert out.read_text(encoding="utf-8")==source
progress=w/"event-translation-progress.json"
x=json.loads(progress.read_text(encoding="utf-8"))
assert not any(item["name"]==name for item in x["outputs"])
x["outputs"].append({"name":name,"description":"Disc 1 church, unidentified voice and childhood clue, Aerith first talk and optional replies, Reno, barrel branches, rooftop escape and optional church return. 173 field lines (11 ASK calls), 6 battle rows. Cumulative 890 fields, 154 battles, and 39 tutorial commands."})
x["outstanding_checks"]+=["CHRIN_1A/5 script Reno speaks while direct public transcript marks a soldier, so draft preserves no speaker name. CHRIN_1A/17 ヒーちゃん identity and official later work equivalent unverified, neutral Korean used. CHRIN_1B/71 proposed PS1 line is 104px vs existing 103px window before padding; actual window layout and selectable branches for user verification."]
x["next"]="Sector 5 slum residents, patient no. 2, Aerith home and Elmyra's late-night request, Sector 6/Wall Market. Continue all story events and optional branches through Disc 3."
x["next_evidence"]="Pre-extracted work/events-extraction-sector5.json and work/sector5-script.json for CHURCH, WHITEBG3, MDS5_1–5, MDS5_DK/I/M/W, and EALS_1/EALIN_1/12/2. MDS5_2 and MDS5_4 already covered. MIN51_1 and MIN51_2 do not exist as named DAT files in original Japanese Disc 1. https://www.yinza.com/Fandom/Script/JP/04.html lines 498 onward."
progress.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(out.stat().st_size,len(fields),len(battle),"verified")

