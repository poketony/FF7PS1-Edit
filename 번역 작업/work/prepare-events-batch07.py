from pathlib import Path
w=Path("work")
old=(w/"build-events-batch05.py").read_text(encoding="utf-8")
prefix=old[:old.index("titles={")].replace('("train-sector7","fifth-train","tunnels-reactor5","tunnels-sector4","sector4-approach")','("church","sector5")').replace("events-batch-05","events-batch-07")
prefix=prefix.replace('rows={(name,row["string_id"]):row for name, block in data.items() for row in block}', '''scope={"CHRIN_1A.DAT","CHRIN_1B.DAT","CHRIN_2.DAT","CHRIN_3A.DAT","CHRIN_3B.DAT","CHURCH.DAT","MDS5_4.DAT","MDS5_2.DAT"}
rows={(name,row["string_id"]):row for name, block in data.items() if name in scope for row in block}''')
prefix=prefix.replace('.replace("{TIFA}","티파")','.replace("{TIFA}","티파").replace("{AERITH}","에어리스")')
prefix=prefix.replace('re.sub(r"\\{[A-Z ]+\\}","",text)','re.sub(r"\\{[^{}]*\\}","",text)')
loop=old[old.index("stats=Counter()"):old.index("intro=(workspace/")]
beg=loop.index("        indent=lambda lines:")
end=loop.index('        checks.append(f\'ASK ',beg)
loop=loop[:beg]+'''        start,end=raw[4:6]
        original_indent=[len(s)-len(s.lstrip(" ")) for s in original[start:end+1]]
        translated_indent=[len(s)-len(s.lstrip(" ")) for s in translated[start:end+1]]
        assert original_indent==translated_indent and all(n>=3 for n in original_indent),(name,sid,original_indent)
'''+loop[end:]
loop=loop.replace('    if r["patched_windows"] and proposal!="@":\n        display=min(w["width"] for w in r["patched_windows"])','''    if proposal!="@":
        widths_found=[w["width"] for w in r["patched_windows"]] or [win[1][2] for win in r["reference_windows"] if win]
        display=min(widths_found,default=320)''')
titles=r'''
titles={
    "CHRIN_1B.DAT":"꽃밭에서 깨어남 · 마테리아 · 에어리스의 의뢰",
    "CHRIN_1A.DAT":"레노와의 첫 대치 · 교회에 돌아왔을 때의 아이들",
    "CHRIN_2.DAT":"교회 안쪽에서의 추격 · 배럴과 전투 분기",
    "CHRIN_3A.DAT":"교회 지붕 밑 통로",
    "CHRIN_3B.DAT":"교회 지붕 아래의 탈출구",
    "CHURCH.DAT":"교회 지붕 위 · 턱스에 관한 대화",
    "MDS5_4.DAT":"지붕을 건너며 · 눈과 솔저",
    "MDS5_2.DAT":"슬럼 첫 진입 · 주민의 소문과 재방문",
}
'''
end=r'''
assert set(rows)==set(plans)
assert len(plans)==173 and stats["ask"]==11
r=rows["CHRIN_1B.DAT",40]
assert r["japanese"]=="「わたしも持ってるんだ」" and r["korean"]=="「나도 갖고 있어」"
assert r["exact_body_candidates"]["わたしも持ってるんだ"]==[["Remake","080-SLU5B_TxtRes.csv","$ev_slu5b_0020_0160_art_0","エアリス","나도 갖고 있어"]]
intro=(workspace/"events-batch-07-intro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=(workspace/"events-batch-07-outro.md").read_text(encoding="utf-8-sig").rstrip()
coverage=coverage.format(count=len(plans),keep=stats["keep"],edit=stats["edit"],ask=stats["ask"],field=717+len(plans),width=len(warns))
battle=(workspace/"events-batch-07-battle.md").read_text(encoding="utf-8").rstrip()
result=intro+"\n\n"+"\n\n".join("\n".join(lines) for _area,lines in out)+"\n\n"+battle+"\n\n"+coverage+"\n"
(workspace/"events-batch-07-review.md").write_text(result,encoding="utf-8")
print(len(plans),stats)
print("WIDTH",*warns,sep="\n")
'''
(w/"build-events-batch07.py").write_text(prefix+titles+loop+end,encoding="utf-8")

