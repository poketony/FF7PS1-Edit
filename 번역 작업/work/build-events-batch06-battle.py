from pathlib import Path
import csv
import json
import re
from collections import Counter

work=Path("work")
reference=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/text/Reference/Remake.csv")
with reference.open(encoding="utf-8-sig",newline="") as src:
    modern={r["id"]:r for r in csv.DictReader(src)}
official={
    "特殊戦闘員":"$en_CombatSoldier_Senior",
    "ブラッドテイスト":"$en_GuardHound_BloodTaste",
    "プロトマシンガン":"$en_ProtoMachinegun_Standard",
    "スモッグファクト":"$en_SmogFact_Standard",
    "エアバスター":"$en_AirBuster_Standard",
    "波動":"$bt_CombatSoldier_Wave",
    "ビッグボンバー":"$bt_AirBuster_BigBomb01",
}
other={
    "ハンドクロウ":("핸드 크로","특수 전투원의 갈고리 공격. 현재 기술명 유지."),
    "マシンガンビーム":("머신건 빔","특수 전투원의 원작 기술명을 유지."),
    "かみつき":("물기","블러드 테이스트의 동작 이름. 현재 표기 유지."),
    "ドレイン触手":("드레인 촉수","블러드 테이스트의 흡수 공격. 드레인 표기 유지."),
    "マシンガン":("머신건","동일 일본어의 Remake $bt_AirBuster_Machinegun07은 사용 기체가 다르다. 무기의 보통명사 표기 참고."),
    "パンチ":("펀치","스모그 팩트의 타격. 현재 용어 유지."),
    "有害スモッグ":("유독 스모그","스모그 팩트의 유해 연기. 서로 다른 두 슬롯의 표기 동일."),
    "後方マシンガン":("후방 머신건","뒤쪽 상대에게 쓰는 총격. Remake의 머신건과 일본어 수식 범위가 다름."),
    "はかい":("파괴","1번 엔티티 AI 3번 엔트리에서 918과 919 호출. 원본 명칭 제안, 화면 노출 확인."),
    "体当たり":("몸통 박치기","에어 버스터 반격 AI에서 호출. Remake $bt_SampleH0512OPT_Bodyblow01_Normal은 다른 몬스터의 동작 명칭 기준으로 참고."),
    "エナジーボール":("에너지 볼","에어 버스터 2단계 공격. Remake $bt_Reno_EnergyBall은 레노의 기술이므로 표기만 참고."),
    "プログラム1 起動":("프로그램 1 기동","기체 상태 표시의 건조한 보고. 현행 AI 분기 바이트 대조 후 반영."),
    "ビッグボンバーの弾が切れた":("빅 봄버 탄약 소진","기체의 탄약 소진 표시. 메시지 바로 뒤의 분기 72를 원본에서 확인. 현행에는 같은 위치에 FF가 있어 반영 보류."),
    "プログラム2 起動":("프로그램 2 기동","빅 봄버를 소진한 뒤의 기체 상태. 현행 AI 분기 바이트 대조 후 반영."),
    "ターン機能がこわれた":("회전 기능 고장","행동 차례가 아니라 공격을 받은 쪽으로 돌아서는 장치. 뒤를 향하는 반격 문맥."),
    "反撃":("반격","현재 전투 UI 표기 유지."),
}
q=chr(96)
stats=Counter()
found=set()
coverage=set()
table=[]
for line in (work/"reactor5-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    row=json.loads(line)
    if 1 not in row["discs"]:
        continue
    scene,kind,slot,actor,script=(row[k] for k in ("scene","kind","slot","actor","script"))
    key=(scene,kind,slot,actor,script)
    assert key not in found
    found.add(key)
    status=row["status"]
    jp,ko=row["japanese"],row["korean"]
    if status=="debug_text":
        proposal="—"
        note="원문의 보고 요청이 붙은 개발용 이름. 동작 ID는 AI에서 호출되며 전투 명칭 노출은 미확인. 슬롯 원본을 보존."
    elif jp in official:
        identifier=official[jp]
        r=modern[identifier]
        assert r["jp_text"]==jp
        proposal=r["kr_text"]
        note=f'Remake {r["file"]} / {identifier}. 같은 전투 대상 또는 기술의 일본어 완전 일치.'
    else:
        proposal,note=other[jp]
    assert re.findall(r"\{[^{}]*\}",jp)==re.findall(r"\{[^{}]*\}",proposal),key
    formations=row["formations"]
    coverage.update(formations)
    slot_label=f"AI {actor}/{script}/{slot}" if actor is not None else f"{kind}/{slot}"
    stats[status]+=1
    cells=[f"{scene} · {slot_label} · {row['entity_id']}",", ".join(map(str,formations)),f"{q}{jp}{q}",f"{q}{ko}{q}",f"{q}{proposal}{q}",note]
    assert not any("|" in cell for cell in cells),key
    table.append("| "+" | ".join(cells)+" |")
assert coverage==set(range(344,360))|{364}
assert len(table)==55 and stats["debug_text"]==2 and stats["different_script"]==3,stats
intro=(work/"events-batch-06-battle-intro.md").read_text(encoding="utf-8-sig").rstrip()
(work/"events-batch-06-battle.md").write_text(intro+"\n"+"\n".join(table)+"\n",encoding="utf-8")
print("Battle",len(table),stats)


