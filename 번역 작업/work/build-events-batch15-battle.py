from pathlib import Path
import csv
import json

workspace = Path("work")
remake = Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스/Remake.csv")
with remake.open(encoding="utf-8-sig", newline="") as handle:
    refs = {row["id"]: row for row in csv.DictReader(handle)}

official = {
    "空中兵":"$en_AeroSoldier_Standard",
    "プロペラ":"$bt_AeroSoldier_Propeller",
    "ピラミッド":"$bt_Reno_Pyramid",
}
notes = {
    "キック":("킥","현행 기술명. 발로 가격하는 공중병의 원작 기술."),
    "変形1(この字を見たらレポート)":("변형1(이 문구가 보이면 보고)","표시되면 보고하라는 개발 중 표식. 원문 번호·괄호를 유지하고 실제 노출은 확인 대상으로 둔다."),
    "プロペラソード":("프로펠러 소드","공중병이 변형된 뒤 쓰는 기술명. 일본어 차용어를 이어 쓰는 현행 명칭."),
    "ソードラッシュ":("소드 러시","ラッシュ의 장음 없는 표기와 현행에서 따로 쓰던 두 낱말을 살렸다."),
    "タークス:レノ":("턱스:레노","원작의 조직과 개인 이름을 가르는 콜론을 포함. 리메이크 030-SLUM7 $ev_slum7_8010_0200_ren_0과 $ev_slum7_8030_0010_ren_0에서 각 공식 한국어 확인."),
    "ハンドロッド":("핸드 로드","전투 슬롯 내 읽을 수 없는 현행 문자열을 가타카나 원문으로 복원한 임시안."),
    "ピラミッド解除":("피라미드 해제","같은 피라미드 기술이 사라지는 동작. 세 개 슬롯은 별도 내부 ID를 유지한다."),
    "電磁ロッド":("전기 삼단봉","현행 용어. 리메이크 표에도 PS1 기술과 정확히 대응하는 행을 확인하지 못했다."),
    "(この字を見たらレポート)":("(이 문구가 보이면 보고)","정상 플레이에 표시되면 보고하라는 개발 표식. 실제 노출 여부 미확인."),
    "現れる":("나타나기","열차 무덤 고스트의 같은 원문 동작 표기를 이어 썼다. 레노 전투의 별도 기술 슬롯."),
    "消える":("사라지기","열차 무덤 고스트의 같은 원문 동작 표기를 이어 썼다. 나타나기와 문형을 맞춤."),
    "レノ「こわせるものなら こわしてみろ、と」":("레노「부술 수 있으면 부숴 보라고」","피라미드를 깨 보라며 사람을 도발한다. 같은 동사의 반복과 말끝 と를 유지."),
    "レノ「そろそろ時間だぞ、と」":("레노「슬슬 시간이 됐다고」","시간을 보고 떠나는 레노의 건조한 어조. 말끝 と를 유지."),
}
heading = """## 전투 · 공중병과 레노

디스크 1 PILLAR_1의 일반 조우 404–407, PILLAR_2의 404–408을 원본 활성 테이블에서 확인했다. PILLAR_3/0x08B7이 직접 호출하는 진형 412의 레노, 피라미드, 전투 중 두 메시지를 포함한다. 피라미드의 복수 슬롯과 소멸 기술은 각각의 원본 ID를 유지했다.

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|"""
rows=[]
seen=set()
covered=set()
for line in (workspace / "pillar-collapse-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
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
        if japanese=="ピラミッド" and row["kind"]=="enemy":
            note="원작에서 레노의 피라미드가 별도 대상 슬롯을 갖는다. 같은 말의 공식 기술 한국어 표기를 공유한다. 리메이크 Resident $bt_Reno_Pyramid."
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
assert len(rows)==29 and covered=={404,405,406,407,408,412}
(workspace/"events-batch-15-battle.md").write_text(heading+"\n"+"\n".join(rows)+"\n",encoding="utf-8")
print(len(rows))

