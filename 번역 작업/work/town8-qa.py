from pathlib import Path
import difflib
p=Path("work/field-draft.txt")
s=p.read_text(encoding="utf-8")
old="‘무사히’를 첫 줄로 옮겨 원본 줄 수를 유지했다."
assert old in s
p.write_text(s.replace(old,old+" 최대 행 130px / 원본 창 177px.",1),encoding="utf-8")

