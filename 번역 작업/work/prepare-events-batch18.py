from pathlib import Path

w=Path("work")
f=w/"build-events-batch17.py"
source=f.read_text(encoding="utf-8").replace("events-batch-17","events-batch-18")
source=source.replace('rows={(name,row','data.update(json.loads((workspace/"events-extraction-shinra-upper.json").read_text(encoding="utf-8")))\nrows={(name,row')
source=source.replace('        assert key not in plans, key','        if section == "ELEOUT.DAT" and 35 <= int(sid) <= 39:\n            continue\n        assert key not in plans, key')
start=source.index("titles =")
end=source.index("stats=Counter()",start)
source=source[:start]+'''titles = {
    "BLINELE.DAT": "내부 엘리베이터 · 바레트의 사과와 정지 갈래",
    "BLINST_1.DAT": "비상계단 · 진입과 되돌아가기",
    "BLINST_2.DAT": "비상계단 · 오르는 동안의 대화와 보상",
    "BLINST_3.DAT": "비상계단 · 59층 도착 직전",
    "BLIN59.DAT": "59층 · 귀환 선택과 카드 키",
    "BLIN60_1.DAT": "60층 · 경비와 신호",
    "BLIN60_2.DAT": "60층 · 연결 통로",
    "ELEOUT.DAT": "외부 엘리베이터 · 층 선택과 카드 키 안내",
}
'''+source[end:]
start=source.index("expected =")
end=source.index("intro=",start)
source=source[:start]+'''expected = {key for key in rows if key[0] in titles and not (key[0]=="ELEOUT.DAT" and 35<=key[1]<=39)}
assert set(plans)==expected
assert len(expected)==104 and stats["ask"]==9
for a,b in ((3,5),(4,6),(5,7),(6,8)):
    first=plans["BLINELE.DAT",a][0]
    second=plans["BLINST_2.DAT",b][0]
    assert first.replace("↵ ", " ")==second.replace("↵ ", " ")
for sid in range(28,34):
    row=rows["ELEOUT.DAT",sid]
    expected_floors=[1,59,60,61,62,63,64,65,66,69]
    assert list(map(int,re.findall(r"\\d+",row["korean"])))==expected_floors
    assert list(map(int,re.findall(r"\\d+",row["japanese"])))==expected_floors
    assert plans["ELEOUT.DAT",sid][0]=="@"
    assert len(row["japanese"].splitlines()) == 10
assert plans["BLIN60_1.DAT",13][0].count("〇")==1
'''+source[end:]
source=source.replace("field=2069+len(plans)","field=2133+len(plans)")
(w/"build-events-batch18.py").write_text(source,encoding="utf-8")

source=(w/"build-events-batch17-battle.py").read_text(encoding="utf-8").replace("events-batch-17","events-batch-18")
start=source.index("official =")
end=source.index("heading =")
source=source[:start]+'''official = {
    "強化戦闘員":"$en_UnarmoredSoldier_Standard",
    "デジョンハンマ":"$en_DeJonHammer_Standard",
    "ソードダンス":"$en_SwordDance_Standard",
    "ノコギリ":"$bt_SwordDance_HeadAttack",
    "モススラッシャー":"$en_MothSlasher_Standard",
}
notes = {
    "マシンガン":("머신건","앞 구간과 같은 기본 공격명. 동일 일본어를 공식판 여러 적이 사용."),
    "タブルショット":("더블 샷","원작은 탁점 없는 タ. 같은 기술 ID의 앞선 번역 유지."),
    "強化戦闘員死亡":("강화 전투원 사망","사망 처리용 이름. 현행 바이트는 원본과 같으며 실제 화면에 표시되는지 확인할 때까지 반영 보류."),
    "ローラーダッシュ":("롤러 대시","리메이크 Resident $bt_ArmoredSoldier_Tackle에서 같은 기술명 확인. 사용하는 병종은 다르다."),
    "ローラースピン":("롤러 스핀","앞 장면 104에 나온 동일 기술의 표기와 일치."),
    "スケーティング":("스케이팅","현행과 직전 장면 동일 기술의 표기 유지."),
    "ゲージ":("게이지","데존 해머 전투에 함께 저장된 별도 개체명. 정규 적이 화면에 표시되는지는 별도 실기 검수 대상."),
    "ハンマーアタック":("해머 어택","현행 기술명."),
    "コンフュハンマー":("컨퓨 해머","혼란 계열의 가타카나 차용 명칭 및 현행 표기."),
    "いきなりハンマー":("갑자기 해머","동작명에 짧게 붙는 기습의 느낌과 기존 용어 유지."),
    "いきなり混乱":("갑자기 혼란","바로 앞 いきなり의 같은 번역과 일치."),
    "現れる":("나타나기","원작 반복 기술. 앞서 열차 무덤과 레노전에서 대조한 공통 번역."),
    "消える":("사라지기","원작 반복 기술. 앞서 대조한 공통 번역."),
    "空中ハンマー":("공중 해머","공중에 있을 때 쓰는 해머. 일반판과 구별."),
    "空中混乱ハンマー":("공중 혼란 해머","공중 해머와 혼란을 함께 나타내는 명칭. 원작 요소를 모두 유지하고 띄어쓰기 정리."),
    "空中いきなりハンマー":("공중 갑자기 해머","같은 기술의 공중 갈래."),
    "空中いきなり混乱":("공중 갑자기 혼란","같은 기술의 공중 갈래."),
    "(この字を見たらレポート)":("(이 문구가 보이면 보고)","개발 표식. 기둥 전투에 있는 비슷한 표식과 번역 문형을 맞췄다."),
    "体当たり":("몸통 박치기","기존 공통 기술명. 같은 일본어인 리메이크 기술은 다른 적의 기술이다."),
    "切りきざみ":("잘게 베기","소드 댄스의 여러 차례 베는 기술. 현행의 ‘자르기’를 전투 문맥에 맞췄다."),
    "ビンタ":("뺨 때리기","원작은 손바닥으로 뺨을 때리는 말. 현행 구어 ‘싸대기’를 기술명에 맞춰 정리."),
    "回転斬り":("회전 베기","리메이크 Resident $bt_MPraecoS_SpinSlash01과 같은 일본어의 일반 동작명. 사용하는 적은 다르다."),
    "口先アタック":("주둥이 어택","모스 슬래셔가 주둥이로 공격하는 기술. 현행 표기 유지."),
    "スピードスラッシュ":("스피드 슬래쉬","모스 슬래셔가 빠르게 베는 기술. 현행 가타카나 음역 유지."),
}
''' + source[end:]
start=source.index('heading = """')
end=source.index('rows=[]',start)
source=source[:start]+'''heading = """## 전투 · 내부 엘리베이터와 59·60층

내부 엘리베이터의 추가 조우 420·424·425·427·436, 59층 경비 422와 60층 실패 전투 423을 확인했다. 엘리베이터에서 다시 쓰는 416·417·419의 개체와 기술은 19편에 있다. 외부 엘리베이터의 460은 뒤의 탈출 전투에서 이어서 다룬다.

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|"""
''' + source[end:]
source=source.replace("shinra-lobby-battle","shinra-ascent-battle")
source=source.replace('    key=tuple(row[k]', '    if 460 in row["formations"]:\n        continue\n    key=tuple(row[k]')
source=source.replace("assert len(rows)==13 and covered==set(range(415,420))","assert len(rows)==32 and covered=={420,422,423,424,425,427,436}")
(w/"build-events-batch18-battle.py").write_text(source,encoding="utf-8")

