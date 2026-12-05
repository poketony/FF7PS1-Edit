from pathlib import Path
import json,csv,re,copy,sys
from hashlib import sha256
from collections import Counter
w=Path('work');prefix='parallel-162-icicle-village-'
L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):
 assert n.startswith(prefix);(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(f'events-extraction-icicle-gast-disc{d}.json')for d in(1,2,3)];all_scope=L('icicle-gast-scope-162.json')['maps'];names=['SNOW.DAT','SNMIN1.DAT','SNMIN2.DAT','SNW_W.DAT'];scope={m:all_scope[m]for m in names};assert sum(map(len,scope.values()))==83
cache_names=[f'{kind}{d}{end}'for kind,end in[('events-extraction-icicle-gast-disc','.json'),('icicle-gast-topology-disc','-162.json'),('icicle-gast-event-scripts-disc','-162.json')]for d in(1,2,3)];hashes={n:sha256((w/n).read_bytes()).hexdigest()for n in cache_names}
P={
'SNOW.DAT':{
0:('아이시클 로지','같은 지명의 정식 한국어 직접 근거를 두 CSV와 공식 공개 자료에서 확보하지 못해 현행을 잠정 유지.'),
1:('{CLOUD}\n「이 앞에는, 뭐가 있지?」','클라우드가 앞길을 묻는 짧은 질문. 원문의 쉼을 복원하고 이 앞의 방향을 유지.'),
2:('{CLOUD}\n「보스……청 말이야?\n 그건 우리 짓이 아니야.\n 세피로스가, 한 짓이지」','보스가 청인지 확인하고 행위자를 정정. やった를 죽였다고 확정하지 않으며 원작 JTMPIN1/15의 아직 살아 있다는 발화와 모순되는 사망 해설을 보태지 않음.'),
3:('{CLOUD}\n「거짓말을 하는 게 아니야……\n 세피로스라고」','거짓말을 부인하고 세피로스를 다시 지목하는 클라우드. 같은 사실을 증명했다는 해설이나 공격성을 덧붙이지 않음.'),
4:('{CLOUD}\n「난감하네……」','まいったなの 난처함은 현행이 자연스러워 유지.'),
6:('이리나\n「찾았다, 서둘러!!」','상대를 발견한 뒤 동료를 재촉하는 이리나. 쉼표와 느낌표 둘을 복원하며 정식 이름 적용.'),
7:('이리나\n「{CLOUD}……하아, 하아」{NEW}\n「여기서 더는 못 지나가!」','달려와 숨을 고른 뒤 길을 막는 두 호흡. 생략된 목소리나 사망 확정 설명을 넣지 않고 거친 반말 유지.'),
8:('이리나\n「비·밀·이야」{NEW}\n「그런 건, 아무래도 좋아!\n 감히 내 보스한테\n 그런 짓을 하다니!」','ヒ・ミ・ツ의 장난스러운 세 덩어리를 비·밀·이야로 살려 가운데점 둘을 보존. 곧바로 보스 일을 추궁하는 감정 전환을 유지하고 보스를 현대판 주임으로 자동 교체하지 않음.'),
9:('이리나\n「아니, 속아 넘어갈 줄 알고」','속을 줄 아느냐는 강한 부정을 한국어의 짧은 반박으로 옮김. 적에게까지 존대를 붙이지 않고 원문에 없는 물음표는 넣지 않음.'),
10:('이리나\n「아무리, 시치미를 떼도 소용없어.\n 절대로, 용서 못 해!!」','시치미를 떼도 소용없다는 말과 용서하지 못한다는 감정의 강세를 구별. 부정문의 절대로와 두 느낌표 유지.'),
11:('이리나\n「말로 해도 소용없다면\n 몸으로 알아듣게 해 주지!」','体に聞いてもらう의 거친 위협을 한국어로 자연스럽게 살림. 주먹으로 몸을 가르친다는 기능이 드러나되 원문에 없는 부상 설명은 보태지 않음.'),
12:('이리나\n「아니, 나 1명이면 충분해!\n 내 펀치는 피할 수 없을걸」','자신만으로 충분하다는 신입의 과신. 원래 숫자1을 남기고 펀치를 회피할 수 없다는 확신을 약화하지 않음.'),
14:('이리나\n「왜?\n 일부러, 안 피했어……」','피하지 않은 행동을 보고 당황하는 이리나. 이름 없는 화자 추정이 아니라 원문 이리나 헤더와 irena의 MES에 근거하며 쉼표를 복원.'),
15:('이리나\n「어차피, 저 대빙하를\n 넘을 수 있을 리가 없어」{NEW}\n「아무 집에나\n 처넣어 둬!」','빙하를 넘지 못하리라는 이리나의 판단과 부하에게 내리는 거친 명령. ほうりこむ의 무심하고 거친 취급을 순한 보관 명령으로 낮추지 않음. 대빙하는 잠정 지명.'),
16:('「네!!」','짧은 복창과 원래 느낌표 둘 유지. 독립 화자 이름을 새로 붙이지 않음.'),
17:('「저희가, 이 녀석을!」','명령을 받는 쪽의 자칭과 미완의 행동 목적어. 원문 쉼과 이름 없는 형식을 유지.'),
18:('「예? 네……」','되묻고 응답하는 두 단계와 원래 물음·침묵 유지.'),
19:('「이 마을은, 당분간 폐쇄다!」\n   (순순히, 따른다)\n   (이 녀석을 날려 버린다)','마을 폐쇄 선언과 선택지의 복종/공격 의도를 구별. 각 선택지 앞 세 칸과 괄호·쉼표를 원문대로 복원. sinrah1/2/3의 같은 ASK 세 호출은 같은 문구를 공유.'),
20:('「나쁘게 생각하지 마, 이것도 일이니까」','악감정으로 여기지 말라는 병사의 자기 해명. 원망 마처럼 말을 불필요하게 줄이지 않고 일이라는 이유로 끝냄.'),
21:('「그만둬, 아이들이 있잖아!」','아이들이 있다는 이유로 행동을 말리는 말. 원문의 쉼표와 느낌표를 보존하며 누가 옳다는 해설은 덧붙이지 않음.'),
22:('「으〜음……\n 너와는, 상관없는 일이지만\n 여기보다 더 북쪽에서\n 뭔가 시작될 모양이야」{NEW}\n「본사에서 사장님도 오셔.\n 혼란을 피하려는 거야.\n 좀 참아 주겠어?」','북쪽에서의 일과 사장 방문을 봉쇄 이유로 내세우는 설명. らしい의 전언과 사장에 대한 회사원의 높임을 유지하고 혼란 방지라는 이유를 누락하지 않음.'),
23:('「이, 이리나 씨!?」','이름 첫소리를 더듬는 호명과 さん을 씨로 보존. 물음/느낌표 순서 복원. cloud/8의 MES 호출이 확인되지만 호출 엔트리만으로 실제 목소리 주체를 확정하지 않음.'),
25:('「안 돼 안 돼!!\n 이 앞은, 무척 가파른 내리막이야」','ダメダメ는 의도적인 부정 반복이므로 한 번으로 줄이지 않음. 길의 가파름과 두 느낌표 유지.'),
26:('「위험하니까, 들어가지 마!」\n    그래도 간다\n    친절히 알려 줘서, 고마워','경고와 그럼에도 가겠다는 선택/친절에 감사하는 선택을 구별. 선택지 네 칸과 두 쉼을 보존하고 감사의 목적을 한국어에서 자연스럽게 풀어냄.'),
27:('「뭐야, 기껏 친절하게 알려 줬더니……」{NEW}\n「뭐, 뭐야 저쪽 녀석들은?\n 심상치 않은데!」','친절을 무시당한 불만에서 저쪽 사람들을 보고 겁먹는 반응으로 전환. 첫 문장의 미완과 두 번째의 말더듬을 보존하며 새 인물 이름은 넣지 않음.'),
28:('「아니야 아니야.\n 당연히 할 일을 했을 뿐이지」','감사를 겸손하게 사양하는 いやいや의 가벼운 반복과 당연한 일을 했을 뿐이라는 말. 인사말을 장황한 해설로 만들지 않음.'),
29:('「좋아, 한가하니까\n 스노보드 타는 법을\n 가르쳐 줄까?」\n   부탁해 볼까\n   관심 없어','한가해서 가르쳐 주겠다는 제안과 たのもうかな의 가벼운 망설임을 살림. 클라우드의 興味ないね는 정식판에도 쓰는 관심 없어 어휘를 참고하되 같은 사건의 이식이라고 하지 않음.'),
30:('「한 번 더 설명해 줄까?」\n   부탁할게\n   사양할게','재설명 제안과 부탁/사양 선택을 유지. たのむ는29의 たのもうかな와 말끝이 다름을 구별.'),
31:('「재미없는 녀석이네!」','つまんねぇヤツ의 장난 섞인 핀잔을 편한 남성 구어로 옮김.'),
32:('「아까는, 도망쳐 버렸네……\n 뭔가 심상치 않아 보였거든」','도망간 일을 민망하게 꺼내고 위태로워 보였다는 이유를 이음. 현재에 추가된 말줄임 뒤 마침표를 제거하고 원래 쉼을 복원.'),
33:('「그보다, 저쪽 비탈을 내려가려면\n 스노보드 같은 게 없이는 무리야.\n 타는 법을 가르쳐 줄까?」\n   부탁해 볼까\n   관심 없어','그래도 앞길을 가려면 보드 같은 수단이 필요하다는 설명. 원문 それより와 でもなければ를 살리고29와 같은 선택 문구는 같게 유지.'),
34:('「말이 안 통하네……\n 다쳐도 난 모른다」','말을 듣지 않는 상대에게 하는 퉁명스러운 경고. 자연스러운 현행 어휘를 유지하고 원문에 없는 말줄임 뒤 마침표만 덜어 냄.'),
35:('「뭐야 저 녀석들은?\n 신라치고는 약하던데」','상대의 정체를 되묻고 신라라는 점에 비해 약했다고 평가하는 주민. 원문에 없는 물음표나 직급·부대 이름은 넣지 않음.'),
36:('「안 된다고 했잖아!」','이미 한 경고를 되풀이하는 자연스러운 현재 표현 유지.'),
37:('「스노보드와 지도가 없으면\n 분명, 더 가다가는\n 쓰러지고 말 거야!!」','きっと의 확신형 경고를 현재의 죽을지도 몰라라는 가능성으로 약화하지 않음. 行き倒れ는 길을 가다 쓰러지는 뜻으로 옮기며 이 문구만으로 실제 사망을 확정하지 않음.'),
38:('「조심해!」','짧은 배웅 경고는 현행 유지.'),
39:('「이 앞은, 무척 가파른 내리막이야.\n 가면 안 돼」','가파른 지형 설명과 진입 제지를 유지하고 원래 쉼·마침표 복원.'),
40:('「북쪽 끝의 크레이터에\n 배리어가, 펼쳐져 있어!\n 이 앞으로는, 가지 않는 게 좋아」','크레이터에 설치된 배리어와 접근을 말리는 권고. 크레이터를 다른 원작 지명으로 바꾸지 않고 張られている의 펼쳐져 있음을 살림. 배리어는 정식 어휘 참고.'),
41:('「무척, 눈부신 빛이\n 크레이터의 배리어를 뚫어 버렸어!\n 대체, 무슨 일이 벌어지고 있는 거야!?」','빛이 배리어를 뚫었다는 목격과 무슨 일인지 묻는 놀람을 구별. 광선이 어디에서 나왔는지 원문에 없는 방향은 보태지 않음.'),
42:('「이 마을에 이사 와서\n 바로, 검은 망토를 두른 남자가\n 북쪽으로 가는 걸 봤어」{NEW}\n「왠지, 새하얀 눈밭에서\n 검은 망토가 움직이는 게\n 섬뜩하더라」','이사 직후의 목격과 흰 눈/검은 망토의 대비를 남김. 그 남자의 이름이나 정체를 확정하지 않고 주민의 섬뜩한 감상으로 옮김.'),
43:('「썰매는, 재밌어」','소리 내어 말하는 아이의 짧은 즐거움. 문맥에 없는 완성품 이름은 추가하지 않음.'),
44:('「저기, 아저씨들은 누〜구야?」','아이의 늘인 누구와 호기심을 복원. 아저씨들이 누구인지 원문에 없는 이름으로 확정하지 않음.'),
45:('「다음엔 스노보드에\n 도전할 거야!」','줄여 말한 スノボー도 같은 보드다. 다음 놀이에 도전하는 아이의 현재 말투 유지.'),
46:('「다음에는, 더 큰 걸 만들 거야」','다음에 더 큰 것을 만들겠다는 말. 원문에서 이름을 말하지 않은 물건을 눈사람 등으로 특정하지 않음.'),
47:('「배리어가 뭐〜야?\n 산꼭대기의 빛 말이야?」','새로 들은 배리어가 무엇인지 묻는 아이의 쉬운 말과 늘임. 산꼭대기 빛과 같냐는 질문을 사실 설명으로 바꾸지 않음.'),
48:('「안쓰러운 목소리가\n 점점 커지고 있어!」{NEW}\n「산님이 울고 있는 거야, 분명.\n 어딘가, 다친 걸까?」','かわいそうな声를 아이가 안쓰럽게 듣는 목소리로 옮김. お山さん은 아이의 친근한 의인화로 산님이라 했으며 신격·종교 설정으로 확정하지 않음. 우는 산이 다쳤는지 묻는 추측을 유지.'),
49:('「거의 다 됐어!」','もうすぐ完成의 자연스러운 현재 감탄 유지.'),
50:('「산꼭대기에\n 배리어가 펼쳐져 있대」','張られている와 전언 だって를 둘 다 살림. 직접 확인한 사실이라고 승격하지 않음.'),
51:('「배리어가 사라지니까\n 산 너머에서\n 비명이 들려와……」','사라진 배리어 뒤 들리는 비명을 설명하는 현재의 자연스러운 표현 유지. 비명의 주체를 새로 확정하지 않음.'),
52:('  펀치를 피해라!\n    【방향키 위】\n【방향키 왼쪽】 【방향키 오른쪽】{RED}','펀치 회피 안내의 방향키 세 명칭·처음 두 칸/다음 네 칸·색 코드를 원문대로 복원. D2·3 현재의 끝 RED 누락은 별도 보존하며 실제 구동 오류라고 단정하지 않음.'),
53:('{YELLOW}【방향키 위】{WHITE} 멈췄을 때 땅을 박찬다\n{YELLOW}【방향키 왼쪽】{WHITE} 왼쪽으로 이동\n{YELLOW}【방향키 오른쪽】{WHITE} 오른쪽으로 이동','정지 상태의 발 구르기와 좌우 이동을 구별. 보드의 실제 추진 동작에 맞게 땅을 박찬다로 옮기며 원래 세 색상 쌍·줄을 보존.'),
54:('{YELLOW}【방향키 아래】{WHITE}  브레이크\n☐버튼  브레이크\n✕버튼  점프','같은 브레이크 두 조작과 점프를 구별. 원래 버튼 기호·WHITE 뒤와 버튼 뒤 두 칸·행 수를 유지.'),
55:('{YELLOW}【방향키 왼쪽+R1버튼】{WHITE}  보드의 날을 세운다\n{YELLOW}【방향키 오른쪽+R1버튼】{WHITE}  보드의 날을 세운다','R1버튼을 누르며 좌우 방향으로 에지를 쓰는 안내. 원래 영어 R1/덧셈 기호/버튼이라는 말·두 칸·색상 코드와 의도된 같은 안내 반복을 모두 유지.')},
'SNMIN1.DAT':{
0:('민가','원문 표제와 자연스러운 현재 표현 유지.'),
1:('「스노보드를 타고 놀다가\n 다치고 말아서\n 한동안 밖에 못 나가……훌쩍」','다쳐서 나갈 수 없는 아이의 사정과 훌쩍임. 현재 두 번째 줄의 임의 마침표를 덜고 부상→외출 불가의 이유를 이음.'),
2:('「형한테\n 스노보드를 줄게」','형에게 보드를 주는 아이의 친근한 말. 원문 おにいちゃん을 다른 성별 호칭으로 고치지 않으며 원문에 없는 내는 덜어 냄.'),
3:('「…훌쩍, 훌쩍」','한 점 말줄임과 같은 훌쩍임 두 번·쉼표 유지.'),
4:('「잘 타게 되면 가르쳐 줘」','上手になったら教えてね는 상달하면 가르쳐 달라는 요청으로 읽음. 어머니7의 私にも教えてね가 교습 부탁을 뒷받침하지만 알려 달라는 읽기도 있어 근거와 대안을 보류 기록.'),
5:('「스노보드…\n 잘 타고 싶었는데…」','아쉬움을 말하는 아이의 자연스러운 현재 어휘를 유지하고 두 곳 모두 원래 한 점 말줄임으로 복원.'),
6:('「저 애도 참, 이사 오자마자\n 다치고 말았네요……」{NEW}\n「스노보드 같은 건\n 사 주는 게 아니었어요」','아이의 부상에 속상한 어머니. なんか의 부정적 거리를 살리고 사 주지 않았어야 했다는 후회를 자연스럽게 표현.'),
7:('「나한테도 가르쳐 줘요!\n 부탁할게요」','私にも/教えて를 나에게도 가르쳐 달라는 부탁으로 옮김. 아이4와의 어휘 연결을 지키고 알려 달라는 소식 요청으로만 좁히지 않음.'),
8:('「기온이 너무 내려가서\n 이제, 이 마을에서는 못 살 것 같아요」{NEW}\n「또, 이사를 가야 하는데……\n 그런데, 뭐부터 손을 대야 할까요?」','거주가 어려울 것이라는 가능성과 이사를 준비할 막막함. 원래 세 쉼·마지막 물음표를 복원하고 미래의 정착지를 단정하지 않음.'),
9:('「기온이 이렇게 내려간 건\n 북쪽 끝에 생긴 빛의 돔\n 때문이 틀림없어요……」{NEW}\n「여러분도 어서 이곳을 떠나\n {CYAN}【남쪽 섬 미딜】{WHITE}로라도\n 가는 게 좋을 것 같아요」','빛의 돔 때문이라고 믿는 인물의 판단과 남쪽 섬으로의 권유를 구별. 원작 미디ール의 직접 공식 KR 미확인으로 미딜 잠정 유지. 思う의 의견과 でも의 대안을 남기며 색상·지명·줄 유지.'),
10:('중요 아이템 『스노보드』를 손에 넣었다!','현재에 빠진 キーアイテム을 기존 중요 아이템 계열로 복원하고 획득 정본 유지. 같은 중요 아이템 정식 KR 전체명은 미확인.')},
'SNMIN2.DAT':{
0:('민가','동일 표제 동일 번역.'),
1:('「이 집 할아버지는\n 등산가래요」{NEW}\n「듣자 하니, 저 넓은 대빙하를\n 전부 돌아보셨다네요!」','등산가라는 전언과 넓은 빙하를 전부 돌았다는 이야기를 전하는 말. 실제 탐사 범위나 남편의 생사 등은 추가하지 않음.'),
2:('「할머니\n 불 가까이서 주무시면 안 돼요!」','원문에 없는 이름 뒤 쉼표를 덜고 불 가까이서 잠들지 말라는 손녀 쪽의 걱정을 유지.'),
3:('「할머니가, 감기 기운이 있으셔서\n 요즘 기운이 없으세요……」','노인의 감기 기운과 요즘의 기력 저하를 설명. 원래 쉼과 침묵을 살리고 새로운 병명은 넣지 않음.'),
4:('「나도 모르게, 몸이 노곤해져서 말이에요」','불 가까이서 자지 말라는 앞 말을 받아 편안해지다 잠든다는 노인의 해명. 원문 イイ気持ち를 단순 기분 개선보다 이 장면의 몸이 편안해지는 느낌으로 읽음.'),
5:('「우리 영감은\n 20년 전에 나간 뒤로\n 아직 돌아오질 않아요」{NEW}\n「지도에 엑스 표시가 있는\n 가이아의 절벽 기슭까지\n 갔을 텐데 말이죠」','남편이20년째 돌아오지 않았다는 말과 지도 표지로 짚는 목적지. 原文 行っているばず는 세 장이 같으며 はず로 보이는 독해는 추정임을 명시. ガイアの絶壁의 정식 KR 직접 근거 미확인 잠정안.'),
6:('「콜록콜록……이렇게 추우니, 이 마을에\n 60년을 산 나도 감기 기운이 있네요……」{NEW}\n「남쪽 섬에 의사 선생님이 계시다던데\n 이 마을에도 와 주지 않을까요……콜록콜록」','현재에서 빠진 이 추위라면이라는 이유를 복원.60년 거주자도 감기 기운이 있다는 말과 의사가 와 주기를 바라는 마음, 앞뒤 두 번씩의 기침을 유지. 의사의 이름은 보충하지 않음.'),
7:('「북쪽 끝까지 무사히 가는 건\n 지도가 없으면 거의 불가능해」{NEW}\n「북쪽 끝으로 갈 생각이라면\n 벽에 붙어 있는 지도를 가져가」','원작 不可能に近い의 거의 불가능함을 단순히 힘들다로 낮추지 않음. 지도와 생환의 조건·벽의 지도 제공을 온전히 남김.'),
8:('「오, 실속도 잘 챙기네!\n 벌써 지도를 떼어 갔구나」','ちゃっかり는 자기 몫을 잘 챙기는 태도. 단순 몸의 빠르기로만 옮기지 않고 이미 지도를 챙긴 상대를 가볍게 놀리는 말투로 제안.'),
9:('「나는, 저 비탈에 스키로\n 도전해 볼 생각이야」','스키로 도전하겠다는 주민의 생각과 수단·쉼표를 보존.'),
10:('「기온이 이렇게 갑자기 내려간 건\n 처음이야……」{NEW}\n「북쪽 끝에 이상한 빛도 보이는데\n 이게 세상의 종말이라는 건가?」','갑작스러운 기온 하강과 이상한 빛 때문에 종말인지 묻는 불안. 사실로 확정하지 않고 현행에서 추가된 첫 줄 마침표를 덜어 냄.'),
11:('중요 아이템 『대빙하의 지도』를 손에 넣었다!','원래 중요 아이템 구분을 복원. 같은 지도 전체 명칭의 공식 KR 직접 자료는 미확인이라 잠정으로 두고 획득 정본 적용.'),
12:('   지도를 본다\n   지도를 가져간다','행동 목적어를 현재처럼 생략하지 않고 지도를 보기/취득하는 두 선택지를 복원. 각 세 칸 유지.'),
13:('『영웅의 약』을 손에 넣었다!','英雄の薬의 정식 전체 KR 직접 근거 미확인으로 자연스러운 현행 이름을 잠정 유지. 얻었다 대신 사용자 획득 정본.'),
14:('『백신』을 손에 넣었다!','ワクチン의 자연스러운 현재 뜻 번역 유지. 같은 원작 아이템의 정식 전체 KR 근거는 미확인이라 잠정 표기.')},
'SNW_W.DAT':{
0:('무기 상점','같은 표제·상점 용어를 이전75·77과 일치.'),
1:('무기 상점\n「뭘 골라야 할지 모를 만큼\n 좋은 물건이 가득하다네!」','目うつり는 좋은 물건이 많아 고르기 어려움. 원래 武器屋 헤더에 없는 주인을 덧붙이지 않고 이전75·77과 통일하며 노인의 ゾイ 말투는 하다네로 살림.'),
2:('무기 상점\n「웅얼웅얼……\n 오오, 잘 오셨구먼」','フガフガ는 입·코로 숨이 새며 불명료하게 말하는 뜻을 1차 사전에서 확인. 곧 인사하는 장면이라 드르렁이라는 코골이로 확정하지 않고 웅얼거림 잠정안. 치아 유무·장애는 추정하지 않음.'),
3:('「할아버지 일어나!\n 손님이야!!」','현재에서 누락된 일어나라는 깨움을 복원. 첫 느낌표 하나·다음 둘을 유지하고 이름 없는 원형 그대로 둠.')}
}
assert {m:set(v)for m,v in P.items()}=={m:set(v)for m,v in scope.items()}
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
old=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(old[old.index('font=read_glyph_source'):old.index('load=lambda n:')])
modern=[]
for edition in['Remake','Rebirth']:
 for num,r in enumerate(csv.DictReader((pipeline/'원본자료/리메이크-리버스'/f'{edition}.csv').open(encoding='utf-8-sig',newline='')),2):modern.append({'edition':edition,'csv_row':num,**r})
keys={'$name_tsu','$menu_Loading_Character_Tseng_Title','$C2110_MAIN_1600_1600_00_eln','$C2110_MAIN_1600_1610_00_eln','$C2110_MAIN_1600_1900_00_eln','$C2510_MAIN_1300_1500_00_eln','$C3320_MAIN_2800_0700_00_eln','$CHADL_QST_04_1700_0200_00_eln','$MYTHM_BOS_02_1100_4600_00_eln','$M_MAG_011_heal001'}
refs=[{k:r.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for r in modern if r['id']in keys or r['jp_text']=='興味ないね'and r['kr_text']]
assert keys<={r['id']for r in refs}
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
rows=[];stats=Counter();var=[];hexvar=[];warn=[];asklist=[];rawexact=[];readby={};scripts={}
fullscripts=L('icicle-gast-event-scripts-disc1-162.json')
for m in names:
 readby[m]={'stored_slots':len(D[0][m]),'selected_full_JP_current_all3_read_ids':scope[m],'unread_stored_source_ids':[r['string_id']for r in D[0][m]if r['string_id']not in scope[m]]}
 scripts[m]={'plot_condition_lines':[line for line in fullscripts[m].splitlines()if': if2 'in line],'selected_text_source_refs':{str(i):next(r for r in D[0][m]if r['string_id']==i)['original_references']for i in scope[m]}}
 for i in scope[m]:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,why=P[m][i]
  for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1
  assert tokens(jp)==tokens(ko),(m,i,'tokens');assert punct(jp)==punct(ko),(m,i,'punct',punct(jp),punct(ko));assert literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'english/number')
  assert jp.count('〜')==ko.count('〜'),(m,i,'wave')
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'space')
  checks=[]
  if len({v['korean']for v in by.values()})>1:var.append([m,i]);checks.append('현재 한글/제어가 디스크별로 달라 current_by_disc/hex에 보존. 실제 화면 오류를 본 확인은 아님.')
  elif len({v['patched_hex']for v in by.values()})>1:hexvar.append([m,i]);checks.append('현재 해독문은 같지만 원시 hex 디스크 차이 보존.')
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in[jp,ko]];st,en=raw[4:6];n=en-st+1;assert len(pg[0])-n==st,(m,i,'ask start')
   assert[len(s)-len(s.lstrip(' '))for s in pg[0][-n:]]==[len(s)-len(s.lstrip(' '))for s in pg[1][-n:]];asklist.append({'field':m,'string_id':i,**ask})
  winlist=[z['width']for v in by.values()for z in v['patched_windows']]or[z[1][2]for v in by.values()for z in v['reference_windows']if z];win=min(winlist,default=320);px=width(ko);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warn.append([m,i,px,win,cur]);checks.append(f'기본 이름 기준 추정 {px}px / 세 디스크 최소 현행 창 {win}px. 조사·문구·늘임 축약 없이 표시 폭 확인 필요.')
  closed=re.findall(r'「([^「」]*)」',jp);hit=[q for q in modern if q['kr_text']and q['jp_text']in[jp,*closed]]
  if hit:rawexact.append({'field':m,'string_id':i,'rows':[{k:q.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for q in hit]})
  official=[]
  if m=='SNOW.DAT':
   if i in[29,33]:official=[q for q in refs if q['jp_text']=='興味ないね']
   elif i==2:official=[q for q in refs if q['id']in['$name_tsu','$menu_Loading_Character_Tseng_Title']]
   elif i in[6,7,8,9,10,11,12,14,15,23]:official=[q for q in refs if q['id']in['$C2110_MAIN_1600_1600_00_eln','$C2510_MAIN_1300_1500_00_eln','$C3320_MAIN_2800_0700_00_eln']]
   elif i in[40,41,47,50,51]:official=[q for q in refs if q['id']=='$M_MAG_011_heal001']
  if(m,i)==('SNOW.DAT',4):why+=' Remake 동일 문구 행은 화자란이 비어 있는 다른 SLU5B 장면이라 야단났네를 같은 사건 정식 문구로 이식할 근거가 아님.'
  held=(m,i)in[('SNMIN1.DAT',4),('SNMIN2.DAT',5)]
  if held:checks.append('뜻/원문 독해에 남은 판단은 notes/evidence의 대안과 함께 본체 확인 뒤 확정.')
  if(m,i)==('SNW_W.DAT',2):checks.append('フガフガ는 웅얼거림으로 해석한 잠정안. 실제 음성·표정·게임 구동은 확인하지 않음.')
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':why,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':official,'status':'draft-provisional'if held else'draft','final_wording_held':held,'apply':False})
  stats['keep'if ko==r['korean']else'edit']+=1
  if'手にいれた!'in jp:assert'손에 넣었다!'in ko;stats['acquisition']+=1
assert len(rows)==83 and stats['acquisition']==4 and len(asklist)==8 and len({(r['field'],r['string_id'])for r in asklist})==6
assert var==[['SNOW.DAT',52]]and len(hexvar)==11
lookup={(r['field'],r['string_id']):r for r in rows};assert lookup['SNOW.DAT',8]['text'].count('·')==2 and lookup['SNOW.DAT',25]['text'].count('안 돼')==2
assert lookup['SNW_W.DAT',2]['text'].startswith('무기 상점\n「웅얼웅얼')and'드르렁'not in lookup['SNW_W.DAT',2]['text']
assert all(lookup['SNOW.DAT',i]['text'].split('\n')[-2:]==['   부탁해 볼까','   관심 없어']for i in[29,33])
assert lookup['SNMIN1.DAT',3]['text'].count('…')==1 and lookup['SNMIN1.DAT',5]['text'].count('…')==2
assert lookup['SNMIN2.DAT',5]['japanese'].count('ばず')==1 and all(str(v)in lookup['SNMIN2.DAT',i]['text']for i,v in[(5,20),(6,60)])
checks={'rows':83,'stats':dict(stats),'ask_rows':6,'ask_calls':8,'ask_evidence':asklist,'acquisition':4,'original_JP_hex_refs_all3_equal':True,'current_text_variants':var,'current_same_decoded_hex_variants':hexvar,'current_unmapped_glyphs':0,'source_controls_LF_NEW_names_colors_buttons_English_numbers_spaces_punctuation_waves_preserved':True,'double_spaces_in_board_hints_preserved':True,'Elena_secret_three_groups_two_middle_dots_preserved':True,'source25_double_no_repetition_preserved':True,'source14_non_dodge_not_reassigned_as_observed_play':True,'same_original_Cloud_choice29_33_same_KR':True,'child_teach4_vs_mother7_context_read':True,'source_SNMIN2_5_bazu_three_disc_literal_preserved':True,'source23_unlabeled_despite_cloud_entry':True,'weaponseller_fugafuga_not_asserted_as_snoring_or_toothlessness':True,'source_direct_all3_full_text_read83':True,'selected_four_map_stored_slots':sum(len(D[0][m])for m in names),'unread_selected_stored_slots':sum(len(D[0][m])-len(scope[m])for m in names),'width_warnings':warn,'width_over_count':sum(r[2]>r[3]for r in warn),'raw_whole_or_closed_exact_candidates':rawexact,'raw_exact_coordinate_count':len(rawexact),'raw_exact_candidate_rows':sum(len(r['rows'])for r in rawexact),'confirmed_same_event_full_transplants':0,'official_reference_rows_saved':len(refs),'final_wording_held':[['SNMIN1.DAT',4],['SNMIN2.DAT',5]],'source_cache_hashes':hashes,'source_cache_hashes_unchanged':all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in hashes.items()),'proposed_glyph_encoding_checked':False,'runtime_checked':False,'no_build_or_execution':True,'apply':False}
evidence={'selection':scope,'reference_table_rows':{'Remake':29868,'Rebirth':22322},'official_rows':refs,'source_script_evidence':scripts,'reading_by_map':readby,'other_assigned_maps_unread_by_this_clone':{m:{'stored_slots':len(D[0][m]),'active_ids':ids,'responsible_other_worker':163}for m,ids in all_scope.items()if m not in names},'literal_missing_term_counts':{t:sum(t in r['jp_text']and bool(r['kr_text'])for r in modern)for t in['アイシクルロッジ','大氷河','ガイアの絶壁','ミディール','英雄の薬','ワクチン','スノーボード']},'raw_exact_candidates':rawexact,'matching_method':'원시 전체 문자열·실제 닫힌 발화 본문을 그대로 비교. 검색 정규화는 일치 근거로 쓰지 않음. ASK 興味ないね는 원래 선택지 문구로 별도 확인하여 같은 캐릭터 시그니처 어휘로만 참고.','primary_sources':[{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/elena.html','finding':'현대판 신입 이리나가 청에게 인정받으려는 의욕을 설명하는 직접 자료. 원작 아이시클 사건·청의 사망을 입증하는 자료가 아님.'},{'url':'https://kotobank.jp/word/ふがふが-616787','publisher':'小学館 デジタル大辞泉 / 精選版 日本国語大辞典','finding':'입·코로 숨이 새며 발음이 불명료한 상태. 드르렁의 코골이로 고정하지 않을 어휘 근거. 실제 치아 유무·장애·녹음된 소리는 확인하지 않음.'}],'provisional_terms':['아이시클 로지','대빙하','가이아의 절벽','미딜','중요 아이템 스노보드','대빙하의 지도','영웅의 약','백신'],'semantic_holds':[{'field':'SNMIN1.DAT','string_id':4,'source':'上手になったら教えてね','proposal':'잘 타게 되면 가르쳐 줘','alternative':'잘 타게 되면 알려 줘','grounds':'어머니7 私にも教えてね가 교습 부탁 읽기를 뒷받침하나 소식을 알려 달라는 독해도 가능. 원문은 바꾸지 않음.'},{'field':'SNMIN2.DAT','string_id':5,'source':'行っているばず','proposal':'갔을 텐데','alternative':'원문 음가대로는 통상 문장이 불분명하여 별도 뜻 번역 없음','grounds':'세 디스크 같은 원문. はず를 염두에 둔 독해이나 오타라고 확정하지 않음.'}],'source_cache_hashes':hashes,'source_hashes_unchanged':checks['source_cache_hashes_unchanged'],'public_related_work_official_KR_scope':'두 로컬 대조표와 Square Enix 공개 관련 자료 검색에서 미확인 고유명사의 한국어 직접 출전은 확보하지 못함. 모든 관련 작품에 정식 이름이 없다고 단정하지 않음. 팬 게시물은 공식 근거로 채택하지 않음.','no_existing_output_or_progress_written':True,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
assert checks['source_cache_hashes_unchanged']
for n,o in[(prefix+'suggestions.json',rows),(prefix+'checks.json',checks),(prefix+'evidence.json',evidence)]:save(n,o)
print('83초안',dict(stats),'ASK6ID/8호출','현재변이',len(var),'hex단독',len(hexvar),'폭',len(warn),'초과',checks['width_over_count'],'공식',len(refs),'rawexact',len(rawexact),'읽은슬롯83/86','공용발행0')
