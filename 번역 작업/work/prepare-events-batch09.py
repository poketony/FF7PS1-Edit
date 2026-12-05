from pathlib import Path
w=Path("work")
base=(w/"build-events-batch08.py").read_text(encoding="utf-8")
prefix=base[:base.index("titles={")].replace("sector5-current","sector6").replace("events-batch-08","events-batch-09")
loop=base[base.index("stats=Counter()"):base.index("late={")]
titles=r'''
titles={
    "MDS6_1.DAT":"6번가 통로 · 후속 방문의 대사",
    "MDS6_2.DAT":"6번가 공원 · 첫 방문, 솔저 계급과 첫사랑",
    "MDS6_3.DAT":"월 마켓으로 이어지는 6번가 통로",
    "MDS6_22.DAT":"6번가 공원 · 기둥이 무너진 뒤",
    "MRKT2.DAT":"월 마켓 초입 · 주민과 회원증",
    "MRKT1.DAT":"월 마켓 안쪽 광장 · 쓰레기와 전차 주인",
}
'''
end=r'''
expected={k for k in rows if k[0] in titles}
assert set(plans)==expected
assert len(expected)==134 and stats["ask"]==1
assert rows["MDS6_2.DAT",15]["original_latin"]==["ST"] and "1ST(퍼스트)" in plans["MDS6_2.DAT",15][0]
assert rows["MDS6_2.DAT",15]["japanese"].endswith("1ST(ファースト)だ」")
intro=(workspace/"events-batch-09-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-09-outro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=1048+len(plans),width=len(warns))
battle=(workspace/"events-batch-09-battle.md").read_text(encoding="utf-8").rstrip()
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+battle+"\n\n"+coverage+"\n"
(workspace/"events-batch-09-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats)
print("WIDTH",*warns,sep="\n")
'''
(w/"build-events-batch09.py").write_text(prefix+titles+loop+end,encoding="utf-8")
a=w/"events-batch-09-park.txt"
text=a.read_text(encoding="utf-8-sig")
for old,new in {
    "짧은 작별":"짧은 작별",
    "맘에 들었던":"마음에 들었던",
    "바레트가 앞을 보지 못한 채 딸 이름부터 부른다. 반복과 느낌표의 수를 유지.":"바레트가 딸 이름부터 부른다. Remake 4030_0040의 マリン　マリン！는 줄바꿈과 원작의 ! / !!가 다르다.",
    "함께 싸운 빅스의 이름을 부른다.":"함께 싸운 빅스의 이름을 부른다. Remake 4030_0060은 전각 ！로만 차이가 있다.",
    "PS1의 일본어 장음 표기를 한글 음절 흐름으로 옮김.":"Remake 4030_0050은 장음이 한 번 짧고 느낌표가 하나다. PS1의 강도를 살린다.",
    "같은 욕을 반복하는 것은 바레트가 누굴 원망해야 할지 모르는 장면의 의도.":"같은 욕을 반복하는 것은 감정을 주체하기 어려운 장면의 의도. Remake 4030_0090은 앞의 こん이 없고 느낌표 폭이 다르다.",
    "직접 본 사실의 보고와 에어리스의 말에 대한 추정을 구분. 인용부는 기둥 장면에서 대조할 문구.":"에어리스의 말을 근거로 티파가 추정한다. Remake 4030_0170–0220은 클라우드가 먼저 무사하다고 말하고 티파는 나중에 확인한다. 인용부는 기둥 장면 정리 때 대조.",
    "이게 뭐 하는 짓이냐고!":"이까짓 게 뭐라고!",
    "눈앞의 참상을 향해 내뱉는 말. 앞 욕설을 더 말하듯 받아 준다.":"쓰러진 잔해를 보고 분을 터뜨린다. 두 갈래 앞 욕설에 이어 눈앞의 대상을 직접 낮춰 부른다.",
}.items():
 if old!=new:
  assert old in text,old
  text=text.replace(old,new)
a.write_text(text,encoding="utf-8")
b=w/"events-batch-09-market.txt"
text2=b.read_text(encoding="utf-8-sig")
text2=text2.replace("거기 여러 분.","거기 계신 분들.").replace("헤헤헤, 굳이 묻게 하진 마.","헤헤헤, 구태여 말하게 하지 마.")
b.write_text(text2,encoding="utf-8")
(w/"events-batch-09.txt").write_text(text.rstrip()+"\n"+text2,encoding="utf-8")

