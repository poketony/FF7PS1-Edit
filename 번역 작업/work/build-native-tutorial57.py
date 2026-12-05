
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
blocks={b:next(q for q in items if q['field']=='JUNPB_2.DAT'and q['block']==b)for b in [4,5]}
plans={};block_id=None
for line in(workspace/'native-tutorial-57.txt').read_text(encoding='utf-8').splitlines():
 if line.startswith('['):block_id=int(line[1:-1])
 elif line:
  i,text,note,*extra=line.split('|');key=(block_id,int(i));assert key not in plans;plans[key]=(text,note,extra)
assert set(plans)=={(b,i)for b,size in [(4,29),(5,32)]for i in range(size)}
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+→]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z][A-Za-z0-9]*',t)
alignment5={**dict(zip(range(22),[0,1,2,9,10,11,12,13,14,15,16,17,18,19,20,21,22,26,27,23,24,25])),**{i:None for i in range(22,32)}}
assert sorted(v for v in alignment5.values()if v is not None)+[]==[0,1,2]+list(range(9,28))
variances={(5,6):'일본어 열거 쉼표 하나를 한국어 접속 와로 표현. 다른 원문 쉼표는 호흡에 유지.',(5,15):'화면을 가리키며 청자에게 확인하는 말투, 。→?를 명시.',(5,18):'だろう를 청자 확인으로 읽고 기존/새 시범/바레트 인용에 같은 물음형 유지.'}
warns=[];exports=[];sections=[];manifests={};punctuation_variants=[]
continuations={4:[2,6,7,10,17,18,23,26],5:[10,11,12,19,20,24,28]}
for b,block in blocks.items():
 source,current=block['source_rows'],block['current_rows']
 assert len(source)=={4:29,5:32}[b]and len(current)=={4:29,5:28}[b]
 for num in [1,2,3]:
  data=json.loads((workspace/f'junon-native-tutorial-disc{num}.json').read_text(encoding='utf-8'))
  for q in data:
   if q['block']==b:
    for k in ['source_rows','source_ops','current_rows','current_ops']:assert q[k]==block[k],(num,q['field'],b,k)
    assert all(not r['unknown']for r in q['current_rows'])
 original_ops=[(op,arg)for _,op,arg in block['source_ops']];current_ops=[(op,arg)for _,op,arg in block['current_ops']]
 assert len(original_ops)=={4:56,5:90}[b]and len(current_ops)=={4:56,5:93}[b]
 if b==4:assert [(i,a,c)for i,(a,c)in enumerate(zip(original_ops,current_ops))if a!=c]==[(23,(18,[148,140]),(18,[136,140]))]
 positions={};controls={};pending=[];point=None;index=0
 for at,op,arg in block['source_ops']:
  if op==0x10:
   assert at==source[index]['offset'];positions[index]=point.copy();controls[index]=pending;pending=[];index+=1
  elif op==0x12:point=list(arg);pending.append(f'WINDOW {arg[0]},{arg[1]}')
  elif op==0x00:pending.append(f'WAIT {arg[0]}')
  elif op==0x11:pending.append('END 11')
  else:pending.append(arg)
 assert index==len(source)
 title={4:'무기·방어구·액세서리',5:'마테리아 장착과 능력치의 손익'}[b]
 out=[f'## {title} · TUTOR {b:02d}','', '| 원본 텍스트 ID · 주소 | 일본어 | 현재 한글 · 실제 명령 위치 | 번역안 | 바로 앞 원본 제어 | 판단 근거 및 확인 |','|---|---|---|---|---|---|']
 for row in source:
  i=row['index'];proposal,note,extra=plans[b,i];jp=row['japanese'];old_index=i if b==4 else alignment5[i];old=None if old_index is None else current[old_index]
  assert '\n'not in proposal and tokens(jp)==tokens(proposal),(b,i,'controls')
  pj,pk=punctuation(jp),punctuation(proposal)
  if(b,i)in variances:
   assert pj!=pk
   if(b,i)==(5,6):assert pj==[',',',','.']and pk==[',','.']
   else:assert pj[:-1]==pk[:-1]and pj[-1]=='.'and pk[-1]=='?'
   punctuation_variants.append({'block':b,'index':i,'source':pj,'proposal':pk,'reason':variances[b,i]})
  else:assert pj==pk,(b,i,'punctuation',pj,pk)
  assert literal(jp)==literal(proposal),(b,i,'English')
  assert re.findall(r'\d+',jp)==re.findall(r'\d+',proposal),(b,i,'numbers')
  assert jp.count('〜')==proposal.count('〜')
  check=extra.copy();px=width(proposal);x,y=positions[i]
  if x+px+16>320:
   warns.append([b,i,px,x,y]);check.append(f'원래 x={x} 기준 글꼴 추정 {px}px로 오른쪽 화면 경계 확인.')
  if(b,i)in variances:check.append(variances[b,i])
  if i in continuations[b]:check.append('원작의 미완·열거·연결 형태를 대조.')
  if old is None:check.append('현재 부속 블록에 이 원문 구간 미수록. 원문10개 누락 중 하나.')
  detail=note+(' '+' '.join(check)if check else'')
  oldcell='미수록'if old is None else code(old['korean'])+f' · K{old["index"]:02d} /0x{old["offset"]:04X}'
  out.append('| '+' | '.join([f'**T{i:02d}** · 0x{row["offset"]:04X}',code(jp),oldcell,code(proposal),code(' '.join(controls[i]))if controls[i]else'—',detail])+' |')
  exports.append({'fields':['MDS7_W2.DAT','JUNPB_2.DAT'],'discs':[1,2,3],'block':b,'text_index':i,'source_offset':row['offset'],'japanese':jp,'japanese_hex':row['hex'],'current_index':old_index,'current_offset':None if old is None else old['offset'],'current_korean':None if old is None else old['korean'],'text':proposal,'original_controls_before':controls[i],'source_window':positions[i],'reason':note,'checks':check,'status':'restored_missing'if old is None else'draft','apply':False})
 sections.append('\n'.join(out)+f"\n\n마지막 텍스트 뒤 원래 제어: `{' '.join(pending)}`.")
 manifests[b]={'source_ops':block['source_ops'],'current_ops':block['current_ops'],'trailing_source_controls':pending}
current_only=blocks[5]['current_rows'][3:9]
assert len(current_only)==6 and set(alignment5.values())-{None}==set(range(28))-{3,4,5,6,7,8}
appendix=['## 현재 한글에만 추가된 기본 조작 여섯 개','', '원작 TUTOR05에는 없는 현재 K03–K08이다. 현재 내용을 보존한 대조 기록이며 원작32개와 별도로 둔다. 제안·원본 제어에 임의로 합치지 않는다.','', '| 현재 ID · 주소 | 현재 한글 | 처리 |','|---|---|---|']
for row in current_only:appendix.append('| '+f'K{row["index"]:02d} ·0x{row["offset"]:04X}'+' | '+code(row['korean'])+' | 원작 이 블록에는 없음. 현재 기록 보존. |')
# 원문 일치26쌍, 부호만 다른 두 어구와 직접 인용의 한국어를 따로 확인한다.
retro=json.loads((workspace/'tutorial-voice-retrospective-57.json').read_text(encoding='utf-8'))
oldplans=[l.split('|',1)[0]for l in(workspace/'events-batch-04-tutorial.txt').read_text(encoding='utf-8').splitlines()if l]
for a,c in retro['same_raw_japanese_links']:assert plans[5,a][0]==oldplans[c],(a,c)
assert plans[5,10][0]==oldplans[15]+'…'
assert plans[5,14][0]==oldplans[19].replace('맞추고,','맞추고')
assert plans[5,18][0]==oldplans[23]=='그렇게, 어렵지는 않지?'
assert '『그렇게, 어렵지는 않지?』'in Path('outputs/06-7번가의-아침과-마테리아-설명.md').read_text(encoding='utf-8')
intro=(workspace/'native-tutorial-57-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 남은 사항

61개 원문과 현재 장비29·장착28개를 모두 읽고 제안을 대조했다. 원본146명령 중 텍스트61개와 버튼·창·종료85개는 원본 제어 목록 그대로 기록했다. 현재의149명령 배열을 원본과 같다고 표시하지 않는다. 현재의 창 좌표 차이, 기본 조작6개 추가·원문10개 누락·종료2개 재배열도 구별했다. 글리프 미해석은0개다.

원래 제어·… 개수·문장 연결·영어·숫자를 검사했으며, 앞서 설명한 세 곳의 부호 표현 차이는 원문과 제안을 모두 남겼다. 글꼴과 원래 x좌표 기준 오른쪽 화면 경계 확인 후보는 {len(warns)}개다. 실제 자동 보정·메뉴 출력·시범 흐름은 사용자의 구동 검수에서 확인한다. 폭 때문에 문장을 줄이거나 창을 임의로 옮긴 확정안은 없다. ROM 빌드·게임 실행은 하지 않았다.

필드 ID 커버리지는 **4,356 /13,118개,33.21%**로 그대로다. 별도 튜토리얼은138개에 이번61개를 더해 **199개 텍스트 명령**이다. 공통321개 중160개를 검토했고, 블록6–9의161개는 추출했지만 아직 전문 독해·번역 전이라 완료 수에 넣지 않았다. 기존 시범32개와 바레트 한 인용의 교정은 중복 가산하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join(sections)+'\n\n'+'\n'.join(appendix)+'\n\n'+outro
(workspace/'native-tutorial-57-review.md').write_text(result,encoding='utf-8')
(workspace/'native-tutorial-57-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'source_texts':61,'drafted':61,'blocks':[4,5],'source_ops_count':146,'current_ops_count':149,'block_controls':manifests,'current_text_alignment5':alignment5,'current_missing_original_ids5':list(range(22,32)),'current_only_text_indices5':list(range(3,9)),'current_only_rows5':current_only,'unmapped_current_glyphs':0,'original_english_numbers_controls':'passed','punctuation_differences_explicit':punctuation_variants,'same_original_byte_pairs_to_prior':retro['same_raw_japanese_links'],'same_phrase_punctuation_only_links':[[10,15],[14,19]],'linked_quote':['MDS7PB_1/TUTOR03/T23','commonTUTOR05/T18','MDS7PB_1/114'],'right_edge_checks':warns,'read_blocks':[1,2,3,4,5],'extracted_not_fully_read_blocks':[6,7,8,9],'tutorial_cumulative_text_commands':199,'field_unique_coverage_unchanged':4356}
(workspace/'native-tutorial-57-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('TUTOR04/05:61texts,146sourceops; rightedge',len(warns),'EXACTPAIRS',len(retro['same_raw_japanese_links']),'SOURCE MISSING10/CURRENTONLY6; cumulative199')
for q in warns:print(q)
