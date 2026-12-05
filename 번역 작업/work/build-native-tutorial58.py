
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
block=next(q for q in items if q['field']=='JUNPB_2.DAT'and q['block']==6)
source,current=block['source_rows'],block['current_rows'];assert len(source)==len(current)==58
plans={}
for line in(workspace/'native-tutorial-58.txt').read_text(encoding='utf-8').splitlines():
 if line:
  i,text,note=line.split('|');assert int(i)not in plans;plans[int(i)]=(text,note)
assert set(plans)==set(range(58))
for num in [1,2,3]:
 data=json.loads((workspace/f'junon-native-tutorial-disc{num}.json').read_text(encoding='utf-8'))
 for q in data:
  if q['block']==6:
   for k in ['source_rows','source_ops','current_rows','current_ops']:assert q[k]==block[k],(num,q['field'],k)
   assert all(not r['unknown']for r in q['current_rows'])
original_ops=[(op,arg)for _,op,arg in block['source_ops']];current_ops=[(op,arg)for _,op,arg in block['current_ops']]
assert len(original_ops)==len(current_ops)==117
assert [(i,a,b)for i,(a,b)in enumerate(zip(original_ops,current_ops))if a!=b]==[(22,(18,[120,45]),(18,[80,45])),(52,(18,[80,45]),(18,[70,45]))]
positions={};controls={};pending=[];point=None;index=0
for at,op,arg in block['source_ops']:
 if op==0x10:
  assert at==source[index]['offset'];positions[index]=point.copy();controls[index]=pending;pending=[];index+=1
 elif op==0x12:point=list(arg);pending.append(f'WINDOW {arg[0]},{arg[1]}')
 elif op==0x00:pending.append(f'WAIT {arg[0]}')
 elif op==0x11:pending.append('END 11')
 else:pending.append(arg)
assert index==58
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+→]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z][A-Za-z0-9]*',t)
continuations=[11,16,19,20,22,23,26,28,30,32,41,44,48,50,51,52,55]
warns=[];exports=[];out=[];number_renderings=[]
for row,old in zip(source,current,strict=True):
 i=row['index'];proposal,note=plans[i];jp=row['japanese']
 assert '\n'not in proposal and tokens(jp)==tokens(proposal),(i,'controls')
 assert punctuation(jp)==punctuation(proposal),(i,'punctuation',punctuation(jp),punctuation(proposal))
 assert literal(jp)==literal(proposal),(i,'original English')
 digits_j=re.findall(r'\d+',jp);digits_k=re.findall(r'\d+',proposal)
 if i==14:
  assert digits_j==['1']and digits_k==[]and '한 번의 전투' in proposal
  number_renderings.append({'index':14,'source':'1回の戦闘','proposal':'한 번의 전투','reason':'같은 수량을 자연스러운 한국어로 읽음. 원래 영어·버튼·숫자 표지가 아님.'})
 else:assert digits_j==digits_k,(i,'numbers')
 assert jp.count('〜')==proposal.count('〜')
 check=[];px=width(proposal);x,y=positions[i]
 if x+px+16>320:
  warns.append([i,px,x,y]);check.append(f'원래 x={x} 기준 글꼴 추정 {px}px로 오른쪽 화면 경계 확인.')
 if i in continuations:check.append('원작의 연결·미완·열거 형태 대조.')
 if i==14:check.append('원문1回는 같은 수량의 한 번으로 표현. 숫자 의미를 바꾸지 않음.')
 detail=note+(' '+' '.join(check)if check else'')
 out.append('| '+' | '.join([f'**T{i:02d}** · 0x{row["offset"]:04X}',code(jp),code(old['korean'])+f' · K{old["index"]:02d} /0x{old["offset"]:04X}',code(proposal),code(' '.join(controls[i]))if controls[i]else'—',detail])+' |')
 exports.append({'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'block':6,'text_index':i,'source_offset':row['offset'],'japanese':jp,'japanese_hex':row['hex'],'current_index':old['index'],'current_offset':old['offset'],'current_korean':old['korean'],'text':proposal,'original_controls_before':controls[i],'source_window':positions[i],'reason':note,'checks':check,'status':'draft','apply':False})
assert '『번개』'in plans[12][0]and all('『선더』'in plans[i][0]for i in [13,20])
assert '『추가효과』'in plans[52][0]and '『전체화』'not in plans[52][0]
assert '현재 파티는 물론이고' in plans[41][0]
assert '도달하면'in plans[30][0]and '이미 마스터 레벨'in plans[48][0]
assert '별로 돌려보내'in plans[38][0]
intro=(workspace/'native-tutorial-58-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 남은 사항

58개 원문·현재 한글·제안을 모두 대조했다. 원본117명령 중 텍스트58개와 버튼·창·종료59개는 원래 순서로 별도 기록했다. 영어·부호·…개수·문장 연결과 수량을 확인했다. T14의 원래1回는 한국어 ‘한 번’으로 같은 수량을 표현했고, T46의2배도 그대로다. 현재의 두 창 좌표 변경을 원본 제어로 오해하지 않는다. 글리프 미해석은0개다.

글꼴과 원래 x좌표 기준 오른쪽 경계 확인 후보 {len(warns)}개는 실제 엔진의 자동 보정·출력을 확인한 결과가 아니다. 문구를 줄이거나 창을 옮긴 확정안은 없다. 전체화의 공식 명칭 인용 용례와 원작 마테리아의 직접 메뉴·기능 대조는 구별했다. 추가효과의 동일 물품 공식 한국어 출전 확인은 남아 있으며, 현재 T52의 다른 물품 오역과도 구별한다.

필드 ID는 **4,356 /13,118개,33.21%**로 그대로다. 별도 튜토리얼은199개에 이번58개를 더해 **257개 텍스트 명령**이다. 공통321개 중218개를 검토했고 블록7–9의103개는 추출만 되어 있어 아직 완료 수에 넣지 않았다. 실제 시범 출력·메뉴 선택과 분기는 사용자 구동 검수에서 확인하며, ROM을 빌드하거나 게임을 실행하지 않았다.
"""
result=intro+'\n'+'\n'.join(out)+'\n\n'+outro
(workspace/'native-tutorial-58-review.md').write_text(result,encoding='utf-8')
(workspace/'native-tutorial-58-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'source_texts':58,'drafted':58,'blocks':[6],'source_ops_count':117,'source_ops':block['source_ops'],'current_ops':block['current_ops'],'current_window_changes':[[22,[120,45],[80,45]],[52,[80,45],[70,45]]],'trailing_source_controls':pending,'unmapped_current_glyphs':0,'original_english_punctuation_controls':'passed','number_meanings':'preserved','number_renderings':number_renderings,'continuations':continuations,'right_edge_checks':warns,'read_blocks':[1,2,3,4,5,6],'extracted_not_fully_read_blocks':[7,8,9],'tutorial_cumulative_text_commands':257,'field_unique_coverage_unchanged':4356}
(workspace/'native-tutorial-58-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('TUTOR06:58texts,117ops; rightedge',len(warns),'tutorial257;field4356unchanged')
for q in warns:print(q)
