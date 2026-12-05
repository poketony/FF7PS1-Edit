from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-91-proposals.json').read_text('utf-8'));held=json.loads((w/'events-batch-91-held.json').read_text('utf-8'));c=json.loads((w/'events-batch-91-checks.json').read_text('utf-8'))
assert len(rows)==35 and c['stats']=={'keep':3,'edit':32,'ask':4}and c['official_raw_rows_read']==53
intro='''# 큰관람차 승강장과 돌아오는 길 번역 검토 · 91

BIGWHEEL의38슬롯을 일본어·현재 한글과 함께 모두 읽고 직접 참조35개를 검토했다. 수정32개·유지3개, ASK4곳이다. 직접 참조가 없는14·21·24는 별도로 보류하며, 특히24의 연출 메모를 새 캐릭터 대사로 넣지 않는다. 원문·바이트·참조·이벤트는 세 디스크가 같고 현재2·3번도 같다. 현재의 유일한 차이는29의1번 이봐 대2·3번 어이다. 각 디스크 현재 한글·창도 JSON에 보관했다. 모든 제안은 `apply: false`다.

이 지도는 승강장과 탑승·귀환 반응이다. 곤돌라 안의 실제 대화는 별도 BWHLIN에 있다. 그 지도는 이번에 세 디스크에서 새로67슬롯·직접 참조61개를 추출했으나 아직 전문을 읽거나 번역하지 않았다. 따라서 이번 문서로 에어리스의 진짜 모습에 관한 대화나 다른 동료의 탑승 대화를 완료했다고 세지 않는다.

## 재미있었다는 말과 하지 못한 말

티파는 즐거웠다고 인사한다. 클라우드가 아까 무엇을 말하려 했는지 꺼내자 아무것도!·아무것도 아니야…라며 말을 거두고 시간 얘기로 돌아간다. なんでも의 연결을 같은 아무것도로 살렸다. 무슨 말을 하려고…도 원래 끝맺지 않는 형태를 유지한다. 티파가 말하려던 구체적인 고백을 이 승강장 대사에 대신 써 주지 않는다.

에어리스는 다음에 또 같이 오자고 한다. 나랑 오는 건 싫으냐는 부정 질문에 첫 선택 ああ는 분명한 긍정이므로 그래다. 현재의 그럴지도는 원문에 없는 불확실성을 더해 고쳤다. 첫 답은 거절이라 심술쟁이라는 반응으로, 둘째는 그렇지 않아라는 부정이라 다행이다와 다음 방문 계획으로 이어진다. 실제 ASK와 후속 분기를 함께 읽었다.

후반을 아는 독자가 다음번의 약속에 느끼는 감정과 지금 등장인물이 알고 말하는 것은 구별한다. 다음에도 느긋하게 여러 가지를 타자는 소박한 희망을 숨겨진 죽음의 예지로 개작하지 않았다. 원작의 더 느긋하게·여러〜가지와 목적격 조사도 남겼다. 티파와 에어리스의 같은 시간 인식·귀환은 한국어를 같게 맞추되 원래 もどりましょう 대 帰りましょ의 실제 차이는 기록했다.

바레트는 남자 둘이 타는 데 겸연쩍어하다 받아들이고, 돌아와서는 지쳤다며 툭 말한다. 남성 두 사람에 대한 새 조롱이나 인물의 정체성 설명을 추가하지 않았다. 유피는 잘 잘 수 있겠다고 말하고 동행에 고맙다고 한다.89번의 같이 가 주라와 같이 와 줘서 고마워를 연결하고, 고맙구만이라는 노년 말투를 없앴다. 이 네 귀환은 상대에 따라 갈리는 반응이며 모두 연속으로 하는 대사가 아니다.

## 유료 탑승과 데이트 연출

일반 직원1의0x0D3B에서 요금·탑승 ASK를 표시한다. 이어 GP가3보다 적은지를 확인하고0x0D87에서3을 차감한다. 초회 질문과 풍경 안내,2인 전용·한 명 대기 안내와 PARTY #2·#3의 동료 선택이 뒤따른다. 가격3GP와 실제 선택의 이름 삽입·순서를 보존했다.

별도 직원3은0x0E85에서 두 명을 확인하고0x0EA3에서 배웅한다. 이 데이트 연출용 응대와 일반 유료 ASK 경로를 같은 것으로 합치지 않았다. 따라서 이 지도에3GP 안내가 있다는 사실만으로 모든 데이트에서 요금을 낸다고 서술하지 않는다. 원본 배우·진입점·스크립트와 세 장의 해시는 `gondola-platform-original-flow-91.json`에 있다.

직원은 정중하게 요금과 탑승을 묻고, 처음인지에 대한 두 답도 원작의 공손한 형태를 따른다. 처음입니다·처음이 아닙니다는 서로 배타적인 평행 선택지이므로 입니다의 반복을 유지한다. 실제 이어지는 대사의 무심한 같은 끝말 반복과는 다르다. GP가 부족하시네요는 GP 자체를 높이는 문구여서 원작 ようです의 완곡함을 살린 부족한 것 같습니다로 옮겼다.

풍경 안내는 앉아만 있어서는 못 보는 모습도 있으니 창밖을 내다보라는 뜻이다. 현재 창을 들여다보라는 모호한 방향을 바로잡았다. 고장 안내도 故障中이지 수리 중이라고 단정하는 문구가 아니다. 실제 운행·정비 상황에 관한 새 설명은 넣지 않고 고장 난 상태로 고쳤다.

## 다시 등장하는 추격 대사

34의 바레트는88번 GHOTIN_1/13과 일본어·바이트·한국어가 모두 같다.36의 보유 GP 표시도88번 /15와 세 항목이 모두 같다. 별도 지도라는 이유로 앞부분이나 용어를 바꾸지 않았다. 두 줄의 선행 공백1칸과 RNUM도 그대로다.

31~33은 같은 캐트시 추격 반응이지만 실제 일본어에 차이가 있다. 에어리스는 이번에 감탄형이고 호텔에서는 확인 질문형이며 이름에 붙는 목적격도 다르다. 티파는 여기서 타고 있을 시간이 없다고 하고 호텔에서는 쉬고 있을 시간이 없다고 한다. 유피의 이번 いいのか에는 호텔 い〜の의 늘임이 없다. 이 차이를 삭제해 엄격 일치라고 판정하지 않았다. 공통 추격 권유의 마지막 한국어는 세 경우 모두 호텔과 같게 맞췄다. 원문과 한국어의 대응 근거는 `gondola-platform-echo-91.json`에 있다.

## 현대판과 이름의 판본 차이

공식 원시53행을 모두 읽어 `gondola-platform-official-references-91.json`에 보관했다. Rebirth C2620_MAIN_6000의4행과C3230_MAIN_2500~3200 및4200~4800의 지정 계열49행이다. 커플 타임 안내, 동료별 탑승과 귀환, 다음 사건으로 넘어가는 대화를 포함한다. 지정 계열만 읽었으며 현대 큰관람차 전체 대화를 읽었다는 뜻은 아니다.

현대 직원은 연인이나 친구가 함께 탄다고 소개하고, 특별 공연 티켓과 관람 순서로 탑승을 안내한다. 원작의3GP·처음 이용하느냐는 질문·동료 선택을 이 규칙으로 교체하지 않았다. 현대의 귀환도 에어리스가 내일 함께 힘내자고 하고, 바레트는 얘기를 들어 줘 고맙다며 내일 날뛰자고 한다. 원작의 다음번 놀이 약속과 피로를 다른 사건의 문구로 덮지 않았다.

원작 지도명은 ラウンドスクェア다. 현대의 スカイホイールスクエア·스카이휠 스퀘어는90번에서 읽은 `$C3230_MAIN_1850_0210_00_mfa`에도 나오는 다른 이름이다. 원작의 현행 라운드 스퀘어를 유지하고, 관련 공식 발매 자료 검색에서도 동일 원작 명칭의 한국어를 직접 확인하지 못해 잠정 표기라고 기록했다. 비공식 공략에 같은 표기가 있다는 사실을 공식 근거로 삼지 않는다.

## 제어와 표시 확인

17의 첫 페이지는 원래 닫는 따옴표 없이 끝나고 다음 질문에서 다시 여는 따옴표를 쓴다. 인용부호를 새로 채우지 않았다. 현재 첫 페이지에서 빠진 한 줄도 원작4줄로 복원했다.20은 한 인용이 두 페이지에 걸치므로 반대로 새 여는 따옴표를 더하지 않는다. 가격·GP·이름 삽입·PARTY #2와#3·ASK·페이지·줄·들여쓰기·앞뒤 공백·물결표·부호를 대조했다.2人 등을 둘·두 명·두 분으로,1人을 한 분으로 옮긴 수량 의미 보존은7개 ID에 기록했다.

기본 이름 기준 창 경계 추정4곳을 남겼다. 고장 안내37은 약227px로 현행185px 창보다 길게 추정된다. 폭을 맞추기 위해 단어·조사를 줄인 대안은 확정하지 않았다. 제안의 실제 인코딩·창 표시·개명 조사·선택 커서·동작·실제 탑승 연출은 사용자 구동 검수에서 확인해야 한다. 미해석 현재 글리프0과 정적 대조를 화면 검수 통과로 세지 않는다. 원본·파이프라인·패치를 수정하지 않았고 ROM 빌드·게임 실행은 하지 않았다.
'''
assert c['unmapped_current_direct_glyphs']==0
(w/'events-batch-91-intro.md').write_text(intro,encoding='utf-8')
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip(),'','## 승강장과 귀환 대화 · BIGWHEEL.DAT','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 if r['status']!='draft':ck+=' · '+code(r['status'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 직접 참조가 없는 보류','','| 위치 | 일본어 | 현재 한글 | 판단 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
text='\n'.join(body)+'\n';name='91-큰관람차-승강장과-돌아오는-길.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'events-batch-91-review.md').write_text(text,encoding='utf-8')
a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'));assert a['translated_unique_ids']==6127 and len(p['outputs'])==90
assert all(not r['apply']for r in rows)
a.update(translated_unique_ids=6162,percent=round(6162/13118*100,2),published_field_row_counter=6173,per_output_display_row_sum=6178);a['per_output'][name]=35;a['legacy_row_counter_note']='출력별 표시행 합계6178. 기존 누적6173은35번에서08번 재수록5행을 제외하며 고유ID6162와 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'BIGWHEEL38원문/current전문독해·직접35(32수정3유지)ASK4보류14/21/24의3개. JP/hex/refs/events3같음·현재29변이1 D2=D3. 공식53행읽음·부정질문ああ명확긍정·유피노년말투교정/付き合う89동행감사·티파なんでも반복·2명요청행위별말투·일반3GP차감vs데이트staff3분리·원작라운드/현대스카이휠판본·故障수리오역교정. 추격/GP88同JPhexKO2쌍+원문차이3쌍공통마지막KO정렬·미완따옴표/4줄복원·폭4. 실제내부BWHLIN67/61추출만전문미독해. 필드6162=46.97%전투598튜토360획득198.'})
p['gondola_platform_review_91']={'batch':91,'read_slots':38,'direct_reviewed':35,'held_ids':[14,21,24],'stats':c['stats'],'asks':4,'official_raw_rows_read':53,'all35_final_reread':True,'source_JP_hex_refs_event_all3':'same','current_variant':'29 D1이봐 D2D3어이','current_D2_D3':'same','echo88_file':'work/gondola-platform-echo-91.json','four_control_ASKs_checked':True,'regular3GP_vs_scripted_date_distinguished':True,'original_name_modern_difference_recorded':True,'width_flags':4,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
p['gondola_interior_preparation_92']={'field':'BWHLIN.DAT','slots_extracted':67,'direct_reference_ids':61,'held_ids':[10,11,12,17,58,66],'original_JP_hex_refs_all3_same':True,'current_all3_same':True,'full_source_current_read':False,'new_coverage':0,'translation_published':False,'files':'work/events-extraction-gondola-interior-disc1/2/3.json'}
p['next']='BWHLIN 곤돌라 내부의 네 데이트 상대와 일반 동료 반응을 원작·현재 한글로 전문 독해한다. 리버스의 같은 대화와 앞선 회상·후반 반복 어구를 실제 문구로 대조한 뒤 초안을 작성한다. 이후 남은 시설과 곤가가부터 전체 여정을 계속한다.'
p['next_evidence']='91번승강장35저장·필드6162=46.97%. 실제내부BWHLIN3디스크67슬롯/61직접추출·JPhexrefs현재모두같음은기계대조만확인. 보류10/11/12/17/58/66. 아직67전문독해전·현대내부데이트전체읽기전. 다음92에서직접수행. GAMES_1/2 JET/JETIN1 등남은시설도추출독해미완.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-91-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6162,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'GONDOLA_INTERIOR_NOT_TRANSLATED')
