from pathlib import Path
import csv,json,re
work=Path("work")
ref=Path.cwd().parent/"Pipeline/원본자료/리메이크-리버스/Remake.csv"
with ref.open(encoding="utf-8-sig",newline="") as f:
    refs={r["id"]:r for r in csv.DictReader(f)}
official=refs["$en_MotorBall_Standard"]
assert official["jp_text"]=="モーターボール"
proposals={
"ハイウェイ登場":("고속 도로 등장","登場을 가리키는 내부 능력명. Remake 공식 지명의 ‘고속 도로’를 따랐다. 실제 표시 여부 미확인."),
"デッドリーホイール":("데들리 휠","기존 표기를 유지. Remake Resident $bt_Eligor_RushAttackF01의 デッドリーラッシュ = 데들리 러시에서 접두어 표기를 대조했다. 동일 기술의 공식 한국어는 미확인."),
"ツインバーナー":("트윈 버너","현행의 대응 표기를 유지하고 뒤의 미해석 <D0>를 본문에 넣지 않았다. 동일 기술의 공식 한국어는 미확인."),
"変形1(この字を見たらレポート)":("변형1(이 문구가 보이면 보고)","개발용 보고 표식. 현행 바이트가 일본어와 같아 적용 보류."),
"ローリングファイア":("롤링 파이어","현행 음역 유지. 동일 기술의 공식 한국어는 미확인."),
"アームアタック":("암 어택","현행 음역 유지. 동일 기술의 공식 한국어는 미확인."),
"変形2(この字を見たらレポート)":("변형2(이 문구가 보이면 보고)","개발용 보고 표식. 현행 바이트가 일본어와 같아 적용 보류."),
"ハイウェイダミー":("고속 도로 더미","일본어와 현행 바이트가 같은 더미 동작명. 추출된 현행 한글의 깨진 읽기는 번역으로 취급하지 않는다. 적용 보류."),
}
heading='''## 전투 · 모터 볼

원본 BLACKBGB.DAT의 BATLE 0x033D는 70 00 D4 01, 진형 468을 부른다. 추격 종료 뒤 싸우는 적은 장면 117의 모터 볼이다. 여러 기술 슬롯에 같은 이름이 저장된 경우에도 각각의 슬롯을 남겼다.

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|
'''
rows=[]
seen=set()
for line in (work/"midgar-departure-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
    r=json.loads(line)
    if 1 not in r["discs"]:continue
    key=tuple(r[k] for k in ("scene","kind","slot","actor","script"))
    assert key not in seen
    seen.add(key)
    jp=r["japanese"]
    if jp=="モーターボール":
        ko=official["kr_text"];note="Remake Resident $en_MotorBall_Standard. 같은 적의 일본어 표시명과 공식 한국어 ‘모터 볼’을 직접 대조."
    else:ko,note=proposals[jp]
    if r["status"]=="debug_text":assert r["japanese_hex"]==r["patched_hex"]
    assert r["scene"]==117 and r["formations"]==[468]
    fmt=lambda s:chr(96)+s+chr(96)
    rows.append("| "+" | ".join([f"{r['scene']} · {r['kind']}/{r['slot']} · {r['entity_id']}","468",fmt(jp),fmt(r["korean"]),fmt(ko),note])+" |")
assert len(rows)==10
(work/"events-batch-27-battle.md").write_text(heading+"\n".join(rows)+"\n",encoding="utf-8")
print("battle rows",len(rows))
