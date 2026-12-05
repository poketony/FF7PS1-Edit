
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
block=next(q for q in items if q['field']=='JUNPB_2.DAT'and q['block']==9)
source,current=block['source_rows'],block['current_rows'];assert len(source)==20 and len(current)==21
plans={}
for line in(workspace/'native-tutorial-61.txt').read_text(encoding='utf-8').splitlines():
 if line:
  i,text,note=line.split('|');assert int(i)not in plans;plans[int(i)]=(text,note)
assert set(plans)==set(range(20))
for num in [1,2,3]:
 data=json.loads((workspace/f'junon-native-tutorial-disc{num}.json').read_text(encoding='utf-8'))
 for q in data:
  if q['block']==9:
   for k in ['source_rows','source_ops','current_rows','current_ops']:assert q[k]==block[k],(num,q['field'],k)
   assert all(not r['unknown']for r in q['current_rows'])
assert len(block['source_ops'])==49 and len(block['current_ops'])==50
nj=[(op,arg)for _,op,arg in block['source_ops']if op!=16];nk=[(op,arg)for _,op,arg in block['current_ops']if op!=16]
assert len(nj)==len(nk)==29
assert [(i,a,b)for i,(a,b)in enumerate(zip(nj,nk))if a!=b]==[(22,(18,[50,60]),(18,[40,60]))]
alignment={i:([i]if i<13 else[13,14]if i==13 else[i+1])for i in range(20)}
used=[j for v in alignment.values()for j in v];assert len(used)==len(set(used))==21 and set(used)==set(range(21))
positions={};controls={};pending=[];point=None;index=0
for at,op,arg in block['source_ops']:
 if op==0x10:
  assert at==source[index]['offset'];positions[index]=point.copy();controls[index]=pending;pending=[];index+=1
 elif op==0x12:point=list(arg);pending.append(f'WINDOW {arg[0]},{arg[1]}')
 elif op==0x00:pending.append(f'WAIT {arg[0]}')
 elif op==0x11:pending.append('END 11')
 else:pending.append(arg)
assert index==20
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+→]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
continuations=[1,7,9,16,18]
warns=[];exports=[];out=[]
for row in source:
 i=row['index'];proposal,note=plans[i];jp=row['japanese'];oldrows=[current[j]for j in alignment[i]]
 assert '\n'not in proposal and tokens(jp)==tokens(proposal),(i,'controls')
 assert punctuation(jp)==punctuation(proposal),(i,'punctuation',punctuation(jp),punctuation(proposal))
 assert re.findall(r'[A-Za-z][A-Za-z0-9]*',jp)==re.findall(r'[A-Za-z][A-Za-z0-9]*',proposal),(i,'original English')
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',proposal),(i,'numbers')
 check=[];px=width(proposal);x,y=positions[i]
 if x+px+16>320:
  warns.append([i,px,x,y]);check.append(f'원래 x={x} 기준 글꼴 추정 {px}px로 오른쪽 화면 경계 확인.')
 if i in continuations:check.append('원작의 연결·미완 형태 대조.')
 detail=note+(' '+' '.join(check)if check else'')
 oldcell='<br>'.join(code(q['korean'])+f' · K{q["index"]:02d} /0x{q["offset"]:04X}'for q in oldrows)
 out.append('| '+' | '.join([f'**T{i:02d}** · 0x{row["offset"]:04X}',code(jp),oldcell,code(proposal),code(' '.join(controls[i]))if controls[i]else'—',detail])+' |')
 exports.append({'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'block':9,'text_index':i,'source_offset':row['offset'],'japanese':jp,'japanese_hex':row['hex'],'current_indices':alignment[i],'current_rows':oldrows,'text':proposal,'original_controls_before':controls[i],'source_window':positions[i],'reason':note,'checks':check,'status':'draft','apply':False})
assert '분노가 극한에'in plans[1][0]and '나도 모르겠어'in plans[14][0]
assert '들은 이야기'in plans[16][0]and '있다더군'in plans[17][0]
intro=(workspace/'native-tutorial-61-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

원문20개·현재21개·제안20개를 모두 읽어 대조했다. 원작 T13이 현재 K13/K14로 나뉜 곳을 기록해 현재21개 모두 대응했다. 원본49명령 중 텍스트20개와 비텍스트29개, 종료 전 CANCEL 두 번까지 보존했다. 창 좌표 차이 한 곳은 명령의 바이트 주소와 구별해 기록했다. 미해석 글리프0개이며 원래 영어·숫자·제어·문장부호·… 개수와 미완 절을 확인했다. 글꼴과 원래 x좌표 기준 오른쪽 화면 경계 확인 후보는 {len(warns)}개다. 실제 출력·창 자동 보정·메뉴 동작은 구동 검수 사항이다. 문구를 줄이거나 창을 바꾼 확정안은 없다.

이로써 공통 부속 블록1–9의 원문 **321개 텍스트 명령**을 모두 독해·번역했다. 별도 MDS7PB_1의39개를 합한 튜토리얼 검토 수는 **360개**다. 같은 원문이 두 맵·세 디스크에 반복된 횟수나 현재 분할·추가 수는 가산하지 않았다. 이것이 모든 게임 UI·미니게임 설명의 완료를 뜻하지는 않는다. 필드 ID는 **4,356 /13,118개,33.21%**로 그대로다. 다음은 주논 항구의 환송과 배 안 장면이다. ROM 빌드·게임 실행은 하지 않았다.
"""
(workspace/'native-tutorial-61-review.md').write_text(intro+'\n'+'\n'.join(out)+'\n\n'+outro,encoding='utf-8')
(workspace/'native-tutorial-61-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'source_texts':20,'current_texts':21,'drafted':20,'blocks':[9],'source_ops_count':49,'current_ops_count':50,'source_ops':block['source_ops'],'current_ops':block['current_ops'],'nontext_ops_count':29,'nontext_window_changes':[[22,[50,60],[40,60]]],'current_alignment':alignment,'current_split_source_id':13,'current_only_indices':[],'trailing_source_controls':pending,'unmapped_current_glyphs':0,'original_english_numbers_controls_punctuation':'passed','continuations':continuations,'right_edge_checks':warns,'read_blocks':list(range(1,10)),'extracted_not_fully_read_blocks':[],'tutorial_cumulative_text_commands':360,'field_unique_coverage_unchanged':4356}
(workspace/'native-tutorial-61-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('TUTOR09:20source/21current;49sourceops/50current;rightedge',len(warns),'tutorial360')
for q in warns:print(q)
