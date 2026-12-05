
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
block=next(q for q in items if q['field']=='JUNPB_2.DAT'and q['block']==7)
source,current=block['source_rows'],block['current_rows'];assert len(source)==len(current)==31
plans={}
for line in(workspace/'native-tutorial-59.txt').read_text(encoding='utf-8').splitlines():
 if line:
  i,text,note=line.split('|');assert int(i)not in plans;plans[int(i)]=(text,note)
assert set(plans)==set(range(31))
for num in [1,2,3]:
 data=json.loads((workspace/f'junon-native-tutorial-disc{num}.json').read_text(encoding='utf-8'))
 for q in data:
  if q['block']==7:
   for k in ['source_rows','source_ops','current_rows','current_ops']:assert q[k]==block[k],(num,q['field'],k)
   assert all(not r['unknown']for r in q['current_rows'])
assert [(op,arg)for _,op,arg in block['source_ops']]==[(op,arg)for _,op,arg in block['current_ops']]and len(block['source_ops'])==67
positions={};controls={};pending=[];point=None;index=0
for at,op,arg in block['source_ops']:
 if op==0x10:
  assert at==source[index]['offset'];positions[index]=point.copy();controls[index]=pending;pending=[];index+=1
 elif op==0x12:point=list(arg);pending.append(f'WINDOW {arg[0]},{arg[1]}')
 elif op==0x00:pending.append(f'WAIT {arg[0]}')
 elif op==0x11:pending.append('END 11')
 else:pending.append(arg)
assert index==31
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+→]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z][A-Za-z0-9]*',t)
continuations=[7,9,11,14,27,28]
warns=[];exports=[];out=[];punctuation_variants=[]
for row,old in zip(source,current,strict=True):
 i=row['index'];proposal,note=plans[i];jp=row['japanese']
 assert '\n'not in proposal and tokens(jp)==tokens(proposal),(i,'controls')
 pj,pk=punctuation(jp),punctuation(proposal)
 if i==6:
  assert pj==[',',',','.']and pk==[',','.']
  punctuation_variants.append({'index':6,'source':pj,'proposal':pk,'reason':'유리/불리의 열거 쉼표를 한국어 거나 접속으로 표현.'})
 else:assert pj==pk,(i,'punctuation',pj,pk)
 assert literal(jp)==literal(proposal),(i,'original English')
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',proposal),(i,'numbers')
 assert jp.count('〜')==proposal.count('〜')
 check=[];px=width(proposal);x,y=positions[i]
 if x+px+16>320:
  warns.append([i,px,x,y]);check.append(f'원래 x={x} 기준 글꼴 추정 {px}px로 오른쪽 화면 경계 확인.')
 if i in continuations:check.append('원작의 미완·열거·연결 형태 대조.')
 if i==6:check.append(punctuation_variants[0]['reason'])
 detail=note+(' '+' '.join(check)if check else'')
 out.append('| '+' | '.join([f'**T{i:02d}** · 0x{row["offset"]:04X}',code(jp),code(old['korean'])+f' · K{old["index"]:02d} /0x{old["offset"]:04X}',code(proposal),code(' '.join(controls[i]))if controls[i]else'—',detail])+' |')
 exports.append({'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'block':7,'text_index':i,'source_offset':row['offset'],'japanese':jp,'japanese_hex':row['hex'],'current_index':old['index'],'current_offset':old['offset'],'current_korean':old['korean'],'text':proposal,'original_controls_before':controls[i],'source_window':positions[i],'reason':note,'checks':check,'status':'draft','apply':False})
assert '「싸우기」'in plans[11][0]
assert all(s in plans[20][0]for s in ['전열','후열','뒤집혀'])
assert '적에게 앞뒤를 잡히면'in plans[25][0]and '우리가 앞뒤를 잡으면'in plans[27][0]
assert '도망칠 수 없으니'in plans[26][0]
assert '약한 녀석'in plans[18][0]and '나야, 당연히'in plans[30][0]
intro=(workspace/'native-tutorial-59-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 남은 사항

원문31개·현재31개·제안31개를 전부 대조했다. 원본67명령의 텍스트31개와 버튼·창·종료36개도 따로 기록했다. 이 블록은 현재의 명령 종류·텍스트 외 인수·순서도 같다. 텍스트 길이에 따른 바이트 주소는 달라 각각의 위치를 표에 따로 적었다. 마지막 텍스트 뒤 제어는 `{' '.join(pending)}`다. 원래 영어·숫자2·인용부호·…개수·문장 연결과 제어를 확인했고, T06의 열거를 한국어 접속으로 표현한 차이는 별도 기록했다. 미해석 글리프는0개다.

원래 x좌표와 글꼴 기준 오른쪽 화면 경계 확인 후보는 {len(warns)}개다. 실제 자동 보정·메뉴 출력·기습 형식은 사용자의 구동 검수에서 확인하며, 폭 때문에 문구를 줄이거나 창을 바꾸지 않았다. 같은 원작 형식의 한국어 명칭 직접 확인은 남아 있다.

필드 ID는 **4,356 /13,118개,33.21%**로 그대로다. 별도 튜토리얼은257개에 이번31개를 더해 **288개 텍스트 명령**이다. 공통321개 중249개를 검토했고, 블록8–9의72개는 추출만 되어 있어 아직 완료 수에 넣지 않았다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n'+'\n'.join(out)+'\n\n'+outro
(workspace/'native-tutorial-59-review.md').write_text(result,encoding='utf-8')
(workspace/'native-tutorial-59-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'source_texts':31,'drafted':31,'blocks':[7],'source_ops_count':67,'source_ops':block['source_ops'],'current_ops':block['current_ops'],'trailing_source_controls':pending,'unmapped_current_glyphs':0,'source_and_current_decoded_ops':'same opcode/nontext operands/order; text lengths and byte offsets differ','original_english_numbers_controls':'passed','punctuation_differences_explicit':punctuation_variants,'continuations':continuations,'right_edge_checks':warns,'read_blocks':[1,2,3,4,5,6,7],'extracted_not_fully_read_blocks':[8,9],'tutorial_cumulative_text_commands':288,'field_unique_coverage_unchanged':4356}
(workspace/'native-tutorial-59-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('TUTOR07:31texts,67ops; rightedge',len(warns),'tutorial288;field4356unchanged')
for q in warns:print(q)
