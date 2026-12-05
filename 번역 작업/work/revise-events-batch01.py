from pathlib import Path
p=Path("work/events-batch-01.txt")
s=p.read_text(encoding="utf-8-sig")
for old,new in [["「이쪽이다!!」","「이쪽!!」"],["「아뇨, 아무것도 아니에요…」","「아뇨, 아무것도요…」"],["제멋대로인 자식 같으니!","제멋대로인 놈!"],["내 걱정을 해 준 거야?","걱정해 줬어?"],["있잖아, 마황로에서 구해 줘서↵ 고마워!","있잖아, 마황로에서↵ 구해 줘서 고마워!"],["    인사는 됐어","    고맙단 말은 됐어"],["이것도 일의 일부니까","이것도 일이니까"],["본편 분기의 용도는 검토 보류.","direct의 0x058F 상태 비교와 0x0597 호출로 이어지는 별도 분기다. 실제 플레이에서 해당 상태로 진입하는 경로는 보류."]]:
    assert old in s, old
    s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
p=Path("work/build-events-batch01.py")
s=p.read_text(encoding="utf-8-sig")
old='text=intro+"\\n".join(out)+"\\n"+coverage'
new='text=intro+"\\n".join(out)+"\\n"+"## 추격전 전투 문구\n\n8번가 다리의 ‘싸운다’ 선택은 PS1의 진형 328, 329, 330을 호출한다. 일본판 Disc 1의 전투 편성에서 경비병 두 명 또는 세 명을 확인했다. 같은 Scene 82에 저장된 다음 진형 331의 츄스 탱크는 이 추격 분기에 포함되지 않는다.\n\n| Scene 82 위치 · 개체 또는 기술 ID | 진형 | 일본어 | 현행 한글 | 제안 | 근거 |\n|---|---|---|---|---|---|\n| enemy / 0 · 16 | 328·329·330 | 警備兵 | 경비병 | 경비병 | 리메이크 Resident_TxtRes.csv / $en_SecuritySoldier_Standard. 같은 신라 경비병과 일본어 표시명이 일치한다. |\n| ability / 0 · 272 | 328·329·330 | マシンガン | 머신건 | 머신건 | 리메이크 Resident_TxtRes.csv / $bt_SecuritySoldier_Shot. 같은 병종의 같은 일본어 기술명이다. |\n| ability / 1 · 273 | 328·329·330 | トンファー | `통파<D0>` | 톤파 | 앞 경비병전 Scene 75와 동일한 기술 ID다. [파이널판타지 XIV 공식 한국어 아이템 표기](https://guide.ff14.co.kr/lodestone/db/item/f57d085e316) |\n"+"\\n"+coverage'
assert old in s
p.write_text(s.replace(old,new,1),encoding="utf-8")

