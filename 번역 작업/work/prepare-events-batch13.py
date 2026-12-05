from pathlib import Path

w = Path("work")
first = (w / "events-batch-13-corneo-first.txt").read_text(encoding="utf-8-sig")
tail = (w / "events-batch-13-corneo-tail.txt").read_text(encoding="utf-8-sig")
(w / "events-batch-13.txt").write_text(first.rstrip() + "\n" + tail.rstrip() + "\n", encoding="utf-8")
source = (w / "build-events-batch12.py").read_text(encoding="utf-8")
source = source.replace("events-batch-12", "events-batch-13")
titles = '''titles = {
    "COLNE_2.DAT": "1층 · 기다리라는 부하와 티파 찾기",
    "COLNE_3.DAT": "2층 별실 · 소치와 부하들",
    "COLNE_4.DAT": "저택 지하 · 티파와 에어리스의 첫 만남",
    "COLNE_5.DAT": "코르네오의 심사 · 세 갈래",
    "COLNE_6.DAT": "침실 · 세 갈래 대면과 공통 심문",
    "COLNE_B1.DAT": "지하 하수도 · 추락과 아프스 전후",
    "COLNE_B3.DAT": "지하 하수도 · 연결 구역",
}'''
start = source.index("titles =")
end = source.index("stats=Counter()", start)
source = source[:start] + titles + "\n" + source[end:]
source = source.replace('("ONNA_52.DAT",85,"","")', '(name, sid, jp, prev)')
source = source.replace('    assert ko or (name,sid,jp,prev)==(name, sid, jp, prev)', '    assert ko != ""')
start = source.index('assert len(expected) ==')
end = source.index('intro=', start)
source = source[:start] + '''assert len(expected) == 198 and stats["ask"] == 10
import csv
with (pipeline / "원본자료/리메이크-리버스/Remake.csv").open(encoding="utf-8-sig", newline="") as official_file:
    official = {row["id"]:row for row in csv.DictReader(official_file)}
for sid, anchor, official_id in [
    (39, "first_page", "$ev_slu5b_3780_0300_cln_0"),
    (31, "final_line", "$ev_slu5b_3780_0210_cln_1"),
]:
    key = ("COLNE_6.DAT", sid)
    jp = rows[key]["japanese"]
    ko = plans[key][0].replace("↵", chr(10))
    if anchor == "first_page":
        jp = jp.split("{NEW}", 1)[0].split(chr(10))[1].removeprefix("「").removesuffix("」")
        ko = ko.split("{NEW}", 1)[0].split(chr(10))[1].removeprefix("「").removesuffix("」")
    else:
        jp = jp.split(chr(10))[-1].removeprefix(" ").removesuffix("」")
        ko = ko.split(chr(10))[-1].removeprefix(" ").removesuffix("」")
    record = official[official_id]
    assert record["file"] == "080-SLU5B_TxtRes.csv" and record["jp_actor"] == "コルネオ"
    assert jp == record["jp_text"] and ko == record["kr_text"], (key, jp, ko, record)
    print("exact", key, official_id, ko)
location = official["$level_locationtitle_jp_090_010"]
for name in ("COLNE_B1.DAT", "COLNE_B3.DAT"):
    key = (name, 1)
    assert rows[key]["japanese"] == location["jp_text"]
    assert rows[key]["korean"] == location["kr_text"] and plans[key][0] == "@"
''' + source[end:]
source = source.replace("field=1508+len(plans)", "field=1665+len(plans)")
(w / "build-events-batch13.py").write_text(source, encoding="utf-8")

