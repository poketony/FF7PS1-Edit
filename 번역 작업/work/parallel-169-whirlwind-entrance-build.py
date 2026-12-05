from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,re,csv,sys,copy
w=Path('work'); prefix='parallel-169-whirlwind-entrance-'
L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/(prefix+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(prefix+f'disc{d}.json')for d in(1,2,3)]
Q={}
def add(m,i,t,reason):
 key=(f'TRNAD_{m}.DAT',i);assert key not in Q;Q[key]=(t,reason)
add('1',0,'회오리 미궁','원작 지형 표제의 현행 자연스러운 표기를 유지. 두 공식 대조표에 竜巻の迷宮의 직접 한국어 표기는 없어 잠정 지명이다.')
add('1',2,'{BARRET}\n「{CLOUD} 일행은\n 괜찮은 거냐?」','남아 기다리는 바레트의 걱정을 평소의 거친 반말 안에서 살림. 어린 레드의 괜찮을까와 구별하며 없는 확신을 더하지 않음.')
add('1',3,'{BARRET}\n「근데, 뭐랄까.\n 이 조그만 흑 마테리아가\n 별을 멸망시킨다니 말이야……」','ちっぽけな 실물과 별의 파멸이라는 엄청난 결과의 낙차를 말이야로 되씹는 바레트. 원문 쉼표·마침표와 흑 마테리아 정식 띄어쓰기를 보존.')
add('1',4,'{BARRET}\n「뭐, 뭐야?」','말더듬과 갑작스러운 의문을 자연스럽게 유지. 기존117 SININB1/129의 완전히 같은 원문·같은 바레트 말과도 일치.')
add('1',5,'{BARRET}\n「너희들, 방금 뭐였냐!」','おめえら라는 동료를 향한 직접 호명과 쉼표를 복원. 갑자기 변한 주변을 따지는 바레트의 거친 말투.')
add('1',6,'{BARRET}\n「어, 어어!?」','놀라 어긋나는 감탄·말더듬과 !? 순서를 유지.')
add('1',7,'{BARRET}\n「다, 다들!!」','동료들이 사라지는 것을 보며 다급히 부르는 말더듬과 느낌표 둘을 유지.')
add('1',8,'{BARRET}\n「여긴, 어디야!\n 다 어디로 간 거야!」','자기 위치와 동료의 행방을 연달아 묻는 당황의 병렬. 원문 どこ…よっ! 두 번의 의도적 반향이므로 어디/어디로와 두 감탄 질문을 유지.')
add('1',9,'{BARRET}\n「{TIFA}!!」','티파 모습의 존재를 알아본 바레트의 호명과 이름 삽입·느낌표 둘을 유지. 실제 티파의 의지라고 해설하지 않음.')
add('1',10,'{BARRET}\n「뭔가 이상해!\n 깜깜해지더니\n 다들 사라졌어!」','주변의 이상과 어둠·동료 부재를 설명하는 자연스러운 현행. 여기의 사라짐을 실제 사망으로 강화하지 않음.')
add('1',11,'{BARRET}\n「어, 그래!」{NEW}\n「뭔지는 모르겠지만\n 아무튼 가면 되는 거지!」','뜻은 몰라도 도움을 청하는 동료의 모습에 반응하는 바레트. 뭔진으로 불필요하게 조사 축약하지 않고 페이지와 앞의 더듬음 유지.')
add('1',12,'「있잖아, 다들 기다리고 있어!\n {CLOUD}가 큰일이야!」','첫 ね와 동료들이 기다린다는 설득을 복원. 티파처럼 말하는 존재가 동료를 돕고 싶다는 마음을 자극하는 대사이며 실제 티파의 요청으로 확정하지 않음.')
add('1',13,'「부탁이야, 와 줘!\n 우리를 도와줘!」','도움을 청하는 두 요청을 유지하고 의도 없는 축약 우릴을 우리를로 풀어 감정의 호흡을 남김. 같은 명령 반복은 원문 부탁의 중첩이다.')
add('1',14,'「저쪽이야!」','방향을 가리키는 자연스러운 현행 유지. drctr 공유 표시이며 화면 화자명은 원문처럼 넣지 않음.')
add('1',15,'「후후후후……\n 흑 마테리아……」','도움 요청 뒤 본심을 드러내는 웃음. ウフフフフ 네 후의 박자와 물건 이름을 유지하되 실제 티파의 악의로 해석하지 않음.')
add('1',16,'「……잊지 마라」','세피로스 엔트리의 낮은 경고. 리메이크 私を忘れるな와는 私を 및 종결 よ가 실제로 달라 나를을 새로 보태지 않음. 익숙한 잊지 마라 어조는 참고.')
add('1',17,'「다행이야!!\n {BARRET}, 여기 있었구나!」','티파의 모습을 한 존재가 바레트의 이름을 부르며 안도하는 말. 첫 느낌표 둘을 원문대로 복원.')
add('1',18,'「다행이야!!\n {RED XIII}, 여기 있었구나!」','17과 운반자 이름만 다른 동일한 설득 문구이므로 한국어도 이름만 바꿔 일치. 레드를 대상으로 한 분기이며 동시 대화로 세지 않음.')
add('1',19,'{RED XIII}\n「저기, {CLOUD} 일행은\n 괜찮을까……」','친구들을 걱정하는 레드의 어린 본래 말투. 바레트2와 같은 사건의 서로 다른 운반자 분기지만 원문 어미·말버릇이 다름을 살림.')
add('1',20,'{RED XIII}\n「그런데 말이야……\n 이 조그만 흑 마테리아가\n 별을 멸망시킨다니……」','바레트3과 같은 두려움이나 でもさあ의 조심스럽게 말을 잇는 레드 말투. 앞뒤 말줄임표와 거대한 결과에 대한 망설임을 유지.')
add('1',21,'{RED XIII}\n「뭐, 뭐야!?」','갑작스러운 변화에 놀라는 자연스러운 현행과 !?를 유지.')
add('1',22,'{RED XIII}\n「다들, 괜찮아!?」','자신의 혼란보다 먼저 동료의 안위를 묻는 레드의 어린 다정함. 단순한 놀람으로 바꾸지 않음.')
add('1',23,'{RED XIII}\n「어떻게 된 거야?」','앞선 동료 안부와 이어지는 혼란의 질문. 자연스러운 현행 유지.')
add('1',25,'{RED XIII}\n「여긴 어디야!?\n 나만 혼자 두지 마!」','오이라를1인으로두지말라는 수량 안내가 아니라 홀로 남겨질 두려움. 1人은 혼자로 어휘화하는 한국어 예외를 본체와 협의해 채택. 숫자 값을 바꾼 것이 아니며 나1명처럼 불필요하게 기계적인 표현을 만들지 않음.')
add('1',26,'{RED XIII}\n「{TIFA}!!」','도움을 기대하며 티파의 모습을 부르는 레드의 호명. 이름 삽입 유지.')
add('1',27,'{RED XIII}\n「뭔가 이상해……\n 깜깜해져 버리고\n 다들 사라져 버리고……」','なっちゃって/なっちゃうし의 당황한 나열과 뒤가 닫히지 않는 호흡을 살림. 버리고 두 번은 원문의 연결 반복과 어린 불안을 의도적으로 유지.')
add('1',28,'{RED XIII}\n「으, 응!」{NEW}\n「잘 모르겠지만\n 아무튼 그쪽으로 가면 되는 거지!」','무슨 일인지 모르면서도 도우러 가려는 레드. 바레트11과 비슷한 구조지만 そっち라는 방향과 서로 다른 첫 응답을 보존.')
add('1',29,'『흑 마테리아』를 손에 넣었다!','手にいれた!는 사용자 지정 손에 넣었다!로 유지. 흑 마테리아의 정식 명칭과 원문 겹낫표 보존.')
add('1',30,'{CLOUD}\n「제노바 세포……」','제노바 세포를 되뇌며 추론을 시작하는 클라우드. 원문에 없는 지식을 덧붙이지 않고 자연스러운 현행 유지.')
add('1',31,'{CLOUD}\n「……그렇군.\n 그런 거였어」','납득하는 독백의 현재 어조와 군/어 종결 변화를 유지. 아직 뒤의 정체 붕괴를 이미 깨달았다는 해설은 넣지 않음.')
add('1',32,'{CLOUD}\n「제노바는 리유니온한다, 이건가」','ジェノバは…する、か는 앞서 들은 말을 되씹는 추론이며 원문에 물음표는 없음. 단순한 새 질문으로 바꾸지 않고 쉼표·정식 리유니온 어휘를 유지.')
add('1',33,'{CLOUD}\n「설명은 나중이야.\n 지금은 세피로스를 쓰러뜨리는 것만\n 생각해」','설명을 미루며 추격의 목표를 다시 지시하는 클라우드. 倒すことだけ의 오직 그것만을 남기고 원문에 없는 친절한 설명 약속은 넣지 않음.')
add('1',34,'{CLOUD}\n「세피로스는, 있어\n 진짜 세피로스는\n 이 안쪽에 있다고」','본체의 존재를 감지한다고 말하는 클라우드. 첫 쉼표와 마침표 없음·존재 확인의 두 번 반복을 유지. 인물의 감지를 해당 시점의 말로 두고 제노바와 의지 관계를 상세 설명으로 치환하지 않음.')
add('1',35,'{CLOUD}\n「더없이 사악하고\n 더없이 잔인해……」{NEW}\n「하지만, 헤아릴 수 없이 강한 의지를\n 이 별의 상처 깊은 곳에서 뿜어내고 있어」','どうしようもなく 두 번을 더없이 두 번으로 복원해 악의와 잔인함의 병렬을 살림. 원문은 강한 의지를 보내는 주체의 말이며 단지 내가 느낀다고 수동화하지 않음. 星の傷를 별의 상처로 유지.')
add('1',36,'{CLOUD}\n「……흑 마테리아는\n 우리 손에 돌아왔어」','일시적으로 되찾은 흑 마테리아를 확인하는 자연스러운 현행. 이후 영구적으로 안전해졌다는 확신은 덧붙이지 않음.')
add('1',37,'{CLOUD}\n「이제 세피로스를\n 쓰러뜨리면 모든 걸\n 끝낼 수 있어……」','추격을 마치면 모두 끝낼 수 있다는 그 시점의 믿음. 자연스러운 현행과 마지막 침묵을 유지.')
add('1',40,'{CLOUD}\n「아무에게도 넘기지 마.\n 부탁할게」','동료에게 맡기는 부탁. 渡す는 여기서 흑 마테리아를 넘겨주는 행위이므로 주다보다 넘기다를 선택하고 명령/부탁의 두 호흡을 남김.')
add('1',42,'{CLOUD}\n「자신이 없어……」','자기가 흑 마테리아를 지키리라는 확신이 없다는 취약함을 그대로 남김. 전투 능력 부족으로 좁히지 않음.')
add('1',43,'{CLOUD}\n「우린 먼저 갈게!\n 다들 대기하고 있어 줘」','원문 대기의 뜻과 기다려 달라는 부탁을 함께 유지. 고압적인 작전 명령으로 과장하지 않음.')
add('1',44,'{BARRET}\n「세피로스라……\n 종잡을 수가 없는 놈이야」','분신을 쫓았다는 사실을 아직 소화하지 못하는 바레트의 구어. 영문을 모를 놈이라는 번역투를 종잡을 수가 없는 놈으로 다듬음.')
add('1',45,'「흑 마테리아를\n   {BARRET}에게 맡긴다\n   {BARRET}에게 맡기지 않는다','원문 첫 여는 낫표와 닫는 낫표 부재를 보존. 선택지의 세 칸 들여쓰기와 맡김/맡기지 않음 순서를 복원. 실제 위임은 첫 선택의 스크립트 분기.')
add('1',46,'{BARRET}\n「어이쿠! 책임이 막중하군」','맡겨진 책임에 반응하는 바레트의 자연스러운 현행. 물건을 가볍게 받는 농담으로 만들지 않음.')
add('1',47,'{TIFA}\n「세피로스가 아니라고!?\n 지금까지 우리가 쫓아온 건\n 세피로스가 아니었어?」','현재까지 뒤쫓은 상대의 정체를 되묻는 실제 티파. 같은 이름을 되풀이하는 원문의 당혹을 유지. 환영 티파의 요청과 분리.')
add('1',48,'{TIFA}\n「하지만 세피로스는……」','확신하지 못하고 끊기는 실제 티파의 말. 원문에 없는 정답을 완성하지 않음.')
add('1',49,'{TIFA}\n「흑 마테리아는, 여기서 더\n 가져가지 않는 게 좋겠어.\n 누군가에게 맡기면 어때?」','앞으로 더 가져가지 말자는 조심스러운 제안. 원문 첫 쉼표와 두 종결을 보존하며 실제 티파가 안전을 위해 권한 말과 이후의 기만을 구별.')
add('1',50,'{TIFA}\n「세피로스를 쫓아가자!!」','추격을 재촉하는 실제 티파. 뜻은 현행 유지하되 원문 느낌표 둘을 복원.')
add('1',51,'{RED XIII}\n「어떻게 된 거야, {CLOUD}?\n 세피로스가 아니었어!」','처음 목격한 정체의 혼란을 친구에게 묻는 레드. 자연스러운 현행과 호명 뒤 질문을 유지.')
add('1',52,'{RED XIII}\n「조심해 {CLOUD}!」','친구를 걱정하는 직설적인 당부. 원문에 없는 쉼표를 제거하되 화자 말투를 딱딱하게 만들지 않음.')
add('1',53,'「흑 마테리아를\n   {RED XIII}에게 맡긴다\n   {RED XIII}에게 맡기지 않는다','바레트45와 맡는 사람의 이름만 다른 메뉴이므로 나머지는 일치. 원문 여는 낫표/닫힘 부재·세 칸 공백과 선택 순서 유지.')
add('1',54,'{RED XIII}\n「내, 내가 흑 마테리아를?\n ……응, 알았어」','책임을 맡아 처음 놀란 뒤 수락하는 레드. 바레트의 책임중대와 서로 다른 반응·어린 말투를 유지.')
add('1',55,'{CID}\n「어휴…정말」','やれやれ…だな의 한숨을 시드의 짧은 구어로 살림. 원문 한 말줄임표를 둘로 늘리지 않고 없는 사건평을 보태지 않음.')
add('1',56,'{CID}\n「잠깐 쉬게 해 줘」','しばらく의 잠깐을 유지하는 시드의 부탁. 과하게 공손한 표현으로 바꾸지 않음.')
add('1',57,'{CID}\n「흐, 흑 마테리아 같은 건\n 이 몸한테는, 안 어울려」','くっ、黒의 걸리는 말머리와 이 몸이라는 허세를 함께 유지. 원문 쉼표 둘과 オレ様에는이라는 대조 조사를 복원.')
add('1',58,'{YUFFIE}\n「뭐, 뭐야!?\n 세피로스가 아니었다고?\n 내가, 이런 괴물을\n 따라온 거야」','유피가 자신이 따라온 것이 괴물이었다는 사실에 기겁하는 반문. 마지막 원문에는 물음표가 없으므로 새 물음표는 넣지 않고 앞의 실제 질문만 유지.')
add('1',59,'{YUFFIE}\n「안 서둘러도 돼?\n 진짜 세피로스는\n 아직 근처에 있는 거지?」','확인하며 추격을 재촉하는 유피의 구어. 두 질문은 서로 다른 내용의 연결이므로 유지.')
add('1',60,'{YUFFIE}\n「난 검은 마테리아 따위는\n 갖고 싶지 않아!」','원문은 명칭 黒マテリア가 아니라 형용사 黒いマテリア. 좋아하는 마테리아라도 이런 검은 것은 싫다는 유피의 거부를 살리고 정식명으로 기계 치환하지 않음.')
add('1',61,'{CAIT SITH}\n「정말이에요!?\n 세피로스가 아니잖아요!」','믿기 힘들다고 묻고 자기 눈앞의 사실을 말하는 캐트시. 이미 아니었다는 간접 전언으로 바꾸지 않으며 평소의 친근한 존대체 유지.')
add('1',62,'{CAIT SITH}\n「아〜주 안 좋은 예감이 드네요!」','いや〜な의 늘인 불길함을 아주의 늘임으로 옮기고 캐트시의 가벼운 존대 말투를 살림. 원문에 없는 쉼표는 넣지 않음.')
add('1',63,'{CAIT SITH}\n「흑 마테리아는\n 사양할게요」','カンベンしとくなはれ의 위임을 피하려는 부탁을 친근한 존대 거절로 옮김. 사양하겠습니다라는 과도한 격식을 낮춤.')
add('1',65,'{VINCENT}\n「세피로스가\n 언제 나타날지 모른다.\n 방심하지 마라」','출현 시점을 모른다는 경계와 당부. 빈센트의 절제된 반말을 유지하고 첫 주술관계를 자연스럽게 연결.')
add('1',66,'{VINCENT}\n「흑 마테리아……\n 네가 가지고 있는 게 어떻겠나?」','직접 맡기기보다 네가 들고 있는 편을 묻는 빈센트의 낮고 절제된 제안. 반말이나 어린 친구 말투 어때로 평탄화하지 않음.')
add('1',67,'{VINCENT}\n「우리가 쫓아온 것은\n 세피로스가 아니었단 말인가…?」','말의 내용을 조용히 반문하는 빈센트의 문어에 가까운 구어. 원문 한 말줄임표와 물음표를 유지.')
add('2',0,'회오리 미궁','TRNAD_1/0과 완전히 같은 원작 지형 표제는 동일 번역. 직접 정식 한국어 지명은 미확인.')
add('2',1,'{CLOUD}\n「저건!!」','시선을 빼앗기는 짧은 감탄. 현재의 추가 말줄임표를 빼고 원문 느낌표 둘을 복원.')
add('2',2,'{CLOUD}\n「루퍼스도\n 여기에 오는 건가?」','신라 비공정을 보고 루퍼스의 접근을 묻는 말. 정식 루퍼스 표기를 사용한 자연스러운 현행 유지.')
add('2',3,'【세이브 포인트】\n메뉴를 열고{PURPLE}「세이브」{WHITE}를 선택하면\n게임의 상태를 저장할 수 있습니다.','동일한 원작 세이브 안내의 확정 문구를 그대로 사용. 원문 줄 수·색 코드·코드 직전 공백 없음·마지막 마침표 보존.')
add('2',4,'『바하무트ㆍ개』의 마테리아를 손에 넣었다!','バハムート改는 리버스 원시4행에서 바하무트ㆍ개. 공식 이름의 ㆍ는 원작 일본명에 없는 이름 내부 부호 예외로 기록해 그대로 채택. 사용자 지정 바하무트 영식과는 다른 소환수이며 の와 획득 고정 문구 보존.')
add('2',5,'「마테리아를 더 지닐 수 없습니다.\n 마테리아를 하나 버려 주세요」','원작의 용량 초과 두 문장과 원래 낫표를 유지한 확정 계열 안내. D2/3 현행은 뒤 문장만 남아 있어 원본3장 전체 원문과 별도로 차이를 기록.')
add('3',0,'회오리 미궁','같은 원작 지형 표제의 동일 번역. 직접 정식 한국어 지명은 미확인.')
add('3',2,'『카이저 너클』을 손에 넣었다!','자연스러운 현행 명칭과 사용자 획득 문구를 유지. 두 공식 대조표 직접명 없음. CC 공략의 동명은 후보만 확인했으며 실제 공식 한국어 화면을 직접 확인하지 못해 잠정 표기로 남김.')
add('4',0,'회오리 미궁','같은 원작 지형 표제의 동일 번역. 직접 정식 한국어 지명은 미확인.')
add('4',1,'{CLOUD}\n「세피로ーーー스!!」','분노와 추격의 호명. ロ뒤 원문 장음표 세 개를 같은 위치 관계의 로뒤 세 개로 보존하며 다른 종류의 대시 두 개로 치환하지 않음.')
add('4',2,'「여기까지다!」','뒤18의 그래 여기까지다라는 응수를 받아주는 문구를 유지. discver 공용 연출 엔트리라 원문에 없는 클라우드 헤더는 삽입하지 않음.')
add('4',4,'{CLOUD}\n「……우리?」','복수 我ら에 걸려 되묻는 클라우드. 나와 동료를 뜻한다고 번역 해설을 대사에 넣지 않음.')
add('4',5,'{CLOUD}\n「주인은……」','대답 속 주인이 누구인지 잇는 미완 질문. 원문 부호를 새 물음표로 바꾸지 않음.')
add('4',6,'{CLOUD}\n「사라졌어!?」','눈앞의 존재가 사라진 순간의 반문과 !? 순서를 유지.')
add('4',7,'{BARRET}\n「흑 마테리아는, 내게 맡겨 둬!\n 무슨 일이 있어도, 여기서 꼼짝 않고 있을 테니까」','바레트가 동료를 안심시키며 책임을 약속하는 거친 다정함. じっと의 꼼짝 않고를 복원하고 원문 쉼표 둘을 유지. 이 말을 후반의 자발적 배신으로 해석하지 않음.')
add('4',8,'{BARRET}\n「도망친 건가?」','상대가 사라진 것에 대한 바레트의 자연스러운 물음. 주어를 새로 붙이지 않음.')
add('4',9,'{TIFA}\n「근처에 있을지도 몰라……」','사라졌어에 조심스럽게 답하는 실제 티파의 추측. 확신으로 강화하지 않음.')
add('4',10,'{RED XIII}\n「내가 무슨 일이 있어도 흑 마테리아를\n 지켜 낼게!」{NEW}\n「여기서, 꼼짝 않고 있을 테니까\n 어서 세피로스를 쫓아가.\n 안심해, {CLOUD}!!」','맡은 책임을 다하겠다고 힘주는 레드의 어린 다정함. じっと와 직접 주어를 살리고 마지막 원문 느낌표 둘을 복원. 바레트7과 별개 운반자 분기이며 동시에 반복하는 대사가 아님.')
add('4',11,'{RED XIII}\n「살기인가? 뭔가 느껴져……」','감지한 위협에 이름을 붙여 보는 레드의 자연스러운 말. 기계적 스캔 보고나 확정된 대상 지목으로 바꾸지 않음.')
add('4',12,'{CID}\n「이봐 이봐!\n 대체 어떻게 된 거냐?」','オイオイ!라는 반복 감탄과 거친 반문을 복원해 시드의 목소리를 살림. 작은ぁ는 별도 장음 코드가 아닌 말투의 늘임이며 과장된 외침을 새 부호로 넣지 않음.')
add('4',13,'{YUFFIE}\n「모처럼 한판 붙어 보려 했는데!」','모처럼 싸울 의욕이 났다는 유피의 불만을 살린 자연스러운 현행 유지.')
add('4',14,'{CAIT SITH}\n「사, 사라져 버리다니…\n 말도 안 돼요!」','더듬음과 믿기 힘든 사라짐을 잇는 なんて를 복원. 캐트시의 기본 존대체와 원문 한 말줄임표를 유지.')
add('4',15,'{VINCENT}\n「세피로스가\n 언제 나타날지 모른다.\n 방심하지 마라」','TRNAD_1/65와 첫 두 줄 일본어가 완전히 같아 같은 한국어를 사용. 마지막 ぬくんじゃないぞ/ぬくなよ는 실제 문구 차이를 기록하되 같은 경계의 뜻을 억지로 다르게 표현하지 않음.')
add('4',18,'「그래, 여기까지다.\n 이 몸의 역할은 말이지」','2의 여기까지다를 받아 이 몸의 역할만 끝났다고 비트는 응수. 身体는 눈앞의 몸이고 세피로스의 존재 자체가 끝났다는 뜻으로 바꾸지 않음. 무명 헤더 유지.')
add('4',19,' 우리의 역할은 흑 마테리아를\n 주인에게 가져가는 것','화면의 무명 복수 목소리와 첫 한 칸 공백을 유지. ad 공유 엔트리만으로 특정 검은 망토 개인/독립된 제노바 인격으로 확정하지 않음. 우리라는 수수께끼에 클라우드4가 반응한다.')
add('4',20,' 제노바 세포를 지닌 자들……','클라우드의 우리라는 반문에 이어 복수를 풀이하는 무명 말. 원문 공백과 미완 말줄임을 보존하며 집단의 정체 설명을 보충하지 않음.')
add('4',21,' 물론……세피로스','주인은이라는 클라우드 질문에 대한 이름 응답. 원문은 세피로스 뒤 종결어가 없는 단편이므로 현재의 다를 붙이지 않음. 원문 한 칸 공백 유지.')
add('4',22,' 크크크……','クックックッ는 기존 세피로스/클라우드의 같은 웃음 어휘와 크크크로 연결. 무명 연출 텍스트의 공백을 보존하고 발화자를 새 헤더로 확정하지 않음.')
add('4',24,'「너희는, 이제 끝이다…」','이용을 마친 상대를 폐기하는 차가운 통고. 원문 쉼표와 한 말줄임표를 복원. black1 엔트리와 직후 black2/3의 동작을 근거로 하되 대사에 독립 제노바 인격 해석을 넣지 않음.')
add('4',26,'『포이즌 링』을 손에 넣었다!','두 공식 대조표에 같은 일본명 직접 표기는 없음. 자연스러운 현행 이름을 잠정 유지하고 사용자 지정 손에 넣었다!를 적용. 효과나 공식성은 이름만으로 추정하지 않음.')
add('4',27,'『MP 터보』의 마테리아를 손에 넣었다!','원래 영어 MP와 겹낫표 보존. のマテリア를 의 마테리아로 살리고 획득 고정 문구 유지. MPターボ 직접 정식 한국어명은 미확인이라 현행 계열 잠정 표기.')
add('4',28,'「마테리아를 더 지닐 수 없습니다.\n 마테리아를 하나 버려 주세요」','TRNAD_2/5와 완전히 같은 원작 용량 초과 안내이므로 코드·공백·낫표까지 같은 한국어를 사용.')
add('4',29,'【세이브 포인트】\n메뉴를 열고{PURPLE}「세이브」{WHITE}를 선택하면\n게임의 상태를 저장할 수 있습니다.','TRNAD_2/3과 완전히 같은 세이브 안내이므로 확정 문구를 그대로 공유. 색 코드와 원문 공백·개행 유지.')
assert len(Q)==95
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
M=[]
for ed in ['Remake','Rebirth']:
 with(pipeline/f'원본자료/리메이크-리버스/{ed}.csv').open(encoding='utf-8-sig',newline='')as f:
  M += [dict(r,edition=ed,csv_row=i+2)for i,r in enumerate(csv.DictReader(f))]
refids={'$WORLD_CDV_01_0100_26600_00_chd','$WORLD_CDV_01_0300_1100_00_chd','$WORLD_CDV_02_0600_4100_00_chd','$WORLD_CDV_02_0600_5100_00_chd','$C3010_MAIN_2600_0900_00_ntk','$ev_slu5b_1390_0080_sep_0','$C3340_MAIN_0500_0900_00_sep','$C3510_MAIN_0700_0200_00_sep','$ev_town8_0310_0090_sep_1','$en_Rufus_Standard','$name_ruf'}
refs=[r for r in M if r['id']in refids and r['kr_text'] and r['kr_text']!=r['id']]
selection={m:[r['string_id']for r in rs if r['original_references']]for m,rs in D[0].items()}
assert set(Q)=={(m,i)for m,ids in selection.items()for i in ids}
prior=set()
for p in w.glob('events-batch-*-proposals.json'):
 x=json.loads(p.read_text(encoding='utf-8-sig'))
 if isinstance(x,list):prior|={(r.get('field'),r.get('string_id'))for r in x if isinstance(r,dict)}
assert not set(Q)&prior
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+ㆍ]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
stat=Counter();variants=[];hexvariants=[];warnings=[];rows=[];rawexact=[]
for(m,i),(ko,reason)in Q.items():
 by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};base=by['1'];jp=base['japanese']
 for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(r[k],ensure_ascii=False,sort_keys=True)for r in by.values()})==1,(m,i,k)
 assert not any(r['unmapped_korean_glyphs']for r in by.values()),(m,i,'glyph')
 assert tokens(jp)==tokens(ko)and literal(jp)==literal(ko),(m,i,'codes/English')
 assert punct(jp)==punct(ko.replace('바하무트ㆍ개','바하무트개')),(m,i,'punct',punct(jp),punct(ko))
 assert jp.count('〜')==ko.count('〜'),(m,i,'waves')
 if(m,i)!=('TRNAD_1.DAT',25):assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'numbers')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 if len({r['korean']for r in by.values()})>1:variants.append([m,i])
 elif len({r['patched_hex']for r in by.values()})>1:hexvariants.append([m,i])
 checks=[]
 if(m,i)==('TRNAD_1.DAT',25):checks.append('원문1人은 수량/UI값이 아닌 외로움의 관용 표현이므로 혼자로 어휘화. 본체 채택 확인.')
 if(m,i)==('TRNAD_2.DAT',4):checks.append('공식 이름 내부 ㆍ 부호 추가 예외. 원문 バハムート改와 사용자 지정 バハムート零式를 구별.')
 if(m,i)in{('TRNAD_1.DAT',45),('TRNAD_1.DAT',53)}:checks.append('원문은 첫 「만 있고 닫는 」가 없음. 선택지3칸/맡긴다→맡기지 않는다 순서 보존.')
 if m=='TRNAD_1.DAT'and i in{12,13,14,15,17,18}:checks.append('티파 모습의 기만 장면. 실제 티파의 요청/의지로 확정하지 않음. 원문 무명 헤더 보존.')
 if m=='TRNAD_4.DAT'and i in{2,18,19,20,21,22,24}:checks.append('원문 무명 헤더와 연출 엔트리 보존. 개별 발화자/제노바와 세피로스의 의지 관계는 화면/연출 추가 검토.')
 wins=[z['width']for r in by.values()for z in r['patched_windows']]or[z[1][2]for r in by.values()for z in r['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(base['korean'])
 if px>win or(ko!=base['korean']and px>win-16):warnings.append([m,i,px,win,cur]);checks.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사·반복을 자르지 않고 실제 창 확인.')
 bodies=re.findall(r'「([^」]*)」',jp);hits=[r for r in M if r['jp_text']in[jp]+bodies]
 if hits:rawexact.append({'field':m,'string_id':i,'matches':hits})
 relevant=[]
 for r in refs:
  if('バハムート改'in jp and'バハムート改'in r['jp_text'])or('黒マテリア'in jp and r['id']=='$C3010_MAIN_2600_0900_00_ntk')or('リユニオン'in jp and'リユニオン'in r['jp_text'])or(i==16 and m=='TRNAD_1.DAT'and r['id']=='$ev_town8_0310_0090_sep_1')or('ルーファウス'in jp and r['jp_text']=='ルーファウス'):relevant.append(r)
 rows.append(dict(field=m,discs=[1,2,3],string_id=i,japanese=jp,japanese_hex=base['japanese_hex'],original_references=base['original_references'],current_basis_disc=1,current=base['korean'],current_by_disc={d:r['korean']for d,r in by.items()},current_hex_by_disc={d:r['patched_hex']for d,r in by.items()},current_windows_by_disc={d:r['patched_windows']for d,r in by.items()},current_references_by_disc={d:r['patched_references']for d,r in by.items()},text=ko,reason=reason,checks=checks,controls=tokens(jp),ask=base['ask'],official_reference_rows=relevant,status='draft',speaker_review_held=(m=='TRNAD_4.DAT'and i in{2,18,19,20,21,22,24}),final_wording_held=False,apply=False))
 stat['keep'if ko==base['korean']else'edit']+=1;stat['ask_calls']+=len(base['ask'])
 if '手にいれた'in jp or'手に入れた'in jp:stat['acquisition']+=1;assert'손에 넣었다!'in ko
assert not rawexact
cachehashes={p.name:sha256(p.read_bytes()).hexdigest()for p in w.glob(prefix+'*.json')if re.search(r'(?:disc[123]|disc[123]-169)\.json$',p.name)}
plan={m:{'stored_original_valid_ids':[r['string_id']for r in rs if r['original_slot_exists']],'source_read_ids':selection[m],'current_all3_read_ids':selection[m],'unread_stored_original_ids':[r['string_id']for r in rs if r['original_slot_exists']and r['string_id']not in selection[m]],'direct_reference_ids':selection[m],'source_valid_total':sum(r['original_slot_exists']for r in rs)}for m,rs in D[0].items()}
checks=dict(direct_rows=95,selection=selection,stats=dict(stat),source_all3_JP_hex_refs_equal=True,current_text_variants=variants,current_same_decoded_hex_variants=hexvariants,current_unmapped_glyphs=0,source_controls_newlines_spaces_punctuation_English_numbers_waves_preserved_except_explicit_linguistic_exceptions=True,exceptions=[dict(field='TRNAD_1.DAT',string_id=25,source='1人',proposal='혼자',reason='수량 안내가 아닌 홀로 남는 두려움의 자연스러운 한국어 관용 표현. 본체 협의 채택.'),dict(field='TRNAD_2.DAT',string_id=4,source='バハムート改',proposal='바하무트ㆍ개',reason='같은 일본명의 리버스 공식 고유명사 내부 부호를 그대로 채택.')],ask_calls=[dict(field=r['field'],string_id=r['string_id'],**q)for r in rows for q in r['ask']],ask_row_count=sum(bool(r['ask'])for r in rows),acquisitions=stat['acquisition'],width_warnings=warnings,width_over_count=sum(z[2]>z[3]for z in warnings),official_reference_rows=len(refs),raw_exact_candidates=rawexact,same_event_official_full_utterance_transplants=0,normalization_as_sole_exact_proof=False,source9_cache_hashes_unchanged=cachehashes,source_full95_read=True,current_all3_full95_read=True,selected_maps_stored_rows=sum(len(rs)for rs in D[0].values()),unread_in_selected_maps={m:r['unread_stored_original_ids']for m,r in plan.items()},published_overlap=0,root_history_inherited=True,no_child_agents=True,proposed_encoding_checked=False,runtime_checked=False,apply=False,no_build_or_execution=True)
assert len(cachehashes)==9
save('suggestions.json',rows);save('checks.json',checks);save('official-references.json',refs)
evidence=dict(scope='TRNAD_1/2/3/4 only; TRNAD_51/52/53 excluded',selection=selection,reading_plan=plan,source_read=95,current_all3_read=95,stored_original=sum(r['source_valid_total']for r in plan.values()),unread_original=sum(len(r['unread_stored_original_ids'])for r in plan.values()),original_all3_equal=True,current_text_variants=variants,current_same_decoded_hex_variants=hexvariants,cache_hashes=cachehashes,official_rows=refs,official_csv_hashes={ed:sha256((pipeline/f'원본자료/리메이크-리버스/{ed}.csv').read_bytes()).hexdigest()for ed in['Remake','Rebirth']},raw_exact_candidates=rawexact,official_full_line_adoption=0,web_sources=[dict(url='https://jp.finalfantasy.com/titles/finalfantasy7/',authority='Square Enix FINAL FANTASY PORTAL original VII synopsis/character profiles',used_for='원작 세피로스가 제노바를 분신으로 조종한다는 개요와 클라우드의 정체/티파의 불안/레드의 본래 어린 말투. 해당95줄의 화자 개별확정/일본판97년 코드 바이트 근거는 아님.',edition_limit='현재 공식 소개문이며 원작 당시의 안내문 동일성 주장 안 함.')],provisional_terms=['회오리 미궁','카이저 너클','포이즌 링','MP 터보'],rejected_authority_claims=['CC 공략의 카이저 너클 표기는 실제 정식 발매 한국어 화면/대조표 직접 확인 없이 공식 표기로 단정하지 않음.','검색에 나온 FF Resonance 등 미확인 명칭 사이트는 어떤 근거에도 사용하지 않음.'],speaker_sources={'TRNAD_1 illusion':'tifa/5,6 MES17,18 → tifa/7 MES12,13 → drctr MES14 → tifa/11 MES15 → cefiros/4..31 MES16; 별도 운반자 flags 10:85 bit0/1와 bit2.','TRNAD_1 custody':'ballet/1 ASK45 @0bf4, red/1 ASK53 @101f; 각 첫 선택에서 bit10:85 운반자/2 설정과 mmb+-; cloud MES40 @0c2d/@1058.','TRNAD_4 anonymous':'2 @0f9b와18 @0fa8는 discver/2에서 위/아래 창으로 연속 표시. 19/20/21/22는 ad/9..31 연출, Cloud4 @10f0와5 @1109가 사이에 응답.24는 black1/3 @13d3 뒤 black2/3 호출.','TRNAD_4 party':'drctr @0c60..0cd8 PRTYQ1/4/8/5/6/7에 대응해8/11/12/13/14/15를 각각 표시. entry공유만으로 화자를 바꾸지 않고 원문헤더 우선.','battle':'TRNAD_4 @102a batle 00 e7 02 = formation743, 본 작업은 전투 대사 추출/검토 범위 아님.'},full_history_clone=True,apply=False,no_build_or_execution=True)
save('evidence.json',evidence)
print('DRAFT95',dict(stat),'currentVariants',len(variants),'hexOnly',len(hexvariants),'width',len(warnings),'over',checks['width_over_count'],'refs',len(refs),'unread',evidence['unread_original'])
