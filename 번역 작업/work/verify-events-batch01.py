
from pathlib import Path
import json,re,sys
root=Path("outputs")
new=root/"03-8번가-추격과-막차-화물칸.md"
s=new.read_text(encoding="utf-8")
rows=re.findall(r"^\| \*\*\d+\*\*",s,re.M)
assert len(rows)==57
assert len(re.findall(r"^\| \*\*\d+\*\* · ask",s,re.M))==6
assert len(re.findall(r"^\| (?:enemy|ability) / ",s,re.M))==3
for line in s.splitlines():
    if line.startswith("| "):
        assert line.endswith("|") and line.count("|")==7,line
        assert line.count(chr(96))%2==0,line
for tag in ("{CLOUD}","{BARRET}","{NEW}","{PAUSE}","FE DC","48 05 00 1A 02 03 0D"):
    assert tag in s,tag
assert "현행 유지 14행, 교정 제안 42행, 재생 경로 확인 보류 1행" in s
assert new.stat().st_size>15000
for lnk in re.findall(r"\]\(([^)]+)\)",s):
    if not lnk.startswith("https://"):
        assert (root/lnk).is_file(),lnk
print(new.name,new.stat().st_size,"bytes / 57 field rows / 6 choice rows / 3 battle rows")

