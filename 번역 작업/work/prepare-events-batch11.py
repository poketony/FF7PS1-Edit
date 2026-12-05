from pathlib import Path
w=Path("work")
base=(w/"build-events-batch10-entry.py").read_text(encoding="utf-8")
prefix=base[:base.index("titles={")].replace("events-batch-10-entry.txt","events-batch-11.txt")
loop=base[base.index("stats=Counter()"):base.index("expected={")]
loop=loop.replace('    assert ko\n    out[-1][1].append("| "+" | ".join([f"**{sid}** · {location}",code(jp),code(prev),code(ko),note,control])+" |")', '''    assert ko or (name,sid,jp,prev)==("MKT_MENS.DAT",54,"","")
    format_cell=lambda t:code(t) if t else "—"
    out[-1][1].append("| "+" | ".join([f"**{sid}** · {location}",format_cell(jp),format_cell(prev),format_cell(ko),note,control])+" |")''')
titles=r'''
titles={
    "MKT_S1.DAT":"옷가게 · 주문과 갈아입기",
    "MKTPB.DAT":"주점 · 드레스 원단 주문과 향수 답례",
    "MKT_MENS.DAT":"남남남 · 스쿼트와 가발 갈래",
    "MKT_S2.DAT":"정식집 · 식사와 쿠폰",
    "MKT_S3.DAT":"약국 · 약품 교환",
    "MKT_M.DAT":"마테리아점 · 여관 자판기와 티아라",
    "MKT_IA.DAT":"도구점 · 기계 조사와 후반 장비",
    "MKT_W.DAT":"무기점 · 배터리와 후반 매물",
    "MRKT4.DAT":"플레이트가 잘린 곳 · 와이어를 타기 전",
}
'''
end=r'''
expected={key for key in rows if key[0] in titles}
assert set(plans)==expected
assert len(expected)==254 and stats["ask"]==15
assert rows["MKT_MENS.DAT",24]["control_bytes"]==["E7","E7","E8","E7"]
p=plans["MKT_MENS.DAT",24][0]
assert re.findall("[☐✕〇]",p)==list("☐✕〇☐✕〇")
assert plans["MKT_MENS.DAT",34][0].count("{NUM}")==2
assert rows["MKT_MENS.DAT",54]["japanese"]==""
intro=(workspace/"events-batch-11-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-11-outro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=1254+len(plans),width=len(warns))
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+coverage+"\n"
(workspace/"events-batch-11-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats)
print("WIDTH",*warns,sep="\n")
'''
(w/"build-events-batch11.py").write_text(prefix+titles+loop+end,encoding="utf-8")
parts=[]
for name in ("dress","shops","accessories"):
    p=w/f"events-batch-11-{name}.txt"
    parts.append(p.read_text(encoding="utf-8-sig").rstrip())
s="\n".join(parts)
for old,new in {
    "아들과 아버지의 반박":"자녀와 아버지의 반박",
    "빛깔은":"광택은",
    "형님이 되기까지 단련한 자만이":"형님의 경지에 오른 자만이",
    "兄貴を極めた를 ‘형님을 이긴다’로 오역하지 않는다.":"兄貴を極めた는 선배의 경지에 이른다는 식의 과장이다.",
    "빈 표시 호출. 원문 공백을 남긴다.":"0x045C의 타이머 특수 창이 0x0464에서 부르는 빈 원문. 횟수 대사로 채우지 않는다.",
    "정해진 승리 보상을 직접 약속대로 건넨다.":"승리 보상을 약속대로 건넨다.",
}.items():
    assert old in s,old
    s=s.replace(old,new)
(w/"events-batch-11.txt").write_text(s+"\n",encoding="utf-8")

