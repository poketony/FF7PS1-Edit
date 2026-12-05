from pathlib import Path
w=Path("work")
base=(w/"build-events-batch07.py").read_text(encoding="utf-8")
a,b=base.index("data={}"),base.index("plans={}")
prefix=base[:a]+'''data=json.loads((workspace/"events-extraction-sector5-current.json").read_text(encoding="utf-8"))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
'''+base[b:base.index("titles={")]
prefix=prefix.replace("events-batch-07","events-batch-08").replace('sys.path.insert(0,str(pipeline))','sys.path.insert(0,str(pipeline/"tools"))')
prefix=prefix.replace('    kwin=Disc(k).file("INIT","WINDOW.BIN")[1]','''    kwin=Disc(k).file("INIT","WINDOW.BIN")[1]''')
loop=base[base.index("stats=Counter()"):base.index("assert set(rows)==set(plans)")]
titles=r'''
titles={
    "MDS5_3.DAT":"6번가 길목 · 밤을 보낸 뒤 에어리스와 재합류",
    "MDS5_1.DAT":"5번가 주민 · 파이프 앞과 월 마켓 안내",
    "MDS5_DK.DAT":"파이프 안 · 문신이 있는 남자",
    "MDS5_I.DAT":"아이템점 · 상인의 대사 변화",
    "MDS5_M.DAT":"마테리아점 · 장사와 냉동고",
    "MDS5_W.DAT":"무기점 · 무기 권유와 아이의 놀이",
    "EALS_1.DAT":"에어리스의 정원 · 획득물과 후속 방문 문구",
    "EALIN_1.DAT":"에어리스의 집 1층 · 첫 방문",
    "EALIN_12.DAT":"에어리스의 집 1층 · 별도 맵의 동일 장면",
    "EALIN_2.DAT":"에어리스의 집 2층 · 잠자리와 마린",
    "NIV_CL.DAT":"잠든 클라우드의 꿈 · 니블헤임의 집",
}
'''
end=r'''
late={
    "EALIN_1.DAT":set(range(34,97)),
    "EALIN_12.DAT":set(range(35,97)),
    "NIV_CL.DAT":set(range(13,47)),
}
remaining=set(rows)-set(plans)
assert remaining and all(sid in late.get(name,set()) for name,sid in remaining),remaining
assert all((name,sid) in remaining for name,ids in late.items() for sid in ids if (name,sid) in rows)
r=rows["NIV_CL.DAT",6]
assert r["japanese"]=="「本当に立派になってぇ」"
assert plans["NIV_CL.DAT",6][0]=="「정말로 늠름해졌어」"
assert ["Remake","080-SLU5B_TxtRes.csv","$ev_slu5b_1430_0010_clm_0","クラウドの母","정말로 늠름해졌어"] in r["exact_body_candidates"]["本当に立派になってぇ"] or any(x[0]=="Remake" and x[2]=="$ev_slu5b_1430_0010_clm_0" and x[4]=="정말로 늠름해졌어" for x in r["exact_body_candidates"]["本当に立派になってぇ"])
assert any(x[0]=="Rebirth" and x[2]=="$C1910_MAIN_1810_0800_00_clm" and x[4]=="정말로 늠름해졌어" for x in r["exact_body_candidates"]["本当に立派になってぇ"])
intro=(workspace/"events-batch-08-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-08-outro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=890+len(plans),width=len(warns),deferred=len(remaining))
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+coverage+"\n"
(workspace/"events-batch-08-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats,"remaining",Counter(name for name,sid in remaining))
print("WIDTH",*warns,sep="\n")
'''
(w/"build-events-batch08.py").write_text(prefix+titles+loop+end,encoding="utf-8")

