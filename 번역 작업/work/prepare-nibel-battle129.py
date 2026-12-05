from pathlib import Path
from collections import defaultdict,Counter
import csv,json,re,sys
w=Path('work');p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');dump=lambda n,o:(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
data=[json.loads(l)for l in(w/'nibel-battle-129/scene-lines.jsonl').read_text(encoding='utf8').splitlines()]
manual='''ファニーフェイス|퍼니 페이스|장음 기호를 별도 하이픈으로 옮긴 현행 퍼니-페이스를 교정. 같은 적의 정식 한국어 전문은 직접 확인하지 못했다.|provisional
ギロフェルゴ|기로펠고|원문 음역인 현행 표기를 유지. 같은 적의 정식 한국어 직접 자료 미확인.|provisional
鎖|사슬|매달리는 적과 같은 진형에 저장된 구성 요소명. 일반 명사 사슬을 유지하며 독립 몬스터의 설정을 덧붙이지 않는다.|generic
ミラージュ|미라주|ミラージュ의 외래어 표기를 미라주로 정리. 장음의 별도 하이픈은 제거. 같은 적의 정식 한국어 전문은 미확인.|provisional
ジャッジ|저지|고유 적명 ジャッジ를 저지로 음역. 현행 저울은 적의 모양에 의존해 이름을 다른 명사로 바꾼 번역이라 교정. 현대판 저지먼트 레이는 다른 전체 명칭이므로 공식 적명 근거로 쓰지 않음.|provisional
ブラックバット|블랙 배트|자연스러운 현행 음역 유지. 같은 적의 정식 한국어 전문 직접 확인은 남음.|provisional
イン|인|カタカナ 인명을 인으로 옮겨 뒤의 インパンチ와 대응시킨다. 음양의 뜻만으로 음이라는 한국 한자음을 확정하지 않음. 현대판 개별 머리 이름의 정식 한국어는 직접 미확인.|provisional
ヤン|양|개별 머리의 이름과 메시지 주어를 양으로 통일. 정식 한국어 개별 이름 직접 확인은 남음.|provisional
イン・ヤン|인・양|두 개별 명칭을 결합하고 원문 이름 내부의 가운데점을 보존. 현대판 イン＆ヤン의 연결 부호와 한국어 전체 표기는 직접 미확인이라 앤이나 &를 임의로 추가하지 않음.|provisional
ロストナンバー|로스트 넘버|현행 음역의 불필요한 끝 하이픈만 제거. 같은 이름의 세 적ID는 원본 변형 호출에 연결되므로 모두 같은 번역. 정식 한국어 전문 직접 확인은 남음.|provisional
スピードサウンド|스피드 사운드|앞선33의 같은 위치·원문·번역을 유지. 동일 적의 정식 한국어 직접 자료는 미확인.|provisional
キュビルデュヌス|큐빌듀누스|리버스 MAI의 같은 종 생태 설명에서 정식 큐빌듀누스를 확인. 앞선33과 같은 명칭. 종명 일치의 근거이며 설명 전체를 같은 원작 대사로 취급하지 않음.|official_name_in_sentence
ズー|즈|리버스 MAI가 ズー의 사회·생태를 설명하는 대조 행에서 정식 종명 즈를 확인. キングズー 전체를 이 적명으로 대체하지 않고 ズー 부분만 대응.|official_name_in_sentence
ダブルブレイン|더블 브레인|앞선33과 같은 원문·위치의 현행 음역 유지. 같은 적의 공식 한국어 전문은 직접 미확인.|provisional
スクリーマー|스크리머|원문 スクリーマー를 스크리머로 옮김. 현행 스트리머는 ストリーマー에 해당하므로 교정. 같은 적의 정식 한국어 전문은 미확인.|provisional
マテリアキーパー|마테리아 키퍼|원문 명칭의 현행 음역에서 끝 하이픈만 제거. 원작 재방문 보스의 이름이며 회상 시점에 새로 등장한다고 서술하지 않음. 리버스 한국어 UI 전문의 직접 검증은 남음.|provisional
ドラゴン|드래곤|원문의 보통 종명과 현행 표기를 유지.30 회상 드래곤과 같은 명칭이지만 적ID·진형은 달라 같은 개체라고 단정하지 않음.|generic
カッター|커터|현행의 장음 하이픈을 제거한 동작명. 같은 기술의 정식 전문 직접 확인은 남음.|provisional
のろいの言葉|저주의 말|원문의 저주를 담은 말이라는 뜻과 자연스러운 현행 명칭 유지.|generic
ファニーのいき|퍼니의 숨결|앞의 퍼니 페이스 이름을 줄여 부르는 ファニー와 호흡의 いきを 살림. 원문에 없는 화염·독 속성을 이름에 추가하지 않음.|provisional
じょうしょう|상승|높이 올라가는 동작명. 원문에 없는 강화 효과나 공중 공격을 덧붙이지 않음. 실제 이름 표시 여부는 별도 검수.|generic
ギロチン|길로틴|현행 외래어 기술명을 유지. 같은 기술의 공식 한국어 전문 직접 확인은 남음.|provisional
変形1(この字を見たらレポート)|변형1(이 글자가 보이면 보고)|개발자용으로 보이는 괄호 안 지시도 원문 일부로 번역. 숫자1과 괄호를 보존하고 일반 필살기처럼 새 이름을 붙이지 않음. 원본에서 실제 호출되지만 표시 여부는 미확인.|internal
鎖につかまる|사슬 붙잡기|사슬을 붙잡는 내부 동작을 이름 형식으로 번역. 아래 실패 동작과 같은 사슬 붙잡기를 되풀이.|internal
鎖につかまるけど失敗|사슬 붙잡기 실패|위와 같은 행동의 실패 변형. 같은 일본어 공통 부분은 같은 한국어로 대응하며 실패라는 조건을 남김.|internal
スイングアタック|스윙 어택|자연스러운 현행 음역 유지. 같은 기술의 정식 한국어 전문 미확인.|provisional
リフレクション|리플렉션|저장 기술명의 참고 음역. 이번 선택 AI 호출·조종/버서크 목록에서 사용을 확인하지 못함.|provisional
スピンアタック|스핀 어택|같은 원문 명칭이 두 기술ID에 있으므로 같은 현행 음역을 유지. 같은 기술의 공식 한국어 전문 미확인.|provisional
????|????|원문 네 개의 ASCII 물음표 자체가 기술명. 번역하거나 전각으로 바꾸지 않음.|literal
左下へかたむく|왼쪽 아래로 기울기|방향과 기울어지는 동작을 모두 보존. 일반 공격명과 구별되는 내부 자세 이름이며 화면 표시 여부는 미확인.|internal
ファイラ|파이라|리메이크의 같은 마법명 정식 파이라 채택. 같은 원문 명칭과 기존 전투 표기를 유지.|official_magic
右下へかたむく|오른쪽 아래로 기울기|왼쪽 아래로 기울기와 공통 동작을 같게 옮기고 방향만 원문대로 구별.|internal
吸血|흡혈|원문의 동작명과 현행 표기를 유지. 리메이크의 같은 어휘 흡혈도 확인했으나 다른 적의 기술이므로 동일 개체·효과의 근거로 삼지 않음.|generic
かわす|피하기|회피 동작의 참고 후보. 이번 선택 AI 호출·조종/버서크 목록에서 직접 사용을 확인하지 못해 확정 초안에서 보류.|internal
インパンチ|인 펀치|개별 적명 인을 그대로 사용한 펀치. 읽을 수 없는 현행 문자열을 교정하며 다른 주체의 공격으로 바꾸지 않음.|provisional
サドインアタック|새디스틱 어택|サド와 イン을 겹친 조합으로 읽히는 기술명. 가학적 공격의 뉘앙스를 전하는 현행 표현을 유지. 공식 전문 및 조어 의도는 직접 미확인이라 해석 확정으로 기록하지 않음.|provisional
消える|사라지기|같은 기술ID334의 원문·원시 바이트와 앞선 주논/코스모 번역 사라지기가 일치. 사망 때의 내부 동작 호출과 실제 이름 표시 여부는 구별.|internal
サンダラ|선더라|리메이크의 같은 마법명 정식 선더라를 채택.|official_magic
ブリザラ|블리자라|리메이크의 같은 마법명 정식 블리자라를 채택. 현행 미해석 문자열을 교정.|official_magic
ヤン自爆|양 자폭|개별 적명 양과 자폭의 행위를 모두 보존. 원문에 없는 느낌표를 덧붙이지 않음.|generic
ヤンよろこび|양의 기쁨|주체 양과 기뻐하는 내부 반응명. 아래 표시 문장의 기뻐하고 있다와 의미를 맞춤.|internal
ヤンこうこつ|양의 황홀경|こうこつ의 도취·황홀한 상태를 살린 내부 반응명. 아래 메시지 興奮과는 원문 어휘가 달라 억지로 같은 단어로 통일하지 않음.|internal
ヤンはよろこんでいる。|양은 기뻐하고 있다.|원문은 기뻐한다고 직접 진술. 현행 기쁜 것 같다는 추측을 덜어 원문의 확신 정도로 맞춤. 문장부호는 한국어 마침표로 대응.|message
ヤンは興奮している。|양은 흥분하고 있다.|위와 같은 주체·서술 형식을 유지하고 원문의 상태 차이만 구별. 두 반응은 다른 스크립트라 종결형을 기계적으로 바꾸지 않음.|message
パンチ|펀치|같은 일반 동작명 펀치. 앞선 코렐 열차 전투와 명칭은 같지만 기술ID는 달라 같은 기술 데이터라고 단정하지 않음.|generic
変形2(この字を見たらレポート)|변형2(이 글자가 보이면 보고)|변형1과 같은 원문 괄호 지시·한국어 문구를 유지하고 숫자2만 원문대로 대응. 실제 호출과 화면 표시를 구별.|internal
サンダー|선더|리메이크의 정식 마법명 선더. 이번 선택 AI 직접 호출은 확인하지 못한 저장명이므로 참고 후보로 보류.|official_magic
触手|촉수|원문의 신체 부위명. 리메이크의 같은 어휘 촉수를 참고하되 다른 적의 부위·기술을 로스트 넘버의 동일 기술 증거로 삼지 않음.|generic
アスピル|아스필|리메이크에서 확인한 정식 마법명 아스필. 에어리스의 현대판 무기 능력과 로스트 넘버의 행동을 같은 사건으로 취급하지 않음.|official_vocabulary
バイオラ|바이오라|리메이크의 같은 마법명 정식 바이오라를 채택.|official_magic
クエイラ|퀘이라|クエイク 계열의 クエイラ를 퀘이라로 음역. 읽을 수 없는 현행 문자열 교정. 리메이크·리버스 로컬 자료와 이번 관련작 조사에서 같은 전체 마법명의 공식 한국어 직접 근거는 미확인.|provisional
バイオ|바이오|리메이크의 같은 정식 마법명 바이오. 이번 선택 AI 직접 호출은 확인하지 못한 저장명이므로 참고 후보로 보류.|official_magic
クエイク|퀘이크|계열명의 참고 음역. 이번 선택 AI 직접 호출은 확인하지 못해 보류하며 같은 공식 한국어 전문의 직접 근거는 미확인.|provisional
ロストブロー|로스트 블로우|자연스러운 현행 음역 유지. 같은 보스 기술의 공식 한국어 전문 직접 확인은 남음.|provisional
ソニックアタック|소닉 어택|앞선33과 같은 원문·위치·번역 유지. 동일 기술의 정식 한국어 직접 자료 미확인.|provisional
ハリアー|해리어|앞선33의 같은 기술명 음역 유지. 발음을 새로 추정해 바꾸지 않으며 공식 전문 직접 확인은 남음.|provisional
へばりつき|달라붙기|앞선33과 같은 원문·위치·번역 유지. 대상에 달라붙는 동작을 이름으로 옮김.|generic
チョコボだ!|초코보다!|앞선33의 같은 저장 문구 후보를 유지. 선택 적의 공용 AI에서 초코보를 찾는 별도 조건 아래에 있으므로 이 진형의 일반 표시 대사로 확정하지 않음.|conditional_message
チョコボをつかまえた。|초코보를 잡았다.|앞선33의 같은 저장 문구 후보 유지. 공용 AI의 포획 조건과 현재 활성 진형을 구별하며 실제 표시 경로 미확인.|conditional_message
ツメ|발톱|일반 신체 부위와 공격 동작을 나타내는 자연스러운 현행 표현 유지.|generic
大旋風|대선풍|원문 한자 명칭에 대응하는 현행 표현 유지. 같은 기술의 정식 한국어 전문 직접 확인은 남음.|provisional
ズーはいかりをおぼえた。|즈가 분노했다.|공식 종명 즈를 문장 주어에 반영하고 분노가 생긴 상태를 간결한 전투 안내로 번역. 같은 문장이 한 AI의 다른 분기에 반복되므로 번역도 같게 유지.|message
吸収|흡수|앞선33의 같은 원문·번역 유지. 리메이크 일반 상태 용어 흡수는 어휘 근거이며 같은 적의 동일 기술 근거는 아님.|generic
にらみ|노려보기|앞선33과 같은 원문·위치·현행 동작명 유지.|generic
鉄球|철구|같은 기술ID443의 원문·원시 바이트와 앞선 미스릴 광산 번역 철구를 맞춤. 리메이크의 다른 적 부위명은 어휘 참고만 함.|generic
鉄撃震|철격진|쇠의 타격·울림을 결합한 한자 조합명의 현행 음역 유지. 정식 한국어 전문과 조어 의도 직접 확인은 남음.|provisional
雄叫び|포효|짐승의 큰 울음이라는 문맥을 전하는 자연스러운 현행 기술명 유지.|generic
カギヅメ|갈고리 발톱|鉤爪의 굽은 갈고리 모양 발톱을 동작명으로 번역. 단순 발톱 ツメ와 원문 어휘 차이를 남김.|generic
大角|큰 뿔|원문의 크기 수식과 신체 부위가 모두 있는 현행 이름 유지.|generic
ヘルコンボ|헬 콤보|자연스러운 현행 외래어 이름 유지. 같은 기술의 정식 한국어 전문 직접 확인은 남음.|provisional
トライン|트라인|원문 トライン의 음역. 세 갈래라는 추정 어원을 확정 설정으로 덧붙이지 않으며 같은 정식 한국어 전문 직접 근거는 미확인.|provisional
ケアルラ|케알라|리메이크의 같은 마법명 정식 케알라를 채택. 현행 미해석 문자열 교정.|official_magic
ドラゴンファング|드래곤 팡|자연스러운 현행 외래어 기술명 유지. 같은 기술의 정식 한국어 전문 직접 확인은 남음.|provisional
火炎放射|화염방사|같은 기술ID80의 원문·원시 바이트와 앞선 미스릴 광산 번역 화염방사를 유지. 리메이크 다른 적의 같은 어휘와도 일치하나 같은 사건은 아님.|generic'''
choices={}
for line in manual.splitlines():
 jp,ko,note,level=line.split('|');assert jp not in choices;choices[jp]={'text':ko,'reason':note,'evidence_level':level}
assert set(choices)=={r['japanese']for r in data},(set(choices)-{r['japanese']for r in data},{r['japanese']for r in data}-set(choices))
dump('nibel-battle-decisions-129.json',choices)
refs=[];read_counts={}
for edition in ['Remake','Rebirth']:
 with(p/'원본자료/리메이크-리버스'/(edition+'.csv')).open(encoding='utf-8-sig',newline='')as f:
  rows=list(csv.DictReader(f));read_counts[edition]=len(rows)
 for r in rows:
  exact=[t for t in choices if t==r['jp_text']or t==r['jp_actor']]
  species=edition=='Rebirth'and r['id']in ['$WORLD_MGV_01_0700_0500_00_msg','$WORLD_MGV_01_0700_0600_00_msg','$WORLD_MGV_01_0700_0900_00_msg','$WORLD_MGV_01_0700_2000_00_msg','$WORLD_MGV_01_0700_2300_00_msg','$WORLD_MGV_01_0700_2400_00_msg']
  if exact or species:refs.append({'edition':edition,'matched_terms':exact or(['ズー']if'ズー'in r['jp_text']else['キュビルデュヌス']),**{k:r[k]for k in ['file','id','jp_actor','kr_actor','jp_text','kr_text']}})
dump('nibel-battle-official-references-129.json',refs)
# Published33 is authoritative; its four conditional AI rows were already included in the legacy battle counter.
prior={};doc=Path('outputs/33-니블헤임-회상-니블산과-마황로.md').read_text(encoding='utf8')
for line in doc.splitlines():
 m=re.match(r'\| (\d+) · (enemy|ability|enemy_message)/(\d+) · (\d+)(?: · actor (\d+)/AI (\d+))? \|',line)
 if not m:continue
 n,kind,slot,eid,actor,script=m.groups();cells=line.split(' | ');jp=cells[2].strip('`');ko=cells[4].strip('`');key=(int(n),kind,int(slot),int(actor)if actor else None,int(script)if script else None)
 assert key not in prior;prior[key]={'scene':int(n),'kind':kind,'slot':int(slot),'actor':key[3],'script':key[4],'entity_id':int(eid),'japanese':jp,'text':ko,'prior_output':'33-니블헤임-회상-니블산과-마황로.md','conditional_message':kind=='enemy_message'}
assert len(prior)==23
old=[json.loads(l)for l in(w/'nibel-mountain-battle/scene-lines.jsonl').read_text(encoding='utf8').splitlines()];fresh={tuple(r[k]for k in ['scene','kind','slot','actor','script']):r for r in data if 1 in r['discs']}
for key,q in prior.items():
 r=fresh[key];oldr=next(r for r in old if 1 in r['discs']and tuple(r[k]for k in ['scene','kind','slot','actor','script'])==key)
 assert r['japanese']==q['japanese']==oldr['japanese']and r['entity_id']==q['entity_id']
 assert r['japanese_hex']==oldr['japanese_hex']and choices[r['japanese']]['text']==q['text']
 q['japanese_hex']=r['japanese_hex'];q['source_reverified']=True
sources={'official_csv_rows_read':read_counts,'retained_official_rows':len(refs),'prior_reprises':list(prior.values()),'new_count_excludes_all23_prior_rows_including4_conditional_messages':True,'technical_references':[{'url':'https://wiki.ffrtt.ru/index.php/FF7/Battle/Battle_Scenes/Battle_Script','scope':'92 mode0x20는 적 행동,0x24는93메시지 표시 중 전투 대기. 원본143의36/0 두 호출을 기술0으로 잘못 세지 않음.'},{'url':'https://wiki.ffrtt.ru/index.php/FF7/Battle/Battle_Scenes/Battle_AI_Addresses','scope':'AI 주소·마스크 해석 참고. 조건별 실제 화면 재현은 하지 않음.'}],'related_title_search':{'official_sites_searched':['jp.square-enix.com/ffvii_rebirth','square-enix.com','jp.square-enix.com/ccffvii_reunion','blog.ko.playstation.com'],'scope':'키퍼·즈·인/양 및 관련작의 공식 공개 한국어 명칭을 추가 검색. 로컬 직접 종명 근거 외 새로운 같은 전체 이름의 공식 직접 자료는 확보하지 못함. 팬 공략·자동 번역 검색문·영상 제목은 정식 명칭 확정 근거로 쓰지 않음.','limitation':'게임 UI 전체의 부재를 뜻하지 않음. 출시판 한국어 도감/기술명 직접 대조는 추가 확인 필요.'},'runtime_checked':False,'apply':False}
dump('nibel-battle-reading-sources-129.json',sources)
print('수동결정',len(choices),'공식행',len(refs),'두CSV전체읽기',read_counts,'기발행23원문/hex/제안일치',len(prior))

