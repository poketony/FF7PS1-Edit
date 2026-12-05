from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-90-proposals.json').read_text('utf-8'));held=json.loads((w/'events-batch-90-held.json').read_text('utf-8'));c=json.loads((w/'events-batch-90-checks.json').read_text('utf-8'))
assert len(rows)==81 and c['stats']=={'edit':73,'keep':8,'ask':8}and c['official_raw_rows_read']==175
intro='''# 즉흥 연극과 뒤바뀌는 주인공 번역 검토 · 90

ASTAGE_A16개와ASTAGE_B67개, 총83슬롯의 일본어·현재 한글을 모두 읽었다. 직접 참조81개를 검토해73개 수정·8개 유지했다. ASK는6문자열을 쓰는8곳이다. 직접 참조가 없는 B/0의 옛날이야기 도입과B/32의 악룡왕 대사는 별도로 보류한다. 최종81개도 원문과 함께 다시 읽었으며 모든 제안은 `apply: false`다.

원본 일본어·바이트·참조·이벤트는 세 디스크가 같다. 현재2·3번도 같고1번과의 변이는49개다. 직접 참조48개와 보류1개로 나눠 모두 읽었다. 본문의 현재 열은1번 기준이고 각 디스크 현재 문구·창 정보도 JSON에 기록했다. A/15는1번 현재 지도명이 비어 있지만 원본에 지도명 참조가 있으므로 이벤트 스퀘어를 복원한다. A/14의2·3번 현재 공백 역시 원작 대사가 없다는 뜻으로 읽지 않았다. 이런 정적 참조 확인은 모든 디스크에서 이 공연을 실제 플레이할 수 있다는 판정과 다르다.

## 전문가가 이야기를 마무리한다는 약속

직원은 관객이 하고 싶은 대로 해도 프로가 이야기를 마무리한다고 말한다. 이어지는 선택지에는 연극의 줄거리를 따라가는 선택뿐 아니라 왕을 공격하게 하거나, 엉뚱한 상대에게 입맞추거나, 도망치는 선택도 있다. 공연은 그 행동을 어떻게든 받아 연속된 이야기로 수습한다. 이 안내를 단순한 진행자의 정리 업무로 줄이지 않았다.

서로 사랑하는 이들의 힘으로 마무리되는 갈래에서는 알프리드가 용사이고, 공연이 엉망이 되면 공주가 자기 성격으로 돌아와 악역을 제압하며 해설도 용사 루자의 이야기로 바뀐다. 따라서44와63의 사랑의 힘·공주의 힘 및 알프리드·루자는 바꾸어 쓸 수 없는 차이다. 같은 막내림 문장만 같은 한국어로 정렬했다. 공주를 언제나 수동적인 구출 대상으로 고정하거나 이 반전을 삭제하지 않는다.

정해진 역할과 선택이 충돌하는 작은 연극은 FFVII의 인물들이 영웅이라는 이름과 자기 모습을 다루는 문제와도 함께 읽을 수 있다. 이는 이번 번역의 해석이다. 원작의 가벼운 즉흥극을 현대판 전체의 운명론에 관한 확정 예언으로 바꾸지는 않았다. 익살과 당황, 배우가 배역 밖으로 나오는 순간이 먼저 살아 있어야 하는 장면이다.

## 배역의 말투와 본래 성격

공연 인물들은 물결표로 음을 길게 늘이며 전형적인 왕·용사·대마법사의 말투를 흉내 낸다. 왕에게는 짐·왔구나·말을 걸어라를, 마법사에게는 그대·무엇을 알고 싶은가를, 병사에게는 정중하게 부탁하는 말투를 사용했다. 병사가 영웅을 지목하며 잠깐 공연 말투를 벗어났다 다시 으흠! 하고 돌아가는 작은 농담도 구별한다. 이름을 처음 들었을 악역이 용사의 이름을 아는 까닭을 신경 쓰지 말라는27의 메타 농담에는 새 이유를 붙이지 않았다.

공주 역할의 같은 구출 대사는 세 배우가 같은 한국어로 사용한다. 그 직후 에어리스는 이런 느낌? 하고 가볍게 확인하고, 티파는 이런 느낌이려나?라고 조심스럽게 되묻고, 유피는 이러면 되는 건가?라고 툭 던진다. 실제 일본어에 있는 차이를 살렸고 같은 핵심 말은 억지로 차별하지 않았다.

공연을 망쳤을 때의 항의는 에어리스의 거침없는 짜증, 티파가 함께 진지하게 연기하고 싶었다는 서운함, 모처럼 진지했다는 유피의 투덜거림으로 읽었다.55와57의 まじめ는 진지하게로 연결한다. 악역이 끼어들자 터지는 에어리스·티파의 원작 반말을 현재의 갑작스러운 존대에서 복원했다. 티파·유피의 시끄러워!!도 같은 핵심 외침이므로 불필요하게 동의어로 나누지 않았다. 이 연극 속 충돌이 실제 동료 사이의 영구적인 관계 설정을 뜻하지는 않는다.

일반적으로 같은 종결을 피하는 원칙과 의도적 반복을 지키는 원칙을 함께 적용했다. 직원의 연속 안내는 입니다·거죠로 호흡을 나눴다. 병사의 부디·마법사의 그것은·무대의 그러세〜 그러세〜는 원작이 노린 반복이라 그대로 남겼다.

## 공식 명칭과 같은 구절의 연결

리버스 원시 대조175행을 모두 읽었다. `theatre-official-references-90.json`에는 지정한 공연·입장·공연 뒤 장면174행과 이벤트 스퀘어 명칭1행이 있다. 각 제안 JSON에도 실제 사용한 판본·행 ID·화자·일본어·한국어를 연결했다. 현대 C3230의 모든 계열을 읽었다는 뜻은 아니며 이번에 지정한1400·1550·1700·1715·1720·1730·1735·1740·1745·1750·1760·1770·1780·1800·1850·1900을 읽었다.

| 원작 대상 | 직접 확인한 공식 행 | 적용 |
|---|---|---|
| アルフリード·アルフリ〜ド | Rebirth `$C3230_MAIN_1700_0410_00_cat`, `1715_0050_00_cld` 등 | 알프리드. 원작의 이름 중간 늘임은 알프리〜드로 유지. |
| ルーザ·ル〜ザ | `$C3230_MAIN_1720_0600_00_cld` 및 루자 배역 표기 | 루자·루〜자. 원래 표시 역할이 공주인 곳은 이름으로 교체하지 않음. |
| ヴァルヴァドス | `$C3230_MAIN_1720_1100_00_art`~`1300_00_yfi`, `2200_00_blt` | 바르바도스. 현재 발바도스를 교정. |
| ガルディア | `$C3230_MAIN_1700_0100_00_cat` | 가르디아. 원작은 왕국이므로 기계 도시를 추가하지 않음. |
| イベントスクェア | `$C2620_MAIN_0940_0500_00_mfa`의 イベントスクエア | 이벤트 스퀘어. 작은ェ 등 표기 차이를 실제 원문에 남김. |
| 真実の愛·사랑의 힘 설명 | `$C3230_MAIN_1735_1400_00_cat`~`1500_00_cat` | 진실한 사랑·사악한 이빨에 맞설 유일한 무기의 공통 표현을 우선 적용. |

사랑의 힘 설명에서는 실제 문구 차이도 읽었다. 원작은 愛しあう2人の力こそが로 두 사람의 힘을 주어로 삼는다. 현대는 愛しあうふたりこそが力와 真実の愛だけが라는 서로 다른 문장이다. 이 차이를 지우지 않고 원작의 두 사람의 힘을 남겼다. 이어지는 악룡왕의 사악한 이빨과 유일한 무기라는 공통 구절에는 공식 한국어를 연결했다. 전체 일본어가 글자 단위로 같은 현대 대사라고 주장하는 근거로 정규화 후보를 쓰지 않았다.

ボーマン은 로컬 두 공식 대조표 및 크라이시스 코어 등을 포함한 관련 공식 자료 검색에서 동일 인물의 한국어를 확인하지 못했다. 따라서 원작 대마법사의 현행 보먼을 잠정으로 남겼다. 다른 작품의 동명 인물이나 팬 번역의 추정 어원을 가져와 정식이라고 확정하지 않는다. 검색에서 찾지 못했다는 사실이 모든 관련 발매작에 없다는 증명은 아니다.

## 현대의『LOVELESS』와 다른 원작 공연

원작의 이번 공연은 평화로운 왕국을 덮친 악룡왕, 납치된 공주, 이를 구하러 온 영웅과 왕·마법사의 도움으로 구성된다. 이번 원문에는『LOVELESS』라는 제목이 없다. 현대는 다른 도시를 집어삼키는 기계 도시, 포로가 된 영웅을 구하러 오는 공주, 광대와 가름, 여신의 선물·복수·이별과 돌아옴의 이야기로 다시 구성한다. 인물 이름과 일부 대사가 이어진다는 점을 기록하면서 현대의 새 배경·동기를 원작에 넣지 않았다.

공식 음반의 곡 목록도 현대의『LOVELESS』아래 기계 도시 가르디아·악룡왕 바르바도스·광대·가름 등의 장면을 묶는다. 이는 현대 공연의 구성 근거이며 원작 이번 공연에 같은 제목이 표기됐다는 근거는 아니다. [스퀘어 에닉스 공식 리버스 음반 목록](https://www.jp.square-enix.com/music/lineup/item/SQEX-11110-6.html)

프로듀서 키타세는 인터뷰에서『LOVELESS』선택을 주제가와 연결하고 공연을 크게 확장하려는 연출 판단으로 설명했다. 이 제작자 설명을 현대의 재구성 근거로 참고했다. 같은 기사에 있는 기자의 크라이시스 코어 설명이나 결말 해석까지 제작자의 확정 설정으로 받아들이지 않았다. [키타세·하마구치 직접 인터뷰, Inverse](https://www.inverse.com/gaming/final-fantasy-7-rebirth-game-awards-interview-aerith)

현대에 있는 가름이나 특정 배우의 배역을 PS1 배우와 자동 대응시키지도 않았다. 원작 저주 해제 갈래의 악룡왕은 원래 모습으로 돌아왔다는 말을 한다. 현재 한글에서 빠진 이 내용을 복원했으며, 현대 악역의 운명으로 바꾸지 않았다. 왕에게 입맞추는 갈래도 원작의 중간에 끊긴 네가아〜를 남기고 좋아한다는 완성 고백으로 채우지 않았다.

## 배우 이름·원본 글리프·제어 확인

원본 배우와 표시 화자를 구별했다. B/39의 왕은 cloud/16, /51의 공주는 cloud/12, /64의 악룡왕은 cloud/18에 MES가 있다. 실제 스크립트의 타 배우 호출·동작 사이에 표시되는 역할 대사이므로 전부 클라우드의 발언으로 바꾸지 않았다. /66은 onna/3에서 나오더라도 표시 이름은 원작 악룡왕 그대로다. A의 바레트 동행 분기는 kei1/4가 파티를 확인한 뒤6을 표시하고 별도 출구로 넘어간다. 바레트를 공주 역할의 네 번째 갈래로 추가하지 않는다.

추출표44·63의 棊を閉じる도 문맥만 보고 원문을 덮어쓰지 않았다. 원본 WINDOW의 FE BD 글리프를 세 디스크에서 직접 읽었으며, 표시 모양은 幕다. 세 장의 글리프 비트맵도 같다. 추출 디코더 표의 문자 이름과 원본의 표시 모양이 달라 막을 내리다로 해석했다. 원문 열·바이트·파이프라인은 그대로 두고 근거 이미지 `theatre-ending-original-glyph-90.png`와 코드·해시를 `theatre-reading-evidence-90.json`에 보관했다. 게임을 구동해 본 것은 아니다.

A/8과89번 객실/9, A/11과객실/6은 일본어·바이트·한국어가 모두 같다. 동일한 클라우드의 짧은 반응을 다른 표현으로 갈라놓지 않았다. 현재에만 붙은 마침표·쉼표·하이픈이나 누락된 느낌표는 원작을 기준으로 고쳤다. 특히48의 긴소리ーー와느낌표!!,34의 첫 선택 물결표3개를 복원한다. 원작에 없는 LOVELESS 등 영어를 대사 안에 추가하지 않았다.

모든 원래 이름 삽입·ASK 순서와 들여쓰기·줄·페이지·앞뒤 공백·물결표·부호를 대조했다. 2人를 둘 또는 두 사람으로 옮긴 수량 의미 보존은4곳이며100은 원래 숫자로 유지한다.39·42·64의 미완 발화도 원래 형태를 살렸다. 획득 문구는 없다.

기본 이름 기준 창 경계 추정은9곳이다. 공통 공식 표현을 연결한 B/18은 약246px, 현행 창209px로 추정돼 사용자에게 별도로 알렸다. 원래 줄 구조를 유지한 초안을 기록했으며 축약·줄바꿈 변경안은 확정하지 않았다. 나머지 긴 문구도 폭 때문에 조사를 빼지 않았다. 제안의 실제 글리프 인코딩·개명 조사·표시·분기 연출은 사용자 구동 검수에서 확인해야 한다. 현재 추출의 미해석 글리프0과 정적 구조 검사를 실제 화면 통과로 보지 않는다. 원본·파이프라인·패치를 수정하지 않았고 ROM 빌드·게임 실행은 하지 않았다.
'''
assert c['unmapped_current_direct_glyphs']==0
(w/'events-batch-90-intro.md').write_text(intro,encoding='utf-8')
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip()];prev=None;title={'ASTAGE_A.DAT':'입구와 출연 제안','ASTAGE_B.DAT':'공연과 즉흥 선택'}
for r in rows:
 if r['field']!=prev:
  prev=r['field'];body+=['',f'## {title[prev]} · {prev}','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 if r['status']!='draft':ck+=' · '+code(r['status'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 직접 참조가 없는 보류','','| 위치 | 일본어 | 현재 한글 | 판단 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
text='\n'.join(body)+'\n';name='90-즉흥-연극과-뒤바뀌는-주인공.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'events-batch-90-review.md').write_text(text,encoding='utf-8')
a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'));assert a['translated_unique_ids']==6046 and len(p['outputs'])==89
assert all(not r['apply']for r in rows)
a.update(translated_unique_ids=6127,percent=round(6127/13118*100,2),published_field_row_counter=6138,per_output_display_row_sum=6143);a['per_output'][name]=81;a['legacy_row_counter_note']='출력별 표시행 합계6143. 기존 누적6138은35번에서08번 재수록5행을 제외하며 고유ID6127과 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'연극2맵83슬롯전문독해·직접81(73수정8유지)ASK8곳6문자열·보류0/32의2개. JP/hex/refs/events3같음·현재49변이직접48/보류1 D2=D3. 공식175원시행/바르바도스교정·알프리드루자가르디아이벤트스퀘어·보먼잠정1. 原평화왕국납치극vs현대機械도시LOVELESS포로극·실제공통사랑의힘공식표현/상호두사람의힘유지. 배역밖3인말투·공주용사전환/저주복귀복원·39미완네가아·역할명CLOUD배우혼동방지·FEBD원본3glyph幕확인디코더棊보존·부호/제어/숫자의미4곳·同JPhexKO89두쌍·폭9(18공식연결246/209고지). 필드6127=46.71%전투598튜토360획득198.'})
p['theatre_review_90']={'batch':90,'read_slots':83,'direct_reviewed':81,'held_ids':[0,32],'stats':c['stats'],'asks':8,'ask_strings':6,'official_raw_rows_read':175,'all81_final_reread':True,'source_JP_hex_refs_event_all3':'same','current_variant_ids':49,'direct_current_variants':48,'current_D2_D3':'same','same_JP_hex_KO_with89':c['same_JP_hex_KO_with89'],'official_Bowman_name_pending':True,'original_name_correspondences_documented':True,'original_kingdom_vs_modern_mechanical_city_distinguished':True,'original_FEBD_glyph_all3_verified':'幕; source decoder棊 retained','width_flags':9,'official_common_phrase_18_width_notice_sent':True,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
p['next']='큰관람차의 네 상대 대화·승강장 안내를 원작과 현재 한글로 읽고, 리메이크·리버스에서 되풀이되는 실제 어구를 직접 대조한다. 이후 남은 게임·제트 시설과 곤가가 이후 전체 여정을 계속한다.'
p['next_evidence']='90번연극81저장·필드6127=46.71%. BIGWHEEL38슬롯직접35보류14/21/24의3개 추출만완료/아직전문독해전. 후반에진짜클라우드를찾는대사등을앞서확정하지말고원작당시표현/반복어구공식대조. GAMES_1/2 JET/JETIN1 등잔여시설·후속여정전투/nativeUI계속.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-90-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6127,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'ACQUISITION_UNCHANGED198')
