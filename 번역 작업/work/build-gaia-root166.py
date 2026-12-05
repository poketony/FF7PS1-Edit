from pathlib import Path
import json,copy,re,sys
from collections import Counter
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(f'events-extraction-glacier-cliff-disc{d}.json')for d in(1,2,3)];scope={m:ids for m,ids in L('glacier-cliff-scope-165.json')['maps'].items()if m.startswith(('GAIA','GAIIN'))};assert sum(map(len,scope.values()))==48
foot={
0:('절벽 기슭','絶壁のふもと의 자연스러운 현행 표제를 잠정 유지. 같은 지명의 정식 한국어 직접 근거는 미확인.'),
1:('{CLOUD}\n「우리가 길을 확보할게.\n 뒤따라와 줘」','먼저 길을 확보하고 따라와 달라는 클라우드의 역할 분담. 来てくれ의 부탁을 살리고 동료에게 하는 구어로 옮김.'),
2:('{BARRET}\n「잠깐 말이야, 생각해 봤는데\n 들어 주지 않겠냐?\n   뭔데?\n   나중에 해 줘','생각을 꺼내는 바레트의 머뭇거림과 부탁. 원문의 닫는 인용이 없는 형식을 유지하고 선택지 둘의3칸 공백·순서를 보존. あとにしてくれ를 나중에라는 조각으로 줄이지 않음.'),
3:('「……이런 풍경을 보고 있으면 말이야\n 자연이라는 건\n 정말, 대단하다는 생각이 들어」{NEW}\n「이런 데서 살라고 하면\n 나는, 두말 않고 봐달라고\n 대답할 거야……」{NEW}\n「하지만, 만약 살게 된다면\n 분명, 이리저리 궁리해서 살기 편하게\n 만들려고 할 것 같아」','ballet/4 MES0x06c8의 바레트 사색. 자연의 위대함을 느끼면서도 살라고 하면 봐달라고 할 자신, 그래도 살면 궁리할 인간의 적응을 세 단계로 옮김. 工夫의 궁리는 다음4의 미드가르와 이어짐. 원문 세 쉼표·세 페이지 유지.'),
4:('「사람들이 그렇게 궁리해서\n 끝내 만들어 낸 게\n …………미드가르인 건가」{NEW}\n「그렇게 생각해 버리면\n 신라의 모든 게 나쁘다고는\n 할 수가 없어져……」','ballet/4 MES0x06db로3과 이어짐. 인간의 적응이 미드가르로 이어진다는 놀라움과 신라를 통째로 부정할 수 없게 되는 불편함. 이것을 신라 면죄나 기업 옹호의 정답으로 해설하지 않으며 원래 긴 침묵4개를 복원.'),
5:('「우오오오오오오!!」','ballet/4 MES0x06ee의 감정적 포효. 원문 う+작은ぉ3/お3의 여섯 늘인 모음을 우+오6으로 살려 현재의 웃음 같은 부히히히기기기를 바로잡음. 원작 느낌표 둘 유지.'),
6:('「내가 어쩌다가, 이런 생각을!\n 신라가 나쁘지 않다고!?」','직전의 신라 평가를 스스로 놀라며 되받는 바레트. オレとしたことが의 자기 당황과 강한 반문을 살림. 앞의 성찰을 객관적 면죄로 확정하지 않음.'),
7:('{BARRET}\n「이런 곳에 서 있으면 말이야……」{NEW}\n「별이 우리 편은 아니라는\n 생각이 들지 않냐?」{NEW}\n「물론 적 같은 건 아니지만 말이야.\n 뭐랄까, 인간 따위는\n 거들떠도 안 본다고 할까……」','ballet/1 MES0x064f. 별을 위한 싸움과 별이 인간을 우선하지 않는 듯한 느낌의 긴장. 적은 아니라는 명시도 유지해 별이 인간을 미워한다는 설정으로 바꾸지 않음. 바레트의 구어적 사색과 미완의 어미를 살림.'),
8:('{TIFA}\n「이런 눈보라쯤은, 끄떡없어!\n 그렇게라도 말하지 않으면……이제……」','말로라도 버티려는 티파의 허세와 지침. 현행의 후우라는 새 숨소리로 もう를 바꾸지 않고 끊기는 말로 남김.'),
9:('{RED XIII}\n「절벽을 다 오르면\n 어떻게 되어 있을까? 보고 싶다〜」','정상 너머가 궁금한 어린 레드의 호기심. 끝의 원래 늘임을 되살리고 미지의 장소에 대한 기대를 살림.'),
10:('{YUFFIE}\n「으〜, 이렇게 추운 곳은\n 이제, 못 버티겠어!!」','추위에 질린 유피의 즉각적인 불평. 앞 늘임·중간 쉼과 느낌표 둘을 모두 보존.'),
11:('{CID}\n「젠자〜앙!\n 하늘을 날 수만 있으면 말이야, 절벽 따위는\n 휘〜〜익 넘을 텐데!」','시드의 날 수 없는 답답함과 비행이라면 쉽게 넘는다는 허풍. クッソ〜ィ의 길게 터지는 욕, ヒュ〜〜ッ의 휘파람 같은 속도를 한국어 소리로 살려 세 물결표 유지. 폭 때문에 하늘이나 조사를 덜지 않음.'),
12:('{VINCENT}\n「절벽 너머에는\n 무엇이 있을까……」','빈센트가 조용히 미지를 헤아리는 현재 의미를 살리고 너머의 장소를 새로 설명하지 않음.'),
13:('{CAIT SITH}\n「이건, 비밀 정보인데요.\n 루퍼스 씨도\n 곧 도착할 거예요」','ヒミツ情報는 비밀이라는 말만이 아니라 정보임을 밝히는 캐트시의 정보원 말투. 원래 さん은 씨로 남기고 앞뒤 존대 어미를 달리함. 정식 루퍼스 표기를 채택.'),
14:('「이제 절벽에는 갈 수 없어!\n 포기해!!」','재진입 불가를 말하는 익명 경고. 원문 느낌표1/2개와 두 줄 유지. 실제 지형이나 게임 오류를 추측해 덧붙이지 않음.'),
15:('「파티원을 바꾸시겠습니까?」\n    예\n    아니오','メンバーチェンジ는 파티원 교체 안내로 옮김. 원래 두 선택지 순서·공백·물음표 보존.')}
extra={
('GAIA_1.DAT',1):('      \n     도','체온 숫자를 위한 비어 있는 첫 줄·6칸/5칸 공백과 度의 단위만 도로 번역. 원문에 없는 ℃나 숫자는 덧붙이지 않음.'),
('GAIA_2.DAT',1):('{CLOUD}\n「막다른 길이군」','길이 이어지지 않는다는 클라우드의 관찰. 통행 금지의 뜻으로 과장하지 않음.'),
('GAIA_2.DAT',2):('   위로 간다\n   아래로 간다\n   오른쪽으로 간다','세 방향 선택을 원문의 순서·3칸 들여쓰기로 보존. 進む의 이동 동작을 각각 남김.'),
('GAIA_2.DAT',3):('   오른쪽으로 간다\n   아래로 간다','오른쪽/아래 순서를 유지하고 다른 방향 선택과 같은 어휘를 사용.'),
('GAIA_2.DAT',5):('      \n     도','GAIA1/1과 같은 원문·같은 체온 단위/공백. 동적 숫자는 번역 범위가 아님.'),
('GAIA_31.DAT',1):('   위로 간다\n   왼쪽으로 간다\n   오른쪽으로 간다','방향과 선택지 순서·3칸 공백 보존, GAIA2와 같은 이동 동사.'),
('GAIA_31.DAT',2):('   위로 간다\n   아래로 간다\n   오른쪽 아래로 간다','대각선 오른쪽 아래를 단순 오른쪽과 구별. 세 선택지·3칸 공백 보존.'),
('GAIA_31.DAT',3):('      \n     도','같은 체온 단위의 세 번째 원문을 같은 한국어와 공백으로 유지.'),
('GAIIN_1.DAT',1):('『재블린』을 손에 넣었다!','ジャベリン의 현행 이름을 잠정 유지. 같은 시드 무기의 정식 한국어 직접 출전은 미확인. 획득 정본 적용.'),
('GAIIN_1.DAT',2):('『리본』을 손에 넣었다!','Remake $Item_E_ACC_1002의 같은 액세서리 リボン→리본 직접 확인. 사용자 획득 정본으로 얻었다를 정리.'),
('GAIIN_2.DAT',1):('「바위를 떨어뜨리시겠습니까?」\n    떨어뜨린다\n    그만둔다','질문과 실행/취소의 두 선택지 순서·4칸 공백 보존. 등장인물의 대사로 근거 없이 이름을 넣지 않음.'),
('GAIIN_3.DAT',1):('『스피드 업』을 손에 넣었다!','スピードアップ 전체 아이템명 공식 한국어 직접 근거 미확인. 기존 잠정 표기와 획득 정본 유지.'),
('GAIIN_3.DAT',2):('『엘릭서』를 손에 넣었다!','기존에 직접 확인한 같은 아이템 エリクサー→엘릭서 정본과 획득 문구 유지.'),
('GAIIN_4.DAT',1):('『인핸스 소드』를 손에 넣었다!','エンハンスソード 전체 무기의 정식 한국어 직접 근거 미확인. 현행 이름을 잠정 유지하며 팬 표기를 공식으로 승격하지 않음.'),
('GAIIN_5.DAT',1):('『라스트 엘릭서』를 손에 넣었다!','ラストエリクサー 전체의 직접 공식 한국어 미확인. 기존 잠정 이름과 손에 넣었다! 정본 유지. 엘릭서 부분 일치만으로 공식 전체명이라 하지 않음.'),
('GAIIN_5.DAT',2):('『열화의 팔찌』를 손에 넣었다!','烈火の腕輪 전체 액세서리의 직접 공식 한국어 미확인. 자연스러운 기존 뜻 번역을 잠정 유지하고 획득 정본 적용.'),
('GAIIN_5.DAT',3):('「아래 방으로 뛰어내리시겠습니까?」\n   아니오\n   예','실행 선택보다 아니오가 먼저인 원래 순서와3칸 공백을 보존. 취소를 예로 바꾸지 않음.'),
('GAIIN_6.DAT',1):('「으윽……\n 으아〜〜악!!」','익명 비명의 두 줄·두 연속 늘임·느낌표 둘을 보존. 화자를 새 이름으로 확정하지 않음.'),
('GAIIN_7.DAT',2):('HP/MP가 회복됐다!','원래 영어 HP/MP와 기발행 동일 원문의 시스템 정본을 유지.')}
canonical_save='【세이브 포인트】\n메뉴를 열고{PURPLE}「세이브」{WHITE}를 선택하면\n게임의 상태를 저장할 수 있습니다.'
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
refs=L('parallel-166-gaia-root-exact-term-references.json')['rows'];rows=[];stat=Counter();var=[];hexvar=[];warn=[]
for m,ids in scope.items():
 for i in ids:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese']
  if m=='GAIAFOOT.DAT':ko,why=foot[i]
  elif m.startswith('GAIA_')and i==0:ko,why='가이아의 절벽','同じガイアの絶壁を 같은 잠정 한글로 유지. 직접 정식 지명 근거는 미확인. 현재 추출의 상이위의챙챠를 실제 화면 오류라고 단정하지 않음.'.replace('同じガイアの絶壁を','같은 원문 ガイアの絶壁을')
  elif m.startswith('GAIIN_')and i==0:ko,why='절벽 내부','같은 원작 표제 絶壁内部를 동일한 한국어로 유지한 잠정 표제. 원문 내부를 구체적 새 공간으로 해설하지 않음.'
  elif(m,i)in[('GAIIN_3.DAT',3),('GAIIN_7.DAT',1)]:ko,why=canonical_save,'동일 원작 저장 안내의 정본·색상·줄 전환을 그대로 적용.'
  else:ko,why=extra[m,i]
  for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1,(m,i,k)
  assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'code/punctuation/literal',punct(jp),punct(ko))
  assert jp.count('〜')==ko.count('〜'),(m,i,'waves')
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'space')
  checks=[]
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in[jp,ko]];st,en=raw[4:6];n=en-st+1;assert len(pg[0])-n==st
   assert[len(s)-len(s.lstrip(' '))for s in pg[0][-n:]]==[len(s)-len(s.lstrip(' '))for s in pg[1][-n:]];stat['ask_calls']+=1
  if len({v['korean']for v in by.values()})>1:var.append([m,i]);checks.append('현재 문구의 세 디스크 변이를 모두 보존. 실제 화면 오류를 관찰한 확인은 아님.')
  elif len({v['patched_hex']for v in by.values()})>1:hexvar.append([m,i]);checks.append('같은 현재문구의 hex 디스크 차이를 보존.')
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warn.append([m,i,px,win,cur]);checks.append(f'기본 이름 추정{px}px / 현행 최소창{win}px. 조사·독백 호흡·늘임을 자르지 않고 확인 필요.')
  stat['keep'if ko==r['korean']else'edit']+=1
  if'手にいれた!'in jp:assert'손에 넣었다!'in ko;stat['acquisition']+=1
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':why,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':refs,'status':'draft-provisional-name'if i==0 or'잠정'in why else'draft','root_reviewed':True,'apply':False})
assert len(rows)==48 and stat['acquisition']==7
save('parallel-166-gaia-root-suggestions.json',rows);save('parallel-166-gaia-root-checks.json',{'rows':48,'stats':dict(stat),'current_text_variants':var,'current_same_decoded_hex_variants':hexvar,'original_JP_hex_refs_all3_equal':True,'current_unmapped_glyphs':0,'source_controls_newlines_spaces_punctuation_English_numbers_waves':True,'width_warnings':warn,'official_reference_rows':len(refs),'same_event_official_full_transplants':0,'source_current_all3_full_text_read48':True,'no_manual_global_or_output_written':True,'runtime_checked':False,'apply':False,'no_build_or_execution':True})
save('parallel-166-gaia-root-evidence.json',{'selection':scope,'source_role_refs':{str(r['string_id']):r['original_references']for r in rows if r['field']=='GAIAFOOT.DAT'and r['string_id']in[2,3,4,5,6,7]},'Barret_ecology_reading':'人間の工夫→ミッドガル→神羅全体悪と言えなくなる→自己反発。星は味方ではなく敵でもなく人間を相手にしていないような感覚。人物の相反する思いを残し、神羅免罪や星の敵意と断定しない。','official_refs':'work/parallel-166-gaia-root-exact-term-references.json','web_search_limit':'관련 작품 검색은 동일 무기/액세서리의 공식 한국어 직접 자료를 확보하지 못함. 팬 위키/블로그와 다른 작품의 유사 이름은 공식 출전으로 채택하지 않음.','provisional_names':['ガイアの絶壁','絶壁のふもと','絶壁内部','ジャベリン','エンハンスソード','スピードアップ','ラストエリクサー','烈火の腕輪'],'input_cache_hashes_not_modified':True,'new_coverage_not_yet_published':0,'no_build_or_execution':True})
print('166본체48초안',dict(stat),'현재변이',len(var),'hex단독',len(hexvar),'폭',len(warn),'초과',sum(v[2]>v[3]for v in warn),'발행/장부/수동미작성')
