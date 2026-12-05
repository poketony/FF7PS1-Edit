from pathlib import Path
p=Path('work/parallel-182-memory-return-extract.py');s=p.read_text(encoding='utf-8-sig').replace('parallel-182-memory-return-','parallel-187-cloud-memory-').replace("{'WHITE1.DAT','WHITE2.DAT','WHITEBG3.DAT','LIFE.DAT','LIFE2.DAT'}","{'ZMIND1.DAT','ZMIND2.DAT','ZMIND3.DAT','ZZ1.DAT','ZZ2.DAT','ZZ3.DAT','ZZ5.DAT','ZZ6.DAT','ZZ7.DAT','ZZ8.DAT'}")
assert 'parallel-182-'not in s
Path('work/parallel-187-cloud-memory-extract.py').write_text(s,encoding='utf8')
