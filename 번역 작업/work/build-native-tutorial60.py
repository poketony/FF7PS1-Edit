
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
block=next(q for q in items if q['field']=='JUNPB_2.DAT'and q['block']==8)
source,current=block['source_rows'],block['current_rows'];assert len(source)==52 and len(current)==54
plans={}
for line in(workspace/'native-tutorial-60.txt').read_text(encoding='utf-8').splitlines():
 if line:
  i,text,note=line.split('|');assert int(i)not in plans;plans[int(i)]=(text,note)
assert set(plans)==set(range(52))
for num in [1,2,3]:
 data=json.loads((workspace/f'junon-native-tutorial-disc{num}.json').read_text(encoding='utf-8'))
 for q in data:
  if q['block']==8:
   for k in ['source_rows','source_ops','current_rows','current_ops']:assert q[k]==block[k],(num,q['field'],k)
   assert all(not r['unknown']for r in q['current_rows'])
assert len(block['source_ops'])==80 and len(block['current_ops'])==82
nj=[(op,arg)for _,op,arg in block['source_ops']if op!=16];nk=[(op,arg)for _,op,arg in block['current_ops']if op!=16]
assert len(nj)==len(nk)==28
assert [(i,a,b)for i,(a,b)in enumerate(zip(nj,nk))if a!=b]==[(14,(18,[150,40]),(18,[110,40])),(15,(18,[128,110]),(18,[118,110]))]
alignment={i:([i]if i<11 else[11,12]if i==11 else[i+1]if i<=42 else[i+2])for i in range(52)}
used=[j for v in alignment.values()for j in v];assert len(used)==len(set(used))==53 and set(used)|{44}==set(range(54))and 44 not in used
positions={};controls={};pending=[];point=None;index=0
for at,op,arg in block['source_ops']:
 if op==0x10:
  assert at==source[index]['offset'];positions[index]=point.copy();controls[index]=pending;pending=[];index+=1
 elif op==0x12:point=list(arg);pending.append(f'WINDOW {arg[0]},{arg[1]}')
 elif op==0x00:pending.append(f'WAIT {arg[0]}')
 elif op==0x11:pending.append('END 11')
 else:pending.append(arg)
assert index==52
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+→]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z][A-Za-z0-9]*',t)
continuations=[7,13,17,21,23,26,29,31,33,34,40,45,49,50]
warns=[];exports=[];out=[];punctuation_variants=[]
for row in source:
 i=row['index'];proposal,note=plans[i];jp=row['japanese'];oldrows=[current[j]for j in alignment[i]]
 assert '\n'not in proposal and tokens(jp)==tokens(proposal),(i,'controls')
 pj,pk=punctuation(jp),punctuation(proposal)
 if i==3:
  assert pj==['.']and pk==['?'];punctuation_variants.append({'index':3,'source':pj,'proposal':pk,'reason':'驚いたか를 청자에게 묻는 말로 읽음.'})
 else:assert pj==pk,(i,'punctuation',pj,pk)
 assert literal(jp)==literal(proposal),(i,'original English')
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',proposal),(i,'numbers')
 assert jp.count('〜')==proposal.count('〜')
 check=[];px=width(proposal);x,y=positions[i]
 if x+px+16>320:
  warns.append([i,px,x,y]);check.append(f'원래 x={x} 기준 글꼴 추정 {px}px로 오른쪽 화면 경계 확인.')
 if i in continuations:check.append('원작의 연결·미완·열거 형태 대조.')
 if i==3:check.append(punctuation_variants[0]['reason']+' 원문。/제안?차이 명시.')
 if i==11:check.append('현재 K11·K12 두 텍스트를 원작 한 텍스트 명령에 대응.')
 detail=note+(' '+' '.join(check)if check else'')
 oldcell='<br>'.join(code(q['korean'])+f' · K{q["index"]:02d} /0x{q["offset"]:04X}'for q in oldrows)
 out.append('| '+' | '.join([f'**T{i:02d}** · 0x{row["offset"]:04X}',code(jp),oldcell,code(proposal),code(' '.join(controls[i]))if controls[i]else'—',detail])+' |')
 exports.append({'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'block':8,'text_index':i,'source_offset':row['offset'],'japanese':jp,'japanese_hex':row['hex'],'current_indices':alignment[i],'current_rows':oldrows,'text':proposal,'original_controls_before':controls[i],'source_window':positions[i],'reason':note,'checks':check,'status':'draft','apply':False})
assert '분노가 얼마나 쌓였는지'in plans[20][0]
assert '「싸우기」'in plans[21][0]and '쫄 필요는 없어'in plans[36][0]
assert '대부분'in plans[43][0]and all(x in plans[51][0]for x in ['소생','레이즈'])
extra=current[44];extra_proposal='더 자세한 건 【스테이터스】 설명을 참고해.'
conditional={'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'block':8,'current_index':44,'current_row':extra,'text':'','proposal_if_retaining_current_addition':extra_proposal,'status':'current_only_conditional','apply':False,'reason':'원작에 없는 현재 보조 안내. 유지한다면54번의 실제 스테이터스 설명 항목과 이름을 맞춤. 원작 제어에 합치지 않음.'}
appendix=f"""## 현재 한글에만 추가된 안내 · 원작과 별도

| 현재 위치 | 현재 한글 | 유지할 경우의 검토 후보 | 근거 |
|---|---|---|---|
| K44 ·0x{extra['offset']:04X} | {code(extra['korean'])} | {code(extra_proposal)} | 원작에 없는 추가. 상태이상만이 아니라 스테이터스 전체 설명을 참조하는 실제 항목명으로 연결. 원작 적용용 text는 비움. |
"""
intro=(workspace/'native-tutorial-60-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 남은 사항

원문52개·현재54개·제안52개를 모두 읽어 대조했다. 한 텍스트의 분할 K11/K12와 현재에만 있는 K44를 구별했고, 현재54개는 누락 없이 대응표 또는 부록에 남았다. 원본80명령의 텍스트52개와 버튼·창·종료28개를 기록했다. 현재82명령을 같은 원본 명령 수라고 표시하지 않는다. 텍스트 외 명령 인덱스14·15(0부터 셈)의 창 x좌표 차이도 별도 기록한다. 미해석 글리프는0개다.

영어 HP·MP·LV와 숫자0, 문장부호·… 개수·연결 문장·원래 제어를 확인했다. T03의 청자 질문형은 원문과 다른 부호를 숨기지 않고 기록했다. 원래 x좌표와 글꼴 기준 오른쪽 화면 경계 확인 후보는 {len(warns)}개다. 실제 창 자동 보정·출력은 구동 검수 사항이며 문구를 줄이거나 창을 바꾼 확정안은 없다.

필드 ID는 **4,356 /13,118개,33.21%**로 그대로다. 별도 튜토리얼은288개에 이번52개를 더해 **340개 텍스트 명령**이다. 공통321개 중301개를 검토했고 남은 블록9의20개는 아직 전문 독해·번역 전이라 완료 수에 넣지 않았다. 현재 추가 K44는 원문 텍스트 수에 가산하지 않았다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n'+'\n'.join(out)+'\n\n'+appendix+'\n'+outro
(workspace/'native-tutorial-60-review.md').write_text(result,encoding='utf-8')
(workspace/'native-tutorial-60-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'native-tutorial-60-current-only.json').write_text(json.dumps([conditional],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'source_texts':52,'current_texts':54,'drafted':52,'blocks':[8],'source_ops_count':80,'current_ops_count':82,'source_ops':block['source_ops'],'current_ops':block['current_ops'],'nontext_ops_count':28,'nontext_window_changes':[[14,[150,40],[110,40]],[15,[128,110],[118,110]]],'current_alignment':alignment,'current_split_source_id':11,'current_only_indices':[44],'trailing_source_controls':pending,'unmapped_current_glyphs':0,'original_english_numbers_controls':'passed','punctuation_differences_explicit':punctuation_variants,'continuations':continuations,'right_edge_checks':warns,'read_blocks':[1,2,3,4,5,6,7,8],'extracted_not_fully_read_blocks':[9],'tutorial_cumulative_text_commands':340,'field_unique_coverage_unchanged':4356}
(workspace/'native-tutorial-60-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('TUTOR08:52source/54current;80sourceops/82current;rightedge',len(warns),'tutorial340')
for q in warns:print(q)
