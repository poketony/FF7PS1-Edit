from pathlib import Path
from collections import Counter
import json,re
w=Path('work')
rows=[json.loads(s) for s in (w/'marsh-mine-battle'/'scene-lines.jsonl').read_text(encoding='utf-8').splitlines()]
proposals={
'ミドガルズオルム':('미드가르드오름','리버스 8100-GRASE/$C2010_MAIN_1300_1000_00_tif,1700_1900_00_gro,1800_0200_00_gro. 같은 습지의 뱀 이름을 공식 표기로 적용. 현행 미드갈 즈오름 교정.'),
'アークドラゴン':('아크 드래곤','현행 이름 유지. 로컬 대조표와 관련 작품 검색에서 동일 종의 공식 한국어를 확보하지 못해 잠정 표기로 둠.'),
'マドゥジュ':('마두주','ドゥ의 두 발음과 ジュ의 주를 살린 잠정 음역. 현행 마도쥬에서 교정. 같은 종의 공식 한국어는 추가 확인.'),
'クロウラー':('크롤러','현행 음역 유지. 원작의 동일 종 공식 한국어 추가 확인.'),
'カスタネッツ':('캐스터네츠','현행 이름 유지. 같은 종의 공식 한국어 추가 확인.'),
'かみつき':('물기','같은 원문이 다른 내부 기술 ID에 있어도 같은 동작명으로 연결. 광산 적의 현행 물기를 기준으로 습지 쪽 깨진 판독도 통일. 정식 대조표의 エレベーター 같은 부분 문자열을 근거로 삼지 않음.'),
'ベータ':('베타','베타라는 기술명의 일반적인 음역. 원문의 숫자·그리스 문자로 임의 대체하지 않음. 같은 기술의 공식 한국어 자막·기술 표시는 추가 확인.'),
'ふきとばし':('날려 버리기','상대를 날리는 동작명. 짧은 어간 날림보다 자연스러운 동작명으로. 원문이 명시하지 않은 전투 효과 설명을 이름에 덧붙이지 않음.'),
'変身':('변신','원작에 저장된 행위 이름. 의미에 맞는 일반어로 번역. 이 이름이 실제 화면에 표시되는지 미확인이고, 표시 문구라 단정하지 않음.'),
'ツメ':('발톱','아크 드래곤의 발톱 동작명. 리메이크의 다른 적에서는 같은 일본어가 갈고리·집게발로 번역되므로 단어만 같다는 이유로 그 표현을 강제하지 않음.'),
'火炎放射':('화염방사','현행 기술명 유지. 리메이크 Resident/$bt_AirBuster_Vernier01·02 등의 기술명도 화염방사다. 같은 아크 드래곤의 기술을 확인한 것은 아니므로 원작 기술의 공식 대응이라고 주장하지 않음.'),
'鉄球':('철구','현행 기술명 유지. 리메이크 Resident/$en_SmogFact_Subspecies_IronBall의 일반 어휘도 철구이나 다른 적의 명칭이다. 의미·용례 참고로만 둠.'),
'スワンプシュート':('스왐프 슛','현행 스엄프를 スワンプ의 스왐프로 교정한 잠정 기술명. シュート의 스포츠식 슛 표기는 유지. 관련 공식 작품의 동일 기술 표기 추가 확인.'),
'コールドブレス':('콜드 브레스','현행 명칭 유지. 같은 기술의 공식 한국어 추가 확인.'),
'2段アタック':('2단 어택','현행 명칭 유지. 원래 숫자2 보존. 같은 기술의 공식 한국어 추가 확인.'),
'ハサミスパーク':('시저 스파크','현행 시져 스파크의 시져를 시저로 정리한 잠정명. 원작 하사미의 직역 가위·집게 중 하나로 성급히 확정하지 않고 현행 명명의 연속성을 둠. 동일 기술의 정식 명칭 추가 확인.'),
}
intro="""# 습지·미스릴 광산 전투 이름과 기술 초안

대상은 디스크 1의 진형469와471–479에 속한 장면117·118·119의 적 이름·기술명27행이다. 디스크 2·3의 같은 원본·현행 자료도 추출해 별도 판독을 보관했다. 원본 SCENE.BIN은 세 디스크가 동일하고 현행 파일 전체는 디스크1과2·3이 다르다. 이번에 선택한27행은 실제 문자열·바이트를 대조한 결과 현행도 세 디스크가 일치했다. 표의 현재 한글은 디스크1을 대표로 적었다.

## 구간과 번역 판단

원작 습지의 미드가르드오름은 피해 지나갈 수 있는 위협이다. 리버스에서의 보스 진행을 이유로 원작도 반드시 싸우는 전투로 설명하지 않는다. 원작 WORLD 스크립트의 진형469 호출을 확인했고, 광산 네 맵의 활성 조우표에서471–479를 읽었다. 조우표의 비활성 둘째 표와, 같은 적을 담고 있어도 이번 호출에 잡히지 않은 진형470은 포함하지 않았다. 장면117에 함께 저장된 아크 드래곤은 실제 광산 진형471에 속하므로 포함했다. 보스와 같은 장면 묶음에 저장되었다는 사실과 등장 구간은 구별했다.

미드가르드오름은 리버스의 같은 습지 생물 설명에서 정식 한국어를 확인해 채택했다. 나머지 적 이름·일부 기술은 리메이크·리버스 대조표와 크라이시스 코어 관련 자료 검색에서 동일 대상의 정식 한국어를 확보하지 못했다. 그런 이름은 잠정으로 명시했다. 마두주는 원문 ドゥ·ジュ의 읽기를, 스왐프 슛은 スワンプ를 바로잡은 잠정안이다. 시저 스파크는 현행 명명의 연속성을 지키며 표기를 다듬었고 동일 기술 공식명 확인을 남겼다.

かみつき는 내부 ID274·440·441에 흩어져 있지만 물기라는 같은 동작으로 연결했다. 변신은 이름이 저장된 내부 행위로 확인했을 뿐 실제 기술 표시창에 반드시 뜬다고 단정하지 않는다. 이번 진형에 속한 AI에서 추출되는 별도 일본어 대사 메시지는 없었다. 없는 전투 대사를 만들어 넣지 않았다. 다른 적의 火炎放射·鉄球나 일반 문장의 変身이 검색된 경우는 어휘 참고와 동일 기술의 공식 번역 증거를 구별했다. ベータ가 エレベーター 안에 들어가는 문자열 검색 결과도 기술 베타의 근거에서 제외했다.

## 출처와 위치

원본 조우표·월드 호출은 work/marsh-mine-encounters.json, 원문·현행 바이트·전체 디스크 변형은 work/marsh-mine-battle/scene-lines.jsonl과 summary.json에 있다. WORLD/WM0.EV의0x5454, WM0.TXZ의0x55de를 비롯한23개 스크립트가 진형469를 넘긴다. 아래 진형 열은 해당 이름·기술을 쓰는 실제 선택 진형만 적었다. 데이터 해석은 원본 읽기 전용이며 게임 실행은 하지 않았다. PS1 월드 스크립트 구조를 읽을 때는 [Christian Bauer의 ff7tools 원본](https://github.com/cebix/ff7tools/blob/master/ff7/world.py)을 참고했다. 이 소스가 명명하지 않은0x317의 의미는 사용자의 실제 스크립트와 장면 구성에 근거한 전투 호출 해석임을 구별한다.

현행의 깨진 글리프 표시는 해독된 한국어 뜻으로 취급하지 않는다. 아래 표는 번역할 원작 문자열을 기준으로 하며, 기술명의 실제 표시 유무·창 폭·전투 연출 검수는 후속 확인 대상이다.

| 장면 · 종류/슬롯 · 내부 ID | 사용 진형 | 일본어 | 현재 한글 | 번역안 | 판단 근거·확인 |
|---|---|---|---|---|---|
"""
lines=[];seen=set();stats=Counter();manifest=[];variants=[]
key=lambda r:tuple(r[k] for k in ('scene','kind','slot','actor','script'))
others={key(r):r for r in rows if 2 in r['discs']}
for r in rows:
 if 1 not in r['discs']:continue
 k=key(r);assert k not in seen;seen.add(k)
 jp=r['japanese'];ko,note=proposals[jp]
 assert re.findall(r'\{[^{}]*\}|[0-9]+|[!?、,。.…]',jp)==re.findall(r'\{[^{}]*\}|[0-9]+|[!?、,。.…]',ko),(jp,ko)
 assert set(r['formations'])<=set([469,*range(471,480)])
 other=others[k];assert other['japanese_hex']==r['japanese_hex']
 if other['patched_hex']!=r['patched_hex'] or other['korean']!=r['korean']:variants.append({'key':k,'disc1':r['korean'],'disc2_3':other['korean'],'disc1_hex':r['patched_hex'],'disc2_3_hex':other['patched_hex']})
 loc=f"{r['scene']} · {r['kind']}/{r['slot']} · {r['entity_id']}"
 code=lambda s:chr(96)+s+chr(96)
 lines.append('| '+' | '.join([loc,','.join(map(str,r['formations'])),code(jp),code(r['korean']),code(ko),note])+' |')
 stats[r['kind']]+=1;stats['keep' if ko==r['korean'] else 'edit']+=1
 manifest.append({**r,'text':ko,'rationale':note})
assert len(lines)==27 and stats['enemy']==8 and stats['ability']==19,stats
assert len(proposals)==len({r['japanese'] for r in manifest})==16
footer=f"\n\n## 확인 결과\n\n새 전투 검토27행: 적 이름8행, 기술명19행. 현행 유지{stats['keep']}행, 수정 제안{stats['edit']}행이며, 누적 전투 검토는441행이다. 원문이 같은 이름은 같은 번역안을 사용하고 원래 숫자2와 제어·문장부호를 대조했다. 선택한27행의 원문·현행 문자열과 바이트는 디스크2·3에서도 일치했다. 판본 대조 결과는 별도 JSON에 보관했다. 필드 초안3,547행(고유3,536ID·26.96%), 튜토리얼39개 명령, 월드62개와는 별개다.\n\n화염방사·베타 등 전투 기술과 향후 적의 기술 마테리아 메뉴가 같은 어휘를 쓰는지 후속 대조한다. 광산 앞뒤의 평원·초코보 포획 조우 전체와 나머지 월드 지역의 일반 조우는 이번10개 진형에 포함되지 않으며 추후 검토 범위다. ROM 빌드·패치 수정·게임 실행은 하지 않았다.\n"
(w/'events-batch-40-battle.md').write_text(intro+'\n'.join(lines)+footer,encoding='utf-8')
(w/'marsh-mine-battle-proposals.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(w/'marsh-mine-battle-current-disc-variants.json').write_text(json.dumps(variants,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('BATTLE',len(lines),dict(stats),'current variants',len(variants))
