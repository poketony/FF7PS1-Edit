from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import json,re,csv,sys,copy
w=Path('work');prefix='parallel-154-temple-murals-'
L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
D=[L(f'events-extraction-ancients-temple-disc{d}.json')for d in (1,2,3)]
S=L('ancients-temple-scope-152.json')['maps'];maps=['KURO_8.DAT','KURO_82.DAT','KURO_9.DAT'];sel={m:S[m]for m in maps}
P={};N={}
def add(m,i,t,n):P[m,i]=t;N[m,i]=n
m='KURO_8.DAT'
B={
0:('벽화의 방','間은 벽화가 있는 방. 현재의 원문에 없는 뒤 공백 제거.'),
1:('{CLOUD}\n「……어떻게 된 거지?」','벽화가 보여 주는 환영을 보고 묻는 원문과 자연스러운 현재 말투 유지.'),
2:('{AERITH}\n「기다려!\n 저기, 봐…시작한다」','다가오는 환영을 먼저 느끼고 보라고 부르는 생생한 안내. 원문의 한 점 말줄임 유지.'),
4:('이리나\n「청 주임님, 이건?\n 이걸로 약속의 땅을 알 수 있나요?」','공식 ツォン→청, 동료 이리나의 ツォンさん→청 주임님 호칭. 상급자에게 묻는 해요체로 두 질문을 이음. 같은 대사 전체 이식은 아님.'),
5:('청\n「……글쎄.\n 일단 사장님께 보고해야겠군」','どうかな는 모른다고 단정하기보다 판단 유보. 社長은 회장이 아니라 사장. 임무를 우선하는 청의 짧고 차분한 응답.'),
6:('이리나\n「조심하세요.\n 청 주임님」','상급자를 염려하는 존대와 공식 같은 관계의 호칭. 이름 헤더·호칭을 청으로 통일.'),
7:('청\n「그래……」{NEW}\n「이리나, 이 일이 끝나면\n 식사라도 어떻겠나?」','일을 마친 뒤 식사를 권하는 말. 번역에서 데이트나 연애 관계를 확정하지 않으며 일이의 조사를 줄이지 않음.'),
8:('이리나\n「가, 감사합니다」{NEW}\n「그럼\n 먼저 실례하겠습니다」','예상치 못한 식사 권유에 놀라는 말더듬과 공손한 퇴장 인사. あ의 놀람을 감사 첫 음절에 겹쳐 자연스럽게 옮김.'),
9:('청\n「여기가 약속의 땅?\n 아니, 설마……」','청 자신의 의문과 부정적 추측을 유지하며 발견을 확정하지 않음.'),
10:('청\n「세피로스!!」','공식 인명과 두 느낌표 유지.'),
11:('세피로스\n「네가 문을 열었나.\n 수고했다」','문을 연 청을 이용된 자처럼 대하는 차갑고 짧은 말투. 현재의 핵심 어휘 유지.'),
12:('청\n「여기는……뭐지?」','정체를 묻는 중단과 의문 유지.'),
13:('세피로스\n「잃어버린 지식의 보고.\n 고대종의 지혜……지식」','知の宝庫는 자연스러운 지식의 보고로 옮기고, 이어지는 知恵/知識는 지혜/지식의 구별을 유지. 공식 장소명이라는 주장은 하지 않음.'),
14:('세피로스\n「나는 별과 하나가 될 것이다」','의도와 미래를 선언하는 のだ. 물리적으로 이미 하나가 되었다고 바꾸지 않음.'),
15:('청\n「별과 하나가?」','상대의 말을 받아 의문으로 되묻는 현재 유지.'),
16:('세피로스\n「어리석은 자들.\n 생각해 본 적도 없겠지」','者ども에 인간이라는 종 분류를 보태지 않고 내려다보는 자들. 단정적인 비웃음과 추측형의 차이를 유지.'),
17:('세피로스\n「이 별의 모든 정신 에너지.\n 이 별의 모든 지혜……지식……」','모든 정신 에너지/모든 지혜·지식이라는 의도된 반복과 병렬을 그대로 살림. 공식 정신 에너지 표기.'),
18:('「나는 모든 것과 동화한다.\n 내가 모든 것……모든 것은 내가 되는 것이지」','앞뒤 세피로스 발화와 cefi2/3 MES0x1851로 연결하되 원문에 없는 이름 헤더는 넣지 않음. 私/すべて의 교차 반복은 그의 흡수·지배 욕망을 드러내므로 유지.'),
19:('청\n「……그런 일이\n 가능하다는 건가?」','실현 가능성을 묻는 반문과 현재의 간결한 어휘 유지.'),
20:('세피로스\n「그 방법이……이곳에」','문장을 완결해 원문에 없는 사실이나 목적어를 보충하지 않음.'),
21:('세피로스\n「너희에게는 죽음만이 있을 뿐.\n 하지만, 슬퍼할 것은 없다」{NEW}\n「죽음으로 생겨나는\n 새로운 정신 에너지.\n 이윽고 내 일부로서\n 살아갈 수 있을 테니」','자기 일부가 되는 죽음을 구원인 양 말하는 세피로스의 설득과 위협. 마지막 테니는 슬퍼하지 말라는 앞 문장에 이어지며, 의도 없는 같은 종결 반복을 피함. 그의 주장이지 객관적인 영생 설정으로 단정하지 않음.'),
22:('{AERITH}\n「여기가 벽화의 방……」','환영 뒤 현재 위치를 인식하는 중단형 유지.'),
23:('{CLOUD}\n「어디냐!?\n 세피로스!!」','행방을 찾는 클라우드의 적대적 외침. 원문 ?!가 아니라 !? 순서 유지.'),
24:('세피로스\n「쌀쌀맞군」{NEW}\n「나는 언제나\n 네 곁에 있다」','つめたいな는 물리적 온도가 아니라 자기를 찾는 클라우드에게 던지는 냉대에 대한 빈정거림. 곁에 있다는 위협적 친밀감을 유지.'),
25:('세피로스\n「오너라」','여유 있게 부르는 명령. 이리로라는 명시적 방향은 보태지 않음.'),
26:('세피로스\n「정말이지, 훌륭하군」','지식의 보고에 도취한 감탄. 말투를 낮은 권위와 여유로 맞춤.'),
27:('세피로스\n「지식의 보고……」','13과 같은 知の宝庫를 지식의 보고로 연결. 같은 원작 반복은 같은 표현으로 유지.'),
28:('{CLOUD}\n「네가 무슨 소리를 하는지\n 알아들을 수가 없다고!」','意味不明를 대화 중인 클라우드의 짜증 섞인 말로 옮김. 원문에 없는 모두를 빼고 거친 반박의 호흡을 살림.'),
29:('세피로스\n「똑똑히 보아라」','よく見ておく의 명령을 잘 보는 게 좋다는 권유로 약하게 옮기지 않음.'),
30:('{CLOUD}\n「뭘!!」','성난 짧은 반문. 원래의 두 느낌표 유지.'),
31:('세피로스\n「고대종의 지식이 주는 것을」','앞의 뭘이라는 질문에 이어지는 목적격 미완결 문장.13·27과 지식 어휘를 맞추며 힘·마법을 새로 보충하지 않음.'),
32:('세피로스\n「……어머니….\n …이제 곧이야」','かあさん은 공식 母さん→어머니 표기를 참고. 정식판에서 같은 인물이 어머니에게 쓰는 친근한 반말을 따르며, 실제 원문은 가나 표기·다른 문장이라 통째 공식 이식 아님. 말줄임 개수와 마침표 유지.'),
33:('{AERITH}\n「{CLOUD}!!」','같은 원작 KURO82/1과 같은 대사. 현재 공백인 원작 활성 문구를 복원.'),
34:('{BARRET}\n「이봐!!\n {CLOUD}!!」','같은 원작 KURO82/2와 같은 대사. 바레트의 걱정 섞인 거친 부름.'),
35:('{TIFA}\n「저기, {CLOUD}!」','같은 원작 KURO82/3과 같은 대사. 이름만 두지 않고 원문 ねえ의 말을 거는 기능 복원.'),
36:('{RED XIII}\n「{CLOUD}!」','여기의 원문은 KURO82/4의 추가 질문이 없다. 짧은 부름만 번역해 실제 차이를 유지.'),
37:('{YUFFIE}\n「{CLOUD}!\n 뭐 하는 거야?」','같은 원작 KURO82/5와 같은 대사. 유피의 당황한 직접적 반문.'),
38:('{CAIT SITH}\n「{CLOUD} 씨!\n 왜 그러십니까!」','같은 원작 KURO82/6과 같은 대사. 사건을 해설하지 않고 상대 상태를 묻는 존대. 화자의 이름 호칭 삽입 유지.'),
39:('{CID}\n「대체 어떻게 된 거야!」','같은 원작 KURO82/7과 같은 대사. 시드의 급하고 거친 반응.'),
40:('{VINCENT}\n「무엇을 하는 건가?」','같은 원작 KURO82/8과 같은 대사. 빈센트의 눌러 말하는 의문.'),
41:('{CLOUD}\n「큭큭큭……\n 흑 마테리아」','같은 원작 KURO82/9와 같은 대사. 웃음 뒤 단어만 내뱉는 이상 상태를 완전한 설명문으로 풀지 않음.'),
42:('{AERITH}\n「{CLOUD}!!\n 정신 차려!」','같은 원작 KURO82/11과 같은 대사. 에어리스가 평소 반말하는 상대에게 다급히 명령하므로 현재의 차려세요식 존대를 교정.'),
43:('{CLOUD}\n「{CLOUD}……」{NEW}\n「나……\n {CLOUD}……」','같은 원작 KURO82/12와 같은 대사. 이름을 확인하는 분열된 호흡이며 정상적인 자기소개로 매끈하게 고치지 않음.'),
45:('{CLOUD}\n「갇힌 것 같군」','같은 원작 KURO82/46. 閉じこめられた는 단순 문 잠김보다 인물들이 갇혔다는 뜻. 확신이 아닌 추정 유지.')}
for i,(t,n)in B.items():add(m,i,t,n)
m='KURO_82.DAT'
copy_ids={0:0,1:33,2:34,3:35,5:37,6:38,7:39,8:40,9:41,11:42,12:43,46:45}
for i,j in copy_ids.items():add(m,i,P['KURO_8.DAT',j],N['KURO_8.DAT',j]+f' KURO8/{j}와 원문 전문·hex 동일, 한국어도 동일하게 유지.')
B={
4:('{RED XIII}\n「{CLOUD}!\n 왜 그래애!」','KURO8/36과 첫 부름은 같지만 여기에는 どうしたんだよぅ 추가 질문이 있다. 감정의 작은 ぅ는 애로 늘여 걱정 어린 말투를 살림.'),
10:('{CLOUD}\n「큭큭큭……\n 메테오 부른다」','メテオよぶ는 조사가 생략된 이상 상태의 단편. 정상적인 목적격 설명문으로 바꾸지 않고 메테오 부른다는 끊긴 호흡을 살림. 의도된 원작 파편이라 일반 조사 축약과 구별.'),
13:('{CLOUD}\n「어떻게 하는 거였지…」','どうやる는 무엇인지가 아니라 어떻게 하는지. 다음의 내 방식을 기억했다는 말에 연결되는 물음.'),
14:('{CLOUD}\n「……생각났어!\n 내 방식이」','자신의 방식을 되찾았다고 말하는 클라우드. 실제로 완전히 정상 회복했다는 해설을 보태지 않음.'),
15:('{AERITH}\n「……{CLOUD}」','이상 상태를 본 뒤 걱정하는 부름과 침묵 유지.'),
16:('{CLOUD}\n「응? 왜 그래.\n 뭐가 이상해?」','주변 반응을 이해하지 못하는 평소처럼 보이는 반응. 왜 그래는 기존 니블 등 같은 질문 정본 어휘와 맞춤.'),
17:('{AERITH}\n「……아무것도 아니니까\n 신경 쓰지 마」','첫 문장이 둘째 요청의 이유로 이어지는 から를 복원. 에어리스의 염려를 감춘 다독임.'),
18:('{AERITH}\n「그치, {PARTY #3}!\n 아무것도 아니지」','선택된 세 번째 파티원에게 확인을 구함. 매크로를 실명으로 확정하지 않음.'),
19:('{AERITH}\n「도망쳐 버렸네, 세피로스」','상태를 일단 수습하며 세피로스로 화제를 돌리는 말. 원래 도망쳤다는 표현을 비의도적 단순 사라짐으로 바꾸지 않음.'),
20:('{CLOUD}\n「……신경 쓰지 마.\n 녀석이 하는 말은 이해했어」','이해했다고 스스로 주장하는 현재 시점. 행동과 진짜 인식의 완전한 일치를 해설로 단정하지 않음.'),
21:('{CLOUD}\n「이게 메테오지?」','벽화를 가리켜 확인하는 질문. 공식 메테오 표기.'),
22:('{BARRET}\n「무슨 재앙인가?\n 하늘에서 뭔가 쏟아지는 것 같군」','모르는 것을 벽화에서 추측하는 바레트. 이미 유성을 아는 지식으로 강화하지 않음. 반문 뒤 같은 어미 반복을 피함.'),
23:('{TIFA}\n「하늘에서 뭔가 떨어지는 거야?」','추측을 묻는 티파의 자연스러운 반말. 다른 파티 반응과 한 사람의 연속 대사로 세지 않음.'),
24:('{RED XIII}\n「뭔가 떨어지는 거야?」','레드의 직관적인 질문. 원문에 없는 하늘을 중복 보충하지 않음.'),
25:('{CAIT SITH}\n「뭔가 하늘에서, 떨어진다는 거죠?\n 그건, 큰일이네요」','원문은 되묻기와 심각성을 잇는 반응. 현재의 불완전한 것 같은?을 교정하고 걱정을 유지. 자연스러운 조사는 생략하지 않음.'),
26:('{VINCENT}\n「하늘에서 거대한 것이 떨어지는 건가?」','다른 동료와 달리 巨大なもの라는 규모 관찰을 유지.'),
27:('{YUFFIE}\n「뭔지는 모르겠지만」{NEW}\n「뭐, 난장판이\n 될 것 같네」','なんだか知らない는 왜인지가 아니라 무엇인지는 모름. 유피의 일상적인 난장판 어휘와 추정 어미.'),
28:('{CID}\n「뭔지는 모르겠지만\n 하늘에서 떨어진다는 거냐?」{NEW}\n「쳇! 재수 없는 소리군」','何だか의 정체 미상을 왠지로 옮긴 현재 오류 교정. 시드의 짜증스러운 반응과 짧은 욕지거리 유지.'),
29:('{AERITH}\n「……마법이네, 이건.\n 세피로스가 말한 대로야」','원문의 도치와 확인. 세피로스의 설명을 해석하며 현재 문장 끝의 미완성 관형형을 교정.'),
30:('{AERITH}\n「궁극의 파괴 마법 메테오」{NEW}\n「우주를 떠도는 작은 별을\n 마법의 힘으로 불러오는 거야」','究極와呼びよせる의 설명. 가능성만 말하는 불러낼 수 있어로 약하게 바꾸지 않으며 일본어 小さな星를 현대 천문 용어로 임의 교체하지 않음.'),
31:('{AERITH}\n「그리고……충돌.\n 이 별, 완전히 부서질지도……」','충돌 뒤 행성의 파괴 가능성을 말하는 것. 확정 파괴로 강화하지 않고 일상적인 망가짐보다 부서짐으로 심각성을 살림.'),
32:('{CLOUD}\n「세피로스냐!!」','기척을 느끼고 적의 개입을 묻는 짧은 반문.'),
33:('세피로스\n「큭큭큭……\n 내가 아니다」','나를 부정하는 원문을 그대로 유지. 보스/환영의 존재를 번역 안에서 확정하지 않음.'),
37:('{AERITH}\n「소환 마테리아……」','원문 召喚のマテリア의 간결한 명칭. 헤더·말줄임 유지.'),
42:('{CLOUD}\n「세피로스의 기척은?」','気配는 관찰·감지하는 기척. 꿍꿍이 뜻으로 오해하기 쉬운 낌새보다 대상의 존재 감지임을 명확히 함.'),
43:('{AERITH}\n「사라져 버렸네」','사라진 기척에 대한 응답. 도망쳤다고 말하는19와 실제 원문 차이를 유지.'),
44:('『바하무트』 마테리아를 손에 넣었다!','Remake $Item_M_SUM_005의 같은 소환 마테리아 이름 JP バハムート→바하무트 직접 확인. 획득 정본. 사용자 영식 결정은 별개 이름이므로 이 바하무트에 영식을 붙이지 않음.'),
45:('마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.','동일 원작 소지 한도 정본 두 문장으로 복원. 이상/하나 이상의 조건을 임의로 덧붙이지 않음.'),
47:('{CAIT SITH}\n「힘내래요, 저한테.\n 왠지, 기분 좋은데요〜」','関西語 やって는 여기서 들은 말의 인용. 격려를 자기가 받았다는 한국어의 자연스러운 도치로 옮겨 남에게 힘내라고 명령하는 뜻과 구별. 격려에 기뻐하는 솔직함과 늘임 유지.'),
48:('{CAIT SITH}\n「아야야야……」','연속한 통증 소리. 현재의 소리와 말줄임 유지.'),
49:('{CAIT SITH}\n「어떻게 된 걸까요?」','どないなった는 어떻게 되었는지 묻는 말. 별일 아니라고 자신하는 현재 오류를 바로잡음.'),
50:('{CAIT SITH}\n「아직 움직일 수는 있겠네요」','ようやな의 관찰·추측과 아직을 유지. 실제 생존 여부나 기계 의식을 객관 설정으로 단정하지 않음.')}
for i,(t,n)in B.items():add(m,i,t,n)
m='KURO_9.DAT'
B={
0:('세피로스\n「이제 곧……\n 하나가 될 수 있어」','정신 에너지/별과 하나가 되리라는 기대를 말하는 두 호흡. 누구와 한 몸이 되는지 대사 안에 새 명사를 보충하지 않음.'),
1:('{AERITH}\n「별과 하나가 된다니\n 어떻게 할 생각이야?」','에어리스가 수단을 추궁하는 질문. 원문에 없는 쉼표를 더하지 않음.'),
2:('세피로스\n「간단한 일이다」{NEW}\n「별은 상처가 생기면 치료를 위해\n 상처 부위에 정신 에너지를 모은다」','별의 회복 작용을 악용하겠다는 설명. 모이는 대상을 정신 에너지로 유지하며 아직 라이프 스트림이란 다른 낱말은 보충하지 않음.'),
3:('세피로스\n「상처의 크기에 비례해서\n 모여드는 에너지의 양이 정해지지」','비례 관계와 결정된다는 말을 보존. 앞뒤 설명과 같은 다 종결을 무심히 반복하지 않고 낮게 설명하는 어조.'),
4:('세피로스\n「……별이 파괴될 만큼 큰\n 상처가 나면 어떻게 될까?」{NEW}\n「……얼마나 많은 에너지가 모일까?」','두 수사의문은 상처/에너지라는 인과를 압박하는 의도적 평행 반복이므로 같은 의문 어미 유지.'),
5:('세피로스\n「후후후.\n 그 상처의 중심에 있는 것이 나다.\n 에너지는 모두 내 것이 되지」','상처의 중심을 차지한 자신에게 모든 에너지가 귀속되리라는 선언. 그의 계획을 옮기며 앞뒤에 없는 실제 성공 판정을 보태지 않음.'),
6:('세피로스\n「별의 모든 에너지와 하나가 되어\n 나는 새로운 생명, 새로운 존재가 된다」{NEW}\n「별과 융합하여……나는……\n 지금은 사라졌지만, 한때 사람의 마음을 지배했던 존재……\n 『신』으로 다시 태어나는 것이다」','모든 에너지를 흡수해 신이 되려는 자칭 구상을 웅장한 서술로 유지. 지금은 사라짐/과거 마음을 지배함의 시제와 존재/신의 연결, 新たなる 두 번을 보존. 그의 주장을 세계관에서 실제 옛 신이 있었다는 확정 정보로 승격하지 않음.'),
7:('{AERITH}\n「별이 파괴될 만큼 큰 상처?\n 상처를 내겠다고? 별에?」','놀라서 끊어 묻는 두 질문과 도치를 복원. 원문의 두 의문을 하나로 합치지 않음.'),
8:('세피로스\n「벽화를 보아라.\n 최고의 파괴 마법……메테오」','이 줄은 最高로 원문 究極인 KURO82/30과 구별해 최고의. 같아 보이는 설명을 일괄 통일하지 않음.'),
9:('{CLOUD}\n「그렇게 둘 순 없어!」','계획을 저지하려는 현재의 자연스러운 대사 유지.'),
10:('「깨어나라!!」','화자 표기 없는 目をさませ. AD/2 MES0x0683에서 나와 말하는 인물을 확정하지 않음. JTEMPLB/25 さあ目をさませ와 핵심 동사를 맞추되 에어리스의 しっかり 정신 차려와 구별하는 잠정안.'),
11:('{CLOUD}\n「어디냐! 세피로스!」','위치를 찾는 외침. 현재에서 바뀐 쉼표를 원래 느낌표로 복원.'),
12:('{AERITH}\n「기다려, {CLOUD}!」','클라우드를 멈추어 세우는 부름과 원문 쉼표 유지.'),
13:('{CLOUD}\n「이건 뭐지?」','눈앞의 물건을 묻는 현재 유지.'),
14:('{AERITH}\n「……뭔가 적혀 있어」','표면의 글을 보고 읽으려는 관찰. 원문 문구·현재 말투 유지.'),
15:('{AERITH}\n「……흑·마……테·리·아」','ク・ロ는 일본어2음절, 흑은 한국어1음절이므로 해독의 의미를 보존하면 구분점 하나가 줄어든다. 한국어 독자가 흑 마테리아를 알아내는 장면의 기능을 우선한 본체 판단. 원문과 크·로·마 대안을 같이 보존하고 최종 문구 보류.'),
16:('{CLOUD}\n「흑 마테리아!!」','정식 黒マテリア 표기와 다급한 두 느낌표 유지.'),
17:('{AERITH}\n「앗!」','짧은 감탄 유지.'),
18:('{AERITH}\n「……흑 마테리아」','흑 마테리아를 되뇌는 중단. 원문 약속과 정식 용어 유지.'),
19:('{AERITH}\n「어떻게 할 거야, {CLOUD}?」\n    흔든다\n    집는다\n    내버려 둔다','세 선택지와 순서·들여쓰기를 유지. 비정상적인 뒤틀림 없이 플레이어 선택의 대상만 제시.'),
20:('{AERITH}\n「잠깐 기다려.\n 내가, 물어볼게!」','신전의 의식에 물어보겠다는 행동. 이 줄에 대상 이름이나 모든 대답을 아는 지식을 보충하지 않음.'),
21:('{AERITH}\n「모르겠어……」','질문 뒤에도 다 알아듣지 못하는 에어리스. 모름을 다른 설명으로 채우지 않음.'),
22:('{AERITH}\n「응?」','의외의 대답을 듣고 되묻는 짧은 반응. 에어리스의 자연스러운 반말.'),
23:('{AERITH}\n「그런 거야!?」','놀라 확인하는 어조와 !? 순서 유지.'),
24:('{AERITH}\n「이 신전 자체가\n 흑 마테리아래」','남에게서 들은 정보인 だって를 전언 어미로 유지. 확정한 자신의 강의처럼 바꾸지 않음.'),
26:('{BARRET}\n「그래!\n 그렇다면 그냥 두자고」{NEW}\n「아무도 가지고 나갈 수 없다면\n 세피로스도 마찬가지잖아?」','안전하리라는 바레트 자신의 판단과 집단 제안. 두 번째 문장에 의도 없는 같은 자 종결을 피함.'),
27:('{TIFA}\n「그대로 두자, 응?」','そっと의 손대지 말자는 부드러운 권유. 티파가 동료에게 존대하지 않음.'),
28:('{RED XIII}\n「그렇다면 안전하겠네.\n 아무도 가지고 나갈 수 없으니까」{NEW}\n「세피로스도 마찬가지인 거지?」','안전하다는 말은 동료의 추측이고 마지막에 확인함. 사실로 해설하지 않고 어리지만 추론하는 말투 유지.'),
29:('{CAIT SITH}\n「고대종 양반들도, 짓궂네요.\n 뭐, 이래서는\n 아무도 못 가지고 나가겠죠」','古代種さん이라는 능청스러운 호칭과 まぁ, 추측형을 유지. 다ぁれ는 강조된 아무도이며 새로운 인물을 지정하지 않음.'),
30:('{VINCENT}\n「여기에 있으면 안전하다는 건가」','추정적 확인을 유지하며 몸을 옮겨 두라는 명령으로 바꾸지 않음.'),
31:('{YUFFIE}\n「이, 이런 건 그냥 두고\n 얼른 나가자!」','유피의 더듬는 두려움과 도망치자는 재촉. 手にいれる가 아닌 단순 물건이므로 획득 정본을 적용하지 않음.'),
32:('{CID}\n「이런 흉흉한 물건은\n 그냥 두는 게 상책 아니겠냐」','物騒의 위협적인 분위기와 ~に限る의 관용적 상책. 원문에 없는 물음표를 더하지 않음.'),
33:('{CLOUD}\n「안 돼.\n 가지고 나갈 방법을 생각해 보자」','持ち出す의 밖으로 가져감과 考えよう의 집단 제안. 해야 한다는 강제형으로 강화하지 않음.'),
34:('{CLOUD}\n「왜, 그렇잖아?\n 세피로스에게는 수많은 분신이\n 있잖아」{NEW}\n「녀석들은, 목숨을 던져서\n 흑 마테리아를 손에 넣는 것쯤\n 대수롭지도 않아」','클라우드가 자기 주장의 이유를 들며 반복하는 있잖아는 의도된 확인. 分身은 그 시점 인물의 설명으로 분신 유지, 과학적 복제인간으로 확정하지 않음. 목숨을 버리는 행위를 대수롭지 않게 여긴다는 뜻.'),
35:('{CLOUD}\n「이곳은 이제 안전하지 않아」','대수롭지 않게 희생할 분신을 근거로 앞 동료들의 추측을 반박하는 대사.'),
36:('{AERITH}\n「하지만, 어떻게 할 건데?」','어떻게 해결할지 묻는 문장. 앞뒤의 부족한 설명을 임의로 미리 답하지 않음.'),
37:('{CAIT SITH}\n「얘기는, 잘 들었습니다!」','이야기를 들은 뒤 끼어드는 캐트시의 직업적인 공손함.38의 같은 닫힌 대사와 동일 표현 유지.'),
38:('「여보세요〜 {CLOUD} 씨.\n 저예요, {CAIT SITH}입니다〜」{NEW}\n「얘기는, 잘 들었습니다!」','파티 밖 캐트시와의 통화 경로. 헤더를 새로 붙이지 않고 원래의 두 늘임과 호출 매크로를 보존.37과 같은 반복 발화 유지.'),
39:('{CAIT SITH}\n「저를\n 잊지는 말아 주셨으면 해요」','제안을 떠올리며 자신을 잊지 말라는 말. 이 줄을 곧바로 죽음의 작별로 단정해 지나치게 비장하게 꾸미지 않음.'),
40:('{CAIT SITH}\n「{CLOUD} 씨 말씀은\n 잘, 알겠습니다」{NEW}\n「이 인형 몸을\n 별의 미래를 위해\n 써 보겠습니다」','작리몬의 인공 몸을 자원하는 캐트시. 몸의 교체 가능성을 말해도 뒤52의 개별적 자기를 지우지 않음. 공식의 점쟁이 로봇/맡겨 달라는 말은 다른 문구라 참고만.'),
41:('{CLOUD}\n「세피로스에게 흑 마테리아를 넘길 순 없어.\n 하지만, 신라에게도 넘길 수는 없지」','두 조직/인물 모두 불신하는 클라우드. 현재에서 합쳐진 두 문장과 별도 하지만을 복원하고, 의도 없는 같은 종결 반복은 피함.'),
42:('{CAIT SITH}\n「결국은, 믿을 수 없다는\n 말씀이시군요?」','앞 클라우드의 말에 담긴 불신을 되받음. 원문に 없는 저를은 의미상 가능하나 확정 주어로 보충하지 않음.'),
43:('{CAIT SITH}\n「하지만요, {CLOUD} 씨.\n 달리 방법이 없지 않습니까?」{NEW}\n「뭐, 믿어 보십쇼」\n    알았어……어쩔 수 없지\n    믿을 수 없어','능청스럽지만 절박한 신뢰 요청. 강제로 믿으라고 하거나 원문에 없는 단독 믿음·느낌표를 추가하지 않음. 선택지 두 개와 들여쓰기 보존.'),
44:('{CAIT SITH}\n「좋습니다!\n 그럼, 제게 맡겨 주십쇼!」','관서어의 장단을 한국어에서는 경쾌한 직업적 존대로 살림. 정식 캐트시 맡겨 주십쇼류 어휘 참고, 같은 문구 전문 채택은 아님.'),
45:('{CAIT SITH}\n「{CLOUD} 씨.\n 고집도, 참 세시네요〜」','거절 뒤 캐트시의 가벼운 타박. 원문 쉼표와 늘임 유지.'),
46:('{CAIT SITH}\n「여러분, 어서 밖으로!」{NEW}\n「안전한 곳까지\n 함께 가겠습니다」','함께 피할 때의 경로. 이 줄을 출구에서 기다리는47과 섞지 않음.'),
47:('{CAIT SITH}\n「그럼, 여러분\n 어서 탈출해 주십쇼!」{NEW}\n「출구에서\n 기다릴 테니까요!」','출구에서 만나자는 별도 경로. 앞 탈출 요청에 이유로 이어지는 から를 살려 두 문장의 같은 종결을 피함.'),
48:('{CAIT SITH}\n「{CLOUD} 씨, 믿어 줘〜요」\n    으〜음, 어쩔 수 없네\n    역시 믿을 수 없어','두 번째 신뢰 요청의 늘어진 어미와 선택지 う〜ん의 늘임을 각각 유지. 달래듯 부탁하는 해요체를 다른 존대와 자연스럽게 섞음.'),
49:('{CAIT SITH}\n「이거구나!」','장치를 찾은 반응. 현재의 자연스러운 혼잣말 유지.'),
50:('{CAIT SITH}\n「고대종 양반들\n 이런 장치를\n 용케도 만드셨네요〜」','古代種さんたち와 만들었다는 はった의 높임을 한국어 존대로 살림. 비꼬는 감탄과 늘임 유지.'),
51:('{CAIT SITH}\n「저도, 이 별을 지킬 겁니다!\n 왠지, 쑥스럽네요……」','ボクも의 나도와 별을 지키는 일에 참여한다는 의지. 멋진 희생 연설로 일괄 격상하지 않고 쑥스러워하는 유머 유지.'),
52:('{CAIT SITH}\n「이렇게 똑같은 몸을 한 녀석은\n 아주 많이 있지만\n 저는, 저 하나뿐이거든요!」','같은 몸이 여럿이라는 말과 개별적인 자신은 하나라는 주장을 한 문장에서 대조. 생물학적 영혼 보유나 백업 불가능을 해설로 확정하지 않고 인물의 자기 주장으로 유지. この의 지시는 앞 몸을 한 녀석들과의 대조에서 드러냄.'),
53:('{CAIT SITH}\n「새로운 {CAIT SITH}가\n 동료가 돼도\n 저를 잊지 마세요」','현재의 자연스러운 문구 유지. 새 기체가 와도 이번 자기를 기억해 달라는 관계의 호소로 읽고 같은 몸이면 같은 주체라고 평준화하지 않음.'),
54:('{CAIT SITH}\n「그럼, 갑니다!\n 꼭, 이 별을 구해 주십쇼〜!!」','원작 ほんな行きますわ/しっかりこの星すくうんやで와 Rebirth ほなみんな/しっかり星を救うんやで는 실제 낱말·조사가 다르므로 통째로 정식 문구를 복사하지 않음. 핵심 어휘 구해 주십쇼는 참고하고, 떠나는 말·この와 늘임·두 느낌표를 원작대로 유지.'),
55:('{CLOUD}\n「무슨 말이야?」','신전 자체가 흑 마테리아라는 소식을 듣고 뜻을 묻는 현재의 자연스러운 말투.'),
56:('{AERITH}\n「그러니까, 이 커다란 건물 자체가\n 흑 마테리아, 라는 거야」','남에게 들은 내용을 다시 풀어 주는 에어리스. 원문 黒マテリア、なんだって의 쉼표를 휴지로 유지하고 직접 지식과 전언을 구별.'),
57:('{CLOUD}\n「이, 커다란 신전이?\n 이게 흑 마테리아!?」{NEW}\n「그렇다면, 아무도 가지고 나갈 수 없겠군」','驚き의 この、와 대상을 믿지 못하는 두 질문. 마지막은 아직 방법을 듣기 전의 추측이며 사실 확정으로 서술하지 않음.'),
58:('{AERITH}\n「으〜음, 좀 복잡하네.\n 여기 있는 건 신전의 모형이야」{NEW}\n「이 모형에는, 장치가 있어서\n 퍼즐을 풀어 나가면\n 모형이 점점 작아진대」{NEW}\n「모형이, 작아지면, 신전 자체도 작아져.\n 점점, 접혀 들어가다가, 마지막에는\n 손바닥에 올라갈 정도로 작아지는 거야」','모형과 실제 신전이 함께 작아지는 인과·전언과 단계 설명 유지. 원문 여러 쉼표·늘임·세 페이지·모든 줄 전환을 보존. 화면 폭을 위해 조사를 줄이지 않음.'),
59:('{CLOUD}\n「즉, 이 모형의 퍼즐을 풀면\n 흑 마테리아가 작아져서\n 가지고 나갈 수 있게 된다는 거지?」','앞 설명을 확인하는 요약. 이 모형의 퍼즐이라는 수식과 가능해지는 결과를 보존.'),
60:('{AERITH}\n「맞아, 하지만……」{NEW}\n「퍼즐을 푸는 건, 이곳에서만\n 할 수 있어」{NEW}\n「그러니까, 퍼즐을 풀면, 그 사람은\n 이 신전, 아니, 흑 마테리아 자체에\n 짓눌려 버리는 거야」','이곳에서만 풀 수 있음→푸는 사람이 압사한다는 조건·인과를 복원. 신전이라 부르다 흑 마테리아 자체라고 정정하는 호흡 유지.'),
61:('{CLOUD}\n「그렇군……\n 위험한 마법을 쉽게 가지고 나가지 못하게 하려는\n 고대종의 지혜인가……」','持ち出させないため라는 목적과 知恵를 명시. 누가 위험한 마법인지 새 주어를 더하지 않고 신전 장치의 설계 의도를 추론하는 반문 유지.')}
for i,(t,n)in B.items():add(m,i,t,n)
expected={(m,i)for m in maps for i in sel[m]};assert set(P)==expected and len(P)==149
# Preserve all raw dialogue, references, and current disc variants independently of proposals.
R=[];refbase=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스')
for ed in ['Remake','Rebirth']:
 with(refbase/f'{ed}.csv').open(encoding='utf-8-sig',newline='')as f:
  for r in csv.DictReader(f):r['edition']=ed;R.append(r)
assert len(R)==52190
refids=['$menu_Loading_Character_Tseng_Title','$name_tsu','$TEMPL_BOS_21_1100_2500_00_eln','$CHADL_QST_04_1700_0200_00_eln','$C2110_MAIN_1600_1600_00_eln','$Item_M_SUM_005','$C3010_MAIN_2600_0900_00_ntk','$C3340_MAIN_0500_0100_00_set','$C3340_MAIN_0500_0110_00_set','$C3340_MAIN_1200_1500_00_cat','$C3340_MAIN_1200_1800_00_cat','$C3340_MAIN_1700_0300_00_cat','$C3340_MAIN_1900_0300_00_cat','$C3510_MAIN_2100_0800_00_cat','$ev_sbil0_4015_0010_sep_0','$C1910_MAIN_7800_0110_00_sep','$C1910_MAIN_7900_0100_00_sep','$C1910_MAIN_7900_0700_00_sep','$menu_Loading_Tips_Avalanche_Text','$C2910_MAIN_2200_1800_00_bgh']
refs=[r for r in R if r['id']in refids and r['kr_text']and r['kr_text']!=r['id']]
assert {r['id']for r in refs}==set(refids)
# Script identity for unnamed utterances and repeated scene alternatives is evidence, not a speaker assertion.
T=[L(f'ancients-temple-event-scripts-disc{d}-152.json')for d in (1,2,3)]
rows=[];variants=[];hexonly=[];askcalls=[];unmapped=[];rawexact=[];stats=Counter()
tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t.replace('{NEW}\n','{NEW}'))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
for m in maps:
 for i in sel[m]:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko=P[m,i]
  for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1,(m,i,k)
  if len({v['korean']for v in by.values()})>1:variants.append([m,i])
  elif len({v['patched_hex']for v in by.values()})>1:hexonly.append([m,i])
  if any(v['unmapped_korean_glyphs']for v in by.values()):unmapped.append([m,i])
  checks=[]
  assert tokens(jp)==tokens(ko),(m,i,'tokens',tokens(jp),tokens(ko))
  if (m,i)==('KURO_9.DAT',15):assert jp.count('・')==ko.count('·')+1==4 and punct(jp)==punct(ko)[:4]+['·']+punct(ko)[4:]
  else:assert punct(jp)==punct(ko),(m,i,'punct',punct(jp),punct(ko))
  assert literal(jp)==literal(ko),(m,i,'English',literal(jp),literal(ko))
  assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'digits')
  assert jp.count('〜')==ko.count('〜'),(m,i,'wave')
  for fn in [lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
   pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in[jp,ko]];start,end=raw[4:6];n=end-start+1;assert len(pg[0])-n==start
   assert [len(s)-len(s.lstrip(' '))for s in pg[0][-n:]]==[len(s)-len(s.lstrip(' '))for s in pg[1][-n:]]
   askcalls.append({'field':m,'id':i,**ask})
  for q in R:
   if not q['kr_text']or q['kr_text']==q['id']:continue
   candidates=[jp]+re.findall('「([^「」]*)」',jp)
   if q['jp_text']in candidates:rawexact.append({'field':m,'id':i,'whole_raw_equal':q['jp_text']==jp,'reference':q})
  held=(m,i)in [('KURO_9.DAT',10),('KURO_9.DAT',15)]
  if held:checks.append('최종 문구 보류: 화자/해독 부호 판단은 notes와 evidence의 대안·원본 근거를 함께 검토.')
  if [m,i]in variants:checks.append('현재 한글 문구 디스크 변이. current_by_disc와hex·창·참조를 모두 보존.')
  if [m,i]in hexonly:checks.append('현재 한글은 같지만 디스크별hex가 다름. 바이트 변이를 지우지 않음.')
  if r['korean']=='':checks.append('현재 추출 표시가 비어 있어도 원본 직접참조가 있음. 실제 화면 누락을 관찰한 것은 아님.')
  rr=[]
  if m=='KURO_8.DAT'and i in [4,6]:rr=[q for q in refs if q['id']in ['$TEMPL_BOS_21_1100_2500_00_eln','$CHADL_QST_04_1700_0200_00_eln','$name_tsu']]
  elif m=='KURO_8.DAT'and i==32:rr=[q for q in refs if q['id']in ['$ev_sbil0_4015_0010_sep_0','$C1910_MAIN_7800_0110_00_sep','$C1910_MAIN_7900_0100_00_sep']]
  elif m=='KURO_82.DAT'and i==44:rr=[q for q in refs if q['id']=='$Item_M_SUM_005']
  elif '흑 마테리아'in ko:rr=[q for q in refs if q['id']=='$C3010_MAIN_2600_0900_00_ntk']
  elif '메테오'in ko:rr=[q for q in refs if q['id']=='$C3340_MAIN_0500_0100_00_set']
  elif '정신 에너지'in ko:rr=[q for q in refs if q['id']=='$C2910_MAIN_2200_1800_00_bgh']
  elif m=='KURO_9.DAT'and i in[40,43,44,46,47,51,52,53,54]:rr=[q for q in refs if q['id']in ['$C3340_MAIN_1200_1500_00_cat','$C3340_MAIN_1200_1800_00_cat','$C3340_MAIN_1700_0300_00_cat','$C3510_MAIN_2100_0800_00_cat']]
  stats['keep'if ko==r['korean']else'edit']+=1
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':N[m,i],'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':rr,'status':'draft-provisional'if held else'draft','final_wording_held':held,'apply':False})
# Read-only font metrics; estimates do not prove proposed glyph encoding is implemented.
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
helper=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(helper[helper.index('font=read_glyph_source'):helper.index('load=lambda n:')])
warns=[]
for r in rows:
 by={str(d+1):next(x for x in D[d][r['field']]if x['string_id']==r['string_id'])for d in range(3)}
 wins=[win['width']for v in by.values()for win in v['patched_windows']]or[win[1][2]for v in by.values()for win in v['reference_windows']if win]
 win=min(wins,default=320);px=width(r['text']);cur=width(by['1']['korean'])
 if px>win or(r['text']!=by['1']['korean']and px>win-16):
  warns.append({'field':r['field'],'string_id':r['string_id'],'proposed_px':px,'minimum_current_window_px':win,'current_disc1_px':cur,'over':px>win})
  r['checks'].append(f'기본 이름 글꼴 추정 {px}px / 세 디스크 최소 현행 창 {win}px. 조사·공식 어휘·반복을 줄이지 않고 폭 검수 필요.')
# Same raw source and bytes across these two representations must retain one Korean draft.
index={(r['field'],r['string_id']):r for r in rows};pairs=[]
for i,j in copy_ids.items():
 a=index['KURO_82.DAT',i];b=index['KURO_8.DAT',j]
 assert a['japanese']==b['japanese']and a['japanese_hex']==b['japanese_hex']and a['text']==b['text'];pairs.append({'KURO_8':j,'KURO_82':i,'JP_hex_KO_same':True})
# Separate acquisition from ordinary character mentions.
assert index['KURO_82.DAT',44]['text']=='『바하무트』 마테리아를 손에 넣었다!'
assert index['KURO_82.DAT',45]['text']=='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'
checks={'selected_rows':149,'stats':dict(stats),'source_full_text_read149':True,'current_all3_full_text_read149':True,'original_JP_hex_refs_all3_equal':True,'current_text_variants':variants,'current_same_decoded_hex_variants':hexonly,'current_unmapped_glyphs':unmapped,'source_controls_names_newlines_pages':True,'punctuation_preserved_except_KURO9_15_language_syllable_conversion':True,'original_English_numbers_spaces_waves_preserved':True,'ASK_rows':sum(bool(r['ask'])for r in rows),'ASK_calls':askcalls,'acquisition_rows':1,'raw_exact_candidates':rawexact,'raw_exact_count':len(rawexact),'raw_whole_exact_count':sum(r['whole_raw_equal']for r in rawexact),'same_event_full_transplants':0,'normalization_as_sole_match_proof':False,'official_reference_rows':len(refs),'source_identical_pairs_8_82':pairs,'width_warnings':warns,'held_final_wording':[{'field':r['field'],'string_id':r['string_id']}for r in rows if r['final_wording_held']],'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True,'apply':False}
evidence={'selection':sel,'reference_table_rows':{'Remake':29868,'Rebirth':22322},'official_rows':refs,'checks':checks,'unnamed_KURO8_18':{'source':index['KURO_8.DAT',18]['japanese'],'refs':index['KURO_8.DAT',18]['original_references'],'decision':'連続するセフィロス発話とcefi2/3による強い根拠。ただし名前ヘッダは原文通り追加しない。'},'unnamed_KURO9_10':{'source':index['KURO_9.DAT',10]['japanese'],'refs':index['KURO_9.DAT',10]['original_references'],'speaker':'未確定','related_original':'JTEMPLB/25 さあ、目をさませ! (別分身152がAD2/3 MES0x0748を確認)','decision':'깨어나라を共通案とし、Aerithしっかりとは区別。モデル/音声/実画面未確認。'},'syllable_KURO9_15':{'source':index['KURO_9.DAT',15]['japanese'],'primary_proposal':index['KURO_9.DAT',15]['text'],'unaltered_punctuation_alternative':'{AERITH}\n「……크·로·마……테·리·아」','source_middle_dots':4,'primary_middle_dots':3,'parent_decision':'흑 마테리아의 뜻을 해독하는 기능을 우선.クロ2음절→흑1음절의 언어변환을 명시, 가짜 자모 표기 금지. 최종 문구는 보류.'},'Cait54_modern_comparison':{'original':index['KURO_9.DAT',54]['japanese'],'modern':next(q for q in refs if q['id']=='$C3340_MAIN_1700_0300_00_cat'),'difference':'ほんな→ほな/行きますわ→みんな/この星すくう→星を救う、原作の〜!!追加。句読点だけの差ではない。','usage':'같은 희생/탈출 연결점과 정식 어휘·말투만 참고, 전문 이식0.'},'Cait_personhood':{'source_ids':['KURO_9.DAT/40','KURO_9.DAT/51','KURO_9.DAT/52','KURO_9.DAT/53','KURO_82.DAT/47~50'],'interpretation':'자신의 인공 몸과 다른 동일 몸의 존재를 인정하면서 이 자기를 기억해 달라고 주장한다. 몸의 교체=관계/기억의 무가치로 결론내리지 않으며 영혼·백업 방식도 확정하지 않는다.'},'official_web_sources':[{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/caitsith.html','finding':'정식 현대판은 고양이형 인형 점술 로봇·경쾌한 말솜씨·신라 정보망으로 소개. 원작 기체의 의식/영혼 문제를 확정하는 근거는 아님.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/sephiroth.html','finding':'현대판도 별의 지배와 클라우드를 농락하는 적으로 소개. 원작의 구체적 신/메테오 기획은 여기149개 직접 원문으로 확인.'}],'runtime_checked':False,'apply':False,'no_build_or_execution':True}
# Replace report prose with Korean; quoted Japanese source remains untouched.
evidence['unnamed_KURO8_18']['decision']='이어지는 세피로스 발화와 cefi2/3가 강한 근거. 원문대로 이름 헤더는 추가하지 않음.'
evidence['unnamed_KURO9_10'].update(speaker='미확정',related_original='JTEMPLB/25 さあ、目をさませ! (152 분신이 AD2/3 MES0x0748 확인)',decision='깨어나라를 공통 잠정안으로 두며 에어리스의 しっかり와 구별. 모델·음성·실제 화면 미확인.')
evidence['Cait54_modern_comparison']['difference']='ほんな→ほな, 行きますわ→みんな, この星すくう→星を救う, 원작의 〜!!가 추가. 문장부호만의 차이가 아님.'
for suffix,obj in [('suggestions.json',rows),('checks.json',checks),('evidence.json',evidence)]:
 path=w/(prefix+suffix);assert path.name.startswith(prefix);path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('SAVED149',dict(stats),'currenttextvariants',len(variants),'hexonly',hexonly,'asks',len(askcalls),'refs',len(refs),'exact',len(rawexact),'width',len(warns),'over',sum(x['over']for x in warns),'samepairs',len(pairs),'held',checks['held_final_wording'])
