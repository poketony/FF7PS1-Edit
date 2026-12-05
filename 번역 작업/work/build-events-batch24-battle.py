from collections import Counter
import csv
import json
import re
from pathlib import Path

root = Path("work")
reference = Path.cwd().parent / "Pipeline" / "원본자료" / "리메이크-리버스" / "Remake.csv"
with reference.open(encoding="utf-8-sig", newline="") as handle:
    refs = {row["id"]: row for row in csv.DictReader(handle)}

official = {
    "警告板": ("$en_WarningBoard_Standard", "같은 개체"),
    "モススラッシャー": ("$en_MothSlasher_Standard", "같은 개체"),
    "かまいたち": ("$bt_Soldier3rd_WhirlWind", "같은 솔저 3rd의 기술"),
    "ブレインポッド": ("$en_BrainPod_Standard", "같은 개체"),
    "ヴァギドポリス": ("$en_VagidPolice_Standard", "같은 개체"),
    "ゼネネ": ("$en_Zenene_Standard", "같은 개체"),
    "自爆": ("$bt_VagidPolice_Catch", "같은 바기드폴리스의 기술"),
    "プアゾシャワー": ("$bt_Zenene_PuwazoShower", "같은 제네네의 기술"),
    "ゲヘナガナー": ("$bt_Zenene_GehennaG", "같은 제네네의 기술. 현행의 끝부분 누락을 복구"),
    "怪しい息": ("$bt_SampleH0512_PoisonBreath01_roll", "같은 샘플 H0512의 기술"),
    "ファイア": ("$M_MAG_004_atk001", "같은 일본어 마법명. 현행 글리프 판독 오류를 바로잡음"),
    "ブリザド": ("$M_MAG_005_atk001", "같은 일본어 마법명"),
    "ブリザラ": ("$M_MAG_005_atk002", "같은 일본어 마법명"),
    "サンダラ": ("$M_MAG_006_atk002", "같은 일본어 마법명"),
    "スリプル": ("$M_MAG_009_atk001", "같은 일본어 마법명"),
}
notes = {
    "マシンガン": ("머신건", "개체명은 Remake Resident $en_ProtoMachinegun_Custom와 같다. 무기명은 기타 리메이크 전투에도 쓰이는 공통 기술명."),
    "レーザーキャノン": ("레이저 캐넌", "Remake Resident $en_1stRay_LaserCannon은 같은 일본어 개체명. 이 원작에서 개체 이름과 공격 이름이 같다."),
    "消える": ("사라지기", "기존 층에서 대조한 동일 내부 능력 이름. 현행 깨진 글리프를 바로잡았다."),
    "現れる": ("나타나기", "기존 층에서 대조한 동일 내부 능력 이름. 현행 깨진 글리프를 바로잡았다."),
    "マヒレーザー": ("마비 레이저", "효과와 광선 명칭을 함께 보존."),
    "警報!警報!": ("경보! 경보!", "경고판의 실제 전투 메시지. 원문 반복의 경보음 같은 리듬을 보존."),
    "直ちに退去して下さい!!": ("즉시 퇴거하십시오!!", "경고판의 전투 메시지. 시설에서 나가라는 명령과 느낌표를 보존."),
    "ソルジャー:3RD ": ("솔저:3RD ", "Remake Resident $en_Soldier3rd_Standard의 병종은 같다. 일본어의 식별자 표기가 달라 PS1의 콜론·3RD와 뒤 공백을 보존."),
    "剣切り": ("검으로 베기", "어떤 무기를 쓰는지 알 수 있는 원문 기술명."),
    "口先アタック": ("주둥이 어택", "20편과 같은 모스 슬래셔 기술."),
    "スピードスラッシュ": ("스피드 슬래쉬", "20편과 같은 모스 슬래셔 기술."),
    "体当たり": ("몸통 박치기", "Remake $bt_SampleH0512OPT_Bodyblow01_Normal과 기술명 일치. 브레인 포드의 것도 원작에서 같은 이름을 쓴다."),
    "廃棄汚染": ("폐기물 오염", "브레인 포드 기술. 리메이크의 같은 적에게 有毒廃棄物가 있으나 용어가 달라 직접 대입하지 않았다."),
    "針": ("침", "바기드폴리스의 PS1 기술. 리메이크의 針地獄은 이름과 범위가 다르다."),
    "キバ": ("엄니", "제네네의 PS1 기술. 리메이크의 넥 바이트와 이름이 다르다."),
    "サンプル:H0512": ("샘플: H0512", "리메이크 Resident $en_H0512Sample_Standard의 같은 보스. 공식 일본어는 전각 콜론과 전각 식별자이므로 문자 일치로 계산하지 않았다. 공식 한국어 명칭을 참조하고 H0512를 그대로 보존."),
    "サンプル:H0512-OPT ": ("샘플: H0512-OPT ", "PS1에서 샘플이 붙는다. Remake Resident $en_H0512SampleOPT_Adlut은 샘플이 없으므로 원본의 접두어·H0512-OPT·뒤 공백을 보존."),
    "カギヅメ": ("갈고리 발톱", "리메이크의 ひっかく 답습 대신 PS1의 발톱을 뜻하는 명사형 보존."),
    "復活魔法": ("부활 마법", "PS1 동반 개체를 되살리는 동작명. 원본의 마법 명칭을 보존."),
    "命令": ("명령", "서로 다른 두 원본 기술 ID에 같은 이름."),
    "回転アタック": ("회전 어택", "서로 다른 세 원본 기술 ID에 같은 이름. 리메이크의 돌진 표기는 다른 문구."),
}
heading = """## 전투 · 경고판, 실험체, 샘플 H0512

디스크 1의 BLIN67_1·3과 BLIN68_1·2의 조우표 및 스크립트의 전투 호출을 대조했다. 432·433의 경고판, 437–443의 솔저와 모스 슬래셔, 448–450의 실험체는 조건에 따라 이 층에서 만날 수 있다. 진형 436은 20편과 같은 모스 슬래셔다. 보스는 BLIN68_2의 0x064F에 적힌 진형 456이다. BLIN671B·BLIN673B의 444–447은 제노바를 뒤따르는 이후 구간에서 다룬다.

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|---|"""
result = []
seen = set()
coverage = set()
for line in (root / "shinra-lab-battle" / "scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    if 1 not in row["discs"]:
        continue
    key = tuple(row[k] for k in ("scene","kind","slot","actor","script","japanese","korean"))
    assert key not in seen, key
    seen.add(key)
    source = row["japanese"]
    if source in official:
        id_, description = official[source]
        ref = refs[id_]
        assert ref["jp_text"] == source, (source, id_)
        proposal = ref["kr_text"]
        note = f"리메이크 {ref['file']} {id_}. {description}."
    else:
        proposal, note = notes[source]
    assert re.findall(r"[A-Z][A-Z0-9-]+|3RD", source) == re.findall(r"[A-Z][A-Z0-9-]+|3RD", proposal)
    assert len(source)-len(source.rstrip(" ")) == len(proposal)-len(proposal.rstrip(" "))
    assert row["status"] in {"editable", "protected_latin"}, (key, row["status"])
    if row["status"] == "protected_latin":
        assert row["kind"] == "enemy"
        note += " 로마자 보호 항목. 한글 이름과 별개로 식별자 글리프 및 인코딩을 적용 전에 확인."
    coverage.update(row["formations"])
    where = f"{row['scene']} · {row['kind']}/{row['slot']} · {row['entity_id']}"
    if row["actor"] is not None:
        where += f" · 화자 {row['actor']}, AI {row['script']}"
    cells = [where, ", ".join(map(str, row["formations"]))]
    for value in (source, row["korean"], proposal):
        cells.append(chr(96) + value + chr(96))
    result.append("| " + " | ".join([*cells,note]) + " |")

assert len(result) == 53 and coverage == {432,433,437,438,439,440,441,442,443,448,449,450,456}
(root / "events-batch-24-battle.md").write_text(heading + "\n" + "\n".join(result) + "\n", encoding="utf-8")
print(len(result), sorted(coverage))
