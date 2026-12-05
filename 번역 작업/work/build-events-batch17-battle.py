from pathlib import Path
import csv
import json

workspace = Path("work")
remake = Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스/Remake.csv")
with remake.open(encoding="utf-8-sig", newline="") as handle:
    refs = {row["id"]: row for row in csv.DictReader(handle)}

official = {
    "擲弾兵":"$en_GrenadeSoldier_Standard",
    "強化戦闘員":"$en_UnarmoredSoldier_Standard",
}
notes = {
    "マシンガン":("머신건","앞 구간 동일 기본 공격명. 같은 철자는 리메이크 Resident $bt_AirBuster_Machinegun07 등 여러 개체에 사용."),
    "手榴弾":("수류탄","척탄병이 던지는 무기. 의미가 같은 현행 표준 기술명을 유지."),
    "タブルショット":("더블 샷","원작은 탁점 없는 タ. 연사 동작과 현행 한글에 맞춰 더블 샷 유지."),
    "強化戦闘員死亡":("강화 전투원 사망","원본과 현행 바이트가 같으며 한국어 글꼴로 읽으면 깨지게 보인다. 사망 처리용 이름으로 실제 화면 노출 확인 전까지 반영 보류."),
    "ローラーダッシュ":("롤러 대시","공식 리메이크 Resident $bt_ArmoredSoldier_Tackle에 같은 일본어. 원작의 강화 전투원과 리메이크에서 무장한 사용 개체의 차이를 감안해 동작 명칭으로 채택."),
    "ローラースピン":("롤러 스핀","앞 기술과 같은 원작 외래어 명명. 현행 기술명."),
    "スケーティング":("스케이팅","롤러로 이동하는 기술. 원작 가타카나와 현행 명칭 유지."),
}
heading = """## 전투 · 신라 빌딩 입구와 로비

디스크 1 BLIN1/0x1F40의 척탄병 전투는 진형 415다. 신라 빌딩 외부와 1–3층 로비의 활성 조우 테이블을 모으면 진형 416–419다. 신라 빌딩 엘리베이터 갈래가 이 진형의 일부를 다시 사용한다.

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|"""
rows=[]
seen=set()
covered=set()
for line in (workspace / "shinra-lobby-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    row=json.loads(line)
    if 1 not in row['discs']:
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
assert len(rows)==13 and covered==set(range(415,420))
(workspace/"events-batch-17-battle.md").write_text(heading+"\n"+"\n".join(rows)+"\n",encoding="utf-8")
print(len(rows))

