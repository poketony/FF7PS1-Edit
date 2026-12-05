from pathlib import Path
import json,re,csv,sys,hashlib
from collections import Counter,defaultdict
root=Path.cwd(); work=root/'work'; prefix='parallel-152-temple-entry-'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
cache={d:load(work/f'events-extraction-ancients-temple-disc{d}.json') for d in (1,2,3)}
selection={m:load(work/'ancients-temple-scope-152.json')['maps'][m] for m in ['JTEMPL.DAT','JTMPIN1.DAT','JTMPIN2.DAT','JTEMPLB.DAT']}
rows={(m,r['string_id']):r for m,ids in selection.items() for r in cache[1][m] if r['string_id'] in ids}
assert len(rows)==94
protected=[work/f'{base}-disc{d}{tail}.json' for d in (1,2,3) for base,tail in [('events-extraction-ancients-temple',''),('ancients-temple-topology','-152'),('ancients-temple-event-scripts','-152')]]
reference_dir=root.parent/'Pipeline/원본자료/리메이크-리버스'
protected.extend(reference_dir/f'{ed}.csv' for ed in ['Remake','Rebirth'])
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
refs=[]; official=[]
for ed in ['Remake','Rebirth']:
 with (reference_dir/f'{ed}.csv').open(encoding='utf-8-sig',newline='') as f:
  erows=list(csv.DictReader(f))
 for x in erows:official.append(dict(edition=ed,**{k:x[k] for k in ['file','id','jp_actor','kr_actor','jp_text','kr_text']}))
assert Counter(r['edition'] for r in official)=={'Remake':29868,'Rebirth':22322}
by_id={r['id']:r for r in official}
plans={}
def T(m,i,text,reason,checks=None,refids=None,held=False):
 k=(m+'.DAT',i); assert k in rows and k not in plans,k
 plans[k]={'text':text,'reason':reason,'checks':checks or [],'refids':refids or [],'held':held}
def K(m,i,reason,checks=None,refids=None): T(m,i,rows[m+'.DAT',i]['korean'],reason,checks,refids)
name_ref='$C3230_MAIN_4800_0400_00_tsu'; key_ref='$C3210_MAIN_2200_0100_00_cld'; black_ref='$C3010_MAIN_2600_0900_00_ntk'
for m in ['JTEMPL','JTMPIN1','JTMPIN2','JTEMPLB']:
 T(m,0,'고대종의 신전','같은 원작 지도명은 같은 정식 한국어로 유지. 리버스 청의 신전 설명에서 古代種の神殿의 표기를 직접 확인했다.',refids=[name_ref])
T('JTEMPL',1,'{AERITH}\n「여기…… 고대종의 신전……」{NEW}\n「나, 알겠어……\n 느껴져……\n 떠도는…… 고대종의 의식이」','わかる와 感じる를 한 번의 느낀다는 말로 합치지 않고 차례로 알아차리고 감지하는 세 호흡을 복원. 意識는 의식으로 옮겨 다음 행의 意志와 구별한다.',['별과 말할 능력이 있다는 일반 설정을 모든 말을 정확히 이해한다는 전지성으로 확대하지 않음.'],[name_ref])
T('JTEMPL',2,'{AERITH}\n「죽어서, 별과 하나가 될 수 있는데\n 의지의 힘으로 남아 있어……」{NEW}\n「미래를 위해서?\n 우리를 위해서?」','意志の力의 의지를 1의 의식과 구별. 미래와 일행을 위한 것인지 묻는 두 질문을 사실 서술로 고치지 않는다.')
K('JTEMPL',3,'클라우드가 뜻을 알아들을 수 있는지 묻는 두 질문은 자연스러운 현재 표현 유지.',['현재 글자는 3장 같지만 D1과 D2·3의 줄 전환 관련 바이트가 다름. 정확한 patched_hex를 별도 보존.'])
T('JTEMPL',4,'{AERITH}\n「불안해……\n 그래도, 기쁜 걸까?」','불안을 느낀 뒤 기쁨일지 되묻는 감지의 불확실성. 보인다는 시각 판단을 덧붙이지 않고 でも 뒤의 쉼과 물음을 보존.')
T('JTEMPL',5,'「내가, 와서?\n 미안해…… 모르겠어」','에어리스가 자신이 온 까닭인지 묻고 모른다고 사과하는 미완의 감정. 첫 쉼표까지 복원하며 1에서 의식을 느낀 것과 말뜻을 모두 아는 것은 다름을 남긴다.')
T('JTEMPL',6,'{AERITH}\n「빨리, 가자\n 안에 들어가고 싶어!」','ねえ의 재촉을 가자는 구어적 권유로 옮겨 안으로 이끌리는 에어리스의 조급함을 살림. 원래 쉼표와 한 문장 호흡을 유지.')
T('JTEMPL',7,'검은 망토\n「키……스……톤……」{NEW}\n「신전의…… 문을…… 열어……」','이름을 못 밝힌 검은 망토의 끊긴 열쇠 이름. 정식 키스톤을 세 토막으로 남기고 원래 남자라고 부르지 않은 화자 표기를 임의 확장하지 않는다.',refids=[key_ref])
T('JTEMPL',8,'검은 망토\n「흑…… 마테리아……」','정식 흑 마테리아 표기와 원문 검은 망토 표기를 적용하고 끊기는 발성을 유지.',refids=[black_ref])
K('JTEMPL',9,'보라는 짧은 에어리스의 주의 환기. 현재의 저기 봐는 자연스러운 지시이므로 유지.')
T('JTEMPL',10,'{TIFA}\n「9번.\n 여기에도 문신한 남자가 있네」','ここにも의 여기에도를 자연스럽게 살리고 티파의 관찰과 남자라는 지칭을 보존. 다른 동료의 문구와 무조건 합치지 않는다.')
K('JTEMPL',11,'바레트의 전언 だとよ와 목이라는 구체적 문신 위치를 살린 현재 문구 유지.')
K('JTEMPL',12,'레드XIII가 9번을 알아보고 문신이 있다고 덧붙이는 현재의 부드러운 말투 유지.')
K('JTEMPL',13,'캐트시의 놀람과 가벼운 존대가 자연스러워 유지. 원작 사투리를 근거 없이 특정 한국 지역 사투리로 확정하지 않는다.')
T('JTEMPL',14,'{YUFFIE}\n「이 사람도 문신이 있어!\n 으〜음, 9번인가」','え〜と의 늘인 망설임과 쉼표를 살려 번호를 읽는 유피의 가벼운 말맛을 복원. 원문에 없는 물음표는 넣지 않는다.')
T('JTEMPL',15,'{CID}\n「어이, 문신을 새겼잖아.\n 9번, 이래」','してやがる의 거친 관찰을 문신을 새겼다는 말로 살림. 숫자를 읽고 전언을 잇는 쉼표와 원작의 마침표를 유지.')
K('JTEMPL',16,'빈센트의 짧고 담담한 문신 확인은 현재 문구가 적절해 유지.')
T('JTMPIN1',1,'{AERITH}\n「앗! 청!」','다급한 알아봄과 정식 청 표기 유지. 현대의 청!과 호명은 같으나 원작에는 あっ!가 추가되어 있다.',refids=['$name_tsu','$C3330_MAIN_0200_0100_00_art'])
T('JTMPIN1',2,'{CLOUD}\n「턱스의 청인가!?」','신원 확인의 か를 클라우드의 짧은 놀란 반문으로 살림. 정식 턱스·청 표기 사용.',refids=['$name_tsu','$ev_slum7_8010_0040_cld_0'])
K('JTMPIN1',3,'부상당한 청의 억눌린 신음과 당했다는 건조한 인정이 자연스러워 유지.',refids=['$name_tsu'])
T('JTMPIN1',4,'청\n「세피로스가…… 찾고 있는 건\n ……약속의 땅이 아니다……」','부상 중에도 세피로스의 목적을 정정하는 청의 절제된 단정. 捜す를 찾고 있다는 진행으로 살리고 사사로운 친근한 말끝으로 평준화하지 않는다.',refids=['$name_tsu','$name_sep','$ev_sbil0_2470_0170_pre_0'])
T('JTMPIN1',5,'{CLOUD}\n「세피로스?\n 안에 있는 건가!?」','세피로스라는 이름을 되묻고 신전 안에 있는지 확인하는 두 단계 반문. 클라우드의 단호한 구어 어미를 사용.',refids=['$name_sep'])
T('JTMPIN1',6,'청\n「직접……\n 확인해 봐라……」','自分で를 직접으로 두고 다친 청이 스스로 확인하라고 이르는 무뚝뚝한 말투. 원문 두 차례 끊김 유지.',refids=['$name_tsu'])
T('JTMPIN1',7,'청\n「젠장……」{NEW}\n「{AERITH}를… 놓아준 게\n 불운…의…… 시작…이었지…」{NEW}\n「사장님은…… 판단을\n 그르……치셨다……」','ケチのつきはじめ는 불운의 시작. 내용을 한숨 두 번으로 매끈하게 줄이지 않고 한두 점 말줄임표의 수와 단어 중간에 걸리는 부상자의 호흡을 복원했다. 사장에 대한 회사원의 높임은 남기고 두 페이지의 끝말을 이었지/치셨다로 달리해 무심한 반복을 피한다.',['리버스의 이 장면은 약속의 땅 질문과 회사 보고로 전개된다. 원작의 에어리스 석방·사장 판단 문구를 지우지 않음.'],['$name_tsu','$C3330_MAIN_0200_1300_00_tsu'])
T('JTMPIN1',8,'{AERITH}\n「당신들, 잘못 알고 있어」{NEW}\n「약속의 땅, 당신들이 생각하는 것과는\n 달라」','かんちがい와 ちがうもの의 단호한 정정을 에어리스의 쉬운 말로 이어감. 같은 끝말을 반복하지 않고 원문의 두 쉼표를 살렸다.',refids=['$ev_sbil0_2470_0170_pre_0','$C3330_MAIN_0200_0600_00_art'])
T('JTMPIN1',9,'{AERITH}\n「그리고, 난, 협력 같은 건 안 할 거니까」{NEW}\n「어느 쪽이든, 신라에는\n 승산이 없었던 거야」','협력을 거절하고 어느 경우든 신라에게 승산이 없다고 못 박는 에어리스. 지금 상처를 입은 사람을 걱정하는 마음과 조직에 대한 선긋기를 동시에 남긴다.')
T('JTMPIN1',10,'청\n「하하…… 매섭군.\n {AERITH}……다운…… 말이다」','에어리스다운 직설을 인정하는 청의 짧은 웃음. らしい와 言葉 사이에도 원래 말이 끊겨 있어 두 번의 침묵을 복원.',refids=['$name_tsu'])
T('JTMPIN1',11,'청\n「키스톤……\n 제단에…… 놓아…… 봐……라」','키스톤을 놓아 보라는 말이 음절 중간에서 끊긴다. 현재의 한 번 끊긴 놓아 봐로 줄이지 않고 네 번의 침묵과 미완의 호흡을 유지.',refids=['$name_tsu',key_ref])
K('JTMPIN1',12,'정식 키스톤과 기존 중요 아이템 계열을 유지. 사용자 확정 규칙 手にいれた!→손에 넣었다!를 그대로 사용.',refids=[key_ref])
K('JTMPIN1',13,'클라우드가 눈물을 알아채고 묻는 자연스러운 짧은 질문 유지.')
T('JTMPIN1',14,'{AERITH}\n「……청은 턱스고 적이지만\n 어릴 때부터 알고 지냈어」{NEW}\n「난, 그런 사람이, 별로 없거든.\n 온 세상에, 정말 몇 안 돼\n 나를, 아는 사람이……」','적이라는 사실과 오래 자신을 알아 온 사람이라는 사실을 함께 남김. 마지막 나를 아는 사람이라는 미완의 주어로 돌아오는 순서와 네 쉼표를 복원해 외로움의 읽는 호흡을 지킨다.',['친숙함에 대한 슬픔을 연애나 신라의 행위에 대한 용서로 단정하지 않음.','현재 글자는 3장 같지만 D1과 D2·3의 바이트가 다름. current_hex_by_disc 보존.'],['$name_tsu','$C3330_MAIN_0200_1000_00_art'])
T('JTMPIN1',15,'청\n「나는…… 아직, 살아 있다……」','아직 살아 있다는 청 본인의 발화. 죽었다고 단정하지 않고 앞서 울고 있는 에어리스에게 건네는 건조한 자기 정정을 살림. 원문의 쉼표와 두 침묵 유지.',refids=['$name_tsu'])
K('JTMPIN1',16,'키스톤을 쓰면 어떻게 되는지 말을 끝내지 않는 클라우드의 독백 유지.',refids=[key_ref])
T('JTEMPLB',1,'{CLOUD}\n「저게, 흑 마테리아……」','검은 마테리아를 눈앞에서 확인하는 클라우드의 멈칫한 쉼표 복원. 정식 흑 마테리아 사용.',refids=[black_ref])
K('JTEMPLB',2,'밖에서 망을 보겠다는 바레트의 힘 있고 자연스러운 현재 말투 유지.')
T('JTEMPLB',3,'{TIFA}\n「나, 여기서 기다릴게」','티파가 기다리겠다고 하는 부드러운 말투를 유지하고 私 뒤의 쉼을 복원.')
T('JTEMPLB',4,'{RED XIII}\n「난, 여기서\n 얌전히 앉아 있을게」','おすわり의 동물에게 앉으라는 말맛을 얌전히 앉아 있기로 살림. 기다린다는 상황 요약만으로 레드XIII의 가벼운 자기 농담을 지우지 않는다.')
T('JTEMPLB',5,'{YUFFIE}\n「에헤헤…… 관심 없으니까\n 여기 있을게」','エヘヘ의 세 박자 웃음을 살림. 관심 없다는 말은 마테리아를 탐하는 유피 자신이 하는 말이지 번역자의 진심 판정이 아니다.')
T('JTEMPLB',6,'{CID}\n「여기서 한 대 피우고 있지!」{NEW}\n「크으〜!!\n 이런 데서 한 대 피우는 건\n 죽여 주네〜!」','いっぷく는 이 인물과 상황에서 담배 한 대. 장소를 즐기는 과장된 감탄을 시드다운 죽여 주네로 옮기고 두 물결표·느낌표 수를 복원했다.')
T('JTEMPLB',7,'{VINCENT}\n「나는 여기서 구경이나 하지」','見物의 구경한다는 담담한 거리감을 살림. 경계를 서거나 보호한다는 목적을 덧씌우지 않는다.')
K('JTEMPLB',8,'정식 흑 마테리아와 사용자 획득 문구 손에 넣었다! 유지.',refids=[black_ref])
T('JTEMPLB',9,'{CLOUD}\n「우리가 이걸 갖고 있는 한\n 세피로스는 메테오를 못 쓴다는 거군」','かぎり의 조건과 ってわけだ의 추론을 함께 살림. 단순 소유 안내가 아니라 자신들이 선점하면 사용을 막을 수 있다는 클라우드의 결론이다.',refids=['$name_sep',black_ref,'$C3340_MAIN_0500_0100_00_set'])
K('JTEMPLB',10,'클라우드의 짧은 되물음은 현재 문구 유지.')
K('JTEMPLB',11,'자기들도 쓸 수 있는지 묻는 클라우드의 자연스러운 현재 질문 유지.')
K('JTEMPLB',12,'사용 불가와 엄청난 정신력이라는 조건을 구별한 에어리스의 현재 설명 유지. 뒤의 정신 에너지와 다른 원작의 어휘를 무조건 합치지 않는다.')
T('JTEMPLB',13,'{CLOUD}\n「정신 에너지가 많이 필요하다는 거야?」','たくさん의 양을 큰 정신 에너지라는 추상적 크기로 바꾸지 않고 많이 필요하다는 확인으로 옮김.',refids=['$C2910_MAIN_2200_1800_00_bgh'])
T('JTEMPLB',14,'{AERITH}\n「응, 맞아」{NEW}\n「사람 한 명이 가진 정도의\n 정신 에너지로는 안 돼」{NEW}\n「어딘가 특별한 곳.\n 별의 에너지가 풍부한……」','そう、ね의 동의와 쉼을 원문대로 두고 현재의 임의 말줄임표를 제거. 인간 한 명의 힘으로는 부족하고 어딘가 특별한 장소가 필요하다는 추론을 미완의 말끝으로 유지.',refids=['$C2910_MAIN_2200_1800_00_bgh'])
K('JTEMPLB',15,'에어리스가 문득 깨닫는 아!라는 짧은 감탄 유지.')
K('JTEMPLB',16,'떠오른 약속의 땅을 외치는 현재 표현과 느낌표 두 개 유지.',refids=['$ev_sbil0_2470_0170_pre_0'])
K('JTEMPLB',17,'에어리스의 깨달음을 받아 약속의 땅이라고 확인하는 클라우드의 현재 표현 유지.',refids=['$ev_sbil0_2470_0170_pre_0'])
K('JTEMPLB',18,'클라우드가 자기 결론에 걸리는 점을 느끼는 머뭇거림 유지.')
T('JTEMPLB',19,'{AERITH}\n「세피로스는, 달라.\n 고대종이 아니야」','세피로스는 고대종이 아니라는 에어리스의 판단을 쉼표와 두 문장으로 보존. 번역자 설명으로 미래의 사실관계를 미리 덧붙이지 않는다.',refids=['$name_sep'])
K('JTEMPLB',20,'약속의 땅을 찾을 수 없을 것이라는 클라우드의 예상 유지. 다음 세피로스의 반박으로 이어지는 인물의 믿음이지 전지적 설정 서술이 아니다.',refids=['$ev_sbil0_2470_0170_pre_0'])
T('JTEMPLB',21,'세피로스\n「……하지만, 나는 찾아냈다」','하지만으로 앞의 못 찾을 것이라는 말을 가로채는 반박. 원작 쉼표를 복원하고 자신이 찾았다는 단정 유지.',refids=['$name_sep'])
T('JTEMPLB',22,'세피로스\n「나는 고대종을 넘어선 존재다」{NEW}\n「라이프 스트림의 여행자가 되어\n 고대의 지식과 지혜를 손에 넣었다」{NEW}\n「고대종이 멸망한 뒤 시대의\n 지혜와 지식도 손에 넣었지」{NEW}\n「그리고 머지않아 미래를 창조하리라」','라이프 스트림의 여행자가 되었다는 자기 신격화, 고대와 그 뒤 시대, 지식과 지혜/지혜와 지식의 교차 순서를 모두 살림. 고대의 지식을 고대종의 지식으로 좁히지 않는다. 이어진 끝말을 기능에 맞게 달리했다.',['세피로스의 고대종 이상이라는 자기 주장. 원작의 설정을 객관적으로 보증하는 해설로 오독하지 않음.'],['$name_sep','$ev_sbil0_7740_0120_sep_0','$ev_mako5_8010_0140_blt_0','$C2410_MAIN_2700_1100_00_red'])
T('JTEMPLB',23,'{AERITH}\n「그런 짓은, 하게 두지 않겠어!\n 미래는 너만의 것이 아니야!」','미래의 독점을 막겠다는 에어리스의 주체적인 저항. 할 수 없다는 능력 부정으로 낮추지 않고 금지와 공유된 미래를 두 다른 말끝으로 살림.',['리메이크의 미래는 백지야는 같은 화자의 관련 주제지만 이 일본어 문구와 다르므로 복사하지 않음.'],['$ev_sbil0_8432_0020_art_0'])
K('JTEMPLB',24,'클라우드 일행의 저항을 비웃는 세피로스의 낮은 웃음과 반문이 자연스러워 현재 문구 유지.',refids=['$name_sep'])
T('JTEMPLB',25,'「자, 깨어나라!」','目をさませ는 깨우라는 명령으로 옮겨 에어리스가 뒤에서 건네는 しっかり、ね?와 구별. 이름 없는 표시 형식은 보존한다.',['세피로스의 앞뒤 발화에 이어지는 무기명 음성이지만 MES 발신은 AD2/3. 화자 이름을 새로 삽입하지 않음.'],held=True)
K('JTEMPLB',26,'막으려다 다급하게 말을 더듬는 다, 닥쳐!의 현재 표현 유지.')
T('JTEMPLB',27,'{CLOUD}\n「시…… 시끄러……워……」','우루사이의 단어 중간이 끊기는 정신적 붕괴의 호흡을 복원. 현재의 한 번 신음과 통째 시끄러워로 매끈하게 합치지 않는다.',['첫 う는 신음과 말더듬 양쪽으로 읽힐 여지가 있다. 제안은 뒤의 うるさい 첫소리를 더듬는 독해이며 원문과 대조해 보류 가능.'])
T('JTEMPLB',28,'『아〜안 돼애!』','늘인 부정과 어린 말투를 되살려 단순 안 돼!로 평준화하지 않음. 『』는 이름 없는 내적 발화의 원형으로 보존.',['cloud/1에서 플레이어 제어에 연결된 MES와 AD2 호출을 확인. 구체적 어린 내면의 화자 이름은 표시하지 않음.'],held=True)
T('JTEMPLB',29,'『겁먹으면 안 돼ー!』','두려워하면 안 된다는 금지의 어조와 끝의 감정적 장음표를 복원. 단어의 통상 장모음을 억지로 늘인 사례와 구별.',['28과 같은 제어 흐름의 무기명 내적 발화. 목소리의 정확한 정체는 확정하지 않음.'],held=True)
T('JTEMPLB',30,'『으아〜앙!!』','울음의 가운데 물결표와 느낌표 두 개를 살려 공포와 무력감을 남김. 무기명 형식 보존.',['cloud/1에서 변수50/14 값3일 때 표시하는 MES 03 1e. 화자 동일성은 모델·연출 추가 확인 대상.'],held=True)
T('JTEMPLB',31,'『뭐 하는 거야아〜!!』','상대를 막으려는 어린 말투와 끝을 늘인 외침을 복원. 누가 누구에게 하는 말인지는 번역자가 새 이름으로 확정하지 않는다.',['cloud/1에서 변수50/14 값4일 때 표시하는 MES 03 1f. 몸의 행동과 목소리의 주체를 곧바로 동일시하지 않음.'],held=True)
K('JTEMPLB',32,'착한 아이구나라는 다정한 형태로 복종을 유도하는 세피로스의 모멸적 위계를 유지. 칭찬을 진심의 양육 감정으로 해설하지 않는다.',refids=['$name_sep'])
K('JTEMPLB',34,'획득이 아니라 세피로스에게 넘기는 시스템 문구. 손에 넣었다!로 일괄 치환하지 않는다.',refids=[black_ref,'$name_sep'])
K('JTEMPLB',35,'세피로스의 건조한 수고했다 유지. 호의가 아니라 넘긴 행동에 대한 짧은 평가다.',refids=['$name_sep'])
K('JTEMPLB',36,'에어리스가 안부를 묻는 짧고 자연스러운 현재 표현 유지.')
K('JTEMPLB',37,'자신이 흑 마테리아를 줬는지 믿지 못해 말을 끝맺지 못하는 현재 질문 유지.',refids=[black_ref,'$name_sep'])
K('JTEMPLB',38,'내, 내가의 말더듬과 에어리스에게 설명을 구하는 현재 문구 유지. 기억을 잃은 혼란을 단순 분노로 치환하지 않는다.')
K('JTEMPLB',39,'에어리스의 정신 차려, 응?는 힘을 주어 다독이는 말이다. 25의 깨어나라는 명령과 합치지 않으며 현재의 부드러운 물음 유지.')
K('JTEMPLB',40,'으헤헤헤헤라는 흐트러진 웃음과 자신이 무엇을 했는지 묻는 급격한 반응 유지. 통제 상실을 정상적인 호쾌한 웃음으로 순화하지 않는다.')
T('JTEMPLB',41,'{AERITH}\n「{CLOUD}……\n 넌, 아무것도 하지 않았어」{NEW}\n「네 탓이 아니야」','에어리스가 행동과 책임을 함께 부정하며 클라우드를 달래는 발화. 원문의 あなた 뒤 쉼을 살림.',['위로하는 인물의 말이며 클라우드의 몸이 흑 마테리아를 건넨 사실 자체를 번역자가 부정하는 객관 서술이 아님.'])
T('JTEMPLB',42,'{CLOUD}\n「나는! 나는ーーー!」','자기 자신을 반복해 부르짖는 파열된 말. 원문 세 개 장음표를 말줄임표로 바꾸지 않고 의도적 반복도 유지.')
T('JTEMPLB',43,'{TIFA}\n「{CLOUD}ー!!」','티파가 이름을 길게 외치는 원작 장음표 복원. 이름 삽입과 느낌표 두 개 유지.')
K('JTEMPLB',44,'클라우드의 행동을 보고 다급히 묻는 티파의 현재 반응 유지.')
T('JTEMPLB',45,'{BARRET}\n「으아ーー!!!\n {CLOUD}!!」','바레트의 큰 외침에 있는 장음표 두 개와 느낌표 세 개 복원. 이름을 부르는 다음 줄은 그대로 유지.')
T('JTEMPLB',46,'{BARRET}\n「어이! {CLOUD}\n 이 자식아!」','바레트가 소리쳐 제지하는 첫 느낌표를 복원. 동료에게 거칠게 호통치는 てめえ를 억지 욕설이나 설명으로 늘리지 않는다.')
K('JTEMPLB',47,'레드XIII의 다급한 호명 유지. 작은 っ의 세기를 이름 제어 코드에 끼워 넣어 손상시키지 않는다.')
K('JTEMPLB',48,'레드XIII가 에어리스의 안전을 먼저 묻는 현재 표현 유지.')
K('JTEMPLB',49,'유피의 놀란 어라!?와 호명 유지. 동료별 반응을 한 문구로 합치지 않는다.')
K('JTEMPLB',50,'에어리스를 부르고 클라우드를 제지하는 유피의 빠른 두 줄 현재 표현 유지.')
K('JTEMPLB',51,'빈센트의 무언의 놀람은 말줄임표와 느낌표만 있는 원형 유지.')
K('JTEMPLB',52,'빈센트의 짧은 이름 호명 유지.')
T('JTEMPLB',53,'{CID}\n「이봐 이봐!!」','おいおい의 두 차례 제지를 살림. 현재 이봐아의 임의 늘임 대신 말을 거듭 부르는 시드의 다급함으로 옮김.')
K('JTEMPLB',54,'무슨 짓인지 거칠게 다그치는 시드의 현재 말투가 원문의 기능에 맞아 유지.')
for i,last in [(55,'잘 부탁드려요〜!'),(56,'친하게 지내 주세요〜!')]:
 T('JTEMPLB',i,'{CAIT SITH}\n「이거 안 되겠는데!\n 하필 이럴 때 와 버렸네요!」{NEW}\n「저는, {CAIT SITH}2호기입니다〜.\n '+last+'」','동일한 첫 페이지는 두 분기에서 같은 말로 연결. 난감한 때 끼어들었다는 당황과 곧바로 밝게 자기소개하는 캐트시의 어긋난 장난을 살림. '+('よろしく 부탁과' if i==55 else '친하게 지내 달라는 부탁과')+' 서로 다른 마지막 문구를 구별. 두 물결표·마침표·느낌표를 복원하고 특정 한국 지역 말투를 새로 고정하지 않는다.',['리버스는 재등장 시점과 발화가 바뀌어 예비 보디 소개를 원작의 2호기 자기소개에 통째 이식하지 않음.'],['$C3340_MAIN_1900_0100_00_cat','$C3340_MAIN_1900_0300_00_cat','$C3340_MAIN_1900_0400_00_cat','$C3340_MAIN_1900_0600_00_cat'])
T('JTEMPLB',57,'{CAIT SITH}\n「{CLOUD} 씨!!\n 뭐 하는 거예요!!」','さん은 씨로 남기고 비상 상황에 상대를 제지하는 캐트시의 격앙된 구어 존대를 살림. 원작의 사투리라는 이유만으로 뜬금없는 한국 지역 어미를 만들지 않는다.')
T('JTEMPLB',58,'{GRAY}{CLOUD}\n「새하얘……」{NEW}\n{GRAY}「내가 뭘 했지?\n 기억이 안 나…」','하얀 공간과 기억의 공백이 겹치는 간결한 현재 어휘는 유지하고 마지막 한 점 말줄임표만 원작대로 복원. GRAY가 두 번 나오는 위치와 페이지를 보존.')
T('JTEMPLB',59,'{GRAY}「기억… 언제부터였지…?\n 전부 꿈이라면 깨지 않게 해 줘」','기억이 시작된 때를 붙잡지 못하는 파편과 꿈에서 깨어나고 싶지 않다는 호소. 현재 줄에서 늘거나 사라졌던 두 한 점 말줄임표를 원작 위치에 복원.',['정확히 어떤 기억부터 허구인지 이 시점의 독백만으로 확정하지 않음.'])
assert set(plans)==set(rows),(set(rows)-set(plans))

def tokens(t):return re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t.replace('{NEW}\n','{NEW}'))
def spaces(t):return [(len(z)-len(z.lstrip(' ')),len(z)-len(z.rstrip(' '))) for z in t.split('\n')]
def punct(t):return re.findall(r'[…〜ー!?。、,.『』「」]',re.sub(r'\{[^{}]*\}','',t))
# Font metrics are read for estimates only. No ROM or glyph editing occurs.
pipeline=root.parent/'Pipeline';sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits
from text.ff7tools import ff7text
font=read_glyph_source(dialogue_source(pipeline))
with image_path(root.parent/'OriginalROM-JP',1).open('rb') as j,image_path(root.parent/'OriginalROM',1).open('rb') as k:
 jwin=Disc(j).file('INIT','WINDOW.BIN')[1];kwin=Disc(k).file('INIT','WINDOW.BIN')[1]
 metrics=native_fonts(kwin)[0];native=field_edits.native_codes(kwin,jwin,font)[0]
for rune in '『』「」!?、, .:〜…':
 try:native.setdefault(rune,ff7text.encode(rune,True,True)[:-1])
 except ValueError:pass
offsets={};base=0
for label,*_,size in NATIVE_BANKS:offsets[b'' if label=='base' else bytes.fromhex(label)]=base;base+=size
widths=dict(zip(font[0],font[2],strict=True))
for c,raw in native.items():
 if raw[:-1] in offsets:widths[c]=ff7text.charWidth(offsets[raw[:-1]]+raw[-1],False,metrics)
names={'CLOUD':'클라우드','BARRET':'바레트','TIFA':'티파','AERITH':'에어리스','RED XIII':'레드 XIII','CID':'시드','YUFFIE':'유피','VINCENT':'빈센트','CAIT SITH':'캐트시'}
def width(t):
 for k,v in names.items():t=t.replace('{'+k+'}',v)
 return max(sum(widths.get(c,12) for c in line) for line in re.sub(r'\{[^{}]*\}','',t).split('\n'))

def gatherrefs(ids):
 assert all(i in by_id for i in ids),[i for i in ids if i not in by_id]
 return [by_id[i] for i in ids]
exports=[];variants=[];hexonly=[];widthwarn=[];punctdiff=[];stats=Counter();exact=[]
for (m,i),r in rows.items():
 p=plans[m,i];text=p['text'];src=r['japanese']
 assert tokens(text)==tokens(src),(m,i,'controls',tokens(text),tokens(src))
 assert spaces(text)==spaces(src),(m,i,'spaces',spaces(text),spaces(src))
 assert re.findall(r'[0-9]+',text)==re.findall(r'[0-9]+',src),(m,i,'digits')
 assert re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',text))==re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',src)),(m,i,'original English')
 bydisc={str(d):next(z for z in cache[d][m] if z['string_id']==i) for d in (1,2,3)}
 for k in ['japanese','japanese_hex','original_references']:
  assert all(z[k]==r[k] for z in bydisc.values()),(m,i,k)
 curs={d:z['korean'] for d,z in bydisc.items()};hexes={d:z['patched_hex'] for d,z in bydisc.items()}
 if len(set(curs.values()))>1:variants.append({'field':m,'id':i,'current_by_disc':curs})
 elif len(set(hexes.values()))>1:hexonly.append({'field':m,'id':i,'current_hex_by_disc':hexes})
 assert all(not z['unmapped_korean_glyphs'] for z in bydisc.values())
 wins=[w['width'] for z in bydisc.values() for w in z['patched_windows']]
 display=min(wins,default=320);pw=width(text);cw=width(r['korean']);maxsafe=display-16
 wc=None
 if pw>maxsafe:
  wc={'field':m,'id':i,'estimated_max_line_width_px':pw,'current_max_line_width_px':cw,'smallest_current_window_px':display,'comfortable_content_width_px':maxsafe,'exceeds_window_width':pw>display,'runtime_checked':False}
  widthwarn.append(wc);p['checks'].append(f'기본 이름·현재 폰트 폭 추정 {pw}px / 현재 최소 창 {display}px. '+('창 폭 초과 후보; ' if pw>display else '여백 경계 후보; ')+'조사·정식 표현을 잘라 확정하지 않고 사용자 화면 검수 대상으로 남김.')
 # Compare punctuation after accounting only for literal lexical long vowels and Japanese full stops.
 # Any other difference is saved for human judgment below; no normalization establishes an official match.
 sp=punct(src);kp=punct(text)
 if sp!=kp:punctdiff.append({'field':m,'id':i,'source':sp,'proposed':kp})
 er=gatherrefs(p['refids']);refs.extend(er)
 forms=[('whole',src)]+[('closed_speech',z) for z in re.findall('「([^「」]*)」',src)]
 for typ,form in forms:
  for o in official:
   if o['jp_text']==form:exact.append({'field':m,'id':i,'source_segment_type':typ,'source_segment':form,'reference':o})
 ex={'field':m,'discs':[1,2,3],'string_id':i,'japanese':src,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':curs,'current_hex_by_disc':hexes,'current_windows_by_disc':{d:z['patched_windows'] for d,z in bydisc.items()},'current_references_by_disc':{d:z['patched_references'] for d,z in bydisc.items()},'text':text,'proposed':text,'reason':p['reason'],'checks':p['checks'],'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':er,'status':'draft','speaker_or_first_sound_uncertain':p['held'],'final_wording_held':False,'apply':False}
 exports.append(ex);stats['keep' if text==r['korean'] else 'edit']+=1
# Direct comparison scene rows are deliberately stored whole for human review.
for o in official:
 if o['edition']=='Rebirth' and any(o['id'].startswith(t) for t in ['$C3330_MAIN_0100_','$C3330_MAIN_0200_','$C3340_MAIN_1900_','$C3340_MAIN_2200_','$C3340_MAIN_2300_']):refs.append(o)
life_refs=[r for r in official if 'ライフストリーム' in r['jp_text'] and r['kr_text']]
assert len(life_refs)==52 and all('라이프 스트림' in r['kr_text'] and '라이프스트림' not in r['kr_text'] for r in life_refs)
refs.extend(life_refs)
refs=list({(r['edition'],r['file'],r['id']):r for r in refs}.values())
# This formatting check is not an official dialogue match. Ordinary lexical long vowels
# and JP/KR comma/full-stop typography are accounted for only after human reading.
lexical_long_vowels=['タークス','ナンバー','キーストーン','キーアイテム','ライフストリーム','エネルギー','キー……ストー……ン']
def speech_punctuation(t):
 for w in lexical_long_vowels:t=t.replace(w,w.replace('ー',''))
 return re.findall(r'[…〜ー!?.,『』「」]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.'))
for r in exports:assert speech_punctuation(r['japanese'])==speech_punctuation(r['text']),(r['field'],r['string_id'],'speech punctuation')
for p,h in hashes.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,(p,'source changed during worker')
checks={'selected_maps':selection,'selected_rows':94,'stats':dict(stats),'raw_whole_and_closed_speech_exact_candidates':exact,'confirmed_same_event_full_utterances_copied':0,'source_japanese_hex_references_all3_equal':True,'current_text_variants':variants,'current_same_decoded_text_hex_variants':hexonly,'unmapped_current_glyph_rows':0,'control_tokens_linebreaks_indent_trailing_space_english_numbers_preserved':True,'raw_punctuation_differences':punctdiff,'speech_punctuation_preserved_after_human_lexical_long_vowel_classification':True,'lexical_long_vowels_not_forced_into_Korean':lexical_long_vowels,'width_warnings':widthwarn,'over_window_width_candidates':sum(x['exceeds_window_width'] for x in widthwarn),'ask_rows':sum(bool(r['ask']) for r in exports),'acquisition_rows':sum('手にいれた!' in r['japanese'] for r in exports),'ambiguous_voice_rows':[['JTEMPLB.DAT',i] for i in [25,28,29,30,31]],'all_rows_apply_false':True,'ROM_built_or_game_executed':False,'source_hashes':hashes,'source_hashes_unchanged_at_worker_end':True,'proposed_encoding_checked':False,'runtime_checked':False,'official_rows_saved':len(refs),'life_stream_reference_count':52,'life_stream_official_spacing':'라이프 스트림','life_stream_spacing_remake_rebirth_counts':{'Remake':3,'Rebirth':49}}
evidence={'scope':selection,'full_text_original_current_all3_human_read':True,'unread_in_this_worker':'맡은94개 밖의354개 저장 슬롯은 이번 분신의 전문 독해 범위가 아님. 기존87의 KURO_9/25~43은 관련 맥락으로 별도 확인.','source_caches':[str(p) for p in protected[:9]],'reference_csv_counts':dict(Counter(r['edition'] for r in official)),'official_reference_rows':refs,'term_evidence':{'흑 마테리아':by_id[black_ref],'라이프 스트림':{'references':life_refs,'raw_reference_count':52,'spaced_Korean_count':52,'unspaced_Korean_count':0,'by_edition':{'Remake':3,'Rebirth':49}},'키스톤':by_id[key_ref],'고대종의 신전':by_id[name_ref],'청':by_id['$name_tsu'],'턱스':by_id['$ev_slum7_8010_0040_cld_0'],'메테오':by_id['$C3340_MAIN_0500_0100_00_set']},'raw_exact_candidates':exact,'matching_method':'원시 전체 문자열과 원래 닫힌 발화 구간의 글자 단위 직접 대조. 검색용 공백·구두점 정규화는 일치 근거로 사용하지 않음. 대응 사건·화자·상대·실제 어휘 차이를 사람이 읽어 판단.','speaker_evidence':{'JTEMPLB/25':{'refs':rows['JTEMPLB.DAT',25]['original_references'],'speaker_label_added':False,'status':'앞뒤 세피로스 대화에 이어지는 무기명 명령. AD2의 MES라 명시 화자 이름을 원문에 추가하지 않음.'},'JTEMPLB/28-31':{'refs':{str(i):rows['JTEMPLB.DAT',i]['original_references'] for i in [28,29,30,31]},'flow':'cloud/1의 PC00·UC01·REQSW07c4, 변수50/14와MES031e/1f/1d/1c 분기. AD2도1c/1d를 호출. 내적 시점의 강한 단서이나 목소리와 육체의 행위주체를 단순 동일시하지 않음.'},'JTEMPLB/55-56':{'refs':{str(i):rows['JTEMPLB.DAT',i]['original_references'] for i in [55,56]},'shared_first_page':True,'different_last_sentence':'55 잘 부탁드려요 /56 친하게 지내 주세요. 원작 よろしゅうたのんます/なかようしてください 차이.'}},'primary_web_sources':[{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/aerith.html','observed':'공식 리버스 인물 소개에서 마지막 고대종으로 별의 목소리를 듣고 별과 이야기할 능력. 원작 감지·말뜻 이해를 곧바로 동일시할 근거는 아니다.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/sephiroth.html','observed':'공식 현대 소개는 별의 지배자가 되려 클라우드를 농락한다고 설명. 원작 개별 대사의 구체적 조작 방식까지 이 소개로 확정하지 않음.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/caitsith.html','observed':'가벼운 말솜씨의 점술 로봇·신라 정보망이라는 현대 소개. 원작 신전의 희생과 2호기 정체성의 감정이 무의미하다는 결론으로 확대하지 않음.'}],'checks_file':prefix+'checks.json','apply':False,'runtime_checked':False}
for suffix,obj in [('suggestions.json',exports),('checks.json',checks),('evidence.json',evidence)]:
 p=work/(prefix+suffix);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'rows':len(exports),'stats':dict(stats),'exact_candidates':len(exact),'official_rows':len(refs),'current_variants':variants,'hex_only_variants':[{'field':r['field'],'id':r['id']} for r in hexonly],'punct_diff_coords':[(r['field'],r['id']) for r in punctdiff],'widthwarn':len(widthwarn),'overwidth':checks['over_window_width_candidates']},ensure_ascii=False))
