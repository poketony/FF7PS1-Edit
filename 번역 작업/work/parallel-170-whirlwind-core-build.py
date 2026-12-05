from pathlib import Path
import json,csv,re,copy,sys,ast
from hashlib import sha256
from collections import Counter
w=Path('work');prefix='parallel-170-whirlwind-core-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
D=[L(prefix+f'disc{d}.json')for d in(1,2,3)]
manual={
'TRNAD_51.DAT':{
0:('대공동','원작의 지명. 두 대조표에서 大空洞의 직접 한국어 명칭을 확보하지 못해 현행을 잠정 유지.'),
2:('스칼렛\n「굉장〜해!」','발견에 들뜬 스칼렛의 감탄. すっご〜い의 표현상 늘임을 남기고 같은 인물의 정식 이름을 적용.'),
3:('스칼렛\n「이게, 전〜부 마테리아잖아!」','これ 뒤 쉼과 ぜ〜んぶ의 늘임을 살린 탐욕스러운 발견의 말. 일부 마테리아만 있다는 식으로 줄이지 않음.'),
4:('루퍼스\n「밖에는 풍부한 마황.\n 그리고 중심부는 마테리아의 보고.\n 이거야말로 약속의 땅이군」','부와 자원의 관점에서 약속의 땅을 판단하는 루퍼스. 마황과 마테리아의 분포·보고라는 비유를 보존하며 신라의 판단을 작품의 객관적 결론으로 바꾸지 않음.'),
5:('호조\n「약속의 땅 같은 건 존재하지 않아.\n 전설……전해 오는 이야기\n ……허무맹랑하군」','호조는 전승을 업신여긴다. 言い伝え를 말로 전해 오는 이야기로 풀고 원문에 없는 줄 끝 말줄임표를 더하지 않음.'),
6:('루퍼스\n「상상했던 그대로가 여기에 있어.\n 그거면 되지 않나?」{NEW}\n「그 융통성 없는 사고가\n 이류 과학자의 한계로군」','원문 とおり의 예상과 실제의 일치, カタさ의 사고 경직을 유지. 새로운 조사 결과보다 실용적 충족을 앞세우는 루퍼스의 비꼼으로 어미를 나눔.'),
7:('루퍼스\n「무슨 일이지!?」','스칼렛의 이상 반응에 묻는 루퍼스. 원래 !? 순서를 보존.'),
8:('스칼렛\n「벽 안쪽이야!\n 뭔가 들어 있어! 움직이잖아!」','원작의 발견·수용 상태·움직임을 각각 살림. 마지막 두 있어는 같은 것을 보고 외치는 의도적 병렬이므로 임의로 지우지 않음.'),
9:('호조\n「웨폰……」','같은 웨폰 명칭은 리버스의 정식 어휘로 확인. 현대판의 다른 웨폰 외형·역할을 원작의 이 개체에 덧붙이지 않음.'),
10:('호조\n「……정말로 있었나.\n 믿지는 않았는데」','가스트의 기록을 읽었으나 존재는 믿지 않았다는 호조의 반응. 원문이 말하지 않은 새로운 연구 사실은 추가하지 않음.'),
11:('루퍼스\n「그게 대체 뭐지?」','웨폰이라는 말을 설명하라는 루퍼스의 질문. 신원이나 소리의 재확인으로 좁히지 않음.'),
12:('호조\n「……웨폰.\n 별이 만들어 내는 몬스터」{NEW}\n「별이 위기에 처하면 나타나\n 모든 것을 무로 돌린다……」{NEW}\n「가스트 박사의 보고서에는\n 그렇게 적혀 있었지」','원문은 가스트 보고서를 호조가 전하는 말이다. 生み出す의 현재·일반적 설명과 모든 것을 무로 함을 유지하고 등장인물의 해석을 전지적 해설로 바꾸지 않음.'),
14:('루퍼스\n「그런 보고서는 본 적이 없어.\n ……어디 있지?」','보고서를 보지 못한 루퍼스의 의문. 아는 척하는 반응으로 바꾸지 않음.'),
15:('호조\n「여기다, 여기」','ここ의 두 번 지시를 그대로 되받음. 원작 대사만으로 특정 신체 부위를 번역문에 추가하지 않음.'),
16:('루퍼스\n「자네는 숨기는 게 많군」','君로 부르는 호조와 부하·적을 대하는 말투를 구별. 자네는이라는 화제를 복원.'),
17:('스칼렛\n「사장님……\n 왠지 불길〜한 예감이 들어요」','사장에게만 쓰는 존대와 イヤ〜의 늘인 불길함을 남김. 실제 미래를 아는 예언이 아님.'),
18:('루퍼스\n「흠……일단 비공정으로 돌아갈까.\n 본격적인 조사를 하려면 준비도 필요하니 말이야」','복귀를 정하는 지도자의 완곡한 독백. 원래 마침표와 귀환·본격 조사 준비의 이유를 보존.'),
19:('스칼렛\n「잠깐!!\n 어디서 온 거야!」','갑자기 나타난 클라우드에게 따지는 거친 반응. 빠져 있던 느낌표 둘을 복원.'),
20:('{CLOUD}\n「……글쎄」','さあ의 모호한 응답. 과도하게 설명하거나 명확한 장소를 덧붙이지 않고 현행 유지.'),
21:('{CLOUD}\n「여기는 너희가\n 감당할 수 있는 곳이 아니야」{NEW}\n「나머지는 나한테 맡기고\n 얼른 나가」','상대들을 물러나게 하는 냉정한 클라우드. 手に負えない의 감당 범위와 あとは의 남은 일을 맡기라는 뜻을 모두 남김.'),
22:('루퍼스\n「……네게 맡기라고?\n 훗……무슨 소린지 모르겠군」','맡기라는 제안을 되묻고 코웃음치는 루퍼스. 자연스러운 현행 어휘를 유지하고 원문 침묵 뒤 불필요한 내부 공백만 정리.'),
23:('{CLOUD}\n「여기는 리유니온의 최종 지점.\n 모든 것이 끝나고, 다시 시작되는 곳」','終点이 아닌 最終地点의 모이는 지점을 유지. 끝남과 다시 시작함 사이 원문 쉼을 복원하고 통제받는 클라우드의 말을 저자의 선언으로 확정하지 않음.'),
25:('{BARRET}\n「어이!\n 도와주러 왔다고!」','来てやったぞ의 호기와 동료를 구하러 온 바레트의 거친 친근함. 원문에서 없던 외부 전투 결과를 넣지 않음.'),
26:('{RED XIII}\n「왔어!\n 도와주러 왔어, {CLOUD}!」','来たよ가 두 번 이어지는 어린 레드의 다급한 도움. 의도된 왔어 반복과 부르는 이름을 유지.'),
28:('{CLOUD}\n「고마워……{BARRET}.\n 흑 마테리아는?」','운반자가 바레트인 분기.29와 같은 일본어 틀·핵심 어휘를 맞추고 이름 삽입만 다르게 보존.'),
29:('{CLOUD}\n「고마워……{RED XIII}.\n 흑 마테리아는?」','운반자가 레드인 분기.28과 같은 감사와 질문을 동일하게 옮김.'),
30:('{BARRET}\n「걱정 마.\n 잘 갖고 있다고」','물건을 잘 보관했다는 바레트의 호기로운 응답. 자연스러운 현행 유지.'),
31:('{RED XIII}\n「걱정 마.\n 잘 갖고 있어」','같은 질문에 안심시키는 레드의 친근한 응답. 바레트의 거친 말끝과 구별하며 자연스러운 현행 유지.'),
32:('{CLOUD}\n「이제부터는 내가 할게.\n 흑 마테리아를……나한테」','마테리아를 달라는 말은 원문에서 나한테로 중단된다. 현재안의 줘를 보충하지 않고 미완 호흡을 유지.'),
33:('{BARRET}\n「괜찮겠어?」','클라우드에게 정말 맡겨도 되는지 묻는 바레트. 자연스러운 현행 유지.'),
34:('{RED XIII}\n「괜찮아? {CLOUD}」','이름을 덧붙여 상태를 묻는 레드.33과 같은 기능이지만 실제 이름 유무와 부호는 원문대로 유지.'),
35:('{BARRET}\n「그럼, 여기.\n 부담감이 장난 아니더군」','じゃあ의 그럼과 건네는 반응을 살림. 큰 압박이라는 비유는 자연스러운 현행을 유지.'),
36:('{RED XIII}\n「그럼, 자.\n 이걸 갖고 있는 게 무서웠어」','바레트의 압박감과 달리 레드는 무서웠다고 직접 말한다. 어린 솔직함을 지우지 않고 현행 유지.'),
37:('{CLOUD}\n「고마워.\n 나머지는 내가…………{PAUSE}하겠습니다」','俺が에서 やります로 바뀌는 전환을 내가…하겠습니다로 살림. 처음부터 제가라고 공손하게 평탄화하지 않으며 실제 네 말줄임표·PAUSE 위치를 보존.'),
41:('{RED}『자, 흑 마테리아를……』{RED}','붉은 무명 발화. source cloud/15 호출만으로 화자를 확정하지 않고 두 RED·겹낫표·미완을 그대로 유지.'),
42:('{GRAY}「기다려 주세요! 조금만 더!」{GRAY}','회색의 정중한 호소.41 직후 같은 cloud/15가 호출하지만 호출용 엔트리만으로 화자명을 추가하지 않음. 자연스러운 현행 유지.'),
43:('{CLOUD}\n「다들, 지금까지 고마웠어.\n 그리고……미안합니다」','ありがとう는 평소 동료에게 하는 반말이고 ごめんなさい에서 존대가 드러난다. 전체를 여러분/감사했습니다로 바꾸지 않고 말투가 흔들리는 순간을 남김.'),
44:('{CLOUD}\n「……미안합니다」','43의 ごめんなさい를 다시 반복하는 사과. 의도된 반복이라 같은 한국어로 이어 붙임.'),
45:('{CLOUD}\n「……죄송합니다」','다음에는 실제 일본어가 すいません으로 바뀐다. 같은 고개 숙이는 존대 안에서 죄송합니다로 구별.'),
46:('{CLOUD}\n「특히 {TIFA}…… 씨.\n 정말 미안합니다」{NEW}\n「여러모로 잘해 주셨는데……\n 뭐라고 말씀드려야 할지……」','어릴 적 친구를 씨라고 부르기 시작하는 거리감을 살림. 선의와 돌봄을 받았음·말을 잇지 못함을 남겨 단순한 실수 사과로 줄이지 않음.'),
47:('{CLOUD}\n「저, {CLOUD}가\n 끝내 되지는 못했습니다」{NEW}\n「{TIFA} 씨……\n 언젠가 어딘가에서 진짜 {CLOUD} 군을\n 만날 수 있으면 좋겠네요」','なりきる의 온전히 그 인물이 되지 못했다는 자기 인식을 유지. 원래 자신을 별개의 진짜 클라우드 군과 분리하는 씨/군도 남겼으며 정말 가짜로 창조된 존재라는 객관 판정은 아님.'),
49:('호조\n「크크크……\n 훌륭해……」{NEW}\n「내 실험이 완벽하게\n 성공했다는 거로군」','다른 기발행 クックックッ와 같은 크크크로 정렬. 실험의 완전 성공을 자기 성과로 세는 호조의 황홀함을 유지.'),
50:('호조\n「너, 번호가 몇 번이지?\n 응? 문신은 어디 있나?」','사람보다 번호·문신으로 대상을 확인하는 호조. 첫 쉼을 복원하고 원래 질문 둘을 보존.'),
51:('{CLOUD}\n「호조 박사님……\n 저, 번호가, 없습니다」{NEW}\n「저, 실패작이어서 박사님이\n 번호를 주시지 않았습니다」','俺와 ナンバー 사이 끊기는 말·실패작이라는 자학을 유지. 俺의 원문은 남겨 두고 한국어의 공손한 화자 자칭으로 옮긴다. 실제 사람이 실험 뒤 실패작으로 분류된 것과 태어날 때부터 인형이라는 주장은 구별.'),
53:('호조\n「어떻게 된 거지……\n 실패작만이 여기까지\n 도달했다는 건가……」','예상 밖 결과를 두고 자기 실험 평가를 되묻는 호조. 자연스러운 현행 유지.'),
55:('호조\n「닥쳐라, 이 실패작아……」','失敗作め의 모멸을 호명에 실어 되살림. 인간의 이름이나 회복 가능성을 부여하는 말로 바꾸지 않음.'),
56:('{CLOUD}\n「박사님……번호를, 주세요.\n 저한테도 번호를 주세요……」','정체성과 소속의 표식이라 믿게 된 번호를 거듭 구한다. 번호를 주세요 반복은 원문의 의도이며 첫 부탁의 쉼도 살림.'),
61:('{TIFA}\n「내 목소리가, 안 들려!?」','응답하지 않는 클라우드에게 자기 목소리가 들리는지 묻는 티파. 원래 쉼과 !?를 복원.'),
62:('{TIFA}\n「안 돼, 안 된다고!\n {CLOUD}를 막아 줘!」','だめ의 두 번 외침은 절박한 제지라 유지. 자연스러운 현행을 보호.'),
63:('{TIFA}\n「{CLOUD}!!」','클라우드를 부르는 티파의 외침. 원래 두 느낌표와 삽입 이름 유지.'),
64:('호조\n「봤나!! 세피로스다!\n 역시, 여기에 있었군!」','원문 첫 느낌표 둘과 やはり 뒤 쉼을 복원. 세피로스의 위치를 확인하는 연구자의 흥분.'),
65:('호조\n「훌륭해!\n 제노바의 리유니온과\n 세피로스의 의지가 가진 힘!」{NEW}\n「라이프 스트림에 흩어지지 않고\n 이곳에 모인 거다!\n 크하하하!」','정식 라이프 스트림을 적용. 리유니온·세피로스 의지·결집을 호조가 감탄하는 말로 유지하고 クァックァックァッ의 커진 웃음은 현행 크하하하를 살림. 모인 주어를 원문보다 구체적인 육체/영혼으로 단정하지 않음.'),
66:('{TIFA}\n「호조 박사님……뭐가 그렇게 좋으세요?\n 이게 무슨 뜻인지 알고는 계신 거예요……?」','티파가 그의 기쁨과 그 결과를 따지는 말. 호조를 향한 존대는 유지하되 좋으세요/거예요로 이어진 종결을 나누고 대가를 아느냐는 비판을 살림.'),
67:('{TIFA}\n「{CLOUD}가 흑 마테리아를\n 갖고 있단 말이에요!」','마테리아 보유가 재앙으로 이어질 이유를 따지는 다급한 말. 같은 물품의 정식 흑 마테리아와 자연스러운 현행 유지.'),
68:('{TIFA}\n「세피로스가 메테오를 불러 버릴 거예요!\n 모두, 모두, 죽는다고요!」','しまう의 돌이킬 수 없는 결과와 두 번의 모두·두 쉼을 복원. 원문 みんな 반복을 번역자의 중복 제거 대상으로 삼지 않음.'),
69:('루퍼스\n「이제, 무슨 말을 해도 늦었어……\n 슬슬, 여기서 나가는 게 좋겠군」','돌이킬 수 없음을 인정하며 퇴각을 정하는 루퍼스. 원래 쉼 둘과 추정·판단의 겠군을 살림.'),
70:('「너희도 함께 가도록 하지.\n 듣고 싶은 이야기가 많거든」','LUFAS/17에서 호출하는 무명 연속 대사. 来てもらおうか를 자유로운 초대라기보다 따라오게 하는 지도자의 완곡한 명령으로 읽되 헤더를 새로 넣지 않음.'),
71:('{BARRET}\n「어이! {CLOUD}!\n 그만둬! 제발 그만둬!」','やめろっ에서 やめてくれ로 명령이 애원으로 변한다. 두 그만둬와 다급한 두 호명 사이 느낌표는 의도된 반복·부호로 보존.'),
72:('{RED XIII}\n「{CLOUD}! 그만둬! 제발 그만둬!」','やめて를 두 번 이어 부르는 레드의 절박함. 현재의 마지막 제발만 남기는 축약을 피하고 같은 동사를 반복.'),
73:('{TIFA}\n「{CLOUD}ーーーーー!!」','원문의 이름 뒤 표현상 장음표 다섯 개를 보존. 현재의 다른 대시 둘과 혼동하지 않음.')},
'TRNAD_52.DAT':{
0:('대공동','같은 원작 지도 표제는51·53과 같은 잠정 대공동으로 일치시킴.'),
2:('루퍼스\n「저 녀석은……정체가 뭐지?」','何者는 단순 직업 질문보다 존재의 정체를 묻는 문맥. 원래 침묵과 질문을 유지.'),
3:('호조\n「……5년 전, 세피로스가 죽은 직후에\n 내가 만들어 낸 세피로스·카피 중 하나다」{NEW}\n「제노바 세포와 마황, 거기에 더해\n 내 지식, 기술, 번뜩이는 발상이 빚어낸\n 과학과 신비의 생명, 세피로스·카피」','실험에 가한 재료와 자기 지식·기술·발상을 호조가 자랑한다. 원작125의 세피로스·카피 명칭과 중점을 맞추고 유전적 복제인간이라는 후속 설정을 덧붙이지 않음.5년과 목록의 쉼 보존.'),
4:('호조\n「……실패작이라는 게 마음에 들지는 않지만\n 제노바의 리유니온 가설은 증명됐지」','자기 분류인 실패작이 남았다는 불만과 가설의 증명을 대비. 실패작이라는 말 자체를 후반 진실에 맞춰 고치지 않음.'),
5:('호조\n「제노바는 몸이 산산조각 나도\n 이윽고 한곳에 모여 재생하지.\n 이것이 제노바의 『리유니온』이다」','분할돼도 결집·재생하는 성질을 설명. 원래 두 문장의 마침표는 남기고 재생하지/이다로 종결을 달리함. 정식 리유니온 어휘 참고이며 현대 전체 설명의 이식은 아님.'),
6:('호조\n「리유니온이 시작되기를 나는 기다렸지.\n 5년이 지나……카피들이 움직이기 시작했어」','자기가 기다렸다는 연구자의 시점과5년 뒤 피험자들의 움직임을 분리. 같은 종결을 기계 반복하지 않음.'),
7:('호조\n「미드가르에 보관해 두었던 제노바 곁으로\n 카피들이 모여들 터였어……」','はず는 당시의 예상이다. 다음8에서 빗나갔다고 설명하므로 실제 집결 결과로 단정하지 않음. 미드가르는 정식 표기.'),
8:('「하지만, 내 예측은 빗나갔어.\n 게다가 신라 빌딩의 제노바까지\n 이동하기 시작했지」','호조7의 같은 엔트리 연속 발화이며 원문 헤더가 없으므로 추가하지 않음. 단순 생체 움직임이 아니라 移動의 이동을 남김.'),
9:('호조\n「……나는 천재니까, 바로 알아챘지.\n 세피로스가 한 짓이야」{NEW}\n「세피로스의 의지는 라이프 스트림 속에\n 흩어지지 않고, 세피로스 자신으로 남아\n 카피들을 조종하기 시작한 거다……」','호조의 자만과 추론을 그 목소리로 옮김. 自身として는 의지가 일반 정신 에너지로 흩어지지 않고 자기 자신으로 남는다는 문맥. 새로운 물리적 육체 재생 과정이나 제노바가 세피로스와 완전히 무관하다는 결론은 추가하지 않음.'),
10:('「네, 그게 시작이었습니다」','cloud/3의 무명 응답. 존대 현행을 유지하며 화자 헤더는 원문에 덧붙이지 않음.'),
11:('호조\n「카피들은 어디로 가는 걸까……\n 나로서는 알 수 없었어」','자기가 당시 목적지를 몰랐다는 한계를 인정. 나로서는의 조사를 불필요하게 줄이지 않음.'),
12:('「저 자신도 알 수 없었습니다」','cloud/4가 호조11의 わからなかった를 받아 같은 알 수 없다로 답함. 서로 같은 인식 한계를 말하는 어휘 연결을 복원.'),
13:('호조\n「다만, 목적지에는\n 세피로스가 있을 거라고, 그것만은 알고 있었지」','はず의 예상·추정과 그 한 가지를 알았다는 호조의 설명. 원래 쉼 두 개를 한국어의 인용절 바깥에 배치해 말로 읽히게 함.'),
14:('「저, 세피로스를\n 쫓고 있었던 게 아니었습니다」','자기가 능동적으로 추격했다고 믿은 일을 부정하는 무명 클라우드.15의 부름을 받고 있었다는 고백과 같은 존대 호흡으로 연결.'),
15:('「세피로스의 부름을 받고 있었던 겁니다」','追っていた와 呼ばれていた의 능동·수동 대비. 부름의 실행자를 바꾸거나 모든 자발적 감정이 원래 없었다는 진실로 단정하지 않음.'),
16:('「세피로스에 대한 분노와 증오.\n 그건, 제가 세피로스를 잊지 않도록\n 세피로스가 준 선물……」','원문에서 세피로스 이름이3번 반복된다. 마지막을 그로 줄이지 않고 반복을 복원. 자신의 분노마저 주어진 것이라 여기는 고백이지 그 분노의 원인 전체를 작품이 부정한다는 해설이 아님. 둘째 줄 쉼은 한국어 화제 뒤에 옮김.'),
17:('「세피로스? 세피로스?\n 저, 왔습니다.\n 흑 마테리아, 가져왔습니다」','이름을 두 번 부르고 왔습니다/가져왔습니다로 자기 도착과 헌납을 나란히 알린다. 같은 종결은 원문의 의도된 보고 병렬이라 유지하고 두 쉼을 복원.'),
18:('「모습을……보여 주세요.\n 어디에 계십니까?」','부르는 상대를 높여 모습을 구하는 존대. 질문과 미완의 기다림을 그대로 유지.'),
19:('「아아……세피로스……\n 드디어 뵙네요」','やっと会えましたね의 마침내 만났다는 안도와 앞선 존대의 연속. 객관적인 반가운 재회가 아니라 인물의 감정으로 남김.')},
'TRNAD_53.DAT':{
0:('대공동','같은 원작 지명.51·52의 잠정 표기와 맞춤.'),
1:('북쪽 대공동5〜3','직접 MES에 들어 있는 지도·구간식 표제. 원래5〜3의 숫자와 물결표를 현재~로 바꾸지 않음. 인물 발화로 읽지 않으며 실제 화면 노출은 미검증.')}
}
assert sum(map(len,manual.values()))==81
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
font_source=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(font_source[font_source.index('font=read_glyph_source'):font_source.index('load=lambda n:')])
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
cache_names=[prefix+f'disc{d}.json'for d in(1,2,3)]+[prefix+f'topology-disc{d}-170.json'for d in(1,2,3)]+[prefix+f'scripts-disc{d}-170.json'for d in(1,2,3)]
hashes={n:sha256((w/n).read_bytes()).hexdigest()for n in cache_names}
prior=set()
for f in w.glob('events-batch-*-proposals.json'):
 x=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(x,list):prior|={(r.get('field'),r.get('string_id'))for r in x if isinstance(r,dict)}
basecsv=pipeline/'원본자료/리메이크-리버스';modern=[];csv_hashes={};counts={}
for ed in ['Remake','Rebirth']:
 p=basecsv/(ed+'.csv');csv_hashes[str(p)]=sha256(p.read_bytes()).hexdigest()
 with p.open(encoding='utf-8-sig',newline='')as f:
  rr=list(csv.DictReader(f));counts[ed]=len(rr)
  for rowno,r in enumerate(rr,1):modern.append({'edition':ed,'csv_row':rowno,**r})
refids={
'$name_scr','$name_ruf','$en__Scarlet_Standard','$ev_sbil0_5030_0100_blt_0','$ev_slu5b_4500_0090_cld_0','$C3410_MAIN_0100_0500_00_ruf',
'$C1910_MAIN_6700_0200_00_sep','$ev_slu5b_1390_0080_sep_0','$C2410_MAIN_4500_1300_00_hjo','$C3110_MAIN_5130_0300_00_hjo',
'$C3010_MAIN_2600_0900_00_ntk','$C3340_MAIN_0500_0100_00_set','$C2510_MAIN_2800_0700_00_red','$C2910_MAIN_2200_1500_00_bgh',
'$ev_mako5_8010_0140_blt_0','$ev_sbil0_4010_0020_art_0','$menu_Loading_Location_Midgal_Title',
'$tk_slu5b_40_5771_0020_cld_0','$C3110_MAIN_1800_1300_00_red','$tk_town8_7082_0010_gr02_0'
}
refs=[r for r in modern if r['id']in refids and r['kr_text']]
rows=[];stats=Counter();variants=[];hexvar=[];warnings=[];rawexact=[]
for m,plans in manual.items():
 for sid,(ko,reason)in plans.items():
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==sid)for d in range(3)};b=by['1'];jp=b['japanese'];assert b['original_references']and(m,sid)not in prior
  assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references'])
  assert tokens(jp)==tokens(ko),(m,sid,'controls',tokens(jp),tokens(ko))
  assert punct(jp)==punct(ko),(m,sid,'punct',punct(jp),punct(ko))
  assert jp.count('〜')==ko.count('〜'),(m,sid,'waves')
  assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,sid,'numbers')
  assert re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',jp))==re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',ko)),(m,sid,'English')
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,sid,'spaces')
  assert not any(r['unmapped_korean_glyphs']for r in by.values())and not b['ask']
  checks=[]
  if m=='TRNAD_51.DAT'and sid in[41,42]:checks.append('화자명 미확정:색상/부호를 보존하고 cloud 호출만으로 정하지 않음.')
  if m=='TRNAD_51.DAT'and sid==47:checks.append('클라우드의 자기비하 발화.진짜 클라우드 군이라는 호칭/자기분리의 읽는 맛 최종 확인.')
  if m=='TRNAD_53.DAT'and sid==1:checks.append('지도·구간식 표제의 직접 MES.개발 표제인지 실제 노출되는 안내인지는 실기 미확인.')
  if m=='TRNAD_52.DAT'and sid==9:checks.append('自身として의 정체성 유지 독해는 문맥 근거.육체 재구축의 세부 과정을 추가하지 않음.')
  wins=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
  if px>win or(ko!=b['korean']and px>win-16):warnings.append([m,sid,px,win,cur]);checks.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px.조사·반복·문구를 줄이지 않고 표시 확인.')
  if len({v['korean']for v in by.values()})>1:variants.append([m,sid])
  elif len({v['patched_hex']for v in by.values()})>1:hexvar.append([m,sid])
  relevant=[]
  for r in refs:
   if any(t in jp and t in r['jp_text']for t in ['スカーレット','ルーファウス','宝条','ガスト','リユニオン','失敗作','黒マテリア','メテオ','ウェポン','ライフストリーム','ジェノバ','ミッドガル','手には負えない','ごめんなさい']):relevant.append(r)
  # 全文/実際の閉じた発話だけ。表示LFと公式<br>の差を勝手に削らない。
  candidates=[jp]+re.findall(r'「([^」]*)」|『([^』]*)』',jp)
  candidates=[v if isinstance(v,str)else next((t for t in v if t),'')for v in candidates]
  matches=[r for r in modern if r['jp_text']in candidates]
  if matches:rawexact.append({'field':m,'string_id':sid,'rows':matches})
  rows.append({'field':m,'discs':[1,2,3],'string_id':sid,'japanese':jp,'japanese_hex':b['japanese_hex'],'original_references':b['original_references'],'current_basis_disc':1,'current':b['korean'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':reason,'checks':checks,'controls':tokens(jp),'ask':b['ask'],'official_reference_rows':relevant,'status':'draft','final_wording_held':m=='TRNAD_51.DAT'and sid in[41,42],'apply':False})
  stats['keep'if ko==b['korean']else'edit']+=1
selection={m:list(p)for m,p in manual.items()}
reading={m:{'stored_ids':[r['string_id']for r in rs if r['original_slot_exists']],'source_read_ids':selection[m],'current_all3_read_ids':selection[m],'unread_stored_ids':[r['string_id']for r in rs if r['string_id']not in selection[m]]}for m,rs in D[0].items()}
checks={'rows':81,'stats':dict(stats),'source_all3_JP_hex_refs_equal':True,'source_full81_and_current_all3_read':True,'existing_published_coordinate_overlap':0,'current_text_variants':variants,'current_same_decoded_hex_variants':hexvar,'current_unmapped_glyphs':0,'source_controls_LF_NEW_names_colors_PAUSE_spaces_punctuation_English_numbers_waves_preserved':True,'source_73_five_long_marks_preserved':True,'source_Sep_three_name_repetitions_52_16_preserved':True,'politeness_change_37_during_PAUSE_preserved':True,'intentional_repetitions_preserved':[['TRNAD_51.DAT',8],['TRNAD_51.DAT',26],['TRNAD_51.DAT',44],['TRNAD_51.DAT',56],['TRNAD_51.DAT',62],['TRNAD_51.DAT',68],['TRNAD_51.DAT',71],['TRNAD_51.DAT',72],['TRNAD_52.DAT',16],['TRNAD_52.DAT',17]],'ask_rows':0,'ask_calls':0,'acquisition':0,'official_reference_rows':len(refs),'raw_exact_candidates':rawexact,'confirmed_same_event_full_transplants':0,'normalization_as_sole_exact_proof':False,'width_warnings':warnings,'width_over_count':sum(r[2]>r[3]for r in warnings),'final_wording_held':[['TRNAD_51.DAT',41],['TRNAD_51.DAT',42]],'stored_rows':95,'unread_stored_rows':14,'source_cache_hashes':hashes,'source_cache_hashes_unchanged':all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in hashes.items()),'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
evidence={'selection':selection,'reference_table_rows':counts,'reference_csv_sha256':csv_hashes,'official_rows':refs,'source_cache_hashes':hashes,'reading_by_map':reading,'source_raw_exact_matches':rawexact,'source_three_disc_equality_checked':True,'same_event_full_transplants':0,'not_all_CSV_rows_literarily_read':True,'provisional_names':['大空洞→대공동','セフィロス・コピー→세피로스·카피'],'narrative_decisions':{'politeness':'37俺が…やりますは내가…하겠습니다。43ありがとう반말/ごめんなさい존대、46ティファさん/47クラウドくん의거리감보존。','identity':'클라우드의자기비하·호조의창조주장은각인물의발화。실험전인간·병사였음과구별。','sephiroth_will':'52/9自身として는라이프스트림에의지가흩어지지않고자신으로남음。새로운육체재구축설정추가없음。','repeated_name':'52/16セフィロス3회모두복원。','conditional_carrier':'51/28바레트/29레드분기는실제원문이름만바뀌는틀로동일KO사용。','voice_uncertainty':'51/41RED/42GRAY무명화자。cloud/15호출만으로동일인물확정금지。','label53':'北の大空洞5〜3직접MES,실제화면노출미검증。'},'web_primary_sources':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','scope':'공식 원작 인물 소개:클라우드는실험이전실제병사였으며실험영향으로허위인격을형성.세피로스의분신조종설명.현재번역에후반정답을덧붙이지않음.'},{'url':'https://www.jp.square-enix.com/ccffvii_reunion/character/hojo.html','scope':'공식 관련작 호조소개:인체실험태도참고.해당한국어セフィロス・コピー명칭직접근거미확인.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/rufus.html','scope':'현대루퍼스의위상참고.신라재건/우타이정세를원작대사에소급추가않음.'}],'related_works_KR_name_search_limit':'CC리유니온공식소개/공식도메인검색에서세피로스・카피/대공동의정식한국어직접근거확보못함.커뮤니티번역은공식표기로채택않음.','runtime_checked':False,'apply':False,'no_build_or_execution':True}
for name,obj in[('suggestions.json',rows),('checks.json',checks),('evidence.json',evidence)]:
 p=w/(prefix+name);assert not p.exists();p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('170 초안 저장',len(rows),dict(stats),'공식',len(refs),'현재변이',len(variants),'hex단독',len(hexvar),'폭',len(warnings),checks['width_over_count'],'원시일치',len(rawexact))
