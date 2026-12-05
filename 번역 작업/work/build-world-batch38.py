from pathlib import Path
from collections import Counter
import json,re,sys
p=Path('../Pipeline').resolve();sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from text import world
w=Path('work')
records=[json.loads(s) for s in (w/'world-current-lines.jsonl').read_text(encoding='utf-8').splitlines()]
rows={r['index']:r for r in records if r['disc']==1}
plans={}
for line in (w/'world-batch-38.txt').read_text(encoding='utf-8').splitlines():
 sid,proposal,note,check=line.split('|');plans[int(sid)]=[proposal,note,check]
assert set(plans)==set(rows)==set(range(62))
for r in records:
 source=rows[r['index']]
 for key in ['japanese','korean','japanese_hex','patched_hex']:assert r[key]==source[key],(r['disc'],r['index'],key)
font=read_glyph_source(dialogue_source(p))
with image_path(p.parent/'OriginalROM-JP',1).open('rb') as j,image_path(p.parent/'OriginalROM',1).open('rb') as k:
 jp=Disc(j);ko=PatchedDisc(k,(p.parent/RELEASE/'FF7-Korean-Revision-Disc1.ppf').read_bytes())
 codes,reading,metrics=world.fonts(ko.file('INIT','WINDOW.BIN')[1],jp.file('INIT','WINDOW.BIN')[1],font)
widths=dict(zip(font[0],font[2],strict=True))
for ch,raw in codes.items():
 if raw in metrics:widths[ch]=metrics[raw]
def width(text):
 for macro,name in [('{CLOUD}','클라우드'),('{TIFA}','티파'),('{CID}','시드')]:text=text.replace(macro,name)
 return max(sum(widths.get(c,12) for c in line) for line in re.sub(r'\{[^{}]*\}','',text).split('\n'))
def control(text):return re.findall(r'\{[^{}]*\}|\n|[〇△□☐✕]',text)
def punctuation(text):
 text=re.sub(r'\{[^{}]*\}','',text).replace('、',',').replace('。','.')
 return re.findall(r'[「」『』【】!?…,().&/]',text)
def code(text):
 text=re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),text)
 return chr(96)+text.replace('\n','↵')+chr(96)
stats=Counter();warnings=[];output=[];manifest=[]
for sid,(proposal,note,check) in plans.items():
 r=rows[sid];jp=r['japanese'];current=r['korean'];text=current if proposal=='@' else proposal.replace('↵','\n')
 assert control(jp)==control(text),(sid,control(jp),control(text))
 assert punctuation(jp)==punctuation(text),(sid,punctuation(jp),punctuation(text))
 assert [len(s)-len(s.lstrip(' ')) for s in jp.split('\n')]==[len(s)-len(s.lstrip(' ')) for s in text.split('\n')],sid
 if sid in (43,45,47):
  assert [len(s)-len(s.lstrip(' ')) for s in text.split('\n')[-2:]]==[3,3]
  assert all(x['type']=='choice' for x in r['original_references'])
 if sid in (57,58,61):
  assert '】    ' in text and '】 ' in text
 if sid in (57,58,59,61):assert text.split('\n')[3 if sid!=59 else 2]==''
 refs=r['original_references'];calls='직접 대사 참조 미확인'
 if sid<20:calls='지역명 표'
 elif refs:
  a=refs[0];calls=a['file']+' '+a['offset']+' '+a['type']+f' · 총 {len(refs)}곳'
 wins=sorted(set(tuple(x['window']) for x in r['patched_references'] if x.get('window')))
 size=width(text)
 if wins and size>min(x[2] for x in wins)-16:
  warnings.append({'index':sid,'estimated_width':size,'windows':wins})
  check+=f' 기본 이름 기준 추정 {size}px / 최소 창 {min(x[2] for x in wins)}px. 폭 확인. 공식 문구나 줄 전환을 폭 때문에 줄이지 않음.'
 if sid in (0,20,43,52,57):
  title={0:'지역명 0–19',20:'이동 중 반응 20–42',43:'초코보·탐색 대사 43–51',52:'설원·저장 안내와 이동 반응 52–56',57:'탈것 조작 안내와 하이윈드 대사 57–61'}[sid]
  output.extend(['## '+title,'','| ID · 원본 호출 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 확인 사항 |','|---|---|---|---|---|---|'])
 output.append('| '+' | '.join([f'**{sid}** · {calls}',code(jp),code(current),code(text),note,check])+' |')
 manifest.append({**r,'discs':[1,2,3],'text':text,'rationale':note,'checks':check,'held':sid in (44,46,48)})
 stats['keep' if text==current else 'edit']+=1
 assert not re.search(r'[가-힣][ㄱ-ㅎㅏ-ㅣ]',text),sid
footer=f"## 확인 결과\n\n총 62개(지역명 20개, 대사·선택지·안내 42개)를 대조했다. 현행 유지 {stats['keep']}개, 제안 변경 {stats['edit']}개다. 세 디스크의 원문·현행 문자열과 바이트 일치를 검증했고, 이름·색·버튼·줄 전환·행 머리 공백 및 문장부호 순서를 확인했다. 선택지 3개 문자열의 순서·들여쓰기, 버튼 안내 정렬 공백·빈 줄과 잠수함의 슬래시·&도 보존했다. 정적 폭 확인은 {len(warnings)}개다. 지역명 전용 표시 폭과 직접 참조가 없는 44·46·48의 실제 호출은 별도 확인 대상이다.\n\n현행 PPF 읽기와 원문 비교만 수행했다. 초안을 ROM에 반영하거나 게임을 실행하지 않았다. 다음 진행 구간은 습지와 미드가르드오름의 흔적, 미스릴 광산이다.\n"
(w/'world-batch-38-review.md').write_text((w/'world-batch-38-intro.md').read_text(encoding='utf-8').rstrip()+'\n\n'+'\n'.join(output)+'\n\n'+footer,encoding='utf-8')
(w/'world-batch-38-proposals.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(w/'world-batch-38-checks.json').write_text(json.dumps({'count':62,'held_ids':[44,46,48],'stats':dict(stats),'width_warnings':warnings,'control_punctuation_indent_checks':'passed','all_disc_japanese_and_current_hex':'identical'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('world',dict(stats),'WIDTH',len(warnings))
for r in warnings:print(r)
