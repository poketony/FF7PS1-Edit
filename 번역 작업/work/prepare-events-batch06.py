from pathlib import Path
w=Path("work")
original=(w/"build-events-batch05.py").read_text(encoding="utf-8")
header=original.split("titles={",1)[0]
header=header.replace('("train-sector7","fifth-train","tunnels-reactor5","tunnels-sector4","sector4-approach")','("fifth-reactor",)').replace("events-batch-05","events-batch-06")
shared=original[original.index("stats=Counter()"):original.index("intro=(workspace/")]
shared=shared.replace('    if (not out or out[-1][0]!=name):',"""    section=(name,2 if name=="SMKIN_5.DAT" and sid>=100 else 1)
    if not out or out[-1][0]!=section:""")
shared=shared.replace('out.append((name,[f"## {titles[name]} · {name}","",','out.append((section,[f"## {titles[section]} · {name}","",')
shared=shared.replace('            assert (name,sid)==("MDS7ST3.DAT",11),(name,sid,positions)\n            checks.append("원본과 현행 ASK가 모두 01–02이며, 원본 마지막 페이지에서 들여쓴 두 선택지는 0부터 세면 2–3번 줄이다. 원본 배치와 바이트를 유지하고 실제 커서 위치 확인.")','            raise AssertionError((name,sid,positions))')
tail=r'''
areas={name for name,_ in titles}
assert areas==set(data)
deferred={
    ("NVMKIN1.DAT",147),("NVMKIN1.DAT",148),("NVMKIN1.DAT",149),
    *(("SMKIN_5.DAT",sid) for sid in (*range(77,88),89,91)),
}
assert set(rows)==set(plans)|deferred and not set(plans)&deferred
official_row=rows["NVMKIN1.DAT",142]
assert official_row["exact_body_candidates"]["パパ……"]==[["Rebirth","8700-NIBLE_TxtRes.csv","$C1910_MAIN_7700_0100_00_tif","ティファ","아빠……"]]
assert official_row["korean"].endswith("「아빠……」")
assert plans["NVMKIN1.DAT",142][0]=="@"
assert plans["SOUTHMK2.DAT",43][0].count("{WAIT 30}")==1
assert len(warns)==sum(1 for line in out for row in line[1] if "창 경계 확인." in row)
intro=(workspace/"events-batch-06-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-06-outro.md").read_text(encoding="utf-8-sig")
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=644+len(plans),width=len(warns))
battle=(workspace/"events-batch-06-battle.md").read_text(encoding="utf-8").rstrip()
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+battle+"\n\n"+coverage
(workspace/"events-batch-06-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats)
print("WIDTH",*warns,sep="\n")
'''
titles=r'''
titles={
    ("SMKIN_2.DAT",1):"나선 터널에서 들어선 첫 구역",
    ("SMKIN_3.DAT",1):"마황로 내부 통행로",
    ("SMKIN_4.DAT",1):"펌프장 진입로와 세이브",
    ("SMKIN_5.DAT",1):"마황로 펌프장",
    ("NVMKIN1.DAT",1):"니블 마황로의 회상",
    ("SMKIN_5.DAT",2):"회상 후 폭탄 설치",
    ("SMKIN_1.DAT",1):"탈출 통제실과 동시 버튼",
    ("SOUTHMK1.DAT",1):"마황로 바깥의 포위",
    ("SOUTHMK2.DAT",1):"프레지던트 신라, 에어 버스터, 추락",
}
'''
(w/"build-events-batch06.py").write_text(header+titles+shared+tail,encoding="utf-8")

