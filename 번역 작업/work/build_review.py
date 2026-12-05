
from pathlib import Path
from collections import Counter
import csv,json,re,struct

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
opening=pipeline/"Work/Opening-Review"
def read_jsonl(path):
    with path.open(encoding="utf-8-sig") as src:
        return [json.loads(line) for line in src]
fr={(r["field"],r["string_id"]):r for r in read_jsonl(opening/"field/field-lines.jsonl") if 1 in r["discs"]}
br=read_jsonl(opening/"battle/scene-lines.jsonl")
audit=json.loads(Path("work/audited.json").read_text(encoding="utf-8"))
def read_map(path):
    section=None
    for l in path.read_text(encoding="utf-8-sig").splitlines():
        if l.startswith("[") and l.endswith("]"):
            section=l[1:-1]
        elif l.strip():
            k, *v=l.split("|")
            yield section,int(k),v
plans={(s+".DAT",i):p for s,i,p in read_map(Path("work/field-draft.txt"))}
battle={(s,i):p for s,i,p in read_map(Path("work/battle-draft.txt"))}
def code_tokens(t):
    t=t.replace("{NEW}\n","{NEW}")
    return re.findall(r"\{[^{}]*\}|\n|[〇△☐✕]", t)
def fmt(txt):
    if txt is None:
        return "—"
    if not txt.strip():
        txt="␠"*len(txt) if txt else "(빈 문자열)"
    else:
        txt=re.sub(r"^ +",lambda m:"␠"*len(m.group()),txt).replace("\n","↵").replace("|","\\|")
    return chr(96)+txt+chr(96)

exact={}
with (pipeline/"text/Reference/Remake.csv").open(encoding="utf-8-sig",newline="") as f:
    for r in csv.DictReader(f):
        if r["file"]=="Resident_TxtRes.csv":
            exact[r["id"]]=r
def assert_exact(jp,ko,id):
    r=exact[id]
    assert (jp,ko)==(r["jp_text"],r["kr_text"]),(id,jp,ko,r["jp_text"],r["kr_text"])
for item in [("ポーション","포션","$item_potion"),("フェニックスの尾","피닉스의 꼬리","$item_phenxtal")]:
    assert_exact(*item)
with (pipeline/"Work/Font-Dialogue/glyphs.csv").open(encoding="utf-8-sig",newline="") as f:
    widths={r["character"]:int(r["advance"]) for r in csv.DictReader(f)}
fallback={" ":6, "「":12,"」":12, "『":12, "』":12, "✕":12, "【":12, "】":12}
names={"{CLOUD}":"클라우드","{BARRET}":"바레트"}
def line_widths(t):
    t=t.replace("{NEW}","")
    for name,ko in names.items():
        t=t.replace(name,ko)
    t=re.sub(r"\{[^{}]*\}","",t)
    return [sum(fallback.get(c,widths.get(c,12)) for c in line) for line in t.splitlines()]
def width_warning(n,r,proposal):
    if not proposal.strip():
        return ""
    maxwidth=max(line_widths(proposal),default=0)
    candidates=[]
    for ref in r["original_references"]:
        at=int(ref["script_offset"],16)
        window=ref["window"]
        if window is None:
            continue
        nearby=[(int(a,16),struct.unpack("<hhhh",bytes.fromhex(x)[2:])[2])
                for a,c,x,_ in audit[n]["script"]
                if at-16<=int(a,16)<at and c in {"wsizw","wsize"} and bytes.fromhex(x)[1]==window]
        if nearby:
            candidates.append(nearby[-1][1])
    if not candidates:
        return ""
    smallest=min(candidates)
    if maxwidth > smallest-16:
        return f"기본 이름 기준 추정 {maxwidth}px / 원본 창 {smallest}px. 여백·자동 줄바꿈 구동 확인."
    return ""
titles={
"MD1STIN.DAT":"1번가역 승강장과 출발",
"MD1_1.DAT":"1번가역에서 통성명",
"MD1_2.DAT":"1번가 연결 구역",
"NRTHMK.DAT":"마황로 바깥 다리와 웨지",
"NMKIN_1.DAT":"마황로 진입과 잠금 해제",
"ELEVTR1.DAT":"승강기",
"NMKIN_2.DAT":"승강기 아래 연결 통로",
"NMKIN_3.DAT":"사다리와 제시 구조",
"NMKIN_4.DAT":"노심 앞 세이브 포인트",
"NMKIN_5.DAT":"폭탄 설치와 보스 전후",
"MD8_4.DAT":"폭발 뒤 탈출 통로",
"MD8_1.DAT":"8번가 지상과 집결 지시",
}
excluded={(n,4) for n in ("ELEVTR1.DAT","NMKIN_2.DAT","NMKIN_3.DAT","NMKIN_4.DAT","NMKIN_5.DAT")}
excluded.update({("NMKIN_5.DAT",i) for i in range(101,110)})
need={key for key,r in fr.items() if r["original_references"]}-excluded
assert set(plans)==need,(need-set(plans),set(plans)-need)
assert all(fr[key]["original_latin"]==[] for key in plans)
sections=[]
field_changes=Counter()
section_lines=Counter()
warnings=[]
for n,title in titles.items():
    rows=[]
    for (name,i),p in plans.items():
        if name!=n:
            continue
        r=fr[name,i]
        reference=audit[name]["rows"][str(i)]
        assert reference["japanese_hex"] == r["japanese_hex"]
        assert reference["original_references"] == r["original_references"]
        assert not r["unmapped_korean_glyphs"],(name,i)
        proposal,why,*checks=p
        keep_bytes=proposal=="@original"
        if keep_bytes:
            proposal=r["japanese"]
        proposal=proposal.replace("↵","\n")
        assert code_tokens(r["japanese"])==code_tokens(proposal),(name,i,code_tokens(r["japanese"]),code_tokens(proposal))
        field_changes["byte" if keep_bytes else "keep" if r["korean"]==proposal else "edit"]+=1
        section_lines[name]+=1
        ref=" · ".join(f"{q['opcode']} {q['script_offset']}" for q in r["original_references"])
        fail="" if name=="MD8_1.DAT" or (name,i) in {("NMKIN_1.DAT",62),("NMKIN_1.DAT",63),("ELEVTR1.DAT",46),("NMKIN_5.DAT",89)} else width_warning(name,r,proposal)
        if fail:
            warnings.append((name,i,fail))
            checks.append(fail)
        controls=" ".join(reference["control_bytes"]) or "—"
        keep_suffix=" (원본 바이트 유지)" if keep_bytes else ""
        cells=[f"**{i}** · {ref}",fmt(r["japanese"]),fmt(r["korean"]),fmt(proposal)+keep_suffix,why,controls," ".join(checks) or "—"]
        rows.append("| "+" | ".join(cells)+" |")
    sections.append(f"### {title} · {n}\n\n| ID · 원본 스크립트 | 일본어 | 현재 한글 | 한국어 초안 | 번역 판단 | 제어 바이트 순서 | 확인할 점 |\n|---|---|---|---|---|---|---|\n"+"\n".join(rows))
battle_sections=[]
bcounts=Counter()
exact_ids=Counter()
for sc in range(75,82):
    rows=[]
    for r in br:
        idx,kind,i,entity,actor,script=(r[k] for k in ("scene","kind","slot","entity_id","actor","script"))
        if idx!=sc:
            continue
        group=kind if kind!="enemy_message" else "boss" if sc==81 else "monodrive"
        p=battle[group,i if kind=="enemy_message" else entity]
        txt,match,why,*checks=p
        if kind=="ability" and entity==272 and sc in (75,76):
            match="$bt_SecuritySoldier_Shot"
        if match:
            assert_exact(r["japanese"],txt,match)
            exact_ids[match]+=1
            why+=f" 리메이크 Resident_TxtRes.csv / {match} 그대로."
        if txt=="@debug":
            txt=None
            bcounts["debug"]+=1
        else:
            bcounts["same" if txt==r["korean"] else "edit"]+=1
            assert code_tokens(r["japanese"])==code_tokens(txt),(sc,kind,i)
        loc=f"{kind}/{i}" + (f"/{actor}/{script}" if actor is not None else "")
        formations="·".join(map(str,r["formations"]))
        variables=" ".join(re.findall(r"\{CHAR [^{}]*\}",r["japanese"])) or "—"
        cells=[f"{fmt(loc)} · {entity}",formations,fmt(r["japanese"]),fmt(r["korean"]),fmt(txt),why,fmt(variables) if variables!="—" else variables," ".join(checks) or "—"]
        rows.append("| "+" | ".join(cells)+" |")
    battle_sections.append(f"### Scene {sc}\n\n| 종류·슬롯·액터·스크립트 / 개체·기술 ID | 진형 ID | 일본어 | 현재 한글 | 한국어 초안 | 번역 판단 | 이름 코드 순서 | 확인할 점 |\n|---|---|---|---|---|---|---|---|\n"+"\n".join(rows))
route="""# 파이널 판타지 VII 인터내셔널 1번 마황로와 8번가 도입 번역 초안

플레이 범위는 Disc 1 열차 도착부터 폭발 뒤 **8번가 지상에서 바레트가 집결 지시를 내리고 일행이 흩어지는 장면**까지다. 진행 경로는 승강장 → 역 → 1번가 → 마황로 앞 다리 → 마황로와 승강기 → 노심과 보스 → 제시 구조·복귀 → 탈출 통로 → 8번가 지상이다. 다음 맵 'MD8_2.DAT'의 꽃 장수 대화와 구매 선택지는 [작품 맥락과 번역 기준](01-작품-맥락과-번역-기준.md)에서 대조했다.

## 원작 위치와 제어 문자

- **대사 위치**는 Disc 1의 맵 파일과 'string_id', 'original_references'의 이벤트 섹션 상대 주소다. 전투는 'BATTLE/SCENE.BIN'의 **10진 scene 번호**와 종류·슬롯으로 찾는다. 'enemy_message'는 액터와 스크립트 번호도 표시했다. 같은 원문 참조가 Disc 2·3의 원본 파일에도 있다.
- **현행 한글**은 'Pipeline/Work/Opening-Review/field/field-lines.jsonl' 및 'battle/scene-lines.jsonl'에서 Disc 1의 참조 행을 읽었다. 필드 원문과 위치는 'Text-Review/field-lines.jsonl' 및 일본판 원본에서 다시 확인했다.
- **표기**는 '↵'가 원본 줄바꿈, '␠'가 문자열 앞이나 공백 전용 슬롯의 한 칸이다. '{NEW}↵'의 줄 표시에는 페이지 뒤의 추출기 표시용 개행이 들어 있다. 'E8' 뒤에 별도의 'E7'을 더하지 않는다. 'EA'는 '{CLOUD}', 'EB'는 '{BARRET}', 'EC'는 '{TIFA}', 'FE D5' 및 'FE D9'는 보라색·흰색, 'F9'는 '✕'이다. '{CHAR 00 00}' 및 '{CHAR 00 01}'은 전투의 이름 삽입이다. 'FF' 종료 바이트는 문자열 표 밖의 공통 구조다.
- **선택지·대기·영문**은 초안 경로의 'ASK' 원본 참조와 표시 문자열 내부 대기 토큰, 번역할 원래 영어 문구가 각각 0건이다. 지도·전투 스크립트의 'WAIT', 10분 타이머, 이름 입력 창, 카메라와 전투 호출은 원본대로 취급한다. 다음 맵의 꽃 구매 선택지와 리메이크의 타이머 선택은 초안 범위 밖이다.
- **폭**은 인접한 원본 창 크기와 한글 글리프 전진폭을 비교했다. 앞서 여백이 빠듯해 보였던 4행과 8번가 첫 장면은 'WINDOW.BIN'의 글자별 전진폭을 사용해 다시 계산했다. 기본 이름에서 모두 16px 이상 남는다. 길게 입력한 이름과 실제 렌더링은 구동 검수 항목이다.

## 필드 초안

함께 쓰는 5번 마황로 분기 'ELEVTR1.DAT / 4', 'NMKIN_2–5.DAT / 4' 및 'NMKIN_5.DAT / 101–109'는 초안 범위 밖이다. 'MD1STIN.DAT / 29'에는 신라 병사의 일본어 문구가 남아 있다. 일본판 스크립트에는 참조가 없고, 이전 한글판의 제작진 안내 호출도 현행 추출에서 제거된 상태다.
"""
fight="""## 전투 초안

'MD1STIN.DAT / 0x04C6'의 고정 진형 **300**에는 경비병 두 명이 나온다. 경비병의 별도 전투 메시지는 없으며, 적 표시명과 기술명은 아래에 있다. 랜덤 조우 **301–323**도 지나가는 맵에서 쓰는 진형만 포함했다. 'NMKIN_5.DAT / 0x063D'의 고정 진형 **324**가 가드 스콜피온전이다. 같은 scene에 들어 있는 진형 325–327은 이 경로의 조우표에 없다. 81번의 꼬리 경고는 별도 메시지로 저장되며, 'enemy_message / 3'은 조건절, '4'는 귀결이다. [PS1 일본어 장면 채록](https://www.yinza.com/Fandom/Script/JP/01.html)

같은 경비병의 ‘머신건’과 스위퍼가 쓰는 ‘머신건’은 한국어는 같아도 현대판과의 대응 근거가 각각 다르다.
"""
stats=f"""## 검증 범위

- 필드 {len(plans)}행의 원본 위치와 일본어, 줄·페이지·색·이름·버튼 토큰의 순서를 대조했다. 일반 문구와 지명은 {field_changes["keep"]}행 유지, {field_changes["edit"]}행 교정 제안, 타이머 공백 슬롯 {field_changes["byte"]}행은 원작 바이트 유지로 표시했다.
- 전투 {len(br)}행의 진형과 위치를 반영했다. 한국어 {bcounts["same"]}행 유지, {bcounts["edit"]}행 교정 제안, 디버그 {bcounts["debug"]}행은 번역 대상에서 제외했다. 리메이크의 일본어·한국어가 함께 일치하는 전투 표기 {sum(exact_ids.values())}행은 공식 행 {len(exact_ids)}개와 대조했다. 아이템명 2종은 별도 대조했다. 대사 본문은 정식 문구를 그대로 채택할 정도로 일치한 행이 없었다.
- 게임 구동 검수 항목은 표에 표시했다. 특히 'NMKIN_5.DAT / 82–83'의 무기명 경고와 끊긴 응답, 보스 'enemy_message / 3–6'의 메시지 연결, 길게 입력한 이름을 확인할 수 있다.
"""
joined=route+"\n"+"\n\n".join(sections)+"\n\n"+fight+"\n"+"\n\n".join(battle_sections)+"\n\n"+stats
final=re.sub(r"'([^'\n]+)'",lambda m:chr(96)+m.group(1)+chr(96),joined)
Path("work/02-review.md").write_text(final,encoding="utf-8")
print("FIELD",len(plans),field_changes,section_lines)
print("BATTLE",len(br),bcounts,"official",sum(exact_ids.values()),exact_ids)
print("WIDTH WARNINGS",len(warnings),*warnings,sep="\n")

