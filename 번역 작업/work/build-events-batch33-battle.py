from pathlib import Path
import json,csv,re
w=Path("work")
with Path("../Pipeline/원본자료/리메이크-리버스/Rebirth.csv").open(encoding="utf-8-sig",newline="") as f:
 refs={r["id"]:r for r in csv.DictReader(f)}
name=refs["$WORLD_MGV_01_0700_2300_00_msg"]
assert name["jp_text"].startswith("キュビルデュヌスは")
assert name["kr_text"].startswith("큐빌듀누스는")
proposals={
"スピードサウンド":("스피드 사운드","현행 음역 유지. 로컬 리메이크·리버스와 관련작 검색에서 동일 적의 정식 한국어를 확인하지 못해 잠정 표기로 둔다."),
"キュビルデュヌス":("큐빌듀누스","Rebirth Resident $WORLD_MGV_01_0700_2300_00_msg·2400. 같은 종의 일본어 명칭을 말하는 MAI의 설명에서 공식 큐빌듀누스를 확인. 현행 큐빌던스 교정."),
"ダブルブレイン":("더블 브레인","현행 음역 유지. 동일 적의 다른 공식 한국어 미확인."),
"ソニックアタック":("소닉 어택","현행 기술명 유지. 동일 기술의 공식 한국어 미확인."),
"ハリアー":("해리어","현행 음역 유지. 하리아 등으로 새로 고치지 않았다. 동일 기술의 공식 한국어 미확인."),
"へばりつき":("달라붙기","대상에 달라붙는 동작을 나타내는 현행 표현 유지."),
"吸収":("흡수","동작명으로 자연스러운 현행 표현. Remake Resident $status_0008_0006의 일반 용어 흡수와도 일치하나, 같은 기술의 대응 증거로 취급하지 않음."),
"にらみ":("노려보기","눈으로 노려보는 동작명. 현행 표현 유지."),
"チョコボだ!":("초코보다!","초코보를 발견하는 공용 AI 문구. 현재 회상에서 표시되는 경로는 확인되지 않아 저장 문구의 번역안으로만 남김."),
"チョコボをつかまえた。":("초코보를 잡았다.","포획을 알리는 공용 AI 문구. 현재 회상에서 표시되는 경로는 확인되지 않아 저장 문구의 번역안으로만 남김."),
}
heading="""## 전투 · 회상 산길의 조우표

원본 초기화가 선택하는 조우표 1에서 진형 580–585, 588–590, 596–598을 읽었다. 이에 속하는 장면은 145·146·147·149다. 같은 이름이 다른 장면이나 슬롯에 저장된 경우 각각 남겼다. 회상에서는 등장 시점이 다른 마테리아 키퍼를 리버스에 나온다는 이유로 이 구간에 넣지 않았다.

초코보 관련 네 행은 선택한 적의 공용 AI 안에 저장된 메시지다. 진형에 포함된 적을 추린 결과와 개별 조건문이 실제 실행되는지는 별개이므로, 이 네 행을 회상에서 발생하는 포획 사건이라고 단정하지 않았다.

| 장면 · 종류/슬롯 · 내부 ID · 화자/스크립트 | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|
"""
lines=[];seen=set();counts={}
for line in (w/"nibel-mountain-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines():
 r=json.loads(line)
 if 1 not in r["discs"]:continue
 key=tuple(r[k] for k in ("scene","kind","slot","actor","script"))
 assert key not in seen,key
 seen.add(key)
 jp=r["japanese"];ko,note=proposals[jp]
 assert set(r["formations"])<=set([580,581,582,583,584,585,588,589,590,596,597,598])
 assert r["scene"] in [145,146,147,149]
 assert re.findall(r"\{[^{}]*\}",jp)==re.findall(r"\{[^{}]*\}",ko)
 fmt=lambda t:chr(96)+t+chr(96)
 location=f'{r["scene"]} · {r["kind"]}/{r["slot"]} · {r["entity_id"]}'
 if r["actor"] is not None:location+=f' · actor {r["actor"]}/AI {r["script"]}'
 lines.append("| "+" | ".join([location,",".join(map(str,r["formations"])),fmt(jp),fmt(r["korean"]),fmt(ko),note])+" |")
 counts[r["kind"]]=counts.get(r["kind"],0)+1
assert len(lines)==23 and counts["enemy_message"]==4,counts
(w/"events-batch-33-battle.md").write_text(heading+"\n".join(lines)+"\n",encoding="utf-8")
print("BATTLE",len(lines),counts)
