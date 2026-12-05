from pathlib import Path
import json,copy,hashlib,re
w=Path('work');rows=json.loads((w/'events-batch-95-proposals.json').read_text('utf-8'));held=json.loads((w/'events-batch-95-held.json').read_text('utf-8'));c=json.loads((w/'events-batch-95-checks.json').read_text('utf-8'));p=json.loads((w/'event-translation-progress.json').read_text('utf-8'));a=json.loads((w/'translation-progress-audit.json').read_text('utf-8'))
assert len(rows)==43 and c['stats']=={'edit':31,'ask':14,'keep':12}and c['unmapped_current_direct_glyphs']==0
assert a['translated_unique_ids']==6282 and len(p['outputs'])==94
intro=(w/'events-batch-95-intro.md').read_text('utf-8')
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
body=[intro.rstrip(),'','## 게임장 2층 · GAMES_2.DAT','','| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |','|---|---|---|---|---|---|']
for r in rows:
 loc=' · '.join(q['opcode']+' '+q['script_offset']for q in r['original_references']);ck=code(' '.join(r['controls']))if r['controls']else'—'
 if r['checks']:ck+=' · '+' '.join(r['checks'])
 body.append('| '+' | '.join([f"**{r['string_id']}** · {loc}",code(r['japanese']),code(r['current']),code(r['text']),r['reason'],ck])+' |')
body+=['','## 직접 참조가 없어 적용을 보류한 슬롯','','| ID | 일본어 | 현재 한글 | 판단 |','|---|---|---|---|']
for r in held:body.append('| '+' | '.join([str(r['string_id']),code(r['japanese']),code(r['current']),r['reason']])+' |')
text='\n'.join(body)+'\n';name='95-게임장-2층의-기기와-손님.md';dest=Path('outputs')/name;assert not dest.exists();dest.write_text(text,encoding='utf-8');(w/'events-batch-95-intro.md').write_text(intro,encoding='utf-8');(w/'events-batch-95-review.md').write_text(text,encoding='utf-8')
a.update(translated_unique_ids=6325,percent=round(6325/13118*100,2),published_field_row_counter=6336,per_output_display_row_sum=6341);a['per_output'][name]=43;a['legacy_row_counter_note']='출력별 표시행 합계6341. 기존 누적6336은35번에서08번 재수록5행을 제외하며 고유ID6325와 구별한다.'
p['unique_field_coverage']=copy.deepcopy(a);p['outputs'].append({'name':name,'description':'GAMES_2 47슬롯전문·직접43(31수정12유지)보류4·ASK14·획득10·현행지도명0공백D1vsD2D3차이. 공식100원시행참고/모그맥락68·전각３Ｄ실제이름확인·모그하우스직접회상·전체화맛인용구별·실제보상4일본어KERNEL3판대조·크리스털뱅글지급대상확인/필드원문표기차보존. R1복원·잠수상하원작조작·미션오자·티파/Cid말투·94공통2바이트KO쌍·개행/장음복원·폭10. 필드6325=48.22%전투598튜토360획득225.'})
p['gold_games_review_95']={'batch':95,'read_slots':47,'direct_reviewed':43,'stats':c['stats'],'held':4,'ask_calls':14,'acquisition':10,'source_JP_hex_refs_event_all3':'same','current_variant_ids':[0],'official_raw_rows_consulted':100,'mog_context_raw_rows':68,'kernel_original_reward_names_read_all3':4,'width_flags':10,'proposed_glyph_encoding_checked':False,'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'no_build_or_execution':True}
p['acquisition_wording']+=' 95번 게임장2층의10개를 더해 手にいれた/手に入れた 계열225개. 원래 느낌표 개수 유지.'
prep=json.loads((w/'gold-games-reading-plan-94.json').read_text('utf-8'));prep['GAMES_2.DAT']['published_batch']=95;(w/'gold-games-reading-plan-94.json').write_text(json.dumps(prep,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');p['gold_games_preparation_94']['maps']=prep
p['next']='JET·JETIN1의 원문·현재를 전문 독해하고 슈팅 시설·상품을 번역한다. 원작 내장 미니게임 본문도 이어서 확인한 뒤 곤가가부터 전체 여정·후기 분기·전투·내장 설명을 계속한다.'
p['next_evidence']='95번 직접43추가·필드6325=48.22%. 남은제트시설 JET38슬롯34직접·JETIN1 28/25은아직전문미독해. 네맵원본이벤트3판동일. JETIN1/4·7의현행은세디스크모두다르게읽어야함. 전체목표active.'
for fn,obj in [('event-translation-progress.json',p),('translation-progress-audit.json',a)]: (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert dest.read_bytes()==(w/'events-batch-95-review.md').read_bytes()and p['unique_field_coverage']==a
print('PUBLISHED',name,'FIELD',6325,'PERCENT',a['percent'],'OUTPUTS',len(p['outputs']))
