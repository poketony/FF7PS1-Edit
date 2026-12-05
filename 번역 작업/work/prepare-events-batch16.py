from pathlib import Path
import json

w=Path("work")
data=json.loads((w/"events-extraction-pillar-collapse.json").read_text(encoding="utf-8"))
rows={(m,r["string_id"]):r for m,rs in data.items() for r in rs}

p=w/"events-batch-16-elmyra-base.txt"
long=p.read_text(encoding="utf-8-sig")
long=long.replace("돌려주시길 바랍니다.↵ 오래 찾아다녔습니다","돌려주시겠습니까?↵ 오래 찾아다녔습니다")
long=long.replace("현행 말끝 반복을 줄이고 장소 이름을 살림.","회상하는 말끝을 달리하며 원작의 지명을 살림.")
long=long.replace("마지막 줄의 원문", "마지막 줄 원문")
long=long.replace("필요합니다만……","필요하지요……")
long=long.replace("필요하지요……","필요합니다만……") # Keep the formal appeal interrupted.
p.write_text(long,encoding="utf-8")
shared={}
for line in long.splitlines():
    if line and not line.startswith("["):
        sid,proposal,*notes=line.split("|")
        shared[int(sid)]=(proposal,notes)
short=["[EALIN_1]"]
for r in data["EALIN_1.DAT"]:
    sid=r["string_id"]
    if not 34<=sid<=96:
        continue
    if sid==96:
        short.append("96|@|마린을 맡긴 일행에게 엘미나가 남기는 당부. 94의 둘째·셋째 줄과 같은 문구. 죽지 말고 돌아오라는 말을 그대로 둔다.")
        continue
    source=rows["EALIN_12.DAT",sid+1]
    proposal,notes=shared[sid+1]
    check=r["japanese"]==source["japanese"]
    if not check:
        variants={
            34: ("엘미나↵「{AERITH} 얘기지?」","EALIN_12/35에는 원문 쉼표가 있고 여기는 없다. 두 장면에서 엘미나가 이유를 먼저 알아챈다."),
            37: ("{CLOUD}↵「여기서 데려갔다고?」","ここから에는 청이 엘미나의 집에서 데려갔다는 출발점의 의미가 있다. EALIN_12/38은 ここで."),
            38: ("엘미나↵「{AERITH}가 그러겠다고 한 일이야…」","마린을 지키는 거래에 에어리스가 내린 선택. 이 필드의 원문은 말줄임표가 하나다."),
            73: ("엘미나↵「당신이 그 애 아버지라고!?↵ 딸을 내버려 두고↵ 대체 뭘 한 거야!?」","다른 1층 맵과 달리 원본의 닫는 괄호가 여는 괄호와 짝을 이룬다. 어린 마린을 맡은 엘미나가 상대에게 따진다."),
        }
        assert sid in variants,(sid,r["japanese"],source["japanese"])
        proposal,note=variants[sid]
        notes=[note]
    elif sid==72:
        notes=["세 줄을 나누는 위치가 원본 두 맵에서 같다. 반복된 사과와 마린 이름을 유지."]
    if proposal=="@":
        p0=source["korean"]
        if r["korean"]!=p0:
            proposal=p0.replace(chr(10),"↵")
    short.append("|".join([str(sid),proposal,*notes]))
blocks=["\n".join(short),long.strip(),(w/"events-batch-16-elmyra-extras.txt").read_text(encoding="utf-8-sig").strip()]
(w/"events-batch-16.txt").write_text("\n".join(blocks)+"\n",encoding="utf-8")

source=(w/"build-events-batch15.py").read_text(encoding="utf-8").replace("events-batch-15","events-batch-16")
source=source.replace('rows={(name,row', 'data.update(json.loads((workspace/"events-extraction-elmyra-extra.json").read_text(encoding="utf-8")))\nrows={(name,row')
start=source.index("titles =")
end=source.index("stats=Counter()",start)
source=source[:start]+'''titles = {
    "EALIN_1.DAT": "에어리스의 집 1층 · 장면이 나뉘는 호출",
    "EALIN_12.DAT": "에어리스의 집 1층 · 회상을 잇는 호출",
    "MDS7ST3.DAT": "역 회상 · 남편을 기다리며",
    "MDS7ST32.DAT": "역 회상 · 어린 에어리스와 친어머니",
    "EALIN_2.DAT": "에어리스의 집 2층 · 마린과 바레트",
}
'''+source[end:]
start=source.index("earlier =")
end=source.index("intro=",start)
source=source[:start]+'''expected = {key for key in rows if (
    (key[0]=="EALIN_1.DAT" and 34<=key[1]<=96)
    or (key[0]=="EALIN_12.DAT" and 35<=key[1]<=96)
    or (key[0]=="EALIN_2.DAT" and key[1] in {*range(8,16),21})
    or (key[0]=="MDS7ST3.DAT" and key[1] in {20,21})
    or key[0]=="MDS7ST32.DAT"
)}
assert set(plans)==expected
assert len(expected)==119 and stats["ask"]==1
for key in expected:
    if key[0] in {"MDS7ST3.DAT","MDS7ST32.DAT"}:
        indent = lambda text: [len(line)-len(line.lstrip(" ")) for line in text.splitlines()]
        jp = rows[key]["japanese"]
        ko = plans[key][0].replace("↵",chr(10))
        assert indent(jp) == indent(ko), (key, indent(jp), indent(ko))


import csv
with (pipeline/"원본자료/리메이크-리버스/Remake.csv").open(encoding="utf-8-sig",newline="") as handle:
    official={r["id"]:r for r in csv.DictReader(handle)}

for sid, ident, index, actor in (
    (46,"$ev_slu5b_4110_0010_elm_0",4,"エルミナ"),
    (49,"$ev_slu5b_4110_0050_elm_0",2,"エルミナ"),
):
    key=("EALIN_12.DAT",sid)
    ko=plans[key][0].replace("↵",chr(10))
    jp=rows[key]["japanese"]
    i=index if sid==49 else index-1
    original=jp.split("{NEW}")[0].splitlines()[i].removeprefix(" ").removesuffix("」")
    translated=ko.split("{NEW}")[0].splitlines()[i].removeprefix(" ").removesuffix("」")
    assert official[ident]["jp_text"]==original and official[ident]["jp_actor"]==actor
    assert official[ident]["kr_text"]==translated
    print("exact line",key,ident,translated)

for sid, ident, layout, actor in (
    (53,"$ev_slu5b_4120_0030_art_0","","エアリス"),
    (62,"$ev_slu5b_4120_0120_tsu_0","<br>","ツォン"),
):
    key=("EALIN_12.DAT",sid)
    jp=rows[key]["japanese"]
    source=bytes.fromhex(rows[key]["japanese_hex"])
    assert "E7" in rows[key]["control_bytes"]
    # Allow only the decoded line-break code and its one-character column indent.
    assert bytes.fromhex("E7 3F") in source
    ko=plans[key][0].replace("↵",chr(10))
    def first_body(text, wrap):
        name,phrase=text.split("{NEW}")[0].split(chr(10),1)
        return phrase.removeprefix("「").removesuffix("」").replace(chr(10)+" ",wrap)
    assert first_body(jp,layout)==official[ident]["jp_text"] and official[ident]["jp_actor"]==actor
    korean_wrap = " " if sid == 53 else layout
    assert first_body(ko,korean_wrap)==official[ident]["kr_text"]
    print("exact page",key,ident,first_body(ko,korean_wrap))
''' +source[end:]
source=source.replace("field=1888+len(plans)","field=1950+len(plans)")
source=source.replace('battle=(workspace/"events-batch-16-battle.md").read_text(encoding="utf-8").rstrip()\n','').replace('+"\\n\\n"+battle+"\\n\\n"+coverage','+"\\n\\n"+coverage')
(w/"build-events-batch16.py").write_text(source,encoding="utf-8")

