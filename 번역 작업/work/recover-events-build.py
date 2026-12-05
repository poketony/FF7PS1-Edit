
from pathlib import Path
p=Path("work/build-events-batch01.py")
s=p.read_text(encoding="utf-8")
a=s.index("text=intro+")
b=s.index('text=re.sub(',a)
broken=s[a:b]
start=broken.index("## 추격전")
end=broken.rindex('"+"\\n"+coverage')
Path("work/events-batch01-battle.md").write_text(broken[start:end],encoding="utf-8")
s=s[:a]+'text=intro+"\\n".join(out)+"\\n"+Path("work/events-batch01-battle.md").read_text(encoding="utf-8")+"\\n"+coverage\n'+s[b:]
p.write_text(s,encoding="utf-8")

