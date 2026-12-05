from pathlib import Path
import json

work=Path("work")
entries=json.loads((work/"sector7-tutorial-extract.json").read_text(encoding="utf-8"))
morning=next(x for x in entries if (x["area"],x["block"])==("MDS7PB_1.DAT","3"))
unused=next(x for x in entries if (x["area"],x["block"])==("MDS7PB_2.DAT","3"))
plans=[line.split("|",1) for line in (work/"events-batch-04-tutorial.txt").read_text(encoding="utf-8-sig").splitlines() if line.strip()]
old_text_pos=[*range(22),25,26,22,23,24]
assert len(morning["rows"])==len(plans)==39 and len(morning["legacy"])==len(old_text_pos)==27
assert sorted(old_text_pos)==list(range(27))
assert unused["left"]==46
assert all(not q["jp"].replace(" ","").isascii() for q in morning["rows"])
s=json.loads((work/"sector7-interior-script.json").read_text(encoding="utf-8"))
assert any(x[:3]==["0x12d6","tutor","21 03"] for x in s["MDS7PB_1.DAT"]["script"])
before={}
controls=[]
for at,op,value in morning["ops"]:
    if op==0x10:
        before[at]=controls
        controls=[]
    elif op==0:
        controls.append(f"WAIT {value[0]}")
    elif op==18:
        controls.append(f"WINDOW {value[0]},{value[1]}")
    elif op!=0x11:
        controls.append(value)
lines=[
    "## 바레트에게 보여 주는 마테리아 시범 · MDS7PB_1.DAT",
    "",
    "메뉴 시범은 원본 이벤트 주소 0x12D6의 `TUTOR 03`이 호출하는 부속 블록 3에 들어 있다. 아래 ID는 원본의 텍스트 명령 번호이며 주소는 이 블록의 시작점 기준이다. 버튼 시범과 텍스트 표시 순서는 일본판을 따른다. `0x10`은 텍스트, `0x12`는 창 좌표, `0x00`은 조작 사이 대기이며 원본 바이트로 다시 확인했다. [Christian Bauer의 FF7Tools 튜토리얼 형식](https://github.com/cebix/ff7tools/blob/master/ff7/tutorial.py)",
    "",
    "현행 한글판은 설명 22번 이후의 순서를 바꿨고, 일본판 설명 27~38의 내용은 이 블록에서 찾을 수 없었다. 현행 대응 행은 문장과 화면 동작을 대조해 붙였다. 지하 아지트의 별도 `MDS7PB_2 / TUTOR 03` 블록은 일본판 디스크 자체가 영어이며, 원문 보존 기준을 적용했다.",
    "",
    "| 원본 텍스트 ID · 주소 | 일본어 | 현재 한글과 해당 명령 | 번역안 | 바로 앞 제어 · 번역 근거 |",
    "|---|---|---|---|---|",
]
for row,(ko,note) in zip(morning["rows"],plans,strict=True):
    i=row["index"]
    assert row["jp"] and ko and "\n" not in ko
    previous="—"
    if i<len(old_text_pos):
        n=old_text_pos[i]
        previous=f'`{morning["legacy"][n]["ko"].rstrip()}` · {n:02d}'
    prefix=", ".join(before[row["offset"]])
    detail=f'`{prefix}` · {note}' if prefix else note
    lines.append(f'| **T{i:02d}** · 0x{row["offset"]:04X} | `{row["jp"]}` | {previous} | `{ko}` | {detail} |')
lines.extend(["",f"마지막 텍스트 뒤에는 `{', '.join(controls)}` 제어가 이어진다."])
(work/"events-batch-04-tutorial.md").write_text("\n".join(lines)+"\n",encoding="utf-8")

