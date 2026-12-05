from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,csv,re,sys,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'));prefix='parallel-159-forgotten-paths-'
def save(n,o):(w/(prefix+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
D=[L(f'events-extraction-forgotten-capital-disc{d}.json')for d in(1,2,3)];scope=L('forgotten-capital-scope-157.json')['maps'];maps=['LOST1.DAT','LOST2.DAT','LOST3.DAT','LOSLAKE1.DAT','LOSLAKE2.DAT','LOSLAKE3.DAT','SANGO1.DAT','SANGO2.DAT','SANGO3.DAT']
source={(m,r['string_id']):r for m,rs in D[0].items()for r in rs}
A={
0:('잊혀진 도시','같은 장소 忘らるる都의 정식 한국어를 사용. 원문에 없는 현행 뒤 공백은 제거.'),
76:('{CLOUD}\n「{AERITH}의 목소리가 들린 방향……\n 저쪽인가?」','声는 막연한 소리가 아니라 에어리스의 목소리. 들려온 방향을 확인하는 클라우드의 미완의 생각과 물음을 유지.'),
77:('{CLOUD}\n「{AERITH}를 찾아야겠어」','수색을 계속해야 한다는 클라우드의 결심. 이름과 목적격을 보존하고 찾아야된다의 붙임을 정리.'),
78:('{BARRET}\n「어, 어이.\n 잠깐만 기다려 봐」','클라우드를 멈춰 세우며 말을 더듬는 바레트. LOST2/78의 원문 전체도 같아 같은 말로 유지.'),
79:('{BARRET}\n「꼴사납지만, 지쳐 버렸군.\n 어디 한숨 잘 만한 곳을 찾아보자고」','情けねぇが는 외관의 볼품없음보다 지친 자신을 못마땅해하는 자인. 바레트의 허세가 한풀 꺾이는 말투와 한숨 잘 장소를 찾자는 제안을 살림.'),
80:('{TIFA}\n「자, 잠깐만 {CLOUD}」','ち/ちょっと의 말더듬을 잠깐의 첫소리로 옮겨 티파가 조심스럽게 불러 세우는 호흡을 유지.'),
81:('{TIFA}\n「나, 나, 지쳐 버렸어.\n 어디, 쉴 만한 곳을 찾아보지 않을래?」','지쳤음을 꺼내는 티파의 머뭇거림과 동료에게 권하는 질문. 원문 두 쉼을 보존하고 현행의 원문에 없는 있잖아를 덜어 냄.'),
82:('{RED XIII}\n「기, 기다려 줘」','짧게 더듬으며 기다려 달라는 어린 레드의 부탁. 같은 원작 발화 LOST2/82와 통일.'),
83:('{RED XIII}\n「나, 이제 녹초가 됐어.\n 어디서, 잠깐만 쉬게 해 줘」','ヘトヘト는 술 취한 헤롱헤롱이 아니라 기진맥진함. 쉬게 해 달라는 솔직하고 어린 말투를 살림.'),
84:('{CID}\n「어……어이, {CLOUD}」','두 번 끊기는 첫 부름과 뒤의 쉼표를 보존. 시드도 지친 탓에 바로 크게 호통치지 못하는 말이다.'),
85:('{CID}\n「쪽팔린 얘기지만, 지쳐 버렸다고.\n 어디서, 잠깐 눈 좀 붙이게 해 줘」','はずかしながら의 자존심 상한 자인을 시드의 투박한 구어로 옮김. 쉬고 가고 싶다는 우회보다 잠을 좀 자게 해 달라는 요청을 보존.'),
86:('{YUFFIE}\n「아〜, 이젠 싫어!!」','피곤해서 투덜대는 유피의 즉각적인 거부. あ〜의 늘임과 느낌표 둘을 유지. もー는 もう의 말투 표기라 임의 장음 대시를 한국어에 덧붙이지 않음.'),
87:('{YUFFIE}\n「나, 지쳤다고〜!\n 따뜻한 침대에서 재워 주지 않으면\n 이제, 한 발짝도 안 움직일 거야!」','따뜻한 침대를 요구하며 버티는 유피. 動かない는 움직일 수 없다는 무능력이 아니라 안 움직이겠다는 고집으로 옮김. 아타이 표기는 원문에 보존하고 별도 인물·성격으로 확정하지 않음.'),
88:('{CAIT SITH}\n「자, 잠깐만 기다려 줘〜요」','말더듬과 늘인 부탁을 캐트시의 부드러운 존댓말에 담음. 특정 한국 지역 사투리를 새로 고정하지 않음.'),
89:('{CAIT SITH}\n「저, 지쳐 버렸네요.\n 미안하지만, 어디서 좀 쉬게 해 주세요」','わて의 자칭은 저로 옮기고 지쳤다는 고백과 사과 섞인 부탁을 구별. 쉬어도 되는지의 질문으로 바꾸지 않음.'),
90:('{VINCENT}\n「기다려라, {CLOUD}」','빈센트의 짧고 절제된 제지. 다음의 긴 침묵과 피곤하다는 한마디가 대비되도록 명령을 늘리지 않음.'),
91:('{VINCENT}\n「……{PAUSE}피곤하다」','말줄임 뒤 실제 PAUSE를 지킨다. 유난히 짧은 피곤하다는 말이 빈센트의 건조한 웃음을 만드는 현행 표현을 유지.')}
B={i:(A[i][0],A[i][1]+' LOST1의 같은 원문 전체와 같은 번역.')for i in[0,77,78,80,82,84,86,88,90]}
B[0]=A[0]
B.update({
123:('{BARRET}\n「그쪽으로 가면\n 북쪽 산으로 빠져 버려.\n 어서 {AERITH}를 찾자고」','수색과 다른 북쪽 산길로 빠지려는 클라우드를 바레트가 거칠게 말림. 북쪽 산과 에어리스 수색의 방향 차이를 모두 보존.'),
124:('{TIFA}\n「그대로 가면, 북쪽 산으로 나가게 돼.\n {AERITH}는 그쪽에\n 없지 않을까?」','티파는 북쪽 산길이라는 사실 뒤 에어리스가 없을 것이라는 생각을 질문으로 제시. 에어리스 자체가 그쪽이 아니라는 현행의 모호함을 바로잡음.'),
125:('{RED XIII}\n「그쪽은, 북쪽 산으로 가는 길이야.\n {AERITH}를 찾는 거라면, 방향이 달라」','길의 목적지와 수색 방향이 다르다는 레드의 직설. 이름 뒤 목적격도 갖춰 불필요하게 말을 줄이지 않음.'),
126:('{CID}\n「설산에서 스키라도 탈 작정이냐?\n {AERITH}를 찾을 거라면\n 그쪽은 아니잖아, 엉!」','雪山의 눈을 복원하고 시드의 핀잔과 거친 확인을 살림. 마지막 え!는 원문처럼 느낌표만 두어 현행의 추가 물음표를 제거.'),
127:('{YUFFIE}\n「{AERITH}를 찾는 거잖아!\n 설산 쪽으로 가서, 어〜쩌자는 거야!\n 최〜악!」','설산으로 가는 선택을 비난하는 유피. ど〜와 サイテ〜 두 늘임을 각각 되살리고 雪山의 눈도 누락하지 않음.'),
128:('{CAIT SITH}\n「{CLOUD} 씨\n 그쪽은 북쪽 산으로 가는 길이에요」{NEW}\n「{AERITH} 씨가 기다리고 있어요.\n 얼른, 찾으러 가죠」','캐트시는 씨 호칭을 지키며 길을 알려 주고 수색을 재촉. 이름 뒤 띄어쓰기·원문 페이지를 보존하고 앞뒤 존대 종결을 자연스럽게 달리함.'),
129:('{VINCENT}\n「이건 북쪽 산으로 향하는 길이다.\n {AERITH}를 찾는 건\n 벌써 포기했나?」','これは의 길 확인 뒤 벌써 수색을 포기했냐고 묻는 빈센트의 차가운 한마디. 현행 네 줄을 원문 세 줄로 복원.'),
130:('{BARRET}\n「세피로스는……어느 쪽이냐?」','에어리스 수색 제지와 다른 후속 북행 장면의 동료 반응. どっち의 방향 질문을 바레트의 짧은 말투로 유지.'),
131:('{TIFA}\n「세피로스는……\n 어느 쪽으로 갔을까?」','티파의 조용한 추측과 물음을 살린 현행 표현 유지.'),
132:('{RED XIII}\n「세피로스는……\n 어느 쪽으로 갔으려나?」','레드가 행방을 궁금해하는 어린 말투는 현행 유지. 티파와 화자·원문 어미가 다름을 무시해 한 문장으로 합치지 않음.'),
133:('{CID}\n「……어느 쪽으로 간 거냐?\n 세피로스 그 자식은」','뒤에 붙은 セフィロスの野郎はよ를 세피로스 그 자식은으로 남겨 시드의 험한 부름과 도치 호흡을 살림.'),
134:('{YUFFIE}\n「으〜음……\n 세피로스, 어느 쪽이지?」','え〜っと의 망설임을 일본어 에로 두지 않고 자연스러운 으음으로 옮김. 늘임·쉼표·물음은 보존.'),
135:('{CAIT SITH}\n「세피로스는\n 어느 쪽으로 간 걸까요?」','캐트시의 공손하고 가벼운 추측은 현행 유지.'),
136:('{VINCENT}\n「세피로스……\n 어디로 향했나?」','向かった의 향한 방향을 유지하고 빈센트의 절제된 질문으로 옮김.'),
137:('{BARRET}\n「이봐, 괜찮아?」','클라우드가 이상 반응을 보인 뒤 건네는 걱정. 방향을 묻는 이전 말과 달리 상태를 확인하는 바레트의 직접적인 부름.'),
138:('{TIFA}\n「{CLOUD}!\n 정신 차려!!」','티파의 다급한 제지와 느낌표 둘을 그대로 유지. 세피로스의 깨우라는 명령과는 역할이 다름.'),
139:('{RED XIII}\n「괘, 괜찮아?」','레드의 걱정 섞인 말더듬을 자연스러운 현재 어휘로 유지하고 쉼표 뒤 공백 정리.'),
140:('{CID}\n「어, 어이!\n 괜찮냐?」','말을 더듬어 부른 뒤 상태를 묻는 시드의 투박한 걱정. 원문의 첫 느낌표와 마지막 물음을 지킴.'),
141:('{YUFFIE}\n「자, 잠깐!\n 정신 좀 차려」','다급하게 멈춰 세우는 유피의 반응. 시선만 돌리라는 뜻으로 낮추지 않고 정신을 차려 달라는 요청 유지.'),
142:('{CAIT SITH}\n「{CLOUD} 씨!\n 괜찮으세요?」','씨 호칭을 지키며 상태를 묻는 캐트시의 존댓말. 특정 한국 지방 어미를 덧붙이지 않음.'),
143:('{VINCENT}\n「……괜찮나?」','침묵 뒤 짧게 안부를 묻는 빈센트의 현행 말투 유지.'),
144:('{CLOUD}\n「세피로스가 말했어……\n {CYAN}【북쪽을 향한다】{WHITE}……{CYAN}【설원 너머】{WHITE}라고……」','세피로스의 말 일부를 기억해 북행을 확인. ANCNT3/96의 北を目指すのみ/雪原の向こう 발화와 연결하되 원문의 색상 두 쌍·【】·침묵을 보존. と는 방향 조사 으로가 아니라 인용의 라고로 옮김.'),
145:('{CLOUD}\n「……윽」','말줄임 뒤 갑작스러운 신음을 한국어로 옮김. 부위나 정신 조작의 실제 주체를 이 짧은 대사에 덧붙이지 않음.'),
146:('{CLOUD}\n「그래……」','동료들이 괜찮냐고 묻고 난 뒤의 ああ는 신음보다 짧은 응답으로 읽음. 다른 화자의 다른 사건에 있는 같은 단문과 자동으로 통째 대응시키지 않음.')})
C={
4:A[0],
5:('『오로라의 팔찌』를 손에 넣었다!','極光の腕輪의 같은 장비 정식 한국어 전체명은 두 CSV와 공식 관련작 공개 자료에서 직접 확보하지 못해 현행 명칭을 잠정 유지. 획득은 사용자 정본.'),
28:('부겐하겐\n「여기는……」','원작에 명시된 화자와 장소를 짚는 부겐하겐의 말. 현재D1 해독과 D2/3의 자연스러운 한글은 모두 원문과 따로 보존.'),
29:('부겐하겐\n「오오……분명히……」','무언가 확인한 듯한 부겐하겐의 끊긴 감탄. 분명한 사실의 내용이나 해독 성공 여부를 더해 설명하지 않음.'),
30:('{CLOUD}\n「뭔가 알 것 같아?」','わかりそう의 앞으로 알아낼 수 있을 듯한 가능성을 묻는다. 이미 해독했다고 단정하거나 무엇을 알았냐는 과거 질문으로 바꾸지 않음.'),
31:('부겐하겐\n「……시간을 좀 주겠나?」','지식을 전지적으로 즉답하는 인물로 만들지 않고 잠시 생각할 시간을 구하는 노학자의 말투를 유지.'),
77:('부겐하겐\n「저기 있는 게 오르골일세.\n 저기서 열쇠를 쓰는 게야」','아저쪽 오르골과 열쇠를 쓸 장소를 가리키는 노학자의 설명. 아직 이 줄에서 말하지 않은 열쇠의 명칭은 보충하지 않음.'),
87:('부겐하겐\n「내가 열쇠를 꽂고 오겠네.\n 자네들은 여기 있게」{NEW}\n「그리고 무슨 일이 일어나는지\n 똑똑히 지켜보는 게야」','부겐하겐이 열쇠를 꽂고 일행에게 관찰을 부탁한다. 일행의 이동·실제 연출은 대사 이상으로 확정하지 않고 두 페이지·줄 수를 유지.'),
88:('부겐하겐\n「자, 안으로 들어가게.\n 거기에 있는 건 희망일까……\n 아니면……」','아직 보지 않은 것에 대한 희망과 다른 가능성을 미완으로 남김. 절망이라는 반대말을 번역자가 완성하지 않음.'),
114:('{CAIT SITH}\n「자, 잠깐만요!」','ちょ/ちょっと의 말더듬을 한국어의 잠깐 첫소리로 옮김. 갑작스러운 소식에 끼어드는 캐트시의 존댓말.'),
115:('{CLOUD}\n「뭐야?」','갑작스러운 부름을 받아 무슨 일인지 묻는 짧은 클라우드의 반응.'),
116:('{CAIT SITH}\n「소곤소곤……\n(죄송해요)\n(좀, 깜짝 놀라서요)」','ヒソヒソ는 속삭임. 괄호 두 쌍·들여쓰기 없는 괄호행·말줄임을 원문대로 보존하고 원문에 없는 끝말 설명을 추가하지 않음.'),
117:('{CLOUD}\n「왜 그래?」','どうした의 상대 상태를 묻는 핵심 표현을 기존 원작 반복과 같은 왜 그래로 유지.'),
119:('{CAIT SITH}\n「주논의 캐넌이\n 사라졌던 거 기억하세요?\n 그거, 실은 루퍼스가 옮긴 거예요」','정식 주논·루퍼스와 같은 주논 무기를 가리킨 리버스 魔晄キャノン의 캐넌 어휘를 사용. 원작의 짧은 キャノン에 없는 마황은 보충하지 않음. 다른 적의 버스터 캐넌은 이 대포의 동일 대상 근거가 아님.'),
120:('{CLOUD}\n「옮겼다고? 그렇게 큰 걸……?\n 어디로……? 왜?」','큰 무기를 옮겼다는 말에 반문한 뒤 장소와 이유를 따로 묻는 클라우드의 빠른 질문을 보존.'),
121:('{CAIT SITH}\n「루퍼스는 그걸로 세피로스를\n 쓰러뜨릴 작정이거든요」','루퍼스의 의도를 알고 전하는 캐트시의 설명. 작정이라는 원문의 단정을 추측인 것 같아요로 약화하지 않음.'),
122:('{CAIT SITH}\n「저 대포는 휴지 마테리아의 힘으로\n 움직입니다. 그런데 휴지 마테리아는\n 로켓 작전에 써 버렸으니까요」{NEW}\n「이제 저 대포는 그대로 두면\n 쓸 수가 없거든요.\n 그래서 옮긴 거예요」','원작의 작동 원리·로켓 작전 사용·그대로는 쓸 수 없음·이동이라는 인과를 모두 유지. 같은 거든요의 반복은 기능별 종결로 다듬고 휴지 마테리아는 정식 띄어쓰기. 리버스의 인공생성 기술 등 설정을 덧붙이지 않음.'),
123:('{CAIT SITH}\n「마테리아의……아니 마황의 힘을\n 최대한 집중시킬 수 있는 곳으로……」','마테리아라고 했다가 마황으로 스스로 고치는 호흡을 보존. 힘을 집중할 장소를 말하는 미완의 단서를 지리 해설로 완성하지 않음.'),
124:('{CLOUD}\n「그래서, 그곳이 어디라는 거야!?」','앞의 에두르는 장소 설명에 클라우드가 답을 재촉한다. 그곳이라는 지시 대상을 살리고 물음·느낌표 순서를 유지.')}
P={'LOST1.DAT':A,'LOST2.DAT':B,'LOST3.DAT':{0:A[0]},'LOSLAKE1.DAT':C,'LOSLAKE2.DAT':{8:A[0]},'LOSLAKE3.DAT':{53:('부겐하겐\n「껄껄껄!」','기존102·104·109와 사용자 기준의 껄껄껄을 유지. Rebirth $C2910_MAIN_5100_0100_00_bgh의 ホーホーホウ！→껄껄껄!도 직접 확인. 원작은 ASCII!, 공식은 전각！로 문구는 같고 부호만 다르며 다른 사건의 같은 인물 시그니처 참고. 일본어 ホーホーホウ를 한국어에 호-호-호우로 기계 치환하지 않음. 원문의 느낌표는 보존.')} ,'SANGO1.DAT':{9:('산호 계곡','サンゴの谷의 뜻과 현행 지도명을 유지한 잠정 표제. 같은 장소의 정식 한국어 직접 출전은 미확인.'),24:('『물의 반지』를 손에 넣었다!','같은 水の指輪 액세서리의 정식 한국어 직접 출전 미확인. 자연스러운 현행 뜻 번역을 잠정 유지하고 사용자 획득 정본 적용.')} ,'SANGO2.DAT':{1:('산호 계곡','SANGO1/9와 같은 원작 지도명을 같은 한국어로 유지. 정식 한국어 직접 출전 미확인 잠정.')} ,'SANGO3.DAT':{4:('잊혀진 도시','원문 표제는 サンゴの谷가 아니라 忘らるる都. 현재 산호 계곡을 그대로 두지 않고 정식 잊혀진 도시로 바로잡음.'),6:('『사모』를 손에 넣었다!','시드 무기 蛇矛의 같은 대상 정식 한국어 직접 근거는 미확인. 기존 한자음 사모를 잠정 유지하고 획득 정본 적용.')}}
assert all(set(P[m])==set(scope[m])for m in maps)and sum(map(len,P.values()))==77
for i in[77,78,80,82,84,86,88,90]:assert source['LOST1.DAT',i]['japanese']==source['LOST2.DAT',i]['japanese']and P['LOST1.DAT'][i][0]==P['LOST2.DAT'][i][0]
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
helper=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(helper[helper.index('font=read_glyph_source'):helper.index('load=lambda n:')])
cache_names=[f'events-extraction-forgotten-capital-disc{d}.json'for d in(1,2,3)]+[f'forgotten-capital-{part}-disc{d}-157.json'for d in(1,2,3)for part in['topology','event-scripts']];cache_hashes={n:sha256((w/n).read_bytes()).hexdigest()for n in cache_names}
allmodern=[]
for ed in['Remake','Rebirth']:
 for n,r in enumerate(csv.DictReader((pipeline/'원본자료/리메이크-리버스'/f'{ed}.csv').open(encoding='utf-8-sig',newline='')),2):allmodern.append({'edition':ed,'csv_row':n,**r})
refids={'$C3510_MAIN_2200_0110_00_vin','$C3510_MAIN_2300_0300_00_red','$C2910_MAIN_1700_0300_00_bgh','$C2910_MAIN_0800_0800_00_mma','$C2910_MAIN_5100_0100_00_bgh','$C2210_MAIN_5500_1400_00_mfa','$C2210_MAIN_4220_1500_00_snk','$tk_slum7_6210_0040_cs46_0','$ev_sbil0_5030_0100_blt_0','$C2210_MAIN_0800_1200_00_rgs','$C2510_MAIN_1500_1110_00_ruf','$C2710_MAIN_1800_1900_00_cat','$WORLD_PCV_01_0300_2500_00_cat'}
refs=[{k:r.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for r in allmodern if r['id']in refids];assert refids<={r['id']for r in refs}
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
literal=lambda t:re.findall(r'[A-Za-z]+(?:[ ._\x27/-]+[A-Za-z0-9]+)*',re.sub(r'\{[^{}]*\}','',t))
rows=[];var=[];hexvar=[];warn=[];stats=Counter();rawmatch=[]
for m in maps:
 for i in scope[m]:
  r=source[m,i];jp=r['japanese'];ko,why=P[m][i];by={str(d+1):next(z for z in D[d][m]if z['string_id']==i)for d in range(3)}
  for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(z[k],ensure_ascii=False,sort_keys=True)for z in by.values()})==1
  assert tokens(jp)==tokens(ko)and punct(jp)==punct(ko)and literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'controls/punctuation/English/numbers',punct(jp),punct(ko))
  assert jp.count('〜')==ko.count('〜'),(m,i,'waves')
  for fn in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'space')
  checks=[]
  if len({z['korean']for z in by.values()})>1:var.append([m,i]);checks.append('현재 한글의 디스크별 차이를 모두 보존. 추출 읽기와 실제 게임 화면 오류는 구별.')
  elif len({z['patched_hex']for z in by.values()})>1:hexvar.append([m,i])
  assert not any(z['unmapped_korean_glyphs']for z in by.values())
  wins=[v['width']for z in by.values()for v in z['patched_windows']]or[v[1][2]for z in by.values()for v in z['reference_windows']if v];win=min(wins,default=320);px=width(ko);cur=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warn.append([m,i,px,win,cur]);checks.append(f'기본 이름 글꼴 추정{px}px/현행 세 디스크 최소 창{win}px. 조사·원문 호흡을 줄이지 않고 폭 확인 필요.')
  if m=='LOST2.DAT'and i==144:checks.append('ANCNT3/96의 북행 선언과 원작 내부 연결. 후속 해당 줄 번역과 인용 어휘 정렬 검토 필요.')
  if m.startswith('SANGO')or m=='LOSLAKE1.DAT'and i==5:checks.append('같은 장소/아이템의 정식 한국어 전체명 근거가 없으면 잠정. 忘らるる都는 공식 직접 확인.')
  closed=re.findall(r'「([^「」]*)」',jp);exact=[q for q in allmodern if q['jp_text']and(q['jp_text']==jp or q['jp_text']in closed)]
  if exact:rawmatch.append({'field':m,'string_id':i,'candidates':[{k:q.get(k)for k in['edition','csv_row','file','id','jp_actor','kr_actor','jp_text','kr_text']}for q in exact]})
  use=[q for q in refs if('忘らるる都'in jp and q['jp_text']=='忘らるる都'or'ブーゲンハーゲン'in jp and'ブーゲンハーゲン'in q['jp_text']or'ジュノン'in jp and'ジュノン'in q['jp_text']or'ルーファウス'in jp and'ルーファウス'in q['jp_text']or'キャノン'in jp and'キャノン'in q['jp_text']or'ヒュージマテリア'in jp and'ヒュージマテリア'in q['jp_text']or'ホーホーホウ'in jp and q['id']=='$C2910_MAIN_5100_0100_00_bgh'or'{CAIT SITH}'in jp and q['jp_actor']=='ケット・シー')]
  provisional=(m=='LOSLAKE1.DAT'and i==5)or(m=='SANGO1.DAT')or(m=='SANGO2.DAT')or(m=='SANGO3.DAT'and i==6)
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:z['korean']for d,z in by.items()},'current_hex_by_disc':{d:z['patched_hex']for d,z in by.items()},'current_windows_by_disc':{d:z['patched_windows']for d,z in by.items()},'current_references_by_disc':{d:z['patched_references']for d,z in by.items()},'text':ko,'reason':why,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':use,'status':'draft-provisional-name'if provisional else'draft','final_wording_held':False,'apply':False})
  stats['keep'if ko==r['korean']else'edit']+=1
  if re.search('手に[い入]れた!',jp):assert'손에 넣었다!'in ko;stats['acquisition']+=1
assert len(rows)==77 and stats['acquisition']==3 and not any(r['ask']for r in rows)and len(var)==27 and hexvar==[]
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in cache_hashes.items())
save('suggestions.json',rows)
save('checks.json',{'selected_rows':77,'selected_by_field':{m:scope[m]for m in maps},'stats':dict(stats),'ask_rows':0,'ask_calls':0,'acquisition':3,'source_full_text_read77':True,'current_all3_full_text_read77':True,'original_all3_JP_hex_refs_equal':True,'current_text_variants':var,'current_same_decoded_hex_variants':hexvar,'current_unmapped_glyphs':0,'source_controls_newlines_spaces_punctuation_original_English_numbers':True,'source_wave_marks_preserved':True,'pause_LOST1_91_preserved':True,'same_full_JP_reprise_LOST1_LOST2_8_pairs_equal_KR':True,'source_SANGO3_4_title_restored':True,'Bugenhagen_laugh_existing_canonical_keolkeolkeol':True,'width_warnings':warn,'raw_exact_candidates':rawmatch,'official_reference_rows_saved':len(refs),'same_event_official_full_utterance_transplants':0,'normalization_as_sole_exact_match_proof':False,'source_cache_hashes_unchanged':cache_hashes,'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True})
selectedslots={m:len(D[0][m])for m in maps};selectedread={m:scope[m]for m in maps};unread={m:[r['string_id']for r in D[0][m]if r['string_id']not in scope[m]]for m in maps}
save('evidence.json',{'scope':selectedread,'selected77_only_full_text_read':True,'selected_map_stored_slots':selectedslots,'unread_outside_active_selection':unread,'unread_other8_extracted_fields':'BONEVIL/BONEVIL2/LOSIN1/LOSIN2/LOSIN3/LOSINN/SLFRST1/SLFRST2은 담당 제외; 번역/전문독해 주장하지 않음.','official_rows':refs,'official_reference_tables_scanned':{'Remake':29868,'Rebirth':22322},'raw_exact_candidates':rawmatch,'same_event_full_transplants':0,'normalization_as_sole_proof':False,'source_cache_hashes':cache_hashes,'script_read_ranges':{'LOST1.DAT':['0x0360~0x05e1및각선정MES참조'],'LOST2.DAT':['0x0418~0x071f','0x0720~0x0b40'],'LOSLAKE1.DAT':['0x0738~0x09f1','0x0c3b~0x0d20'],'LOSLAKE3.DAT':['0x0281~0x0359']},'script_evidence':{'LOST1_rest':'각 동료의 제지78/80/82/84/86/88/90 뒤 피로/휴식79/81/83/85/87/89/91로 이어지는 개별 actor 참조. 한 사람이 연속 전부 말하는 장면 아님.','LOST2_north':'cloud7 0x05c2~0x06c3에 동료별130~136/이상반응145, cloud8 0x06c4~0x071f에146→144. 각각 동료걱정137~143은 actor script6 MES. 사후 북행의 자아/조종 주체를 소스만으로 확정하지 않음.','LOSLAKE1_late':'story 값0x056f/0x0575/0x0576/0x0577의 조건,77열쇠설명→87삽입→88진입,0x091d~0x09e2에Cait/Cloud대포이전대화. 세 디스크 코드 동일.','LOSLAKE1_optional_Cait_in_party':'0x0910 prtyq 06 10 뒤114와skip가 있어파티조건에따라첫부름분기. 원본명령만으로화면표시전부확정하지않음.'},'linked_original_reprise':{'draft_location':['LOST2.DAT',144],'reference_location':['ANCNT3.DAT',96],'source_reference':'MES0x03df cef3; 전체인덱스의동일저장문구에는다른맵미참조복사본도있으므로실제참조와구별','quoted_JP':['北を目指す','雪原の向こう'],'draft_KR':['북쪽을 향한다','설원 너머'],'context_source_full_text_read_for_this_link':True},'provisional_names':['サンゴの谷→산호 계곡','極光の腕輪→오로라의 팔찌','水の指輪→물의 반지','蛇矛→사모'],'official_web_search_limit':'Square Enix/EC/CC 관련 공개 페이지 검색에서 이3아이템의같은대상정식한국어직접근거를확보하지못함. 팬공략/다른게임동명장비/공식포럼사용자글을공식한국어근거로채택하지않음.','current_text_variants':var,'same_decoded_hex_variants':hexvar,'no_existing_output_or_progress_writes':True,'runtime_checked':False,'apply':False,'no_build_or_execution':True})
print('159',len(rows),dict(stats),'currentvar',len(var),'hexonly',len(hexvar),'width',len(warn),'over',sum(z[2]>z[3]for z in warn),'rawmatchcoords',len(rawmatch),'refs',len(refs),'sourcecache9unchanged')
