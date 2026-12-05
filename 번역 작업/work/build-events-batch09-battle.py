from pathlib import Path
import csv,json
w=Path("work")
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스/Remake.csv")
with p.open(encoding="utf-8-sig",newline="") as f:
 refs={r["id"]:r for r in csv.DictReader(f)}
official={
 "ホウルイーター":"$en_WholeEater_Standard",
 "ヘルハウス":"$en_HellHouse_Standard",
 "カマ":"$bt_WholeEater_Scythe",
 "ヘルボンバー":"$bt_HellHouse_B_atkMissile01",
 "ヘルプレス":"$bt_HellHouse_B_atkJumpPress01",
}
notes={
 "射出":("사출","헬 하우스에서 몸체나 부품을 쏘아내는 동작. 현재 전투명 표기 유지."),
 "自滅ドロップ":("자멸 드롭","헬 하우스의 원작 기술명. 두 슬롯은 서로 다른 내부 기술 ID로 남긴다."),
 "体当たり":("몸통 박치기","Remake $bt_SampleH0512OPT_Bodyblow01_Normal은 다른 적의 이름이므로 동작 표기만 참고."),
 "クレージーアタック":("크레이지 어택","원문 외래어를 보존하는 현재 표기."),
}
intro="""## 전투 · 6번가 통로

디스크 1 MDS6_1에서 쓰는 진형 380–383을 원본 조우 테이블에서 확인했다. 헬 하우스는 PS1에서 길을 지나며 만나는 조우 적이다. 리메이크에서는 코르네오 콜로세움의 보스로 옮겨졌다. 아래는 각각의 노출 위치가 달라도 같은 적 또는 같은 동작 명칭의 일본어를 대조한 결과다. [스퀘어 에닉스 월 마켓과 코르네오 콜로세움 소개](https://www.square-enix-games.com/en_US/news/final-fantasy-vii-remake-screenshots-wall-market-honeybee-inn)

| 장면 · 종류/슬롯 · 내부 ID | 진형 | 일본어 | 현재 한글 | 번역안 | 근거 |
|---|---|---|---|---|---|"""
q=chr(96)
covered=set()
table=[]
for r in map(json.loads,(w/"sector6-battle/scene-lines.jsonl").read_text(encoding="utf-8").splitlines()):
 if 1 not in r["discs"]:
  continue
 j,k=r["japanese"],r["korean"]
 if j in official:
  identifier=official[j]
  match=refs[identifier]
  assert match["jp_text"]==j
  p=match["kr_text"]
  n=f'Remake {match["file"]} / {identifier}. 같은 적 또는 기술의 일본어 완전 일치.'
 else:
  p,n=notes[j]
 assert r["scene"]==95 and r["status"]=="editable"
 covered.update(r["formations"])
 cells=[f"95 · {r['kind']}/{r['slot']} · {r['entity_id']}",", ".join(map(str,r["formations"])),q+j+q,q+k+q,q+p+q,n]
 table.append("| "+" | ".join(cells)+" |")
assert len(table)==11 and covered==set(range(380,384))
(w/"events-batch-09-battle.md").write_text(intro+"\n"+"\n".join(table)+"\n",encoding="utf-8")

