from pathlib import Path
p=Path('work/parallel-180-mideel-hospital-extract.py');s=p.read_text(encoding='utf-8-sig').replace('parallel-180-mideel-hospital-','parallel-182-memory-return-').replace("{'ITHOS.DAT','ITMIN1.DAT','ITMIN2.DAT'}","{'WHITE1.DAT','WHITE2.DAT','WHITEBG3.DAT','LIFE.DAT','LIFE2.DAT'}")
assert 'parallel-180-'not in s
Path('work/parallel-182-memory-return-extract.py').write_text(s,encoding='utf8')
