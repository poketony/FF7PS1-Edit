from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-94-proposals.json').read_text('utf-8'));held=json.loads((w/'events-batch-94-held.json').read_text('utf-8'));c=json.loads((w/'events-batch-94-checks.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'));a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'))
assert len(rows)==52 and c['stats']=={'edit':28,'keep':24,'ask':13}and c['unmapped_current_direct_glyphs']==0
assert a['translated_unique_ids']==6230 and len(p['outputs'])==93
keys={(r['field'],r['string_id'])for r in rows}
for f in w.glob('events-batch-*-proposals.json'):
 m=re.fullmatch(r'events-batch-(\d+)-proposals.json',f.name)
 if m and int(m[1])<94:
  old=json.loads(f.read_text('utf-8'));assert not keys&{(r.get('field'),r.get('string_id'))for r in old},f
intro="""# 게임장 1층과 GP 상품 교환 번역 검토 · 94

GAMES_1의55개 슬롯을 일본어와 현재 한글로 전부 읽었다. 직접 참조52개 중28개 수정·24개 유지, 참조 없는29·47·48은 적용 보류했다. 일본어·바이트·참조·현재 한글·이벤트는 세 디스크가 같다. ASK는13개 호출이며 획득 알림은17개다. 모든 제안은 `apply: false`다.

이곳은 돈을 넣고 노는 장소이면서 세계가 무너지는 상황에도 놀이를 멈추지 못하는 사람들이 있는 장소다. 직원을 뻣뻣한 행정문으로 만들거나 손님을 모두 같은 익살꾼으로 만들지 않는다. 직원은 친절한 해요체, 기기 안내는 정중한 안내문, 몰두하는 손님은 짧은 혼잣말, 후기의 손님은 자조와 자포자기가 드러나는 구어로 구별했다. 원작에 없는 메테오 이름을 보충하지 않았다. 세계 상태에 따른 분기는 원본0x0e00·0x0e8e의 비교와 연결되며 각각0x0e12·0x0ea0에서 후기 문구를 부른다.

농구의 ギブアップ!는 선택지가 아니다. 원본0x0c23·0x0d5b에서 GP를 두 배로 한 뒤300과 비교하고0x0c3a·0x0d72에서 이 문구를 표시하며 종료한다. 따라서 플레이어의 포기를 안내한다고 고쳐 쓰지 않고 기브 업!을 유지했다. 정확한 기기 연출은 사용자 검수로 남긴다. 인형 뽑기의 두 손님 반응은 같은 조금만, 더……와 앗!으로 연결하고, 실패·성공의 인용부호와 페이지 구조 차이는 지우지 않았다. 성공 원문의 느낌표 세 개도 복원했다.

Remake 공식 원시 이름8행을 읽어 포션·에텔·에텔 터보·피닉스의 꼬리·엘릭서·GIL 증가·경험치 증가를 대조했다. GIL 증가는 `$Item_M_IND_005`, 경험치 증가는 `$Item_M_IND_006`이다. 후자는 원작 経験値와 현대 けいけんち의 표기가 다르지만 어휘를 연결했다. 이름이 같다는 근거를 전체 획득 문장의 엄격 일치로 확대하지 않는다. 원시 행과 두 작품의 미검출 이름 목록은 `games-official-terms-94.json`에 있다.

관련 작품 검색에서도 동일 대상의 정식 한국어를 직접 확인하지 못한 메가 스모·원더 캐처·엑스포션·라스트 엘릭서·골드 티켓·카라부의 열매는 잠정 표기다. 기존80·86·37번과 일관되게 연결하고, 원작 ゴールドチケット를 현대 ゴールドパス라는 이유만으로 골드 패스로 바꾸지 않는다. 비공식 공략 문구는 공식 표기의 근거로 사용하지 않았다. 온라인으로 확인한 [크라이시스 코어 리유니온 공식 시스템 페이지](https://www.jp.square-enix.com/ccffvii_reunion/system/index.html)는 작품과 시스템 확인에만 참고했으며 이번 미확인 이름들의 한국어 출처로 삼지 않았다.

원래 영어 READY·GO·YOU LOSE·YOU WIN·GP·F, 버튼, 이름 삽입, 가변 수량, 줄과 페이지, 색 전환, FIXED 및 선택지 순서를 보존했다. 상품 목록의 가격·여덟 물음표·가격 앞 공백 수도 원문대로다. 한글 이름 폭이 달라 실제 열 정렬은 사용자 확인이 필요하다. 현재 상품 목록의 배치를 원문으로 오인하지 않는다. 공식 이름의 GIL은 원래 영어를 번역한 것이 아니라 공식 표기를 적용하며 새로 들어간 영문이다.

11·21·24·38·42·44는 창 경계 확인 대상으로 표시했다. 특히 공식 GIL 증가가 들어간42는 추정216px/현행창228px, 경험치 증가가 들어간44는235px/245px다. 창 테두리 여유를 고려한 보수적 경고이며 실제 표시 완료 판정은 아니다. 공식 이름이나 조사를 줄이는 대안은 확정하지 않고 온전한 제안을 유지했다. 원본·파이프라인·패치를 수정하지 않았고 ROM 빌드·게임 실행도 하지 않았다.
"""
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip(),'','## 게임장 1층 · GAMES_1.DAT','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 직접 참조가 없어 적용을 보류한 슬롯','','| ID | 일본어 | 현재 한글 | 판단 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
text='\n'.join(body)+'\n';name='94-게임장-1층과-GP-상품-교환.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'events-batch-94-intro.md').write_text(intro,encoding='utf-8');(w/'events-batch-94-review.md').write_text(text,encoding='utf-8')
a.update(translated_unique_ids=6282,percent=round(6282/13118*100,2),published_field_row_counter=6293,per_output_display_row_sum=6298);a['per_output'][name]=52;a['legacy_row_counter_note']='출력별 표시행 합계6298. 기존 누적6293은35번에서08번 재수록5행을 제외하며 고유ID6282와 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'GAMES_1 55슬롯전문·직접52(28수정24유지)보류3·원문/현행/바이트/이벤트3판같음·ASK13획득17. 공식이름8원시행, GIL/경험치증가 적용·그밖잠정명구분·비밀상품과가격공백보존·농구기브업자동종료호출확인·손님말투와후기세계분기·폭6. 필드6282=47.89%전투598튜토360획득215.'})
p['gold_games_review_94']={'batch':94,'read_slots':55,'direct_reviewed':52,'stats':c['stats'],'held':3,'ask_calls':13,'acquisition':17,'source_JP_hex_refs_current_event_all3':'same','official_raw_name_rows_read':8,'width_flags':6,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
p['acquisition_wording']+=' 94번 게임장1층의17개를 더해 手にいれた/手に入れた 계열215개. 손에 넣었다!!와 원래 느낌표 수를 유지.'
prep=json.loads((w/'gold-games-reading-plan-94.json').read_text('utf-8'));prep['GAMES_1.DAT']['source_current_full_read']=True;prep['GAMES_1.DAT']['published_batch']=94;prep['GAMES_2.DAT']['source_current_full_read']=True
(w/'gold-games-reading-plan-94.json').write_text(json.dumps(prep,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');p['gold_games_preparation_94']['maps']=prep
p['next']='게임장2층 GAMES_2의47슬롯 독해 결과를 번역하고 JET·JETIN1을 이어서 읽는다. 이후 곤가가부터 전체 여정·후기 분기·전투·내장 설명을 계속한다.'
p['next_evidence']='94번 직접52추가·필드6282=47.89%. 게임장2층47슬롯(43직접) 원문/current와 지도명0의 D1vsD2D3차이를 읽음, 아직미발행. JET38/34·JETIN1 28/25전문미독해. 네맵원본이벤트3판같음을추가확인. 전체목표active.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-94-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6282,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']))
