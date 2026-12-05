from pathlib import Path
p=Path("work/check-town8.py")
s=p.read_text(encoding="utf-8-sig")
old='3:["{BARRET}\\n「돈 얘기라면\\n 아지트에 무사히 돌아간 다음이다」","{BARRET}\\n「돈 얘긴\\n 무사히 아지트에 간 다음이다」"]'
new='3:["{BARRET}\\n「돈 얘긴 무사히\\n 아지트에 돌아가서 해」"]'
assert old in s
p.write_text(s.replace(old,new),encoding="utf-8")
p=Path("work/verify_outputs.py")
s=p.read_text(encoding="utf-8-sig")
s=s.replace("len(frows)==78","len(frows)==83").replace("})==18","})==19")
idx='assert "레이저 캐넌" in draft_text'
where=s.index(idx)
s=s[:where]+'''town8=draft_text.split("### 8번가 지상과 집결 지시 · MD8_1.DAT",1)[1].split("## 전투 초안",1)[0]
assert len(re.findall(r"^\\| \\*\\*\\d+\\*\\*",town8,re.M))==5
for item in ("자, 철수한다","집결지는 8번가역!","각자 움직여서 열차에 타!","이, 이봐!","돈 얘긴 무사히","아지트에 돌아가서 해"):
    assert item in town8,item
'''+s[where:]
p.write_text(s,encoding="utf-8")

