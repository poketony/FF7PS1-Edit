from pathlib import Path
from collections import Counter,defaultdict
import json,re

work=Path("work")
edits=json.loads((work/"style-revisions.json").read_text(encoding="utf-8-sig"))
wanted=defaultdict(list)
for edit in edits:
    wanted[edit["n"],edit["f"],edit["id"]].append(edit)

def tape(t):
    return re.findall(r"\{[^{}]*\}|↵|[〇△☐✕♥]", t.replace("{NEW}↵","{NEW}"))

staged={}
revised={}
for number in sorted({e["n"] for e in edits}):
    path=next(Path("outputs").glob(f"{number:02d}-*.md"))
    text=path.read_text(encoding="utf-8-sig")
    lines=[]
    for line in text.splitlines():
        if line.startswith("##") and (m:=re.search(r"\b([A-Z0-9_]+)\.DAT",line)):
            field=m[1]
        row=re.match(r"\| \*\*(\d+)\*\* ·",line)
        key=(number,field,int(row[1])) if row else None
        if key in wanted:
            cells=line.split(" | ")
            before=cells[3]
            for edit in wanted[key]:
                assert edit["old"] in cells[3], (key,edit["old"])
                cells[3]=cells[3].replace(edit["old"],edit["neo"])
                if "note" in edit:
                    cells[4]=edit["note"]
            assert tape(cells[1])==tape(cells[3]), (key,tape(cells[1]),tape(cells[3]))
            assert cells[3].startswith(chr(96)) and cells[3].endswith(chr(96))
            revised[key]=(before[1:-1],cells[3][1:-1],cells[4])
            cells[-1]=cells[-1].removesuffix(" |")+" 문체 교정 후 표시 폭 재확인. |"
            line=" | ".join(cells)
        lines.append(line)
    staged[path]="\n".join(lines)+"\n"
assert set(revised)==set(wanted),set(wanted)-set(revised)

# Work copies use raw leading spaces. Change only the corresponding proposal cells.
for path in work.glob("events-batch*.txt"):
    text=path.read_text(encoding="utf-8-sig")
    lines=[]
    changed=False
    for line in text.splitlines():
        if line.startswith("[") and line.endswith("]"):
            field=line[1:-1]
        elif re.match(r"^\d+\|",line):
            cells=line.split("|")
            key_matches=[(k,v) for k,v in revised.items() if k[1:]==(field,int(cells[0]))]
            for key,(before,after,reason) in key_matches:
                before=before.replace("␠"," ")
                after=after.replace("␠"," ")
                if cells[1]==before or cells[1]=="@":
                    cells[1]=after
                    cells[2]=reason
                    changed=True
                    break
                for edit in wanted[key]:
                    old=edit["old"].replace("␠"," ")
                    if old in cells[1]:
                        cells[1]=cells[1].replace(old,edit["neo"].replace("␠"," "))
                        if "note" in edit:
                            cells[2]=edit["note"]
                        changed=True
            line="|".join(cells)
        lines.append(line)
    if changed: staged[path]="\n".join(lines)+"\n"

# Regenerated review text and published text retain the same translation.
for path in work.glob("*review.md"):
    text=path.read_text(encoding="utf-8-sig")
    changed=False
    for key,(before,after,reason) in revised.items():
        n,field,sid=key
        after_lines=staged[next(Path("outputs").glob(f"{n:02d}-*.md"))].splitlines()
        replacement=next(l for l in after_lines if l.startswith(f"| **{sid}** ·") and "| "+chr(96)+after+chr(96)+" |" in l)
        current_field=None
        lines=[]
        for line in text.splitlines():
            if line.startswith("##") and (m:=re.search(r"\b([A-Z0-9_]+)\.DAT",line)):
                current_field=m[1]
            if current_field==field and line.startswith(f"| **{sid}** ·") and chr(96)+before+chr(96) in line:
                line=replacement
                changed=True
            lines.append(line)
        text="\n".join(lines)+"\n"
    if changed: staged[path]=text

for path,text in staged.items():
    path.write_text(text,encoding="utf-8")
    assert path.read_text(encoding="utf-8")==text

guide=Path("outputs/01-작품-맥락과-번역-기준.md")
text=guide.read_text(encoding="utf-8")
old="도입부의 ‘제로’처럼 앞문장의 비유를 완성하는 표현은 한국어에서 그 비유가 입말로 이어지게 옮긴다."
new="도입부의 ‘そしていつの日か……ゼロだ’처럼 상태가 변하는 과정을 말할 때는 한국어의 서술어와 종결을 자연스럽게 잇고, 그 인물이 상대에게 무슨 반응을 요구하는지도 살핀다."
assert old in text
guide.write_text(text.replace(old,new),encoding="utf-8")
report=Counter(k[0] for k in revised)
print("Corrected proposal rows",len(revised),"files",len(staged))
print(dict(sorted(report.items())))

