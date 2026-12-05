from pathlib import Path
p=Path('work/parallel-182-memory-return-build.py');s=p.read_text(encoding='utf-8-sig').replace('現行 해독문','현행 해독문').replace('원문에 화자 헤더 없음. 직전/직후 아버지와 같은 tpa 호출·질책으로 읽되 새 헤더를 추가하지 않음.','원문에 화자 헤더 없음. 실제 호출은 tcl/1 @0x03c0이며 직전162=tpa/3, 직후164=tpa/4–31과 다름. 문맥상 질책의 연속으로 읽을 수 있으나 호출 배우를 실제 화자로 단정하거나 새 헤더를 추가하지 않음.')
s=s[:s.index('for r in phrases:print(')];p.write_text(s,encoding='utf8')
