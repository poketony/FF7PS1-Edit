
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
block=next(q for q in items if q['field']=='JUNPB_2.DAT'and q['block']==1)
source,current=block['source_rows'],block['current_rows']
assert len(source)==len(current)==35
plans={}
for line in(workspace/'native-tutorial-55.txt').read_text(encoding='utf-8').splitlines():
 if line:
  i,text,note=line.split('|');assert int(i)not in plans;plans[int(i)]=(text,note)
assert set(plans)==set(range(35))
for num in [1,2,3]:
 data=json.loads((workspace/f'junon-native-tutorial-disc{num}.json').read_text(encoding='utf-8'))
 for q in data:
  if q['block']==1:
   for k in ['source_rows','source_ops','current_rows','current_ops']:assert q[k]==block[k],(num,q['field'],k)
   assert all(not r['unknown']for r in q['current_rows'])
original_ops=[(op,arg)for _,op,arg in block['source_ops']]
current_ops=[(op,arg)for _,op,arg in block['current_ops']]
assert len(original_ops)==len(current_ops)==66
assert [(i,a,b)for i,(a,b)in enumerate(zip(original_ops,current_ops))if a!=b]==[(14,(18,[220,130]),(18,[176,130]))]
positions={};controls={};pending=[];point=None;index=0
for at,op,arg in block['source_ops']:
 if op==0x10:
  assert at==source[index]['offset'];positions[index]=point.copy();controls[index]=pending;pending=[];index+=1
 elif op==0x12:
  point=list(arg);pending.append(f'WINDOW {arg[0]},{arg[1]}')
 elif op==0x00:pending.append(f'WAIT {arg[0]}')
 elif op==0x11:pending.append('END 11')
 else:pending.append(arg)
assert index==35
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+→]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z][A-Za-z0-9]*',t)
warns=[];exports=[];out=[]
for row,old in zip(source,current,strict=True):
 i=row['index'];proposal,note=plans[i];jp=row['japanese']
 assert '\n'not in proposal and tokens(jp)==tokens(proposal),(i,'controls')
 assert punctuation(jp)==punctuation(proposal),(i,'punctuation',punctuation(jp),punctuation(proposal))
 assert literal(jp)==literal(proposal),(i,'English')
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',proposal),(i,'numbers')
 assert jp.count('〜')==proposal.count('〜')
 check=[];px=width(proposal);x,y=positions[i]
 if x+px+16>320:
  warns.append([i,px,x,y]);check.append(f'원래 x={x} 기준 글꼴 추정 {px}px로 오른쪽 화면 경계 확인.')
 if i in [16,20,25]:check.append('다음 텍스트 명령과 이어지는 미완 문장 유지.')
 detail=note+(' '+' '.join(check)if check else'')
 out.append('| '+' | '.join([f'**T{i:02d}** · 0x{row["offset"]:04X}',code(jp),code(old['korean'])+f' · T{old["index"]:02d} /0x{old["offset"]:04X}',code(proposal),code(' '.join(controls[i]))if controls[i]else'—',detail])+' |')
 exports.append({'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'block':1,'text_index':i,'source_offset':row['offset'],'japanese':jp,'japanese_hex':row['hex'],'current_index':old['index'],'current_offset':old['offset'],'current_korean':old['korean'],'text':proposal,'original_controls_before':controls[i],'source_window':positions[i],'reason':note,'checks':check,'status':'draft','apply':False})
assert all(not re.search(r'[。.!?]$',plans[i][0])for i in [16,20,25])
assert all('「저장」'in plans[i][0]for i in [13])
intro=(workspace/'native-tutorial-55-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 남은 사항

35개 원문·현재 한글·제안을 모두 대조했다. 원래 영어·숫자·괄호·인용부호·쉼표·마침표·물음표와 문장 연결을 확인했다. 원본66명령 중 텍스트35개, 그 밖의 버튼·창·종료31개는 원본 제어 목록 그대로 별도 JSON에 남긴다. 마지막 텍스트 뒤 제어는 `{' '.join(pending)}`다. 현재의 창 좌표 변경을 원본의 코드로 오해하지 않는다.

기본 글꼴과 원래 창 x좌표에서 오른쪽 경계 확인 후보는 {len(warns)}개다. 글자 폭 추정으로 문구를 확정 축약하거나 창을 옮기지 않았다. 실제 시범 출력·커서·파일 선택 동작은 사용자의 구동 검수에서 확인한다. ROM을 빌드하거나 게임을 실행하지 않았다.

필드 ID 커버리지는 **4,356 /13,118개, 33.21%**로 그대로다. 별도 튜토리얼 검토는 기존39개에 이번35개를 더해 **74개 텍스트 명령**이다. 두 맵·세 디스크의 같은 문구를 여섯 배로 세지 않는다. 공통 블록2–9의286개는 추출했지만 아직 본문 전체를 읽고 번역하지 않았으므로 완료 수에 포함하지 않았다. 아지트의 별도 영어 TUTOR03 등은 이321개와 다른 자료다.
"""
result=intro+'\n'+'\n'.join(out)+'\n\n'+outro
(workspace/'native-tutorial-55-review.md').write_text(result,encoding='utf-8')
(workspace/'native-tutorial-55-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'source_texts':35,'drafted':35,'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'source_ops_count':66,'source_ops':block['source_ops'],'current_ops':block['current_ops'],'trailing_source_controls':pending,'current_changed_source_op_index':14,'current_window_change':{'source':[220,130],'current':[176,130]},'unmapped_current_glyphs':0,'original_english_numbers_punctuation_controls':'passed','line_continuations':[16,20,25],'right_edge_checks':warns,'read_blocks':[1],'extracted_not_fully_read_blocks':list(range(2,10)),'tutorial_cumulative_text_commands':74,'field_unique_coverage_unchanged':4356}
(workspace/'native-tutorial-55-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('TUTOR01:35 texts,66ops; rightedge',len(warns),'tutorial cumulative74; field unchanged4356')
for q in warns:print(q)
