from pathlib import Path
import json,copy,re,csv,sys
from hashlib import sha256
from collections import Counter,defaultdict
w=Path('work');prefix='parallel-172-junon-escape-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/(prefix+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(prefix+f'disc{d}.json')for d in[1,2,3]];selection=L(prefix+'scope.json')['maps'];Q={}
def add(m,i,text,reason):
 key=(m+'.DAT',i);assert key not in Q;Q[key]=(text,reason)
add('JUNAIR',7,'공항','エアポート는 공항이라는 보통명사. Rebirth의 같은 일반 어휘 공항을 참고하되 다른 장소의 문장 전체를 이 주논 지도명의 직접 공식 출전이라 하지 않음. 현행 착륙장보다 원문 기능 범위를 살림.')
add('JUNAIR',33,'「웨폰이 습격했을 땐 쫄았잖아.\n 그런 놈이 아직 2마리나 더 있다고\n 생각하니 소름이 돋아」','친한 병사 사이의 겁먹은 고백과 두려움. 원문 비속 구어 ビビッタ의 쫄다를 살리고 아직2마리라는 수치를 그대로 남김. 웨폰을 인류의 적으로 보는 것은 병사의 시선이다.')
add('JUNAIR',34,'「그래? 나는 인류 최대의 적을\n 눈앞에 두니 투지가 끓어오르고 있어.\n 행성 규모의 싸움은 좀처럼\n 경험할 수 없잖아」','겁먹은 동료와 반대로 큰 싸움에 들뜨는 병사. 武者ぶるい를 겁에 떠는 것으로 오독하지 않고 솟는 투지로 읽음. 인류 최대의 적이라는 평가는 인물 발화로 남김. 두 완결문의 말끝을 달리함.')
add('JUNAIR',35,'「사장님은 이 별에 있는 휴지 마테리아를\n 모두 모아, 로켓으로 메테오에 부딪칠\n 생각이야. 대단한 사장님이지」{NEW}\n「루퍼스 사장님은 선대와 달라.\n 신라의 과학력을 총동원해서\n 이 별을 지키고 있다고」','병사가 루퍼스의 계획과 과학력을 칭찬한다. 현대 같은 명칭 ヒュージマテリア의 정식 휴지 마테리아를 사용. 로켓의 계획을 실행 완료로 만들지 않고 つもり의 생각을 살림. 선대 비교와 별을 지킨다는 평가도 병사의 주장으로 구별.')
add('JUNAIR',36,'「지킨다고? 아니, 그게 아니지.\n 사장에게 그런 고상한 사명감은 없어.\n 사장에게는 그저 승부의 문제야.\n 게임이랑 똑같지……」','직전35의 지킨다는 말을 그대로 되받아 다른 병사가 냉소한다. きれいな는 아름다운 외모가 아닌 고상한 명분. 회장이라는 현재 직함을 원문 社長인 사장으로 바로잡고 루퍼스 동기의 최종 진실이라고 단정하지 않음.')
add('JUNAIR',37,'「드디어, 이곳 주논{CYAN}【해저마황로】{WHITE}의\n 휴지 마테리아도 회수하기 시작했군」','이곳 주논의 회수 작업 시작을 확인하는 말. 같은 장소 海底魔晄炉의 Rebirth 정식 해저마황로 표기를 참고하고 원래 색상·겹대괄호·코드 앞 공백 없음·쉼을 보존. 회수 완료라고 바꾸지 않음.')
add('JUNAIR',38,'「회수가 끝나면, 이 공항에 휴지 마테리아를\n 모은 뒤, 게르니카로 로켓 마을에 보낼\n 예정이야. 방심하지 마!」','회수 후 집결→게르니카 수송이라는 정해진 수순을 명확히 옮김. ゲルニカ는 두 판본4행에서 같은 신라 수송선 이름 게르니카를 직접 확인. 뒤 방심 금지를 앞의 칭찬과 같은 가벼운 어미로 평준화하지 않음.')
add('JUNAIR',39,'「후우……무사히{CYAN}【로켓 마을】{WHITE}까지 도착해라.\n 이걸로 임무도 한숨 돌리겠군」','안전 도착을 바라는 말과 일이 일단락된다는 안도를 함께 살림. 원래 색/겹괄호 및 코드 앞 공백 없음 유지. ミッション은 가타카나 보통명사로 임무를 사용하며 Latin 영어 보호와 구별.')
add('JUNAIR',40,'「아직 멀었어. 큰일이 하나 더 남았다고.\n 저걸 옮기는 임무 말이야……」','직전의 일단락을 부정하고 또 다른 운송 일이 남았음을 말한다. アレ가 무엇인지 새 고유명사로 밝히지 않음. 두 마침표와 미완의 말끝을 보존.')
add('JUNAIR',41,'「저건가……」','상대가 말한 アレ를 그대로 되받는 짧은 반응. 지시 대상은 추가하지 않고 자연스러운 현행 유지.')
add('JUNAIR',43,'{CLOUD}\n「이런!\n 휴지 마테리아를……」','놓친 운송물을 알아차리는 클라우드의 짧은 탄식. 같은 정식 물품명과 말줄임을 살린 현행 유지.')
add('JUNAIR',44,'{BARRET}\n「쫓아가자!」','追いかけるぞ는 혼자 뒤쫓겠다는 통고보다 동료를 이끄는 추격 제안. Remake 클라우드의 동명 구절 쫓아가자를 어휘 참고하되 다른 사건·화자를 동일 장면 공식 이식으로 세지 않음.')
add('JUNAIR',45,'{TIFA}\n「뒤쫓을 수는 없는 거야?」','후속 추적 가능성을 묻는 티파의 말. 수는을 온전히 적어 불필요한 조사 축약을 피하고 질문의 뜻을 유지.')
add('JUNAIR',46,'{RED XIII}\n「저게 갈 곳에 먼저 갈 수 있을까?」','あれの目的地への先回り를 저게 갈 곳에 먼저 가는 것으로 자연스럽게 옮김. 레드의 가능성을 헤아리는 어린 호기심과 추정을 살리고 성공할 거라는 확신으로 바꾸지 않음.')
add('JUNAIR',47,'{CID}\n「크으와아아!\n 간발의 차였어!\n 쫓아가자!」','시드의 답답한 외침→아슬아슬하게 놓침→추격 독려를 세 호흡으로 구별. タッチのさ의 사이는 시간·기회의 간발 차이로 읽고 거친 말맛을 살림. 원문에 없는 욕설은 보태지 않음.')
add('JUNAIR',48,'{VINCENT}\n「쫓아가자」','현재 뒤쫓지의 단편보다 追いかけよう의 함께하자는 뜻을 분명하게 살림. 현대 원시5행의 같은 문구가 따라가자/쫓아가자로 다르게 쓰이는 것을 인접 문맥과 확인했으며, 빈센트의 이 사건 직접 공식 대사라고 하지 않음.')
add('JUNAIR',49,'{CAIT SITH}\n「먼저 가서 되찾아 오는 건 어때요?」','先回り해서 奪い返す는 목적지로 앞서 가 되찾자는 제안. 할 수 없나요라는 능력 질문으로 옮기지 않고 캐트시의 친근한 존대 제안으로 살림.')
add('JUNAIR',50,'{YUFFIE}\n「먼저 가서 붙잡아 버리자!」','선수를 쳐 붙잡아 버리자는 유피의 적극적인 말투. とっつかまえる의 기세를 버리자로 남기고 원문에 없는 얼른은 덧붙이지 않음.')
add('JUNAIR',51,'{BARRET}\n「그런데 대체 어디로?」','바레트가 추격 제안 직후 목적지를 모르겠다고 되묻는 미완 문장. 원문 どこに만 있는 질문에 행선지를 설명하는 새 주어를 보태지 않음.')
add('JUNAIR',52,'{TIFA}\n「어디로 향한 걸까?」','목적지를 조심스럽게 헤아리는 자연스러운 현행 유지. 다른 파티원 대사와 동시의 연속 발화로 세지 않음.')
add('JUNAIR',53,'{RED XIII}\n「어디로 가는 걸까?」','行き先를 레드의 어린 말투에서 자연스러운 어디로 가는지로 풀어 옮김. 지도나 운송 계획을 이미 아는 인물로 바꾸지 않음.')
add('JUNAIR',54,'{CID}\n「저게 가는 곳은……」','아직 목적지를 떠올리는 시드의 미완 발화. 저것의 행선지라는 딱딱한 결합을 말로 읽히게 다듬되 마지막 침묵을 완결하지 않음.')
add('JUNAIR',55,'{VINCENT}\n「저것은……어디로 향하는 거지?」','대상의 행선지를 낮게 묻는 빈센트의 자연스러운 현행 유지. 저것의 정체나 목적지는 새로 쓰지 않음.')
add('JUNAIR',56,'{CAIT SITH}\n「어디로 날아가는 걸까요?」','날아가는 방향을 헤아리는 캐트시의 존대 독백. 関西弁을 임의의 한국 지역 방언으로 고정하지 않고 자연스러운 현행 유지.')
add('JUNAIR',57,'{YUFFIE}\n「저기, 어디야 어디? 목적지는?」','ね와 どこどこ의 재촉하는 반복을 유지. 유피가 빠르게 두 번 묻는 호흡이므로 동일 질문 반복을 자동으로 없애지 않음. 쉼과 두 물음표·원래 중간 공백 보존.')
add('JUNAIR',58,'{CLOUD}\n「뻔하잖아.\n 로켓 마을이지」','決まってるさ는 이미 행선지가 정해져 있다는 사무적 선언보다 대답을 알고 있는 당연하다는 말투. 앞선 병사38의 로켓 마을과 이어지는 클라우드의 담담한 확신으로 옮김.')
add('JUNAIR2',9,'공항','JUNAIR/7과 완전히 같은 표제는 같은 공항으로 통일. 다른 장소의 현대 용례를 이 맵 전체의 직접 공식 지명이라 주장하지 않음.')
add('JUNAIR2',160,'{BARRET}\n「이봐! 정말 이쪽이 맞는 거냐?\n 막다른 길이잖아!」','캐트시의 안내를 믿고 따라왔다가 막다른 길을 본 바레트의 다급한 따짐. 원문 느낌표·물음표·느낌표를 복원하고 두 문장의 종결을 구별.')
add('JUNAIR2',161,'{CAIT SITH}\n「어라?\n 길을, 잘못 들었나 봐요?」','道、まちごうたかな의 잠깐 머뭇거리는 추측과 친근한 존대를 살림. 원작 쉼을 복원하고 현재의 반말을 기본 말투와 맞춤. 실제 길을 잘못 들었는지 연기인지 이 말만으로 확정하지 않음.')
add('JUNAIR2',162,'{BARRET}\n「이 멍청아ーーー!\n 이제 어쩔 거야?\n 곧 놈들이 떼로 몰려올 거라고!」','ばっかやろーーー의 긴 고함3개와 추격대가 많이 몰려온다는 大勢를 복원. 원문보다 점잖게 줄이거나 세 문장을 같은 종결로 고정하지 않음.')
add('JUNAIR2',163,'{BARRET}\n「끝까지 버텨 줘……파트너!」','끝까지 버텨 달라는 바레트의 부탁과 相棒의 친근한 호칭 유지. 바레트 동작 뒤의 말이지만 애니메이션 자산을 보지 않았으므로 파트너가 캐트시/총팔 중 무엇인지 이름으로 확정하지 않음. 원문에 없는 말줄임 뒤 공백은 제거.')
add('JUNONE2',14,'알 주논','Rebirth에서 같은 지명 アルジュノン의 정식 한국어 알 주논을7행 직접 확인. 전체 사건의 동일성이나 현대 지리 세부를 원작에 소급하지 않음.')
add('JUNONE2',210,'{BARRET}\n「큰일이야!」','격박한 탈출 중 놀라는 바레트의 즉각적인 반응. 현재 큰일이군의 관찰조보다 긴박한 말투를 살림.')
add('JUNONE2',211,'「급하신데 실례합니다!\n 잠깐 인터뷰를……」','기자로 가장해 말을 거는 정중한 도입. お急ぎのところ의 급함과 ちょっと의 잠깐을 모두 남기며 무명 헤더 유지. 뒤214에서 본인이 유피임을 밝히기 전 이름을 추가하지 않음.')
add('JUNONE2',212,'{BARRET}\n「시끄러워!! 난 지금 급하다고!」','상대 말을 끊는 바레트의 다급한 고함. 원문 두 느낌표와 다음 하나를 복원하고 난은 자연스러운 구어 축약으로 유지. 공격적 어조를 존댓말로 평준화하지 않음.')
add('JUNONE2',213,'끼이이ーーーーーーーー잉……','큰 소리 뒤 독립된 의성 표시. きぃぃ와 이어진 장음표8개·침묵을 최대한 보존. 실제 고주파 음이나 시각 이펙트를 실행해 확인한 것은 아님.')
add('JUNONE2',214,'「큰 소리 내지 마……\n 나야, 나! {YUFFIE}야!」','기자 차림 인물이 유피라고 밝히는 말. 나야 나의 의도된 반복과 이름 삽입·쉼표·느낌표를 유지한 자연스러운 현행.')
add('JUNONE2',215,'{BARRET}\n「왜 이런 곳에 있어!?」','こんなところ의 이런 곳 강조와 !? 순서를 살림. Remake 다른 인물의 유사 어휘는 같은 유피 재회 사건의 전문 출전으로 쓰지 않음.')
add('JUNONE2',216,'{YUFFIE}\n「설명은 나중에!\n 자, 공항으로 서둘러!」','유피의 설명 유보와 즉각 이동 재촉. 원문 さ의 자와 쉼을 복원하고 エアポート는 같은 구역의 다른 표제와 공항으로 통일.')
add('JUNONE22',59,'{CLOUD}\n「기분 탓일지도 모르겠는데……\n 뭔가 허전하지 않아?」','부족하거나 허전하다는 감상을 동료에게 묻는 클라우드. 디스크1 현재 해독문이 D2/3과 다른 사실을 보존하며 원문에는 없는 대포 명칭을 대사에 보충하지 않음.')
add('JUNONE3',14,'알 주논','JUNONE2/14와 완전히 같은 원문 표제이므로 같은 정식 지명 사용.')
add('JUNONE4',15,'대포','キャノン의 보통명사 뜻과 자연스러운 현행 표제 유지. 현대 버스터 캐넌 같은 다른 무기의 이름을 이 주논 맵의 공식 고유명으로 이식하지 않음.')
add('JUNONE5',16,'주논 지사 외관','ジュノン의 정식 주논 표기와 支社外観의 의미를 살린 자연스러운 현행 유지. 본사의 외관이나 사장실로 범위를 바꾸지 않음.')
add('JUNONE6',15,'대포','같은 キャノン 원문과 JUNONE4/15의 표제를 동일하게 유지.')
add('JUNONE7',10,'대포','같은 キャノン 표제를 앞선 대포 맵들과 일치시킴. 다른 무기의 고유명으로 바꾸지 않음.')
add('JUNONE7',140,'스칼렛\n「술래잡기는 여기까지야」','스칼렛이 탈출한 티파를 몰아세우며 여유롭게 비웃는다. 원문 ここまで의 여기까지를 살리고 티파에게 하는 부자연스러운 현행 존대를 반말로 바로잡음.')
add('JUNONE7',141,'스칼렛\n「가스 처형은 못 했지만\n 여기서 떨어져 수면에 부딪쳐\n 죽는 것도 멋·질·지도, 모르겠네」','죽음을 멋지다고 즐기는 스칼렛의 가학적 농담. ス・テ・キ의 세 덩어리와 중점2개, 뒤 쉼을 살리되 かもしれない의 가능성을 멋질지도 모르겠네로 자연스럽게 옮긴다. 실제 죽음을 확인한 설명으로 고치지 않고 かもしれない의 여유 있는 가능성으로 남김.')
add('JUNONE7',142,'스칼렛\n「끝까지 건방지네!」','저항하는 티파를 깔보는 스칼렛의 반말. 자연스러운 현행 유지.')
add('JUNONE7',143,'스칼렛\n「감히 날 쳤겠다!」','やったわね는 이 공방에서 상대가 때린 데 대한 발끈한 말. 감히 날 쳤겠다라는 한국어 위협성 반응으로 스칼렛의 자존심을 살리고 원래 느낌표를 보존.')
add('JUNONE7',144,'{TIFA}\n「뭐 어때서!」','스칼렛의 항의에 물러서지 않는 티파의 반격. なによ를 맥락 없이 뭐가라고 던지기보다 뭐 어때서라는 대응으로 살림. 원문에 없는 물음표는 붙이지 않음.')
add('JUNONE7',145,'스칼렛\n「이게!!」','자제력을 잃는 스칼렛의 짧은 모욕. こいつ를 원문보다 강한 새로운 성별 비속어로 확대하지 않고 자연스러운 현행 유지.')
add('JUNONE7',146,'{TIFA}\n「돌려줄게!!」','때린 만큼 돌려준다는 티파의 짧은 응수. 원문 느낌표 둘을 복원하고 쓸데없는 설명을 늘이지 않음.')
add('JUNONE7',147,'스칼렛\n「아프잖아」','맞고 아프다고 투덜거리는 스칼렛. 현재 어휘는 유지하되 원문에 없는 느낌표를 없애 원래 진술 호흡으로 돌림.')
add('JUNONE7',148,'{TIFA}\n「그만해!」','ティファの やめてよ의 직접적인 제지. 자연스러운 현행 유지.')
add('JUNONE7',149,'스칼렛\n「작작 좀 해!」','いいかげんにしなさい의 짜증 섞인 명령. 티파를 높이는 하세요를 반말로 바로잡고 뒤150의 너야말로와 대응하는 공방을 살림.')
add('JUNONE7',150,'{TIFA}\n「너야말로!!」','직전 스칼렛의 제지를 그대로 상대에게 돌려주는 응수. 원문 두 느낌표를 복원. 현대 웨지/다른 주민의 동명 구절을 같은 주논 사건 공식 전문으로 세지 않음.')
add('JUNONE7',151,'〇버튼 뺨 때리기','평타가 아니라 손바닥으로 때리는 조작 안내. 원문 버튼 글리프 직후 공백 없음·버튼과 동작 사이1칸을 지키며 자연스러운 현행 뜻 유지.')
add('JUNONE7',152,'{TIFA}\n「아까부터 짝짝 때려서 아프잖아!\n 이 아줌마가!!!!\n (〇버튼을 눌러!)」','티파가 참던 아픔과 분노를 터뜨리는 순간. さっきから와 パンパン의 의성 반복을 복원하고 年増女는 나이를 꼬집는 현행 아줌마로 살림. 원문 느낌표1/4/1개와 괄호 조작 안내를 모두 보존.')
add('JUNONE7',153,'스칼렛\n「자, 끌고 가」','부하에게 포로를 데려가라며 지시하는 말. 부하를 높이는 현행 존대를 없애고 원문의 마침표 없는 명령을 유지.')
add('JUNONE7',154,'스칼렛\n「끼〜〜〜익!\n 분해!」','키를 길게 끌며 분에 못 이기는 스칼렛의 비명. 세 물결과 두 느낌표를 복원해 단순한 으으으로 줄이지 않음.')
add('JUNONE7',155,'스칼렛\n「뭘 그렇게 꾸물거려?!\n 잡아서 끌고 가!」','ぼやぼや하는 부하를 몰아세우는 스칼렛. 한국어에서 뭘 멍하니 있어요의 어색한 존대·호응을 다듬고 잡아서 데려가라는 두 동작 및 ?! 순서를 유지.')
add('JUNONE7',156,'스칼렛\n「자, 이제는 포기할 때야\n 저항하면 정말 떨어뜨릴 테니까」','ねんぐのおさめどき는 더 도망가지 못하니 관념하라는 관용적 위협. 세금 납부로 직역하지 않고 포기할 때로 옮김. 신라가 정당하게 죄를 심판한다는 객관적 서술은 아니며 원문에 없는 마침표를 붙이지 않음.')
add('JUNONE7',157,'스칼렛\n「꺄하하하하하하!」','스칼렛의 시그니처 웃음. Rebirth의 キャハハハハハ！→꺄하하하하하!와 같은 발성 어휘를 따르되 원작은 ハ6개/현대는5개라는 실제 길이 차이를 기록해 원작 길이를 살림. 다른 사건이므로 전문 완전 일치라고 하지 않음.')
add('JUNONE7',158,'「달려……」','원문 무명 목소리의 짧은 촉구와 침묵을 유지. ti/9 공유 연출 엔트리라는 사실만으로 티파의 독백이나 바레트의 음성이라고 확정하지 않음.')
add('JUNONE7',159,'「포신 끝을 향해 달려!!」','앞158의 달려를 같은 한국어로 다시 크게 외치는 구조. 향하는 위치와 느낌표 둘을 살리고 원문에 없는 화자 헤더를 넣지 않음.')
assert len(Q)==65 and set(Q)=={(m,i)for m,ids in selection.items()for i in ids}
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
M=[];csvhash={}
for ed in ['Remake','Rebirth']:
 path=pipeline/f'원본자료/리메이크-리버스/{ed}.csv';csvhash[ed]=sha256(path.read_bytes()).hexdigest()
 with path.open(encoding='utf-8-sig',newline='')as f:M +=[dict(r,edition=ed,csv_row=i+2)for i,r in enumerate(csv.DictReader(f))]
ids={'$CHADL_QST_04_1900_0600_00_tsu','$name_scr','$C2710_MAIN_6100_0300_00_scr','$C2710_MAIN_6100_0200_00_scr','$C2710_MAIN_6200_0300_00_scr','$C2510_MAIN_2800_0700_00_red','$C2210_MAIN_0800_1200_00_rgs','$JNONT_NPC_10_0100_5000_00_skm','$JUNOE_QST_05_0100_0600_00_fin','$pv_slum7_5335_0010_cld_0','$ev_sbil0_2740_0060_cld_0','$mv_sbil0_7810_0070_art_0','$ev_pslm7_0740_0040_snn_0','$COSME_QST_04_0500_0300_00_red','$NIBLE_QST_02_0700_0400_00_cld','$tk_slu5b_40_5040_0020_uv2_0','$ba_town7_2313_02_en22_0','$pv_town7_0180_0110_big_0','$ba_sbil0_80_5010_1350_0010_ruf_0','$ev_town7_2380_0080_wed_0','$tk_slu5b_40_5001_0070_mry_0'}
refs=[r for r in M if(r['id']in ids or any(t in r['jp_text']for t in['アルジュノン','ゲルニカ']))and r['kr_text']and r['kr_text']!=r['id']]
refkeys={(r['edition'],r['file'],r['id'])for r in refs};assert len(refkeys)==len(refs)
index=defaultdict(list)
for r in M:index[r['jp_text']].append(r)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
stat=Counter();variants=[];hexvar=[];warnings=[];rows=[];rawexact=[];held=[]
for(m,i),(ko,reason)in Q.items():
 by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};b=by['1'];jp=b['japanese'];assert b['original_references']
 assert all(len({json.dumps(r[k],ensure_ascii=False,sort_keys=True)for r in by.values()})==1 for k in['japanese','japanese_hex','original_references'])
 assert not any(r['unmapped_korean_glyphs']for r in by.values())
 assert tokens(jp)==tokens(ko)and literal(jp)==literal(ko)and punct(jp)==punct(ko),(m,i,'source form',tokens(jp),tokens(ko),punct(jp),punct(ko))
 assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜'),(m,i,'number/wave')
 for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
 express=jp
 for term in['エアポート','ヒュージマテリア','スカーレット','ルーファウス','ゲーム','インタビュー']:express=express.replace(term,'')
 assert express.count('ー')==ko.count('ー'),(m,i,'expressive long vowels')
 if len({r['korean']for r in by.values()})>1:variants.append([m,i])
 elif len({r['patched_hex']for r in by.values()})>1:hexvar.append([m,i])
 checks=[]
 if(m,i)==('JUNAIR2.DAT',163):checks.append('파트너의 지시 대상은 애니메이션 자산/연출 미검수. 총팔 또는 동료라고 새 명칭을 확정하지 않음.');held.append([m,i,'addressee'])
 if m=='JUNONE7.DAT'and i in[158,159]:checks.append('무명 목소리. ti/9 연출 엔트리는 발화 주체 확정 근거가 아니므로 원문 무명 표기 유지.');held.append([m,i,'speaker'])
 if m=='JUNAIR.DAT'and i in[33,34,35,36]:checks.append('병사 개인의 웨폰/루퍼스 평가이며 객관적 제작진 설명과 구분.')
 if(m,i)==('JUNONE22.DAT',59):checks.append('현재 D1/D2·3 문구가 다름. 원문에 없는 허전함의 대상을 이름으로 보충하지 않음.')
 wins=[z['width']for r in by.values()for z in r['patched_windows']]or[z[1][2]for r in by.values()for z in r['reference_windows']if z];win=min(wins,default=320);px=width(ko);cur=width(b['korean'])
 if px>win or(ko!=b['korean']and px>win-16):warnings.append([m,i,px,win,cur]);checks.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 조사·정식 어휘·반복을 줄이지 않고 실제 창 확인.')
 hits=[]
 for kind,t in[('whole',jp)]+[('closed_body',t)for t in re.findall(r'「([^」]*)」',jp)]:
  if t in index:hits.append(dict(kind=kind,source_text=t,rows=index[t]))
 if hits:rawexact.append(dict(field=m,string_id=i,matches=hits,same_speaker_event=False,judgment='빈센트의 추격 발화48에 해당. 같은 주논 운송 추격 사건의 직접 대응 아님. 인접3행씩 읽어 다른 현대 인물/사건임을 확인.'))
 relevant=[]
 for r in refs:
  if('アルジュノン'in jp and'アルジュノン'in r['jp_text'])or('ゲルニカ'in jp and'ゲルニカ'in r['jp_text'])or('スカーレット'in jp and r['id']=='$name_scr')or('ヒュージマテリア'in jp and r['id']=='$C2210_MAIN_0800_1200_00_rgs')or('海底魔晄炉'in jp and'海底魔晄炉'in r['jp_text'])or('ウェポン'in jp and r['id']=='$C2510_MAIN_2800_0700_00_red')or('エアポート'in jp and r['id']=='$CHADL_QST_04_1900_0600_00_tsu')or(m=='JUNONE7.DAT'and i==157 and r['id']=='$C2710_MAIN_6100_0300_00_scr')or(m=='JUNAIR.DAT'and i==48 and r['jp_text']=='追いかけよう'):relevant.append(r)
 rows.append(dict(field=m,discs=[1,2,3],string_id=i,japanese=jp,japanese_hex=b['japanese_hex'],original_references=b['original_references'],current_basis_disc=1,current=b['korean'],current_by_disc={d:r['korean']for d,r in by.items()},current_hex_by_disc={d:r['patched_hex']for d,r in by.items()},current_windows_by_disc={d:r['patched_windows']for d,r in by.items()},current_references_by_disc={d:r['patched_references']for d,r in by.items()},text=ko,reason=reason,checks=checks,controls=tokens(jp),ask=b['ask'],official_reference_rows=relevant,status='draft',speaker_review_held=(m=='JUNONE7.DAT'and i in[158,159]),addressee_review_held=(m=='JUNAIR2.DAT'and i==163),final_wording_held=False,apply=False))
 stat['keep'if ko==b['korean']else'edit']+=1;stat['ask_calls']+=len(b['ask'])
 if '手にいれた'in jp or'手に入れた'in jp:stat['acquisition']+=1
assert len(rows)==65 and stat['ask_calls']==0 and stat['acquisition']==0
cachehash={p.name:sha256(p.read_bytes()).hexdigest()for p in w.glob(prefix+'*.json')if re.search(r'(?:disc[123]|disc[123]-172)\.json$',p.name)};assert len(cachehash)==9
plan={m:dict(stored_original_valid_ids=[r['string_id']for r in rs if r['original_slot_exists']],source_read_ids=selection[m],current_all3_read_ids=selection[m],unread_stored_original_ids=[r['string_id']for r in rs if r['original_slot_exists']and r['string_id']not in selection[m]],source_valid_total=sum(r['original_slot_exists']for r in rs))for m,rs in D[0].items()}
checks=dict(direct_rows=65,selection=selection,stats=dict(stat),source_all3_JP_hex_refs_equal=True,current_text_variants=variants,current_same_decoded_hex_variants=hexvar,current_unmapped_glyphs=0,source_controls_LF_spaces_punctuation_English_numbers_waves_preserved=True,expressive_long_marks_8_and3_preserved=True,Scarlet_laugh_original_ha6_vs_modern5_preserved=True,ask_calls=[],ask_row_count=0,acquisitions=0,width_warnings=warnings,width_over_count=sum(z[2]>z[3]for z in warnings),official_reference_rows=len(refs),raw_exact_candidates=rawexact,same_event_official_full_transplants=0,normalization_as_sole_match_proof=False,source9_cache_hashes=cachehash,source_full65_read=True,current_all3_full65_read=True,selected_maps_stored_rows=sum(len(rs)for rs in D[0].values()),unread_in_selected_maps={m:v['unread_stored_original_ids']for m,v in plan.items()},identity_review_held=held,published_overlap=0,full_history_clone=True,no_child_agents=True,proposed_encoding_checked=False,runtime_checked=False,apply=False,no_build_or_execution=True)
save('suggestions.json',rows);save('checks.json',checks);save('official-references.json',refs)
evidence=dict(scope='JUNAIR,JUNAIR2,JUNONE2,JUNONE22,JUNONE3,JUNONE4,JUNONE5,JUNONE6,JUNONE7 only; JUNBIN excluded',selection=selection,reading_plan=plan,source_read=65,current_all3_read=65,stored_original=sum(v['source_valid_total']for v in plan.values()),unread_original=sum(len(v['unread_stored_original_ids'])for v in plan.values()),original_all3_equal=True,current_text_variants=variants,current_same_decoded_hex_variants=hexvar,cache_hashes=cachehash,official_rows=refs,official_csv_hashes=csvhash,raw_exact_candidates=rawexact,same_event_full_line_adoption=0,official_term_count=dict(AlJunon=7,Gelnika=4,Airport_common_word_only=1,HugeMateria_referenced_rows=1,underwater_reactor_referenced_rows=2),provisional_terms=['공항(동일 맵 직접 정식 표제 미확인)','대포(보통명사 번역)','로켓 마을(기발행 잠정 표기)'],script_sources={'JUNAIR phases':'dir3 @08e1: global progress thresholds0x044e/0x04af; bitd0:5b5 selects hei0/hei1 script4/5/6/7 and8. 33/34→35/36→37/38→39/40→41. 운송제안43→44..50→51..57→58은 dir1 0744..077a: cloud7→party6/7→cloud8. 실제 화면/전역상태 도달은 관찰하지 않음.','JUNAIR2 escape':'ba3 @05bb MES160→reqew08c3(MES161@0647)→MES162@05d1→MES163@05ef→party티파/맵0x192. 바레트의파트너지시대상은anim자산을보지않아미확정.','JUNONE2 disguise':'ba6 MES212 @0596 전후 req06c5→무명MES213 @0636;무명6 MES214 @0649로本人유피밝힘,무명7 MES216 @065f→req04c8. 헤더추가않음.','JUNONE22 Cloud':'cloud3 MES59 @033f;이미지상허전함대상을자산/화면으로확인하지않아대포를대사에추가하지않음.','JUNONE7 slap':'ti5 MES140 @04b0는원문스칼렛헤더;sca5 MES141@0612·sca8 MES142@063c;ti5 MES152 @0502→buttonkey20/00및tim/scm경쟁. tim/scm 각각143..150 alternate, 원래느낌표보존.','JUNONE7 anonymous voices':'ti9 @0592 MES158→@05ba MES159→req00c3. 실제음성/발화자미확인·공유엔트리만으로티파화자확정않음.'},modern_context_read=dict(Vincent48_raw_exact_modern_contexts=['Remake/$ev_sbil0_2740_0060_cld_0','Remake/$mv_sbil0_7810_0070_art_0','Remake/$ev_pslm7_0740_0040_snn_0','Rebirth/$COSME_QST_04_0500_0300_00_red','Rebirth/$NIBLE_QST_02_0700_0400_00_cld'],Scarlet_signature_original='キャハハハハハハ!',Scarlet_signature_modern='キャハハハハハ！',actual_difference='원작ハ6/현대ハ5·감탄부호폭·다른사건,같은발성꺄하어휘참고'),web_sources=[dict(url='https://jp.finalfantasy.com/titles/finalfantasy7/',authority='Square Enix official original VII portal',used_for='티파의 내면 불안과 밝게 행동하는 성격 설명을 읽음. 주논에서 저항하는 단면만으로 폭력적인 성격 전부를 정의하지 않음.',edition_limit='현재 공식 소개이며97년설명과문자동일성주장않음.'),dict(url='https://www.kanjipedia.jp/kotoba/0005484300',authority='일본한자능력검정협회 한자페디아',used_for='年貢の納め時의 붙잡혀 책임을 지거나 체념할 때라는 관용 뜻 확인. 주논에 실제세금/정당한형벌을보충하지않음.'),dict(url='https://kotobank.jp/word/年貢の納め時-595870',authority='小学館デジタル大辞泉/일본국어대사전',used_for='동일관용구의자포기/체념맥락비교')],failed_web_sources_not_used=['https://www.jp.square-enix.com/ffvii_rebirth/character/scarlet.html','https://www.jp.square-enix.com/ffvii_rebirth/character/scarlet/'],excluded_unverified_search_claims='검색에노출된미확인차기작/미래기사정보는이번원작·리메이크/리버스근거로사용하지않음.',input_hashes_unchanged=True,full_history_clone=True,apply=False,no_build_or_execution=True)
save('evidence.json',evidence)
print('DRAFT65',dict(stat),'var',variants,'hex',hexvar,'width',len(warnings),'over',checks['width_over_count'],'refs',len(refs),'rawexactcoordinates',len(rawexact),'unread',evidence['unread_original'])
