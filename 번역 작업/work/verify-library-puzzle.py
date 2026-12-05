from collections import Counter
from pathlib import Path
import json
import re

root = Path("work")
plans = globals()["plans"]
original = json.loads((root / "shinra-upper-script.json").read_text(encoding="utf-8"))

def shelf_string(map_name, start, state):
    """Follow the short branch between an interacted shelf and its message."""
    script = {int(address, 16): (op, bytes.fromhex(raw)) for address, op, raw, _ in original[map_name]["script"]}
    pc = start
    for _ in range(20):
        op, raw = script[pc]
        if op == "if":
            assert raw[:3] == b"\x14\x30\xb6" and raw[4] == 6, (map_name, pc, raw)
            pc += len(raw) if state & raw[3] else len(raw) - 1 + raw[-1]
        elif op == "wsize":
            pc += len(raw)
        elif op == "mes":
            return raw[2]
        else:
            raise AssertionError((map_name, pc, op))
    raise AssertionError((map_name, start, state))

def numbered_character(text):
    match = re.fullmatch(r"(\d+)\s+(.+)", text, re.S)
    assert match, text
    index = int(match[1])
    title = re.sub(r"\s+", "", match[2])
    return index, title[index-1]

locations = {
    1: ((2,0xbb3,6,"長장"), (2,0xd85,15,"市시"), (3,0xb23,8,"最최"), (3,0xdbc,27,"高고")),
    2: ((2,0xbb3,6,"長장"), (2,0xd85,15,"市시"), (3,0xc0e,4,"発발"), (3,0xd16,28,"爆폭")),
    4: ((2,0xc2b,7,"魔마"), (2,0xcab,4,"晄황"), (3,0xc0e,4,"発발"), (3,0xd16,28,"爆폭")),
    8: ((2,0xc67,23,"低저"), (2,0xd1e,29,"神신"), (3,0xb23,15,"羅라"), (3,0xd7c,7,"最최")),
}
answers = {1:(1,0x1012,14), 2:(4,0x1138,18), 4:(5,0x11bd,20), 8:(2,0x10ac,16)}
office = "BLIN62_1.DAT"
ops = {int(address, 16): bytes.fromhex(raw) for address, op, raw, _ in original[office]["script"] if op=="if"}
choices_ja = original[office]["rows"]["9"]["japanese"].splitlines()
choices_ko = plans[office, 9][0].split("↵")
for state, clues in locations.items():
    ja_letters, ko_letters = [], []
    for room, start, expected_id, (ja_letter, ko_letter) in clues:
        name = f"BLIN62_{room}.DAT"
        sid = shelf_string(name, start, state)
        assert sid == expected_id, (state, room, start, sid)
        ja_num, ja_char = numbered_character(original[name]["rows"][str(sid)]["japanese"])
        ko_num, ko_char = numbered_character(plans[name, sid][0].replace("↵", "\n"))
        assert ja_num == ko_num and (ja_char, ko_char) == (ja_letter, ko_letter), (name, sid, ja_char, ko_char)
        ja_letters.append(ja_char)
        ko_letters.append(ko_char)
    index, branch, message = answers[state]
    assert ops[branch-6] == bytes((0x14, 0x50, 0x05, index, 0, ops[branch-6][-1]))
    assert ops[branch][:5] == bytes((0x14, 0x30, 0xb6, state, 0x06))
    assert Counter(ja_letters) == Counter(choices_ja[index].strip().rstrip("!"))
    assert Counter(ko_letters) == Counter(choices_ko[index].strip().rstrip("!"))
    assert plans[office,message][0].split("「")[-1].rstrip("!」").replace(" ","") == choices_ko[index].strip().rstrip("!")
    print(f"0x{state:02x} {' '.join(ko_letters)} → {choices_ko[index].strip()}")

for pair in (
    ((2,4),(2,5)), ((2,6),(2,7)), ((2,6),(3,17)),
    ((2,15),(2,16)), ((2,17),(3,27)), ((2,23),(3,30)), ((2,33),(3,15)),
):
    first, second = (re.sub(r"[\s↵]", "", re.sub(r"^\d+\s*", "", plans[f"BLIN62_{room}.DAT", sid][0])) for room, sid in pair)
    assert first == second, (pair, first, second)
