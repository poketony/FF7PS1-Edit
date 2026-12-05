from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,csv,re,sys
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(f'events-extraction-forgotten-capital-disc{d}.json')for d in(1,2,3)]
scope0=L('forgotten-capital-scope-157.json')['maps'];scope={m:scope0[m]for m in['LOSIN1.DAT','LOSIN2.DAT','LOSIN3.DAT','LOSINN.DAT']};assert sum(map(len,scope.values()))==135
inputfiles=[f'events-extraction-forgotten-capital-disc{d}.json'for d in(1,2,3)]+[f'forgotten-capital-{kind}-disc{d}-157.json'for kind in['topology','event-scripts']for d in(1,2,3)];inputhash={f:sha256((w/f).read_bytes()).hexdigest()for f in inputfiles}
cap='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'
savepoint='【세이브 포인트】\n메뉴를 열고{PURPLE}「세이브」{WHITE}를 선택하면\n게임의 상태를 저장할 수 있습니다.'
shared={
12:('{CLOUD}\n「……윽」','급작스러운 감각에 짧게 신음하는 현재 표현 유지.'),
13:('{CLOUD}\n「……고대종의 언어?」','언어인지 되묻는 물음. 티파의 意識와 같은 낱말로 평준화하지 않음.'),
14:('{CLOUD}\n「……안 돼.\n 나는, 알아들을 수 없어」','おれにはわからない는 말을 알아들을 수 없다는 뜻. 나에게는 알 수 없다는 현행의 어색한 주술 호응을 바로잡고 두 끝말도 다르게 함.'),
15:('{CLOUD}\n「……윽, 또인가」','같은 감각이 다시 온 데 대한 짧고 건조한 반응. 쉼표 뒤 띄어쓰기 정리.'),
16:('{CLOUD}\n「의식 속으로 흘러들어 와……\n ……고대종의 언어인 건가?」','의식으로 흘러드는 감각을 서술하면서도 고대종의 언어인지는 질문으로 남김. 원문 이상의 텔레파시 원리나 화자를 단정하지 않음.'),
17:('{TIFA}\n「꺄앗!?」','갑작스러운 접촉에 놀라는 티파의 현재 감탄과 두 부호 유지.'),
18:('{TIFA}\n「……고대종의 의식?」','意識는 의식. 클라우드의 言葉와 구별하고 질문은 확정 서술로 바꾸지 않음.'),
19:('{TIFA}\n「……미안해.\n ……나는……알아들을 수 없어」','사과 뒤 자신의 해독 한계를 고백하는 조심스러운 티파. 현행 나에겐 알 수 없어의 주술을 자연스럽게 정리하고 침묵 세 위치 유지.'),
20:('{TIFA}\n「꺄앗!?\n 또?」','다시 느끼는 감각에 놀라는 짧은 반응 유지.'),
21:('{TIFA}\n「머릿속에 직접 말을 걸어 와……\n 이건, 고대종의 의식?」','語りかけてくる의 이쪽을 향해 말을 건다는 방향을 살림. 말뜻을 모두 알아듣는다는 설명을 덧붙이지 않음.'),
22:('{CID}\n「우왓!」','시드의 짧고 거친 놀람은 현재 표현 유지.'),
24:('{CID}\n「고대종 양반아\n 이 몸은, 당신이 무슨 말을 하고 싶은 건지\n 도통 모르겠다고」','さんよぉ는 다소 능청스러운 호명,オレ様는 잘난 이 몸으로 살림. 원문의 あんた가 가진 단복수를 새로 확정하지 않고,さっぱりわからない를 완전히 알 수 없다라는 직역 대신 도통 모르겠다고 옮김.'),
25:('{CID}\n「으앗!\n 또냐, 어이」','うわっち의 놀람을 한국어 감탄으로 옮김. 실제 열에 데었다는 상태는 보태지 않고 시드의 투박한 말끝 유지.'),
26:('{CID}\n「누구냐? 이 몸의 머릿속을\n 들여다보려는 놈은?\n 설마, 고대종의 의식이?」','のぞこうとする는 머릿속을 들여다보려 함. 끼어듦이라는 현행 요약보다 동작을 복원하고 의식이라는 어휘와 질문 세 개를 지킴.'),
75:('{CLOUD}\n「살펴볼 시간은 없어」','조사 보고의 표현보다 눈앞을 살펴볼 여유가 없다는 짧은 구어. 같은 원작 세 맵에서 동일하게 적용.')}
L2={
0:('잊혀진 도시','Rebirth의 동일 지명 忘らるる都→잊혀진 도시 직접 근거. 원문에 없는 현재 끝 공백은 제거.'),
6:('『가드 업』을 손에 넣었다!','같은 전체 아이템명의 공식 한국어 직접 근거 미확인. 앞선 RKT_I/17·UTAPB/41의 잠정 가드 업과 통일하고 획득 정본 유지.'),
92:('{CLOUD}\n「모두, 내 말을 들어 줘」','동료들을 향해 긴 고백을 시작하는 부름. 축약된 들려 줘가 아니라 자신의 말을 들어 달라는 원문 방향을 살림.'),
93:('{CLOUD}\n「나는 니블헤임에서 태어난\n 전직 솔저 {CLOUD}다」','흔들리는 자기를 익숙한 신상 소개로 확인하려는 발화. 직후 동료들의 새삼스럽다는 반응을 위해 선언체를 유지. 정식 솔저 표기 채택하되 후반 진실을 미리 반영해 전직 일반병으로 고치지 않음.'),
94:('{CLOUD}\n「세피로스와 결판을 내려고\n 여기까지 왔어」','위하여라는 번역투를 구어로 다듬고 세피로스와 결판을 내러 온 여정을 분명히 함. 자기 소개의 다 다음 끝말은 왔어로 바꿈.'),
95:('{BARRET}\n「……무슨 말을 하려는 거야?」','바레트가 갑작스러운 자기 소개의 의도를 묻는 말. 원문에 없는 노인 같은 게냐를 버리고 동료 간 거친 평어로 정리.'),
96:('{TIFA}\n「……왜 그래?」','どうしたの의 다정한 상태 확인. LOSINN46의 같은 핵심 발화와 왜 그래를 맞춤.'),
97:('{RED XIII}\n「……응?」','어린 레드의 짧은 되물음 유지.'),
98:('{CID}\n「전에도 들었다고」','이미 들었다는 시드의 무뚝뚝한 응수. 원문과 현행 말투가 맞아 유지.'),
99:('{YUFFIE}\n「이런 때에, 왜?」','どして의 뜻을 무슨이라는 미완 지시어로 흐리지 않고 왜로 옮김. 유피의 짧고 즉각적인 의문.'),
100:('{CAIT SITH}\n「아니, 갑자기 격식을 차리시고.\n 무슨 일 있어요?」','あらたまって는 새삼 격식을 갖추는 태도. 갑자기 새삼스럽게라는 추상적 중복보다 갑자기 격식을 차리시고라는 실제 말로 옮김. 화났다는 정색으로 좁히지 않고 캐트시의 가벼운 존대를 유지. D2·3의 뭐에요 차이도 별도 보존.'),
101:('{VINCENT}\n「……그렇군」','빈센트의 짧은 인정은 현재 유지. 같은 원문인118도 동일.'),
102:('{CLOUD}\n「나는 내 의지로 여기까지\n 왔다……그렇게 생각했어」{NEW}\n「하지만……」','자기 의지였다는 확신을 과거의 믿음으로 돌리는 고백. 의식과 의지를 혼동하지 않고,왔다는 진술 뒤 생각했어로 뒤집는 호흡을 유지.'),
103:('{CLOUD}\n「……솔직히 말할게.\n 나는 내가 무서워」','영웅처럼 보이려던 자세에서 자기 자신을 두려워한다고 털어놓는 말. 내 자신의 추상 명사보다 내가 무섭다는 직접적인 고백과 부드러운 약속형 말할게를 선택.'),
104:('{CLOUD}\n「……내 안에는\n 내가 모르는 부분이 있어」{NEW}\n「나는 세피로스에게 흑 마테리아를\n 건네주고 말았어」','내부의 모르는 부분과 실제로 흑 마테리아를 넘긴 사건을 분리해 잇는다. 번역자가 진짜 자아의 수나 신경학적 원인을 확정하지 않음.'),
105:('{CLOUD}\n「모두가 말려 주지 않았다면\n {AERITH}를 이 손으로……」{NEW}\n「……그런 내가 내 안에 있어.\n 내가 아닌 내가」','친구들이 말려 준 덕분이라는 くれ의 관계를 살림. 에어리스에게 무엇을 할 뻔했는지는 원문처럼 끝맺지 않고,나/내가 아닌 나의 의도된 반복을 유지.'),
106:('{CLOUD}\n「그러니까 나는 이제 이 여행을 그만두는 게\n 나을지도 몰라」{NEW}\n「끔찍한 일을 저질러 버릴지도\n 모르니까」','旅をやめる는 여행 중단이지 여행 일반을 하지 않음이 아니다. とんでもないこと는 동료에게 위해를 끼칠지 모르는 문맥의 끔찍한 일로 옮기고 두 가능성을 확정하지 않음.'),
107:('{CLOUD}\n「하지만, 나는 갈 거야」{NEW}\n「5년 전, 내 고향을 불태우고\n 방금 {AERITH}를 죽이고\n 그리고 이 별을 파괴하려는\n 세피로스를……나는 용서하지 않겠어」','たった今의 방금과 殺し의 능동적 죽임을 복원. D1현재의 죽게 만든으로 책임을 간접화하지 않음. 許さない를 용서하지 않겠다는 의지로 살리고,바로 뒤 가야만 한다는 의무와 구별.'),
108:('{CLOUD}\n「나는……\n 나는, 가야만 해」','俺は의 의도적 두 번 반복을 나는/나는으로 유지. 확신을 붙잡으려는 고백이므로 효율 때문에 두 번째를 난으로 줄이지 않음.'),
109:('{CLOUD}\n「……부탁이 있어」','동료에게 의지하기 직전의 짧은 부탁은 현재 유지.'),
110:('{CLOUD}\n「너희도 같이 와 줄……거지?」','来てくれ……るよな는 단순 동행 제안보다 함께 와 줄 것인지 불안하게 확인하는 부탁. 동사와 확인 말끝 사이의 멈춤을 살림.'),
111:('{CLOUD}\n「……내가 이상한 짓을 하지 않도록\n 감시해 줬으면 해」','자신의 행동을 믿지 못해 지켜 달라는 부탁.117의 감시라니라는 반응과 같은 핵심 낱말을 연결하고 원문보다 부드러운 관전 정도로 약화하지 않음.'),
112:('{BARRET}\n「……그래도 말이야, 뭔가 좀……」','でもよ/なんだかよ의 막연한 염려를 제대로 말로 잇지 못하는 바레트. 원문에 없는 완성된 반론이나 결론을 만들지 않음.'),
113:('{TIFA}\n「……하지만, {CLOUD}」','클라우드를 부르며 걱정을 잇지 못하는 티파. 원래 쉼표와 미완의 끝 유지.'),
114:('{RED XIII}\n「……알았어, {CLOUD}」','부탁을 받아들이는 레드의 짧은 응답. 호명과 쉼표 유지.'),
115:('{CID}\n「뭐, 어쩌겠냐.\n 그때는, 그때 가서 생각하면 되지」','そん時はそん時だ는 미래 일이 벌어지면 그때 감당하겠다는 관용적 태도. 한국어에서 뜻이 흐린 그땐 그때다라는 동어반복보다 시드의 투박한 실용주의가 들리게 옮김.'),
116:('{YUFFIE}\n「나한테 맡겨!」','유피 특유의 자신감 있는 응수. 맡기라구의 불필요한 옛 표기 대신 즉각적인 말투.'),
117:('{CAIT SITH}\n「감시라니, 그런……\n 다 같은 동료잖아요〜」','見張る를111의 감시와 맞추고,그런 부탁까지 할 필요 없는 동료 사이라는 캐트시의 따뜻한 항변을 살림. 원래 늘임도 복원.'),
118:('{VINCENT}\n「……그렇군」','101과 같은 원문은 같은 한국어로 유지.'),
119:('{CLOUD}\n「{AERITH}가 어떻게\n 메테오를 막으려 했는지는\n 모르겠어」{NEW}\n「이제 와서는\n 우리가 그걸 알아낼 방법도 없지」','今となっては는 사망 뒤 이제 와서는이라는 말. 현행 지금 당장으로 알아낼 수 없음의 무게를 유예하지 않음. 이것은 지금의 클라우드 판단이며 후반에 전혀 알아낼 수 없다는 전지적 설명이 아님.'),
120:('{CLOUD}\n「하지만!」','희망을 다시 붙드는 독립된 접속 외침 유지.'),
121:('{CLOUD}\n「아직, 기회는 있어.\n 세피로스가 메테오를 쓰기 전에\n 흑 마테리아를 되찾는 거야」','남은 기회와 발동 전 흑 마테리아 회수라는 당시의 계획을 살림. 원문 이후의 실패나 메테오/홀리 해결을 미리 보충하지 않음.'),
122:('{CLOUD}\n「가자」','긴 고백 뒤 다시 여정을 이끄는 짧은 권유 유지.')}
N={
0:L2[0],
4:(cap,'동일 원문 한도 안내는 사용자 확정 두 문장으로 통일.'),
5:('『엘릭서』를 손에 넣었다!','Remake $item_elixir의 동일 아이템 エリクサー→엘릭서와 사용자 획득 정본 적용.'),
8:('『적의 기술』 마테리아를 손에 넣었다!','Remake $Item_M_COM_003의 동일 계열 마테리아 てきのわざ→적의 기술 직접 확인. 기술 목록이나 획득 방식까지 두 판본에서 같다고 주장하지 않음.'),
27:('{BARRET}\n「오, 침대가 있잖아」','침대를 발견한 바레트의 가벼운 감탄. 옷이라는 현행 오독을 한국어 오로 정리.'),
28:('{TIFA}\n「여기 살던 사람들이\n 쓰던 걸까?」','이곳에 살던 사람들의 물건인지 조심스럽게 추측하는 티파. 물음의 불확실성을 유지.'),
29:('{RED XIII}\n「앗, 침대가 있어」','레드가 침대를 알아보는 순한 감탄 유지.'),
30:('{CID}\n「오, 의외로 편안해 보이는\n 침대잖아」','心地よい는 편안함. 푹신한 재질을 새로 단정하지 않고 시드의 거친 감탄으로 옮김.'),
31:('{YUFFIE}\n「럭키〜, 이런 곳에\n 침대가 있다니〜」','럭키라는 외래어를 즐겨 쓰는 유피다운 가벼움과 두 늘임을 유지. 원문이 가타카나이므로 원래 라틴 영어로 오인하지 않음.'),
32:('{CAIT SITH}\n「이거, 운이 좋네요.\n 딱 좋은 곳에 침대가 있어요」','こら는 이거/이것은에 해당하는 말로 읽고 나무라는 コラ로 보지 않음. 캐트시가 때맞춰 나온 침대를 반기는 편한 존댓말.'),
33:('{VINCENT}\n「이곳 주민들이 쓰던 물건인가?」','빈센트가 용도를 조용히 짐작하는 절제된 말. 원문에 없는 소유자 정체를 보충하지 않음.'),
34:('{BARRET}\n「어이, {CLOUD}.\n 이쯤에서 한숨 돌리자고」','침대와 수면 권유 문맥의 一服는 휴식. 시드의 담배 장면 뜻을 기계적으로 적용하지 않음.'),
35:('{TIFA}\n「잠깐, 쉬었다 갈까?」','휴식 제안 뒤 잠시 쉼을 둔 티파의 부드러운 권유. 원문의 쉼표를 유지하며 한국어의 자연스러운 호흡 위치로 옮김.'),
36:('{RED XIII}\n「있잖아, 쉬다 가자.\n 나, 지쳤어」','지친 레드가 친근하게 휴식을 조르는 말. 지쳐 버렸다는 번역투보다 실제로 말하는 짧은 고백으로 다듬되 주어·쉼은 유지.'),
37:('{CID}\n「피로도 좀 쌓였으니\n 잠깐 쉬었다 가지 않겠냐?」','쌓여 오는 피로라는 첫 절과 짧은 휴식 제안. 시드의 거친 평어를 유지하고 약간이라는 딱딱한 부사는 피함.'),
38:('{YUFFIE}\n「있잖아〜, 쉬자〜\n 나, 더는 걷기 싫〜어」','歩きたくない는 못 걸음이 아니라 걷기 싫다는 투정. 유피의 어리광과 늘임 세 개를 모두 유지.'),
39:('{CAIT SITH}\n「{CLOUD} 씨, 한숨\n 자는 건 어때요?」','캐트시의 부드러운 수면 권유. 원문 두 줄을 보존하고 씨를 띄어 쓴다.'),
40:('{VINCENT}\n「잠깐, 눈을 붙이겠나?」','ひとねむり는 잠깐 눈 붙임. 한숨 잠을 자본다는 어색한 중복 대신 빈센트다운 절제된 권유로 옮김.'),
41:(' 침대가 있다.\n 쉬었다 가시겠습니까? \n    예\n    아니오','원문 첫 두 줄의 앞 공백과 둘째 줄 뒤 공백을 유지. 예/아니오 순서와 ASK 줄 번호를 지키며 쉬고 갑니까를 자연스러운 안내로 다듬음.'),
42:('{CLOUD}\n「느껴져……」','깨어난 클라우드가 감지하는 짧은 말 유지.'),
43:('{CLOUD}\n「여기에, {AERITH}가 있어」{NEW}\n「……그리고 세피로스도」','에어리스의 존재 다음 세피로스를 덧붙이는 멈춤과 두 페이지. 감지의 원인을 대사에 미리 넣지 않음.'),
44:('{CLOUD}\n「……머리로 알아낸 게 아니야.\n 느끼는 거야, 내 마음이」','りくつ는 억지가 아니라 추론·논리. 머리로 알아낸 것과 마음의 직접 감각을 대비하고,후치된 내 마음이라는 주체를 살림. 이 감각이 전지적 진실이라는 설정 설명은 보태지 않음.'),
45:('{BARRET}\n「{CLOUD}, 왜 그래?」','깨어난 동료를 향한 상태 확인. 반복되는 どうした의 핵심 어휘를 왜 그래로 연결.'),
46:('{TIFA}\n「{CLOUD}……왜 그래?」','LOSIN2/96과 같은 どうしたの는 같은 왜 그래로 맞추되 이름 뒤 침묵을 유지.'),
47:('{RED XIII}\n「왜 그래?\n 혹시 몸이 안 좋아?」','気分が悪い는 이 문맥에서 기분이 언짢음보다 몸이 좋지 않음. 레드의 걱정과 추측성 질문을 살림.'),
48:('{CID}\n「어이, 지금이 몇 시인 줄 알아!」','한밤에 깨운 데 대한 시드의 투덜거림. 몇 시라고 생각하느냐는 직역보다 한국어의 실제 질책 관용구로 옮기며 느낌표를 유지.'),
49:('{YUFFIE}\n「어라〜, {CLOUD}.\n 왜 그래?」','유피의 졸린 듯 늘인 발견과 짧은 질문. どした는 どうした의 구어 생략이며 다른 뜻으로 분리하지 않음.'),
50:('{CAIT SITH}\n「무슨 일이에요〜.\n 이런 시간에〜」','이 시간에 깬 까닭을 묻는 캐트시의 늘어진 존댓말. 원문 물결 두 개와 질문형 뒤 마침표를 그대로 유지.'),
51:('{VINCENT}\n「……왜 그러지?」','동료 상태를 묻는 빈센트의 짧고 절제된 평어. 원문의 질문을 단순한 사물 확인 뭐지로 바꾸지 않음.'),
52:('{BARRET}\n「뭐, 뭐라고!\n 세피로스가!?」','이름을 듣고 놀라는 바레트의 말더듬과 두 느낌표 위치 유지.'),
53:('{TIFA}\n「{AERITH}뿐만 아니라\n 세피로스까지 있다는 거야?」','까지의 놀라움을 살려 에어리스만이 아니라는 대비를 분명히 함.'),
54:('{RED XIII}\n「뭐! 세피로스까지 있어!?」','え!의 놀람을 일본어 엣이라는 소리로 남기지 않고 한국어 반문으로 옮김. まで의 뜻도 복원.'),
55:('{CID}\n「이봐 이봐, 진짜냐!」','おいおい를 두 번 부르는 말로 살려 같은 신전 시드 반응과 어휘 연결. 놀라 믿기 어렵다는 거친 평어.'),
56:('{YUFFIE}\n「말도 안 돼〜!\n 세피로스는\n 부르지도 않았는데〜」','お呼びじゃない는 반갑지 않은 손님을 말하는 관용구. 필요 없다는 사무적 말보다 부르지도 않았다는 유피의 빈정거림으로 살림. 두 늘임 유지.'),
57:('{CAIT SITH}\n「저, 정말이에요?\n {CLOUD} 씨!?」','놀라 더듬는 캐트시와 씨 호칭. 현재 어조는 유지하고 쉼표 뒤·호칭 앞 띄어쓰기 정리.'),
58:('{VINCENT}\n「……그게 사실이라면, 곤란하겠군」','조건을 둔 뒤 사태를 심각하게 받는 빈센트. 과장된 비명 대신 절제된 경고를 살림.'),
59:('{BARRET}\n「근데, 어떻게 그런 걸\n 아는 거냐?」','바레트가 감지의 근거를 묻는 거친 질문. 실제 알아낸 원리를 번역자가 보충하지 않음.'),
60:('{TIFA}\n「하지만, 어떻게 그런 걸\n 아는 거야?」','티파의 조심스러운 의문을 현재와 같은 쉬운 어휘로 다듬음.'),
61:('{RED XIII}\n「어떻게 알았어?」','알아낸 경위를 묻는 레드의 짧고 친근한 질문.'),
62:('{CID}\n「근데 말이야, 어떻게 그런 걸\n 알 수 있는 거냐!?」','시드의 투박한 반문과 놀람. 소리가 늘어나는 よぉ를 한국어 글자 대시로 기계 치환하지 않고 말이야의 구어로 옮김.'),
63:('{YUFFIE}\n「어, 어떻게?\n 어떻게 그런 걸\n 알 수 있는 거야?」','どーして는 どうして의 구어 표기. 감정 늘임으로 오인한 현행 어-떻게를 바로잡고 첫 말더듬과 같은 질문 반복은 의도대로 유지.'),
64:('{CAIT SITH}\n「그런데, 어떻게 그런 걸\n 아시는 거예요?」','캐트시의 상대를 높이는 편한 존대 질문. 번역투 어떻게 아는 거죠의 띄어쓰기뿐 아니라 대화의 호흡을 정리.'),
65:('{VINCENT}\n「……어떻게 알았나?」','빈센트의 간결한 경위 확인. 원래 한 번의 침묵과 물음 유지.'),
66:('{BARRET}\n「큰일이잖아, 그럼!\n 태평하게 자고 있을 때가 아니라고」','まずいぜ、それじゃ의 거꾸로 덧붙이는 반응을 자연스럽게 살림. 원문의 자고 있다는 동작을 누락한 현행에서 복원.'),
67:('{TIFA}\n「그게 사실이라면, 서둘러야 해!\n 빨리 {AERITH}를!」','원문 마지막 を는 대상 목적격이고 문장은 미완. 에어리스에게라는 방향으로 고치지 않고 에어리스를 찾거나 도와야 한다는 급한 말의 중단을 유지.'),
68:('{RED XIII}\n「어, 어쩌지?\n 서두르지 않으면, 큰일이 날 거야!」','레드의 말더듬과 불안한 예측을 살림. 이미 벌어진 일로 확정하거나 대상 위험을 새로 설명하지 않음.'),
69:('{CID}\n「큰일이군, {CLOUD}.\n 느긋하게 있을 때가, 아니구만」','시드의 현재 말투가 원문과 맞아 유지하며 띄어쓰기만 정리. 부정 직전의 원래 쉼도 유지.'),
70:('{YUFFIE}\n「그거, 완전 큰일인 거 아니야?」','ちょーマズい의 어린 강조를 완전 큰일로 옮김. 원래 주제 뒤 쉼표를 유지하고 늘임 부호는 덧붙이지 않음.'),
71:('{CAIT SITH}\n「그게, 정말이라면 큰일입니다!\n 얼른 {AERITH} 씨를 찾아야 해요」','캐트시의 긴급한 판단과 행동 제안. 연속되는 동일 존대 어미를 큰일입니다/찾아야 해요로 달리하되 해야 한다는 의무는 유지.'),
72:('{VINCENT}\n「그게 사실이라면, 서둘러야겠군.\n 돌이킬 수 없는 일이 될 테니.」','서둘러야 한다는 판단과 뒤따를 돌이킬 수 없는 일을 이유로 잇는 빈센트의 침착한 경고. 현행 될지도의 임의 가능성 완화를 원문의 단정 수준으로 복원하고 두 말끝을 달리함.'),
73:('{CLOUD}\n「……그래.\n 어서 {AERITH}를 찾자」','ああ는 자연스러운 동의 그래로,さがそう는 함께 찾자는 권유로 옮김. 찾아보겠다는 독백으로 바꾸지 않음.'),
74:('{CLOUD}\n「자고 있을 때가 아니야」','진행을 재촉하는 클라우드의 현재 대화체. 원문에 없는 주어는 보태지 않음.')}
M1={3:('『운석』 마테리아를 손에 넣었다!','いんせき 마테리아의 같은 전체명 공식 한국어 직접 근거는 미확인. 기존 운석을 잠정 유지하며 다른 마법 コメット/メテオ의 공식명을 부분 대응으로 끌어오지 않음.'),4:(cap,'같은 원문 한도 안내를 사용자 확정 두 문장으로 복원.')}
M3={0:L2[0],2:(savepoint,'원문이 같은 세이브 포인트 안내 정본을 코드·색상·세 줄 그대로 적용.'),7:('『매직 업』을 손에 넣었다!','정식 한국어 전체명 직접 근거 미확인. 기존 COSMIN7/6·SININ2_2/15·UTAPB/42의 잠정 표기와 통일하고 획득 정본 유지.')}
for name,block in [('LOSIN2.DAT',L2),('LOSIN3.DAT',M3),('LOSINN.DAT',N)]:
 for i,v in shared.items():
  if i in scope[name]:block[i]=v
plans={'LOSIN1.DAT':M1,'LOSIN2.DAT':L2,'LOSIN3.DAT':M3,'LOSINN.DAT':N}
for m,rs in plans.items():assert set(rs)==set(scope[m]),(m,sorted(set(scope[m])-set(rs)),sorted(set(rs)-set(scope[m])))
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
modern=[]
for ed in['Remake','Rebirth']:
 for n,r in enumerate(csv.DictReader((pipeline/'원본자료/리메이크-리버스'/f'{ed}.csv').open(encoding='utf-8-sig',newline='')),2):modern.append({'edition':ed,'csv_row':n,**r})
termids={'$item_elixir','$Item_M_COM_003','$menu_Loading_Character_Soldier_Title','$C3510_MAIN_2200_0110_00_vin','$C1910_MAIN_0700_2100_00_sep','$C3010_MAIN_2600_0900_00_ntk'}
relatedids={f'$C2810_MAIN_1400_{x}_00_cld'for x in['2000','2100','2200','2300','2310','2500','2600','2610']}|{'$C2810_MAIN_1400_2700_00_tif','$C2810_MAIN_1400_2800_00_tif'}|{f'$C3510_MAIN_5400_{x}_00_cld'for x in['2200','2400','3200','4000','4010','4200']}|{'$C3510_MAIN_5400_3900_00_art','$C3510_MAIN_5400_3910_00_art','$C3510_MAIN_5400_4100_00_art'}
refids=termids|relatedids
refs=[{k:r.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for r in modern if r['id']in refids];assert refids<={r['id']for r in refs}
refidx={r['id']:r for r in refs};rows=[];var=[];hexvars=[];warn=[];stats=Counter();rawexact=[];askcalls=[]
for m,ids in scope.items():
 for i in ids:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,why=plans[m][i]
  for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1,(m,i,k)
  assert tokens(jp)==tokens(ko),(m,i,'controls',tokens(jp),tokens(ko))
  assert punct(jp)==punct(ko),(m,i,'punct',punct(jp),punct(ko))
  assert literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'English/number')
  assert jp.count('〜')==ko.count('〜'),(m,i,'waves')
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  checks=[]
  if len({v['korean']for v in by.values()})>1:var.append([m,i]);checks.append('현재 디스크별 문구 차이를 JSON에 별도 보존. 실제 게임 화면 오류라는 판정은 아님.')
  elif len({v['patched_hex']for v in by.values()})>1:hexvars.append([m,i]);checks.append('현재 해독문 같고 원시 hex만 디스크 차이 있음.')
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
   pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in[jp,ko]];st,en=raw[4:6];n=en-st+1;assert len(pg[0])-n==st
   assert[len(z)-len(z.lstrip(' '))for z in pg[0][-n:]]==[len(z)-len(z.lstrip(' '))for z in pg[1][-n:]];askcalls.append({'field':m,'string_id':i,**ask});checks.append('ASK '+ask['bytes'])
  winrows=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(winrows,default=320);px=width(ko);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warn.append([m,i,px,win,cur]);checks.append(f'기본 이름 추정 {px}px / 현행 최소 창 {win}px. 조사·문구 축약 없이 표시 폭 확인 필요.')
  idsref=[]
  if m!='LOSIN1.DAT'and i==0:idsref.append('$C3510_MAIN_2200_0110_00_vin')
  if m=='LOSINN.DAT'and i==5:idsref.append('$item_elixir')
  if m=='LOSINN.DAT'and i==8:idsref.append('$Item_M_COM_003')
  if m=='LOSIN2.DAT'and i==93:idsref+=['$menu_Loading_Character_Soldier_Title','$C1910_MAIN_0700_2100_00_sep']
  if m=='LOSIN2.DAT'and i in[102,103,104,105,106,107,108,110,111,119,121]:idsref+=sorted(relatedids)
  if '흑 마테리아'in ko:idsref.append('$C3010_MAIN_2600_0900_00_ntk')
  closed=re.findall('「([^「」]*)」',jp);exact=[q for q in modern if q['jp_text']==jp or q['jp_text']in closed]
  if exact:rawexact.append({'field':m,'string_id':i,'rows':[{k:q.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for q in exact]})
  provisional=(m=='LOSIN1.DAT'and i==3)or(m=='LOSIN2.DAT'and i==6)or(m=='LOSIN3.DAT'and i==7)
  if provisional:checks.append('같은 전체 아이템/마테리아의 정식 한국어 직접 근거 미확인 잠정 표기.')
  if m=='LOSIN2.DAT'and i==93:checks.append('전직 솔저는 당시 클라우드의 자기 소개. 후반/CC의 일반병 이력을 대사에 미리 대입하지 않음.')
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':why+(' 동일 원문을 공유하는 세 실내 맵의 대응 행은 같은 한국어.'if i in shared and m in['LOSIN2.DAT','LOSIN3.DAT','LOSINN.DAT']else''),'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[refidx[k]for k in dict.fromkeys(idsref)],'status':'draft-provisional-name'if provisional else'draft','final_wording_held':False,'apply':False})
  stats['keep'if ko==r['korean']else'edit']+=1
  if re.search(r'手に[い入]れた!',jp):assert'손에 넣었다!'in ko;stats['acquisition']+=1
assert len(rows)==135 and stats['acquisition']==5 and len(askcalls)==1 and len(var)==6 and hexvars==[]
lookup={(r['field'],r['string_id']):r for r in rows}
repeat=[]
for i in shared:
 rs=[lookup[m,i]for m in['LOSIN2.DAT','LOSIN3.DAT','LOSINN.DAT']if(m,i)in lookup]
 assert len({r['japanese']for r in rs})==1 and len({r['japanese_hex']for r in rs})==1 and len({r['text']for r in rs})==1,(i,'repeat')
 repeat.append({'string_id':i,'fields':[r['field']for r in rs],'same_JP_hex_and_Korean':True})
assert lookup['LOSIN2.DAT',101]['japanese']==lookup['LOSIN2.DAT',118]['japanese']and lookup['LOSIN2.DAT',101]['text']==lookup['LOSIN2.DAT',118]['text']
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in inputhash.items())
for suffix,obj in[('suggestions.json',rows),('checks.json',{'direct_rows':135,'selection':scope,'stats':dict(stats),'ask_calls':askcalls,'ask_rows':1,'acquisitions':5,'current_text_variants':var,'current_same_decoded_hex_variants':hexvars,'width_warnings':warn,'over_current_windows':[x for x in warn if x[2]>x[3]],'source_all3_JP_hex_refs_equal':True,'current_unmapped_glyphs':0,'source_controls_LF_NEW_macros_colors_buttons_spaces_punctuation_English_numbers_waves':True,'source_repeated_shared_house_rows':repeat,'same_source_Vincent101_118_same_Korean':True,'source107_active_kill_and_just_now_restored':True,'source119_now_after_loss_not_merely_for_now':True,'source110_request_confirmation_with_inner_pause_preserved':True,'source38_walking_reluctance_not_inability':True,'source44_reasoning_not_unreasonable_or_forced':True,'source67_Aerith_object_not_direction':True,'lexical_kana_long_vowel_not_forced_Korean_dashes':['どーして','ソルジャー','セーブ','エリクサー','ガード','マジックアップ'],'raw_exact_candidates':rawexact,'raw_exact_candidate_locations':len(rawexact),'raw_exact_candidate_rows':sum(len(q['rows'])for q in rawexact),'confirmed_same_event_modern_full_utterance_transplants':0,'official_reference_rows_saved':len(refs),'full_selected_source_and_current_all3_read':True,'raw_stored_selected_maps':588,'unread_stored_ids_by_map':{m:sorted({r['string_id']for r in D[0][m]}-set(scope[m]))for m in scope},'source9_cache_hashes_unchanged':inputhash,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True})]:save('parallel-158-forgotten-homes-'+suffix,obj)
save('parallel-158-forgotten-homes-evidence.json',{'selection':scope,'official_rows':refs,'official_raw_term_search_counts':{ed:{k:sum(r['edition']==ed and r['jp_text']==k and bool(r['kr_text'])for r in modern)for k in['いんせき','ガードアップ','マジックアップ','エリクサー','てきのわざ','忘らるる都','ニブルヘイム','ソルジャー','黒マテリア']}for ed in['Remake','Rebirth']},'official_tables_scanned':{'Remake':29868,'Rebirth':22322},'raw_exact_candidates':rawexact,'normalization_as_sole_match_proof':False,'full_same_event_transplants':0,'source_cache_hashes':inputhash,'source_script_refs_and_ASK':[{k:r[k]for k in['field','string_id','original_references','controls','ask']}for r in rows],'reading_scope':{'selected135':scope,'source_full_text_read':135,'current_all3_read':135,'stored_maps_total':588,'outside_selected_not_claimed_as_read':453},'modern_related_context':{'Gongaga':'Rebirth C2810_MAIN_1400_2000~2800 직접 독해. 자아를 모르는 고백과 티파의 보호는 주제상 연결되나 장소·상대·사건·일본어가 다름. 통째 인용하지 않음.','ending':'Rebirth C3510_MAIN_5400_1200~4300 직접 독해. 세피로스 위치를 같은 솔저라 안다는 자신감과 에어리스와의 대화/기도가 원작의 자기감시 부탁·방도를 모른다는119와 다름. 판본 차이를 원작에 덮어씌우지 않음.'},'web_primary_sources':[{'url':'https://www.jp.square-enix.com/ccffvii_reunion/character/cloud.html','finding':'니블헤임 출신이며 솔저를 동경하나 일반병으로 근무하던 과거를 소개. 원작93의 전직 솔저라는 발화를 교정하는 지시가 아니라 인물 자기인식과 객관 이력 구별의 참고.','limitation':'CC 시점의 소개이며 원작 해당 발화의 말투·한국어 표기를 직접 입증하지 않음.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/','finding':'현대 소개의 전직 솔저라는 서술과 원작 자기소개가 닿으나 후속 진실을 번역자가 앞당기지 않음.','limitation':'홍보상 인물 소개를 원작 내 모든 진술의 객관성 증명으로 쓰지 않음.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/aerith.html','finding':'에어리스가 별의 목소리를 듣고 말하는 능력을 가진 세트라 생존자로 소개됨.','limitation':'원작의 다른 동료들이 느끼지만 못 알아듣는 원문을 이 능력의 복제로 확정하지 않음.'}],'provisional_whole_names':['いんせき 마테리아→운석','ガードアップ→가드 업','マジックアップ→매직 업'],'apply':False,'runtime_checked':False,'no_build_or_execution':True})
print('158',len(rows),dict(stats),'ASK',len(askcalls),'vars',len(var),'hexonly',len(hexvars),'width',len(warn),'over',sum(z[2]>z[3]for z in warn),'rawexactlocations',len(rawexact),'rawrows',sum(len(q['rows'])for q in rawexact),'refs',len(refs),'unread453')
