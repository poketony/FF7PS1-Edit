
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text


workspace=Path("work")
font=read_glyph_source(dialogue_source(pipeline))
with image_path(pipeline.parent/"OriginalROM-JP",1).open("rb") as j, image_path(pipeline.parent/"OriginalROM",1).open("rb") as k:
    jwin=Disc(j).file("INIT","WINDOW.BIN")[1]
    kwin=Disc(k).file("INIT","WINDOW.BIN")[1]
    metrics=native_fonts(kwin)[0]
    native=field_edits.native_codes(kwin,jwin,font)[0]
for rune in "『』「」!?、, .:〜…":
    try:
        native.setdefault(rune,ff7text.encode(rune,True,True)[:-1])
    except ValueError:
        pass
offsets={}
base=0
for label,*_,size in NATIVE_BANKS:
    offsets[b"" if label=="base" else bytes.fromhex(label)]=base
    base+=size
widths=dict(zip(font[0],font[2],strict=True))
for c,raw in native.items():
    if raw[:-1] in offsets:
        widths[c]=ff7text.charWidth(offsets[raw[:-1]]+raw[-1],False,metrics)
def width(text):
    text=text.replace("{CLOUD}","클라우드").replace("{BARRET}","바레트").replace("{TIFA}","티파").replace("{AERITH}","에어리스").replace("{RED XIII}","레드 XIII").replace("{CID}","시드").replace("{YUFFIE}","유피").replace("{VINCENT}","빈센트").replace("{CAIT SITH}","캐트시")
    lines=re.sub(r"\{[^{}]*\}","",text).split("\n")
    return max(sum(widths.get(c,12) for c in line) for line in lines)
def tokens(t):
    return re.findall(r"\{[^{}]*\}|\n|[〇△☐✕♥]",t.replace("{NEW}\n","{NEW}"))
def code(text):
    text=re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),text)
    return chr(96)+text.replace("\n","↵")+chr(96)








items=json.loads((workspace/'junon-native-tutorial-disc1.json').read_text(encoding='utf-8'))
blocks={b:next(q for q in items if q['field']=='JUNPB_2.DAT'and q['block']==b)for b in [2,3]}
plans={};block_id=None
for line in(workspace/'native-tutorial-56.txt').read_text(encoding='utf-8').splitlines():
 if line.startswith('['):block_id=int(line[1:-1])
 elif line:
  i,text,note=line.split('|');key=(block_id,int(i));assert key not in plans;plans[key]=(text,note)
assert set(plans)=={(b,i)for b,size in [(2,44),(3,20)]for i in range(size)}
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+→]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z][A-Za-z0-9]*',t)
warns=[];exports=[];sections=[];manifests={}
continuations={2:[0,2,9,16,18,19,21,22,23,24,25,26,27,28,30,31,39],3:[2,4,5,7,9,10,12,13,14,15,17]}
for b,block in blocks.items():
 source,current=block['source_rows'],block['current_rows']
 assert len(source)==len(current)=={2:44,3:20}[b]
 for num in [1,2,3]:
  data=json.loads((workspace/f'junon-native-tutorial-disc{num}.json').read_text(encoding='utf-8'))
  for q in data:
   if q['block']==b:
    for k in ['source_rows','source_ops','current_rows','current_ops']:assert q[k]==block[k],(num,q['field'],b,k)
    assert all(not r['unknown']for r in q['current_rows'])
 original_ops=[(op,arg)for _,op,arg in block['source_ops']];current_ops=[(op,arg)for _,op,arg in block['current_ops']]
 diff=[(i,a,c)for i,(a,c)in enumerate(zip(original_ops,current_ops))if a!=c]
 assert len(original_ops)==len(current_ops)=={2:90,3:46}[b]
 assert diff==([(21,(18,[90,120]),(18,[80,120]))]if b==2 else[]),(b,diff)
 positions={};controls={};pending=[];point=None;index=0
 for at,op,arg in block['source_ops']:
  if op==0x10:
   assert at==source[index]['offset'];positions[index]=point.copy();controls[index]=pending;pending=[];index+=1
  elif op==0x12:point=list(arg);pending.append(f'WINDOW {arg[0]},{arg[1]}')
  elif op==0x00:pending.append(f'WAIT {arg[0]}')
  elif op==0x11:pending.append('END 11')
  else:pending.append(arg)
 assert index==len(source)
 title={2:'아이템과 여관을 이용한 회복',3:'마법을 이용한 회복'}[b]
 out=[f'## {title} · TUTOR {b:02d}','', '| 원본 텍스트 ID · 주소 | 일본어 | 현재 한글 · 명령 위치 | 번역안 | 바로 앞 제어 | 판단 근거 및 확인 |','|---|---|---|---|---|---|']
 for row,old in zip(source,current,strict=True):
  i=row['index'];proposal,note=plans[b,i];jp=row['japanese']
  assert '\n'not in proposal and tokens(jp)==tokens(proposal),(b,i,'controls')
  assert punctuation(jp)==punctuation(proposal),(b,i,'punctuation',punctuation(jp),punctuation(proposal))
  assert literal(jp)==literal(proposal),(b,i,'English')
  assert re.findall(r'\d+',jp)==re.findall(r'\d+',proposal),(b,i,'numbers')
  assert jp.count('〜')==proposal.count('〜')
  check=[];px=width(proposal);x,y=positions[i]
  if x+px+16>320:
   warns.append([b,i,px,x,y]);check.append(f'원래 x={x} 기준 글꼴 추정 {px}px로 오른쪽 화면 경계 확인.')
  if i in continuations[b]:check.append('원작의 미완·열거·연결 형태 유지.')
  detail=note+(' '+' '.join(check)if check else'')
  out.append('| '+' | '.join([f'**T{i:02d}** · 0x{row["offset"]:04X}',code(jp),code(old['korean'])+f' · T{old["index"]:02d} /0x{old["offset"]:04X}',code(proposal),code(' '.join(controls[i]))if controls[i]else'—',detail])+' |')
  exports.append({'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'block':b,'text_index':i,'source_offset':row['offset'],'japanese':jp,'japanese_hex':row['hex'],'current_index':old['index'],'current_offset':old['offset'],'current_korean':old['korean'],'text':proposal,'original_controls_before':controls[i],'source_window':positions[i],'reason':note,'checks':check,'status':'draft','apply':False})
 sections.append('\n'.join(out)+f"\n\n마지막 텍스트 뒤 원래 제어: `{' '.join(pending)}`.")
 manifests[b]={'source_ops':block['source_ops'],'current_ops':block['current_ops'],'current_diff':diff,'trailing_source_controls':pending}
assert plans[3,14][0]=='만약「케알」을 쓸 수 있다면…'
assert all('에텔'in plans[2,i][0]for i in [34,39])
assert '「정렬」'in plans[2,14][0]and '「중요한 물건」'in plans[2,27][0]
assert '「마법을 이용한 회복」'in plans[2,43][0]
intro=(workspace/'native-tutorial-56-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 남은 사항

64개 원문·현재 한글·제안을 모두 대조했다. 두 부속 블록의 원본136명령 중 텍스트64개와 버튼·창·종료72개를 구별해 제안 JSON·검사 기록에 남겼다. 현재의 창 좌표 변경 한 곳도 원본과 따로 기록했다. 영어·숫자·부호·텍스트 분할과 조작 순서를 대조했으며 미해석 글리프는0개다.

오른쪽 화면 경계 확인 후보 {len(warns)}개는 원래 x좌표와 기본 글꼴 추정이다. 자동 창 보정·실제 메뉴 출력은 구동 검수에서 확인하며 문장을 줄이거나 조작을 바꾼 확정안은 없다.

필드 ID는 **4,356 /13,118개,33.21%**로 그대로다. 별도 튜토리얼 검토는74개에 이번64개를 더해 **138개 텍스트 명령**이다. 공통321개 중99개를 검토했으며 블록4–9의222개는 아직 본문 전체를 읽고 번역하지 않아 완료 수에서 제외했다. 기존 세븐스 헤븐의 마테리아 시범39개는 별도다.
"""
result=intro+'\n\n'+'\n\n'.join(sections)+'\n\n'+outro
(workspace/'native-tutorial-56-review.md').write_text(result,encoding='utf-8')
(workspace/'native-tutorial-56-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'source_texts':64,'drafted':64,'blocks':[2,3],'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'source_ops_count':136,'block_controls':manifests,'unmapped_current_glyphs':0,'original_english_numbers_punctuation_controls':'passed','continuations':continuations,'right_edge_checks':warns,'read_blocks':[1,2,3],'extracted_not_fully_read_blocks':list(range(4,10)),'tutorial_cumulative_text_commands':138,'field_unique_coverage_unchanged':4356}
(workspace/'native-tutorial-56-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('TUTOR02/03:64 texts,136ops; rightedge',len(warns),'tutorial cumulative138; field unchanged4356')
for q in warns:print(q)
