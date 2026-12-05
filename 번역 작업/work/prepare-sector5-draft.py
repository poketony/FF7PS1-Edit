from pathlib import Path
import json
w=Path("work")
extracted=json.loads((w/"events-extraction-sector5-current.json").read_text(encoding="utf-8"))
def polish(s, replacements):
    for old,new in replacements.items():
        assert old in s,old
        s=s.replace(old,new)
    return s
first=polish((w/"events-batch-08-sector5.txt").read_text(encoding="utf-8-sig"),{
    "동행에게 공을 돌린다":"동행에게 공을 돌린다",
    "다른 지도와 같은 공식 지역명.":"Remake Resident $level_locationtitle_jp_080_040에서도 확인한 공식 지역명.",
    "빌딩 표기의 띄어쓰기 교정.":"Remake Resident $level_locationtitle_jp_140_010의 신라 빌딩 표기.",
    "다른 지역":"다른 지역",
} if False else {
    "다른 지도와 같은 공식 지역명.":"Remake Resident $level_locationtitle_jp_080_040에서도 확인한 공식 지역명.",
    "빌딩 표기의 띄어쓰기 교정.":"Remake Resident $level_locationtitle_jp_140_010의 신라 빌딩 표기.",
})
house=polish((w/"events-batch-08-house.txt").read_text(encoding="utf-8-sig"),{
    "……많이 지쳤나 봐.↵ 몸이 영 말을 안 듣네":"……너, 그 뭐랄까.↵ 많이 지친 것 같은데",
    "답답할 때 너를 이끌어 주는":"너를 척척 이끌어 주는",
    "딱 맞을 것 같더라":"딱 맞을 것 같은데",
    "『연애해라』라는 권유보다 아들의 도시 생활을 걱정하는 어머니다.":"아들의 도시 생활을 염려해 곁에서 돌봐 줄 사람을 떠올린다.",
})
plan=house.split("[EALIN_2]",1)[0].split("[EALIN_1]",1)[1].strip().splitlines()
existing1={r["string_id"]:r for r in extracted["EALIN_1.DAT"]}
existing12={r["string_id"]:r for r in extracted["EALIN_12.DAT"]}
differences={
    14:"원본 EALIN_1/14보다 いいねえ의 끝 소리가 길다.",
    29:"다른 1층 맵의 しかし가 여기서는 だが로 바뀐다. 문장의 뜻과 말끝은 공유.",
    30:"다른 1층 맵과 비교해 言いにくいんだけど 뒤 말줄임표가 한 개 더 있다.",
}
variant=["[EALIN_12]"]
for line in plan:
    old,p,n,*spec=line.split("|")
    old=int(old)
    if old in (0,97):
        continue
    sid=old+1 if old in (32,33) else old
    a,b=existing1[old],existing12[sid]
    note=n
    if a["japanese"]!=b["japanese"]:
        if sid==11:
            note+=" 이 맵의 본문 낫표는 원래 닫히지 않는다."
            p=p.replace("애인이냐고?」","애인이냐고?")
        elif sid==25:
            note+=" 원본 遅く의 표기 차이는 번역에 영향을 주지 않는다."
        else:
            note+=" "+differences[sid]
    if p=="@" and a["korean"]!=b["korean"]:
        p=a["korean"].replace("\n","↵")
    assert a["control_bytes"]==b["control_bytes"],sid
    assert spec==[],(sid,spec)
    variant.append(f"{sid}|{p}|{note}")
draft=first.rstrip()+"\n"+house.replace("[EALIN_2]","\n".join(variant)+"\n[EALIN_2]",1)
(w/"events-batch-08.txt").write_text(draft,encoding="utf-8")

