
from pathlib import Path
import json, re, sys
from collections import Counter
pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline))
from common.disc import Disc,image_path
from common import scene_data
from text import scene,kernel
from struct import unpack_from
from hashlib import sha256
out=Path("outputs")
guide=out/"01-작품-맥락과-번역-기준.md"
draft=out/"02-1번-마황로-번역-초안.md"
guide_text=guide.read_text(encoding="utf-8-sig")
draft_text=draft.read_text(encoding="utf-8-sig")
acts=Counter()
for b in (guide_text,draft_text):
    for line in b.splitlines():
        if line.startswith("|"):
            assert line.count("|")==len(re.findall(r"\|",line))
            assert line.endswith("|"),line
            assert line.count(chr(96))%2==0,line
            acts["table_rows"]+=1
assert draft_text==Path("work/02-review.md").read_text(encoding="utf-8")
for lnk in re.findall(r"\]\(([^)]+)\)",draft_text):
    if not lnk.startswith("https://"):
        assert (out/lnk).is_file(),lnk
frows=[l for l in draft_text.splitlines() if re.match(r"^\| \*\*\d+\*\*",l)]
brows=[l for l in draft_text.splitlines() if re.match(r"^\| \x60(?:ability|enemy|enemy_message)/",l)]
assert len(frows)==83 and len(brows)==67
assert all(l.count("|")==8 for l in frows)
assert all(l.count("|")==9 for l in brows)
assert len({x for x in re.findall(r"^### (?:Scene \d+|.* · \w+\.DAT)$",draft_text,flags=re.M)})==19
town8=draft_text.split("### 8번가 지상과 집결 지시 · MD8_1.DAT",1)[1].split("## 전투 초안",1)[0]
assert len(re.findall(r"^\| \*\*\d+\*\*",town8,re.M))==5
for item in ("자, 철수한다","집결지는 8번가역!","각자 움직여서 열차에 타!","이, 이봐!","돈 얘기라면 무사히","아지트에 돌아가서 해"):
    assert item in town8,item
assert "레이저 캐넌" in draft_text and "guide.ff14.co.kr" in draft_text
for marker in ("《알티마니아 Ω》","노지마 카즈시게","store.playstation.com/ko-kr/concept/10004142","96,441개","85개"):
    assert marker in guide_text,marker
with (pipeline/"Work/Opening-Review/battle/scene-lines.jsonl").open(encoding="utf-8") as f:
    data=[json.loads(l) for l in f]
for disc in (1,2,3):
    with image_path(pipeline.parent/"OriginalROM-JP",disc).open("rb") as f:
        archive=Disc(f).file("BATTLE","SCENE.BIN")[1]
    if disc==1:
        stock_hash=sha256(archive).digest()
    else:
        assert sha256(archive).digest()==stock_hash
    scenes=scene_data.archive(archive)[2]
    cached={idx:scene.lines(scenes[idx]) for idx in range(75,82)}
    for r in data:
        k=tuple(r[key] for key in ("kind","slot","actor","script"))
        original=cached[r["scene"]][k]
        assert original.entity_id==r["entity_id"],r
        assert original.raw.hex(" ").upper()==r["japanese_hex"],r
        assert kernel.original_text(original.display_entry())==r["japanese"],r
        assert all(300<=f<=324 and f//4==r["scene"] for f in r["formations"]),r
        acts["battle_japanese_verified"]+=1
print(*[(p.name,p.stat().st_size) for p in (guide,draft)],sep="\n")
print("field",len(frows),"battle",len(brows),acts)

