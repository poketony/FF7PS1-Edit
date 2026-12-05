
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline))
from common.disc import Disc,image_path
from font.psx_pages import read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text

data=json.loads(Path("work/events-extraction-batch01.json").read_text(encoding="utf-8"))
stats=Counter()
plans={}
section=None
for line in Path("work/events-batch-01.txt").read_text(encoding="utf-8-sig").splitlines():
    if line.startswith("["):
        section=line[1:-1]+".DAT"
    elif line.strip():
        n,*columns=line.split("|")
        plans[section,int(n)]=columns
assert set(plans)=={(n,r["string_id"]) for n,rows in data.items() for r in rows}

font=read_glyph_source(pipeline/"Work/Font-Dialogue")
with image_path(pipeline.parent/"OriginalROM-JP",1).open("rb") as j, image_path(pipeline.parent/"OriginalROM",1).open("rb") as k:
    jwin=Disc(j).file("INIT","WINDOW.BIN")[1]
    kwin=Disc(k).file("INIT","WINDOW.BIN")[1]
    metrics=native_fonts(kwin)[0]
    native=field_edits.native_codes(kwin,jwin,font)[0]
for rune in "『』「」!?、, .:〜…":
    try:
        native.setdefault(rune,ff7text.encode(rune,True,True)[:-1])
    except ValueError:
        pass
offsets={}
base=0
for label,*_,size in NATIVE_BANKS:
    offsets[b"" if label=="base" else bytes.fromhex(label)]=base
    base+=size
widths=dict(zip(font[0],font[2],strict=True))
for c,raw in native.items():
    if raw[:-1] in offsets:
        widths[c]=ff7text.charWidth(offsets[raw[:-1]]+raw[-1],False,metrics)
def width(text):
    text=text.replace("{CLOUD}","클라우드").replace("{BARRET}","바레트")
    lines=re.sub(r"\{[A-Z ]+\}","",text).split("\n")
    return max(sum(widths.get(c,12) for c in line) for line in lines)
def tokens(t):
    return re.findall(r"\{[^{}]*\}|\n|[〇△☐✕]",t.replace("{NEW}\n","{NEW}"))
def code(text):
    text=re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),text)
    return chr(96)+text.replace("\n","↵")+chr(96)
order=[
("MD8_2.DAT","꽃 한 송이"),
("MD8_3.DAT","8번가 행인과 아발란치의 글"),
("MD8BRDG.DAT","신라군 추격과 열차로 뛰어드는 장면"),
("CARGOIN.DAT","막차 화물칸에서 재회"),
]
out=[]
warns=[]
for n,title in order:
    out.append(f"## {title} · {n}\n\n| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |\n|---|---|---|---|---|---|\n")
    table=[]
    for r in data[n]:
        sid=r["string_id"]
        ko,why,*checks=plans[n,sid]
        ko=ko.replace("↵","\n")
        jp=r["japanese"]
        assert tokens(jp)==tokens(ko),(n,sid,tokens(jp),tokens(ko))
        assert r["original_latin"]==re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r"\{[^{}]*\}","",ko)),(n,sid,"Latin")
        if r["ask"]:
            for call in r["ask"]:
                raw=bytes.fromhex(call["bytes"])
                assert raw[0]==0x48 and raw[3]==sid,(n,sid,call)
                old,new=jp.split("\n"),ko.split("\n")
                for i in range(raw[4],raw[5]+1):
                    assert re.match(r" *",old[i])[0]==re.match(r" *",new[i])[0]=="    ",(n,sid,i)
            checks.append("ASK "+", ".join(q["bytes"] for q in r["ask"])+".")
            stats["ask_rows"]+=1
        if ko==r["korean"]:
            stats["keep"]+=1
        elif n=="CARGOIN.DAT" and sid==31:
            stats["pending"]+=1
        else:
            stats["edit"]+=1
        if r["patched_windows"]:
            compatible=min(w["width"] for w in r["patched_windows"])
            proposed=width(ko)
            current=width(r["korean"])
            if proposed>compatible-16 and proposed>current:
                warns.append((n,sid,proposed,compatible,current))
                checks.append(f"창 폭 확인. 기본 이름 기준 {proposed}px / 현행 창 {compatible}px.")
        if r["unmapped_korean_glyphs"] and (n,sid) not in (("CARGOIN.DAT",21),("CARGOIN.DAT",22),("MD8BRDG.DAT",7)):
            checks.append("현행 글리프 일부 미판독.")
        status=code(" ".join(r["control_bytes"])) if r["control_bytes"] else "—"
        checked=status+(" · "+" ".join(checks) if checks else "")
        location=" · ".join(q["opcode"]+" "+q["script_offset"] for q in r["original_references"])
        table.append("| "+" | ".join([f"**{sid}** · {location}",code(jp),code(r["korean"]),code(ko),why,checked])+" |")
    out[-1]+="\n".join(table)+"\n"

intro="""# PS1 파이널 판타지 VII 원작 이벤트 번역

이번 범위는 **Disc 1 8번가 꽃 장수부터 막차 화물칸 재회까지**다. 직전의 바레트 집결 지시는 [1번 마황로와 8번가 도입 초안](02-1번-마황로-번역-초안.md)에 있다. 아래의 현행 한글은 원본을 변경하지 않고 'Opening-Translation-Test' PPF를 읽어 확인했다. 위치는 일본판 원본의 맵과 문자열 ID, 이벤트 상대 주소다.

- '↵'는 줄바꿈, '␠'는 행 시작의 공백 한 칸이다. '{NEW}↵'는 페이지 전환의 추출 표기다. 'EA'·'EB'는 사용자 지정 이름, 'FE DC'는 버튼 입력 대기다.
- 꽃 장수의 '花売り'는 이름을 아직 밝히지 않으므로 프로젝트의 ‘꽃 파는 소녀’를 유지한다. 리메이크 문구는 ‘꽃을 파는 여자’다. 마황로에서 제시를 구한 사건은 양쪽에 있다. PS1에서는 화물칸에서 말로 감사하고, 리메이크에서는 8번가에서 회복 마테리아를 건넨다.
- 화폐 'ギル'은 이 구간의 기존 PS1 한글 ‘길’을 유지했다. 리메이크 'Resident_TxtRes.csv / $Item_gil'의 UI는 'GIL'이다. 이번 꽃값 문장 자체는 두 판본에서 일치하지 않고, 기존 PS1 월 마켓 대사도 ‘1길’을 쓴다. 메뉴와 대사를 한꺼번에 대조할 때 판본 표기를 다시 확인할 수 있다.

"""
coverage=f"""## 검증과 진행 범위

- 새로 대조한 스크립트 참조는 **{len(plans)}행**이다. 현행 유지 {stats["keep"]}행, 교정 제안 {stats["edit"]}행, 재생 경로 확인 보류 {stats["pending"]}행이다. 이 가운데 선택지 {stats["ask_rows"]}행은 원본 'ASK' 바이트, 선택지 번호와 들여쓰기를 대조했다. 같은 장면의 대사 본문에서 글자 단위 일치가 확인된 행은 없다. 아이템 ‘포션’에는 정확히 같은 공식 아이템명을 썼다.
- 이전 초안의 필드 83행과 이번 57행을 합해 Disc 1 도입부 **필드 140행**을 대조했다. 다음 구간은 막차 일반 객차의 첫 귀환 장면과 7번가 슬럼이다. 'TIN_1.DAT'를 뒤의 5번 마황로 작전에서도 사용하므로 각 호출이 어느 작전에 속하는지 구분한다.
- 전체 작업의 기준은 3장 디스크의 원작 이벤트와 선택지다. 원작 스크립트 참조가 달린 색인 행 23,818개에는 디스크별 사본과 툴이 잡은 참조가 함께 있다. 이 숫자는 실제로 번역할 고유 이벤트 수가 아니다. 본편 진행, 분기, 반복 및 후반에 다시 쓰이는 맵을 갈라 확인한다. 기존 교정이 있는 장면도 원문·현행 한글 대조 뒤 검수 범위로 집계한다.
"""
text=intro+"\n".join(out)+"\n"+Path("work/events-batch01-battle.md").read_text(encoding="utf-8")+"\n"+coverage
text=re.sub(r"'([^'\n]+)'",lambda m:chr(96)+m.group(1)+chr(96),text)
Path("work/events-batch-01-review.md").write_text(text,encoding="utf-8")
print(stats)
print("WIDTH",*warns,sep="\n")

