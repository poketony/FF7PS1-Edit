from pathlib import Path
import csv,json,re,sys,hashlib
from collections import Counter,defaultdict

ROOT=Path(r'C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업')
WORK=ROOT/'work'
PREFIX='parallel-165-great-glacier-'
PIPELINE=ROOT.parent/'Pipeline'
load=lambda name:json.loads((WORK/name).read_text(encoding='utf-8-sig'))
scope={f:ids for f,ids in load('glacier-cliff-scope-165.json')['maps'].items() if f.startswith('HYOU')}
packets={str(d):load(f'events-extraction-glacier-cliff-disc{d}.json') for d in (1,2,3)}
scripts={str(d):load(f'glacier-cliff-event-scripts-disc{d}-165.json') for d in (1,2,3)}
topology={str(d):load(f'glacier-cliff-topology-disc{d}-165.json') for d in (1,2,3)}
inputs=[WORK/'glacier-cliff-scope-165.json']+[WORK/f'{stem}' for d in (1,2,3) for stem in (f'events-extraction-glacier-cliff-disc{d}.json',f'glacier-cliff-topology-disc{d}-165.json',f'glacier-cliff-event-scripts-disc{d}-165.json')]
inputs += [PIPELINE/'원본자료/리메이크-리버스'/f'{ed}.csv' for ed in ('Remake','Rebirth')]
inputs += [WORK/'all-materia-provenance-review-122.json',WORK/'all-materia-provenance-applied-122.json']
input_hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}

# 사람이 장면과 말투를 검토해 정한 47종 문구. 아래 코드는 전개·대조·형식 확인만 한다.
TEXT={
30:'{CLOUD}\n「으……」',
31:'{CLOUD}\n「어떻게든, 뛰어넘은 모양이군」',
32:'{CLOUD}\n「다들\n 괜찮아?」',
33:'{TIFA}\n「응, 그럭저럭」',
34:'{BARRET}\n「당연하지」',
35:'{AERITH}\n「아〜, 싫어」',
36:'{RED XIII}\n「귀 안에 눈이……」',
37:'{YUFFIE}\n「으아〜!\n 못 참겠어!」',
38:'{CAIT SITH}\n「조금, 어긋났나 봐요」',
39:'{VINCENT}\n「그래, 괜찮다」',
40:'{CID}\n「못 해 먹겠구만 정말이지ー」',
41:'{CLOUD}\n「대체 어디로 떨어진 거지?」',
42:'{CLOUD}\n「아무래도, 그리 크게\n 뛰지는 못한 모양인데……」',
43:'{CLOUD}\n「아무래도, 점프를\n 전혀 못한 모양이군……」',
44:'{CLOUD}\n「꽤 멀리 점프한 모양이군……」',
45:'「꽤 크게\n 점프한 모양이군……」',
46:'{TIFA}\n「그러고 보니, 지도를 받았잖아?\n ☐버튼으로\n 지도를 보자」',
47:'{AERITH}\n「있잖아 있잖아.\n ☐버튼으로 지도, 보자」',
48:'{YUFFIE}\n「이럴 때야말로 지도지!\n ☐버튼으로 펼쳐 보자」',
49:'{BARRET}\n「그래, 그거야!\n 뭐 하나 받았잖아?\n ☐버튼으로 보자고」',
51:'{CAIT SITH}\n「그럼, 지도라도 보죠.\n 됐으니까 얼른 펼쳐 봐요.\n ☐버튼이에요」',
52:'{VINCENT}\n「지도로 확인해야겠군.\n ☐버튼으로 봐 줘」',
53:'{CID}\n「지도야, 지도!\n ☐버튼 눌러 봐!」',
54:'{CLOUD}\n「그나저나, 엄청나게 춥군\n 여기서 너무 오래 있으면\n 얼어붙겠어」',
55:'{CLOUD}\n「여기만 얼지 않았네」\n    만져 보자\n    서두르자',
56:'{CLOUD}\n「아, 온천이군」',
57:'「……돌아가 주세요」',
58:'「저를 내버려 두세요」',
59:'「당신들을 해칠\n 생각은 없어요」',
60:'「더는 다가오지 마세요」',
61:'「그만해 주세요」',
62:'「이제 그만 좀 하세요」',
63:'「아아……\n 감히 그 더러운 온천에 댄 손으로\n 나를 만지다니」{NEW}\n「너희를 용서하지 않겠어」',
64:'「호호호, 분수를 알도록 해」',
65:'「어머, 혼이 덜 났나 보네」',
66:'「이럴 수가……」',
67:'『알렉산더』 마테리아를 손에 넣었다!',
68:'마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.',
69:'{CLOUD}\n「이걸 건너는 수밖에 없겠군……」\n    어쩔 수 없지\n    내키지 않는군',
70:'{CLOUD}\n「점프할 쪽을 향해서\n 〇버튼을 눌러」',
73:'『전체화』 마테리아를 손에 넣었다!',
74:'『세이프티 비트』를 손에 넣었다!',
75:'『마인드 업』을 손에 넣었다!',
28:'『포션』을 손에 넣었다!',
29:'『엘릭서』를 손에 넣었다!',
}
REASONS={
30:'착지 직후 짧게 신음하는 う를 ‘으’로 옮긴다. 원문에 없는 추위 설명이나 느낌표를 붙이지 않는다.',
31:'なんとか와 ようだな의 자력으로 해낸 뒤 확인하는 말맛을 살린다. 첫 도약의 성공 여부를 정리하는 클라우드의 담담한 독백이다.',
32:'먼저 동료들의 안부를 묻는 간단한 말이다. ‘다들 괜찮아?’가 자연스러워 현재 표현을 유지한다.',
33:'안부 질문에 밝게 안심시키는 티파의 대답. なんとか를 미완성처럼 들리는 ‘어떻게든’에 홀로 매달지 않고 ‘그럭저럭’으로 받는다.',
34:'바레트가 무사함을 호기롭게 장담한다. Remake의 같은 일본어 구절은 클라우드의 다른 사건이므로 공식 동일 장면 대사가 아니라 일반 어휘 참고로만 기록한다.',
35:'も〜의 늘어진 투정과 쉼표를 남긴다. 에어리스의 부드러운 불평으로 읽되, 저장된 파티 조건 대사가 원작 후기의 생존·부활을 증명한다고 해석하지 않는다.',
36:'귀 안으로 눈이 들어간 짐승 몸의 구체적인 불편이다. 中를 빼지 않고 ‘귀 안에’로 살려 레드 XIII의 짧은 반응을 지킨다.',
37:'유피의 갑갑함이 비명 뒤 불평으로 튀어나온다. だ〜っ의 늘임과 두 느낌표를 보존하고 점잖은 한탄으로 평평하게 만들지 않는다.',
38:'ずれた의 어긋남과 かな의 혼잣말을 남긴다. 무엇이 어긋났는지는 대사만으로 확정되지 않으므로 몸의 부품·조준·목적지를 새로 지어 넣지 않는다. 캐트시의 정중하고 능청스러운 말투로 표현한다.',
39:'빈센트의 짧고 무심한 안심이다. 필요한 말만 하되 명시된 그래, 괜찮다를 생략하거나 장황한 고풍체로 만들지 않는다. Remake 020-TOWN8/$tk_town8_4331_0040_mn11_0은 ああ 뒤 표시용 전각 공백 escape와 원작 쉼표만 다르고 어휘는 같다. 그러나 피난 중 장난감을 나중에 찾으러 올 수 있느냐는 물음에 대한 다른 인물의 답이며, 이곳에서 동료에게 자기의 무사를 알리는 빈센트와 상황이 다르다. 공식 괜찮을 거야를 기계적으로 이식하지 않는다.',
40:'시드의 거친 푸념을 앞뒤 모두 살린다. 현재문에서 사라진 まったくよー의 짜증과 길어진 끝소리를 ‘정말이지ー’로 남긴다. 고함·욕설은 원문보다 추가하지 않는다.',
41:'떨어진 위치를 파악하지 못한 클라우드의 직접 질문. いったい의 답답함을 ‘대체’로 살리고 물음표를 지킨다.',
42:'あまり+부정은 큰 점프가 되지 못했다는 상대적 평가이고 ようだが에는 유보가 있다. ‘아무래도’를 앞세워 한국어 호흡을 만들고 ‘그리 크게/못한 모양인데’로 옮긴다. 다른 지도의 전혀 못함·상당히 성공함과 구별한다.',
43:'まったく+できなかった는 점프를 전혀 못했다는 강한 부정이다. 현재문의 ‘제대로 못함’으로 약화하지 않는다. ようだ의 추정을 ‘아무래도/모양이군’으로 자연스럽게 펼친다.',
44:'かなりジャンプできた의 성과를 살린다. 도약 뒤 떨어진 위치를 확인하는 상황에서 ‘꽤 멀리’로 읽되 원문에 없는 구체적인 거리·등급·높이를 붙이지 않는다.',
45:'大きく와 줄바꿈을 보존한다. 원본 세 디스크 모두 이 좌표에는 {CLOUD} 표기가 없으므로 현재 D2·D3에 덧붙은 이름 헤더를 이식하지 않는다. 화자는 연속 사건의 클라우드로 추정하되 화면 표기는 비워 둔다.',
46:'티파는 받은 지도를 함께 떠올리며 보자고 권한다. 원문의 확인 질문→함께 보기 제안을 살리고 조사·쉼표를 함부로 잘라내지 않는다.',
47:'ねえねえ의 의도적인 반복을 두 번의 ‘있잖아’로 살린다. 지도 보기를 다정하게 조르는 에어리스의 저장 분기이며, 실제 후기 등장 여부와는 별개다.',
48:'이럴 때야말로 지도가 필요하다는 유피의 즉각적인 자신감. 広げよう의 펼치는 동작과 상대에게 함께하자는 말투를 유지한다.',
49:'바레트의 ‘그거’ 기억 찾기→받았잖느냐는 확인→함께 보자는 호흡을 그대로 둔다. 세 문장의 말끝이 기능에 맞게 달라진다.',
51:'関西弁의 친근한 재촉을 임의의 한국 지방 사투리로 고정하지 않는다. 정중한 캐트시의 어조 안에 ‘됐으니까 얼른’이라는 조급함을 남기고, 원문의 두 마침표를 현재문의 불필요한 물음표로 바꾸지 않는다.',
52:'すべき는 필요성 판단이고 見てくれ는 동료에게 하는 부탁이다. ‘확인하자/봐라’로 둘을 뭉개지 않고 ‘확인해야겠군/봐 줘’로 구별한다.',
53:'지도다, 지도!의 의도적인 명사 반복을 지킨다. 시드의 급한 재촉으로 ‘지도야, 지도!/버튼 눌러 봐!’를 유지하되 원문의 버튼 글리프와 줄 구조를 따른다.',
54:'추위에 대한 담담한 진단이 장기 체류의 위험으로 이어진다. あまり長く의 조건을 빼지 않고, こごえる를 원문보다 강한 죽음의 선언으로 만들지 않는다. 군/겠어로 이어지는 말끝도 구별한다.',
55:'얼지 않은 장소를 알아차린 뒤 접촉·진행 중 하나를 고르는 내적 선택이다. 다음 温泉か를 ‘온천이군’으로 받으므로 첫 관찰은 ‘않았네’로 두어 어미가 우연히 겹치지 않게 한다. 원본 ASK의 4칸 들여쓰기와 보기 2→3 순서를 보존한다. 두 번째 보기 先を急ごう는 Remake 클라우드의 다른 장면에서 서두르자로 옮긴 원시 용례를 참고했다. 같은 대빙하 사건의 공식 번역이라고 주장하지 않는다.',
56:'직접 만져 본 뒤 온천임을 알아차리는 짧은 반응. ‘아, 온천이군’이 자연스러워 유지한다. 이 대사 뒤 접촉 상태값이 설정되는 것을 스크립트에서 확인했다.',
57:'처음에는 정중하게 돌아가 달라고 요청한다. 이 일련의 ください 반복은 접근을 거듭 제지하는 원문의 의도적인 반복으로 보존한다.',
58:'かまわないで는 괴롭히지 말고 내버려 두라는 말이다. 자기에게 접근하는 상대를 향한 말이므로 ‘저를 내버려 두세요’로 옮긴다. 처음부터 적대적인 욕설이나 전투 선언을 붙이지 않는다.',
59:'상대를 먼저 해칠 의사가 없다고 말하며 거리를 요구한다. 危害의 의미와 두 줄 구성을 지키고, 현재의 자연스러운 존댓말을 유지한다.',
60:'もう는 더 이상 다가오지 말라는 경고를 강화한다. 다음 그만해 달라는 요청과 같은 원문의 정중한 경고 계열을 유지한다.',
61:'행동을 그쳐 달라는 짧은 부탁. 앞뒤 대사에 없는 이유를 덧붙이지 않고 현재문을 유지한다.',
62:'いいかげんに는 수차례 요청 뒤 한계에 다다른 재촉이다. ‘이제 그만 좀’으로 짜증을 올리되 ください의 정중한 외형은 남겨, 온천 손 접촉 뒤의 급작스러운 반말과 대비시킨다.',
63:'온천 접촉 상태를 본 뒤 정중한 말투가 분노의 반말로 돌변한다. よくも/この私의 모욕감을 감히·나를 만지다니로 살린다. 汚い는 이 화자의 평가이며 세계관의 객관적 온천 오염 설정으로 확대하지 않는다. 원문에 없는 ?/!를 제거하고 E8 페이지 전환을 유지한다.',
64:'전투 결과에 따른 우월한 웃음과 훈계. 앞의 격분 뒤에는 이미 반말이므로 ‘주제를 아세요’라는 어색한 정중체로 되돌리지 않고 ‘분수를 알도록 해’로 옮긴다.',
65:'물러나지 않고 다시 접근한 상대에게 하는 빈정거림이다. かしら의 혼잣말 같은 추측을 ‘나 보네’로 살리고 원문에 없는 물음표를 넣지 않는다.',
66:'상황이 예상과 달라졌다는 당혹. ‘이럴 수가……’를 유지한다. 이 말만으로 화자의 죽음·소멸 사유나 정체를 확정하지 않는다.',
67:'Rebirth에서 같은 소환수 アレクサンダー→알렉산더를 직접 확인해 이름만 채택한다. 코렐 성소·가상전투의 사건을 원작 설녀/마테리아 획득 사건과 동일시하지 않는다. 획득 종결은 사용자 정본 ‘손에 넣었다!’다.',
68:'사용자 정본 마테리아 소지 한도 안내를 적용한다. 두 줄과 양 끝 마침표를 보존하고 현재문의 여분 들여쓰기를 원문대로 제거한다.',
69:'これ와 渡るしかない를 살려 ‘이걸 건너는 수밖에’로 옮긴다. 두 번째 보기는 その気にならない의 내키지 않음을 남겨, 현재문의 단순 행동 취소 ‘그만둔다’와 구별한다. 4칸 들여쓰기와 ASK 보기 순서 2→3을 유지한다.',
70:'방향을 향한 뒤 〇를 누르라는 조작 안내. 원문에 없는 방향키 명칭·연타·다른 조작을 만들지 않고 문장과 두 줄을 보존한다.',
73:'ぜんたいか의 사용자 정본 전체화를 유지한다. Remake의 같은 일본어 명칭 인용 『ぜんたいか』味→『전체화』맛은 명칭 용례이고, 마테리아 메뉴·기능·이 획득 문장 전체의 직접 대조가 아니다. はんいか→범위화와 합치지 않는다.',
74:'현재문의 얻었다!를 사용자 정본 손에 넣었다!로 고친다. セーフティビット의 같은 물품 공식 한국어 직접 자료는 두 CSV와 제한된 관련작 검색에서 아직 확보하지 못했으므로 기존 세이프티 비트는 잠정으로 둔다.',
75:'원문 マインドアップ의 기존 마인드 업과 사용자 정본 손에 넣었다!를 유지한다. 이름이 같아 보이는 다른 작품의 아이템을 근거 없이 동일 물품으로 확정하지 않는다. 관련 공식 한국어 직접 출전은 아직 미확인이다.',
28:'Remake Resident의 동일 아이템 명칭 ポーション→포션을 채택한다. 획득 문장 전체는 이 장면의 원작 문구에 맞춘 사용자 정본이다.',
29:'Remake Resident의 동일 아이템 명칭 エリクサー→엘릭서를 채택한다. 문장 전체의 동일 대조가 아니라 이름만 직접 확인한 근거다.',
}

refs={}
for ed in ('Remake','Rebirth'):
 path=PIPELINE/'원본자료/리메이크-리버스'/f'{ed}.csv'
 rows=[]
 with path.open(encoding='utf-8-sig',newline='') as h:
  reader=csv.DictReader(h)
  for row in reader:
   # csv_line is the physical line at which this record ends; records here contain literal <br>.
   row={'edition':ed,'source_file':str(path),'csv_line':reader.line_num,**row}
   rows.append(row)
 refs[ed]=rows
valid=[r for rs in refs.values() for r in rs if r['kr_text'].strip() and r['kr_text']!=r['id']]
byid={(r['edition'],r['file'],r['id']):r for rs in refs.values() for r in rs}
def reference(ed,file,id,relation):
 r=dict(byid[(ed,file,id)]);r['relation']=relation;return r
TERMS={
 'ポーション':{'korean':'포션','state':'official_same_item_name','rows':[reference('Remake','Resident_TxtRes.csv','$item_potion','같은 아이템 명칭 직접 대조. 획득 문장 전체 일치 아님.')]},
 'エリクサー':{'korean':'엘릭서','state':'official_same_item_name','rows':[reference('Remake','Resident_TxtRes.csv','$item_elixir','같은 아이템 명칭 직접 대조. 획득 문장 전체 일치 아님.')]},
 'アレクサンダー':{'korean':'알렉산더','state':'official_same_summon_name','rows':[reference('Rebirth','Resident_TxtRes.csv','$WORLD_CDV_01_0100_26000_00_chd','같은 소환수 명칭 직접 확인. 리버스 코렐/가상공간 사건은 원작 대빙하 사건과 다름.'),reference('Rebirth','Resident_TxtRes.csv','$WORLD_CDV_01_0300_0700_00_chd','같은 소환수 이름의 추가 용례. 전투/획득 대사 일치 아님.'),reference('Remake','080-SLU5B_TxtRes.csv','$tk_slu5b_45_1822_0010_mbn_0','소환수 사탕의 명칭 인용 참고. 원작 소환 마테리아 메뉴 직접 자료는 아님.')]},
 'ぜんたいか':{'korean':'전체화','state':'user_canonical_with_official_name_quotation','rows':[reference('Remake','080-SLU5B_TxtRes.csv','$tk_slu5b_45_0261_0020_mbn_0','동일 JP 명칭을 아이스크림 맛으로 인용한 공식 KO 용례. 원작 마테리아 자체의 메뉴/기능/획득문장 직접 대조 아님.')],'protected_review':'work/all-materia-provenance-review-122.json; work/all-materia-provenance-applied-122.json','not_equivalent':[reference('Remake','Resident_TxtRes.csv','$Item_M_SUP_001','はんいか→범위화: 실제 JP 명칭이 다르다. 원작 전체화와 자동 동일시/치환하지 않음.'),reference('Remake','Resident_TxtRes.csv','$Item_M_SUP_001_Keyboard','별도 메뉴 표기에서도 はんいか→범위화. 원작 기능을 이식하지 않음.')]},
 'セーフティビット':{'korean':'세이프티 비트','state':'provisional_same_item_official_KR_unverified','rows':[]},
 'マインドアップ':{'korean':'마인드 업','state':'provisional_same_item_official_KR_unverified','rows':[]},
 '大氷河':{'korean':'대빙하','state':'provisional_same_location_official_KR_unverified','rows':[]},
 'ほら穴':{'korean':'동굴','state':'ordinary_noun_translation_map_title_official_KR_unverified','rows':[]},
}

# Font/width inspection reads existing resources only. No encoder, ROM build or patch operation.
sys.path.insert(0,str(PIPELINE/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits
from text.ff7tools import ff7text
font=read_glyph_source(dialogue_source(PIPELINE))
with image_path(PIPELINE.parent/'OriginalROM-JP',1).open('rb') as j,image_path(PIPELINE.parent/'OriginalROM',1).open('rb') as k:
 jwin=Disc(j).file('INIT','WINDOW.BIN')[1];kwin=Disc(k).file('INIT','WINDOW.BIN')[1]
 metrics=native_fonts(kwin)[0];native=field_edits.native_codes(kwin,jwin,font)[0]
for rune in '『』「」!?、, .:〜…ー':
 try:native.setdefault(rune,ff7text.encode(rune,True,True)[:-1])
 except ValueError:pass
offsets={};base=0
for label,*_,size in NATIVE_BANKS:
 offsets[b'' if label=='base' else bytes.fromhex(label)]=base;base+=size
widths=dict(zip(font[0],font[2],strict=True))
for c,raw in native.items():
 if raw[:-1] in offsets:widths[c]=ff7text.charWidth(offsets[raw[:-1]]+raw[-1],False,metrics)
NAMES={'CLOUD':'클라우드','BARRET':'바레트','TIFA':'티파','AERITH':'에어리스','RED XIII':'레드 XIII','CID':'시드','YUFFIE':'유피','VINCENT':'빈센트','CAIT SITH':'캐트시'}
def visible(text):
 for k,v in NAMES.items():text=text.replace('{'+k+'}',v)
 return re.sub(r'\{[^{}]*\}','',text)
def line_widths(text):return [sum(widths.get(c,12) for c in line) for line in visible(text).split('\n')]
def tokens(t):return re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t.replace('{NEW}\n','{NEW}'))
def whitespace(t):return [(len(x)-len(x.lstrip(' ')),len(x)-len(x.rstrip(' '))) for x in t.split('\n')]
def punctuation(t):
 t=re.sub(r'\{[^{}]*\}','',t).translate(str.maketrans({'、':',','。':'.','・':'·'}))
 return ''.join(c for c in t if c in '「」『』!?…〜,.·')
def latin(t):return re.findall(r'[A-Za-z][A-Za-z0-9_.-]*',re.sub(r'\{[^{}]*\}','',t))

def script_excerpt(f,a,b):
 return '\n'.join(x for x in scripts['1'][f].splitlines() if a<=int(x.split(':')[0],16)<b)
SPANS=[
 ('HYOU1.DAT','party_check_Aerith_35',0x06ff,0x071f),
 ('HYOU1.DAT','party_check_map_Aerith_47',0x0818,0x0841),
 ('HYOU1.DAT','jump_result_42',0x0806,0x0818),
 ('HYOU2.DAT','jump_result_43',0x079c,0x07b0),
 ('HYOU3.DAT','jump_result_44',0x0777,0x078b),
 ('HYOU7.DAT','jump_result_45_no_name_header',0x07b4,0x07c8),
 ('HYOU10.DAT','hot_spring_ASK',0x0a21,0x0a5b),
 ('HYOU10.DAT','hot_spring_touch_flag',0x0c74,0x0cbb),
 ('HYOU13_2.DAT','snoww_battle_and_results',0x05c3,0x06c0),
 ('HYOU13_2.DAT','snoww_polite_counter',0x06c0,0x077c),
 ('HYOU13_2.DAT','materia_appearance_and_capacity',0x07af,0x0855),
 ('HYOU5_2.DAT','crossing_ASK_and_instruction',0x1a0d,0x1a44),
]
span_evidence=[{'field':f,'label':label,'begin':hex(a),'end_exclusive':hex(b),'original_disc1_script':script_excerpt(f,a,b),'same_excerpt_all3':all(script_excerpt(f,a,b)=='\n'.join(x for x in scripts[str(d)][f].splitlines() if a<=int(x.split(':')[0],16)<b) for d in (2,3))} for f,label,a,b in SPANS]

proposals=[];variant_text=[];variant_hex=[];exact_candidates=[];failures=[];width_flags=[];unknown_glyphs={};same_raw=defaultdict(list);read_manifest={};reference_counts=Counter()
common_ids={30,31,32,33,34,35,36,37,38,39,40,41,46,47,48,49,51,52,53,54}
for f,ids in scope.items():
 allrows={str(d):{r['string_id']:r for r in packets[str(d)][f]} for d in (1,2,3)}
 read_manifest[f]={'stored_slots_each_disc':{d:len(rs) for d,rs in allrows.items()},'fully_read_active_ids':ids,'inactive_ids_not_human_read':[i for i in allrows['1'] if i not in ids],'original_string_count_each_disc':{d:topology[d][f]['original_string_count'] for d in allrows},'event_actor_names_disc1':topology['1'][f]['event_actor_names'],'new_active_draft_rows':len(ids)}
 for i in ids:
  by={d:rs[i] for d,rs in allrows.items()};r=by['1'];jp=r['japanese']
  title=jp in ('大氷河','ほら穴')
  ko=('대빙하' if jp=='大氷河' else '동굴') if title else TEXT[i]
  reason=('원작 지도 제목 大氷河. 기존 대빙하를 유지하되 같은 장소의 공식 한국어 직접 출전은 두 CSV에서 확인되지 않아 잠정으로 둔다.' if jp=='大氷河' else 'ほら穴는 구멍굴/동굴의 보통명사다. 지도 제목으로 자연스러운 동굴을 채택하되 공식 고유 지도명 대조 완료로 주장하지 않는다.') if title else REASONS[i]
  checks=['원문 이름 삽입·줄/페이지 전환·선택지·버튼·원래 영어·숫자·원문 앞뒤 공백과 문장부호 확인. 모든 제안 apply:false.']
  original_same=all(r[k]==v[k] for v in by.values() for k in ('japanese','japanese_hex','original_references'))
  if not original_same:failures.append({'field':f,'string_id':i,'failure':'original_three_disc_mismatch'})
  textvar=len({v['korean'] for v in by.values()})>1
  hexvar=len({v['patched_hex'] for v in by.values()})>1
  if textvar:variant_text.append([f,i]);checks.append('현재 한글 판독문이 디스크별로 다르므로 current_by_disc와 current_hex_by_disc를 각각 보존했다. 이것만으로 실기 표시 오류를 확정하지 않는다.')
  if not textvar and hexvar:variant_hex.append([f,i]);checks.append('현재 한글 판독문은 같지만 바이트열은 디스크별로 다르다. 같은 문구라고 바이트까지 같다고 간주하지 않는다.')
  if i in common_ids and f in ('HYOU1.DAT','HYOU2.DAT','HYOU3.DAT','HYOU7.DAT'):checks.append('HYOU1/2/3/7의 같은 활성 ID·원문은 같은 제안 문구로 유지했다.')
  if i in (35,47):checks.append('에어리스 원문 파티 조건 저장분이다. 원작 후기의 통상 파티에 에어리스가 포함된다고 주장하지 않는다. PRTYQ 03의 스크립트 근거는 evidence의 party_check 항목에 있다.')
  if i==45:checks.append('화자 클라우드는 사건 연속에 따른 추정. 원문에는 이름 헤더 없음. 원본과 같은 무기명 표시를 보존한다.')
  if i==38:checks.append('ずれた가 가리키는 대상은 미확정. 목적지/기계 부품을 확정하지 않았다.')
  if i in (57,58,60,61,62):checks.append('동일한 정중 명령형 반복은 일본어 ください의 의도적인 접근 제지 반복이다. 불필요한 종결 어미 중복과 구별해 유지한다.')
  if i==63:checks.append('汚い温泉는 snoww 화자의 표현이다. 온천 상태 플래그 C7 bit01과 전투 호출 formation679를 확인했으나 전투 장면의 적 이름·동일 개체 여부는 여기서 추정 확정하지 않았다.')
  if r['ask']:checks.append('원본 ASK 바이트와 0기준 선택 행 2·3 및 보기 텍스트 순서를 함께 보존한다. 현재문의 7칸을 복사하지 않고 일본어 원문의 4칸으로 유지했다.')
  terms=[k for k in TERMS if k in jp]
  refrows=[v for k in terms for v in TERMS[k]['rows']]
  exact=[]
  bodies=re.findall(r'「([^」]*)」',jp)
  choice_bodies=[line[4:] for line in jp.split('\n') if r['ask'] and line.startswith('    ')]
  for rr in valid:
   kind='whole_payload_raw_exact' if rr['jp_text']==jp else ('closed_speech_raw_exact' if rr['jp_text'] in bodies else ('choice_phrase_raw_exact' if rr['jp_text'] in choice_bodies else None))
   if kind:
    candidate={**rr,'match_kind':kind,'same_scene_confirmed':False,'use':'사건 또는 화자 불일치 후보. 본문 공식 동일 장면 적용 근거로 쓰지 않음. 선택지 어휘 참고는 별도 관계로 기록.'}
    exact.append(candidate);exact_candidates.append({'field':f,'string_id':i,**candidate})
  if exact:checks.append('원시 일본어 완전 일치 후보를 사람의 장면·화자 판단으로 걸렀다. 대사34는 바레트/클라우드 화자가 다르며, 선택지55는 先を急ごう가 같아도 대빙하 접촉 선택과 사건이 다르다.')
  if i==39:refrows.append(reference('Remake','020-TOWN8_TxtRes.csv','$tk_town8_4331_0040_mn11_0','표시용 전각 공백 escape/쉼표 차이만 있고 일본어 어휘는 같음. 8번가 대피 중 장난감을 나중에 가져오겠다는 아이들에게 하는 답. 화자 미표기이며 빈센트의 자기 무사 확인과 다르므로 공식 KR 괜찮을 거야를 그대로 이식하지 않음.'))
  if i==55:refrows.append(reference('Remake','140-SBIL0_TxtRes.csv','$pv_sbil0_0340_0040_cld_0','先を急ごう→서두르자: 원본 ASK의 표시용 4칸 뒤 선택지 문구와 원시 글자 동일. 클라우드의 다른 사건이므로 같은 장면 공식 문구 적용이 아니라 어휘/말투 참고로 채택.'))
  for rr in r['original_references']:
   op=rr['opcode'];reference_counts[op]+=1
   if op in ('mes','ask','mpnam'):
    off=rr['script_offset'][2:].lower()
    line=next((x for x in scripts['1'][f].splitlines() if x.split(':')[0].lower()==off),None)
    parts=line.split() if line else []
    sid_pos={'mes':3,'ask':4,'mpnam':2}[op]
    if not line or parts[1]!=op or int(parts[sid_pos],16)!=i:failures.append({'field':f,'string_id':i,'failure':'script_reference_mismatch','reference':rr,'line':line})
  checks_by_type={
   'tokens_preserved':tokens(jp)==tokens(ko),
   'source_leading_and_trailing_spaces_preserved':whitespace(jp)==whitespace(ko),
   'punctuation_preserved_with_JA_KO_comma_period_mapping':punctuation(jp)==punctuation(ko),
   'digits_preserved':re.findall(r'\d+',jp)==re.findall(r'\d+',ko),
   'original_latin_preserved':latin(jp)==latin(ko),
   'three_disc_source_equal':original_same,
  }
  if i==40:checks_by_type['expressive_long_vowel_preserved']=jp.count('ー')==ko.count('ー')
  for k,v in checks_by_type.items():
   if not v:failures.append({'field':f,'string_id':i,'failure':k,'source':jp,'proposal':ko})
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i and list(raw[4:6])==[2,3]
   lines=ko.split('\n');assert len(lines)==4 and lines[2].startswith('    ') and lines[3].startswith('    ')
  wins=[v['width'] for z in by.values() for v in z['patched_windows']]
  if not wins:wins=[v[1][2] for z in by.values() for v in z['reference_windows'] if v is not None]
  win=min(wins,default=320);pixels=line_widths(ko);px=max(pixels)
  flag='exceeds_window_estimate' if px>win else ('near_right_edge_estimate' if px>win-16 else None)
  width_info={'estimated_max_line_px':px,'estimated_line_px':pixels,'minimum_observed_window_width_px':win,'warning':flag,'default_names_assumed':True,'original_button_glyphs_fallback_12px':True,'in_game_fit_not_checked':True,'no_wording_shortened_to_fit':True}
  if flag:width_flags.append({'field':f,'string_id':i,**width_info});checks.append('추정 폭 확인 필요: '+flag+'; 문구/줄/창은 이 검토에서 줄이거나 고치지 않았다. 실기 확인은 사용자 담당이다.')
  missing=sorted(set(c for c in visible(ko) if c!='\n' and c not in '〇△☐✕♥' and c not in widths))
  if missing:unknown_glyphs[f+':'+str(i)]=missing
  holds=[]
  for t in terms:
   if 'unverified' in TERMS[t]['state']:holds.append(t)
  if holds:checks.append('공식 한국어 직접 출전이 아직 미확인인 잠정 표기: '+', '.join(holds)+'. 비공식 공략/팬 패치를 공식 근거로 쓰지 않았다.')
  speaker=re.match(r'^\{([^{}]+)\}',jp)
  speaker_info={'display_macro':speaker.group(1) if speaker else None,'determination':'source_explicit_name_macro' if speaker else ('event_actor_snoww_unnamed' if 57<=i<=66 else ('Cloud_inferred_event_continuity_no_display_header' if i==45 else 'system_or_map_title'))}
  pr={'field':f,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_by_disc':{d:v['korean'] for d,v in by.items()},'current_hex_by_disc':{d:v['patched_hex'] for d,v in by.items()},'current_windows_by_disc':{d:v['patched_windows'] for d,v in by.items()},'original_reference_windows_by_disc':{d:v['reference_windows'] for d,v in by.items()},'current_unmapped_glyphs_by_disc':{d:v['unmapped_korean_glyphs'] for d,v in by.items()},'text':ko,'reason':reason,'checks':checks,'source_control_bytes':r['control_bytes'],'source_ask':r['ask'],'source_tokens':tokens(jp),'proposal_tokens':tokens(ko),'speaker':speaker_info,'official_reference_rows':refrows,'exact_japanese_candidate_rows':exact,'term_states':{k:TERMS[k]['state'] for k in terms},'wording_provisional_terms':holds,'mechanical_checks':checks_by_type,'width_estimate':width_info,'status':'draft-provisional-name' if holds else 'draft','apply':False}
  proposals.append(pr);same_raw[jp].append(pr)

assert len(scope)==18 and len(proposals)==124
assert len(same_raw)==47
for jp,ps in same_raw.items():
 if len({r['text'] for r in ps})!=1:failures.append({'failure':'same_raw_japanese_different_Korean','locations':[[r['field'],r['string_id']] for r in ps]})
assert len(variant_text)==27 and len(variant_hex)==12
active_stored=sum(len(packets['1'][f]) for f in scope)
read_manifest_summary={'physical_maps':18,'stored_slots_in_these_maps':active_stored,'active_coordinates_fully_read':124,'unique_active_Japanese_payloads':47,'inactive_coordinates_not_human_read':active_stored-124,'other_12_GAIA_maps':'다른 담당. 이 보고서의 번역/독해 범위에서 제외.','HYOU14.DAT':'원래 추출 실패 85개 중 하나. 이 캐시에 없고 빈 맵/번역 완료로 간주하지 않음.','full_30map_1422_slot_read_claimed':False}
selected_voice_ids={
 ('Remake','030-SLUM7_TxtRes.csv','$pv_slum7_0160_0010_tif_0'):'길을 잃을까 챙겨 주는 티파의 친근한 말투 참고. 원작 설원과 같은 문구/장면은 아님.',
 ('Remake','080-SLU5B_TxtRes.csv','$ev_slu5b_1100_0140_art_0'):'폼을 잡는 클라우드를 알아채고 장난스럽게 놀리는 에어리스의 말투 참고. 후기 에어리스 등장 근거 아님.',
 ('Remake','220-PSBL0_TxtRes.csv','$ev_psbl0_0210_0020_yfi_0'):'유피의 길 잃음에 대한 늘어진 탄식/느낌표 말투 참고. 같은 사건 아님.',
 ('Rebirth','8200-JUNOE_TxtRes.csv','$JUNOE_QST_03_0300_0200_00_red'):'코스모 캐니언 뒤 레드의 젊고 솔직한 반응을 검토하는 참고. 원작 이 대사와 같은 문구가 아님.',
 ('Rebirth','8400-GOLDE_TxtRes.csv','$C3210_MAIN_3200_0400_00_cat'):'캐트시의 정중한 말투 속 불평/능청 참고. 원작 문구의 직접 공식 번역 아님.',
}
voice_rows=[reference(*k,rel) for k,rel in selected_voice_ids.items()]
query_record=[
 {'query':'site:jp.square-enix.com/ffvii_rebirth アレクサンダー','result':'공식 검색 결과는 Rebirth 일반 페이지 등을 반환했으나 이 검색에서 직접 아이템/소환수 한국어 명칭은 추가 확보하지 못했다. 이름 근거는 로컬 Rebirth 원시 대조 행이다.'},
 {'query':'site:jp.square-enix.com/ccffvii_reunion セーフティビット','result':'리유니온 공식 제품/시스템 페이지 검색 결과만으로 세이프티 비트 동일 물품의 공식 한국어를 확인하지 못했다.'},
 {'query':'"セーフティビット" "리유니온"','result':'동일 물품의 공식 한국어 직접 용례를 확보하지 못했다. 팬 패치/비공식 공략은 채택하지 않음.'},
 {'query':'"세이프티 비트" "크라이시스 코어"','result':'2020년 PSP 비공식/팬 번역 자료 등을 공식 근거에서 제외.'},
 {'query':'"마인드 업" "파이널 판타지" 공식','result':'동일 물품의 공식 한국어 직접 출전은 아직 미확인. 다른 게임의 동명 이름만으로 확정하지 않음.'},
 {'query':'site:jp.square-enix.com "大氷河"','result':'이번 제한 검색에서 같은 지명의 공식 한국어를 확보하지 못함. 공식 표기 부재를 뜻하지 않음.'},
]
web_sources=[
 {'title':'Rebirth 공식 시드 소개','url':'https://www.jp.square-enix.com/ffvii_rebirth/character/cid.html','reviewed_content':'타이니 브롱코를 모는 뛰어난 조종사이며 일행을 세계 각지로 보내 준다는 Rebirth 소개.','limit':'Rebirth의 소개로 원작의 로켓타운·우주비행사 좌절·이 설원 사건의 어휘를 대체하지 않음. 본 범위에는 비행 꿈을 직접 말하는 활성 대사가 없다.'},
 {'title':'Rebirth 공식 빈센트 소개','url':'https://www.jp.square-enix.com/ffvii_rebirth/character/vincent.html','reviewed_content':'속죄를 위해 관에서 오랜 잠을 자던 인물이라는 Rebirth 소개.','limit':'과묵함을 읽는 보조 인물 맥락. 원작 설원 문장과 같은 장면·같은 원문으로 확정한 근거는 아님.'},
]
evidence={'task':'165 대빙하 HYOU18맵 활성124 — 분신 전용 검토','apply':False,'read_scope':read_manifest_summary,'read_manifest_by_field':read_manifest,'source_files_sha256':input_hashes,'three_disc_original_japanese_hex_refs_equal':all(r['mechanical_checks']['three_disc_source_equal'] for r in proposals),'current_text_variant_coordinates':variant_text,'same_current_text_different_hex_coordinates':variant_hex,'raw_exact_reference_method':'원시 jp_text 전체 또는 원작 「」 안의 완결 대사와 문자 단위 비교. 공백/부호/어휘 정규화는 일치 근거로 사용하지 않음. 선택지는 원본 ASK의 표시용4칸과 문구를 구별해 문구 글자 전체를 원시 비교하고 별도 참고로 기록한다. 화자/사건 판정은 사람이 수행.','whole_payload_exact_coordinates':sum(any(x['match_kind']=='whole_payload_raw_exact' for x in r['exact_japanese_candidate_rows']) for r in proposals),'closed_speech_exact_candidates':[x for x in exact_candidates if x['match_kind']=='closed_speech_raw_exact'],'display_choice_raw_exact_candidates':[x for x in exact_candidates if x['match_kind']=='choice_phrase_raw_exact'],'same_scene_exact_official_Korean_applied':0,'provided_modern_candidates_human_review':{'unique_reference_rows':6,'all_selected_source_modern_candidates_reviewed':True,'punctuation_display_only_case':{'source_fields':['HYOU1.DAT','HYOU2.DAT','HYOU3.DAT','HYOU7.DAT'],'string_id':39,'source_phrase':'ああ、大丈夫だ','raw_reference':reference('Remake','020-TOWN8_TxtRes.csv','$tk_town8_4331_0040_mn11_0','CSV의 전각 공백 escape와 원작 쉼표의 차이만 있다. 일본어 어휘 차이를 주장하지 않음. 다른 인물/사건/상대이므로 빈센트의 자기 무사 확인에 KR 미래형을 그대로 이식하지 않음.'),'neighbor_rows':[reference('Remake','020-TOWN8_TxtRes.csv',x,'8번가 피난 장면 문맥 직접 확인. 원작 설원 대사 적용 근거 아님.') for x in ['$tk_town8_4331_0010_by01_0','$tk_town8_4331_0020_wm10_0','$tk_town8_4331_0030_gr01_0']]}},'reference_csv_counts':{ed:len(rs) for ed,rs in refs.items()},'reference_csv_valid_KR_counts':{ed:sum(bool(r['kr_text'].strip()) and r['kr_text']!=r['id'] for r in rs) for ed,rs in refs.items()},'reference_read_limit':'두 CSV의 모든 레코드는 프로그램으로 원시 검색했다. 여기 기재한 대응 후보/고유명사/인물 말투 행을 사람이 독해했다. 두 파일 모든 대사를 전문 독해했다고 주장하지 않는다.','terms':TERMS,'voice_reference_rows':voice_rows,'human_interpretation':['설원의 위험은 별의 인간에 대한 혐오를 증명하는 도덕적 판정이 아니다. 인간의 작음과 거친 자연을 몸으로 겪는 장면이며, 이후 가이아 발치 바레트의 성찰과 연결된다. 가이아 대사의 번역은 다른 담당이 맡는다.','클라우드는 지도를 판단하면서도 먼저 동료의 무사를 묻는다. 초기 용병의 무심함만 기계적으로 고집하지 않는다. 티파는 안심과 함께 보자는 권유, 바레트는 허세 섞인 장담, 레드는 몸의 솔직한 반응, 유피는 폭발적인 불평, 시드는 거친 푸념, 빈센트는 짧은 확인, 캐트시는 정중한 말 속 재촉을 구별했다.','에어리스의 저장 파티 분기를 후기의 통상 등장·부활이라는 작품 설정으로 확대하지 않는다. 원본 PRTYQ03 조건과 화면 원문을 보존하는 기록이다.','snoww의 ‘더러운 온천’은 그 화자의 불쾌감이다. 구체적 온천 오염 설정·알렉산더의 화신/수호자·적 전투 데이터의 동일 정체를 어휘만으로 확정하지 않는다.'],'script_excerpts_reviewed':span_evidence,'direct_battle_reference':{'field':'HYOU13_2.DAT','script_offset':'0x0612','bytes':'BATLE 00 a7 02','formation_id':679,'battle_scene_translation_in_scope':False,'same_creature_name_or_Alexander_identity_asserted':False},'map_topology_read_limit':'HYOU18맵의 제목/actor 목록과 선택 대사에 연결된 발췌를 확인. 모든 actor의 모든 명령을 전문 독해한 것으로 세지 않음.','external_searches':query_record,'official_web_context_sources':web_sources,'failed_web_open_not_used':['https://www.jp.square-enix.com/ffvii_rebirth/character/red-xiii.html','https://www.jp.square-enix.com/ffvii_rebirth/character/cait-sith.html'],'common_source_groups':[{'japanese':jp,'text':ps[0]['text'],'coordinates':[[r['field'],r['string_id']] for r in ps]} for jp,ps in same_raw.items() if len(ps)>1]}
checks={'apply':False,'rows':len(proposals),'fields':len(scope),'unique_raw_Japanese':len(same_raw),'all_source_coordinates_in_exclusive_HYOU_scope':all(r['field'].startswith('HYOU') and r['string_id'] in scope[r['field']] for r in proposals),'new_coverage_not_published_by_clone':0,'original_reference_counts':dict(reference_counts),'current_text_variants':len(variant_text),'same_current_text_different_hex':len(variant_hex),'three_disc_unmapped_current_glyphs':sum(len(z) for r in proposals for z in r['current_unmapped_glyphs_by_disc'].values()),'original_tokens_spaces_punctuation_digits_latin_check_failures':failures,'all_same_raw_JP_groups_same_KO':all(len({r['text'] for r in ps})==1 for ps in same_raw.values()),'ASK_rows':sum(bool(r['source_ask']) for r in proposals),'ASK_calls':sum(len(r['source_ask']) for r in proposals),'acquisition_rows':sum('手にいれた!' in r['japanese'] for r in proposals),'all_acquisitions_use_canonical':all(r['text'].endswith('손에 넣었다!') for r in proposals if '手にいれた!' in r['japanese']),'capacity_rows':sum(r['string_id']==68 for r in proposals),'width_flags':width_flags,'width_check_limits':'현재/원본 창 너비의 최소값과 현재 글리프 폭으로 기본 이름 길이를 가정한 추정. 프레임 여백/커서/실기 렌더링 미확인. 원문 줄과 공식 어휘를 폭 맞춤으로 변경하지 않음.','new_proposal_glyphs_not_in_loaded_width_table':unknown_glyphs,'all_input_hashes_still_unchanged':all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in input_hashes.items()),'source_build_or_game_execution':False,'no_outputs_global_ledger_ROM_PPF_Pipeline_modifications_by_this_helper':True,'scope_unread_counts':read_manifest_summary}

note_lines=[
 '# 대빙하 HYOU 구간 번역 검토 — 165 분신',
 '',
 '담당은 HYOU로 시작하는 성공 추출 18맵의 활성 124좌표다. GAIAFOOT/GAIA_*/GAIIN_*48좌표는 본체 담당으로 이 파일에서 번역하지 않았다. 모든 제안은 apply:false이며 본체가 최종 통합한다. ROM 빌드·게임 실행은 하지 않았다.',
 '',
 '## 읽은 범위와 남은 범위',
 '',
 '124좌표의 일본어·현재 한글을 독해했다. 세 디스크의 일본어 원문·hex·MES/ASK/MPNAM 참조는 모두 같고, 현재문은 27좌표에서 다르며 같은 현재문이라도 12좌표는 hex가 다르다. 이를 실제 게임 표시 오류로 단정하지 않는다. 담당 18맵에 저장된 1,368슬롯 중 비활성 1,244좌표는 전문 독해하지 않았다. 좌표 목록은 evidence의 read_manifest_by_field에 남겼다. 전체30맵1,422슬롯을 읽었다고 세지 않는다. HYOU14.DAT는 원래 읽지 못한85필드 중 하나로 캐시에 없으며 빈 맵이나 완료 구간이 아니다.',
 '',
 '## 장면과 인물',
 '',
 '스노보드 이후 착지 결과·동료들의 무사 확인·지도 열기·혹한 체감이 이어진다. 클라우드의 관찰은 담담하지만 무사를 묻는 마음을 지운 냉담함은 아니다. 티파는 동료를 안심시키고 함께 움직이자고 권한다. 바레트는 호기롭게 장담하고, 레드는 눈이 귀 안에 들어간 불편을 솔직하게 내비친다. 유피는 즉각 비명을 지르며, 시드는 오래 끄는 거친 푸념을 한다. 캐트시는 공손한 어조로도 재촉과 능청을 드러내고, 빈센트는 필요한 확인을 짧게 끝낸다.',
 '',
 '이 가혹함을 별이 인간을 미워하기 때문이라는 도덕 설정으로 해설하지 않는다. 인간이 적응하고 건축해 온 일상 바깥에서 신체가 느끼는 한계이며, 다음 가이아 발치의 성찰에 앞서는 체험이다. 원문에 없는 철학 설명을 인물 대사 안에 덧붙이지 않았다.',
 '',
 '원본의 에어리스 대사35·47은 HYOU1/2/3/7에 저장되어 파티 조건으로 참조된다. HYOU1의 PRTYQ03→MES35(0x0714), PRTYQ03→MES47(0x0839)을 확인했다. 원작 이야기의 후기 통상 파티에 에어리스가 있다고 주장하지 않는다. 저장 대사와 설정상 실제 도달 가능한 구성을 구분한다.',
 '',
 '설녀처럼 보이는 무기명 인물의 실제 actor 이름은 snoww다. 접촉을 거듭할 때 57→58→59→60→61→62로 경고가 누적된다. 원문이 ください를 반복하므로 정중 명령형의 반복은 의도적으로 남기고, 온천에 댄 손으로 만졌다고 화를 내는63에서 반말로 돌변시킨다. 원문의 汚い는 이 인물의 평가다. 그 한마디를 객관적인 온천 오염 설정으로 확대하지 않는다.',
 '',
 'HYOU10/55의 ASK(0x0a3a) 뒤 접촉 경로의56(0x0c88), C7 bit01 설정(0x0c8d/0x0ca9)을 확인했다. HYOU13_2/63 뒤 직접 전투 호출0x0612의 진형은679다. 승패 후64/65/66과 알렉산더 마테리아67·소지 한도68의 분기가 이어진다. 진형 번호만으로 전투 적의 이름이나 이 인물이 알렉산더 자체라는 정체를 단정하지 않았다. 구체적 조건 발췌는 evidence의 script_excerpts_reviewed에 있다.',
 '',
 '## 공식 문구와 고유명사',
 '',
 '두 CSV를 원시 일본어로 검색했고, 선택된 후보와 인물/명칭 행을 직접 읽었다. CSV52,190행 전체를 사람이 전문 독해했다고 주장하지 않는다. 전체 payload가 문자 단위로 같은 현대판 대사는0좌표다. 완결 대사 구절「あたりまえだ」는 Remake 클라우드의 다른 사건1행과 같지만 본문은 바레트이므로 동일 장면 공식 이식 근거가 아니다. 공백·문장부호를 지우거나 정규화해 같다고 판정하지 않았다. 빈센트39의 ああ、大丈夫だ와 Remake 020-TOWN8/$tk_town8_4331_0040_mn11_0은 전각 공백 표시와 쉼표만 다르며 일본어 어휘는 같다. 이 후보는 인접3행도 읽었다. 8번가 대피 중 장난감을 나중에 가져올 수 있느냐는 아이들에게 하는 답이고, 클라우드에게 자신의 무사를 알리는 빈센트와 화자·상대·사건이 다르다. 공식 미래형 괜찮을 거야를 그대로 이식하지 않은 이유는 이 문맥 차이이며 부호 차이 자체가 아니다. 선택지55의 先を急ごう는 표시용4칸을 제외한 문구 글자가 현대판4행과 같지만 사건이 다르다. Remake 140-SBIL0/$pv_sbil0_0340_0040_cld_0의 클라우드 말투 ‘서두르자’를 어휘 참고로 채택했다. 같은 단어를 사람이 참고하는 일과 완전 동일 장면의 공식 문구 적용은 구별한다.',
 '',
 '| 이름 | 채택/상태 | 원시 행과 한계 |',
 '|---|---|---|',
 '| ポーション | 포션 | Remake Resident/$item_potion, 같은 아이템 명칭 직접 대조 |',
 '| エリクサー | 엘릭서 | Remake Resident/$item_elixir, 같은 아이템 명칭 직접 대조 |',
 '| アレクサンダー | 알렉산더 | Rebirth Resident/$WORLD_CDV_01_0100_26000_00_chd 및 $WORLD_CDV_01_0300_0700_00_chd, 같은 소환수 이름. 코렐 가상전투를 원작 설원 사건과 동일시하지 않음 |',
 '| ぜんたいか | 전체화 | 사용자 정본. Remake 080-SLU5B/$tk_slu5b_45_0261_0020_mbn_0의 『ぜんたいか』味→『전체화』맛이라는 동일 명칭 인용. 원작 메뉴·기능·획득 문장 전체의 직접 대조 아님 |',
 '| はんいか | 범위화(비교만) | Remake Resident/$Item_M_SUP_001 및 _Keyboard. 실제 다른 JP 이름이며 전체화와 자동 치환하지 않음 |',
 '| セーフティビット | 세이프티 비트, 잠정 | 두 CSV에 없고 관련작 제한 검색에서도 같은 물품의 공식 한국어 직접 출전 미확인 |',
 '| マインドアップ | 마인드 업, 잠정 | 두 CSV에 없으며 다른 게임의 동명 아이템을 동일 물품 근거로 쓰지 않음 |',
 '| 大氷河 / ほら穴 | 대빙하(지명 잠정) / 동굴(보통명사 번역) | 같은 장소의 공식 한국어 직접 대조 미확인 |',
 '',
 '전체화는 work/all-materia-provenance-review-122.json과 applied-122.json의 보호 판단을 확인했다. 아이스크림 명칭 인용을 원작 마테리아의 메뉴·기능 전체가 직접 확인된 것처럼 승격하지 않았다. 각 근거의 raw JP/KR·판본·file·id·CSV행은 evidence와 해당 제안에 남겼다.',
 '',
 '관련작 외부 검색에서 팬 패치나 비공식 공략을 공식 표기의 출전으로 채택하지 않았다. 이번 검색 실패를 공식 표기 부재의 증명으로 쓰지 않는다. 인물 해석 보조 자료로 [리버스 공식 시드 소개](https://www.jp.square-enix.com/ffvii_rebirth/character/cid.html)의 조종사 설명과 [리버스 공식 빈센트 소개](https://www.jp.square-enix.com/ffvii_rebirth/character/vincent.html)의 속죄·오랜 잠 맥락을 확인했다. 이 판본의 소개를 원작 설원 사건이나 원작 시드의 말투 전체와 동일시하지 않았다.',
 '',
 '## 번역과 검증',
 '',
 '이름 매크로·LF/NEW·버튼 글리프·선택지 순서·원문 들여쓰기·앞뒤 공백·원래 영어·숫자·표현 부호를 보존했다. 일본어 、/。는 한국어 ,/.로 대응시켰다. HYOU7/45 원본에는 이름 헤더가 없으므로 D2·D3 현재문에 붙은 {CLOUD}는 채택하지 않았다. 획득6좌표는 손에 넣었다!, 마테리아 소지 한도2좌표는 사용자 정본을 사용했다.',
 '',
 'HYOU1/2/3/7의20종 공통 반응은 총80좌표에서 같은 문구를 쓴다. 점프 결과42/43/44/45는 부정 정도와 大きく의 차이가 있어 별개로 번역한다. 눈에 띄는 종결 중복은 온천 관찰55 ‘않았네’→접촉56 ‘온천이군’처럼 문맥에 맞게 풀었다. 지도야, 지도!와 ねえねえ, 설녀의 ください 연속처럼 의도적인 반복은 남겼다.',
 '',
 '창 폭은 현재 글리프와 관찰 창 너비로 추정했으며 실기에서 확인하지 않았다. 폭 때문에 정식 어휘·조사를 잘라내거나 새 줄/창을 확정하지 않았다. 추정 위험 좌표는 아래와 checks.json에 있다.',
 '',
]
for w in width_flags:note_lines.append(f"- {w['field']}/{w['string_id']}: 문구 최대 {w['estimated_max_line_px']}px / 관찰 최소 창 {w['minimum_observed_window_width_px']}px, {w['warning']}.")
if not width_flags:note_lines.append('- 추정 위험 좌표 없음. 실제 창 여백과 사용자 지정 이름 길이는 실기 확인이 남는다.')
note_lines += ['', '제안 전문은 '+PREFIX+'suggestions.json, 원시 근거와 미독해 좌표는 '+PREFIX+'evidence.json, 형식·폭 검사는 '+PREFIX+'checks.json에 저장한다. 공용 outputs와 장부는 본체만 갱신한다.', '']
for suffix,obj in [('suggestions.json',proposals),('evidence.json',evidence),('checks.json',checks)]:
 (WORK/(PREFIX+suffix)).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(WORK/(PREFIX+'notes.md')).write_text('\n'.join(note_lines),encoding='utf-8')
print(json.dumps({'rows':len(proposals),'fields':len(scope),'unique':len(same_raw),'failures':failures,'width_flags':width_flags,'unknown_glyphs':unknown_glyphs,'reference_counts':dict(reference_counts),'text_variants':len(variant_text),'hex_variants':len(variant_hex),'unread_stored':active_stored-124,'inputs_unchanged':checks['all_input_hashes_still_unchanged']},ensure_ascii=False))
if failures:raise SystemExit(2)
