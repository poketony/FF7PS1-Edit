from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,csv,re,copy,sys
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(f'events-extraction-icicle-gast-disc{d}.json')for d in(1,2,3)];scope=L('icicle-gast-scope-162.json')['maps'];maps=['SNMAYOR.DAT','SNINN_1.DAT','SNINN_2.DAT','SNINN_B1.DAT'];selection={m:scope[m]for m in maps}
M={
0:('가스트의 집','같은 가스트의 정식 인물명은 리버스 원시 대사로 직접 확인. 장소 표제의 집은 원문 뜻대로 유지.'),
1:('비디오를 재생할까요?\n   예\n   아니오','재생 여부를 묻는 화면 문구. 원문 세 칸 들여쓰기와 예/아니오 순서를 복원.'),
2:('   (과거의)별의 위기에 대해\n   웨폰이란?\n   사적인 기록\n   보지 않는다','과거의 괄호와 네 기록 메뉴를 보존. 사적인 기록은 가정 영상으로 이어지는 항목이며 선정적인 사생활 메뉴로 옮기지 않음.'),
3:('   딸의 기록·생후 10일째\n   딸의 기록·생후 20일째\n   보지 않는다','기록의 제목과 생후 일수·째를 모두 보존. 호조가 기다린2년과 아기 나이를 혼동하지 않음. 세 칸 들여쓰기 복원.'),
4:('「그럼, 이파르나 씨\n 세트라 이야기를 들려주세요」','조사 인터뷰의 정중한 부탁. 직접 원시 대조표에서 확인한 이파르나를 적용하고 원문 없는 호명 뒤 마침표는 넣지 않음.'),
5:('「이파르나 씨……\n 노르즈폴이라는 곳은 어디에 있나요?」','이파르나에게 장소를 묻는 가스트의 질문. ノルズポル는 잠정 노르즈폴,14의 ノルズボル와 실제 철자 차이는 별도 보존.'),
6:('「이파르나 씨\n 별을 읽는다는 건, 무슨 뜻인가요?」','星読み의 의미를 묻는 연구자 질문. 실제 별을 읽는다는 표현을15의 별과 대화한다는 답과 연결하고 쉼표를 복원.'),
7:('「고대종, 아니 세트라는\n 별을 치료하는 특별한 힘을 가지고 있나요?」','고대종에서 세트라로 스스로 고치는 호칭과 특별한 치유력이라는 가설의 질문을 보존. 이파르나17이 그 가설을 부정하므로 사실로 단정하지 않음.'),
8:('「흠, 북쪽 대공동에 가까운 이 땅에\n 눈이 녹을 철이 오지 않는 건 별의 상처에\n 에너지가 집중되기 때문인가」','가스트가 설명을 듣고 원인을 자문하는 말. 눈 녹을 시기가 오지 않음과 상처로 에너지가 집중된다는 인과를 모두 유지. 별도의 시바 설정은 보태지 않음.'),
9:('「이파르나 씨……\n 잠시 쉬죠」','상대의 상태를 살피며 인터뷰를 쉬자는 말. 자연스러운 현행을 유지하고 이름만 정식 표기로 대조.'),
10:('「북쪽 대공동에 나타난, 그 존재는\n 대체 정체가 뭔가요?\n 도무지 짐작이 가지 않는데요」','정체를 모른다고 인정하는 가스트의 질문. 이미 제노바의 진상을 전부 아는 연구자로 바꾸지 않고 원문 쉼을 복원.'),
11:('「안색이 그리 좋지 않군요……\n 오늘은 여기서 마치죠」','あまりよくない의 정도와 상대를 배려해 그만두는 가스트의 어조. 반복되는 정중 종결을 군요/죠로 나누되 부상이나 병명을 덧붙이지 않음.'),
12:('「카메라는, 이러면 됐어!」','혼잣말로 장비를 준비하는 가스트. 카메라 준비 끝이라는 명사 조각보다 말로 확인하는 호흡과 원래 쉼표를 살림.'),
13:('「약 2000년 전\n 우리 세트라의 선조들은\n 이 별의 비명을 들었다고 해요」{NEW}\n「처음으로 별의 큰 상처를 찾아낸 건\n 노르즈폴에 있던 세트라들이었죠」','2000년 전 사건은 이파르나가 전승으로 말하는 것. そうです의 전언과 첫 발견 주체·큰 상처를 남기고 앞뒤 정중 종결을 달리함.'),
14:('「노르즈폴이란, 이 일대를 말해요.\n 그리고 세트라들은, 별 읽기를 시작했죠」','원문14는 ボ,5·13 등은 ポ라는 실제 차이를 기록. 이 일대를 가리킨다는 자기 풀이 때문에 같은 곳의 잠정 표기는 통일하되 오타라고 확정하지 않음. 星読み는6/15와 연결.'),
15:('「……말로 잘 설명하기는 어렵지만\n 별과 대화하는 거예요……」{NEW}\n「별은 하늘에서 내려온 무언가와\n 부딪혀 상처를 입었다고 말했대요」','표현하기 어렵다는 이파르나의 한계와 별의 말을 전해 들은 전승이라는 층위를 유지. 직접 관찰한 과학 보고로 바꾸지 않음.'),
16:('「수천 명의 세트라가 힘을 합쳤어요.\n 별의 상처를 치유하려 했던 거죠……」{NEW}\n「하지만, 그 상처는 너무도 깊어서 별이 스스로\n 오랜 세월에 걸쳐 치유하는 수밖에 없었어요」','힘을 합친 수천 명과 별이 스스로 오랜 세월 치유해야 했던 한계를 구별. 현재에서 합쳐졌던 첫 두 문장의 마침표도 원문대로 복원.'),
17:('「아니요, 그런 힘은 아니에요.\n 별 위에 있는 모든 것의 생명력이\n 에너지가 되는 거죠」{NEW}\n「세트라들은 필요한\n 에너지가 끊이지 않도록 필사적으로\n 땅을 가꾸려 했지만……」','가스트7의 특수한 치유력을 부정하고 생명력·에너지·토지 가꿈을 설명. 必死의 필사성을 살리고 마지막 ですが의 미완 연결을 유지.'),
18:('「네, 상처를 회복하는 데 에너지가 쓰이자\n 땅이 빠르게 메말랐고…그리고 별은…」{NEW}\n「별은 세트라들에게 노르즈폴을\n 떠나라고 권했대요…하지만」','에너지 소모와 땅의 고갈이라는 인과를 자연스러운 한국어 주술로 옮김. 한 점 말줄임표3개·별의 권고라는 전언·말을 잇지 못하는 하지만을 보존.'),
19:('「괜찮아요…\n 세트라들이…오랫동안 정들었던 땅에서\n 떠날 준비를 하고 있었을 때……」','쉬자는 가스트에게 괜찮다고 답하지만 말이 끊기는 순간. 원문처럼 떠날 준비를 하던 때라는 미완의 시간절로 남겨 다음의 출현에 연결.'),
20:('「그자가 별에 상처를 입혔어요……\n 하늘에서 내려온 재앙!\n 우리는, 그렇게 부르고 있어요」','같은 제노바의 호칭은 정식 하늘에서 내려온 재앙 어휘를 참고. 원작 厄災와 현대 災厄는 실제 표기 차이가 있어 전문 완전 일치라고 하지 않음. 이파르나가 부르는 이름이라는 층위 유지.'),
21:('「바이러스에 감염된 세트라들은\n 마음을 잃고……\n 그리고 괴물로 변했어요」','감염→마음 상실→괴물로의 변화라는 순서와 그리고를 유지. 원문에 없는 상세 감염 방식은 보충하지 않음.'),
22:('「그때, 그 존재가 나타난 거예요!\n 그 모습은, 죽은 어머니의…죽은 형제의 모습이었죠.\n 저마다에게 과거의 환영을 보여주는 거예요」','같은 세트라 과거를 말하는 리버스 기록의 죽은 어머니/죽은 형제 어휘 참고. 원작의 の와 현대의 に 및 문장·화자 차이는 보존. 이파르나 자신의 가족을 봤다는 뜻으로 확정하지 않음.'),
23:('「그 존재는 친근한 얼굴로 세트라들에게\n 다가가…속이고…그리고……\n 바이러스를…바이러스를 퍼뜨린 거예요」','다가옴·기만·감염의 순서와 바이러스 두 번의 의도된 반복을 복원. 원문에 없는 주사·세포 주입 같은 작동 방식은 넣지 않음.'),
24:('「그 존재는, 노르즈폴에서와 마찬가지로\n 다른 세트라 부족에게도 다가가………\n 그리고 또…바이러스를……」','다른 세트라 부족에도 반복되는 접근과 말을 잇지 못하는 감염의 반복을 남김. 연속 세 점 말줄임표를 두 점으로 줄이지 않음.'),
25:('「그럼, 이파르나 씨\n 웨폰이라 불리는 존재에 대해\n 이야기해 주시겠어요?」','웨폰이라는 이름의 존재를 새 주제로 요청하는 정중한 인터뷰. 현대 다른 웨폰의 세부 구조를 이 질문에 넣지 않음.'),
26:('「그럼, 웨폰이란\n 별의 의지가 만들어 낸\n 병기라는 건가요?」','별의 意志는 의지로 남기고 가스트의 확인 질문을 유지. 의식으로 치환하거나 질문을 객관적 설정 서술로 바꾸지 않음.'),
27:('「이제, 이 별에는 웨폰이\n 없는 건가요?」','더는 존재하지 않는지 묻는 가스트의 가설. 뒤32에서 소멸하지 않고 잠든다고 정정하는 답과 구별.'),
28:('「웨폰이 잠들어 있는 곳은\n 어디인가요?」','수면 장소를 묻는 자연스러운 정중 질문. 위치를 모른다는33의 답에 지도 정보를 보충하지 않음.'),
29:('「……고마워요, 이파르나 씨\n 오늘은, 이 정도로……」','상대를 배려하며 기록을 끝내는 가스트의 미완 인사. 빠졌던 첫 침묵·쉼표를 복원.'),
30:('「네, 박사님」','연구 기록에서 가스트를 박사님으로 부르는 이파르나. 사적인 영상의 여보와 구별.'),
31:('「네, 하지만…\n 역사상 실제로 웨폰이 쓰인 적은 없어요」{NEW}\n「살아남은 소수의 세트라들이\n 제노바를 물리치고, 봉인했거든요」{NEW}\n「별은 웨폰을 만들어 냈어요……\n 하지만, 쓸 필요가 없어진 거죠」','원작 기록은 웨폰이 쓰인 역사가 없다고 말한다. 리버스에서 이미 움직이는 웨폰을 이 기록에 소급하지 않음. 세트라의 승리와 봉인 뒤 사용 필요가 사라졌다는 인과 유지.'),
32:('「웨폰이 사라질 일은 없어요.\n …이 별 어딘가에서 잠들어 있죠」','소멸과 잠듦을 구별하는 이파르나의 설명. 두 번째 줄의 원래 한 점 말줄임표 복원.'),
33:('「저는, 모르겠어요……\n 별의 목소리는……이제, 잘 들리지 않아요」{NEW}\n「시대는……바뀌었어요.\n 별은……분명 상황을 지켜보고 있을 거라고 생각해요」','자기가 모른다는 고백과 더는 잘 들리지 않는 별의 목소리를 먼저 유지. きっと와 思います를 함께 살려 지켜보고 있다는 생각을 확정적 신탁으로 고치지 않음.'),
34:('「박사님이 세트라로 잘못 아셨던 존재……\n 제노바라고 이름 붙인 그 존재가 바로……\n 하늘에서 내려온 재앙이에요」{NEW}\n「별은 그 하늘에서 내려온 재앙을 없애야겠다고\n 생각하기 시작했어요……」{NEW}\n「제노바가 존재하는 한\n 별이 스스로의 힘으로 상처를 완전히\n 치유할 수 없기 때문이에요」','가스트의 세트라 오인과 명명 책임을 분명히 남김. 동사 意識し始める는 여기서 생각하기 시작함으로 자연스럽게 옮기고 명사 의식과 기계적으로 통일하지 않음. 제노바 존재와 불완전 치유의 인과 유지.'),
35:('「제노바를 봉인했다고 해도,\n 언제 되살아날지 모르니까요……」{NEW}\n「별의 상처는 완전히 아물지 않았어요.\n 별은 아직, 제노바를 경계하고 있죠」','봉인은 완전한 소멸이 아니며 되살아날 가능성이 있다는 설명. 별의 상처·아직 경계함을 후대의 확정 사건으로 바꾸지 않음.'),
36:('「………\n 그런 말은 하지 말아요」','가족의 미래를 걱정하는 말에 조용히 답하는 남편의 부탁. 침묵은 원래 세 말줄임표로 유지.'),
37:('「나, 나와……다, 당신의\n 정말 귀여운 딸이잖아요!」{NEW}\n「무럭무럭 자라는 모습을\n 남겨 두고 싶지 않아요?」','아버지가 말까지 더듬으며 아이를 자랑한다. 귀여운 딸과 무럭무럭 자라는 모습을 촬영해 남긴다는 정서를 유지하고 과장된 부모의 사랑을 건조한 기록문으로 바꾸지 않음.'),
38:('「그런 말 하면 안 돼요!\n 내가, 당신과 {AERITH}를\n 무슨 수를 써서든 지키겠어요!!」','どんなことをしても는 어떤 수를 써서든 지키겠다는 결심. 주어 뒤 쉼과 느낌표 둘을 복원하고 가족을 보호하려는 가스트의 존대 말투를 살림.'),
39:('「다, 당신과 {AERITH}는\n 내 보물이에요.\n 무슨 일이 있어도 놓지 않을 거예요!!」','아내와 딸을 보물로 부르는 사적인 말. 첫 말더듬·무슨 일이 있어도·느낌표 둘을 남기며 호조의 샘플이라는 호칭과 대비되는 발화 자체를 보존.'),
40:('「정말, 대체 누구죠!?\n 한창 좋을 때……」','가정의 좋은 순간을 끊는 방문객에게 짜증을 내는 말. 원래 !? 순서와 말끝의 미완을 보존.'),
41:('「!!! 어버버……」','갑자기 당황해 말이 안 나오는 あわわ의 소리를 살림. 느낌표 셋과 침묵을 보존하며 특정 공격 장면을 대사에 설명하지 않음.'),
42:('「가족끼리 쉬는 시간에\n 정말이지……」','우리 집의 편안한 시간을 방해받은 가스트의 불평. 문맥과 맞는 자연스러운 현행 유지.'),
43:('「호조 군……\n 어떻게 여길?」','친분과 과거 연구 관계가 드러나는 くん을 군으로 보존. 장소를 어떻게 알았는지 끝내지 못한 반문 유지.'),
44:('「……새로운 샘플?\n 설마, {AERITH}를!?」','호조가 말한 새 샘플이 자기 딸임을 깨닫는 가스트의 반문. 양 공식판의 サンプル→샘플 어휘를 참고하고 원문 부호를 복원.'),
45:('「큭……나는 신라와\n 연을 끊었네」{NEW}\n「호조 군, 돌아가 주게」','현재의 윽보다 くっ의 억눌린 긴장을 살리고 신라와 관계를 끊었다는 선언 유지. 호조에게는 군/주게로 연구 선배다운 관계를 남김.'),
46:('「이파르나!」','다급한 아내 호명. 정식 이름으로 바로잡으며 원문에는 여보라는 호칭이 아님.'),
47:('「괜찮아 이파르나!\n 나는, 이런 녀석들한테는 지지 않아!」','사적인 존대에서 위급한 단호함으로 바뀌는 가스트. 원문의 나는과 쉼을 복원하고 원문에 없는 첫 줄 쉼표는 넣지 않음.'),
48:('「이파르나!\n {AERITH}를 데리고 도망쳐!!」','아내에게 아기를 데리고 도망치라는 위급한 명령. 느낌표 둘과 아기 이름 삽입 유지.'),
49:('「여보, 또 비디오 찍어?\n 찍은 지 얼마 안 됐잖아!」','아내가 반복 촬영을 타박하는 사적 말투. とったばかり의 얼마 되지 않음과 비디오를 살리고 데이터 수집 인터뷰 문체로 고치지 않음.'),
50:('「그렇게 예뻐하기만 하면\n 씩씩한 아이로 자라지 못할지도 몰라……」','강한 아이로 자라길 바라는 어머니의 조심스러운 걱정. 확실히 못 자란다는 단정으로 강화하지 않음.'),
51:('「{AERITH}는, 보통 아이와는 다르니까\n 앞으로, 어떤 인생이 기다리고 있을지……」','아이의 다름과 미래를 걱정하는 이유절. 원문 쉼 두 개와 미완을 보존하고 특정 후속 운명을 미리 말하지 않음.'),
52:('「여보……\n 나, 지금 정말 행복해」{NEW}\n「당신을 만나지 못했다면\n 난……」','행복과 만나지 못했을 가정을 부부의 가까운 말투로 남김. 나 뒤의 쉼과 끝을 잇지 못하는 침묵 복원.'),
53:('「후후……\n 그래, 맞아」','아내의 조용한 웃음과 동의. 호조의 クックックッ와는 다른 부드러운 웃음으로 현행 유지.'),
54:('「네〜, 바로 나가요!!」','문밖에 응답하는 이파르나의 늘인 대답. 네의 늘임과 느낌표 둘을 복원하고 문 앞 응답이라는 문맥을 살림.'),
55:('「누구지?」','방문객을 궁금해하는 자연스러운 짧은 현재 표현 유지.'),
56:('「다, 당신들은!!」','예상치 못한 상대를 보고 더듬는 이파르나의 말. 이름을 새로 삽입하지 않음.'),
57:('「제발 {AERITH}는, 관계없어!\n 나만 있으면, 되는 거잖아?」','딸을 제외하고 자신만 데려가 달라는 애원. 関係ない는 관심 없다는 뜻이 아니며 부탁과 확인을 서로 다른 어미로 살림. 두 쉼표는 원래 위치 관계대로 보존.'),
58:('「꺄ー\n 여보〜!!」','キャー는 안 돼라는 명령이 아닌 비명. 감정적 장음표와 남편을 늘여 부르는 물결표·느낌표 둘을 복원.'),
59:('「크크크……찾아다녔습니다\n 이파르나……아니, 세트라!」{NEW}\n「그리고, 정말 오랜만이군요\n 가스트 박사님!」','호조가 개인 이름을 종족명으로 고쳐 부르는 잔혹한 시선을 보존. 실제 원문의 마침표 없는 존대와 악한 웃음을 유지.'),
60:('「이야, 애를 좀 먹었습니다.\n 당신들이, 여기에 있다는 것쯤은\n 진작에 알고 있었지요」','骨を折る의 수고를 자연스러운 애를 먹음으로 옮기고 이미 위치를 알았다는 단정을 복원. 원문 없는 그렇지만은 넣지 않음.'),
61:('「하지만 말이죠……2년을 기다렸습니다.\n 저는 새로운 샘플이\n 갖고 싶었거든요……크크크」','2년은 호조가 기다린 기간이며 아기 생후20일과 다른 수치. 欲しかった는 단순 필요가 아니라 갖고 싶었던 욕망으로 옮겨 사람을 샘플로 여기는 어조를 남김.'),
62:('「호오, {AERITH}라고요?\n 좋은 이름이군……크크크」','아기의 이름에 보이는 거짓 친근함과 평가하는 말투. ちゃん을 뜬금없는 짱으로 음역하지 않고 이름 질문·웃음에 담되 호칭 손실 가능성을 확인점으로 남김.'),
63:('「제 실험에는\n 당신들, 모두가 필요하거든요」','어른과 아이 모두를 실험에 필요하다고 말하는 호조의 정중한 위압. 원문 あなたたち 뒤 쉼도 복원.'),
65:('「쓸데없는 저항은 하지 마세요.\n 귀중한 샘플에\n 상처를 입히고 싶지는 않거든요」','상대를 샘플로 부르는 어휘를 정식판과 맞추되 원작 大事와 현대 貴重의 실제 차이를 기록. 인간적 배려가 아니라 샘플 보전이라는 자기 이유를 남김.'),
66:('「응? 이상한 카메라가 있군.\n 이봐, 부숴 버려!」','발견한 카메라 파괴를 부하에게 명령하는 자연스러운 현행 유지.'),
67:('「조심해서 옮겨라!!\n 크크크……」','ていねいに는 운반을 조심하라는 뜻. 원래 느낌표 둘을 복원하고 정중체에서 부하를 향한 명령으로 바뀜을 유지.'),
68:('「뭐, 뭘 하는 겁니까 박사님!?」','놀라 더듬으며 박사에게 따지는 말. ad2 공유 엔트리라 메타만으로 화자를 확정하지 않으며 전후 가스트의 행동/호조 창 위치상 호조로 읽을 여지는 근거에 기록. 원래 !? 순서 유지.'),
69:('「뭐 됐다……\n 아이도 잊지 마라!」','뒤의 아이를 잊지 말라는 부하 명령을 유지. 원문에 없는 쉼표나 미완의 이유를 덧붙이지 않음.'),
70:('「호오, 비디오인가?\n 고대종…웨폰!?」{NEW}\n「크크크……노다지로군!\n 감사합니다 박사님……크크크」','宝の山는 귀한 정보의 노다지라는 탐욕스러운 감탄으로 옮김. 고대종 뒤 한 점 침묵과 !?를 복원하고 연구 자료를 빼앗는 기쁨·박사에게 하는 냉혹한 감사를 유지.'),
71:('「가스트 박사님, 이해해 주시겠죠.\n 이 별의 운명을\n 바꿀 수 있단 말입니다!」','わかってくれますよね는 이해를 강요하는 확인이지 아시겠냐는 정보 질문이 아님. 연구를 명분으로 자신을 정당화하는 호조의 어조와 마침표를 유지.'),
72:('「아, 비디오를 찍으려고\n 하는데요」{NEW}\n「그런데, 어쩐지 비디오가\n 좀 이상해서……」','가정 촬영 준비를 설명하는 가스트의 존대. 원문 장비를 카메라라 단정 교체하지 않고 ビデオ와 말을 잇는 두 줄·쉼표를 보존.'),
73:('「아니요, 그런 건 아니에요.\n 귀여운 우리 아이를 찍는 거예요」','더 말할 연구 내용이 있냐는 아내 질문에 귀여운 자식 촬영이라고 답함. 아이를 자료 표본처럼 건조하게 부르지 않음.'),
74:('「난 벌써 정해 뒀어요!\n 여자아이라면 {AERITH}\n 이 이름밖에 없죠!」','혼자 먼저 이름을 정해 둔 아버지의 들뜸. 가정 영상을 웃기고 다정하게 만들되 이름 삽입과 여자아이라는 조건을 유지하고 연속 같은 종결을 피함.'),
75:('「그렇죠!?\n 앗, 비디오테이프가…………」','이름을 자랑하다 테이프 문제에 당황하는 말. 원래 !?와 네 말줄임표를 줄이지 않음.'),
76:('「이, 잠든 얼굴이\n 또, 얼마나 귀여〜운지요」','자식 얼굴을 보고 늘여 자랑하는 가스트. 두 쉼과 물결표를 복원하고 단어를 늘인 애정 표현으로 남김.'),
77:('「박사님……아니, 여보\n 뭘 하고 있어?」','박사에서 남편 호칭으로 스스로 고치는 실제 いえ를 복원. 공개 연구 관계가 가족의 친밀함으로 달라짐을 대사 자체로 드러냄.'),
78:('「뭘 찍으려고?\n 아직, 이야기 안 한 게\n 더 있었나?」','촬영을 아직 인터뷰라고 여기는 이파르나의 질문. 쉼표와 세 줄을 유지하고 이미 질문을 끝냈다는 단정은 추가하지 않음.'),
79:('「정말, 그러면 비디오를 찍기 전에\n 이 아이 이름부터 정해야지!」','아버지가 촬영부터 서두르자 이름부터 정하자는 아내의 타박. 비디오보다 먼저라는 뜻을 자연스러운 촬영 행위로 풀고 첫 쉼을 복원.'),
80:('「정말, 제멋대로라니까……\n 그래도, {AERITH}라니 좋은 이름이네!」{NEW}\n「후후……당신의 고지식한 머리로\n 생각해 낸 것치고는 제법 잘 지었는걸」','勝手な人는 제멋대로라 타박하고 カタイ頭는 물리적인 딱딱함이 아니라 고지식함으로 옮김. 애정 섞인 놀림과 좋은 이름이라는 인정을 함께 살림.'),
81:('『에텔 터보』를 손에 넣었다!','같은 아이템 エーテルターボ→에텔 터보의 정식 전체 명칭과 사용자 획득 문구를 그대로 유지.')}
I1={
0:('여관 1층','원문의 층수1과 여관 표제 유지.'),
1:('여관 주인\n「오늘은, 유난히 춥네요」','손님을 맞는 여관 주인의 친근한 존대. 현재의 노년 남성 어미를 고정하지 않고 원문 쉼을 복원.'),
2:('「200길인데, 묵고 가시겠어요?」\n    예\n    아니오','숙박비200과 질문·선택 순서를 보존. 원문 선택지 앞 네 칸 들여쓰기 복원.'),
3:('여관 주인\n「돈이 모자라는데요」','돈 부족을 알리는 주인의 정중한 응대. 무뚝뚝한 반말로 만들지 않음.'),
4:('여관 주인\n「편히 쉬세요」','ごゆっくり의 숙박 인사를 주인의 친근한 존댓말로 통일.'),
5:('여관 주인\n「또 찾아와 주세요」','다음 방문을 권하는 고객 응대. 같은 주인의 앞뒤 높임을 유지.'),
6:('「이 마을 너머에 엄청 위험한\n 비탈이 있다는데 말이야\n 못 미끄러져 내려가게 해」','초 데인저러스라는 외래 강조를 자연스럽게 엄청 위험한으로 옮김. 스노보드를 타러 온 손님이라 すべる의 미끄러져 내려가는 동작을 살림.'),
7:('「이렇게 먼 곳까지 왔는데\n 운도 없지, 정말!」','멀리 와서 타지 못하는 방문객의 불만. 원문 마지막 짜증 섞인 まったく와 쉼표를 유지.'),
8:('「우리 있잖아〜\n 코스타 델 솔에서〜\n 스노보드 타러 왔는데〜\n 이제, 돌아갈 거야!」','같은 정식 지명 코스타 델 솔은 이름 내부 중점을 띄어쓰기로 처리하는 명칭 예외. 들뜬 말끝의 세 물결과 이제 돌아간다는 불만을 복원.'),
9:('「후우, 뭐야?\n 데일 테니 가까이 오지 마」','ヤケド의 데임 경고와 거친 말투를 유지. 실제 불의 존재나 연애적 유혹으로 확정하지 않고 표현의 여지를 남김.')}
I2={0:('여관 2층','원문 층수2와 표제 유지.'),1:('『엑스포션』을 손에 넣었다!','앞선 같은 원작 아이템 명칭과 자연스러운 현행 유지. 두 CSV에서 같은 전체 명칭의 공식 한국어 직접 근거는 미확인이며 사용자 획득 정본 적용.')}
P={
0:('술집','パブ의 자연스러운 현행 표제 유지.'),
1:('바텐더\n「듣자니, 이 마을 북쪽 대빙하에는\n 온천을 싫어하는 설녀가 있다더군요……」{NEW}\n「뭐, 이건 여행자들을 놀라게 하려고 지어낸\n 그저 미신이라고 생각하지만요」','なんでも/らしいとか의 전언과 미신일 것이라는 바텐더의 판단을 구별. 실제 설녀 여부를 객관적으로 부정하지 않으며 두 쉼표 복원.'),
2:('「세트라를 알아?」','종족을 아느냐는 주민의 질문. 필요한 목적격을 갖추고 반말을 유지.'),
3:('「그래, 옛날 이 마을에는\n 살아남은 세트라가 살고 있었어」{NEW}\n「이파르나라는 여자였지\n 아는 게 아주 많았는데 말이야…」','주민이 과거의 거주민을 기억해 설명하는 말. 이파르나 공식 표기·마지막 けどな의 미완을 살려 다음7의 인용 질문과 연결.'),
4:('「그 여자는 말이야, 신라에 끌려\n 어디론가 가 버렸다는 모양이야」','彼女はな의 화제와 소문이라는 らしい를 유지. 행방을 실제 미드가르로 확정해서 넣지 않음.'),
5:('「이렇게나, 이상한 일이 계속되니\n 다들 마을을 떠나려는 마음도\n 이해할 것 같아……」','이상한 일의 연속과 주민 이탈 심정을 이해한다는 조심스러운 말. 확정적인 정치 해설이나 공포의 원인을 더하지 않음.'),
6:('「세트라라는 건\n 으〜음, 뭐라고 했더라?\n 그래 그래, 고대종을 말하는 거지」','기억을 더듬는 늘임과 そうそう의 의도적 반복을 복원. 세트라/고대종 관계를 주민이 떠올리는 가벼운 말투로 남김.'),
7:('「그런데라니, 대체\n 무슨 일이 있었는데?」','직전3의 知ってたんだけどな를 받는 けどなって의 인용 반문. table11/table12에서2→6→3→7→4→8의 대화가 이어짐을 원본 명령으로 확인. 혼잣말 과거 추측으로 바꾸지 않음.'),
8:('「신라와 고대종…\n 뭔가, 수상한 냄새가 나지」','고대종의 행방과 신라를 연결하는 주민의 의심. 한 점 침묵과 동의를 구하는 듯한 말투·쉼을 유지.'),
9:('「우리도 어서 이 마을을\n 떠나는 게 좋을지도 모르겠어」{NEW}\n「차라리 남쪽 섬에라도 갈까!\n 그 이름이 뭐였더라……으〜음?」{NEW}\n「그래 그래, 남쪽 섬에\n 미딜이라는 마을이 있다더라고」','남쪽 섬으로 떠나자는 생각과 지명을 더듬는 주민. 원문 !를 질문부호로 바꾸지 않고 한 물결·そうそう 반복·미딜의 전언을 보존. 같은 지명의 공식 한국어 직접 근거는 미확인 잠정.'),
10:('「이 마을 북쪽 대빙하로\n 향한 녀석이 있다더군」{NEW}\n「바보 같으니, 그 온천에라도\n 몸을 담그러 가려는 건가?」','북행한 사람에 대한 소문과 비웃는 물음을 구별. 그 인물이 누구인지 이름을 추가하지 않고 온천 지시도 보존.'),
11:('「어차피 대빙하에서 헤매다가\n 객사할 게 뻔해」{NEW}\n「아무리 장비를 든든히 갖춰도 대빙하의 추위에는\n 2일도 못 버텨」','のたれ死に는 객사로 옮기고 주민의 거친 단정을 살림. 重装備를 건설 중장비나 옷만으로 좁히지 않으며 원래 숫자2를 보존.'),
12:('「북쪽으로 갈 생각이야?\n   그럴 생각이다\n   아니야','원문은 여는 인용만 있고 닫는 인용이 없는 ASK. 그 형태·세 칸 들여쓰기·긍정/부정 순서를 유지.'),
13:('「그런가…\n 아니, 이 마을에서 더 나아가려면\n 지도라도 없이는 무리야」{NEW}\n「홀조프 씨 집이라면 지도가\n 남아 있을지도 모르겠는데?\n 그 사람, 등산가였거든」','지도 필요와 집에 남아 있을 가능성을 구별. 원문 한 점 침묵·질문·등산가였다는 이유를 유지하고 홀조프는 정식 한국어 미확인 잠정 표기.'),
14:('「그래 그래.\n 뭐, 아무것도 없는 곳이지만\n 느긋하게 쉬었다 가」','そうかそうか의 반복과 친근한 체류 권유. 같은 말 반복 교정을 적용해 원작의 중얼거림을 없애지 않음.'),
15:('「쭈〜욱 북쪽으로 가면\n 아주 큰 크레이터가 있대.\n 아주 먼 옛날 하늘에서 무언가가\n 떨어진 게 틀림없어!」','크레이터의 존재는 전언이고 낙하 원인은 주민의 추론. 원문 늘임 하나를 복원하며 실제 원인을 아는 서술자로 만들지 않음.'),
16:('「내 이야기가\n 재미없는 걸까〜?」','자기 이야기가 재미없는지 걱정하는 말. 불필요한 그렇게를 넣지 않고 물결을 복원.'),
17:('「어서 와〜!\n 너는 강해 보이네〜」','상대에게 다가가는 여성의 늘인 환영과 강해 보인다는 인상. 두 물결을 복원하고 실제 능력치를 단정하지 않음.'),
18:('「있잖아, 괜찮다면\n 말동무가 돼 줄까?」\n   그래\n   관심 없어','話相手になる의 제안을 자연스럽게 옮기고 기존 클라우드 관심 없어 어휘를 유지. 세 칸 들여쓰기와 선택지 순서 보존.'),
19:('「뭐야, 쌀쌀맞게 굴기는\n 기분 나빠〜!」','ツンと의 냉담함을 비난하는 여성의 투정. 물음표를 새로 넣지 않고 원문 늘임 복원.'),
20:('「저 사람 말동무를 해 주는 건\n 정말 재미없었어」','말동무였던 상대에 대한 불평을 한국어 동사구로 풀어 현행의 말동무는 재미없었다는 어색한 호응을 다듬음.18과 같은 말동무 어휘 유지.'),
21:('「어〜, 그으래?」','늘인 반응과 そぉ의 느슨한 발음을 가벼운 대화 말투로 남김. 물결은 원문과 같이 한 개만 사용.'),
22:('「뭘 보는 거야!?」','화장실 문을 연 상대에게 따지는 짧은 말. 원문 !? 순서로 복원하고 자연스러운 현행 어휘는 유지.'),
23:('「너, 취향이 이상하네?」','계속 엿보는 행동에 이상한 취향이라 놀리는 말. 원문 쉼과 질문을 유지하고 새로운 성적 의미를 구체화하지 않음.'),
24:('「꺄ー!!!」','원문 비명의 감정적 장음과 느낌표 셋을 복원. 단순 놀람의 감탄사로 줄이지 않음.'),
25:('「사람 있어〜요」','화장실 점유를 알리는 入ってます의 한국어 관용 표현. 들어 있어요라는 직역을 바로잡고 늘임을 보존.')}
manual={'SNMAYOR.DAT':M,'SNINN_1.DAT':I1,'SNINN_2.DAT':I2,'SNINN_B1.DAT':P}
for m in maps:assert set(manual[m])==set(selection[m]),(m,set(manual[m])^set(selection[m]))
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
src=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(src[src.index('font=read_glyph_source'):src.index('load=lambda n:')])
modern=[];counts={};refroot=pipeline/'원본자료/리메이크-리버스'
for edition in['Remake','Rebirth']:
 rs=list(csv.DictReader((refroot/f'{edition}.csv').open(encoding='utf-8-sig',newline='')));counts[edition]=len(rs)
 for n,r in enumerate(rs,2):modern.append({'edition':edition,'csv_row':n,**r})
assert counts=={'Remake':29868,'Rebirth':22322}
nameids={'$ev_sbil0_1890_0150_hjo_0','$C2410_MAIN_4700_0600_00_hjo','$C2410_MAIN_5810_0100_00_art','$C3210_MAIN_1000_0300_00_cid','$C3210_MAIN_0800_0400_00_cid','$C1910_MAIN_6700_0200_00_sep','$C1910_MAIN_7000_0800_00_sep','$item_hiatel','$tk_slu5b_11_0871_0020_mbn_0','$pv_sbil0_4170_0020_red_0','$C3340_MAIN_0300_0200_00_set','$C3340_MAIN_0300_0300_00_set','$C3330_MAIN_0700_0200_00_hjo','$C2320_MAIN_1500_0800_00_hjo','$ev_sbil0_6120_0080_red_0','$C2510_MAIN_2800_0700_00_red','$C2510_MAIN_2800_1800_00_blt','$menu_EnemyBookText_SU0002_01_Shiva_Boss'}
refs=[{k:r.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for r in modern if r['id']in nameids];assert {r['id']for r in refs}==nameids
ifrefs=[r for r in refs if'イファルナ'in r['jp_text']];assert len(ifrefs)==5 and all('이파르나'in r['kr_text']for r in ifrefs)
reference_index={r['id']:r for r in refs};all_ifids=[r['id']for r in ifrefs]
rowrefs={}
for m in maps:
 for i in selection[m]:rowrefs[m,i]=[]
for i in [4,5,6,9,25,29,46,47,48,59]:rowrefs['SNMAYOR.DAT',i]+=all_ifids
for i in [0,34,43,45,59,68,71]:rowrefs['SNMAYOR.DAT',i]+=['$C1910_MAIN_6700_0200_00_sep','$C1910_MAIN_7000_0800_00_sep']
for i in [20,34]:rowrefs['SNMAYOR.DAT',i]+=['$pv_sbil0_4170_0020_red_0']
rowrefs['SNMAYOR.DAT',22]+=['$C3340_MAIN_0300_0200_00_set'];rowrefs['SNMAYOR.DAT',23]+=['$C3340_MAIN_0300_0300_00_set']
for i in [25,26,27,28,31,32,35]:rowrefs['SNMAYOR.DAT',i]+=['$C2510_MAIN_2800_0700_00_red','$C2510_MAIN_2800_1800_00_blt']
for i in [44,61,63,65]:rowrefs['SNMAYOR.DAT',i]+=['$C3330_MAIN_0700_0200_00_hjo','$C2320_MAIN_1500_0800_00_hjo','$ev_sbil0_6120_0080_red_0']
rowrefs['SNMAYOR.DAT',81]+=['$item_hiatel'];rowrefs['SNINN_1.DAT',8]+=['$tk_slu5b_11_0871_0020_mbn_0'];rowrefs['SNINN_B1.DAT',3]+=all_ifids
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
rows=[];variants=[];hexvars=[];warnings=[];stats=Counter();rawexact=[];asks=[];held=[];sourcehashes={}
for pattern in['events-extraction-icicle-gast-disc*.json','icicle-gast-topology-disc*-162.json','icicle-gast-event-scripts-disc*-162.json']:
 for f in w.glob(pattern):sourcehashes[f.name]=sha256(f.read_bytes()).hexdigest()
assert len(sourcehashes)==9
for m in maps:
 for i in selection[m]:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,reason=manual[m][i]
  for key in['japanese','japanese_hex','original_references']:assert len({json.dumps(v[key],ensure_ascii=False,sort_keys=True)for v in by.values()})==1,(m,i,key)
  assert tokens(jp)==tokens(ko),(m,i,'controls',tokens(jp),tokens(ko))
  pj=jp.replace('コスタ・デル・ソル','コスタデルソル')if(m,i)==('SNINN_1.DAT',8)else jp
  assert punct(pj)==punct(ko),(m,i,'punctuation',punct(pj),punct(ko))
  assert literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'English/numbers')
  assert jp.count('〜')==ko.count('〜'),(m,i,'wave')
  spoken=jp
  for lex in['エーテルターボ','エクスポーション','バーテン','クレーター','プライベート','テープ','エネルギー','モンスター','ミディール']:spoken=spoken.replace(lex,'')
  assert spoken.count('ー')==ko.count('ー'),(m,i,'expressive-long-vowel',spoken,ko)
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  checks=[]
  if len({v['korean']for v in by.values()})>1:variants.append([m,i]);checks.append('현재 한글 디스크별 차이 보존. 실기 오류를 직접 관찰한 것은 아님.')
  elif len({v['patched_hex']for v in by.values()})>1:hexvars.append([m,i]);checks.append('현재 한글은 같지만 hex만 디스크별로 달라 각 바이트를 별도 보존.')
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i;pg=[s.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for s in[jp,ko]];start,end=raw[4:6];n=end-start+1;assert len(pg[0])-n==start
   assert[len(s)-len(s.lstrip(' '))for s in pg[0][-n:]]==[len(s)-len(s.lstrip(' '))for s in pg[1][-n:]];asks.append({'field':m,'string_id':i,**ask});stats['ask_calls']+=1
  wins=[x['width']for v in by.values()for x in v['patched_windows']]or[x[1][2]for v in by.values()for x in v['reference_windows']if x];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warnings.append([m,i,px,win,cur]);checks.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사·정식명·호흡 축약 없이 폭 확인.')
  if(m,i)==('SNMAYOR.DAT',14):checks.append('원시14는ノルズボル.5/13/18/24는ノルズポル.같은곳의지시문맥만확인·오타원인은미확정.')
  if(m,i)==('SNMAYOR.DAT',62):checks.append('ちゃん의 아기 친근함을 양/짱으로 강제하지 않은 안. 위선적 친근함의 호칭 표현은 본체 검토 가능.')
  provisional=(m=='SNMAYOR.DAT'and i in[5,13,14,18,24,68])or(m=='SNINN_B1.DAT'and i in[1,9,10,11,13,15])or(m=='SNINN_2.DAT'and i==1)
  finalhold=(m,i)==('SNMAYOR.DAT',68)
  if finalhold:held.append([m,i]);checks.append('공유ad2의 메타 엔트리만으로 발화자를 확정하지 않음. 호조로 읽은 존대안의 최종 판단 보류.')
  close=re.findall(r'「([^「」]*)」',jp);exact=[q for q in modern if q['jp_text']==jp or q['jp_text']in close]
  if exact:rawexact.append({'field':m,'string_id':i,'matches':[{k:q.get(k)for k in['edition','file','id','jp_text','kr_text','jp_actor','kr_actor']}for q in exact]})
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:v['korean']for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[reference_index[q]for q in rowrefs[m,i]],'status':'draft-provisional'if provisional else'draft','final_wording_held':finalhold,'apply':False})
  stats['keep'if ko==r['korean']else'edit']+=1
  if re.search(r'手に[い入]れた!',jp):assert'손에 넣었다!'in ko;stats['acquisition']+=1
assert len(rows)==119 and stats['ask_calls']==6 and stats['acquisition']==2 and len(variants)==0 and len(hexvars)==21
assert next(r['text']for r in rows if(r['field'],r['string_id'])==('SNINN_B1.DAT',12)).count('」')==0
assert all(sha256((w/f).read_bytes()).hexdigest()==h for f,h in sourcehashes.items())
checks={'direct_rows':119,'selection':selection,'stats':dict(stats),'source_all3_JP_hex_refs_equal':True,'current_text_variants':variants,'current_same_decoded_hex_variants':hexvars,'current_unmapped_glyphs':0,'source_controls_newlines_spaces_punctuation_English_numbers_waves_preserved':True,'punctuation_exception_official_Costa_name_internal_middle_dots':[['SNINN_1.DAT',8]],'expressive_long_vowels_preserved_after_lexical_name_classification':True,'ask_calls':asks,'ask_call_count':6,'ask_row_count':6,'acquisitions':2,'width_warnings':warnings,'width_over_count':sum(x[2]>x[3]for x in warnings),'official_reference_rows':len(refs),'raw_exact_candidates':rawexact,'raw_exact_candidate_coordinates':len(rawexact),'raw_exact_candidate_rows':sum(len(r['matches'])for r in rawexact),'same_event_official_full_utterance_transplants':0,'normalization_as_sole_exact_proof':False,'held_final_wording':held,'source9_cache_hashes_unchanged':sourcehashes,'source_full119_read':True,'current_all3_full119_read':True,'selected_maps_stored_rows':120,'unread_in_selected_maps':{m:sorted({r['string_id']for r in D[0][m]}-set(selection[m]))for m in maps},'whole_packet_stored_rows':206,'unread_other4_fields':{m:[r['string_id']for r in rs]for m,rs in D[0].items()if m not in maps},'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
save('parallel-163-gast-inn-suggestions.json',rows);save('parallel-163-gast-inn-checks.json',checks);save('parallel-163-gast-inn-official-references.json',refs)
outputaudit=[];snapshot={}
for f in Path('outputs').glob('*.md'):
 mt=re.match(r'(\d+)-',f.name)
 if not mt or not 1<=int(mt[1])<=160:continue
 raw=f.read_bytes();snapshot[f.name]=sha256(raw).hexdigest()
 for n,line in enumerate(raw.decode('utf-8-sig').splitlines(),1):
  if'이팔나'in line:outputaudit.append({'file':str(f),'line':n,'text':line,'occurrences':line.count('이팔나'),'is_actual_proposal_dialogue_cell':False,'change_proposed_only_for_root':'이팔나→이파르나','sha256':snapshot[f.name]})
assert sum(x['occurrences']for x in outputaudit)==3
source_lines={m:sum(len(v)for k,v in selection.items()if k==m)for m in maps}
evidence={'selection':selection,'source_full119_and_current_all3_read':True,'source_region_stored':206,'selected_maps_stored':120,'unread_selected_maps':checks['unread_in_selected_maps'],'unread_other4_fields':checks['unread_other4_fields'],'source9_cache_hashes':sourcehashes,'reference_table_rows':counts,'reference_csv_sha256':{ed:sha256((refroot/f'{ed}.csv').read_bytes()).hexdigest()for ed in['Remake','Rebirth']},'official_rows':refs,'official_Ifalna_direct_five_rows':ifrefs,'official_Gast_direct_two_rows':[r for r in refs if'ガスト'in r['jp_text']],'raw_exact_candidates':rawexact,'normalization_as_sole_match_proof':False,'same_event_full_transplants':0,'script_context':{'MAYOR_interview_Gast':[4,5,6,7,8,9,10,11,12,25,26,27,28,29],'MAYOR_interview_Ifalna':[13,14,15,16,17,18,19,20,21,22,23,24,30,31,32,33,34,35],'MAYOR_family_Gast':[36,37,38,39,40,41,42,43,44,45,46,47,48,72,73,74,75,76],'MAYOR_family_Ifalna':[49,50,51,52,53,54,55,56,57,58,77,78,79,80],'MAYOR_Hojo_inferred_or_entity_yghojyo':[59,60,61,62,63,65,66,67,69,70,71],'MAYOR_68_uncertain':{'source_entry':'ad2 shared script entries6~31','MES':'0x0e42','same_window_as_Hojo67':'08,64','before':'0x0e30 MES67;0x0e33 SE1c','after':'0x0e4f MES48 Gast tells Ifalna escape','interpretation':'호조가가스트의저항에따지는말로읽을여지가있지만공유엔트리/창위치는목소리확정근거아님','header_added':False},'PUB_replied_quotation7':{'sequence1':['0x07a0 MES2','0x07ad MES6','0x07ba MES3','0x07c7 MES7','0x07d4 MES4','0x07e1 MES8'],'sequence2':['0x0835 MES2','0x0842 MES6','0x084f MES3','0x085c MES7','0x0869 MES4','0x0876 MES8'],'windows':'2/3/4 x8,6/7/8 x100. Shared conversation two sides, not same-speaker monologue.','translation':'그런데라니, 대체/무슨 일이 있었는데?'}} ,'Nordpol_source_spelling_difference':{'ポ_ids':[5,13,18,24],'ボ_id':14,'Korean_provisional':'노르즈폴','same_place_ground':'14 saysこのあたり/that nearby land as answer5','not_claimed':'오타원인·공식한국어·별개지역확정하지않음'},'modern_original_correspondences':[{'original':['SNMAYOR.DAT',22],'modern_id':'$C3340_MAIN_0300_0200_00_set','shared':'친숙한죽은어머니/형제모습으로세트라접근하는과거','difference':'원작イファルナ인터뷰/현대セトラ전승; の/に;문장과구두점·화자·전달방식다름','use':'동일소재의어휘참고,전문이식아님'},{'original':['SNMAYOR.DAT',23],'modern_id':'$C3340_MAIN_0300_0300_00_set','shared':'세트라와인간에게미치는재앙의기만/감염','difference':'원작virus명시/현대씨앗비유,대상범위와주체문장다름','use':'바이러스를씨앗으로대체하지않음'},{'original':['SNMAYOR.DAT',20,34],'modern_id':'$pv_sbil0_4170_0020_red_0','shared':'제노바를지칭하는호칭','difference':'厄災/災厄실제표기차이·화자와사건다름','use':'하늘에서내려온재앙어휘참고,rawexact전문주장없음'},{'original':['SNMAYOR.DAT',31],'modern_ids':['$C2510_MAIN_2800_0700_00_red','$C2510_MAIN_2800_1800_00_blt'],'shared':'별의웨폰','difference':'원작전승은실제쓰인역사없음/현대진행중웨폰등장,동일진행상태아님','use':'웨폰명칭만;원작기록을현대진행설정으로고치지않음'}],'provisional_names':['노르즈폴','미딜','홀조프','대빙하','엑스포션(기존정본,이번직접현대전체표기미확인)'],'reading_only_existing_Ifalna_spelling_audit':{'observed_output_files':len(snapshot),'bounded_numbers':[1,160],'hits':outputaudit,'total_occurrences':3,'actual_dialogue_locations':0,'existing_outputs_sha256':snapshot,'files_changed':0,'new_translation_coverage':0},'web_primary_sources':[{'url':'https://www.jp.square-enix.com/ffvii_remake/character/professor_hojo.html','use':'호조가연구를위해사람목숨도실험재료로취급하는현대공식소개.원작개별사건·절차를확정하는자료로쓰지않음'},{'url':'https://www.jp.square-enix.com/ccffvii_reunion/character/hojo.html','use':'관련정식발매작호조소개에서비도덕적실험과연구목적을확인.프로젝트S/G등후대설명을원작영상에소급삽입안함'}],'excluded_source_policy':'팬위키/영상제목/미발매후속작홍보는공식발매한국어직접출전으로채택하지않음','runtime_checked':False,'apply':False,'no_build_or_execution':True}
save('parallel-163-gast-inn-evidence.json',evidence)
print('119초안',dict(stats),'현재변이',len(variants),'hex단독',len(hexvars),'폭',len(warnings),'초과',sum(x[2]>x[3]for x in warnings),'공식',len(refs),'rawexact좌표',len(rawexact),'보류',held,'기존해설이팔나3회읽기전용')
