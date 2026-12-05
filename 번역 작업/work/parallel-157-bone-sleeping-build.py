from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,csv,re,sys,copy
w=Path('work');pre='parallel-157-bone-sleeping-'
L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(name,obj):(w/(pre+name)).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(f'events-extraction-forgotten-capital-disc{d}.json')for d in(1,2,3)];scope=L('forgotten-capital-scope-157.json')['maps'];maps=['BONEVIL.DAT','BONEVIL2.DAT','SLFRST_1.DAT','SLFRST_2.DAT']
P={
'BONEVIL.DAT':{
0:('마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.','소지 한도 정본 두 줄. 현재의 하나 이상과 문장 조각을 바로잡고 원문 조건·요청을 모두 남김.'),
3:('본 빌리지','현재의 지명 표기를 잠정 유지하고 원문에 없는 뒤 공백 제거. 정식 한국어 직접 근거 미확인.'),
10:('『번트라인』을 손에 넣었다!','バントライン의 잠정 음역 번트라인. 현행 번틀라인의 틀을 트로 다듬되 같은 무기의 공식 한국어 출전은 확보하지 못해 확정하지 않음. 획득 정본 적용.'),
11:('중요 아이템 『루나 하프』를 손에 넣었다!','キーアイテム은 기존 중요 아이템 계열. 루나 하프는 같은 악기의 잠정 표기이며 여기 원문에는 가운데점이 없고49~58에는 ルナ・ハープ로 나온다. 手に入れた! 정본.'),
12:('『대걸레』를 손에 넣었다!','モップ의 뜻 번역은 자연스러운 현재 표기 유지. 시드의 같은 무기 전체 이름의 공식 한국어는 미확인.'),
13:('『엘릭서』를 손에 넣었다!','Remake의 같은 아이템 전체 이름 エリクサー→엘릭서 직접 확인. 획득 정본 유지.'),
14:('『에텔』을 손에 넣었다!','Remake 같은 아이템 エーテル→에텔 직접 근거와 획득 정본 유지.'),
15:('『라스트 엘릭서』를 손에 넣었다!','같은 아이템의 공식 전체 한국어는 아직 미확인. 현재의 자연스러운 음역을 잠정 유지하며 다른 아이템 엘릭서의 근거를 전체 이름의 근거로 승격하지 않음.'),
16:('『바하무트 영식』 마테리아를 손에 넣었다!','사용자가 지정한 바하무트 영식 표기 적용. 원문은 手に入れた가 아니라 入手이나 같은 획득 알림으로 손에 넣었다! 계열을 사용. 마테리아 앞 띄어쓰기 정리.'),
17:('『피닉스』 마테리아를 손에 넣었다!','Rebirth의 같은 소환수 フェニックス→피닉스 직접 확인. 현대 주논 전승은 원작 획득 장소나 사건에 덧붙이지 않음.'),
18:('『W 아이템』 마테리아를 손에 넣었다!','원래 영어 W를 보존한 잠정 마테리아 이름. Wアイテム 전체의 공식 한국어는 미확인. 아이템 앞 띄어쓰기를 두고 획득 정본 유지.'),
19:('아무것도 없다!','빈 발굴 결과의 자연스러운 현재 표현 유지.'),
20:('『포션』을 손에 넣었다!','Remake 같은 아이템 ポーション→포션 직접 확인과 획득 정본 유지.'),
22:('『에텔 터보』를 손에 넣었다!','Remake $item_hiatel의 같은 아이템 전체 명칭 エーテルターボ→에텔 터보를 띄어쓰기까지 적용.'),
23:('중요 아이템 『5번가 게이트의 열쇠』를 손에 넣었다!','키-아이템을 기존 중요 아이템 계열로 정리. 鍵는 열쇠로 옮긴 잠정 이름이며 같은 열쇠의 공식 전체 표기는 미확인. 원문 入手를 획득 알림 정본으로 처리하고 숫자5 보존.'),
33:('「어서 와, 자연주의자들의 마을.\n 본 빌리지에」','환영 인사의 도치와 두 호흡을 유지. 自然主義者를 고고학자로 임의 교체하지 않고 복수 집단으로 옮김. 원문의 마침표와 쉼표를 유지하며 실제 마을 사람들의 나이나 직책을 새로 확정하지 않음.'),
34:('「뭔가 볼일이라도?」\n    고대종의 도시는 어디지?\n    {AERITH}를 모르나?\n    뭘 하고 있지?','같은 문답머리34/35/40은 같은 한국어. 플레이어의 세 선택지를 순서대로 보존하고 뭘 하고 띄어쓰기만 정리. 일반 호칭과 실제 이름 삽입 보존.'),
35:('「뭔가 볼일이라도?」\n    세피로스를 봤나?\n    뭘 하고 있지?','34/40과 문답머리 통일. 見かけた는 봤는지 묻는 말로 옮기고 원문에 없는 부정이나 장황한 과거 설명은 넣지 않음.'),
36:('「아, 검은 옷을 입은 남자 말이지.\n 고대종의 신전을 찾고 있었어」\n    고대종의 신전?\n    고마워','남자를 알아보고 전하는 주민의 말. 원문 마침표를 물음표로 바꾼 현재D1을 바로잡고 현재D2·3도 별도 보존. 같은 신전 이름은 정식 표기 사용.'),
37:('「쭉 남쪽으로 가면 나오는 곳이야.\n 바로 이 마을과 내해를 사이에 두고\n 반대편에 있지」{NEW}\n「숲속에 우뚝 솟은 피라미드야」\n    어떻게 안에 들어가지?\n    이제 됐어','ちょうど를 대충으로 읽은 현재를 바로로 교정. 内海는 내해로 구별. 도중의 두 페이지와 신전·부자의 돌에 관한 선행 시점 안내를 보존하며 지금 신전이 멀쩡하다는 서술로 일반화하지 않음.'),
38:('「키스톤이 없으면 안 돼」\n    키스톤이 뭐지?\n    아아 알고 있어','같은 열쇠 아이템의 정식 키스톤을 붙여 씀. 원작의 키스톤 설명에 관한 선택지를 내용·순서대로 보존.'),
39:('「말 그대로 열쇠가 되는 돌이야.\n 어디 사는 부자가 가지고 있다는\n 소문이지」','돌의 기능을 풀이하는 말과 소문이라는 전언을 구별. 金持ち를 실제 디오라는 이름으로 바꾸지 않으며 행간의 정보는 보충하지 않음.'),
40:('「뭔가 볼일이라도?」\n    도망치지 않나??\n    뭘 하고 있지?','같은 문답머리 유지. ?? 두 개와 후기 종말 문답의 두 선택지를 보존. 디스크별 문구 차이는 없음.'),
41:('「우리는 이 별의 시작부터\n 지금까지의 역사를 화석을 통해\n 알아 왔어」{NEW}\n「그리고 지금, 이 별의 끝을\n 지켜보려 하고 있어……\n 왠지 마음이 복잡해」','시간 범위를 지금에 도달할 때까지를이라는 번역투로 두지 않고 역사의 범위로 옮김. 원작 始まり와 終わり의 대비·복잡한 마음을 살림. 주민의 종말 인식이지 실제 별의 파멸을 확정한 번역자 서술이 아님.'),
42:('「고대종의 도시?\n 아아, 잊혀진 도시 말이군」','古代種の都와 忘らるる都를 질문·답에서 구별. Rebirth 빈센트의 원시 전체 지명 忘らるる都→잊혀진 도시 직접 근거를 사용.'),
43:('「그 여자애 말인가?\n 난 그만두라고 했는데도\n 【잠의 숲】에 들어갔어」','말렸는데도 들어갔다는 역접을 유지. 현행의 말이야를 반복하지 않고 주민의 경고와 에어리스의 선택을 남김. 원문에 없는 화자나 여자아이 이름을 덧붙이지 않음.'),
44:('「화석을 발굴하고 있어.\n 대지가 들려주는, 이 별의 역사를……」','화석을 발굴하며 별의 역사를 찾는 두 겹의 목적어와 말줄임을 살림. 원문의 대지 의인화를 구체적 설정 설명으로 확정하지 않음.'),
46:('「뭐 좀 사 갈래?」','買ってく는 사서 간다는 뜻의 상인 권유. 원문에 없는 장사꾼 직함·관계는 추가하지 않고 자연스러운 구어로 옮김.'),
49:('「루나·하프는 이 땅속에 잠들어 있어.\n 발굴해 달라면 맡아 주지」\n    발굴을 부탁한다\n    물건을 사고 싶다\n    지금은 볼일 없다','맡아 준다는 의뢰 수락을 명확히 하고 발굴해 주었음 한다면의 부자연스러운 호응을 교정. 원문 ルナ・ハープ의 가운데점은 유지하고 획득11의 무중점 표기와 구별. 정식 이름은 미확인.'),
50:('「루나·하프만 발굴하는 건 아니야.\n 뭘 발굴할까?」\n    루나·하프\n    제법 괜찮은 보물\n    보통 보물','보물 두 등급을 물건으로 뭉개지 않고 宝의 보물로 유지. 루나·하프 선택지와 두 보물의 순서를 보존.'),
51:('「그건 이미 발굴했어」','이미 발굴했다는 결과를 말하는 짧은 현재 문맥 유지. 말한 내용의 인용형이라고를 불필요하게 남기지 않음.'),
52:('「좋아! 그럼, 내 스태프를 빌려주지.\n 발굴 지점을 정해 줘!」','俺の와 팀을 빌려 준다는 제안을 유지. 스탭은 스태프로, ポイント는 발굴 지점으로 옮겨 조작 설명과 통일. 지점을 정해 달라는 요청을 명확히 함.'),
54:('「이 지층에 별의 기억이\n 층층이 쌓여 있어요.\n 낭만이 느껴지지 않아요?」','積み重ね의 층층이 쌓임을 살리고 ロマン을 연애의 로맨틱함보다 탐구의 낭만으로 옮김. 기억의 층위는 주민의 시적인 설명으로 남김.'),
55:('「이 앞의 숲은【잠의 숲】이라고 불러요.\n 숲이 잠들어, 졸고 있는 동안은 그곳에\n 잘못 들어선 사람을 홀린다고 해요.\n 들어가면 다시는 나올 수 없다고도……」','전해 들은 숲의 성질과 돌아올 수 없다는 소문을 확정 설명으로 바꾸지 않음. 네 줄·【】·쉼표·말줄임을 지키고 헤매이게 같은 표기·호응을 다듬음.'),
56:('「하지만 아까, 분홍 옷의 여자애와\n 검은 옷의 남자가 들어갔어요.\n 괜찮을까요?」','ピンク/黒い를 장면상 옷 색으로 읽어 한국어에서 피부색처럼 들리는 표현을 피함. 원문에 없는 두 사람의 이름·동행 관계는 확정하지 않음. 들어갔다는 관찰과 걱정의 물음을 구별.'),
57:('「루나·하프라는 악기가 있으면\n 【잠의 숲】이 깨어날 거예요」{NEW}\n「깨어나면, 숲은 길을 열어 준다고\n 전해져요」','はず의 기대와 言われています의 전언을 구별해 풀림. 잠에서 깨어난다는 어휘를 SLFRST2/150의 결과와 연결하고 두 페이지를 유지.'),
58:('「아까 온 분홍 옷의 여자애도 루나·하프를\n 써서 숲을 빠져나갔어」\n    루나·하프를 갖고 싶어\n    관심 없어','하프를 써서 통과했다는 전언. 선택지 欲しい는 갖고 싶다는 소유의 바람으로 남겨 필요와 동일시하지 않음. 고유명사 중점과 두 선택지 순서 보존.'),
59:('「아래 텐트에 있는 남자한테 물어봐」','아래 텐트의 남자에게 문의하라는 안내. 원작 聞いてなの 편한 말끝을 뜬금없는 존대 명령으로 바꾸지 않음.'),
60:('「우리는 최신 시스템으로 지하에\n 묻힌 것들을 찾아내요.\n 폭탄으로 인공 지진을 일으켜\n 그 진동의 반사를 측정하죠」','설명자의 구어를 살리고 첫 문장과 다음 문장의 종결을 달리함. 원작의 反射를 반사로 유지하며 BONEVIL2/30의 反動와 몰래 합치지 않음.'),
66:('「발굴이라는 건 꾸준히 해야 하는 작업이야.\n 우리가 파낸 보물은 텐트\n 옆의 상자에 넣어 두거든.\n 기억해 둬」','地道의 꾸준한 작업이라는 뜻과 텐트 옆 보관 상자를 살림. 실제 배치·보물 종류나 발굴 확률을 대사에 추가하지 않음. 조사나 의미를 폭 때문에 줄이지 않음.'),
67:('「여, 역시 무서워……」','말더듬과 무서움을 인정하는 짧은 현재 표현 유지하고 띄어쓰기만 정리.')},
'BONEVIL2.DAT':{
3:('본 빌리지','BONEVIL/3과 같은 원시 지도명을 같은 잠정 한글로 유지. 원문에 없는 뒤 공백 제거.'),
26:('☐버튼을 눌러 스태프의\n배치 장소를 정해 주세요.','버튼 기호와 두 줄의 조작 순서 보존. スタッフ를 스태프로 통일하고 의의 관계를 남김.'),
27:('    조사를 지시(100길)\n    더는 필요 없어','비용100과 괄호·들여쓰기4칸, 두 선택지 순서 보존. 조사를 지시하는 항목과 추가 인원 불필요 항목을 구별.'),
28:('돈이 부족해서\n배치하지 못했습니다.','비용 부족으로 배치가 되지 않았다는 부정 결과. 현재의 딱딱한 그러므로보다 자연스럽게 이유를 이음.'),
29:('☐버튼을 누르면 조사용 폭탄이\n땅속에서 폭발합니다.','조작 기호·누르면의 조건·두 줄을 유지. 현재D1의 불필요한 의를 덜고D2·3의 자연스러운 문구와 정렬.'),
30:('각 스태프는 폭발의 반동을 계산해\n목표물이 묻힌 방향을 가리킵니다.\n즉 스태프들의 시선이 교차하는\n지점이 발굴 지점입니다.','埋蔵物를 매립물로 오역하지 않고 묻힌 목표물로 명확히 함. 방향을 가리킨다는 동작과 시선의 교차를 남김. 反動는 반동으로, 앞선60의 反射와 구별.'),
31:('지하를 조사할 지점으로 이동해 ☐버튼으로\n결정해 주세요. 구멍을 파서 조사합니다.','지하 조사와 이동·결정·구멍 파기의 순서를 보존. 地下를 지층으로 바꾸지 않고 원문 버튼 위치와 두 문장을 유지.'),
32:('「그럼 이 지점을 파겠습니다.\n 하룻밤 자고 나면, 결과물이 마을의 보물 상자에\n 들어가 있을 거예요」','원문은 村のたからばこ이며 텐트 옆이라는 설명을 여기에 새로 덧붙이지 않음. 一晩ねれば의 잠을 자는 조건과 보관 결과를 온전한 말로 이으며 두 문장 종결을 달리함.')},
'SLFRST_1.DAT':{
2:('잠의 숲','현재의 잠의 숲을 잠정 지명으로 유지하고 원문에 없는 뒤 공백 제거. 원시 두 CSV의 이 지명 직접 한국어는 미확인.'),
151:('{AERITH}\n「{CLOUD}, 알아보겠어?」','わかる?는 꿈 장면에서 상대에게 인지가 되는지 묻는 짧은 말. 현재의 알아보겠어를 자연스러운 인지 질문으로 유지하며 소리가 들리냐·정체를 이해하냐로 확정하지 않음.'),
152:('{CLOUD}\n「그래, 알아보겠어.\n 아까는 미안했어」','わかるよ를 151의 알아보겠어와 같은 어휘로 받아 인지와 사과를 분리. 현재의 원문에 없는 {AERITH} 삽입 대신 원래의 대답을 복원하고 지시된 원작 이름 삽입 수를 보존.'),
153:('{AERITH}\n「너무 신경 쓰지는 마」','気にしないほうがいいよ의 다독이는 권유를 친구에게 하는 부드러운 한국어로 옮김. 허용의 좋아라는 어색한 직역을 피하고 뒤에서 다시 쓰는 신경 쓰다를 남김.'),
154:('{CLOUD}\n「……그럴 수는 없어」','에어리스의 권유를 따르기 어렵다는 클라우드의 짧고 가라앉은 답. 단순 작전의 무리라는 설명보다 지금의 죄책감에 맞는 그럴 수는 없어로 옮김.'),
155:('{AERITH}\n「그렇구나……」','클라우드가 신경 쓰지 않을 수 없음을 받아들이는 そっか. 다음의 장난스러운 제안 전에 이해하고 멈추는 호흡을 남김.'),
156:('{AERITH}\n「그럼, 실컷 신경 써 버리면 어때?」','신경 쓰지 말라는 말 뒤 그럼 실컷 신경 써 보라는 에어리스 특유의 뒤집는 권유. 걱정을 무시하는 냉담함이나 완치 방법으로 해설하지 않음. ちゃえば의 가벼운 놓아 버림과 물음을 살림.'),
157:('{AERITH}\n「세피로스는, 나한테 맡겨」','Rebirth C3510_MAIN_1300_1000의 같은 화자·상대·세피로스 저지 부탁과 직접 연결. 원작 セフィロスのこと、わたしにまかせて와 현대 セフィロスのこと\\u3000わたしにまかせて는 쉼표/표시 공백만 달라 어휘를 세피로스는 나한테 맡겨 그대로 사용하고 원래 쉼표를 복원. raw exact라고 판정한 것은 아님.'),
158:('{AERITH}\n「그리고, {CLOUD}는\n 자기 자신을 생각해」','원작 そして와 自分のこと에 맞춰 그리고와 자신을 사용. 현대0600은 でも와 だけ가 있고0800에는 本当の自分を見つけて까지 추가되어 있으므로 원작에 하지만/자신만/진짜 자신을 찾으라는 말을 이식하지 않음. 현재의 원문에 없는 한 줄·뒤 공백·만을 제거.'),
159:('{AERITH}\n「네가 망가지지 않도록, 응?」','직전의 자기 자신을 생각하라는 말이 클라우드의 붕괴를 막으려는 부탁으로 이어짐. 원문 壊れる의 망가짐과 응?라는 다정한 확인을 남기고 정체성에 관한 확정 진단이나 새 이유는 넣지 않음.'),
160:('{CLOUD}\n「여긴…… 어디지?」','장소를 묻는 클라우드의 자연스러운 현재 표현과 침묵 유지. 꿈의 존재 방식에 관한 새 설정은 넣지 않음.'),
161:('{AERITH}\n「이 숲은{CYAN}【고대종의 도시】{WHITE}로 이어지는……\n {CYAN}【잠의 숲】{WHITE}이라고 해」','두 지명을 구별하며 색상 코드 CYAN/WHITE 두 쌍·【】·줄 전환·침묵을 원문 위치대로 유지. 원문에 없는 첫 코드 앞 공백을 덧붙이지 않음.'),
162:('{AERITH}\n「세피로스가 메테오를 쓰는 건\n 시간문제야」{NEW}\n「그러니까, 그걸 막을 거야.\n 그건 살아남은 세트라인\n 나만이 할 수 있어」','메테오 사용의 시간문제와 스스로 막겠다는 주도성을 살림. 현대는 흑 마테리아 사용/세트라만이라고 표현이 달라 원작의 메테오·생존자라는 말을 유지. 뜻만 나만이 가능해로 딱딱하게 두지 않음.'),
163:('{AERITH}\n「그 비밀은, 이 앞에 있어」','이 앞이라는 방향을 유지하고 뒤164에서 확신을 스스로 고치는 흐름에 연결. 추가 위치나 이미 알고 있다는 해설 없음.'),
164:('{AERITH}\n「아니…… 있을 거야.\n 그렇게, 느껴져.\n 무언가에 이끌리는 느낌이, 들어」','あるの를 あるはず로 스스로 고치는 말. ううん을 긍정 으응으로 두지 않고 아니로 복원해 확신의 낮아짐을 보존. 세 번의 느끼는 표현을 전지적 지식으로 바꾸지 않고 원래 쉼표와 세 줄 유지.'),
165:('{AERITH}\n「그럼, 나, 갈게.\n 다 끝나면 또 보자, 응?」','말을 끝내며 나중에 다시 보자는 친밀한 부탁. また의 미완 인사를 한국어에서 자연스럽게 풀되 원문의 쉼표·물음을 지키고 실제 재회나 죽음을 예고한 확정 서술로 해설하지 않음.'),
166:('{CLOUD}\n「{AERITH}?」','떠나가는 이름을 되묻는 클라우드의 짧은 호명과 이름 삽입 유지.'),
167:('세피로스\n「이런 이런……\n 우리를 방해할 생각인 모양이군.\n 성가신 아가씨라고 생각하지 않나?」','곤란한 아가씨라 생각되지 않나의 번역투를 세피로스의 낮고 유도적인 반문으로 다듬음. 私たち를 우리로 보존하되 누구까지 포함하는지 원문만으로 확정하지 않음. 클라우드에게 함께 판단하라고 유도하는 뉘앙스는 번역 해석으로 기록.'),
168:('세피로스\n「슬슬 저 아가씨도…」','끝을 말하지 않는 위협의 단편과 한 점 말줄임표 유지. 뒤 사건을 이유로 죽이겠다는 말을 여기에 덧붙이지 않음.')},
'SLFRST_2.DAT':{
2:('잠의 숲','SLFRST1/2와 같은 원시 지도명을 같은 잠정 한글로 유지.'),
7:('『쿠자타』 마테리아를 손에 넣었다!','Rebirth의 같은 소환수 クジャタ→쿠자타를 직접 확인해 현행 크쟛타 교정. 현대 곤가가 전승이나 재현 전투의 새 설정은 원작 획득에 붙이지 않음. 획득 정본.'),
150:('잠의 숲이 깨어났다……','めざめた의 깨어남을 BONEVIL/57의 숲이 깨어난다는 설명과 같은 어휘로 잇고 자연스러운 과거형으로 옮김. 원래 두 점 말줄임표 유지.')}
}
assert sum(len(v)for v in P.values())==71 and all(set(P[m])==set(scope[m])for m in maps)
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
modern=[]
for edition in ['Remake','Rebirth']:
 for n,r in enumerate(csv.DictReader((pipeline/'원본자료/리메이크-리버스'/f'{edition}.csv').open(encoding='utf-8-sig',newline='')),2):modern.append({'edition':edition,'csv_row':n,**r})
refs=[];ids={'$item_elixir','$item_atel','$item_hiatel','$item_potion','$C3510_MAIN_2200_0110_00_vin','$C3510_MAIN_2300_0300_00_red','$C3210_MAIN_2200_0100_00_cld','$C3210_MAIN_2500_0800_00_cld','$WORLD_CDV_01_0100_26300_00_chd','$WORLD_CDV_01_0300_0900_00_chd','$WORLD_CDV_01_0100_25700_00_chd','$WORLD_CDV_01_0300_0400_00_chd','$ev_slu5b_4090_0080_elm_0','$ev_sbil0_2830_0030_art_0'}
for q in modern:
 if q['id']in ids or q['id'].startswith('$C3510_MAIN_1300_')or q['id'].startswith('$C3510_MAIN_1200_'):refs.append({k:q.get(k)for k in ['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']})
assert ids<={q['id']for q in refs};refindex={q['id']:q for q in refs}
byrow={('BONEVIL.DAT',13):['$item_elixir'],('BONEVIL.DAT',14):['$item_atel'],('BONEVIL.DAT',17):['$WORLD_CDV_01_0100_25700_00_chd','$WORLD_CDV_01_0300_0400_00_chd'],('BONEVIL.DAT',20):['$item_potion'],('BONEVIL.DAT',22):['$item_hiatel'],('BONEVIL.DAT',36):['$C3210_MAIN_2200_0100_00_cld'],('BONEVIL.DAT',38):['$C3210_MAIN_2500_0800_00_cld'],('BONEVIL.DAT',42):['$C3510_MAIN_2200_0110_00_vin','$C3510_MAIN_2300_0300_00_red'],('SLFRST_2.DAT',7):['$WORLD_CDV_01_0100_26300_00_chd','$WORLD_CDV_01_0300_0900_00_chd']}
for i in range(151,169):byrow['SLFRST_1.DAT',i]=[q['id']for q in refs if q['id'].startswith('$C3510_MAIN_1300_')]
byrow['SLFRST_1.DAT',162]+=['$ev_sbil0_2830_0030_art_0','$ev_slu5b_4090_0080_elm_0']
for i in [167,168]:byrow['SLFRST_1.DAT',i]+=[q['id']for q in refs if q['id'].startswith('$C3510_MAIN_1200_')]
rows=[];stats=Counter();variants=[];hexvars=[];warn=[];asks=[];exact=[]
acq={('BONEVIL.DAT',i)for i in [10,11,12,13,14,15,16,17,18,20,22,23]}|{('SLFRST_2.DAT',7)}
provisional={('BONEVIL.DAT',i)for i in [3,10,11,12,15,18,23,33,49,50,57,58]}|{('BONEVIL2.DAT',3),('SLFRST_1.DAT',2),('SLFRST_1.DAT',161),('SLFRST_2.DAT',2)}
cachefiles=[f'events-extraction-forgotten-capital-disc{d}.json'for d in(1,2,3)]+[f'forgotten-capital-{kind}-disc{d}-157.json'for kind in ['topology','event-scripts']for d in(1,2,3)];cachehash={n:sha256((w/n).read_bytes()).hexdigest()for n in cachefiles}
for m in maps:
 for i in scope[m]:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,why=P[m][i]
  for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1,(m,i,k)
  assert tokens(jp)==tokens(ko),(m,i,'tokens',tokens(jp),tokens(ko))
  assert punct(jp)==punct(ko),(m,i,'punct',punct(jp),punct(ko))
  assert literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'literal')
  assert jp.count('〜')==ko.count('〜'),(m,i,'waves')
  for fn in [lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  checks=[]
  if(m,i)in provisional:checks.append('고유명사 전체의 정식 한국어 직접 근거 미확인. 현재/원문에 따른 잠정안이며 공식으로 확정하지 않음.')
  if len({v['korean']for v in by.values()})>1:variants.append([m,i]);checks.append('현재 문구의 세 디스크 차이를 current_by_disc와hex에 보존. 실제 화면 오류를 본 확인이 아님.')
  elif len({v['patched_hex']for v in by.values()})>1:hexvars.append([m,i]);checks.append('현재 문구는 같지만 원시 hex 디스크 차이 보존.')
  for a in r['ask']:
   raw=bytes.fromhex(a['bytes']);assert raw[0]==0x48 and raw[3]==i;pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in [jp,ko]];st,en=raw[4:6];cnt=en-st+1
   assert len(pg[0])-cnt==st and [len(s)-len(s.lstrip(' '))for s in pg[0][-cnt:]]==[len(s)-len(s.lstrip(' '))for s in pg[1][-cnt:]],(m,i,'ask')
   asks.append({'field':m,'string_id':i,**a});checks.append('ASK '+a['bytes']+' @'+a['at'])
  if(m,i)in acq:assert '손에 넣었다!'in ko;stats['acquisition']+=1
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warn.append([m,i,px,win,cur]);checks.append(f'기본 이름 기준 글꼴 추정{px}px / 세 디스크 최소 현행 창{win}px. 조사·공식어휘·대사 호흡을 줄이지 않고 폭 확인 필요.')
  close=re.findall('「([^「」]*)」',jp)
  hit=[q for q in modern if q['jp_text']==jp or q['jp_text']in close]
  if hit:exact.append({'field':m,'string_id':i,'rows':[{k:q.get(k)for k in ['edition','file','id','jp_actor','jp_text','kr_text']}for q in hit]})
  if m=='SLFRST_1.DAT'and i==151:checks.append('わかる의 인지 양상은 원문만으로 소리/시각/정체 이해 중 하나로 확정하지 않음. 현재의 알아보겠어를 유지한 문맥안.')
  if m=='SLFRST_1.DAT'and i==157:checks.append('동일 어휘의 직접 대응이지만 원시 JP 부호/표시 공백 차이가 있어 raw exact 아님. 정식 한국어에 원작 쉼표를 유지한 안.')
  if m=='SLFRST_1.DAT'and i==158:checks.append('원작에는 だけ가 없음. 현재/현대판의 자신에 대해서만을 그대로 가져오지 않음. 원작 LF 두 개로 복원.')
  stats['keep'if ko==r['korean']else'edit']+=1
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'proposed':ko,'reason':why,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[refindex[k]for k in byrow.get((m,i),[])],'status':'draft-provisional-name'if(m,i)in provisional else'draft','speaker_or_first_sound_uncertain':False,'final_wording_held':False,'apply':False})
assert len(rows)==71 and stats['acquisition']==13 and len(asks)==14 and len({(a['field'],a['string_id'])for a in asks})==10 and len(variants)==13 and not hexvars
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cachehash.items())
# Read-only evidence, drafts only. Shared outputs, counters, source caches and ROMs are never written.
save('suggestions.json',rows);save('checks.json',{'rows':71,'stats':dict(stats),'ask_calls':14,'ask_rows':10,'ask_evidence':asks,'source_all3_JP_hex_refs_equal':True,'current_text_variants':variants,'same_decoded_hex_variants':hexvars,'current_unmapped_glyphs':0,'source_controls_newlines_spaces_punctuation_original_English_numbers_waves_preserved':True,'width_warnings':warn,'raw_exact_candidate_coordinates':exact,'confirmed_same_event_full_transplants':0,'punctuation_only_direct_counterpart_SLFRST1_157':True,'same_phrase153_156_key_verb_matched':True,'source158_no_only_added_and_current_extra_line_removed':True,'source164_self_correction_uncertainty_preserved':True,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True})
save('official-references.json',refs)
save('evidence.json',{'selection':{m:scope[m]for m in maps},'source_full_text_read':71,'current_all3_full_text_read':71,'region_extracted_slots':2740,'region_active_ids':283,'not_all_region_slots_read':True,'reference_tables_scanned':{'Remake':29868,'Rebirth':22322},'original_cache_hashes_unchanged':cachehash,'official_rows':refs,'raw_exact_candidates':exact,'normalization_as_sole_match_proof':False,'source_script_evidence':{'SLFRST1_actor_names':L('forgotten-capital-topology-disc1-157.json')['SLFRST_1.DAT']['event_actor_names'],'SLFRST1_shared_dream_condition_and_exit':['01f5: if2 20 00 00 7e 02 03 ac','01fd: if d0 50 01 09 a6','022d: reqew 04 c3','0247: wsize 03 36 00 0a 00 c4 00 49 00','0251: mes 03 a7','0254: reqew 05 c3','0295: set2 20 00 7e 02','029e: mjump 67 00 00 00 00 00 03 00 00'],'SLFRST2_awake':['01e2: if2 20 00 00 8c 02 03 93','01ea: if 10 e7 03 09 8d','023c: mes 03 96','0256: set2 20 00 8c 02'],'SLFRST2_Kujata':['02db: mes 00 07','02de: smtra 00 00 52 00 00 00','02e5: biton f0 21 07'],'BONEVIL_later_dialogue_condition':['0812: if2 20 00 00 f0 03 02 3e','0828: ask 05 00 28 01 02 02','083f: mes 00 29'],'limits':'조건/호출을 정적으로 읽었으며 이벤트 실제 도달·시청각·꿈의 존재 방식은 직접 실행 검증하지 않음.'},'same_name_punctuation_variant':{'BONEVIL11':'ルナハープ→루나 하프','BONEVIL49_50_57_58':'ルナ・ハープ→루나·하프','status':'같은 악기로 보지만 공식 이름 직접 근거가 없어 원문 부호 변이를 유지한 잠정안'},'provisional_names':['본 빌리지','잠의 숲','루나 하프/루나·하프','번트라인','대걸레(무기)','라스트 엘릭서','W 아이템','5번가 게이트의 열쇠'],'user_selected_name':{'japanese':'バハムートれいしき','korean':'바하무트 영식','basis':'사용자 명시 선택. 현대판 동일 전체명 원시일치라는 주장은 없음.'},'web_primary_sources':[{'url':'https://www.jp.square-enix.com/music/lineup/item/SQEX-11230-4.html','finding':'Rebirth OST Plus Disc4/22의 일본어 곡명 眠りの森를 확인. 한국어 지명이나 PS1 사건의 존재론을 입증하지 않음.'}],'semantic_decisions':[{'field':'SLFRST_1.DAT','string_id':157,'modern_id':'$C3510_MAIN_1300_1000_00_art','difference':'원작 comma / 현대 원시 표시 공백 \\u3000. 일본어 실제 어휘는 같음. 정식 세피로스는 나한테 맡겨의 어휘를 그대로 쓰고 원작 쉼표 유지. 원시완전일치로 세지 않음.'},{'field':'SLFRST_1.DAT','string_id':158,'modern_ids':['$C3510_MAIN_1300_0600_00_art','$C3510_MAIN_1300_0800_00_art'],'difference':'원작 そして/自分のこと; 현대 でも/自分のことだけ, 또는 本当の自分を見つけて 추가. 원작에 오직/진짜자신찾기 추가금지.'},{'field':'SLFRST_1.DAT','string_id':162,'modern_ids':['$C3510_MAIN_1300_1100_00_art','$C3510_MAIN_1300_1200_00_art','$C3510_MAIN_1300_1300_00_art'],'difference':'원작メテオ/시간문제/세트라생존자인나만. 현대黒マテリア/쓰려할것/세트라뿐. 단어와문장구조차이유지.'},{'field':'SLFRST_1.DAT','string_id':164,'difference':'원작あるの→ううん/あるはず/느낌으로확신을자기정정. 번역에서전지적확실성추가금지.'},{'field':'SLFRST_1.DAT','string_id':167,'difference':'私たち포함범위불명. 상대를우리로묶는유도라는읽기는해석이며화자실체/내면존재론확정아님.'}], 'publications_and_progress_modified':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True})
print('71 drafted',dict(stats),'ASK14/10','variants13/hexonly0','width',len(warn),'over',sum(x[2]>x[3]for x in warn),'official',len(refs),'rawexactcoords',len(exact))
