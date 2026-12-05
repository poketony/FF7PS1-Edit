from pathlib import Path
import csv
import json

workspace = Path("work")
remake = Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스/Remake.csv")
with remake.open(encoding="utf-8-sig", newline="") as handle:
    refs = {row["id"]: row for row in csv.DictReader(handle)}

official = {
    "アプス": "$en_Aps_Standard",
    "下水津波": "$bt_Aps_Tsunami01",
    "サハギン": "$en_Sahagin_Standard",
    "シェザーシザー": "$en_Ceasar_Standard",
    "アワ": "$bt_Ceasar_Bubble",
    "ガードハウンド": "$en_GuardHound_Standard",
    "モノドライブ": "$en_MonoDrive_Standard",
    "スイーパー": "$en_Sweeper_Standard",
    "スモークショット": "$bt_Sweeper_Smokeshot",
    "ゴースト": "$en_Ghost_Standard",
    "クリプシェイ": "$en_Cripshay_Standard",
    "ディーングロウ": "$en_Deenglow_Standard",
    "エリゴル": "$en_Eligor_Standard",
    "モノアイレーザー": "$bt_Eligor_MonoeyeLaser01",
    "サイレス": "$bt_Eligor_Silence01",
    "スリプル": "$bt_Eligor_Sleep01",
}
notes = {
    "テイルアタック": ("테일 어택", "원작 가타카나 차용어를 살린 현행 표기. 같은 아프스 기술을 공식 한국어로 대조할 행은 확인되지 않았다."),
    "なめる": ("핥기", "아프스의 행동 자체를 나타내는 현행 기술명."),
    "モリ": ("작살", "사하긴의 무기. 원작은 일반적인 창을 뜻하는 槍가 아니라 물고기를 잡는 銛의 가타카나 표기."),
    "水鉄砲": ("물대포", "물을 뿜는 동작을 한국어에서 기술명으로 이해할 수 있게 옮김."),
    "こうらぼうぎょ": ("등껍질 방어", "등껍질을 이용한 방어임을 복원. 추정 번역."),
    "体当たり": ("몸통 박치기", "리메이크 Resident $bt_SampleH0512OPT_Bodyblow01_Normal은 다른 적의 기술. 공식 동작 명칭을 참고한 현행 번역."),
    "かみつき": ("물기", "가드 하운드의 원작 물어뜯는 동작. 현행 기술명 유지."),
    "触手": ("촉수", "가드 하운드의 원작 기술명. 리메이크 Resident $bt_DeepGroundCommander_Tentacle의 일본어와 같지만 사용 개체가 달라 동작명만 참고했다."),
    "ドリルドライブ": ("드릴 드라이브", "극초반 모노드라이브의 동일 기술명. 사용 개체와 기술 표기를 일관되게 맞춤."),
    "ファイア": ("파이어", "기존 마법 표기. 리메이크 전투의 같은 마법 일본어 명칭을 참고."),
    "マシンガン": ("머신건", "현행 표기 및 동일 일본어 무기명. 리메이크 Resident $bt_AirBuster_Machinegun07은 다른 적의 발사 동작."),
    "ダブルマシンガン": ("더블 머신건", "현행 표기. 리메이크 Resident $bt_ProudClod_DoubleMachinegun은 다른 적의 동작에 붙은 동일 장비명."),
    "敵発見!": ("적 발견!", "모노드라이브가 극초반 다른 진형에서도 표시하는 원작 메시지와 동일."),
    "警報!警報!": ("경보! 경보!", "모노드라이브의 의도적인 경보 반복. 극초반 진형과 통일."),
    "引っかく": ("할퀴기", "고스트가 긁는 동작. 현행 한국어로 표시된 깨진 문자열을 뜻에 맞게 복원."),
    "ドレイン": ("드레인", "흡수 계열의 현행 기술명. 공식 리메이크 Resident $bt_BrainPod_DrainHP는 변형명 라이프 드레인으로, 부분 용어만 참고했다."),
    "消える": ("사라지기", "고스트의 이탈 기술. 다시 나타나는 기술과 대칭을 맞추고 깨진 현행 문자열을 복원."),
    "現れる": ("나타나기", "고스트가 다시 모습을 드러낼 때. 사라지기와 같은 기술명 문형으로 복원."),
    "ハサミ": ("가위", "크립셰이의 가위 모양 무기를 뜻하는 현행 기술명 유지."),
    "タブルスパイク": ("더블 스파이크", "원작 문자열의 첫 글자는 탁점 없는 タ. 기술의 ダブル 계열 문맥과 현행 표기는 더블을 지지한다."),
    "ウイングカッター": ("윙 커터", "원작은 ウイング, 즉 날개. 현행 ‘윈드’와 뒤의 미해석 표기를 교정. 장면 99와 100의 같은 기술명."),
    "ブリザド": ("블리자드", "공식 마법 명칭. 리메이크 Resident $bt_Ghost_Blizzard에서 확인. 고스트용 행을 딘 글로우가 쓰는 철자 그대로의 마법명 근거로 참고."),
    "グラビデ": ("그라비데", "현행 명칭과 리메이크 Resident $menu_EnemyBookTipsText_EN2010_02_Deenglow_Subspecies의 일본어와 한국어 표기가 같다. 도감은 딘 글로우 계통의 아종 설명."),
    "剣攻撃": ("검 공격", "검을 쓰는 기본 기술. 현재 띄어쓰기만 다듬음."),
}
heading = """## 전투 · 하수도와 열차 무덤

디스크 1의 COLNE_B1/0x0536은 아프스 진형 386을 호출한다. COLNE_B1·COLNE_B3에 활성화된 일반 조우는 388–391이다. 열차 무덤 MDS7ST1·MDS7ST2의 활성 테이블은 각각 396–399·397–401과, 함께 저장된 별도 테이블 392–395다. 후자의 활성 설정은 확인했으며 실제 플레이에서 테이블을 선택하는 시점은 이 문서에서 확정하지 않았다. 몬스터나 기술이 장면 파일에 함께 들어 있어도 이 진형에 연결되는 행만 남겼다.

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|"""
rows=[]
seen=set()
covered=set()
for line in (workspace / "sewers-graveyard-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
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
        if japanese=="下水津波":
            note+=" 같은 공식 표기를 전후 방향 두 기술 슬롯에 쓰되 내부 ID는 각각 유지."
    else:
        proposal,note=notes[japanese]
    korean=row["korean"]
    assert row["discs"]==[1] and row["status"] in {"editable","review"}
    assert all(c not in proposal for c in ("<",">","|","\n"))
    covered.update(row["formations"])
    where=f"{row['scene']} · {row['kind']}/{row['slot']} · {row['entity_id']}"
    if row["actor"] is not None:
        where+=f" · 화자 {row['actor']}, AI {row['script']}"
    cells=[where,", ".join(map(str,row["formations"]))]
    cells.extend(chr(96)+c+chr(96) for c in (japanese,korean,proposal))
    cells.append(note)
    rows.append("| "+" | ".join(cells)+" |")
assert len(rows)==46 and len(covered)==15
(workspace/"events-batch-14-battle.md").write_text(heading+"\n"+"\n".join(rows)+"\n",encoding="utf-8")
print(len(rows))

