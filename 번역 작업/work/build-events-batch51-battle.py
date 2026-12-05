from pathlib import Path
from collections import Counter
import json,re
from hashlib import sha256
w=Path('work')
rows=[json.loads(line) for line in (w/'junon-crew-battle/scene-lines.jsonl').read_text(encoding='utf-8').splitlines()]
proposals={
'神羅潜水兵':('신라 잠수병','신라 소속 잠수 병사의 의미와 현행 표기를 유지하고 띄어쓰기 정리. 같은 적 이름 전체의 관련작 공식 한국어는 미확인.'),
'隊長':('대장','이름 표시 隊長는 대장. 상대를 부르는 대장님과 구별. 현행 유지.'),
'マシンガン':('머신건','Remake Resident/$bt_AirBuster_Machinegun07·$bt_CorneoLackey_BayonetMG·$bt_Heli_Machinegun·$bt_SecuritySoldier_Shot에서 같은 일본어 이름의 정식 한국어가 머신건. 현행 유지.'),
'手榴弾':('수류탄','Remake Resident/$item_grenade의 手榴弾→수류탄. 같은 원작 전투라는 주장이 아닌 물건·단어의 공식 표기 참고. 현행 유지.'),
'「行くであります!」':('「갑니다!」','공격에 나서는 병사의 공손한 신호. 어색한 지말임다 대신 자연스러운 군인 존대로. 원작 느낌표1개 유지.'),
'「隊長……もうだめであります!」':('「대장님……더는 못 버티겠습니다!」','대장에게 한계를 보고하는 병사. 앞선 대장님 호칭과 존대를 잇고 쓰러지는 순간의 말로. 원작 ……와! 보존.'),
'「またスペシャルポーズが……」':('「아직 스페셜 포즈가……」','적용 보류 후보. 원문은 また이며 まだ의 오자로 읽는 번역적 교정안. SUBIN_1B/3의 실전에서 한 번도 해 보지 못했다는 후회를 근거로 한 판단. 문자 그대로의 대안은 「또 스페셜 포즈가……」. が의 미완형과…… 보존.'),
'隊長「見本を見せちゃる」':('대장「시범을 보여 주마」','見本은 훈련 때 보여 주던 시범. 단순 실력으로 넓히지 않고48번 시범을 보이겠습니다와 연결. 원작에 없는!를 제거.'),
'隊長「んが〜〜〜、やられたぁ」':('대장「으아〜〜〜, 당했다아」','의기양양하던 대장이 늘여 외치는 패배의 소리. 원작 〜3개·쉼표·ぁ의 끝 늘임을 살림. ASCII ~2개를 원문 늘임으로 복원.'),
}
intro=(w/'events-batch-51-intro.md').read_text(encoding='utf-8').rstrip()
key=lambda r:tuple(r[k] for k in ('scene','kind','slot','actor','script'))
other={key(r):r for r in rows if 2 in r['discs']}
lines=[];manifest=[];stats=Counter();excluded=[];held=[]
for r in rows:
 if 1 not in r['discs']:continue
 k=key(r);q=other[k]
 for x in ('japanese','japanese_hex','korean','patched_hex'):assert r[x]==q[x],(k,x)
 if r['scene']==190 and r['kind']=='enemy_message':
  excluded.append({**r,'exclusion_reason':'AI gate requires786; selected formation763 cannot enter message branch.'});continue
 jp=r['japanese'];ko,note=proposals[jp]
 actual=[786] if r['kind']=='enemy_message' else r['formations']
 assert set(actual).issubset({763,784,785,786})
 punc=lambda t:re.findall(r'[「」『』【】!?…,().&/:〜]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.'))
 assert punc(jp)==punc(ko),(k,punc(jp),punc(ko))
 assert re.findall(r'\{[^{}]*\}|\n|[A-Za-z0-9]+',jp)==re.findall(r'\{[^{}]*\}|\n|[A-Za-z0-9]+',ko),(k,'controls/Latin/numbers')
 isheld=jp=='「またスペシャルポーズが……」'
 loc=f"{r['scene']} · {r['kind']}/{r['slot']} · ID{r['entity_id']}"+(f" · actor{r['actor']}/script{r['script']}" if r['actor'] is not None else '')
 code=lambda t:chr(96)+t+chr(96)
 lines.append('| '+' | '.join([loc,','.join(map(str,actual)),code(jp),code(r['korean']),code(ko)+(' **적용 보류**' if isheld else ''),note])+' |')
 rec={**r,'effective_formations':actual,'text':'' if isheld else ko,'proposal':ko,'rationale':note,'review_status':'held_source_mata_vs_mada' if isheld else 'draft'}
 if isheld:rec['literal_alternative']='「또 스페셜 포즈가……」';held.append(k)
 manifest.append(rec);stats[r['kind']]+=1;stats['held' if isheld else 'keep' if ko==r['korean'] else 'edit']+=1
assert len(manifest)==12 and len(excluded)==3 and len(held)==1
assert dict((k,stats[k]) for k in ('enemy','ability','enemy_message'))=={'enemy':3,'ability':4,'enemy_message':5}
assert (stats['keep'],stats['edit'],stats['held'])==(5,6,1)
for jp in ('神羅潜水兵','マシンガン','手榴弾'):assert len({r['proposal'] for r in manifest if r['japanese']==jp})==1
body='| 장면 · 종류/슬롯 · 내부 ID · AI 위치 | 실제 대상 진형 | 일본어 | 현재 한글 | 번역안 | 판단 근거·확인 |\n|---|---|---|---|---|---|\n'+'\n'.join(lines)
excluded_text='## 선택 진형에서 출력되지 않는 저장 메시지3개\n\n장면190/actor1의 script1·3에도 같은 메시지3개가 저장돼 있다. 조건이 진형786을 요구하므로 엘리베이터763의 번역 대상으로 중복 집계하지 않았다. 아래는 저장 위치 확인이며 별도 적용안을 만들지 않는다. 실제 사용 자리는 위의 장면196/진형786이다.\n\n| 장면·슬롯·AI | 일본어 | 제외 근거 |\n|---|---|---|\n'
for r in excluded:excluded_text+='| '+str(r['scene'])+'/'+str(r['slot'])+' · actor'+str(r['actor'])+'/script'+str(r['script'])+' | '+code(r['japanese'])+' | 0x2140==0x0312 조건,763에서는 미충족 |\n'
footer=(w/'events-batch-51-outro.md').read_text(encoding='utf-8').rstrip()
result=intro+'\n\n'+body+'\n\n'+excluded_text+'\n'+footer+'\n'
(w/'events-batch-51-battle.md').write_text(result,encoding='utf-8')
(w/'junon-crew-battle-proposals.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(w/'junon-crew-battle-excluded.json').write_text(json.dumps(excluded,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
verification={'count':12,'stats':dict(stats),'formations':[763,784,785,786],'effective_ai_message_formations':[786],'excluded_storage_message_rows':3,'held_keys':held,'same_selected_source_and_current_across_discs':True,'signature_terms':['대장님','시범','스페셜 포즈'],'source_typo_inference':'rawまた7D5F;proposed아직heldasinterpretiveemendationtoまだ;literal또retained','sha256':sha256(result.encode()).hexdigest(),'no_rom_build_or_game_run':True}
(w/'events-batch-51-battle-checks.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('BATTLE',len(manifest),dict(stats),'EXCLUDED',len(excluded),'HELD',held)
