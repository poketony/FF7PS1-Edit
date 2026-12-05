from pathlib import Path

w = Path("work")
p = w / "events-batch-12-honeybee-tail.txt"
tail = p.read_text(encoding="utf-8-sig")
changes = {
    "화를 낼 만큼 불편해할 일은 아니라는 부인의 타이름.": "좋은 동네에서 대접받는 일을 감사히 여기라는 부인의 타이름.",
    " 내 더없이 아끼는 여왕은 눈뜨지 않는구나……": " 내가 가장 아끼는 여왕은 깨어나지 않는구나……",
    "『…예로부터 그 땅에 전해 오는 전설…』": "『…먼 옛날부터 그 땅에 전해 오는 전설…』",
    "『멀리서 바라보기만 해서는↵ 아무것도 달라지지 않는다는 걸↵ 너도 깨달았잖아』": "『멀리서 바라보기만 해서는↵ 아무것도 달라지지 않는다는 걸↵ 너도 깨달았잖아』",
    "두 수준의 호칭 보존": "두 층위의 호칭 보존",
    "건너뛴 페이지 다음의 느긋함.": "다음 페이지의 느긋함.",
    "벽을 치는 반응처럼 짧게 닫는다.": "짧게 혼잣말을 내뱉는다.",
}
for old, new in changes.items():
    tail = tail.replace(old, new)
p.write_text(tail, encoding="utf-8")

source = (w / "build-events-batch11.py").read_text(encoding="utf-8")
source = source.replace('events-batch-11.txt', 'events-batch-12.txt').replace("events-batch-11-", "events-batch-12-")
titles = '''titles = {
    "ONNA_2.DAT": "화장실 · 몸단장과 선택 화장",
    "ONNA_4.DAT": "복도 · 객실 입장과 엿듣기",
    "ONNA_5.DAT": "이미 손님이 있는 두 방 · 노부부와 왕의 연극",
    "ONNA_52.DAT": "비어 있던 두 방 · 단체 목욕과 환영",
}'''
start = source.index("titles=")
end = source.index("stats=Counter()", start)
source = source[:start] + titles + "\n" + source[end:]
source = source.replace("MKT_MENS.DAT\",54", "ONNA_52.DAT\",85")
start = source.index('assert len(expected)==254')
end = source.index('intro=', start)
source = source[:start] + '''assert len(expected) == 157 and stats["ask"] == 17

hearts = []
for name, sid in expected:
    row = rows[name, sid]
    count = row["japanese"].count("♥")
    if count:
        raw_text = bytes.fromhex(row["japanese_hex"]) + bytes.fromhex("FF")
        glyphs = review.read_string(raw_text, 0, len(raw_text))
        assert glyphs.count((bytes.fromhex("D9"), True)) == count, (name, sid, count)
        hearts.append((name, sid, count))
assert rows["ONNA_52.DAT", 85]["japanese"] == ""
print("heart slots", len(hearts), "marks", sum(n for _, _, n in hearts), "native", native.get("♥"))
allowed = set(native)
for name in titles:
    used = {c for key, (proposal, *_) in plans.items() if key[0] == name and proposal != "@"
            for c in re.sub(r"\\{[^{}]*\\}", "", proposal) if c not in "↵"}
    print("not in native listing", name, "".join(sorted(used - allowed)))
''' + source[end:]
source = source.replace("field=1254+len(plans)", "field=1508+len(plans)")
source = source.replace("    if r[\"unmapped_korean_glyphs\"]:",'''    if jp.count("♥"):
        checks.append(f"원본 하트 D9 {jp.count('♥')}개 보존.")
    if r["unmapped_korean_glyphs"]:''')
(w / "build-events-batch12.py").write_text(source, encoding="utf-8")
first = (w / "events-batch-12-honeybee-first.txt").read_text(encoding="utf-8-sig")
(w / "events-batch-12.txt").write_text(first.rstrip() + "\n" + tail.rstrip() + "\n", encoding="utf-8")

