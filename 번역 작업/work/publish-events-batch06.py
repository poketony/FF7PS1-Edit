from pathlib import Path
import json,re
w=Path("work")
outputs=Path("outputs")
name="08-5번-마황로와-에어-버스터.md"
source=(w/"events-batch-06-review.md").read_text(encoding="utf-8")
assert sum(row.startswith("| **") for row in source.splitlines())==73
assert sum(bool(re.match(r"\| \d+ · (enemy|ability|AI)",row)) for row in source.splitlines())==55
assert source.count("가장 ")==0
assert source.count("{WAIT 30}")==2 and "48 05 01 24 02 03 0C" in source
assert "␠␠␠␠(안 될지도 몰라……)" in source
assert "한국어 기반 이미지와 현행 PPF를 덧댄 이미지 모두" in source
assert "0x02F3" in source and "717행" in source and "148행" in source
for path in re.findall(r"\]\((0[^)]+\.md)\)",source):
 assert (outputs/path).is_file(),path
for file,phrase in [
 ("02-1번-마황로-번역-초안.md","어차피 일이 끝나면 작별이니까"),
 ("02-1번-마황로-번역-초안.md","터뜨린다니…… 볼 만하겠는데요!"),
]:
 assert phrase in (outputs/file).read_text(encoding="utf-8")
out=outputs/name
out.write_text(source,encoding="utf-8")
assert out.read_text(encoding="utf-8")==source
progress=w/"event-translation-progress.json"
x=json.loads(progress.read_text(encoding="utf-8"))
assert not any(item["name"]==name for item in x["outputs"])
x["outputs"].append({"name":name,"description":"Disc 1 reactor 5, first Nibelheim recollection, synchronized switches, President Shinra, Air Buster and Cloud's fall. 73 field rows (one verified strict official line and one ASK), 55 battle rows (three AI messages and two debug-slot holds). Cumulative 717 fields, 148 battle rows and 39 demonstration text commands."})
x["outstanding_checks"]+=["Air Buster scene 91 enemy actor 1 AI 1 has a pre-existing change in the Korean base image and PPF at AI bank 0x02F3 (JP 72 30 02, KO FF 30 02). One other conditional target resolves inside a KO instruction. Three text proposals are held for game-side script comparison.","SMKIN_5/77–87, /89, /91 and formation 324 belong to a separately stored opening-like event block with no external entry located. NVMKIN1/147–149 belong to other Nibelheim visits. SOUTHMK2/44 timing unverified. 11 or fewer proposed windows close to the existing boundary, player-chosen names still require play validation."]
x["next"]="Church landing, unnamed voice, Aerith and Reno, flowerbed escape and Sector 5 rooftops; then home and Sector 6/Wall Market. Continue end-to-end scope through Disc 3."
x["next_evidence"]="SOUTHMK2 DAT 0x047A MJUMP to map 183. PS1 Japanese chapter at https://www.yinza.com/Fandom/Script/JP/04.html; verify typed dialogue from stock ROM and compare Remake 080-SLUM5."
progress.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(out.stat().st_size, source.count("\n"), "verified")

