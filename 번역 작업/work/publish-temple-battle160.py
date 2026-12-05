from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,copy,re
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def code(t):return '`'+(t or'').replace('\n','↵').replace('|',r'\|')+'`'
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');prev=L('events-batch-159-publication-checks.json');assert len(p['outputs'])==159 and p['unique_field_coverage']==a and a['translated_unique_ids']==9604 and a['battle_reviewed_rows']==817 and a['per_output_display_row_sum']==9620
assert sha256(Path('outputs',prev['new_output']).read_bytes()).hexdigest()==prev['output_sha256']and all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in prev['older_output_hashes'].items())
older={q['name']:sha256(Path('outputs',q['name']).read_bytes()).hexdigest()for q in p['outputs']};caches=copy.deepcopy(prev['source_cache_hashes_unchanged'])
for n in['temple-battle-source-evidence160.json','temple-battle-AI-evidence160.json','temple-battle-extraction160/scene-lines.jsonl','temple-battle-extraction160/summary.json']:caches[n]=sha256((w/n).read_bytes()).hexdigest()
for pat in['events-extraction-icicle-gast-disc*.json','icicle-gast-topology-disc*-162.json','icicle-gast-event-scripts-disc*-162.json']:
 for f in w.glob(pat):caches.setdefault(f.name,sha256(f.read_bytes()).hexdigest())
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())
rows=copy.deepcopy(L('parallel-160-temple-battle-suggestions.json'));held=L('parallel-160-temple-battle-held.json');c=L('parallel-160-temple-battle-checks.json');refs=L('parallel-160-temple-battle-official-references.json')
assert len(rows)==25 and len(held)==2 and c['stats']=={'enemy':6,'keep':16,'ability':19,'edit':9}and c['ordinary_ability_names_AI_called']==19 and c['selected_AI_93_message_count']==0
assert c['all3_source_scene_bytes_equal']and c['all3_selected_JP_hex_entityID_formations_equal']and c['all3_selected_current_text_and_hex_equal']and len(c['native_mapping_error_rows'])==4 and not c['fixed_slot_overflows']and len(refs)==3
key=lambda r:tuple(r.get(k)for k in['scene','kind','slot','actor','script'])
used=set()
for f in w.glob('*proposals*.json'):
 x=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(x,list):used|={key(r)for r in x if isinstance(r,dict)and'scene'in r}
assert not used&{key(r)for r in rows}and len({key(r)for r in rows+held})==27
for r in rows:
 assert r['text']and r['japanese']and r['japanese_hex']and not r['apply'];r['root_reviewed']=True
 assert len(set(r['current_by_disc'].values()))==len(set(r['current_hex_by_disc'].values()))==1
name='160-신전의-드래곤과-데몬즈-게이트-전투문구.md';dest=Path('outputs')/name;assert not dest.exists();text=(w/'parallel-160-temple-battle-review.md').read_text(encoding='utf-8-sig').rstrip()
text+='\n\n## 본체 대조와 행별 판단\n\n본체가 원문27좌표와 제안25개·AI 근거를 다시 읽어 검토했다. 내부 전진/후퇴2개는 화면 이름인지 미확인이라 보류를 유지한다. 원래 영어를 카타카나와 혼동하지 않았고 같은原作 공격의 앞선8개 표기와 맞췄다.\n\n| 장면/종류/슬롯 | ID·원문 이름 위치 | 제안 | 판단·확인 |\n|---|---|---|---|\n'
for r in rows:text+='| '+' | '.join([f"{r['scene']}/{r['kind']}/{r['slot']}",str(r['entity_id'])+' · '+str(r.get('source_name_offset_in_scene','')),code(r['text']),r['reason']+' · '+' · '.join(r['checks'])])+' |\n'
text+='\n## 공식 원시3행\n\n포이즈나는 같은 마법명이고 낙석2행은 일반 어휘다. 데몬즈 게이트의 일본어 이름은 스퀘어 에닉스 공식 리버스OST Disc7/2의 デモンズゲイト와 같다. [공식 OST](https://www.jp.square-enix.com/music/lineup/item/SQEX-11110-6.html)는 한국어 보스명을 입증하지 않으므로 잠정 표기를 공식 한국어로 승격하지 않았다.\n\n| 판본·파일·행ID | 일본어 | 정식 한국어 |\n|---|---|---|\n'
for q in refs:text+='| '+' | '.join([q['edition']+' · '+q['file']+' / '+code(q['id']),code(q['jp_text']),code(q['kr_text'])])+' |\n'
text+='\n\n전투 초안25개를 더해842개다. 필드 고유ID9604/13118개(73.21%)·튜토리얼360개·획득문구337개는 유지한다. 다섯 직접 진형 밖의 신전 랜덤조우632~643과 세계지도 유피 첫 조우는 이번에 번역 완료로 세지 않았다. 미추출85개 필드·UI와 남은 모든 구간 번역은 미완료다. 제단37개·아이시클 로지202개를 병렬로 번역 중이며 모든 구간과 최종 대조가 끝난 뒤 지휘자 채팅에 완료 보고한다. 원본·패치·ROM 빌드·게임 실행은 하지 않았다.\n'
assert p['completion_report_request']==L('completion-report-request.json')and not p['completion_report_request']['sent']
a['battle_reviewed_rows']=842;a['per_output'][name]=0;p['outputs'].append({'name':name,'description':'신전실제5직접진형644/645/648/649/652·3장면27좌표독해.적6·기술19신규25(수정9유지16),전진/후퇴내부2보류.AI19호출/문자열0.공식포이즈나1/낙석어휘2·OSTJP보스명직접/보스KR잠정.기존8표기일치.21고정명32내·즈/헥4자동매핑미결.전투842·필드9604=73.21%유지.'});p['unique_field_coverage']=copy.deepcopy(a)
p['temple_battle_review_160']={'new':25,'held':2,'battle_total_after':842,'field_unique_unchanged':9604,'stats':c['stats'],'full_history_clone':True,'root_full_original_and_KO_read':True,'source':'work/temple-battle-source-evidence160.json','AI':'work/temple-battle-AI-evidence160.json','checks':'work/parallel-160-temple-battle-checks.json','output':str(dest),'native_mapping_unresolved_coordinates':4,'same_prior_attack_spellings_checked':8,'runtime_checked':False,'no_build_or_execution':True}
p['outstanding_checks'].append('160전투25초안·전진/후퇴534/535内部2보류. 즈/헥자동매핑4좌표미결(실제글자부재주장아님),21이름32byte내.보스/일부기술KR직접공식근거미확인잠정.신전랜덤632~643별도미번역·세계유피첫조우진형미확인.실기·인코딩미검수.')
p['next']='물의제단37(161)·아이시클마을83(162)·가스트기록/여관119(163)분신초안재독/발행.대빙하와가이아절벽/북쪽대공동·후기전구간·미추출필드85·전투/UI계속.전체최종대조후지휘자완료보고.';p['next_evidence']='160발행:출력160·필드9604/13118=73.21%·전투842·튜토360·획득337.도시권283직접초안.제단37/설원마을83/기록119서로겹침없이3분신진행.전체미완료/완료보고미전송.'
dest.write_text(text,encoding='utf8');(w/'events-batch-160-review.md').write_text(text,encoding='utf8');save('temple-battle-proposals-160.json',rows);save('temple-battle-held-160.json',held);save('event-translation-progress.json',p);save('translation-progress-audit.json',a)
assert all(sha256(Path('outputs',n).read_bytes()).hexdigest()==h for n,h in older.items())and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in caches.items())and sum(a['per_output'].values())==9620
save('events-batch-160-publication-checks.json',{'new_output':name,'output_sha256':sha256(dest.read_bytes()).hexdigest(),'older_output_hashes':older,'source_cache_hashes_unchanged':caches,'new_field_coverage':0,'unique_field_coverage':9604,'percent':73.21,'field_legacy_counter':9615,'per_output_display_row_sum':9620,'new_battle_coverage':25,'battle_total_after':842,'acquisition_total_after':337,'internal_movement_held':2,'completion_report_request_preserved':copy.deepcopy(p['completion_report_request']),'runtime_checked':False,'no_build_or_execution':True})
print('160발행:전투+25→842,内部2보류.필드9604=73.21%유지.기존159문서/캐시불변.')
