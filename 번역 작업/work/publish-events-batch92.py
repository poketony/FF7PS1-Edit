from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-92-proposals.json').read_text('utf-8'));held=json.loads((w/'events-batch-92-held.json').read_text('utf-8'));c=json.loads((w/'events-batch-92-checks.json').read_text('utf-8'))
a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'))
assert len(rows)==61 and c['stats']=={'edit':49,'keep':12}and c['official_raw_rows_read']==169 and c['unmapped_current_direct_glyphs']==0
assert a['translated_unique_ids']==6162 and len(p['outputs'])==91 and all(not r['apply']for r in rows)
previous=json.loads((w/'gondola-Gongaga-original-context-92.json').read_text('utf-8'));previous={r['string_id']:r for r in previous}
called=json.loads((w/'gondola-Gongaga-called-context-92.json').read_text('utf-8'));assert len(called)==13
for r in called:
 assert r['original_references'] and r['japanese']==previous[r['string_id']]['japanese']and r['japanese_hex']==previous[r['string_id']]['japanese_hex']
intro='''# 곤돌라의 네 갈래 대화 번역 검토 · 92

BWHLIN의67슬롯을 일본어·현재 한글과 함께 모두 읽고 직접 참조61개를 검토했다. 수정49개·유지12개이며, 지도명1개와 같은 ID의 반복 호출도 구별한다. 원본 일본어·바이트·참조·현재 한글·이벤트는 세 디스크가 모두 같다. 미참조10·11·12·17·58·66은 보류한다. 직접 ASK나 획득 문구는 없다. 최종61개도 원문과 함께 다시 읽었고 모든 제안은 `apply: false`다.

이 문서는 티파·에어리스·바레트·유피와 클라우드의 네 데이트 갈래를 다룬다. 다른 동료의 신규 대화를 현대판에서 가져오지 않는다. 공통 풍경 반응과 뒤의 개인 대화, 실제 호출 순서를 함께 읽었다. 원본 배우·진입점·스크립트·세 장의 해시는 `gondola-interior-original-flow-92.json`, 독해 범위와 순서는 `gondola-reading-evidence-92.json`에 있다.

## 눈앞에 있는 사람을 만나고 싶다는 말

에어리스는 처음에는 닮아서 신경이 쓰였다고 말하고, 다른 사람인데도 걸음걸이와 손동작이 닮았다며 자신이 그 사람을 겹쳐 보고 있었다고 한다. 그 뒤의 하지만 아냐·이제는 아냐는 단순한 외모 비교가 아니라 앞서 자기 시선을 다시 고치는 말로 읽었다. 이미 아는 누군가의 그림자에서 눈앞의 클라우드를 분리해 만나려는 마음이 찾고 있음과 만나고 싶음으로 이어진다는 해석이다. 이것을 클라우드가 다른 사람의 복제라는 확정 설명으로 바꾸지 않는다.

원작32는 찾고 있어,34는 만나고 싶어, 클라우드의35는 난 여기 있어다. 물리적으로 여기 있다는 답과 에어리스의 바람 사이에 어긋남이 남는다.36의 괄호 속에는 응응·알고 있어·그래도가 실제로 있고,37에서 만나고 싶다는 말이 다시 나온다. 번역자가 클라우드에게 속뜻을 전부 이해한 답변을 주거나 에어리스에게 설명을 마저 하게 하지 않았다. 원문에 없는 진짜를 실제 대사에 덧붙이지도 않았다.34와37은 같은 널 만나고 싶어로 맞추고 중간 말줄임표의 위치만 원작대로 다르게 남겼다. 만나고파라는 별도 문체로 반복을 흐리지 않았다.

彼의 맥락은 곤가가의 원작27~39도 읽어 확인했다. 에어리스는 잭스를 처음 좋아한 사람이라고 부르고, 자신이 이야기하는 상태는 행방불명과 연락이 끊긴 데 대한 걱정이다. 이것을 죽음을 확정해 말하는 대사로 바꾸지 않는다. GON_I의 같은 저장 문구를 먼저 읽었으나 그 맵에는 직접 참조가 없었으므로, 실제 참조가 있는 GONGAGA/27~39의 원문·바이트와도 대조했다. 관련 맥락을 읽은 것이며 그 지도들의 현재 한글 검토·번역을 완료한 것으로 새 커버리지를 세지 않았다.

공식 리버스 소개도 잭스를 에어리스의 첫사랑으로 명시한다. 이 관계를 뒷받침하는 현대 자료이며 잭스의 현대판 운명을 원작 대사에 넣는 근거는 아니다. [스퀘어 에닉스 리버스 잭스 소개](https://www.jp.square-enix.com/ffvii_rebirth/character/zack.html) 크라이시스 코어 리유니온의 공식 소개는 교회에서 꽃을 돌보던 에어리스와 잭스의 만남을 설명한다. [크라이시스 코어 리유니온 에어리스 소개](https://www.jp.square-enix.com/ccffvii_reunion/character/aerith.html)

## 공식 대사를 피하지 않되 실제 차이는 남김

현대 Rebirth C3230_MAIN_3300~4100의 지정 원시169행을 모두 읽었다. `gondola-interior-official-references-92.json`에 판본·행 ID·일본어·한국어·화자를 보관했다. 직접 연결한18개 위치는 `gondola-direct-comparison-92.json`과 각 제안의 `official_reference_rows`에서 대조할 수 있다. 공백과 문장부호를 정규화한 검색 후보 하나를 일치 근거로 삼지 않았다.

| 원작 ID | 리버스의 실제 행 | 원문 차이와 한국어 판단 |
|---|---|---|
| 25 처음의 닮음 | `$C3230_MAIN_3300_1100_00_art` | 실제 말은 같고 앞 말줄임표·줄·공백이 다름. 처음에는 너무 닮아서 신경이 쓰였어를 원작3줄에 배치하고 앞 말줄임표 보존. |
| 26 다른 사람인데 닮음 | `3300_1200_00_art` | 全然 대 ぜんぜん은 실제 표기 차이. 완전히 다른 사람인데 꼭 닮았거든을 사용하고 원작 쉼표 보존. |
| 27 동작·28 겹쳐 본 사람 | `3300_1210_00_art`, `1300_00_art` | 쉼표·말줄임표·공백과 中 대 なか의 차이를 기록. 공식 걸음걸이·손동작·네 안에서 그 사람을 보고 있었어를 원작 부호와 함께 적용. |
| 29·30 자기 시선의 변화 | `3300_1400_00_art`, `1410_00_art` | 같은 말에 부호·공백 차이. 하지만 아냐·이제는 아냐를 연결하고 원작의 쉼표·말줄임표를 보존. 아냐의 반복도 의도적 연결. |
| 32 찾고 있음 | `3300_1600_00_art` | 원작은 わたし、あなたをさがしてる, 현대는 あなたを 探しているの. 원작의 나·쉼표와 축약된 말투를 남기며 공식 널 찾고 있어 연결. |
| 34·37 만남의 바람 | `3300_1500_00_art` | 원작34와 현대는 표시용 공백 차이,37은 중간 말줄임표가 다름. 두 원작 모두 널 만나고 싶어로 연결하고 원래 말줄임표만 구별. |
| 35 여기에 있음 | `3300_1700_00_cld` | 실제 말이 같고 표시 공백 차이. 난 여기 있어 사용. |
| 36 괄호 속 대꾸 | `3300_1800_00_art` | 현대 うんでもね……와 달리 원작은 うんうん·わかってる·괄호가 있음. 응응, 알고 있어…… 그래도로 원작의 실제 말을 보존. |
| 60·64·65 유피의 말장난 | `3800_3400_00_yfi`, `3500_00_yfi`, `3700_00_yfi`, `3800_3800_00_cld` | 분위기인가 싶어서·뭐라고 말 좀 해·뭐라고의 공식 연결을 참고. 원작의 문장 형태·늘임·긴 침묵은 따로 유지. |

원작은 찾음→만나고 싶음 순서지만 현대3300/1500·1600은 만나고 싶음→찾음 순서다. 원작의 순서를 현대에 맞춰 바꾸지 않았다. 현대에는 티파에게 잭스 얘기를 들었느냐는 대화와 관련 회상이 뒤따르지만 원작에는 없다. 그 이름과5년 전 설명도 추가하지 않았다. 널·난·아냐는 이 실제 공식 문구를 검토해 쓴 표현이며 화면 폭을 맞추려고 임의로 조사를 잘라 만든 표현이 아니다.

## 티파가 고르는 말과 말하지 못한 내용

티파는 먼저 말해 버릴까 망설이고, 에어리스라면 똑 부러지게 말할 것이라고 떠올린다. 소꿉친구라는 관계와 타이밍의 어려움을 말하다 결국 나 말이야…… 뒤를 끝내지 못한다. 여기서 말하려는 내용을 번역자가 대신 완성하지 않았다. 연애 감정을 읽게 하는 데이트의 맥락은 있지만, 원문이 하지 않은 완전한 고백이나 고향의 기억에 대한 설명을 집어넣지는 않는다. 현대의 더 직접적인 대화·접촉을 원작의 침묵에 덮지 않았다.

幼なじみ는 공식 소꿉친구를 쓴다. 이 말만으로 둘이 어릴 때 늘 함께 놀았다는 추억을 추가하지 않는다. 앞서 읽은 원작의 회상에서는 티파가 함께 놀던 기억이 없다고 돌아보는 대목도 있어 관계의 명칭과 기억의 구체적인 모습은 구별해야 한다.18과19의 같은 むずかしい는 어렵다라는 핵심을 유지하되 어렵네·어렵거든으로 종결을 나눴다. 타이밍이 어렵다는 일본어는 한국어의 타이밍을 잡다로 연결했고 말야도 말이야로 펴 썼다.

timer/1의 실제 순서는21→18→19→20→21→22→23이다. 이름을 부르는21이 두 번 나오는 것과 두 줄의 긴 침묵을 보존한다. 대사 ID 순서만 보고 나 말이야 다음에 소꿉친구 얘기가 나온다고 재배열하지 않았다. 시간·영상과 연결된 원본 명령은 그대로 두며 정확한 표시 타이밍은 사용자 검수다.

## 바레트에게 보여 주고 싶은 사람

바레트는 클라우드와 불꽃놀이를 보는 어색함을 묻고, 그러면 둘 중 한 명을 불렀으면 됐잖아 하고 퉁명스럽게 말한다. 클라우드가 같은 말을 받아 둘 중 한 명?이라 되묻자 티파·에어리스를 지목한다. 현재의 다른 애·다른 애?에서 빠진 두 대상과 부름의 연결을 복원했다. 유피를 떠올리는44는 원본0x0BFB의 `membq05`로 갈리므로 언제나 발화한다고 단정하지 않는다.

마린을 떠올리며 허락 안 한다고 과장하는 아버지의 농담은 내 보물이라는 진심으로 이어진다. 이후 조용히 이름을 부르고 이 불꽃놀이를 보여 주고 싶었다고 한다. 見せたかった는 현재형의 바람으로 바꾸지 않았고,55에서 현재 빠져 있던 花火도 복원했다. 아쉬움이 짜증으로 바뀌어 시끄럽다·시끄러워〜〜〜!!로 터지는 흐름을 살렸다. 원작의 부성을 현대의 미나와의 첫 데이트 회상이나 연애 조언으로 바꾸지 않는다.

같은 인물 안에서 투박한 농담·딸에 대한 애정·그리움·화가 바뀐다. 전부 동일한 거친 구호로 만들거나 처음부터 감상적인 독백으로 평준화하지 않았다. 47의 마린을?과53의 왜 너 같은 놈이랑……도 원작처럼 동사를 끝내지 않는다.48의 두 강한 거절과55·56의 시끄럽다 반복은 원문이 의도한 고조라 유지한다.

## 유피의 당황과 클라우드의 한마디

유피는 그런 분위기인가 싶어 그랬다고 얼버무린다. 클라우드가 계속 침묵하자 부끄러워하며 뭐라고 말 좀 해 달라고 한다. 클라우드는 마지막에 요구 속의 낱말만 그대로 말한다. 현대에도 같은 ナントカ가 실제로 있고 공식 한국어도 뭐라고다. 다른 농담으로 교체하거나 물음표를 붙여 못 알아들었다는 반문으로 만들지 않았다. 현재의 같은 말장난은 유지하면서 이어지는 요구도 같은 뭐라고로 연결했다.

59는 다섯 MES가 쓰는 하나의 침묵이다. 서로 다른 대사로 새로 쓰지 않았고, 현대의 유피 첫사랑·수행 이야기를 원작의 짧은 해명에 덧붙이지 않았다. 현대에만 있는 레드의 미래 지식과 캐트시·시드·빈센트의 동승 반응도 PS1의 새 발화로 추가하지 않는다.

## 보류와 표시 확인

직접 참조가 없는10의 공백,11의 디버그 수치,12의 대기 문구,17의 클라우드 반응,58의 유피 말머리,66의 X/Y 좌표는 적용 보류다. 같은 반응이 다른 지도나 현대판에 있다는 사실만으로 이번 원작에 새로 활성화하지 않는다. 원래 영어 X·Y와 NUM·공백도 보류 원문에 그대로 남겼다.0의 지도명은 반대로 실제 MPNaM 참조가 있어 관람차 내부를 복원하되 현재 화면의 지도명 표시는 별도 확인 사항으로 둔다.

원래 이름 삽입·괄호·줄·선행/후행 공백·말줄임표·물결표·느낌표·물음표를 대조했다. 실제 원문 부호를 유지하면서 한국어 어순에 맞게 쉼표를 배치했다. 공식 표현이 길어지는 경우 단어를 바꾸지 않고 경계 추정15곳을 표시했다.26은 약212px, 현행201px 창으로 추정돼 사용자에게 별도 고지했다. 이 외에도 창 안쪽 여백에 걸릴 가능성이 있으며 실제 글리프 인코딩·개명 조사·화면·영상·표시 시간 검수 완료를 뜻하지 않는다. 폭 때문에 축약하거나 줄바꿈을 바꾼 대안은 확정하지 않았다. 원본·파이프라인·패치를 수정하지 않았고 ROM 빌드·게임 실행은 하지 않았다.
'''
(w/'events-batch-92-intro.md').write_text(intro,encoding='utf-8')
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip(),'','## 곤돌라 내부 · BWHLIN.DAT','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 if r['status']!='draft':ck+=' · '+code(r['status'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 직접 참조가 없는 보류','','| 위치 | 일본어 | 현재 한글 | 판단 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
text='\n'.join(body)+'\n';name='92-곤돌라의-네-갈래-대화.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'events-batch-92-review.md').write_text(text,encoding='utf-8')
a.update(translated_unique_ids=6223,percent=round(6223/13118*100,2),published_field_row_counter=6234,per_output_display_row_sum=6239);a['per_output'][name]=61;a['legacy_row_counter_note']='출력별 표시행 합계6239. 기존 누적6234는35번에서08번 재수록5행을 제외하며 고유ID6223과 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'BWHLIN67원문/current전문독해·직접61(49수정12유지)보류10/11/12/17/58/66. JPhexrefs현재events3같음·ASK획득0. 공식169원시행전문/18직접대응: Aeris처음너무닮아신경/중vsなか・全然vsぜんぜん원문차이기록공식어휘·나널찾고있어원주어/원작찾음→만남순서·널만나고싶어두번동일/진짜추가없음·난여기있어/괄호알고있어보존. Tifa미완고백내용확정안함/어렵다연결·Barretどっちか두명질문정렬/마린과거소망/불꽃복원/현대미나회상차이·Yuffieナントカ공식뭐라고말장난연결. Gongaga76loc11JP+공통15–39/실제GONGAGA27–39원문참조확인커버리지0·공식CC/리버스profile인용·폭15(26 212/201고지). 필드6223=47.44%전투598튜토360획득198.'})
p['gondola_interior_preparation_92'].update(full_source_current_read=True,translation_published=True,new_coverage=61)
p['gondola_interior_review_92']={'batch':92,'read_slots':67,'direct_reviewed':61,'held_ids':c['held_ids'],'stats':c['stats'],'all61_final_reread':True,'source_JP_hex_refs_current_event_all3':'same','official_raw_rows_read':169,'direct_comparison_positions':18,'Aeris_search_meet_original_order_and_repetition_preserved':True,'Aeris_original_I_knowing_parenthesis_and_no_added_real_word':True,'Tifa_unspoken_content_not_completed':True,'Tifa_actual_timer_order':[21,18,19,20,21,22,23],'Barret_either_two_echo_restored':True,'Barret_past_wish_and_fireworks_restored':True,'original_Marlene_vs_modern_Myrna_distinguished':True,'Yuffie_official_NANTOKA_wordplay':'뭐라고','Gongaga_actual_context_ids_read':list(range(27,40)),'later_context_coverage_added':0,'width_flags':15,'official_phrase26_width_notice_sent':True,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
p['next']='골드 소서의 남은 게임장과 제트 시설을 원작·현재 한글로 읽고 각 시설의 실제 선택지·보상·반복 안내를 검토한다. 이후 곤가가부터 남은 주요 여정과 후기 선택 분기·전투·내장 설명을 계속한다.'
p['next_evidence']='92번곤돌라61저장완료·필드6223=47.44%. 다음 GAMES_1(55슬롯52직접)/GAMES_2(47/43)/JET(38/34)/JETIN1(28/25): 기존 색인상168슬롯154직접, 아직새3디스크추출및전문독해전. 최신원문/current를새이름으로추출해확인. Gold의누락시설이더있는지색인으로재확인하고Gongaga공통저장표vs실제참조도분리해이후여정진행. 전체과제미완·목표active유지.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-92-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6223,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'BATTLE598_TUTORIAL360_ACQUISITION198')
