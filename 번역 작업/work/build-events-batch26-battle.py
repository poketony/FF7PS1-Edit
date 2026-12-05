from pathlib import Path
import csv
import json
import re

work = Path("work")
ref = Path.cwd().parent / "Pipeline" / "원본자료" / "리메이크-리버스" / "Remake.csv"
with ref.open(encoding="utf-8-sig", newline="") as handle:
    refs = {row["id"]: row for row in csv.DictReader(handle)}

official = {
    "ハンドレッドガンナー": "$en_HundredGunner_Standard",
    "ヘリガンナー": "$en_HeliGunner_Standard",
    "副砲": "$bt_HundredGunner_SubCannon",
    "主砲": "$bt_HundredGunner_MainCannon",
    "波動砲": "$bt_HundredGunner_WaveCannon",
    "フライングドリル": "$bt_HeliGunner_FlyDrill",
    "ルーファウス": "$en_Rufus_Standard",
    "ダークネイション": "$en_DarkNation_Standard",
    "バリア": "$M_MAG_011_heal001",
    "マバリア": "$M_MAG_011_heal002",
    "サンダー": "$bt_DarkNation_Thunder",
}
proposals = {
    "ガラス割り": ("유리 깨기","전투 연출에 해당하는 능력명."),
    "副砲内隠し砲": ("부포 내장포","부포 속에 숨겨진 포라는 뜻을 읽기 쉬운 이름으로 옮겼다."),
    "副砲破壊": ("부포 파괴","깨진 현행 글자에서 부포 파괴 동작의 이름을 복원."),
    "サブ主砲": ("보조 주포","부포와는 별도 능력 ID에 저장되는 보조 주포."),
    "主砲破壊": ("주포 파괴","깨진 현행 글자에서 주포 파괴 동작의 이름을 복원."),
    "波動砲充填": ("파동포 충전","같은 전투의 파동포 명칭과 통일."),
    "AB砲": ("AB 포","현행 용어와 원래 영문 표지 AB를 유지."),
    "C砲": ("C 포","현행 용어와 원래 영문 표지 C를 유지."),
    "一斉射撃": ("일제 사격","Remake 같은 적의 $bt_HeliGunner_FullBrast는 一斉掃射. PS1의 射撃에 맞춰 ‘사격’."),
    "回転を始める": ("회전 시작","헬리 거너가 회전을 시작하는 타이밍의 짧은 이름."),
    "回転体当たり": ("회전 박치기","빠르게 회전하며 부딪치는 공격의 현행 이름."),
    "変形1(この字を見たらレポート)": ("변형1(이 문구가 보이면 보고)","내부 개발 표식. 적용 보류."),
    "波動砲エネルギー充填開始!": ("파동포 에너지 충전 시작!","헌드레드 거너의 충전 시작 메시지."),
    "波動砲エネルギー充填完了!": ("파동포 에너지 충전 완료!","시작 메시지와 같은 말 순서. 전투 상태가 완료로 바뀐다."),
    "神羅ヘリ": ("신라 헬기","Remake 020-TOWN8 $pv_town8_0490_0010_sh01_0의 같은 조직 기체 표기. 옥상에서 루퍼스가 붙잡는 헬기의 내부 이름."),
    "ショットガン": ("샷건","Remake Resident $bt_SecuritySoldier_ShotGun의 같은 무기 어휘. 리메이크에서 이 표기가 쓰이는 전투의 사용자는 경비병이다."),
    "かわす": ("피하기","회피 동작을 가리키는 내부 능력명."),
    "(この字を見たらレポート)": ("(이 문구가 보이면 보고)","내부 개발 표식. 적용 보류."),
    "かみつき": ("물어뜯기","리메이크의 같은 개가 쓰는 $bt_DarkNation_Bite는 かみつく. 원작은 명사형이고 게임 내 기술명은 같은 동작으로 판단."),
    "ルーファウス「クックックッ……」": ("루퍼스「큭큭큭……」","맞선 상대를 낮게 비웃는 소리. 다른 대사가 없는 세 번의 반복과 말끝 유지."),
    "ルーファウス「ク…… 今日の相手はここまで…だ…」": ("루퍼스「큭…… 오늘은 여기까지만 상대해 주마……」","상처를 입었는데도 자신이 대결을 그만둔다고 말하는 루퍼스. 말이 끊기는 호흡을 살린다."),
}
heading = """## 전투 · 헌드레드 거너, 헬리 거너, 루퍼스

원본 ELEOUT 0x0A50은 진형 460을 부른다. 원본 Disc 1 SCENE.BIN의 장면 115 첫 전투 설정에 후속 진형 0x01CD(461)가 들어 있다. 클라우드가 옥상에 남아 싸우는 전투는 BLIN70_3 0x045A의 진형 464다. [원본 전투 형식의 조사 기록](https://forums.qhimm.com/index.php?topic=8211.0)

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|---|"""
seen = set()
rows = []
for line in (work / "shinra-roof-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    if 1 not in row["discs"]:
        continue
    key = tuple(row[k] for k in ("scene","kind","slot","actor","script"))
    assert key not in seen, key
    seen.add(key)
    source = row["japanese"]
    if source in official:
        id_ = official[source]
        assert refs[id_]["jp_text"] == source, (source, id_)
        ko = refs[id_]["kr_text"]
        note = f"리메이크 Resident {id_}. 일본어 표시명을 대조했다."
    else:
        ko,note = proposals[source]
    if row["status"] == "debug_text":
        assert row["japanese_hex"] == row["patched_hex"]
        note += " 현행 바이트가 일본어 원본과 같다."
    elif row["status"] == "protected_latin":
        assert re.findall(r"[A-Z]+", source) == re.findall(r"[A-Z]+", ko)
    else:
        assert row["status"] == "editable", (key,row["status"])
    where = f"{row['scene']} · {row['kind']}/{row['slot']} · {row['entity_id']}"
    if row["actor"] is not None:
        where += f" · 화자 {row['actor']}, AI {row['script']}"
    fmt = lambda x: chr(96)+x+chr(96)
    rows.append("| "+" | ".join((where,", ".join(map(str,row["formations"])),fmt(source),fmt(row["korean"]),fmt(ko),note))+" |")
assert len(rows) == 33
(work / "events-batch-26-battle.md").write_text(heading + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
print(len(rows))
