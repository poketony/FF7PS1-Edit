from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,csv,sys
w=Path('work');prefix='parallel-153-temple-maze-'
L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
S=L('ancients-temple-scope-152.json')['maps']
maps=['KURO_1.DAT','KURO_2.DAT','KURO_3.DAT','KURO_4.DAT','KURO_5.DAT','KURO_6.DAT','KURO_7.DAT','KURO_10.DAT','KURO_11.DAT']
D=[L(f'events-extraction-ancients-temple-disc{d}.json')for d in (1,2,3)]
T=[L(f'ancients-temple-event-scripts-disc{d}-152.json')for d in (1,2,3)]
inputs=[f'events-extraction-ancients-temple-disc{d}.json'for d in(1,2,3)]+[f'ancients-temple-topology-disc{d}-152.json'for d in(1,2,3)]+[f'ancients-temple-event-scripts-disc{d}-152.json'for d in(1,2,3)]
hashes={n:sha256((w/n).read_bytes()).hexdigest()for n in inputs}
base=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스')
modern=[];counts={}
for ed in ['Remake','Rebirth']:
 rs=list(csv.DictReader((base/f'{ed}.csv').open(encoding='utf-8-sig')));counts[ed]=len(rs)
 modern +=[{'edition':ed,**r}for r in rs]
refids=['$Item_M_IND_004','$item_hiatel','$bt_AirBuster_Rocket04','$Item_E_ACC_1002','$Item_W_TSW_0006','$menu_Loading_Character_Tseng_Title','$C3210_MAIN_2500_0200_00_cat','$C2810_MAIN_1500_1500_00_red','$C2810_MAIN_1500_2300_00_csn','$ev_slu5b_4120_0040_art_1','$pv_slu5b_3352_0050_art_0','$C3230_MAIN_4200_0300_00_art','$C3320_MAIN_0600_0700_00_red','$C2910_MAIN_2800_0200_00_cat','$CHADL_QST_05_0700_0600_00_red']
refs={r['id']:{k:r[k]for k in ['edition','file','id','jp_actor','kr_actor','jp_text','kr_text']}for r in modern if r['id']in refids}
assert set(refs)==set(refids)
capacity='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'
recovery='HP/MP가 회복됐다!'
nap='「졸려졸려……」'
rest=nap+'\n    쉰다\n    기록\n    볼일은 없어'
# Each text was drafted against its actual Japanese, then read aloud in Korean.
P={
'KURO_1.DAT':{
0:('고대종의 신전','원작 표제 유지. Rebirth의 동일 신전 이름을 포함한 정식 문장에서 표기를 확인.'),
1:('{BARRET}\n「휘유〜!\n 이게 고대종의 신전이냐!」','넓고 복잡한 내부를 본 바레트의 놀람과 휘파람 섞인 감탄. 기존 이것이는 딱딱해 대화체로 다듬고 늘임을 보존.'),
2:('{BARRET}\n「우욱〜 장난이 아니군.\n 현기증이 나겠어!」{NEW}\n「어이! {CLOUD}!\n 길을 잃지는 말라고!」','미궁에 어지러워하는 육체 반응 뒤 길잡이에게 당부하는 바레트의 거친 말투. 두 페이지와 감탄·늘임을 보존.'),
3:('{AERITH}\n「말이… 마음이… \n 여기에, 가득 있어」','思い는 남겨진 이들의 생각과 마음으로 읽음. 첫 줄 말더듬듯 느끼는 호흡과 끝 공백을 보존하며 지식이나 정보로 환원하지 않음.'),
4:('{YUFFIE}\n「우햐〜!\n 이거, 만만치 않겠는데」{NEW}\n「나…눈이 핑핑 돌기 시작했어」','어지러워지기 시작한 유피의 호들갑. 뒤에 놓인 アタシ는 한국어 발화가 자연스럽도록 같은 줄 앞의 나로 옮겼으며 원문 말줄임 한 개와 페이지 구조는 유지.'),
5:('{CID}\n「젠장!젠장!젠장!\n 대체 뭐 하는 곳이야, 여기는!」','クソッ 세 번은 의도적인 같은 욕설 반복이다. 현행의 세 종류 욕설로 갈라 놓지 않고 시드의 성질 급한 연타를 유지.'),
6:('{CAIT SITH}\n「헤〜, 엄청 넓네요.\n 왠지, 정신이 아득해질 것 같아요」','気が遠くなる는 정신머리가 없어짐이 아니라 넓이에 압도되어 아득해짐. 캐트시의 경쾌한 감탄과 부드러운 존댓말을 구별하고 한국 지역 방언을 새로 지정하지 않음.'),
7:('{VINCENT}\n「출구가 없군….\n 이제 돌아갈 수 없다」','출구가 없다는 관찰과 되돌아갈 수 없다는 경고. 빈센트의 절제된 단문, 원문 … 뒤 마침표를 유지.'),
8:('{RED XIII}\n「킁킁……\n 여기 좋은 냄새가 나」{NEW}\n「코스모 캐니언에서와 똑같은\n 별의 냄새야」','クンクン의 냄새 맡는 소리를 복원. 코스모 캐니언과 별을 잇는 감각을 어린 레드의 구어로 살리고 두 문장 끝을 나/야로 구별. 지명은 칵테일이 아닌 같은 실제 장소의 Rebirth 대사를 근거로 채택.'),
9:('{TIFA}\n「신기한 곳이네.\n 우리를, 반겨 주는 걸까?」','환영받는 듯한 느낌을 질문으로 남겨 실제 환영 여부를 확정하지 않음. 티파의 부드러운 관찰과 호기심.'),
10:('{AERITH}\n「……{CLOUD}!\n 여기, 여러모로 힘들 것 같지만…」{NEW}\n「포기하지 마!\n 힘내자, 응!」','미궁의 어려움을 알면서 클라우드를 북돋는 에어리스. なげだす는 내팽개치기보다 도전을 포기함이며 원문의 친근한 ね를 응으로 살림. 정식 응원 대사는 말투 참고만.'),
11:('{CLOUD}\n「봉인되어 있다……?\n 어쩐지, 그리운 말이군」','響き는 봉인되어 있다는 말의 울림. 실제 소리가 들렸거나 특정 과거 사건의 기억이 되살아났다고 확정하지 않고 클라우드의 건조한 감상을 유지.'),
13:('『럭키』 마테리아를 손에 넣었다!','같은 럭키 마테리아의 Remake 원시 전체 이름 ラッキー→럭키 직접 확인. 획득 문구는 사용자 정본.'),
14:('『에텔 터보』를 손에 넣었다!','Remake 동일 아이템의 エーテルターボ→에텔 터보를 정확한 띄어쓰기로 채택. 획득 정본.'),
15:('『마인드 업』을 손에 넣었다!','マインドアップ 전체 이름의 정식 한국어 직접 근거를 확보하지 못해 현행 명칭을 잠정 유지. マインドフレア의 부분 어휘를 전체 공식명으로 삼지 않음.'),
16:(capacity,'동일 원문의 소지 한도 정본 두 문장을 복원. 마테리아를 하나 이상 버리라는 현행만으로 한도 원인이 누락되지 않도록 함.'),
17:('『트라이던트』를 손에 넣었다!','같은 시드 무기 전체 이름의 정식 한국어 직접 근거 미확인. 현재의 음역을 잠정 유지.'),
18:('『로켓 펀치』를 손에 넣었다!','원문의 전체 로켓 펀치 명칭을 유지. Remake ロケットパンチ→로켓 펀치는 에어 버스터의 공격이며 이 바레트 무기와 같은 대상의 공식명 근거는 아니다.'),
19:('『리본』을 손에 넣었다!','Remake 동일 액세서리의 원시 이름 リボン→리본 직접 확인. 획득 정본 유지.')},
'KURO_2.DAT':{
0:('고대종의 도구점','원문 표제를 옮기고 현행 끝의 임의 공백 둘을 원문대로 제거. 별도 정식 지역명 근거는 미확인.'),
1:(nap,'ねむねむ는 졸음의 표현. 먹는 소리인 현행 냠냠을 바로잡고 졸려를 되풀이하는 가벼운 잠꼬대 맛을 유지. 실제로 깊이 잠들었는지는 단정하지 않음.'),
2:(nap+'\n    물건을 살 수 있나?\n    쉬게 해 줘\n    기록하고 싶은데\n    볼일은 없어','첫 잠꼬대는1과 같은 원문·같은 번역. 물건/휴식/기록/볼일없음 네 선택지의 순서와 첫 질문 부호를 유지. 記録는 인물이 말하는 기록 표현으로 남김.'),
3:('{CLOUD}\n「여기는 고대종의 신전이다.\n 쉽게 돌아갈 수는 없어」{NEW}\n「그래도, 괜찮을까?」\n    생각이 바뀌었다\n    기록한다','저장 선택 앞 클라우드의 경고. 気が変わった를 단순 아니오로 바꾸지 않고 마음이 바뀌었음을 살림. もどる의 방향을 원문보다 구체화하지 않음.'),
6:(recovery,'원래 영어 HP/MP와 회복 상태를 유지. 같은 원문인3/34·7/7과 동일한 시스템 문구로 통일.'),
7:('{AERITH}\n「응!\n 드디어, 만났네」{NEW}\n「미안해.\n 기다려 줬구나」','오래 기다린 정신체를 만난 에어리스의 친근한 응답과 미안함. 待っててくれた의 기다려 준 의미를 살림. 공식 また会えたね와 やっと会えたね는 실제 낱말이 달라 통째로 옮기지 않음.'),
8:('{AERITH}\n「저들은 고대종의 정신체야」{NEW}\n「아주〜 오랫동안, 별로 돌아가지 않고\n 이 신전을 지키고 있어」','별로 돌아가지 않은 채 지키는 존재라는 원작 설명. 지식 파일이나 평범한 살아 있는 노인으로 바꾸지 않고 기간의 늘임도 유지.'),
9:('{AERITH}\n「기나긴 세월에 저들은\n 말을 잃어버린 거야」{NEW}\n「아니, 처음부터 말은 필요 없었어.\n 신전에 남은 이들의\n 목적은 하나였으니까」','말을 잃었다는 첫 판단을 곧바로 말이 필요 없었다고 고치는 흐름. 정신체들의 단일 목적은 이 줄에서 구체화하지 않음. 접속·이유·페이지를 보존.'),
10:('{AERITH}\n「있잖아, 알려 줘!」','정신체에게 더 말해 달라는 친근한 부름. 기계적인 저기/가르쳐 주기보다 에어리스의 대화 호흡으로 옮김.'),
11:('{AERITH}\n「안 돼, 그 이상은 모르겠어.\n 겁이 나는 거야……?」{NEW}\n「세피로스가 신전에 있어서?\n 아니면, 다른 일 때문이야?」','해석의 한계를 인정하고 두 가능성을 묻는다. 두려움의 원인과 정신체 의도를 확정하지 않으며 몸이 떨린다는 외형 묘사로 바꾸지 않음.'),
13:('『은옥철포』를 손에 넣었다!','銀玉鉄砲 전체의 정식 한국어 직접 근거를 확보하지 못해 기존 명칭을 잠정 유지. 팬 표기를 공식 근거로 격상하지 않음. 획득 표현만 정본 통일.')},
'KURO_3.DAT':{
0:('고대종의 신전','동일 원문 표제는 같은 번역. D1 현행의 끝 공백 셋은 원문에 없으므로 추가하지 않음.'),
1:('{AERITH}\n「후우〜〜\n 해냈네!」','위기를 넘긴 에어리스의 안도. 연속된 늘임 둘을 보존.'),
2:('{CLOUD}\n「괜찮아?\n 확실히, 힘이 들기는 했군」','こたえた는 부담이 몸에 와닿았다는 말. 험한 장소에 대한 단순 평가보다 힘들었다는 감각을 살림. 상태를 먼저 묻는 클라우드의 짧고 건조한 말투.'),
3:('{AERITH}\n「앗……{CLOUD}.\n 큰일이야!!」','에어리스의 다급한 부름. 현행에서 하나로 줄어든 느낌표 둘을 원문대로 복원.'),
4:('{AERITH}\n「어서, 이쪽으로!」','재촉하며 방향을 가리키는 こっち를 이쪽으로로 옮김.'),
5:('{AERITH}\n「고대종의 지식이 가득해」{NEW}\n「아니, 지식 같은 게 아니야.\n 그래……의식……살아 있는 마음……」','知識라고 느꼈다가 意識와 살아 있는 마음으로 바로잡는다. 지식과 의식을 동의어로 섞지 않고 지식 자체를 비하하는 따위라는 말도 피함.'),
6:('{AERITH}\n「뭔가, 말하고 싶어 해」','정신체가 무언가 전하고 싶어 한다는 감지. 정확한 내용은 아직 모름. 자연스러운 띄어쓰기와 구어를 사용.'),
7:('{AERITH}\n「미안해, 무슨 말인지 모르겠어」','전하려는 마음을 느끼지만 내용을 이해하지 못하는 에어리스의 부드러운 고백. 감지와 해독 능력을 구별.'),
8:('{AERITH}\n「응?」','뜻을 들으려다 놀라 되묻는 에어리스. 일본어 발음 엣을 그대로 남기지 않음.'),
9:('{AERITH}\n「뭐〜라고?」','말을 더 들으려는 되물음. 물음과 늘임 하나 보존.'),
10:('{AERITH}\n「……위험?\n 사악한……의식?」','5의 意識와 같은 핵심 낱말은 의식으로 유지. 위험과 사악함 모두 질문으로 남겨 이해한 정도를 확정하지 않음.'),
11:('{AERITH}\n「응? 보여 준다고?\n 보여 줄 거야?」','見せる와 見せてくれる를 제안을 듣고 다시 확인하는 두 질문으로 구별. 보여 달라는 일방적인 명령으로 바꾸지 않음.'),
12:('{AERITH}\n「보였어?」','見えた는 환영이 보였는지 확인하는 말. 단순히 주의해서 봤는지 묻는 뜻과 구별.'),
13:('{BARRET}\n「그래, 똑똑히 봤지」','바레트는 확인한 사실을 자신 있게 답한다. 이 어절은 현대의 다른 사건 대사 전체를 옮긴 근거가 아님.'),
14:('{TIFA}\n「……보였어」','티파가 동료에게 조용히 답하는 말. 현행의 불필요한 존댓말을 동료 간 말투로 조정.'),
15:('{RED XIII}\n「봐, 봤어」','보였냐는 질문에 실제 見た로 답하는 어린 레드의 말더듬. 같은 동사 형태로 평준화하지 않음.'),
16:('{CAIT SITH}\n「똑똑히 보였어요.\n 청도, 봉변을 당했군요」','캐트시의 존댓말과 청에게 닥친 災難을 살림. 방금 본 환영의 사정에 대한 반응이며 청의 사망을 확정하는 말이 아님. 이름은 정식 청.'),
17:('{YUFFIE}\n「기분 나쁘네〜!」','환영에 꺼림칙해하는 유피의 즉각적인 반응. 늘임을 유지하고 문자 ~로 바꾸지 않음.'),
18:('{VINCENT}\n「고대종이 보여준 환영인가……」','원문 의미·빈센트의 절제된 말투에 맞는 현행 유지. 단정이 아니라 환영의 성격을 짚는 물음.'),
19:('{CID}\n「어이어이!\n 대체 무슨 장치를 해 놓은 거냐?」','シカケ는 이 현상을 일으킨 장치나 작동 원리에 대한 물음. 속임수라는 기만 평가로 좁히지 않고 시드의 기술자다운 투박한 반응으로 옮김.'),
20:('{CLOUD}\n「……벽화가 있는 방은 어디지?」','목표인 벽화의 방을 묻는 클라우드. 한국어에서는 벽화가 있는 방으로 자연스럽게 풀되 별도 장소를 뜻하지 않음.'),
21:('{AERITH}\n「거의 다 왔어, 이제」','もうすぐ의 가까워짐과 ね의 부드러운 확인. 현재처럼 쉼표를 모두 지우거나 모호한 조사로 처리하지 않음.'),
22:('{CLOUD}\n「세피로스가 있는 거지?」','세피로스의 존재를 확인하는 질문. 현재 한글에서 사라진 물음표를 복원.'),
23:('{CLOUD}\n「녀석이 무슨 생각을 하든\n 여기서 끝이야」{NEW}\n「내가 쓰러뜨리겠어!」','何を考えようと는 무슨 생각이든이지 계략만을 뜻하지 않는다. 이어지는 내가라는 자임과 동료들의 우리가라는 응답이 맞물리도록 유지.'),
24:('{BARRET}\n「우리가, 쓰러뜨리는 거겠지?」','직전 클라우드의 내가 쓰러뜨리겠어를 우리가로 고치는 바레트의 응수. 한국어에서 우리가, 겠지라는 어색한 연결을 피하려고 생략된 서술어를 앞 문장대로 복원.'),
25:('{TIFA}\n「우리도 있잖아」','티파의 동료 의식과 따뜻한 지적. 원문의 私たちだって를 줄여 나 혼자라는 말로 만들지 않음.'),
26:('{RED XIII}\n「나를 잊지 마!」','레드도 자신을 빼지 말라는 어린 항의. 직접 목적격을 살리고 말라구식 불필요한 옛 표기를 정리.'),
27:('{CAIT SITH}\n「쉽게 쓰러뜨릴 수 있을까요……」','동료들과 달리 성공을 염려하는 캐트시. 倒す를 단순 상대하기로 약화하지 않고 질문 같은 여운은 원문의 말줄임으로 유지.'),
28:('{YUFFIE}\n「나랑은 상관없지만 말이야.\n 그래도, 뭐, 도와는 줄게」','관계없다면서도 거들겠다는 유피의 얄미운 허세. 객관적인 무관심이나 서사 밖의 사실로 확정하지 않고 手をかしてやる의 생색을 살림.'),
29:('{VINCENT}\n「…………」','빈센트의 말없는 반응. 말줄임 수를 줄이거나 새로운 설명을 넣지 않음.'),
30:('{CID}\n「오, 좋구만!\n 젊은 녀석은 그래야지」','젊은이의 기세를 반기는 시드의 노인 흉내 섞인 호쾌함. 현행의 원문에 없는 암은 덧붙이지 않음.'),
31:('『변화』 마테리아를 손에 넣었다!','へんか 마테리아 전체 명칭의 정식 한국어 직접 근거 미확인. 현행 변화 잠정 유지. Rebirth 사투리 まへんか에 들어간 검색 문자열은 이 마테리아 근거가 아님.'),
32:(capacity,'1/16과 동일 원문이므로 한도 정본 동일 적용. 현행 M-MAX는 원래 영어가 아니므로 보존 대상 영문으로 오인하지 않음.'),
33:(rest,'2/1·2/2 및7/6과 같은 잠꼬대를 같은 한국어로 처리. 휴식/기록/볼일없음 세 선택지 순서와 앞 공백 보존.'),
34:(recovery,'2/6·7/7과 같은 원문·같은 시스템 문구. 원래 HP/MP와 느낌표 유지.')},
'KURO_4.DAT':{
0:('시간의 거대한 구멍','時の大穴의 큰 구멍이라는 원문 뜻을 보이는 잠정 표제. 정식 한국어 직접 근거는 미확인. 원작의 다른 지명 大空洞과 같은 원문이라고 주장하지 않음.'),
1:('    +5분\n    ー10분\n    +35분\n    ー50분\n    +1시간25분\n    ー1시간40분\n    +5시간55분\n    ー7시간\n    취소','증감값·단위·아홉 선택지와 앞 공백을 보존. 원문의 ー는 여기서 시간 감소 부호 역할이며 현행 ASCII 하이픈으로 임의 치환하지 않음.'),
2:('「나는, 시간의 파수꾼이다.\n 고대종의 지식을 구하는 자여.\n 나의 시간을 다스려, 길을 만들어라」','我와 我が는 단수 자칭. 파수꾼이 시계의 시간을 제어해 길을 만들도록 요구하는 격식 있는 말투. 현행 우리들 두 군데를 바로잡음.'),
3:('「지식을 구하는 자여, 무엇을 바라느냐?」\n    {CYAN}시간을 앞으로 돌린다\n    {GREEN}시간을 거슬러 돌린다','앞으로/거슬러 가는 방향을 조작 선택지에 분명하게 옮김. 질문과 두 색상 코드는 순서까지 보존.'),
4:('「시간의 흐름은, 어느 정도를 바라느냐?」\n    {CYAN}아주 조금\n    {GREEN}적당히\n    {PURPLE}넉넉히{WHITE}\n    취소','ほんの少し/そこそこ/たっぷり의 양 차이와 취소를 구별. とりけし를 되돌리기로 바꿔 선택 취소 기능을 흐리지 않음.'),
5:('「……때가 무르익었다……\n 나아가거라」','時は満ちた의 엄숙한 허가를 살림. 파수꾼은 질문과 명령을 고풍스러운 어미로 말하되 우리들이라는 다수 화자로 만들지 않음.'),
6:('△버튼:파수꾼에게 맡긴다\n〇버튼:룰렛 회전\n✕버튼:지금 나아간다!','현행이 빈 안내 세 줄을 원문대로 복원. △자동 위임/〇회전/✕진행을 구별하며 원래 버튼 기호와 콜론·느낌표 보존.'),
7:('〇버튼:스톱!','원문과 맞는 현행 유지. 원래 버튼 기호와 느낌표를 보존.'),
8:('△버튼:직접 움직인다\n〇버튼:룰렛 회전\n✕버튼:지금 나아간다!','自分で動かす의 수동 조작을 직접 움직임으로 옮기고6과 같은 나머지 두 안내는 동일하게 맞춤.'),
9:('△버튼:시간을 거슬러 돌린다\n〇버튼:시간을 앞으로 돌린다\n✕버튼:지금 나아간다!','3의 방향 선택과 같은 문구로 앞/뒤 조작을 구별.6·8의 동일 진행 문구도 그대로 사용.')},
'KURO_5.DAT':{
0:('고대종의 신전','같은 원문 표제는 동일 번역. 원문에 없는 현행 끝 공백 제거.'),
1:('{AERITH}\n「이 분위기는……」','원문과 에어리스의 위험 감지에 맞는 현행 유지.'),
2:('{BARRET}\n「한판 붙겠군!」','전투를 눈치챈 바레트의 짧고 거친 반응. 시스템의 전투 안내처럼 건조하게 만들지 않음.'),
3:('{TIFA}\n「온다!」','くるわ는 적이 다가온다는 경고. 감탄사처럼 읽히는 현행 와를 바로잡음.'),
4:('{CAIT SITH}\n「한판 붙게 생겼네요!」','バトルやで의 눈앞 싸움을 알리는 캐트시. 편한 존댓말로 즉각적인 상황 반응을 살림.'),
5:('{VINCENT}\n「싸움인가……」','戦い라는 빈센트의 절제된 관찰. 바레트·캐트시와 말투를 구별.'),
6:('{YUFFIE}\n「아〜아!\n 오지 말걸 그랬어」','원문의 늘임과 괜히 왔다는 유피의 후회. 불필요한 주어를 보태지 않음.'),
7:('{RED XIII}\n「나, 싸울 생각에 몸이 떨려」','ムシャぶるい는 싸움을 앞둔 몸의 흥분. 단순 용기 충만이 아니라 떨리는 육체 반응이며 겁먹었다는 뜻으로도 바꾸지 않음.'),
8:('{CID}\n「어디 한번 해보자고!」','やったるでい의 거친 기세를 시드다운 구어로 옮김. 새로운 적 이름·위협은 넣지 않음.'),
9:('『못 박힌 배트』를 손에 넣었다!','Remake 동일 클라우드 무기의 원시 전체 이름 釘バット→못 박힌 배트를 정식 그대로 적용. 조사·띄어쓰기까지 보존하고 획득 정본 사용.')},
'KURO_6.DAT':{
0:('고대종의 신전','같은 원문 표제는 같은 번역.'),
1:('『프린세스 가드』를 손에 넣었다!','같은 무기의 정식 한국어 직접 근거는 미확인이라 현행 명칭을 잠정 유지. EC 공식 일본어 자료의 에어리스 무기 プリンセスガード 반복은 확인했지만 한국어 표기의 증거는 아니다. 원문 『』 복원.'),
2:('『소라고둥』을 손에 넣었다!','法螺貝 전체의 정식 한국어 직접 근거는 미확인. 소라 껍데기를 가리키는 현행 이름의 고동을 고둥으로 다듬은 잠정안. 원문 『』와 획득 정본 유지.'),
3:('『라스트 엘릭서』를 손에 넣었다!','전체 ラストエリクサー의 정식 한국어 직접 근거 미확인. 현행 띄어쓰기를 잠정 유지하고 원문 『』로 복원. 다른 エリクサー의 부분 일치만으로 공식 전체 명칭이라고 하지 않음.')},
'KURO_7.DAT':{
0:('고대종의 신전','같은 원문 표제는 같은 번역.'),
1:('{AERITH}\n「아!\n 잠겨 있어」{NEW}\n「안 되겠네.\n 붙잡아야겠어!」','잠금 상태와 파수꾼을 잡아야 한다는 판단을 구별. 잠겨져라는 중복 피동을 정리하고 에어리스의 활기 있는 해결 의지를 살림.'),
2:('{AERITH}\n「이래저래 힘드네」\n    그러게\n    돌아가고 싶어','에어리스와 클라우드의 짧은 지친 대화. 긍정 응답과 돌아가고 싶다는 응답의 차이·순서를 보존.'),
3:('{AERITH}\n「참자 참자.\n 이런 고생도, 웃으며 이야기할 날이 올 거야」{NEW}\n「그러니까, 힘내자!」','がまんがまん의 의도적 반복과 미래를 향한 격려. 에어리스가 품은 희망을 특정 결말의 성취가 보장된 객관 서술로 설명하지 않음. 문장 길이 때문에 조사를 자르지 않음.'),
4:('{AERITH}\n「그러게.\n 그래도, 이제 얼마 안 남았으니까!」','돌아가고 싶다는 클라우드의 마음을 받아 주면서도 계속 가자고 북돋음. 실제 선택 결과3/4 분기는 원본 ASK 뒤를 확인.'),
6:(rest,'3/33과 원문 전체·제어·선택지가 같아 번역도 완전히 동일하게 유지. 같은 졸음 표현을 먹는 소리로 해석하지 않음.'),
7:(recovery,'같은 HP/MP 회복 원문을2/6·3/34와 동일한 시스템 문구로 유지.'),
8:('『목장갑』을 손에 넣었다!','軍手의 뜻을 살린 현재 이름은 잠정 유지. 같은 티파 무기의 공식 한국어 전체명 직접 근거 미확인. 원문 『』와 손에 넣었다! 정본을 복원.'),
9:('문의 잠금이 풀렸다!!','원문의 뜻과 맞는 현행 유지. 느낌표 둘 보존.'),
10:('「문 열쇠를 들고 달아난 파수꾼은 일정한 경로로\n 이동합니다」{NEW}\n「들어가는 문과 나오는 문의 관계를 기억해\n 파수꾼이 나타날 위치를 추리해서\n 붙잡아 주세요」{NEW}\n「그리고 그리고\n 화면 왼쪽의 턱에서 아래쪽 단으로\n 뛰어내릴 수 있습니다」','일정한 이동 경로와 입구/출구 관계를 기억해 위치를 추리하는 안내. 단순 생각하라는 말로 압축하지 않고, 화면 왼쪽 단차에서 아래 단으로 뛰어내림을 정확하게 옮김. それからそれから의 반복도 유지.'),
12:('【〇버튼】을 눌러 아래 단으로 점프!','원문의 버튼·목표 단·점프 동작과 【】를 보존. 아래층이라는 건물 층수로 단정하지 않음.')},
'KURO_10.DAT':{0:('고대종의 신전','같은 원문 표제는 같은 번역. 원문에 없는 현재 끝 공백 하나 제거.')},
'KURO_11.DAT':{0:('고대종의 신전','같은 원문 표제와 맞는 현행 유지.')}
}
assert {m:list(P[m])for m in maps}=={m:S[m]for m in maps}
# Established metric helper reads glyph/font data only. It never writes a ROM.
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline')
sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig')
exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
# Helper defines tokens(), width(); comparisons protect content, not literary decisions.
punct=lambda s:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',s).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda s:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',s))
refmap={}
for m in maps:
 if m not in ['KURO_2.DAT','KURO_4.DAT']:refmap[m,0]=['$C3210_MAIN_2500_0200_00_cat']
refmap.update({('KURO_1.DAT',6):['$C2910_MAIN_2800_0200_00_cat'],('KURO_1.DAT',8):['$C2810_MAIN_1500_1500_00_red','$C2810_MAIN_1500_2300_00_csn'],('KURO_1.DAT',10):['$pv_slu5b_3352_0050_art_0','$C3230_MAIN_4200_0300_00_art'],('KURO_1.DAT',13):['$Item_M_IND_004'],('KURO_1.DAT',14):['$item_hiatel'],('KURO_1.DAT',18):['$bt_AirBuster_Rocket04'],('KURO_1.DAT',19):['$Item_E_ACC_1002'],('KURO_2.DAT',8):['$ev_slu5b_4120_0040_art_1'],('KURO_3.DAT',16):['$menu_Loading_Character_Tseng_Title'],('KURO_5.DAT',9):['$Item_W_TSW_0006'],('KURO_7.DAT',3):['$pv_slu5b_3352_0050_art_0','$C3230_MAIN_4200_0300_00_art']})
rows=[];stats=Counter();diff=[];hexonly=[];warn=[];calls=[];script_evidence=[];rawmatches=[]
provisional={('KURO_1.DAT',15),('KURO_1.DAT',17),('KURO_1.DAT',18),('KURO_2.DAT',0),('KURO_2.DAT',13),('KURO_3.DAT',31),('KURO_4.DAT',0),('KURO_6.DAT',1),('KURO_6.DAT',2),('KURO_6.DAT',3),('KURO_7.DAT',8)}
acq=[]
for m in maps:
 for i in S[m]:
  ds={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=ds['1'];jp=r['japanese'];ko,reason=P[m][i];checks=[]
  for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in ds.values()})==1,(m,i,k)
  assert all(not v['unmapped_korean_glyphs']for v in ds.values())
  assert tokens(jp)==tokens(ko),(m,i,'controls',tokens(jp),tokens(ko))
  assert punct(jp)==punct(ko),(m,i,'punct',punct(jp),punct(ko))
  assert jp.count('〜')==ko.count('〜'),(m,i,'wave')
  for fn in [lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  assert literal(jp)==literal(ko) and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'english/numbers')
  if len({v['korean']for v in ds.values()})>1:
   diff.append([m,i]);checks.append('현재 디스크1과2·3 추출문이 다름. 일부는 글리프 해독 차이 가능성이 있어 화면 오류로 단정하지 않으며 원시 hex·현재문을 각각 보존.')
  elif len({v['patched_hex']for v in ds.values()})>1:hexonly.append([m,i])
  if '手にいれた!'in jp:assert '손에 넣었다!'in ko;acq.append([m,i])
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
   pagejp=jp.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');pageko=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');start,end=raw[4:6];n=end-start+1
   # Window header macros do not occupy visible rows; the extractor's ASK row count does.
   visible_jp=[x for x in pagejp if not re.fullmatch(r'\{(?:CLOUD|BARRET|TIFA|AERITH|RED XIII|CID|YUFFIE|VINCENT|CAIT SITH)\}',x)]
   assert len(pagejp)-n==start or len(visible_jp)-n==start,(m,i,'askstart',start,len(pagejp),n)
   assert [len(s)-len(s.lstrip(' '))for s in pagejp[-n:]]==[len(s)-len(s.lstrip(' '))for s in pageko[-n:]]
   calls.append({'field':m,'string_id':i,**ask});checks.append('ASK '+ask['bytes']+' / '+ask['at'])
  wins=[z['width']for v in ds.values()for z in v['patched_windows']]or[z[1][2]for v in ds.values()for z in v['reference_windows']if z]
  px=width(ko);win=min(wins,default=320);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):
   warn.append({'field':m,'string_id':i,'proposal_px':px,'minimum_current_window_px':win,'current_disc1_px':cur,'over':px>win});checks.append(f'기본 이름 글꼴 추정 {px}px / 세 디스크 최소 현행 창 {win}px. 조사·정식 문구를 줄이지 않고 폭 검수 필요.')
  if (m,i)in provisional:checks.append('동일 대상의 정식 한국어 전체 명칭 직접 근거 미확인: 잠정 표기.')
  if (m,i)==('KURO_4.DAT',0):checks.append('大穴 표제는 시간의 거대한 구멍 잠정안. 현행 시간의 공동 및 시간의 큰 구멍 대안과 문체 최종 대조 필요.')
  if (m,i)==('KURO_1.DAT',4):checks.append('뒤의 アタシ를 같은 줄 앞의 나로 이동하여 한국어 발화 호흡을 조정. 의도 없는 조사 삭제는 하지 않음.')
  if (m,i)==('KURO_1.DAT',11):checks.append('なつかしい響き의 그리움과 말의 울림 해석은 잠정. 특정 회상·메타 농담의 확정 근거로 쓰지 않음.')
  for ref in r['original_references']:
   lines=T[0][m].splitlines();off=ref['script_offset'].replace('0x','').lower();ix=next((j for j,line in enumerate(lines)if line.lower().startswith(off+':')),None)
   if ix is not None:script_evidence.append({'field':m,'string_id':i,'reference':ref,'context':lines[max(0,ix-3):ix+4]})
  # Raw entire-source or paired speech only; never remove punctuation/spacing differences.
  bodies=[jp]+re.findall('「([^「」]*)」',jp)
  for q in modern:
   if q['jp_text'] in bodies:
    rawmatches.append({'field':m,'string_id':i,'edition':q['edition'],'id':q['id'],'jp_text':q['jp_text'],'kr_text':q['kr_text'],'same_event_confirmed':False})
  stats['keep'if ko==r['korean']else'edit']+=1
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_by_disc':{d:v['korean']for d,v in ds.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in ds.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in ds.items()},'current_references_by_disc':{d:v['patched_references']for d,v in ds.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[refs[k]for k in refmap.get((m,i),[])],'status':'draft-provisional'if(m,i)in provisional else'draft','final_wording_held':(m,i)in [('KURO_4.DAT',0)],'apply':False})
assert len(rows)==102 and len(calls)==9 and len(acq)==13
lookup={(r['field'],r['string_id']):r for r in rows}
assert lookup['KURO_3.DAT',33]['text']==lookup['KURO_7.DAT',6]['text']
assert all(lookup[m,i]['text']==recovery for m,i in [('KURO_2.DAT',6),('KURO_3.DAT',34),('KURO_7.DAT',7)])
assert all(lookup[m,i]['text']==capacity for m,i in [('KURO_1.DAT',16),('KURO_3.DAT',32)])
assert lookup['KURO_1.DAT',5]['text'].count('젠장!')==3
assert '킁킁……'in lookup['KURO_1.DAT',8]['text']and '정신체' in lookup['KURO_2.DAT',8]['text']
assert '지식 같은 게 아니야' in lookup['KURO_3.DAT',5]['text']and '의식' in lookup['KURO_3.DAT',10]['text']
assert '나는,'in lookup['KURO_4.DAT',2]['text']and '나의 시간' in lookup['KURO_4.DAT',2]['text']
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in hashes.items())
checks={'scope':{m:S[m]for m in maps},'rows':102,'stats':dict(stats),'original_all3_JP_hex_refs_equal':True,'current_text_variants':diff,'current_same_decoded_hex_variants':hexonly,'current_unmapped_glyphs':0,'current_decode_oddities_not_claimed_as_observed_screen_errors':True,'source_and_current_all3_full_text_read':True,'controls_LF_NEW_names_colors_buttons_preserved':True,'leading_trailing_spaces_preserved':True,'punctuation_preserved_under_basic_JA_KR_conversion':True,'original_English_and_numbers_preserved':True,'wave_marks_preserved':True,'time_adjustment_long_mark_minus_four_preserved':True,'ask_calls':calls,'ask_call_count':9,'ask_row_count':8,'acquisitions':acq,'acquisition_count':13,'identical_original_reprises_same_Korean':True,'Cid_three_identical_swears_preserved':True,'Aeris_cognition_knowledge_consciousness_distinguished':True,'Tseng_death_not_inferred':True,'time_guardian_I_not_we':True,'width_warnings':warn,'width_warning_count':len(warn),'width_over_count':sum(x['over']for x in warn),'provisional_locations':[list(x)for x in sorted(provisional)],'final_wording_held':[['KURO_4.DAT',0]],'reference_tables_scanned':counts,'raw_entire_or_closed_utterance_exact_candidates':rawmatches,'same_event_full_transplants':0,'normalization_as_sole_match_proof':False,'official_name_full_matches_used':[['ラッキー','럭키','$Item_M_IND_004'],['エーテルターボ','에텔 터보','$item_hiatel'],['リボン','리본','$Item_E_ACC_1002'],['釘バット','못 박힌 배트','$Item_W_TSW_0006'],['ツォン','청','$menu_Loading_Character_Tseng_Title']],'input_cache_hashes_unchanged':hashes,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
evidence={'selection':{m:S[m]for m in maps},'original_and_current_read_counts':{'original_locations':102,'current_all3_locations':102},'official_rows':list(refs.values()),'literal_name_searches':{ed:{term:sum(term in r['jp_text']for r in modern if r['edition']==ed)for term in ['古代種の神殿','古代種の道具屋','時の大穴','ねむねむ','ラッキー','エーテルターボ','マインドアップ','トライデント','ロケットパンチ','リボン','銀玉鉄砲','へんか','釘バット','プリンセスガード','法螺貝','ラストエリクサー','軍手']}for ed in ['Remake','Rebirth']},'script_reference_contexts':script_evidence,'raw_exact_candidates':rawmatches,'wording_related_not_direct_same_scene':True,'temple_source_current_cache_hashes':hashes,'public_sources':[{'url':'https://www.jp.square-enix.com/topics/detail/3287/','publisher':'Square Enix','date':'2024-11-07','finding':'FFVII Ever Crisis의 에어리스 전용 무기 プリンセスガード가 공식 일본어 이름으로 재등장. 한국어 이름은 이 자료에 없고 원작과 효과·등급까지 동일하다는 뜻은 아님.'}],'related_work_official_Korean_name_direct_evidence_not_obtained':['マインドアップ','トライデント','銀玉鉄砲','へんか','プリンセスガード','法螺貝','ラストエリクサー','軍手'],'modern_item_rocket_punch_is_enemy_attack_not_same_weapon':True,'full_same_event_transplants':0,'Aeris_never_claimed_omniscient':True,'Aeris_hope_not_objective_future_guarantee':True,'star_return_original_spirits_exception_not_erased_by_modern_general_lifestream_line':True,'approved_Korean_spacing':['라이프 스트림','흑 마테리아'],'neither_lifestream_nor_black_materia_in_selected102_actual_text':True,'apply':False,'runtime_checked':False,'no_build_or_execution':True}
for name,obj in [('suggestions.json',rows),('checks.json',checks),('evidence.json',evidence)]:
 path=w/(prefix+name);assert not path.exists(),str(path);path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('153',len(rows),dict(stats),'ASK9/8rows ACQ13','currentVariants',len(diff),'sameDecodedHex',len(hexonly),'width',len(warn),'over',sum(x['over']for x in warn),'rawexact',len(rawmatches),'references',len(refs))
print('over locations',[(x['field'],x['string_id'],x['proposal_px'],x['minimum_current_window_px'])for x in warn if x['over']])
