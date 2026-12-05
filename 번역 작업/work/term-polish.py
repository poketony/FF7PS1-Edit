from pathlib import Path
p=Path("outputs/01-작품-맥락과-번역-기준.md")
s=p.read_text(encoding="utf-8")
s=s.replace("검은 마테리아","흑 마테리아").replace("자신의 백마테리아로","자신이 지닌 백 마테리아로")
mark="### 관련 공식 발매작에서 확인한 표기"
row="| 黒マテリア / 白マテリア | 흑 마테리아 / 백 마테리아. ‘흑 마테리아’는 리버스 8600-COSME_TxtRes.csv / $C3010_MAIN_2600_0900_00_ntk의 표기다. ‘백 마테리아’는 PS1 원문과 짝을 맞춘 기준서의 잠정 표기다. |"
assert mark in s
s=s.replace("\n\n"+mark,"\n"+row+"\n\n"+mark,1)
p.write_text(s,encoding="utf-8")

