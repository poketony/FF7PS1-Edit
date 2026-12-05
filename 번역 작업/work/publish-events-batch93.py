from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-93-proposals.json').read_text('utf-8'));c=json.loads((w/'events-batch-93-checks.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'));a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'))
assert len(rows)==7 and c['stats']=={'edit':6,'keep':1}and c['unmapped_current_direct_glyphs']==0
assert a['translated_unique_ids']==6223 and len(p['outputs'])==92
intro='''# 별도 관람차의 짧은 풍경 반응 번역 검토 · 93

골드 소서 지도 목록을 다시 대조해 BWHLIN2의7개 참조를 추가 확인했다. 지도명1개와 티파·에어리스·유피의 짧은 반응6개다. 일본어·현재 한글·바이트·참조·원본 이벤트를 세 디스크에서 읽었고 모두 같다.7개를 원문과 다시 읽어6개 수정·1개 유지했다. 직접 ASK·획득·미참조 보류는 없고 모든 제안은 `apply: false`다.

92번의 데이트 본문과 별도로 있는 짧은 풍경 반응이다. 내부 제어에는 동료·관람 방향·영상·시간을 확인하는 명령과 복귀가 있다. 일반 관람 계열로 읽을 수 있으나, 이 맵으로 들어오는 전체 외부 경로는 아직 확정하지 못했다. 새로 발견한 정상 데이트 갈래나 전역 미사용 맵 중 하나로 단정하지 않고 모든 행에 이 점을 표시했다. 원본 근거는 `gondola-other-original-flow-93.json`이다.

티파의 見て、見て는 같은 짧은 부름을 두 번 유지하고, 에어리스의 감탄은92번에서 읽은 공식 굉장하다와 연결했다. 현대 `$C3230_MAIN_3300_0200_00_art`에는 앞의 わあ가 있고 이번 원작에는 촉음이 있는 すっごい가 있어 전체 엄격 일치라고 하지 않는다. 원문에 없는 우와나 느낌표를 더하지 않았다. 공식 원시 행은92번의169행 중 해당 행을 다시 확인했으며 신규169행을 또 읽었다고 세지 않는다.

유피의 편한 엄청난데는 원작의 거친 감탄에 맞아 유지하고, ひょ〜!는 안도의 한숨처럼 읽히는 휴 대신 들뜬 히야〜!로 제안했다. 구체적인 위험이나 안도의 이유는 추가하지 않았다. 실제 몸동작·음향의 인상은 사용자 검수에서 확인한다.

지도명0은92번 BWHLIN/0과 일본어·바이트·한국어가 모두 같다.4의 봐 봐도92번 티파/3과 같은 핵심 표현을 사용하면서 이번 실제 화자와 느낌표를 보존했다. 이름 삽입·줄·원래 공백·부호·물결표·숫자·원래 영어를 대조했다. 추가 창 경계 경고는 없지만 실제 인코딩·표시·외부 진입 경로의 검수가 끝났다는 뜻은 아니다. 원본·파이프라인·패치를 수정하지 않았고 ROM 빌드·게임 실행은 하지 않았다.
'''
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip(),'','## 별도 관람차 지도 · BWHLIN2.DAT','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
text='\n'.join(body)+'\n';name='93-별도-관람차의-짧은-풍경-반응.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'events-batch-93-intro.md').write_text(intro,encoding='utf-8');(w/'events-batch-93-review.md').write_text(text,encoding='utf-8')
a.update(translated_unique_ids=6230,percent=round(6230/13118*100,2),published_field_row_counter=6241,per_output_display_row_sum=6246);a['per_output'][name]=7;a['legacy_row_counter_note']='출력별 표시행 합계6246. 기존 누적6241은35번에서08번 재수록5행을 제외하며 고유ID6230과 구별한다.'
a['additional_map_external_entry_unconfirmed']={'BWHLIN2.DAT':[0,1,2,3,4,5,6]}
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'색인재대조BWHLIN2추가7원문/current전문독해·직접7(6수정1유지)JPhexrefs현재events3같음. 지도명1+세여성짧은풍경6·外전체진입미확정7명시·일반관람계열참고/전역unused새데이트단정않음. 92같은지도명rawKO일치·같은ほら보기표현·공식굉장하다92한행재참고·유피엄청난데유지/히야늘임·제어부호검증폭0. 필드6230=47.49%전투598튜토360획득198.'})
p['gondola_other_review_93']={'batch':93,'read_slots':7,'direct_reviewed':7,'stats':c['stats'],'source_JP_hex_refs_current_event_all3':'same','all7_reread':True,'held':0,'external_entry_confirmed':False,'map_name_same_JP_hex_KO_with92':True,'official_reference_reused_from92':'$C3230_MAIN_3300_0200_00_art','new_official_rows_read':0,'width_flags':0,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
prep=json.loads((w/'gold-games-reading-plan-94.json').read_text('utf-8'));p['gold_games_preparation_94']={'extracted_all3':True,'maps':prep,'source_JP_hex_refs_all3_same':True,'current_JETIN1_D2_D3_differ_ids':[4,7],'source_current_full_read':False,'new_coverage':0}
p['next']='남은 GAMES_1·GAMES_2·JET·JETIN1의 원문·현재 번역을 전문 독해하고 공식 용어·보상·선택지를 검토한다. 이후 곤가가부터 전체 주요 여정과 후기 분기·전투·내장 설명을 계속한다.'
p['next_evidence']='93번BWHLIN2의7직접추가·필드6230=47.49%. 外진입미확정별도명시. 다음게임·제트4맵168슬롯154직접을새3디스크스냅샷으로추출완료, 아직전문미독해. GAMES_1 55/52, GAMES_2 47/43, JET38/34, JETIN1 28/25. JPhexrefs3같음. 현재GAMES_2/0은D1vsD2D3차이, JETIN1/4·7은D1D2D3모두확인필요(D2D3도차이). 다른맵현재는3같음. work/gold-games-reading-plan-94.json. 전체목표미완·active유지.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-93-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6230,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']),'NEXT168_SLOTS154_REFS_UNREAD')
