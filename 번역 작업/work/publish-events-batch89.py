from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-89-proposals.json').read_text('utf-8'));c=json.loads((w/'events-batch-89-checks.json').read_text('utf-8'));held=json.loads((w/'events-batch-89-held.json').read_text('utf-8'))
assert len(rows)==91 and c['stats']=={'keep':20,'edit':71,'ask':2}and c['official_raw_rows_read']==114
intro='''# 호텔의 밤과 네 사람의 초대 번역 검토 · 89

GHOTIN_2의24슬롯과GHOTIN_4의68슬롯, 총92슬롯의 일본어·현재 한글을 모두 읽었다. 직접 참조91개를 검토해71개 수정·20개 유지했고, ASK2곳과 엘릭서 획득1개를 포함한다. 미참조 GHOTIN_4/58의 임시 파티 목록은 원문·현재를 기록하고 보류한다. 대상 원문·바이트·참조·현재 한글·원본 이벤트는 세 디스크가 모두 같다. 최종91개도 원문과 다시 읽었고 모든 제안은 `apply: false`다.

## 같은 호텔에서 일어나는 서로 다른 방문

이 두 지도에는 후기 재방문의 모임, 데이트 초대, 키스톤 사건 뒤 신전행이 함께 저장돼 있다. 코렐 프리즌을 탈출한 다음 밤에 모두 연속해서 일어난다는 뜻은 아니다. GHOTIN_4의 모임 뒤 0x06B9는 진행값0x024D를 설정하고, GHOTIN_2는 이 상태에서 초대 분기를 연출한 뒤0x0250으로 넘어간다. GHOTIN_4의 다음 방문 도입은0x0259를 따로 검사하며, 앞서87번에서 읽은 CHORACE2의 키스톤 사건 뒤 설정값과 연결된다. 따라서 /53 이후 캐트시의 친근한 재촉과 바레트의 초조함을 배신 폭로 전 모임에 섞지 않았다.

원본 이벤트·배우·진입점·분기·스크립트는 `hotel-night-original-flow-89.json`, 주요 호출 근거는 `hotel-night-branch-evidence-89.json`에 있다. 파티 편성과 여러 수치의 비교에 따라 초대 상대가 달라지는 것까지 확인했으며, 모든 외부 진입 경로·동률 처리·실제 화면의 검수를 끝냈다는 뜻은 아니다.

## 정보를 정리해도 남아 있는 모름

클라우드는 세피로스가 약속의 땅으로 향할 것이라고 추측한다. 마황이 넘치는 풍요로운 땅이라는 설명은 신라의 생각이라고 명확히 구별한다. 이를 원작 세계관의 객관적 정의로 옮기지 않았다. 에어리스는 고대종이라 해도 처음부터 위치를 아는 것이 아니라 찾고, 여행하고, 느끼는 것이라고 설명하고, 자신도 알 수 있겠느냐는 질문에 아마라고 답한다. 현재 어렴풋이는 일부를 이미 기억한다는 뜻으로 읽혀 아마, 그럴걸로 고쳤다.

회사에 필요한 자원의 위치와 살아가며 알아보게 되는 장소 사이의 차이가 이 대사 배열에 드러난다고 읽었다. 이는 이번 원문에 근거한 독해다. 약속의 땅을 단 하나의 물리적 지점이나 사후세계라는 해설로 대사 안에서 미리 확정하지 않았다. 이어지는 흑 마테리아·검은 망토에 대한 설명도 일행의 현재 가설이다. 캐트시의 찾고 있다는 전언은 현재 한글의 찾았었다고에서 진행 중인 추적으로 바로잡았다.

에어리스는 세피로스와 검은 망토의 관계를 잘 모른다고 하면서 세피로스 본인만 쫓으면 되지 않겠느냐고 제안한다. 후반의 실험 진상을 이미 완성한 전문가로 바꾸지 않았다. 이어 말하려다가 멈추는 /33과 아무것도 아니라고 거두는 /34도 그대로 두었다. 그 침묵을 죽음의 예지나 특정 계획의 고백으로 채우지 않는다.

## 레드의 번호와 티파의 불안

레드는 호조가 숫자를 새겼다는 사실을 말하고 자신도 이상해질까 걱정한다. 13번이라는 표식을 단순한 숫자13에서 복원했다. 다른 문신은 전사의 액막이라는 구별도 보존했다. 티파가 최소한13명을 떠올리는 것은 그 자리의 추론이지 같은 실험체가 최소13명이라는 확정 자료가 아니다. 레드가 스스로 두려워한다는 사실과 그 두려움이 현실이 될 것이라는 주장은 다르다.

원작 BUGIN2/4~5도 읽어 레드의48세가 인간의15~16세에 해당한다는 설명을 확인했다. 코스모 캐니언 뒤의 オイラ는 초기의 어른 행세와 달라 친숙하고 불안한 어린 말투로 옮겼다. 현대 공식 소개도 연구 샘플로 잡혀 있었고 레드XIII가 본명이 아닌 번호임을 설명한다. 이 소개가 검은 망토들과 동일한 증상이라는 뜻은 아니다. [스퀘어 에닉스 공식 레드XIII 소개](https://www.jp.square-enix.com/ffvii_remake/character/redxiii.html)

티파는 처음에는 지금까지 괜찮았다는 경험으로 안심시키다가 레드가 하지만을 반복하자 감정적으로 재촉한다. 그 뒤의 불안한 건 너뿐만이 아니야가 장면의 균열이다. 처음부터 냉혹한 사람으로 옮기거나 끝까지 부드러운 위로로 덮지 않았다. 弱気는 몸이 약해지는 것이 아니므로25번의 같은 핵심 어구와 약한 소리 하지 마로 연결했다. 그 장면의 ヒソヒソ와 よ!는 이번 원작에 없으므로 들여오지 않는다. ウジウジ도 여기서는 선택을 못 내리는 행동보다 걱정에 매이는 태도여서 끙끙대다로 옮겼다.

후반 원작 NIVL_E2/6·10, NIV_TI4/6, ZMIND3/4~5의 기억과 진짜 클라우드에 관한 말도 함께 읽었다. 기억이 잘못되거나 모양이 달라질 수 있다는 티파의 말은 현재의 불안을 단순한 짜증으로 평준화하지 않을 근거가 된다. 다만 /49의 감정이 정확히 한 가지 이유에서만 나왔다는 제작자 해설은 확보하지 못했으며, 그 이유를 실제 대사에 추가하지 않았다. 세피로스가 타인의 기억으로 클라우드를 만들어 냈다고 주장하는 후반 대사도 그의 주장과 작품이 확인하는 사실을 구별한다.

레드의 두 번의 でも는 하지만……·하지만, 나는……으로 이어 붙였다. 불안이 되돌아오는 의도적 반복을 동의어로 갈아치우지 않았다. 바레트의 내일이다, 내일!도 같은 이유로 남긴다. 반면 설명의 끝말을 기계적으로 같은 거야로 잇지 않고 실제 말의 흐름에 맞춰 나눴다. 어색해진 자리의 캐트시와 이미 잠든 시드의 코골이까지 있어, 장면 전체를 엄숙한 철학 토론으로 바꾸지 않았다.

## 네 초대의 거리감

티파는 할 말을 준비해 왔지만 쑥스러워하다 둘이서 몰래 놀자고 한다. 에어리스는 처음부터 데이트라 부르고 클라우드가 발끈하면 놀린다. 바레트는 산책을 제안하고 투덜거리지 말라며 데려가며, 유피는 머뭇거리며 같이 가 달라고 한 뒤 설명을 미룬다. 같은 초대라는 이유로 네 사람의 말투를 하나로 맞추지 않았다. 클라우드의 정식으로는 없다는 선택지도 현재의 말줄임표로 얼버무리지 않았다. 유피의 付き合う는 여기서 동행하다이고 클라우드가 같은 말을 받아 어디로 가느냐고 하므로 두 줄을 같이 가다로 연결한다.

리버스의 첫 방문 초대와 후기 초대를 모두 읽었다. 첫 방문 에어리스의 상태 확인 뒤 초대 `$C2620_MAIN_0200_0100_00_art`~`0800_00_art`, 티파의 산책 제안 `0300_1000_00_tif`, 유피의 동행 요청 `0400_0200_00_yfi`와 후기 C3230_MAIN_0200~0600을 구별했다. 후기에는 티켓과『LOVELESS』관람·곤돌라를 제안한다. 바레트는 `$C3230_MAIN_0500_0500_00_blt`에서 제시가 출연한 공연을 보고 싶다고 하지만 원작의 방 앞 산책 제안에는 그 내용이 없다. 원작에 새 이유를 붙이지 않았다. 현대에 있는 레드의 초대도 PS1의 네 상대 분기에 추가하지 않는다.

현대의 실제 일본어·이벤트 내용이 다르다는 근거를 보고 원작을 번역했으며, 공백과 문장부호를 지운 후보 하나만으로 다르다고 판정한 작업이 아니다. 공식 어휘와 말투는 그대로 참고했다. 이번에 읽고 보관한 공식 원시114행은 `hotel-night-official-references-89.json`에 있다. Remake 전승3행, Rebirth 지정 초대·복도·객실 장면과 전승108행, 별도 엘릭서·타이니 브롱코·코스모 캐니언 표기3행이다. 지정한 계열을 읽었으며 현대판 챕터 전체를 읽었다는 뜻은 아니다.

## 스크립트 배우와 실제 화자를 구별

GHOTIN_2/5는 earith 배우에 MES가 있고 표시 이름은 TIFA다. 실제로 tifa/4가0x08E5에서 earith/7을 호출하므로 티파가 하는 말로 맞는다. 반대로 /13은 tifa 배우에 MES가 있으나 earith/6이0x0786에서 tifa/5를 호출하며 표시도 AERITH다. /21의 YUFFIE도 yufi/5가 ballet/7을 호출한다. 배우의 이름을 화자라고 곧바로 단정해 이름 삽입을 바꾸지 않았다. 원작의 교차 호출과 표시를 모두 보존한다.

## 반복 광고·획득과 남은 확인

GHOTIN_4/67은88번 GHOTIN_1/17과 일본어·바이트·한국어가 모두 같은 제3호 광고다. 현행 두 지도의 서로 다른 공백과 NO.3를 원작 영어라고 오인하지 않았다. 『엘릭서』를 손에 넣었다!는 사용자 지정 획득 표현과 공식 물품 이름을 적용했으며 원래 겹낫표·느낌표도 복원했다. 원본0x0A74의 표시 뒤0x0A77 물품 추가 명령까지 확인했다.

이름 삽입·색상·ASK·버튼·원래 영어·줄과 페이지·원본 공백을 대조했다. 2人를 둘이서로 옮긴 수량 의미 보존1곳과, 青年 뒤 쉼표를 청년이네라는 한국어 연결을 깨지 않도록 생략한 부호 예외1곳을 기록했다. 나머지 부호의 모양과 수량을 대조했고 한국어 어순에 맞춘 쉼표 위치는 원문 위치에 억지로 붙이지 않았다. 코골이의 긴소리ー2개도 보존했다.

기본 이름 기준 창 경계 추정13곳을 남겼다. 폭 때문에 대사를 줄인 대안은 확정하지 않았다. 현재 추출의 미해석 글리프0은 제안의 실제 인코딩·개명 조사·창 표시·동작·분기 연출 검수를 통과했다는 뜻이 아니다. 원본·파이프라인·패치를 수정하지 않았고 ROM 빌드·게임 실행은 하지 않았다.
'''
assert len([r for r in json.loads((w/'hotel-night-official-references-89.json').read_text('utf-8'))if r['edition']=='Remake'])==4
intro=intro.replace('Remake 전승3행, Rebirth 지정 초대·복도·객실 장면과 전승108행, 별도 엘릭서·타이니 브롱코·코스모 캐니언 표기3행이다.','전승과 지정 초대·복도·객실 장면111행, 별도 엘릭서·타이니 브롱코·코스모 캐니언 표기3행이다.')
(w/'events-batch-89-intro.md').write_text(intro,encoding='utf-8')
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
titles={'GHOTIN_2.DAT':'객실과 네 사람의 초대','GHOTIN_4.DAT':'밤의 모임과 신전행'};body=[intro.rstrip()];prev=None
for r in rows:
 if r['field']!=prev:
  prev=r['field'];body+=['',f'## {titles[prev]} · {prev}','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 직접 참조가 없는 보류','','| 위치 | 일본어 | 현재 한글 | 판단 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
text='\n'.join(body)+'\n';name='89-호텔의-밤과-네-사람의-초대.md';dest=Path('outputs')/name;assert not dest.exists() or dest.read_text('utf-8')==text;dest.write_text(text,encoding='utf-8');(w/'events-batch-89-review.md').write_text(text,encoding='utf-8')
a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'));assert a['translated_unique_ids']==5955 and len(p['outputs'])==88
assert c['field_total_after_publish']==6046
for r in rows:assert r['apply']==False and r['text']
a.update(translated_unique_ids=6046,percent=round(6046/13118*100,2),published_field_row_counter=6057,per_output_display_row_sum=6062);a['per_output'][name]=91;a['legacy_row_counter_note']='출력별 표시행 합계6062. 기존 누적6057은35번에서08번 재수록5행을 제외하며 고유ID6046과 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'호텔객실·로비2맵92슬롯전문독해·직접91(71수정20유지)ASK2획득1·58임시목록보류1. JP/current/hex/refs/events3같음. 공식114행/후반불안기억맥락·약속땅신라가설vs세트라여정·아마/찾고있다/레드13번어린말투/티파위로→감정노출·의도반복하지만연결. 4초대별거리감/현대티켓제시이유별도·3교차배우호출로표시화자검증·原제어색수량부호대조·광고88rawKO동일·폭13. 필드6046=46.09%전투598튜토360획득198.'})
p['hotel_night_review_89']={'batch':89,'read_slots':92,'direct_reviewed':91,'held':['GHOTIN_4.DAT/58'],'stats':c['stats'],'asks':2,'acquisition':1,'source_current_JP_hex_refs_event_all3':'same','final91_reread':True,'official_raw_rows_read':114,'post_keystone_departure_vs_pre_date_gathering_distinguished':True,'actor_crosscalls_three_display_speakers_proven':True,'Red_deliberate_but_repetition_aligned':True,'poster_same_JP_hex_KO_with88':True,'punctuation_exception_one':True,'numeric_semantic_exception_one':True,'width_flags':13,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'proposed_glyph_encoding_checked':False,'no_build_or_execution':True}
retro=json.loads((w/'cetra-phrase-retrospective-89.json').read_text('utf-8-sig'))
assert retro['coverage_increase']==0 and '지고의 행복' in retro['after']
assert hashlib.sha256(Path('outputs/25-신라-빌딩-감방과-세트라-전승.md').read_bytes()).hexdigest()=='bb0cf3c64d1a92e30df19214f4a3ed92f91262fb0898e79b01c2fd9c81d56031'
p['cetra_phrase_retrospective_89']={'full_context_fork':'cetra_phrase_revisit_89','parent_reread_verified':True,'location':'BLIN67_2/224','phrase':'지고의 행복','changed_files':4,'source_current_controls_protected':True,'coverage_added':0,'evidence':'work/cetra-phrase-retrospective-89.json'}
p['acquisition_wording']+=' 89번 객실의 엘릭서 획득1개를 더해 手にいれた 계열198개. 원래 겹낫표·느낌표와 손에 넣었다! 적용.'
p['next']='골드 소서 연극의 초대 상대·선택지·성공과 실패 반응을 원작의 모든 분기에서 읽고 리버스의 LOVELESS와 실제 문구 차이를 대조한다. 이어 큰관람차와 남은 시설, 곤가가 이후 전체 여정을 계속한다.'
p['next_evidence']='89번호텔92슬롯독해·직접91저장완료·필드6046=46.09%. 다음ASTAGE_A/B83슬롯직접81/미참조2와BIGWHEEL38슬롯직접35/미참조3: 추출완료지만전문독해전. GAMES_1/2 JET/JETIN1 등나머지시설도남음. 전체후반필드·전투/nativeUI·보류검토별도.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-89-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6046,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'RETRO25_COVERAGE0')
