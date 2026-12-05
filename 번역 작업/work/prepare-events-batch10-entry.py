from pathlib import Path
w=Path("work")
base=(w/"build-events-batch09.py").read_text(encoding="utf-8")
prefix=base[:base.index("titles={")].replace('"events-extraction-sector6.json").read_text(encoding="utf-8"))','"events-extraction-sector6.json").read_text(encoding="utf-8"))\ndata.update(json.loads((workspace/"events-extraction-wall-market.json").read_text(encoding="utf-8")))').replace("events-batch-09.txt","events-batch-10-entry.txt")
loop=base[base.index("stats=Counter()"):base.index("expected={")]
titles=r'''
titles={
    "MRKT3.DAT":"꿀벌의 집 앞 · 조니, 회원 확인, 에어리스의 기다림",
    "COLNE_1.DAT":"코르네오 저택 대문 · 변장 제안과 입장",
    "MKTINN.DAT":"여관 · 숙박과 자판기",
}
'''
end=r'''
expected={k for k in rows if k[0] in titles}
assert set(plans)==expected
assert len(expected)==72 and stats["ask"]==7
intro=(workspace/"events-batch-10-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-10-outro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=1182+len(plans),width=len(warns))
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+coverage+"\n"
(workspace/"events-batch-10-entry-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats)
print("WIDTH",*warns,sep="\n")
'''
(w/"build-events-batch10-entry.py").write_text(prefix+titles+loop+end,encoding="utf-8")

