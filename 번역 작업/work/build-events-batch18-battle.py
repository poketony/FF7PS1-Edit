from pathlib import Path
import csv
import json

workspace = Path("work")
remake = Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스/Remake.csv")
with remake.open(encoding="utf-8-sig", newline="") as handle:
    refs = {row["id"]: row for row in csv.DictReader(handle)}

official = {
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
    "ビンタ":("싸대기","손바닥으로 때리는 장난스러운 기술 이름. Remake $bt_Aps_TailAttack의 ‘꼬리 싸대기’도 같은 어휘."),
    "回転斬り":("회전 베기","리메이크 Resident $bt_MPraecoS_SpinSlash01과 같은 일본어의 일반 동작명. 사용하는 적은 다르다."),
    "口先アタック":("주둥이 어택","모스 슬래셔가 주둥이로 공격하는 기술. 현행 표기 유지."),
    "スピードスラッシュ":("스피드 슬래쉬","모스 슬래셔가 빠르게 베는 기술. 현행 가타카나 음역 유지."),
}
heading = """## 전투 · 내부 엘리베이터와 59·60층

내부 엘리베이터의 추가 조우 420·424·425·427·436, 59층 경비 422와 60층 실패 전투 423을 확인했다. 엘리베이터에서 다시 쓰는 416·417·419의 개체와 기술은 19편에 있다. 외부 엘리베이터의 460은 뒤의 탈출 전투에서 이어서 다룬다.

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|"""
rows=[]
seen=set()
covered=set()
for line in (workspace / "shinra-ascent-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    row=json.loads(line)
    if 1 not in row['discs']:
        continue
    if 460 in row["formations"]:
        continue
    key=tuple(row[k] for k in ("scene","kind","slot","actor","script","japanese","korean"))
    assert key not in seen
    seen.add(key)
    japanese=row["japanese"]
    if japanese in official:
        identifier=official[japanese]
        match=refs[identifier]
        assert match["jp_text"] == japanese
        proposal=match["kr_text"]
        note=f"리메이크 {match['file']} {identifier}. 같은 개체 또는 해당 개체가 사용하는 기술명을 직접 대조했다."

    else:
        proposal,note=notes[japanese]
    korean=row["korean"]
    assert row["discs"]==[1] and row["status"] in {"editable","debug_text"}
    if row["status"] == "debug_text":
        assert row["japanese_hex"] == row["patched_hex"]
        note += " 현행 바이트는 원본 일본어와 같다. 화면 노출이 확인될 때까지 반영 보류."
    assert all(c not in proposal for c in ("<",">","|","\n"))
    covered.update(row["formations"])
    where=f"{row['scene']} · {row['kind']}/{row['slot']} · {row['entity_id']}"
    if row["actor"] is not None:
        where+=f" · 화자 {row['actor']}, AI {row['script']}"
    cells=[where,", ".join(map(str,row["formations"]))]
    cells.extend(chr(96)+c+chr(96) for c in (japanese,korean,proposal))
    cells.append(note)
    rows.append("| "+" | ".join(cells)+" |")
assert len(rows)==32 and covered=={420,422,423,424,425,427,436}
(workspace/"events-batch-18-battle.md").write_text(heading+"\n"+"\n".join(rows)+"\n",encoding="utf-8")
print(len(rows))

