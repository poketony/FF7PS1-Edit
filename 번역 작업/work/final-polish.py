from pathlib import Path
guide=Path("outputs/01-작품-맥락과-번역-기준.md")
s=guide.read_text(encoding="utf-8")
mark="## 인물별 말투와 호칭"
assert mark in s
guide.write_text(s.replace(mark,"신라는 별의 에너지를 도시와 권력을 유지하는 자원으로 취급한다. 세피로스도 별의 에너지를 차지하려 하지만, 그가 설명하는 수단은 별에 큰 상처를 내고 회복을 위해 모여드는 힘을 자신에게 모아 신으로 거듭나는 것이다. 에어리스는 그 계획을 듣고 자신의 백마테리아로 별에 호소하는 길을 택한다. 초반의 ‘별의 피’는 이 갈등을 먼저 느끼게 하는 바레트의 말이다. 바레트의 구체적인 비유는 남기되, 그가 아직 알지 못하는 후반의 원리를 대사에 풀어쓰지 않았다. 원작 `KURO_9.DAT / 1–8`, `WHITE1.DAT / 34·37·45`, `WHITE2.DAT / 92·109` 참조.\n\n"+mark,1),encoding="utf-8")
for n, edits in [
    ("work/battle-draft.txt",[("같은 부품명 어휘 ‘캐넌’을","같은 기체 계열에서 확인한 ‘캐넌’을"),("원문 コ는 ‘그’가 아닌 ‘크’ 쪽 표기.","기존 원본 한글의 ‘스모그 샷’보다 공식판의 음역을 따른다.")]),
    ("work/field-draft.txt",[("근데 마황이 뭔지 아무도 몰라.","근데 마황의 정체는 아무도 몰라."),("「방심했어! 발이 끼어서……」","「방심했어!! 발이 끼어서……」"),("PS1의 발과 말끝 흐림을 살린다.","PS1의 ‘발’, 두 느낌표, 말끝 흐림을 살린다."),("진짜 자아를 가리킨다는 후대 공략본 설명과 별개로 화면에는 화자가 없다.","후대 《알티마니아 Ω》는 본래의 클라우드로 해설한다. 화면에는 화자 표기가 없어 이름을 붙이지 않았다.")])]:
    p=Path(n)
    s=p.read_text(encoding="utf-8-sig")
    for old,new in edits:
        assert old in s,old
        s=s.replace(old,new,1)
    p.write_text(s,encoding="utf-8")

