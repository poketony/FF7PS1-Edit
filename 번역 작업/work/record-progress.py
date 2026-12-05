
from pathlib import Path
import json
p=Path("work/verify_outputs.py")
s=p.read_text(encoding="utf-8-sig")
s=s.replace('guide, draft=sorted(out.glob("*.md"))','guide=out/"01-작품-맥락과-번역-기준.md"\ndraft=out/"02-1번-마황로-번역-초안.md"')
p.write_text(s,encoding="utf-8")
p=Path("work/build-events-batch01.py")
s=p.read_text(encoding="utf-8-sig").replace('Path("work/events-extraction.json")','Path("work/events-extraction-batch01.json")')
p.write_text(s,encoding="utf-8")
progress={
    "scope":"Disc 1–3 original story events and choices through ending, main route and optional branches. Existing Korean revisions are the baseline to review. Translation only, no build or execution.",
    "baseline":"C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/Work/Opening-Translation-Test",
    "outputs":[
        {"name":"01-작품-맥락과-번역-기준.md","description":"Character voices, canon, source coverage, and comparisons."},
        {"name":"02-1번-마황로-번역-초안.md","description":"Disc 1 opening through MD8_1 height/width checks; field 83, opening battle rows 67."},
        {"name":"03-8번가-추격과-막차-화물칸.md","description":"MD8_2, MD8_3, MD8BRDG, CARGOIN; 57 field references including six ASK rows and one route-hold, plus 3 battle rows."}
    ],
    "outstanding_checks":[
        "NMKIN_5/82–83 attribution and broken speech reading; keep unnamed, verify display when user runs.",
        "CARGOIN.DAT/31 is called from direct event 0x0597 after 0x058F compare against 0x006C. Actual play path of that state is unverified.",
        "At least one older manifestation for the opening Test PPF pre-dates the 8th Street addendum; application is another chat's task."
    ],
    "next":"Classify first and second uses and relevant IDs of TIN_1.DAT, then first train passenger discussion and arrival at Sector 7. Expand chapter by chapter, excluding debug/unreachable only with evidence.",
    "next_evidence":"work/events-8-and-train.txt has original and PPF-read Korean rows for TIN_1 and TIN_2. Use work/extract-events.py on selected maps and copy extraction to a new batch filename before regenerating older batches.",
}
Path("work/event-translation-progress.json").write_text(json.dumps(progress,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

