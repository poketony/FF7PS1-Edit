from pathlib import Path
import json,copy,re,csv,sys
from collections import Counter
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(f'events-extraction-ancients-temple-disc{d}.json')for d in(1,2,3)];scope=L('ancients-temple-scope-152.json')['maps'];B={r['string_id']:r for r in L('parallel-152-temple-entry-suggestions.json')if r['field']=='JTEMPLB.DAT'}
C={}
for r in D[0]['JTEMPLC.DAT']:
 i=r['string_id']
 if i in scope['JTEMPLC.DAT']and i in B and r['japanese']==B[i]['japanese']:C[i]=(B[i]['text'],'同原文')
for i,needle,rep in[(6,'!」{NEW}','!{NEW}'),(14,'맞아」{NEW}','맞아.{NEW}'),(22,'존재다」{NEW}','존재다.{NEW}'),(41,'않았어」{NEW}','않았어.{NEW}')]:
 assert needle in B[i]['text'];C[i]=(B[i]['text'].replace(needle,rep,1),'부호변이')
C[33]=('{CLOUD}\n「으……아……아……」','클라우드의 세 번 신음과 공백 없는 각 침묵을 보존. B의 같은 저장 문자열33은 직접 참조가 없지만 C33은 활성 참조이므로 이번 초안에 포함.')
C[55]=('{CAIT SITH}\n「안 되겠는데! 이거\n 하필 이럴 때 와 버렸네요!{NEW}\n「저는, {CAIT SITH}2호기입니다〜.\n 그럼, 잘 부탁드려요〜!」','B55와 뜻이 닿지만 あかん/こりゃ의 순서,たいへん/えらい,ほな의 유무와 미폐 인용이 다름. 첫 호흡과 그럼을 원작C에 맞추고 부탁 말투는 계열 유지.')
C[56]=('{CAIT SITH}\n「안 되겠는데! 이거\n 하필 이럴 때 와 버렸네요!{NEW}\n「저는, {CAIT SITH}2호기입니다〜.\n 친하게 지내 주세요〜!!」','C55와 동일한 첫 부분은 같게 옮김. B56의 なかようしてください와 C의 なかよくしてな는 실제 말끝 차이가 있으며 느낌표도 두 개. 같은 부탁의 뜻을 평준화된 마지막 줄로 합치지 않고 원래 두 느낌표·미폐 인용 유지.')
C[57]=('{CAIT SITH}\n「{CLOUD} 씨!!\n 뭐 하시는 거예요!!」','B57 なにしとんや와 C의 なにしてまんねん의 실제 말투 차이를 기록. 씨 호칭을 둔 다급한 존대 제지로 옮김. 특정 한국 지방 사투리를 새로 고정하지 않음.')
K={
0:('고대종의 신전','정식 지도명과 원작 내 반복 정본.'),
1:('{CLOUD}\n「열릴 리가 없겠지….\n 나중에 봐야겠군」','開くわけないか의 체념과 あとまわし의 나중으로 미룸. 현행의 잠김/되돌아가기라는 단정으로 바꾸지 않음.'),
2:('{CLOUD}\n「미지근해…」','なまあたたかい의 촉감 확인은 현행의 미지근해로 유지. 추가 불길함 설명을 대사에 넣지 않음.'),
3:('{CLOUD}\n「위험하군……」','짧게 위험을 감지하는 클라우드의 현재 말투 유지.'),
4:('{AERITH}\n「{CLOUD}……\n ……뒤에」','이름을 부르고 뒤를 알리는 두 멈춤을 유지. 원문에 없는 대상이나 사건을 설명하지 않음.'),
5:('{CAIT SITH}\n「기다리셨죠!!\n {CAIT SITH}입니다〜!」','おまちどうさん은 상대에게 더 기다리라는 말이 아니라 기다리게 한 뒤 등장하는 인사. 잠깐만요를 바로잡고 이름을 내세우는 경쾌한 서비스 말투와 늘임을 살림.'),
6:('{CAIT SITH}\n「나머지는\n 저에게 맡겨 주세요!」','뒤의 일을 맡겨 달라는 자청. 생동감 있는 존대 부탁으로 띄어쓰기를 정리하고 저에게의 조사는 줄이지 않음.'),
7:('{CAIT SITH}\n「그럼, 여러분\n 건강히 지내세요!」','떠나는 인사로서의 お元気で. 몸 건강히라는 직역 조각보다 상대를 향한 온전한 말로 옮김.'),
8:('{AERITH}\n「{CAIT SITH}……」','에어리스의 짧은 호명과 침묵 유지.'),
9:('{AERITH}\n「자, {CLOUD}….\n 뭐라도 말해 줘야지」','나서기 서툰 클라우드에게 건네는 부드러운 재촉. 한마디를 해 주어야 한다는 なにか/あげなきゃ를 살리고 원래 한 점 말줄임표 뒤 마침표도 보존.'),
10:('{CLOUD}\n「……이런 건 서툴러」','작별 인사와 감정 표현을 어려워하는 클라우드. 원작의 말하지 않은 이유를 길게 해설하지 않고 현행의 자연스러운 말 유지.'),
11:('{CAIT SITH}\n「음〜, 잘 알겠어요〜\n 저도 비슷한\n 기분이거든요」','클라우드의 어색함을 이해하며 자신도 비슷하다고 말함. 두 늘임을 복원하고 앞뒤 종결을 알겠어요/기분이거든요로 달리해 말맛을 살림.'),
12:('{AERITH}\n「맞다!\n 있잖아, 점 좀 봐줘」','작별 분위기를 환기하며 점을 부탁하는 에어리스. 현재의 원문에 없는 아를 덜고 다정한 부탁 유지.'),
13:('{CAIT SITH}\n「그러게요〜.\n 점도, 오랜만이네요」{NEW}\n「두근거리는데요〜\n 맞아도〜{CAIT SITH}\n 안 맞아도〜{CAIT SITH}」{NEW}\n「그럼, 무슨 점을 볼까요?」','それも의 지시 대상을 점으로 자연스럽게 받음. 当たるも八卦/当たらぬも八卦의 자리에 자기 이름을 넣는 익살과 의도적 반복을 보존. 이름 삽입 두 개·네 늘임·세 페이지 유지. 서로 이어지는 존대 어미는 달리함.'),
14:('{AERITH}\n「글쎄…….\n {CLOUD}와 내 궁합!」','어떤 점을 볼지 잠깐 고른 뒤 궁합을 제안하는 말. 단정적인 독백으로 고치지 않고 そうねえ의 망설임을 글쎄로 살림.'),
15:('{CAIT SITH}\n「그건, 비싸게 받겠는데요.\n 데이트 1번이면 돼요!」','캐트시가 값으로 데이트를 요구하는 능청. 가능성의 비싸겠네요보다 자기가 받는 가격이라는 뜻과 장난스러운 조건을 살림. 숫자1은 원문 유지.'),
16:('{CAIT SITH}\n「그럼, 시작합니다!」','점을 시작하는 선언을 경쾌한 정중체로 옮김.'),
17:('{CAIT SITH}\n「이건 안 되겠네요\n 차마, 말씀 못 드리겠어요」{NEW}\n「{TIFA} 씨한테\n 미안하잖아요」','말을 못 한다는 ちょっと는 수량의 약간이 아니라 주저함. 티파를 배려하는 척 궁합을 뜸들이는 말맛을 살림. 관계의 객관적 결론이나 연애 확정 설명은 보태지 않음.'),
18:('{AERITH}\n「안 돼!\n 알려 줘!」{NEW}\n「절〜대로\n 안 놀랄 테니까」','말하지 않겠다는 거절을 받아들이지 않는 에어리스의 재촉. 앞의 두 명령은 의도된 빠른 반복. 늘인 절대로와 뒤에 이어지는 이유 말끝을 유지.'),
19:('{CAIT SITH}\n「그래요?\n 그럼, 말씀드릴게요」{NEW}\n「좋은데요.\n 두 분의 궁합은, 딱 맞아요!」{NEW}\n「{AERITH} 씨의 별과\n {CLOUD} 씨의 별!\n 멋진 미래가 약속되어 있어요!」{NEW}\n「{CLOUD} 씨\n 저는, 사회자든 중매인이든 스파이든\n 뭐든 할게요〜」{NEW}\n「그때는\n 꼭, 불러 주세요」','찰떡궁합/딱의 불필요한 의미 중복을 피하고 두 사람의 별과 미래가 약속되어 있다는 점괘의 단정을 그대로 남김. 이는 캐트시의 예언이지 후속 사건까지 보장한 작가 서술이 아님. 사회자/중매인/스파이라는 직함의 익살, 나중에 자신을 불러 달라는 소망을 줄이지 않음.'),
20:('{CAIT SITH}\n「스파이인 저를\n 믿어 주셔서, 감사합니다!」{NEW}\n「정말로, 정말로……\n 다녀오겠습니다!」','おおきに는 감사이며 현행의 정말로!라는 끊긴 감사 누락을 바로잡음. 다음 ほんまに/ほんまに는 의도적으로 같은 말 두 번이므로 정말로를 반복. 두 번의 진심이 끝맺지 못한 채 다녀오겠다는 인사로 이어지는 감정을 보존.'),
21:('{AERITH}\n「힘내\n {CAIT SITH}!!」','떠나는 캐트시를 격려하는 짧은 말과 두 느낌표 유지.')}
assert set(C)==set(scope['JTEMPLC.DAT'])and set(K)==set(scope['KURO_12.DAT'])
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
refs=[];allmodern=[]
for edition in['Remake','Rebirth']:
 for csvrow,r in enumerate(csv.DictReader((pipeline/'원본자료/리메이크-리버스'/f'{edition}.csv').open(encoding='utf-8-sig',newline='')),2):allmodern.append({'edition':edition,'csv_row':csvrow,**r})
refids={'$C2710_MAIN_1800_1900_00_cat','$C3110_MAIN_6400_1500_00_cat','$C3110_MAIN_6400_1510_00_cat','$C2610_MAIN_2000_0110_00_cat','$GONGE_QST_04_0800_0400_00_cat','$WORLD_PCV_01_0300_2500_00_cat','$C3010_MAIN_2600_0900_00_ntk','$ev_mako5_8010_0140_blt_0','$ev_mako5_8010_0140_blt_1','$C2410_MAIN_2700_1100_00_red'}
refs=[{k:r.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for r in allmodern if r['id']in refids]
assert refids<={r['id']for r in refs}
rows=[];var=[];hexvar=[];warn=[];stats=Counter();rawexact=[]
for m,proposal in[('JTEMPLC.DAT',C),('KURO_12.DAT',K)]:
 for i in scope[m]:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,why=proposal[i]
  if m=='JTEMPLC.DAT':
   if why=='同原文':why=B[i]['reason']+' JTEMPLBの同じ発話と原文が文字単位で一致するため韓国語も同一。'.replace('JTEMPLBの同じ発話と原文が文字単位で一致するため韓国語も同一。','JTEMPLB의 같은 발화와 원문이 글자 단위로 같아 한국어도 동일하게 유지.')
   elif why=='부호변이':why=B[i]['reason']+' B와 실제 문구는 같고 첫 페이지 닫는 인용 대신 마침표(C14/22/41),또는 인용 누락(C6)이 다름. 어휘는 유지하고 원래 부호만 구별.'
  for key in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[key],ensure_ascii=False,sort_keys=True)for v in by.values()})==1,(m,i,key)
  assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'control/punctuation/literal',punct(jp),punct(ko))
  assert jp.count('〜')==ko.count('〜'),(m,i,'wave',jp,ko)
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'space')
  checks=[]
  if len({v['korean']for v in by.values()})>1:var.append([m,i]);checks.append('현재 한글의 디스크별 차이를 모두 JSON에 보존. 실제 화면 오류를 본 확인은 아님.')
  elif len({v['patched_hex']for v in by.values()})>1:hexvar.append([m,i]);checks.append('현재 표시문은 같지만 원시 hex 디스크 차이 보존.')
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warn.append([m,i,px,win,cur]);checks.append(f'기본 이름 추정{px}px/현행 최소 창{win}px. 원작 호흡·조사·반복을 줄이지 않고 표시 폭 확인 필요.')
  selectedrefs=B[i]['official_reference_rows']if m=='JTEMPLC.DAT'and i in B else refs
  closed=re.findall('「([^「」]*)」',jp);exact=[q for q in allmodern if q['jp_text']==jp or q['jp_text']in closed]
  if exact:rawexact.append({'field':m,'string_id':i,'rows':[{k:q.get(k)for k in['edition','file','id','jp_text','kr_text']}for q in exact]})
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':why,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':selectedrefs,'status':'draft-provisional-speaker'if m=='JTEMPLC.DAT'and i in[25,28,29,30,31]else'draft','final_wording_held':False,'root_reviewed':True,'apply':False})
  stats['keep'if ko==r['korean']else'edit']+=1
  if re.search(r'手に[い入]れた!',jp)and m!='JTEMPLC.DAT' or m=='JTEMPLC.DAT'and i==8:
   assert'손에 넣었다!'in ko;stats['acquisition']+=1
assert len(rows)==74 and stats['acquisition']==1 and not any(r['ask']for r in rows)
save('events-batch-155-proposals.json',rows);save('events-batch-155-checks.json',{'direct_rows':74,'stats':dict(stats),'current_text_variants':var,'current_same_decoded_hex_variants':hexvar,'original_all3_JP_hex_refs_equal':True,'current_unmapped_glyphs':0,'source_controls_newlines_spaces_punctuation_English_numbers_waves':True,'width_warnings':warn,'raw_exact_candidates':rawexact,'official_reference_rows_saved':len(refs),'same_event_official_full_transplants':0,'source_read74':True,'current_all3_read74':True,'runtime_checked':False,'apply':False,'no_build_or_execution':True});save('temple-cait-official-references-155.json',refs)
manual=[]
for m in['JTEMPLC.DAT','KURO_12.DAT']:
 manual.append('['+m.removesuffix('.DAT')+']')
 for r in rows:
  if r['field']==m:manual.append(str(r['string_id'])+'|'+r['text'].replace('\n','↵')+'|'+r['reason']+('|'+'|'.join(r['checks'])if r['checks']else''))
(w/'events-batch-155.txt').write_text('\n'.join(manual)+'\n',encoding='utf8')
print('155 draft74',dict(stats),'currentvariants',len(var),'hexonly',len(hexvar),'width',len(warn),'over',sum(x[2]>x[3]for x in warn),'rawexact',len(rawexact),'refs',len(refs),'not published')
