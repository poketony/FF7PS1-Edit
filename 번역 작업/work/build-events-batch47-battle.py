from pathlib import Path
from collections import Counter
import json,re
from hashlib import sha256
w=Path('work')
rows=[json.loads(line) for line in (w/'lower-junon-battle'/'scene-lines.jsonl').read_text(encoding='utf-8').splitlines()]
proposals={
'ボトムスウェル':('보텀 스웰','리버스 한국어판 게임 HUD를 공개 플레이 영상0:30에서 직접 확인. 업로더 제목만으로 판정하지 않음. 현행 바텀스월에서 공식 게임 표기로.'),
'水球':('워터 볼','같은 해안 보스전의 구속용 구체. 리버스 한국어판 게임의 공격 대상 선택창1:01에서 워터 볼을 직접 확인. 물방울보다 같은 오브젝트의 정식 명칭을 우선.'),
'体当たり':('몸통 박치기','기존07·08·11·16 등과 동일하게. Remake Resident/$bt_SampleH0512OPT_Bodyblow01_Normal·Mutant는 다른 적의 기술이며 같은 동작 어휘의 공식 표기를 참고.'),
'テイルアタック':('테일 어택','16번 초안의 같은 내부 ID322·같은 일본어와 표기 연결. 현행 유지. 같은 보텀 스웰 기술의 별도 공식 한국어 전체 명칭은 미확인.'),
'怒り爆発':('분노 폭발','분노가 터지는 원작 동작명.3개 내부 ID의 같은 일본어는 같은 한국어로. 화면 기술명인지 내부 상태 처리인지 확인이 필요.'),
'ムーンストライク':('문 스트라이크','원작 가타카나 기술명의 현행 음역 유지. 같은 기술의 관련작 정식 한국어는 미확인. 다른 달·별 기술 이름을 근거 없이 가져오지 않음.'),
'水攻め':('수공','물을 이용한 공격을 뜻하는 원작 명칭. 같은3개 내부 ID에 동일하게 적용. 수구라는 적 이름과 다른 문구이므로 전부 워터 볼로 바꾸지 않음. 실제 표시명·동작 범위는 확인 필요.'),
'ビッグウェーブ':('빅 웨이브','원작 가타카나의 큰 파도 기술명. 현행 유지. 같은 보스의 후대 기술이라는 이유만으로 다른 일본어 기술명으로 바꾸지 않음.'),
'怒りちんか':('분노 가라앉히기','ちんか를 분노가 가라앉는 뜻으로 읽은 원작 동작명 후보. 분노 폭발과 대비. 실제 플레이어에게 표시되는지 미확인이므로 상태 전환 의미를 임의의 특수 효과로 확정하지 않음.'),
'消える':('사라지기','16·20·24번 등에서 같은 일본어와 내부 ID334를 사라지기로 검토했다. 여기서도 같은 이름을 쓰되 원작 저장 이름과 실제 표시 여부를 구별.'),
'現れる':('나타나기','같은 내부 ID335·같은 일본어의 기존 나타나기를 재사용. 사라지기와 문형을 맞춤. 실제 기술 표시 여부는 미확인.'),
}
intro="""# 주논 해안 보스 전투 이름과 기술

대상은 원작 진형480·장면120의 적 이름2행과 기술명14행, 총16행이다. UJUNON2.DAT 원작 스크립트0x05bd의 바이트70 00 E0 01을 세 디스크에서 직접 읽었다. 디스어셈블러 표기는 batle이며 진형 값0x01E0는480이다. 활성 조우표도 아래쪽8개 맵에서 세 디스크 모두 조사했고 활성 일반 조우는 없었다. 이름을 보고 보스 장면을 고른 것이 아니라 실제 호출 진형으로 범위를 정했다.

원본 SCENE.BIN 전체는 세 디스크가 동일하며 현재 한글 파일 전체는D1과D2/3이 다르다. 선택한16행은 원문·현행 문자열·바이트를 각각 대조해 모두 일치함을 확인했다. 표의 현재 한글은D1 대표값이다. 현행의 깨진 문자열은 한국어 뜻으로 추측하지 않고 원작 기술명에서 읽었다. 이번 선택에서 별도 AI 메시지는 추출되지 않았다.

## 같은 보스의 정식 한국어 이름

로컬 Remake·Rebirth CSV에는 ボトムスウェル와水球 이름 행이 없었다. 공식 출처와 일반 검색을 더 했지만 텍스트 검색만으로 정식 한국어를 확인하지 못했다. 이후 공개 플레이 영상의 정식 한국어판 게임 화면을 직접 보았다.0:30의 보스 체력 표시와1:01의 공격 대상 선택창에 보텀 스웰,1:01의 같은 선택창에 워터 볼이 나타난다. 공략 작성자의 제목이나 설명 자막이 아니라 게임 UI의 글자를 근거로 삼았다. [리버스 한국어판 보스 HUD·대상 선택창, 공개 영상0:30–1:01](https://www.youtube.com/watch?v=JecUQp0L9Ok&t=30s).

원작의 水球도 해안 보스와 같은 진형에 저장된 구속용 구체이므로 같은 대상의 정식 명칭을 우선해 워터 볼로 제안한다. 리버스의 개별 기술 문장·행동 수치까지 같다고 판정한 것은 아니다. 영상의 세부 패치 번호는 확인하지 못했다. 화면에서 확인한 이름과 동일 일본어 문구의 공식 대조표 행 ID는 구별해 기록했다.

## 동작 이름과 표시 여부

体当たり의 두 ID는 앞선 몸통 박치기로 통일했다. テイルアタック·消える·現れる도 이미 검토한 같은 내부 ID·같은 일본어의 표기를 연결했다. 공식판의 다른 적이 쓰는 몸통 박치기는 일반 동작 명칭의 표기 참고이며, 보텀 스웰의 같은 기술을 직접 대조한 행이라고 주장하지 않는다.

怒り爆発3개·水攻め3개처럼 같은 문구가 내부 ID별로 갈라진 경우 같은 번역안을 적용했다. 水攻め는 원작에서 水球라는 적 이름과 다르므로 모든 물 관련 문구를 워터 볼로 바꾸지 않는다. 怒りちんか는 분노 가라앉히기 후보로 두며, 이 이름만으로 구체적인 버프 해제 효과나 화면 메시지를 단정하지 않는다. 消える·現れる도 저장된 내부 명칭과 실제 표시 여부는 구별한다.

ムーンストライク·ビッグウェーブ는 원작의 현행 음역이 자연스러워 유지했다. 같은 보스의 후대 기술이라도 실제 일본어가 다른 기술 이름을 원작에 가져오지 않았다. 이러한 기술의 동일 대상 정식 한국어와 일부 내부 동작의 표시 여부는 추가 확인 항목이다.

## 원문 위치

원본 호출·활성 조우표는 work/lower-junon-encounters.json, 장면 원문·현재 한글과 바이트는 work/lower-junon-battle/scene-lines.jsonl 및summary.json에 있다. 원문 영어·숫자·제어·문장부호를 보존한다. 이번 행에는 별도 줄·페이지·색 제어가 없다. 표의 진형 열은 실제 선택한 진형480만 나타낸다.

| 장면 · 종류/슬롯 · 내부 ID | 사용 진형 | 일본어 | 현재 한글 | 번역안 | 판단 근거·확인 |
|---|---|---|---|---|---|
"""
key=lambda r:tuple(r[k] for k in ('scene','kind','slot','actor','script'))
other={key(r):r for r in rows if 2 in r['discs']}
lines=[];manifest=[];stats=Counter();variants=[];seen=set()
for r in rows:
    if 1 not in r['discs']:continue
    k=key(r);assert k not in seen;seen.add(k)
    q=other[k];assert r['japanese_hex']==q['japanese_hex'];assert r['japanese']==q['japanese']
    if r['patched_hex']!=q['patched_hex'] or r['korean']!=q['korean']:variants.append({'key':k,'disc1':r,'disc2_3':q})
    jp=r['japanese'];ko,note=proposals[jp]
    assert set(r['formations'])=={480}
    assert re.findall(r'\{[^{}]*\}|[0-9]+|[!?、,。.…]',jp)==re.findall(r'\{[^{}]*\}|[0-9]+|[!?、,。.…]',ko)
    loc=f"{r['scene']} · {r['kind']}/{r['slot']} · {r['entity_id']}"
    code=lambda t:chr(96)+t+chr(96)
    lines.append('| '+' | '.join([loc,'480',code(jp),code(r['korean']),code(ko),note])+' |')
    manifest.append({**r,'text':ko,'rationale':note});stats[r['kind']]+=1;stats['keep' if ko==r['korean'] else 'edit']+=1
assert len(manifest)==16 and stats['enemy']==2 and stats['ability']==14
assert len(proposals)==len({r['japanese'] for r in manifest})==11
assert not variants,variants
for jp in ['体当たり','怒り爆発','水攻め']:
    assert len({r['text'] for r in manifest if r['japanese']==jp})==1
footer=f"""

## 확인 결과와 남은 작업

전투16행: 적 이름2행·기술명14행. 현행 유지{stats['keep']}행·수정 제안{stats['edit']}행이며 누적 전투 검토는457행이다. 선택한16행의 원문·현재 문자열과 바이트는 세 디스크에서 일치했다. 필드 고유4,046ID/13,118ID·30.84%, 누적 검토 필드4,057행·튜토리얼39개 명령·월드62개 항목은 변동 없다.

보텀 스웰·워터 볼은 리버스 한국어판 게임 화면에서 직접 이름을 확인했다. 같은 문구의 여러 내부 ID를 통일했고, 단순 이름 저장과 실제 표시·기술 사용은 구별했다. 일부 기술의 관련작 정식 이름·표시 여부·창 폭은 후속 확인이다. 주논 바깥 평원·숲의 일반 조우는 이번8맵의 활성 조우표에 들어 있지 않아 별도 범위로 남는다. 원본·파이프라인·패치는 수정하지 않았고 ROM 빌드·게임 실행도 하지 않았다.
"""
result=intro+'\n'.join(lines)+footer
(w/'events-batch-47-battle.md').write_text(result,encoding='utf-8')
(w/'lower-junon-battle-proposals.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(w/'lower-junon-battle-current-disc-variants.json').write_text(json.dumps(variants,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
verification={'count':16,'stats':dict(stats),'formations':[480],'scene':120,'same_selected_source_and_current_across_discs':True,'same_wording_ids':['301/425体当たり','463/464/465怒り爆発','466/467/468水攻め'],'video_game_ui_evidence':{'url':'https://www.youtube.com/watch?v=JecUQp0L9Ok','game':'FFVII Rebirth Korean','observed_00_30':'보스 HUD 보텀 스웰','observed_01_01':'공격 대상 선택창 보텀 스웰 / 워터 볼','method':'CUA browser screenshot directly read;notuploadertextonly','patch_number':'unconfirmed'},'sha256':sha256(result.encode()).hexdigest(),'no_rom_build_or_game_run':True}
(w/'events-batch-47-battle-checks.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('BATTLE16',dict(stats),'SELECTED_CURRENT_VARIANTS',len(variants),'SHA256',verification['sha256'])
