from pathlib import Path
import contextlib,io,json,runpy,re,hashlib,copy
w=Path('work')
p=w/'events-batch-88.txt';s=p.read_text('utf-8-sig')
assert '초코보 레이서에는↵ 여러 사람이 있어.'in s and '좋은, 밤 보내시길'in s
s=s.replace('초코보 레이서에는↵ 여러 사람이 있어.','초코보 레이서 중에는↵ 여러 부류의 사람이 있어.').replace('좋은, 밤 보내시길','좋은, 밤을 보내시길')
p.write_text(s,encoding='utf-8')
with contextlib.redirect_stdout(io.StringIO()) as log:runpy.run_path(str(w/'build-events-batch88.py'))
print(log.getvalue().strip())
intro='''# 승강기의 에스트와 고스트 호텔 번역 검토 · 88

GLDELEV·GHOTEL·GHOTIN_1·GHOTIN_3의 24개 슬롯을 일본어·현재 한글과 함께 모두 읽고 직접 참조 24개를 검토했다. 수정 18개·현행 유지 6개, ASK 2곳이다. 일본어·원본 바이트·참조·이벤트는 세 디스크가 같고 현재 2·3번 디스크도 같다. 현재 변이는 GHOTIN_1/11의 1번 느긋이 대 2·3번 느긋히 하나다. 본문 현재 열은 1번 기준이며 각 디스크 현재 문구·창 정보도 JSON에 남겼다. 미참조 보류는 없다. 모든 제안은 `apply: false`다.

## 에스트가 보는 레이서의 삶

에스트는 다인의 일을 들은 뒤 디오에게 자신이 설명하겠다며 클라우드는 경주에 집중하게 한다. 이어 명성을 위해 계속 싸우는 사람, 돈을 위해 싸우는 사람, 레이스에서만 살아갈 자리를 찾는 사람을 나열한다. 명성 항목의 계속과 싸우다의 의도적 반복을 남겼다. 生き場所는 경제적 터전뿐 아니라 자기 삶이 있을 자리라는 뜻도 읽히므로 단순한 취미나 돈벌이로 축소하지 않았다. 이 해석을 작중의 확정 설정으로 제시하지는 않는다. 너 같은 사람도 포함한다는 말 역시 클라우드를 바로 앞 항목 하나에만 배정하는 해설로 바꾸지 않았다.

말투는 원작의 친숙한 반말과 상대를 다독이며 설명하는 리듬을 살렸다. 레이서에는 여러 사람이 있어 같은 딱딱한 연결은 레이서 중에는 여러 부류의 사람이 있어로 다듬고, 호텔 인사의 밤을에서도 조사를 빼지 않았다. 현재 한글이 적절한 지도명·웃음·인사는 유지했다. 정식 에스트·디오 지배인·초코보·체력 표기를 사용한다.

## 같은 조작 설명은 같은 한국어로

GLDELEV/2의 13페이지는 85번 CRCIN_2/26~30의 13페이지와 한국어가 모두 같다. 반복되는 페이지에서 에스트의 표시 이름이 다시 붙는 차이만 연결 방식에 맞게 처리했다. 실제 일본어도 11페이지가 같으며, 나머지 두 페이지는 中々 대 なかなか와 마지막 できるわ 대 できるのよ의 차이가 있다. 이 두 문구는 86번 CRCIN_1/98의 해당 페이지와 실제 일본어가 같다. 차이를 기록하면서 한국어를 억지로 바꾸지 않았다. `elevator-riding-instructions-echo-88.json`에 페이지별 원문·한국어 대응 근거를 남겼다.

SELECT·START의 원래 영어, ☐·✕·〇, 1·2위 조건, 줄·페이지 전환과 들여쓰기를 보존했다. 현행 끝에만 붙은 공백 하나는 원문에 맞춰 제거했다. けっこう 뒤 쉼표 한 개를 한국어에서 생략한 것도 기존 85번 설명과 같은 판단으로 명시한다. 조작 기능을 검토한 것이며 미니게임 자체의 모든 내장 문구를 완료했다는 뜻은 아니다.

## 원작 호텔과 현대판 호텔

원작 이름은 ゴーストホテル이고 리버스는 ホーンテッドホテル이다. 따라서 원작 고스트 호텔을 현대의 헌티드 호텔로 바꾸지 않았다. 원작 이름의 현재 한국어를 살린 제안이며, 동일한 원작 이름에 대한 공식 한국어 발매 표기의 직접 근거는 아직 확보하지 못했다.

현대 공식 대조표의 원시 112행을 모두 읽었다. `gold-elevator-hotel-official-references-88.json`에 저장했다. 관련 인사·접수와 방 배정 장면, 헌티드 호텔 명칭과 거북 도락 통신 표기를 포함하며 다른 지역 호텔 관련 행도 구별했다. 리버스 C2610_MAIN의 지정 1200·1300·1500·1600·1700·1800·1900·2400 계열을 읽은 것이지 C2610 전체를 읽었다는 뜻은 아니다.

GHOTIN_1/4의 실제 인사 본문 いらっしゃいませ는 리버스 `$C2610_MAIN_1800_0300_00_sma`와 글자 단위로 같고 정식 어서 오십시오를 그대로 쓴다. 원작의 표시용 인용부호와 실제 본문을 구별했다. 접수 직원이라는 역할은 대응하지만 개별 인물이 같은 사람인지는 확인되지 않아 인물 동일성까지 확정한 엄격 일치라고 세지 않는다. 다른 인사의 조사나 어미를 자동으로 지워 일치 판정을 만들지도 않았다.

首つり君은 이번에 읽은 공식 대조표와 관련 공식 작품 검색에서 동일 별칭의 한국어를 확인하지 못했다. 로비·상점 4곳을 현행 목매단 남자로 통일하고 잠정 상태로 남겼다. 시각적 성별·분장에 관한 추가 묘사는 넣지 않았다. 호텔은 세상이 어떻게 되더라도 활기차게 영업하겠다고 말할 뿐이므로 메테오의 이름이나 안전 보장을 더하지 않았다. 기괴한 웃음은 살리되 좋은 밤이라는 대상에 부적절한 높임을 붙이지 않았다.

## 예약과 추격의 문맥

원본 GHOTIN_1의 ASK 뒤에는 GP가 5보다 적은지 확인하는 분기와 5를 차감하는 명령, 숙박 인사, 암전과 `mhmmx`가 이어진다. 따라서 1夜 5GP는 하룻밤 5GP로 옮겼다. 1을 없앤 오기가 아니라 한국어 시간 단위에 맞춘 수량 의미 보존이며 별도 예외로 기록한다. 원본 스크립트 0x0849 ASK, 0x0875 GP 차감, 0x0887 인사, 0x0893 회복 명령을 근거로 삼았고 실제 게임은 실행하지 않았다.

/10~13은 키스톤을 가진 캐트시를 쫓는 중에 쉬려 할 때의 동료 반응이다. 에어리스는 그치라는 확인을 붙여 함께 가자고 하고, 티파는 지금의 우선순위를 분명하게 말한다. 유피는 그렇게 느긋해도 되느냐고 놀리듯 따지며 바레트는 행동을 재촉한다. 이 네 줄을 모두 같은 명령형으로 만들지 않았다. 서로 다른 동료 분기이므로 네 사람이 한꺼번에 연속으로 하는 말로 취급하지 않는다. /10에서 이름 뒤 쉼표 하나를 생략한 이유와 현재에만 있던 느낌표를 제거한 사실도 행에 남겼다.

## 거북 도락 통신 제3호

정식 거북 도락 통신 표기를 쓴다. 원작 ナンバー3는 영어가 아니므로 현재 한글에 추가된 NO.3를 보존 대상 영어로 잘못 세지 않았다. 19번 제2호와 같은 제목 체계로 제3호를 사용했다. 마지막 권유 문장은 19번의 실제 같은 일본어와 같은 한국어로 맞췄고 `turtle-poster-echo-88.json`에 근거가 있다. 골드 소서에 맛있는 술과 분위기 있는 주점이 부족하다는 말은 광고 화자의 과장이며 세계관의 객관적인 금주 설정으로 읽지 않는다. 현대 제3호 광고의 실제 문구가 다른 것도 구별한다.

기본 이름 기준 창 경계 추정은 5곳이다. 긴 설명을 폭에 맞춰 줄인 대안은 확정하지 않았다. 제안의 실제 글리프 인코딩과 개명 조사·표시 폭·동작·숙박 연출은 사용자 구동 검수에서 확인해야 한다. 현재 미해석 글리프 0은 실제 화면 검수 통과를 뜻하지 않는다. 원래 영어·숫자 의미·매크로·ASK·버튼·줄과 페이지·앞뒤 공백을 대조했으며 부호 예외 2곳도 기록했다. 원본·파이프라인·패치를 수정하지 않았고 ROM 빌드·게임 실행은 하지 않았다.
'''
(w/'events-batch-88-intro.md').write_text(intro,encoding='utf-8')
rows=json.loads((w/'events-batch-88-proposals.json').read_text('utf-8'));c=json.loads((w/'events-batch-88-checks.json').read_text('utf-8'))
assert c['count']==24 and c['stats']['edit']==18 and c['stats']['keep']==6
assert all(not r['apply']for r in rows)
titles={'GLDELEV.DAT':'에스트의 승강기 설명','GHOTEL.DAT':'고스트 호텔 입구','GHOTIN_1.DAT':'호텔 접수와 광고','GHOTIN_3.DAT':'호텔 상점'}
def code(t):
 t=re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t)
 return '`'+t.replace('\n','↵')+'`'
body=[intro.rstrip()];prev=None
for r in rows:
 if r['field']!=prev:
  prev=r['field'];body+=['',f'## {titles[prev]} · {prev}','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references'])
 checks=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:checks+=' · '+' '.join(r['checks'])
 if r['status']!='draft':checks+=' · '+code(r['status'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],checks])+' |')
text='\n'.join(body)+'\n';name='88-승강기의-에스트와-고스트-호텔.md';dest=Path('outputs')/name
assert not dest.exists()
(w/'events-batch-88-review.md').write_text(text,encoding='utf-8');dest.write_text(text,encoding='utf-8')
a=json.loads((w/'translation-progress-audit.json').read_text('utf-8-sig'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8-sig'))
assert a['translated_unique_ids']==5931 and len(p['outputs'])==87 and name not in a['per_output']
a.update(translated_unique_ids=5955,percent=round(5955/13118*100,2),published_field_row_counter=5966,per_output_display_row_sum=5971)
a['per_output'][name]=24;a['legacy_row_counter_note']='출력별 표시행 합계5971. 기존 누적5966은35번에서08번 재수록5행을 제외하며 고유ID5955와 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a)
p['outputs'].append({'name':name,'description':'승강기·호텔4맵24슬롯전문원문/current독해·24직접(18수정6유지)ASK2보류0·JP/hex/refs/events3같음·현재1변이/D2=D3. 공식112원시행독해·에스트레이서동기/삶자리·조작13페이지85KO동일/JP11동일2차이86연결. 원작고스트vs현대헌티드이름구별·접수본문raw같은공식인사/직원동일성미확인·목매단남자4잠정. 숙박5GP분기·거북도락3호같은광고말미19연결·폭5. 필드5955=45.40%전투598튜토360획득197.'})
p['hotel_elevator_review_88']={'batch':88,'source_current_slots_fully_read':24,'final_source_Korean_all_reread':True,'direct_reference_reviewed':24,'stats':c['stats'],'asks':2,'held':0,'current_variant_ids':c['current_variant_ids'],'source_JP_hex_refs_event_all3':'same','current_D2_D3':'same','official_raw_rows_read':112,'riding_KO_pages_identical_with85':13,'riding_JP_identical_with85':11,'riding_actual_JP_differences_with85':2,'those_two_pages_JP_identical_with86':True,'poster_footer_same_with19':True,'original_modern_hotel_name_different':True,'nickname_pending_rows':4,'width_flags':5,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'proposed_glyph_encoding_checked':False,'no_build_or_execution':True}
p['next']='ゴールドソーサーの客室・夜の集まり・デート各分岐を原作日本語と現在韓国語で読み、リメイク/リバースの実際の対応を照合する。'.replace('ゴールドソーサーの客室・夜の集まり・デート各分岐を原作日本語と現在韓国語で読み、リメイク/リバースの実際の対応を照合する。','골드 소서 객실·야간 모임·데이트의 모든 분기를 원작과 현재 한글로 읽고 현대판 실제 대응을 대조한다. 이어 곤가가와 남은 전체 여정을 계속한다.')
p['next_evidence']='88번호텔·승강기24저장완료·필드5955=45.40%. 다음GHOTIN_2/4의92슬롯(직접91)원문/current독해·후기밤과전날모임시점분리. ASTAGE_A/B83슬롯/BIGWHEEL38슬롯추출만완료·아직전문독해전. 기타게임·제트시설과후속여정/전투/nativeUI잔여.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]:
 (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-88-review.md').read_bytes()
assert p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',5955,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'SHA',p['hotel_elevator_review_88']['output_sha256'])
