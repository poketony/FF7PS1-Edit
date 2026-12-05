from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
import json,re,csv,sys,copy
w=Path('work');pre='parallel-175-highwind-bridge-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(s,o):(w/(pre+s)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(f'events-extraction-highwind-disc{d}.json')for d in(1,2,3)];scope=L('parallel-translation-assignments-174.json')['next_highwind_jobs']['175']['maps'];ids=scope['FSHIP_23.DAT'];assert len(ids)==108
plans='''1|하이윈드|같은 비공정의 이름을 리버스 원시 명칭과 인접 설명으로 직접 확인. 제목 뒤 현재의 여분 공백은 원문에 없어 보존하지 않음.
2|{CID}↵「어서 와라, 이 몸의 비공정↵ 하이윈드에!」|오레사마의 자랑과 환영을 시드의 호방한 반말로 옮김. 같은 비공정명 하이윈드를 정식 표기로 적용.
3|{CID}↵「왜 그래!↵ 좀 더 감격하라고!」|낙담한 동료들에게 환영의 호응을 재촉하는 시드. 조사를 생략한 새 말이 아니라 원문 자체의 짧은 요구를 유지.
4|{RED XIII}↵「{CID}……」|기운 없는 일행을 보라는 듯 시드의 이름만 부르는 짧은 반응. 원문과 현재가 같아 유지.
5|{CID}↵「어……」|레드의 호명 뒤 한풀 꺾이는 시드의 응답. 현대의 같은 おう…… 두 용례는 바레트의 다른 상황이므로 그대로 이식하지 않음.
6|{TIFA}↵「멤버가……모자라네」|당장 클라우드 이름을 말하기 전에 비어 있는 일행의 자리를 느끼는 티파. 필요한 주격을 갖추되 침묵을 유지.
7|{RED XIII}↵「{CLOUD}가 없으면 안 되는 거야?」{NEW}↵「우리끼리는↵ 별을 구할 수 없는 걸까?」|레드는 어린 본래 말투로 우리에게도 가능성이 있는지 묻는다. 클라우드 부재를 이유로 실패가 확정됐다고 바꾸지 않음.
8|{TIFA}↵「메테오가 다가오고↵ 웨폰이 날뛰고 있는데……」{NEW}↵「이런 때에↵ 무엇을 해야 좋을지↵ 나로서는 모르겠어……」|재앙의 압박과 무엇을 해야 할지 모르는 티파의 고백.9와 모르겠어를 되풀이하는 무력감은 의도적으로 유지.
9|{TIFA}↵「이제, 모르겠어……」|8의 わからない를 다시 말하는 막막함. 연속 같은 말을 없애라는 기계 규칙으로 감정의 반복을 지우지 않음.
10|{BARRET}↵「무슨 소리를 하는 거야, {TIFA}!↵ 함께 생각하자고!」{NEW}↵「우리가 올라타 버린 열차는↵ 중도 하차를 할 수 없다고!」|99 GNINN/179의 같은 바레트 열차 비유와 올라타 버린/중도 하차 어휘를 맞춤. 이번은 できねえ, 앞선 줄은 ナシ이고 この도 달라 전문 일치로 보지 않음. 현대 두 CSV에는 같은 비유 직접 문구0건.
11|{TIFA}↵「……{CLOUD}가 있으면↵ 전부 해결될 것만 같아」|클라우드가 있으면 다 해결될 듯하다는 그리움 섞인 느낌. 반드시 혼자 해결해 준다는 주체나 객관적 능력 설명을 보충하지 않음.
12|{TIFA}↵「{CLOUD}가 말이야……」{NEW}↵「언제나 그랬던 것처럼↵ 살짝 폼을 잡고↵ 말해 주는 거야」|평소의 폼 잡는 자세까지 떠올리는 티파의 상상. 다음13을 실제 클라우드의 새 발화로 헤더 처리하지 않음.
13|{TIFA}↵「괜찮아, {TIFA}라고」|티파가 상상 속 클라우드의 말을 인용한다. 현대의 俺はだいじょうぶだよ는 자신이 괜찮다는 말이라 주어·상대·사건이 다르며 전체 이식 근거 아님.
14|{BARRET}↵「{TIFA}! 언제부터 그렇게↵ 약한 여자가 된 거냐!」|바레트의 거친 다그침과 원문 女를 남김. 이를 작가가 모든 여성의 태도를 판정하는 문장으로 해설하지 않음.
15|{TIFA}↵「미안해, {BARRET}」{NEW}↵「나도 조금 놀랐어.↵ 실망스럽지」|자신의 약해진 모습에 놀라며 상대와 그 실망을 공유하는 티파. 누군가를 실제로 실망시켰다는 사역형으로 바꾸지 않음.
16|{RED XIII}↵「게다가 {TIFA}……우리가↵ {CLOUD}라고 생각했던 건……」|대공동에서 들은 정체 의문을 조심스럽게 꺼내다 멈춘다. 아직 클라우드가 인간이 아니라고 확정하지 않음.
17|{TIFA}↵「……알고 있어」{NEW}↵「그래서 확인하고 싶은 거야.↵ 다시 한번 만나고 싶어」|알고 있다고 하면서도 직접 만나 확인하려는 의지를 남김. 두 문장의 원래 바람을 살리고 종결은 거야/싶어로 달리함.
18|{CID}↵「이 몸은 그 녀석이↵ 싫지는 않았다고」|시드는 직접 좋아한다고 하기보다 싫지 않았다고 돌려 말한다. 원문의 부정 완곡을 지우지 않음.
19|{CID}↵「이상한 녀석이기는 했지만 말이야」{NEW}↵「폼을 잡는가 싶으면↵ 얼빠진 짓도 하고」{NEW}↵「별걸 다 아는 녀석인가 싶으면↵ 당연한 것도 모르고」|두 と思えば의 대조를 싶으면으로 맞춤. やたら物知り는 쓸데없는 지식이라고 폄하하는 뜻으로 좁히지 않고 모순된 인상을 남김.
20|{CID}↵「몸짓도 말투도↵ 어쩐지 어긋나 있었지」{NEW}↵「지금 와서 생각하면↵ 아아, 그렇구나 싶기는 하지만 말이야」{NEW}↵「뭐, 살아 있으면 언젠가는 만날 수 있겠지.↵ 기운 내라, 아가씨」|チグハグ는 무조건 엉망이라는 평가보다 어긋남으로 옮김. 뒤늦은 납득과 살아 있다면이라는 조건을 지켜 시드의 서투른 위로를 살림.
21|{TIFA}↵「……만날 수 있겠지」|시드의 만날 수 있다는 말을 티파가 되받는다. 원문에 없는 물음표는 추가하지 않음.
22|{CID}↵「삐죽머리가 있는 곳만 알면↵ 이 하이윈드로 금방 날아갈 수 있다고」|い場所는 居場所(いばしょ)의 혼용 표기로 읽을 수 있다. いる場所의 る가 빠진 오타라고 단정하지 않음. 행방만 알면 한달음에 날아간다는 자신감을 살림.
23|{RED XIII}↵「……혹시」|희미한 실마리를 생각해 내는 레드의 조심스러운 말머리. 현행 유지.
24|{RED XIII}↵「북쪽 크레이터 깊은 곳에서 땅이 무너져↵ {CLOUD}는 그대로……」|くずれる의 무너짐과 끝을 잇지 못하는 추측을 유지. 지면이 뒤틀렸다는 다른 현상으로 바꾸지 않음.
25|{RED XIII}↵「더 깊은 땅속으로……」|24의 떨어진 방향을 잇는 미완 문구. 클라우드의 사망이나 정확한 현재 위치를 보충하지 않음.
26|{TIFA}↵「더 깊은 땅속으로……라이프 스트림?」|25의 같은 땅속 어구를 티파가 되받으며 연결한다. 정식 라이프 스트림 표기 적용.
27|{RED XIII}↵「그 라이프 스트림이 해저 바로 밑을↵ 흐르다가 가끔 지상으로 솟구치는」{NEW}↵「그런 곳이 있다는 이야기를↵ 들은 적이 있어」|海底スレスレ는 해저 곳곳이 아니라 해저에 바짝 가까운 경로. 두 페이지에 걸쳐 들은 장소 이야기를 잇고 확정 지도로 만들지 않음.
28|{RED XIII}↵「혹시, 혹시, 어쩌면↵ {CLOUD}도……」|もし/もし/もしかしたら의 세 번 머뭇거리는 희망을 세 박자의 불확실성으로 살림. 중복을 없애지 않음.
29|견습 파일럿(LV3)↵「어버버버버!↵ 말을 걸지 말아 주세요!」|놀라 허둥대는 あわわわわ의 반복을 살린다. 원래 LV3와 두 느낌표·줄 수 유지.
30|「정신 차려라!」|cid/10의 무명 지시. 표시에는 새 시드 헤더를 붙이지 않고 뜻을 자연스럽게 유지.
31|견습 파일럿(LV3)↵「어버버버버!↵ {CID} 함장님〜!」|29와 같은 허둥대는 소리를 맞추고 함장 호명·원래 물결표를 유지. 함장은 현행 역할 호칭이며 같은 전체 공식 대사의 이식은 아님.
32|{CID}↵「아가씨, 미안하지만↵ 이 몸은 이 녀석에게 착륙하는 법을↵ 가르쳐야 하거든」|거친 시드도 티파에게 양해를 구한다. 배우는 파일럿에게 착륙을 가르쳐야 한다는 실제 사정을 남김.
33|{CID}↵「뭐〜, 금방 끝날 테니까 말이야」|な〜に의 가볍게 늘인 안심과 금방 끝난다는 말을 시드의 구어로 옮김.
34|{CID}↵「참, 아가씨」{NEW}↵「뭐, 목적이야 어쨌든↵ 준비는 해야겠지?」{NEW}↵「OPERATION이라는 방에서↵ 잠깐 준비하고 와」|영문 OPERATION을 원래 대문자로 보존. 목적이 무엇이든 준비하라는 세 단계의 권유와 잠깐이라는 정도를 모두 남김.
35|{CID}↵「OPERATION이라는 방에↵ 이것저것 마련해 뒀으니까↵ 잠깐 준비하고 와」|34와 같은 방 이름/준비 권유는 같은 말로 맞춤. 원래 영문을 한글로 바꾸지 않음.
36|{CID}↵「좋아!↵ 쌔ー앵 날고 싶을 때는 말이야↵ 이 녀석한테 지시해 줘」|ガーッ의 힘차게 나는 소리와 표현용 장음을 한국어 소리로 살림. 이 녀석은 파일럿이라는 전후 근거가 있으나 이름을 덧붙이지 않음.
37|견습 파일럿(LV4)↵「어버버버! 갈까요?↵    간다↵    안 간다|원문에는 닫는 낫표가 없는 ASK다. LV4·선택행2/3·4칸 공백과 간다/안 간다 순서를 유지. 일본어의 서투른 いくですか는 한국어의 새 비문을 강제하기보다 허둥대는 소리로 남김.
38|견습 파일럿(LV4)↵「어버버버! 갑니〜다!」|37과 같은 허둥거림을 유지하면서 출발의 늘임을 살림. LV4·두 느낌표·물결1개 보존.
39|{CID}↵「뭐, 살다 보면 별일도 다 있〜지」|人生いろいろ의 갖가지 사정을 시드의 구어로 옮김. 멋을 부린 인생 격언이나 새 사실로 확장하지 않음.
40|{BARRET}↵「자〜그럼, 어떻게 할 거냐!↵ 우리가 할 수 있는 일이 뭐야?」|기다리는 대신 당장 할 일을 찾자는 바레트의 다그침. 원래 감탄/질문을 유지하며 종결을 나눔.
41|{BARRET}↵「으〜음?↵ 뭐라도 없냐?」{NEW}↵「{CLOUD}가 회복하기를 기다리자는 말은↵ 하지 말아 줘」|단순 휴식 금지가 아니라 클라우드 회복만 기다리는 방안을 제외하자는 부탁. 이후50의 돌아오길 바라는 마음과 함께 읽음.
42|{CAIT SITH}↵「저기〜, 정보가 좀 있는데요」|주저하며 정보를 꺼내는 캐트시의 친근한 존대. 원문 없던 닫힌 결론을 덧붙이지 않음.
43|{BARRET}↵「오! 역스파이냐?」|신라 소속 정보원이 방향을 거꾸로 바꾼 것을 짚는 바레트. 서술 근거에는 역할 역전을 풀어 쓰되 대사의 짧은 농담은 유지.
44|{CAIT SITH}↵「하아……↵ 이젠, 아예 뻔뻔하게 나가기로 했어요」|開き直る는 단순히 부인할 수 없다는 뜻이 아니라 드러난 처지에서 태도를 바꾸는 것. 자기 역할을 받아들인 능청스러운 말로 옮김.
45|{CAIT SITH}↵「껄껄껄하고 꺄하하 둘이서↵ 뭔가, 저지를 모양이에요」{NEW}↵「엿듣기라도, 해 볼까요」|ガハハハ는 기발행 하이데커 웃음 껄껄껄, キャハハ는 스칼렛 웃음 꺄하하로 인물 시그니처를 연결. 원문은 이름 대신 웃음으로 두 사람을 가리킨다.
46|{BARRET}↵「코렐이라고〜!!」|고향에 관한 신라 계획을 듣고 경악하는 바레트. 늘임과 느낌표 둘을 모두 유지.
47|{BARRET}↵「코렐을 얼마나 더↵ 괴롭힐 셈이야!」|これ以上コレルをどうしよう의 더는 피해를 주지 말라는 분노를 자연스러운 구어로 옮김. 구체적 새 파괴 방식은 추가하지 않음.
48|{RED XIII}↵「게다가 휴지 마테리아……」{NEW}↵「커다란 마테리아를 말하는 거지?↵ 나, 들어 본 적이 있어」{NEW}↵「음, 우리가 가진 작은 마테리아를↵ 큰 마테리아에 가까이 대면↵ 뭔가 일어날 거야, 분명」{NEW}↵「그러니까 우리가↵ 마테리아의 힘을 빌려서↵ 싸움을 계속하려면……」|정식 휴지 마테리아 명칭을 유지. 현대 인공생성 프로젝트는 원작 설명에 추가하지 않음. 들은 지식·분명이라는 추정·마지막 미완을 구별.
49|{BARRET}↵「휴지 마테리아를↵ 신라에 넘길 수는 없어!」|넘겨서는 안 된다는 바레트의 결심과 필요한 조사 수는을 유지. 원작 물품명은 정식 휴지 마테리아로 정렬.
50|{BARRET}↵「그리고 말이야, {CLOUD}가 돌아오면↵ 휴지 마테리아를 보여 주고↵ 깜짝 놀라게 하자고」|클라우드가 돌아오기를 바라는 마음이 드러나는 자연스러운 현행을 그대로 유지.41의 강한 말과 모순된 마음을 삭제하지 않음.
51|{CAIT SITH}↵「아〜하, {BARRET} 씨」{NEW}↵「이러쿵저러쿵, 말은 하셔도↵ {CLOUD} 씨가 돌아왔으면↵ 좋겠다고 생각하시는 거네요」|바레트의 속마음을 알아차려 능청스럽게 놀리는 캐트시. 존대와 귀환을 바라는 마음을 남김.
52|{BARRET}↵「됐잖아, 그런 건.↵ 그보다, 뭐냐……」|속내를 들킨 바레트가 얼버무리고 화제를 바꾼다. 무관심하다고 단정한 새 설명을 넣지 않음.
53|{BARRET}↵「단체로 움직이려면 리더가 필요해」|바레트의 실용적인 공동행동 논리를 자연스러운 구어로 옮김. 보고서 같은 명사 나열로 만들지 않음.
54|{BARRET}↵「리더는 나야!」{NEW}↵「그렇게 말하고 싶지만↵ 나는 리더 자리에 어울리지는 않아」{NEW}↵「요즘에야 깨달았지만 말이야」|처음의 큰소리를 스스로 거둬 자기 한계를 인정하는 바레트. 자리를 양보하는 결정을 객관적 무능 판정으로 해설하지 않음.
55|{BARRET}↵「그래서 말이야……」|시드에게 시선을 돌리는 짧은 연결. 원문의 미완을 유지.
56|{CID}↵「ZZZZZZZZ……」{NEW}↵「ZZZZ……?」|원래 영어형 잠 소리의 대문자 Z8개/4개와 페이지·부호를 그대로 보존.
57|{CID}↵「어!? 뭐, 뭐야!」|졸다가 갑자기 주목받는 시드의 말더듬. !?와 다음 느낌표를 유지.
58|{BARRET}↵「당신이 리더로 정해졌어」|あんた로 시드를 지목하는 바레트의 반말. 일방적으로 결정을 알리는 희극적 상황을 남김.
59|{CID}↵「그런 귀찮은 일은 싫다고」|面倒なこと에 대한 시드의 투덜거리는 거절. 행위를 아직 맡겠다고 하지 않음.
61|{BARRET}↵「앞으로의 싸움에는↵ 당신과, 당신의 이 비공정↵ 하이윈드가 필요해」|시드라는 사람과 그 비공정 둘을 모두 필요로 한다는 설득. 둘 중 하나만으로 줄이지 않음.
62|「이건 별을 구하는 배야.↵ 그 소중한 배를 이끄는 건 누구야?↵ 당신이잖아?」|61과 같은 ba/16의 무명 연속 발화. 함선의 새 목적과 그 책임자를 연결하지만 원문 없는 바레트 헤더는 추가하지 않음.
63|「그러니까 우리의 리더는↵ {CID}, 당신밖에 없다고」|ba/16에서62와 이어지는 지목. 원문의 여기서 생각할 수 있는 유일한 리더라는 설득을 자연스러운 구어로 옮김.
64|{CID}↵「허……별을 구하는 배라.↵ ……가슴이 좀 뜨거워지잖아」|熱い는 실제 불이나 고열이 아니라 마음이 움직이는 열정. 소유한 비공정이 별을 구하는 배로 불리는 데 반응하는 시드를 살림.
65|{CID}↵「방금 그 말이 가슴을 쿵 울렸다고」|ハートにズンと来た를 몸으로 느끼는 쿵의 비유로 옮김. 하트라는 기계 음역이나 온도 수치로 만들지 않음.
66|{CID}↵「이 몸도 남자다!」{NEW}↵「어디 한번 해 보자고!↵ 이 몸을 따라와!」|책임을 받아들이는 시드의 호기와 지휘 선언. 현재의 붙들어 매라를 따라오라는 실제 뜻으로 바로잡음.
67|{BARRET}↵「그렇게 됐으니 첫 임무다」{NEW}↵「오퍼레이션·룸이↵ 당신을 기다리고 있다고!」|원문의 첫 업무와 방이 기다린다는 의인화를 유지.34·35의 영문 OPERATION과 같은 방을 가리키는 가타카나 명칭이며 직접 정식 한국어 전체명은 미확인.
68|{CID}↵「그래!!」|마음이 달아올라 즉시 응하는 시드. 원래 느낌표 둘 유지.
69|{BARRET}↵「준비가 끝나는 대로↵ 코렐 마황로로 출발이다!」{NEW}↵「서둘러라, {CID}!」|리더가 정해지자 구체적 목적지와 준비를 서두르는 바레트. 코렐의 명칭 어휘를 정식과 맞추고 마황로를 생략하지 않음.
70|견습 파일럿(LV5)↵「어버버버버!↵ 함장님, 리더 취임을 축하드립니다!」|원문 LV5와 취임 축하·허둥거림을 유지. 원래 リーダー를 다른 줄의 대장과 섞지 않고 리더로 정렬.
73|{CID}↵「저기 말이야」|리더 일이 힘들다고 털어놓는 시드의 짧은 말머리.
74|{CID}↵「리더 노릇이란 참 힘들군」|직접 맡은 뒤 리더의 피로를 느끼는 시드. 행정 용어로 바꾸지 않음.
75|{CID}↵「{CLOUD}는 참 잘하고 있었어.↵ 정말이지……」{NEW}↵「미딜에 가서 어떻게 지내나 볼까?」|클라우드가 맡았던 역할을 재평가하는 시드의 인정과 안부 방문. 미딜은 같은 지명의 직접 공식 한국어 자료를 확보하지 못한 잠정 표기.
76|{RED XIII}↵「{CLOUD}……어떻게 지내고 있을까?」|어떻게 됐는지 결말을 묻기보다 현재 어떻게 지내는지 걱정하는 레드. 미완 상태와 질문 유지.
77|{RED XIII}↵「{TIFA}, 지치지 않았을까?」|간병하는 티파의 피로를 걱정하는 어린 다정함.78의 제안과 연결해 읽음.
78|{RED XIII}↵「나, 대신 간병해 줘도 괜찮아」|간병을 바꿔 맡아도 좋겠다는 레드의 제안. 실제 교대가 이뤄졌다는 서술로 확정하지 않음.
79|{CID}↵「어디 보자……↵ 어디로 가면 되지?」{NEW}↵「코렐이었나?↵ 콘도르 포트였나?」|두 목적지를 기억해 내려는 시드. 정식 콘도르 포트 명칭은 현대 용례와 맞추지만 현대 미니게임과 원작 지형의 동일 사건이라고 하지 않음.
80|{CID}↵「다음은 뭐냐?↵ 코렐 마황로였나?」|81과 같은 첫 질문을 그대로 맞추고 서로 다른 목적지를 구별.
81|{CID}↵「다음은 뭐냐?↵ 콘도르 포트였나?」|80과 같은 문구는 같은 한국어로 유지. 콘도르 포트의 지시 대상은 원작 작전 맥락.
82|견습 파일럿(LV6)↵「어버! 갈까요?」↵    간다↵    안 간다|원래 닫힌 낫표가 있는 ASK와 LV6·선택지2/3·4칸 공백 유지.37의 닫힘 없는 원문과 섞지 않음.
83|견습 파일럿(LV6)↵「어버! 갑니〜다!」|LV6에서는 허둥대는 음절이 짧아진 원문을 반영하고 출발의 늘임 유지.
84|{BARRET}↵「왜〜 그렇게 풀이 죽어 있는 거야?」|シケた顔의 침울한 표정을 바레트의 거친 안부로 옮김. 원문의 늘임 유지.
85|{BARRET}↵「{CLOUD}가 없으면 안 되는 거냐……↵ 처음에는 그 녀석 없이도 해 왔잖아……」{NEW}↵「응? 강한 {TIFA} 씨는↵ 어디로 가 버린 거야?」|클라우드 이전에도 싸웠다는 기억과 티파를 다시 일으키려는 거친 다그침. 강해야 한다는 작가의 보편 명령으로 해설하지 않음.
86|{BARRET}↵「나는 말이야, {CLOUD}를 생각하면↵ 뭐가 뭔지 모르겠어」{NEW}↵「아무리 신라나 호조라도 말이야↵ 사람을 만들어 낸다는 건 믿기지가 않아」{NEW}↵「하지만, 그 녀석 때문에↵ 메테오가 오게 된 건 확실해……」{NEW}↵「솔직히 말해서, 그 녀석을 만나도↵ 어떻게 해야 할지, 모르겠다고……」|바레트가 혼란과 책임 문제를 털어놓는 말. 사람이 처음 창조됐다는 설을 작품의 진실로 확정하지 않으며 메테오가 이미 충돌했다는 완료상으로 바꾸지 않음.
87|{BARRET}↵「리더 양반! 서둘러 줘!」|시드를 리더라 치켜 부르면서 서두르는 반말 부탁. 원문 느낌표 둘 유지.
88|{BARRET}↵「응〜? 리더 양반, 다음은 어떻게 할 거냐!」|87과 같은 상대 호칭을 사용하고 질문 뒤 실제 원문의 느낌표 유지.
89|{BARRET}↵「이봐, 잠깐 {TIFA} 일행이↵ 어떻게 지내는지 보러 가지 않을래?」|TIFAたち의 복수를 TIFA 한 사람으로 줄이지 않음. 실제 새 인물 이름은 추가하지 않고 방문 제안으로 유지.
90|{RED XIII}↵「기운 내, {TIFA}……」|티파를 위로하는 어린 레드. 자연스러운 명령의 조사를 덜어 낸 것이 아니라 본래 짧은 격려.
91|{RED XIII}↵「라이프 스트림과 가까운 곳에……↵ 작은 섬이 있대」{NEW}↵「남쪽 섬인데, 가끔 라이프 스트림이↵ 부와ー 하고 솟구친대」{NEW}↵「아주 어릴 때, 세토에게 들었는데↵ 잘 기억이 나지 않아……↵ 미안해……{TIFA}」|전해 들은 남쪽 섬과 흐릿한 기억을 구별. 세토는 정식 원시 이름 용례를 확인. ブワーッ의 장음을 아이가 흉내 내는 소리로 유지하고 새 지리 설명을 넣지 않음.
92|{RED XIII}↵「{CLOUD}와 {TIFA}의 몫까지↵ 내가, 힘낼게」{NEW}↵「…………{AERITH}의 몫까지도」|부재한 두 동료와 에어리스의 몫을 잇는 레드의 약속. 마지막 에어리스 이름 앞 긴 침묵과 의도된 몫의 반복을 남김.
93|{RED XIII}↵「저기, {CID}」{NEW}↵「가끔 {CLOUD}와 {TIFA}를↵ 만나러 가자」|간병과 치료 중인 두 동료를 때때로 만나자는 부탁. 원래 두 이름의 순서를 유지.
94|{RED XIII}↵「저기, {CID}」{NEW}↵「{TIFA}와 {CLOUD}……↵ 어떻게 지내고 있을까?」|93과 같은 첫 호명은 같게 맞추되 뒤의 두 이름 순서는 실제 원문대로 역순 유지.
96|{CAIT SITH}↵「{TIFA} 씨, 제가, 여러 가지↵ 신라 정보를 흘려 드릴게요」{NEW}↵「모르는 게 있으면↵ 저한테 물어봐 주세요」|情報を流す는 정보를 얻는 쪽이 아니라 동료에게 전하는 방향. 신라 정보원으로서의 역할과 친근한 존대를 살림.
97|{CAIT SITH}↵「신라에는 특별한 움직임이 없어요」{NEW}↵「이 틈에 {CLOUD} 씨를, 찾아보죠.↵ 저도 신경이 쓰이거든요」{NEW}↵「그 사람은, 어디에 있는 걸까요?↵ 아니면, 이미……」|신라 동향이 없는 사이 수색하자는 제안과 개인적 걱정을 함께 유지. 마지막은 죽음을 확정하지 않는 미완.
102|{CAIT SITH}↵「어디 보자, 휴지 마테리아는↵ 코렐, 콘도르 포트……」{NEW}↵「다른 데에도 더 있었던↵ 것 같기는 한데, 어디였더라……」|추가 위치가 있었던 것 같다는 불완전한 기억을 그대로 남김. 실제 다음 목적지를 번역자가 미리 보충하지 않음.
103|{CAIT SITH}↵「신라의 움직임이……멈췄어요」{NEW}↵「하지만, 이럴 때는 조심해야죠.↵ 하이데커 일행이 뭔가 꾸미고 있는 게↵ 분명해요」|하이데커たち를 한 사람으로 줄이지 않고 동료들을 포함. 원문상의 캐트시 추측을 객관적 작전 확정으로 설명하지 않음.
104|{VINCENT}↵「……무사해서 다행이군, {TIFA}」|친절을 길게 과시하지 않는 빈센트의 조용한 안부. 원래 호명·침묵·쉼 유지.
105|{VINCENT}↵「너무 부풀어 오른 희망은 절망의 이면」{NEW}↵「너무 큰 사랑은 너를↵ 무너뜨릴지도 모른다……」|裏返し는 단순 반대말이라는 뜻으로 줄이지 않고 서로 맞닿은 다른 면으로 옮김. 상처를 지닌 빈센트의 경계이며 사랑/희망이 틀렸다는 작품의 정답으로 해설하지 않음. 재기불능이라는 회복 불가까지 강화하지 않음.
106|{VINCENT}↵「{CID}……당신의 그 열정이↵ 부럽군」{NEW}↵「내 마음은 긴 잠을 자는 동안↵ 녹아 사라져 버린 듯하니까……」|시드의 열정과 자기 감정의 소진을 대비. 실제 마음이 물질처럼 소멸한 설정이 아니라 ようだ의 자기 느낌으로 남김.
107|{VINCENT}↵「……전투 말고는 내게 무언가를 기대하지 마라」{NEW}↵「수고했다는 말조차, 나는 할 줄 모른다.↵ 하긴, 당신은 남의 다정함에↵ 매달릴 사람 같지는 않지만……」|ねぎらい는 애쓴 상대에게 하는 수고의 말. もっとも를 뭣보다로 오독하지 않고 하긴으로 고침. 스스로의 냉담함을 말한 뒤 상대의 강인함을 인정하는 단서를 지킴.
108|{VINCENT}↵「많이 지친 모양인데↵ 슬슬 리더 자리에서 물러날 건가?」|상대의 피로를 관찰해 리더를 내려놓을지 묻는다. 실제 퇴임이 정해졌다고 단정하지 않음.
109|{CID}↵「풀이 죽어 있어 봐야 소용없어, 아가씨.↵ 어쨌든 여기저기 돌아다녀 보는 거야」|시드는 침울함에서 몸을 움직이게 하려 권한다. 여행만 하면 문제가 다 해결된다는 새 약속은 넣지 않음.
110|「저, 저기, 말을 거시면↵ 가슴이 두근거려서 일을 망치고 말아요」|말을 걸면 긴장해 일을 그르친다는 승무원의 서투름. 원문 없는 새 이름 헤더는 추가하지 않음.
111|{CID}↵「이봐! 뭘 하는 거야!」|시드가 일을 그르치는 승무원을 질책하는 짧은 고함. 원래 두 느낌표 유지.
112|「함장님! 고생 많으십니다!」|함장에게 하는 승무원의 인사. 현재의 자연스러운 어휘를 유지하고 고생 많으십니다 띄어쓰기만 바르게 함.
113|「저, 저희는 보고만 있어도 좋거든요.↵ 말을 걸어 주시지 않아도 돼요」|おれたち見てる의 목적어/격조사가 생략돼 우리가 보기/우리를 보기 두 독해가 가능. 현행처럼 승무원들이 함장을 보는 감탄으로 잠정 읽되 지켜봐 주시기만 해도 됩니다 대안과 최종 확인점 보존.
114|「역시 함장님이↵ 리더여야만……합니다!」|함장이 리더여야 한다며 서투르게 높이는 승무원의 말. 말중간 침묵과 끝 느낌표 유지.
115|견습 파일럿(LV7)↵「앗! 갈까요?」↵    간다↵    안 간다|LV7에서는 원래 わ 한 소리로 짧아진 놀람을 반영. ASK의 닫힌 낫표와4칸·선택 순서는 그대로.
116|견습 파일럿(LV7)↵「앗! 갑니다!」|출발 반응의 자연스러운 현행과 LV7·두 느낌표 유지.
'''
P={}
for line in plans.splitlines():
 if not line:continue
 i,t,reason=line.split('|');i=int(i);assert i not in P;P[i]=(t.replace('↵','\n'),reason)
assert set(P)==set(ids)
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
refbase=pipeline/'원본자료/리메이크-리버스';allrefs=[];refcounts={};refhash={}
for ed in['Remake','Rebirth']:
 p=refbase/(ed+'.csv');refhash[ed]=sha256(p.read_bytes()).hexdigest()
 with p.open(encoding='utf-8-sig',newline='')as f:
  rr=list(csv.DictReader(f));refcounts[ed]=len(rr)
  allrefs +=[{'edition':ed,'csv_record':i+2,**r}for i,r in enumerate(rr)]
need={'$C2210_MAIN_0500_0200_00_cld','$C2210_MAIN_0500_0300_00_cld','$C2210_MAIN_4220_2000_00_snk','$COSME_QST_04_1100_0200_00_red','$C3210_MAIN_1500_0500_00_cid','$C2210_MAIN_0800_1200_00_rgs','$menu_Loading_Character_Heidegger_Title','$name_hyd','$name_hjo','$ev_slu5b_1430_0060_cld_0','$tk_slum7_6623_0020_dh20_0','$C2410_MAIN_6300_0400_00_jny','$C3110_MAIN_5400_1700_00_cat','$GRASE_QST_04_0500_0900_00_red','$tk_tnnl4_0410_0030_blt_0','$C3210_MAIN_0500_1210_00_blt','$ev_slum7_4060_0130_cld_0','$tk_slum7_6760_0120_cc39_0','$ev_undg6_8140_0170_rez_0','$C3110_MAIN_4400_0600_00_yfi','$C2510_MAIN_2400_0300_00_blt'}
refs=[r for r in allrefs if r['id']in need and r['kr_text']and not r['kr_text'].startswith('$')];refkeys={r['id']:r for r in refs};assert len(refkeys)==len(need)
refs_by_id={17:['$ev_slum7_4060_0130_cld_0','$tk_slum7_6760_0120_cc39_0','$ev_undg6_8140_0170_rez_0','$C3110_MAIN_4400_0600_00_yfi'],1:['$C2210_MAIN_0500_0200_00_cld','$C2210_MAIN_0500_0300_00_cld'],5:['$tk_tnnl4_0410_0030_blt_0','$C3210_MAIN_0500_1210_00_blt'],13:['$ev_slu5b_1430_0060_cld_0'],91:['$COSME_QST_04_1100_0200_00_red'],86:['$name_hjo'],103:['$menu_Loading_Character_Heidegger_Title','$name_hyd'],96:['$C3110_MAIN_5400_1700_00_cat'],92:['$GRASE_QST_04_0500_0900_00_red']}
for i in ids:
 jp=next(r for r in D[0]['FSHIP_23.DAT']if r['string_id']==i)['japanese'];rr=refs_by_id.setdefault(i,[])
 if'ハイウインド'in jp:rr+=['$C2210_MAIN_0500_0200_00_cld','$C2210_MAIN_0500_0300_00_cld']
 if'コレル'in jp:rr+=['$C2410_MAIN_6300_0400_00_jny']
 if'コレル魔晄炉'in jp:rr+=['$C2510_MAIN_2400_0300_00_blt']
 if'コンドルフォート'in jp:rr+=['$C2210_MAIN_4220_2000_00_snk']
 if'ヒュージマテリア'in jp:rr+=['$C2210_MAIN_0800_1200_00_rgs']
 if'ライフストリーム'in jp:rr+=['$tk_slum7_6623_0020_dh20_0']
 if i in[18,32,64,65,66]:rr+=['$C3210_MAIN_1500_0500_00_cid']
 refs_by_id[i]=list(dict.fromkeys(rr))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
lexical_longs=['ミディール','メンバー','ハイウインド','パイロット','コンドルフォート','リーダー','ポーズ','クレーター','ライフストリーム','スパイ','ヒュージマテリア','ハート','オペレーション・ルーム','ハイデッカー']
rows=[];stats=Counter();var=[];hx=[];warn=[];askcalls=[];rawexact=[]
prior=set()
for f in w.glob('events-batch-*-proposals.json'):
 x=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(x,list):prior|={(r.get('field'),r.get('string_id'))for r in x if isinstance(r,dict)}
assert not{('FSHIP_23.DAT',i)for i in ids}&prior
for i in ids:
 b={str(d+1):next(r for r in D[d]['FSHIP_23.DAT']if r['string_id']==i)for d in range(3)};r=b['1'];jp=r['japanese'];ko,reason=P[i]
 assert all(len({json.dumps(v[k],sort_keys=True,ensure_ascii=False)for v in b.values()})==1 for k in['japanese','japanese_hex','original_references'])
 assert tokens(jp)==tokens(ko),(i,'tokens',tokens(jp),tokens(ko));assert punct(jp)==punct(ko),(i,'punct',punct(jp),punct(ko));assert latin(jp)==latin(ko),(i,'English');assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(i,'numbers');assert jp.count('〜')==ko.count('〜'),(i,'waves')
 body=jp
 for word in lexical_longs:body=body.replace(word,'')
 assert body.count('ー')==ko.count('ー'),(i,'expressive longs',body,ko)
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(i,'spaces')
 assert not any(v['unmapped_korean_glyphs']for v in b.values())
 if len({v['korean']for v in b.values()})>1:var.append(i)
 elif len({v['patched_hex']for v in b.values()})>1:hx.append(i)
 check=[]
 for ask in r['ask']:
  raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;start,end=raw[4:6];count=end-start+1
  for text in[jp,ko]:assert len(text.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n'))>=end+1
  askcalls.append({'field':'FSHIP_23.DAT','string_id':i,**ask});check.append('ASK '+ask['bytes']+'; 선택행2/3·4칸과 간다/안 간다 순서 보존.')
 wins=[z['width']for v in b.values()for z in v['patched_windows']]or[z[1][2]for v in b.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
 if px>win or(ko!=r['korean']and px>win-16):warn.append(['FSHIP_23.DAT',i,px,win,cur]);check.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 문구·조사·줄·창은 폭 맞춤으로 변경하지 않음.')
 if i==22:check.append('い場所는 居場所(いばしょ)의 혼용 표기 독해. 오타 확정 아님. 小学館大辞泉 https://kotobank.jp/word/居場所-435522')
 if i==113:check.append('목적어/격조사 생략에 따른 우리가 보기/우리를 보기 독해 최종 확인. 지켜봐 주시기만 해도 됩니다 대안도 보존.')
 if i in[30,62,63,110,112,113,114]:check.append('원문 무명 헤더 유지. 호출용 actor/script의 역할은 evidence에만 기록.')
 if i in[8,9,19,28,92]:check.append('연결 어구·감정의 의도된 반복 보존.')
 if i in[75]:check.append('미딜 직접 공식 한국어 출전 미확인 잠정.')
 if i in[34,35,67]:check.append('OPERATION 영문은 그대로, 같은 방의 가타카나 명칭은 오퍼레이션·룸으로 구별. 전체 한국어 공식명 미확인.')
 exact=[]
 for part in[jp]+re.findall(r'「([^」]*)」',jp):
  for o in allrefs:
   if o['jp_text']==part and o['kr_text']and not o['kr_text'].startswith('$'):
    q={'edition':o['edition'],'file':o['file'],'id':o['id'],'jp_actor':o['jp_actor'],'jp_text':o['jp_text'],'kr_text':o['kr_text'],'comparison_scope':'whole_payload'if part==jp else'closed_speech_body','source_part':part};exact.append(q);rawexact.append({'field':'FSHIP_23.DAT','string_id':i,**q})
 rows.append({'field':'FSHIP_23.DAT','discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:v['korean']for d,v in b.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in b.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in b.items()},'current_references_by_disc':{d:v['patched_references']for d,v in b.items()},'text':ko,'reason':reason,'checks':check,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[refkeys[k]for k in refs_by_id[i]],'raw_exact_candidates':exact,'status':'draft','final_wording_held':i==113,'apply':False})
 stats['keep'if ko==r['korean']else'edit']+=1
assert len(var)==78 and len(hx)==12 and len(askcalls)==3
cachehash=L('parallel-translation-assignments-174.json')['cache_hashes'];assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cachehash.items());unread=[r['string_id']for r in D[0]['FSHIP_23.DAT']if r['string_id']not in ids];assert unread==[0,71,72,95,98,99,100,101]
checks={'rows':108,'stats':dict(stats),'ask_rows':3,'ask_calls':askcalls,'acquisitions':0,'original_JP_hex_refs_all3_equal':True,'current_text_variants':var,'current_same_decoded_hex_variants':hx,'current_unmapped_glyphs':0,'source_controls_LF_NEW_names_English_numbers_spaces_punctuation_waves_expressive_long_marks_preserved':True,'source_LV3_to7_and_Z8_Z4_preserved':True,'original37_unclosed_ASK_82_115_closed_preserved':True,'width_warnings':warn,'width_over_count':sum(x[2]>x[3]for x in warn),'raw_exact_candidates':rawexact,'same_event_full_dialogue_transplants':0,'official_same_name_title_adopted':1,'normalization_as_sole_exact_proof':False,'official_reference_rows':len(refs),'final_wording_held':[['FSHIP_23.DAT',113]],'source_full108_and_currentD1_read':True,'current_D2_D3_difference_full_read':True,'source_stored_header_slots':117,'source_current_nonempty_or_referenced_cache_slots':116,'selected_direct_reference_ids':108,'unread_cached_ids':unread,'source_current_empty_unreferenced_slot60_three_disc_direct_read':True,'existing_published_coordinate_overlap':0,'source_cache_hashes':cachehash,'source_cache_hashes_unchanged':True,'reference_csv_sha256':refhash,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
evidence={'scope':scope,'reference_table_rows':refcounts,'reference_csv_sha256':refhash,'official_rows':refs,'raw_exact_candidates':rawexact,'same_event_full_transplants':0,'same_original_train_quote_reference':{'output99':'outputs/99-곤가가-상점과-여관의-동료들.md','field':'GNINN.DAT','string_id':179,'differences':'99は ナシ,この/よあり;175/10はできねえ·このなし。','shared_KR_lexemes':['우리가 올라타 버린','중도 하차']},'reading_by_map':{'FSHIP_23.DAT':{'header_slots':117,'cached_ids':[r['string_id']for r in D[0]['FSHIP_23.DAT']],'source_read_ids':ids,'current_all3_read_ids':ids,'unread_cached_ids':unread,'direct_read_empty_unreferenced_ids':[60]}},'empty_slot60_evidence':{'method':'원본3장/현재PPF3장 read_field 직접 재독','source_tokens_by_disc':{'1':[],'2':[],'3':[]},'current_tokens_by_disc':{'1':[],'2':[],'3':[]},'source_current_references':None,'reason_missing_from_review_cache':'review.py285~286에서 양측join_bytes==빈문자열이고참조도없으면생략','not_an_extraction_failure_or_missing_prose_claim':True},'source_cache_hashes':cachehash,'provisional_names':['ミディール','オペレーション・ルーム'],'whole_script_read_claimed':False,'script_context_read':['0x07e0~0x0c50','0x0d00~0x1010','0x1100~0x1550'],'web_primary_sources':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','used':'원작시드의일행수습역할/티파불안/레드어린본모습/빈센트죄책감·인물태도참고','scope':'개별대사화자·번역정답확정아님'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/cid.html','used':'현대판시드조종사와운송협력.원작동일진행과혼동금지'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/vincent.html','used':'긴잠과속죄의현대소개.물리적마음소멸증명아님'},{'url':'https://kotobank.jp/word/居場所-435522','used':'小学館大辞泉居場所のいるところ독해.い場所를자동오타판정하지않는근거'}],'related_works_search_limit':{'queries':['site:jp.square-enix.com/ccffvii_reunion ミディール','미딜 크라이시스 코어 리유니온','site:jp.finalfantasy.com ミディール'],'result':'같은지명의한국어정식화면/대사직접근거미확보.공략/미확인후속작최신검색결과는권위근거로채택하지않음.','all_official_works_absence_claimed':False},'narrative_decisions':{'Tifa':'클라우드가모든해결을해준다는객관판정아님.허위인격의진실을대신정답으로말해주지않고직접확인하고싶은마음을유지.','Barret':'회복을기다리자만하지말라면서귀환하면놀라게하자는속마음.자기한계를인정하고비공정의새목적을들어시드를설득.','Cid':'자기소유비공정→별을구하는배라는지목에마음이움직여책임수락.신라기술에대한일반철학정답추가없음.','Vincent':'희망·절망의이면과큰사랑의위험은상처를지닌인물의관점.작품이사랑을부정한다고단정하지않음.','Cait':'정보를얻는행위가아니라신라정보를동료에게전달.원문사투리/존대를임의한국지역사투리로치환하지않음.','Red':'아버지에게들은지리를흐릿하게기억·부재동료/에어리스몫까지약속.추정을과학적확정지도나에어리스생환근거로쓰지않음.'},'full_history_clone':True,'root_only_shared_outputs_ledger':True,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
save('suggestions.json',rows);save('checks.json',checks);save('evidence.json',evidence);save('official-references.json',refs)
print('175초안',len(rows),dict(stats),'공식',len(refs),'원시exact',len(rawexact),'ASK',len(askcalls),'폭',len(warn),sum(x[2]>x[3]for x in warn),'보류113')
