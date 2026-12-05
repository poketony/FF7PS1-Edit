from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
from struct import unpack_from
import json,re,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from common import scene_data
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import native_fonts
from text import kernel,scene
w=Path('work');prefix='parallel-150-wutai-battle-'
load=lambda n:json.loads((w/(prefix+n)).read_text(encoding='utf-8-sig'))
def dump(n,o):(w/(prefix+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
proof=load('AI-evidence.json');source=load('source-evidence.json');refs=load('term-candidates.json');partial=load('partial-candidates.json')
choices={
'ラプス':('라프스','provisional_name','147 필드에서 사용한 잠정 이름과 현행을 유지. アプス(아프스)와 다른 원시 이름이며 동일 적/파생 적이라는 해석을 정식 한국어 ラプス 표기의 증거로 삼지 않음.'),
'ウイングカット':('윙 컷','provisional_ability','ウイング=wing, カット=cut를 살려 윙 컷. 현행 윈드 커터는 wind/cutter로 원문의 두 구성 요소와 다름. 같은 대상·기술의 정식 한국어 전체 명칭은 미확인.'),
'サソリの尾':('전갈의 꼬리','generic','원문의 の를 살린 자연스러운 명칭. Remake 초반 스콜피온 센티널 전투에서 サソリの尾→전갈의 꼬리라는 어휘를 직접 확인했으나 라프스의 이 공격과는 다른 대상·사건.'),
'エアロガ':('에어로가','official_magic','Remake $M_MAG_007_atk003의 같은 마법명 전문이 원시 일본어와 일치. 정식 에어로가 채택.'),
'親衛隊員':('친위대원','generic','같은 원작 적 ID173의 앞선 코렐 전투 초안과 현행을 유지. 원문의 직책이며 해병대원 등 다른 병종으로 바꾸지 않음. 같은 적의 정식 한국어 이름 직접 근거는 미확인.'),
'ゴーリキー':('고리키','provisional_name','탑 필드와 이름을 통일하고 현행 고리키-의 장음 대시를 제거. 실제 인물을 모티브로 삼았다는 추정은 공식 이름 근거로 삼지 않음. 같은 캐릭터 정식 한국어 직접 근거 미확인.'),
'マシンガン':('머신건','official_vocabulary','Remake 경비병 $bt_SecuritySoldier_Shot 등의 동일 원시 기술명 어휘와 앞선 같은 원작 공격 ID272 초안 유지. 현대판의 다른 적과 동일 공격 개체라는 뜻은 아님.'),
'グレネード':('그레네이드','official_vocabulary','Remake 에어 버스터 $bt_AirBuster_Grenade04의 동일 원시 이름 어휘 및 앞선 원작 공격 ID472 초안 유지. 手榴弾 아이템명 수류탄과 구분. 동일 적의 재현으로 단정하지 않음.'),
'スモーク弾':('연막탄','generic','앞선 같은 원작 공격 ID471·일본어·바이트의 연막탄과 통일. smoke는 smog와 달라 현행 스모그 탄을 교정. 정식 동일 기술 근거가 아니라 원문 의미 번역.'),
'タイブキック':('다이브 킥','provisional_ability','현행 다이브 킥 유지. 원시 일본어는 ダイブ가 아니라 タイブ이며, 글자 차이를 지우지 않음. 킥 동작을 가리키는 현재 읽기와 원작 전투 문맥에 따른 잠정안. 현대판 티파 기술명과 직접 대응한다는 근거는 없음.'),
'バリア':('배리어','official_magic','Remake $M_MAG_011_heal001 및 마테리아 $CF_Materia_Buff_Barrier의 같은 마법 이름 전문 배리어. 앞선 같은 원작 공격 ID15 초안과 통일.'),
'グラビラ':('그라비라','provisional_magic','グラビラ의 음역. 그라비데/그라비가와 단계 이름을 구별. 두 공식 CSV에서 이 전체 이름은 찾지 못했고 관련 작품 공식 한국어 직접 자료는 아직 확보하지 못해 잠정으로 표시.'),
'リフレク':('리플렉','official_magic','Remake 적 마법 $bt_Eligor_Reflect01/$bt_DGZako_Reflect 등에 원시 일본어 전문 일치하는 정식 리플렉. 현재 철자도 유지.'),
'リジェネ':('리제네','official_magic','Remake $M_MAG_001_heal003의 같은 마법명 전문 일치. 정식 리제네 채택.'),
'シェイク':('셰이크','provisional_name','탑 필드의 잠정 이름 셰이크와 통일. 현행 쉐이크를 교정. 같은 캐릭터의 정식 한국어 이름 직접 근거 미확인.'),
'チェホフ':('체호프','provisional_name','탑 필드의 잠정 이름 체호프와 통일. 현행 체호우를 교정. 실제 작가 이름을 연상시키는 사실은 정식 캐릭터명 근거로 취급하지 않음.'),
'スタニフ':('스타니프','provisional_name','탑 필드와 현행 스타니프 유지. 영어판 Staniv 등의 철자를 새 정식 한국어 근거로 삼지 않음. 같은 캐릭터 정식 한국어 직접 자료 미확인.'),
'クチバシ':('부리','generic','앞선 같은 일본어 기술명의 부리와 현행을 유지. 공격 동작의 신체 부위라는 간결한 명칭이며 특정 적의 공식 동일 기술명이라고 주장하지 않음.'),
'怒髪天ボンバー':('분노 대폭발','provisional_ability','怒髪天의 격노와 ボンバー의 폭발 이미지를 전하는 자연스러운 현행 유지. 탑 필드의 鉄鎖와 이 기술은 원문도 역할도 달라 합치지 않음. 같은 대상의 정식 전체 기술명 미확인.'),
'吸収':('흡수','generic','같은 원작 기술 ID583·일본어·바이트의 앞선 흡수와 현행 유지. Remake $menu_Libra_0004_0005와 $status_0008_0006은 분석/상태 화면의 흡수 항목이며 체호프의 동일 공격 근거가 아닌 일반 어휘 참고.'),
'にらみ':('노려보기','generic','같은 원작 기술 ID584·일본어·바이트의 앞선 노려보기와 현행 유지. 눈으로 노려보는 동작을 살리고 이름에 마비 등 효과 설명은 덧붙이지 않음.'),
'鉄球':('철구','generic','같은 원작 기술 ID443의 앞선 철구와 현행 유지. Remake $en_SmogFact_Subspecies_IronBall의 다른 적 장비/부분 이름 철구는 어휘 참고이며 스타니프의 동일 공격 공식명이라는 근거로 승격하지 않음.'),
'鉄撃震':('철격진','provisional_ability','같은 원작 기술 ID588·일본어·바이트의 앞선 철격진과 현행 유지. 鉄撃震 조합명의 한자음을 살리되 탑 필드 구호와 같은 부분어가 있다는 이유로 전체 공식명이라 하지 않음.'),
'雄叫び':('포효','generic','같은 원작 기술 ID589의 앞선 포효와 현행 유지. 큰 울음이라는 전투 문맥. Remake 와이머의 지하 포효 언급은 어휘 참고이며 이 기술의 직접 공식명은 아님. Rebirth 경기장 관객의 歓喜の雄叫び는 환호성이므로 이 기술에 옮기지 않음.'),
'ゴドー':('고도','official_character','Remake 소논의 $ev_pslm7_0510_0080_snn_0 등에서 ゴドー様→고도 님을 직접 확인. 동일 인물의 이름 부분 고도를 채택하며 대사의 전체 일치나 현대판 정치 상황을 원작 전투에 이식하지 않음.'),
'ケアルラ':('케알라','official_magic','Remake $M_MAG_001_heal002의 같은 마법 이름 전문과 앞선 같은 원작 공격 ID1 초안 유지.'),
'スリプル':('슬리플','official_magic','Remake $M_MAG_009_atk001의 같은 마법명 전문 일치. 정식 슬리플 및 현행 유지.'),
'ミニマム':('미니멈','provisional_magic','ミニマム 음역. 두 공식 CSV에 이 전체 이름은 없고 관련 작품의 공식 한국어 직접 자료를 확보하지 못했으므로 잠정. 작아지는 효과를 이름에 새 설명으로 덧붙이지 않음.'),
'ビーストソード':('비스트 소드','provisional_ability','원문의 beast/sword 구성과 자연스러운 현행 유지. 같은 대상·기술의 정식 한국어 전체 이름은 미확인.'),
'トライン':('트라인','provisional_ability','앞선 같은 원작 공격 ID86·일본어·바이트의 트라인과 통일. 원시 이름을 음역하며 세 갈래 같은 추정 어원을 설정으로 단정하지 않음. 같은 공식 한국어 전문 직접 근거 미확인.'),
'バイオラ':('바이오라','official_magic','Remake $M_MAG_008_atk002의 동일 마법명 전문 및 앞선 같은 원작 공격 ID40 초안과 통일.'),
'グラビガ':('그라비가','official_magic','Remake $bt_Deenglow_Gravity의 동일 마법 이름 전문 그라비가를 채택. 현대판 적과 고도의 행동 패턴이 같다고 주장하지 않음.'),
'ドレイン':('드레인','provisional_magic','앞선 같은 원작 공격 ID333·일본어·바이트 및 현행 드레인 유지. Remake ライフドレイン→라이프 드레인은 구성 어휘 참고일 뿐 독립 ドレイン 기술명 전체의 공식 출전은 아님.')}
held_ids={602,603,605,606,607,608}
rows=[json.loads(l)for l in(w/(prefix+'extraction/scene-lines.jsonl')).read_text(encoding='utf8').splitlines()];groups=defaultdict(list);fields=['scene','kind','slot','actor','script'];key=lambda r:tuple(r.get(k)for k in fields)
for r in rows:groups[key(r)].append(r)
usage={};dynamic=[];message_count=0
for sn,info in proof['scenes'].items():
 used=defaultdict(list)
 for bank in ['scripts','formation_scripts']:
  for sc in info[bank]:
   message_count+=sc['message_93_count'];ins=sc['instructions']; seq=list(ins.items())
   for c in sc['calls_92']:
    q=c['immediate_last_two_pushes'];loc={'bank':bank,'entries':sc['entries'],'at_in_bank':c['at'],'offset_in_scene':c['offset_in_scene'],'action_mode':32,'runtime_display_verified':False}
    if q is not None:
     assert q['mode']==32,(sn,c);used[q['value']].append({**loc,'immediate_attack_ID':q['value']})
    else:
     assert sn=='157' and sc['entries']==[[0,1]] and c['at']in ['0x0432','0x0451']; reg='0x00c0'if c['at']=='0x0432'else'0x00e0'; rawaddr='12 C0 00'if reg=='0x00c0'else'12 E0 00';writes=[]
     for i,(at,b)in enumerate(seq[:-2]):
      if b==rawaddr:
       valat,val=seq[i+1];endat,end=seq[i+2];assert val[:2] in ['60','61','62'] and end=='90'
       v=int.from_bytes(bytes.fromhex(val)[1:],'little');writes.append({'address_push_at':at,'value_push_at':valat,'store_at':endat,'value':v,'raw_instructions':[b,val,end]})
     values=sorted({a['value']for a in writes});assert values==([602,603,605,606,607,608]if reg=='0x00c0'else[9,11,40,44,86,333,604]),values
     expected={'0x042d':'60 20','0x042f':'02 C0 00','0x0432':'92'}if reg=='0x00c0'else{'0x044c':'60 20','0x044e':'02 E0 00','0x0451':'92'}
     assert all(ins[a]==b for a,b in expected.items());d={**loc,'dynamic_local_register':reg,'possible_assigned_values':values,'source_register_writes':writes,'call_instructions':expected,'analysis_limit':'정적 레지스터 대입 후보와 호출을 대조. 분기의 실제 도달과 화면 표시는 미검증.'};dynamic.append(d)
     for v in values:used[v].append(d)
 usage[int(sn)]=dict(used)
assert message_count==0
font=read_glyph_source(dialogue_source(p));codes_by_disc={};fontproof=[];jp_scenes=None
for d in [1,2,3]:
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as j,image_path(p.parent/'OriginalROM',d).open('rb')as k:
  jd=Disc(j);jp=jd.file('INIT','WINDOW.BIN')[1];base=Disc(k).file('INIT','WINDOW.BIN')[1];cur=PatchedDisc(k,(p.parent/RELEASE/f'FF7-Korean-Revision-Disc{d}.ppf').read_bytes()).file('INIT','WINDOW.BIN')[1]
  if d==1:jp_scenes=scene_data.archive(jd.file('BATTLE','SCENE.BIN')[1])[2]
  bc,_=scene.battle_codes(base,jp,font);cc,_=scene.battle_codes(cur,jp,font)
  def tiles(raw):
   widths,banks=native_fonts(raw);res={};at=0
   for bank,count,img in banks:
    for i in range(count):
     token=bytes([i])if bank=='base'else bytes.fromhex(bank)+bytes([i]);x=i%21*12;y=i//21*12;res[token]=(img.crop((x,y,x+12,y+12)).tobytes(),widths[at+i])
    at+=count
   return res
  bt=tiles(base);ct=tiles(cur);changed=[v for v in bt if bt[v]!=ct[v]];inherit={}
  for char,raw in bc.items():
   if char not in cc and bt[raw]==ct[raw]:cc[char]=raw;inherit[char]=raw.hex().upper()
  assert [v.hex()for v in changed]==['3d','dd','df','fdc8','fdcb'];assert '('not in cc and bc['(']==b'\xdf';cc['(']=b'\xdf'
  codes_by_disc[d]=cc;fontproof.append({'disc':d,'current_window_sha256':sha256(cur).hexdigest(),'base_window_sha256':sha256(base).hexdigest(),'jp_window_sha256':sha256(jp).hexdigest(),'unchanged_bitmap_width_inherited_mapping':inherit,'changed_slots':[v.hex().upper()for v in changed],'visually_checked_slot_image':'work/nibel-battle-font-slots-129.png','changed_slot_visual_reading':{'DD':'「','DF':'('},'runtime_checked':False})
suggestions=[];held=[];capacity=[];variant_locations=[];stats=Counter();previous=[]
for loc,rs in groups.items():
 for f in ['japanese','japanese_hex','entity_id','formations','status']:assert all(r[f]==rs[0][f]for r in rs),(loc,f)
 r=dict(rs[0]);r['discs']=sorted({d for q in rs for d in q['discs']});assert r['discs']==[1,2,3]
 r.update(apply=False,current_basis_disc=1,current_by_disc={str(d):q['korean']for q in rs for d in q['discs']},current_hex_by_disc={str(d):q['patched_hex']for q in rs for d in q['discs']},same_source_hex_formations_all3=True)
 assert len(set(r['current_by_disc'].values()))==len(set(r['current_hex_by_disc'].values()))==1
 if r['kind']=='enemy':
  owners=[{'actor':e['actor'],'enemy_id':e['entity_id']}for e in proof['scenes'][str(r['scene'])]['enemy_records']if e['entity_id']==r['entity_id']];calls=[]
 else:
  owners=[{'actor':e['actor'],'enemy_id':e['entity_id']}for e in proof['scenes'][str(r['scene'])]['enemy_records']if r['entity_id']in e['stored_attack_ids']];calls=usage[r['scene']].get(r['entity_id'],[]);assert calls,loc
 r['source_usage_evidence']={'selected_formations':r['formations'],'owners':owners,'AI_calls':calls,'runtime_display_verified':False,'target_resolution':'AI의 target mask(0x2070) 식은 AI-evidence의 해당 script 전체에 저장. 표시명과 실제 전투 표적은 실기 미확인.'}
 r['source_name_offset_in_scene']=hex((0x298+r['slot']*0xb8)if r['kind']=='enemy'else(0x880+r['slot']*0x20))
 if r['kind']=='ability':
  at=0x4c0+r['slot']*28;r['source_attack_record']={'offset':hex(at),'raw_28_bytes':jp_scenes[r['scene']][at:at+28].hex(' ').upper(),'display_name_flag_interpretation':'미확정. AI 호출이 확인되어도 이름이 화면에 표시된다는 뜻은 아님.'}
 if r['entity_id']in held_ids and r['kind']=='ability':
  r.update(text='',candidate_text=None,new_coverage=False,evidence_level='internal_transition_label_unresolved',review_status='held_runtime_name_and_zuru_meaning_unverified',reason='고도의 상태 전환용 ID. 원본 AI의 local0x00c0 경유 호출 또는 반격 직접 호출은 확인됨. 화면에 나타나는 기술명인지 미확인이고 ずる의 명명 의도를 직접 확인하지 못했으므로 번역 확정·일반 전투문구 집계에서 제외.',checks=['AI 원문 호출과 실제 화면 이름 표시를 구별.','人間/獣/ずる 내부 상태 라벨의 노출 및 번역 필요성을 사용자가 실기에서 확인.'],official_reference_rows=[]);held.append(r);continue
 ko,level,reason=choices[r['japanese']];r.update(text=ko,reason=reason,evidence_level=level,review_status='draft_'+level,new_coverage=True,checks=['원본 BATLE/AI 정적 읽기 검증만 완료. 실제 이름 노출과 화면 폭은 실기 미검수.'],official_reference_rows=[])
 for q in refs['exact_term_rows']:
  if q['jp_text']==r['japanese']:
   scope='같은 마법의 정식 이름 전문. 다른 적의 AI/사건 대응은 주장하지 않음.'if level=='official_magic'else('분석/상태 메뉴의 일반 어휘. 체호프 동일 기술 근거가 아님.'if r['japanese']=='吸収'else('다른 적의 무기/부분 이름. 스타니프 동일 기술 근거가 아님.'if r['japanese']=='鉄球'else'다른 대상의 같은 원시 이름 어휘. 동일 적/사건/기술 재현의 근거가 아님.'))
   r['official_reference_rows'].append({**q,'exact_full_Japanese_text':True,'same_original_event_utterance':False,'same_named_magic':level=='official_magic','scope':scope})
 for q in partial:
  wanted=(r['japanese']=='ゴドー'and 'ゴドー'in q['matched_terms'])or(r['japanese']=='サソリの尾'and 'サソリの尾'in q['matched_terms'])or(r['japanese']=='ドレイン'and q['id']=='$bt_BrainPod_DrainHP')or(r['japanese']=='雄叫び'and q['id']=='$tk_slu5a_80_0903_0030_ald_0')
  if wanted:r['official_reference_rows'].append({**q,'exact_full_Japanese_text':False,'same_original_event_utterance':False,'same_character_name':r['japanese']=='ゴドー','scope':'동일 인물명의 부분 표기 근거. 전체 대사 인용이 아님.'if r['japanese']=='ゴドー'else'다른 대상·장면의 구성 어휘만 참고. 전체 기술명이나 동일 사건의 공식 번역이 아님.'})
 assert not re.findall(r'\{[^}]+\}|[A-Za-z]+|[0-9]+|[!?「」]',r['japanese'])
 c={'scene':r['scene'],'kind':r['kind'],'slot':r['slot'],'entity_id':r['entity_id'],'text':ko,'by_disc':{}}
 for d,codes in codes_by_disc.items():
  try:
   n=len(scene.encode(ko,bytes.fromhex(r['japanese_hex']),codes,str(loc)));c['by_disc'][str(d)]={'encoded_name_bytes':n,'slot_bytes_with_terminator':32,'fits_fixed_slot_with_terminator':n+1<=32};assert n+1<=32
  except ValueError as e:c['by_disc'][str(d)]={'error':str(e)}
 capacity.append(c)
 if any('error'in z for z in c['by_disc'].values()):r['checks'].append('현재 네이티브 글리프 자동 매핑 미확인. checks의 원문 오류 확인 필요.');r['review_status']+='__needs_glyph_mapping'
 suggestions.append(r);stats[r['kind']]+=1;stats['keep'if ko==r['korean']else'edit']+=1
assert len(groups)==39 and len(suggestions)==33 and len(held)==6 and stats['enemy']==7 and stats['ability']==26
newkeys={key(r)for r in suggestions}
for f in w.glob('*proposals*.json'):
 try:old=json.loads(f.read_text(encoding='utf-8-sig'))
 except (ValueError,OSError):continue
 if not isinstance(old,list):continue
 assert not newkeys&{key(r)for r in old if isinstance(r,dict)},f.name
 for q in old:
  if not isinstance(q,dict)or q.get('scene')is None:continue
  for r in suggestions:
   if all(q.get(k)==r[k]for k in ['kind','entity_id','japanese','japanese_hex']):
    assert q.get('text')==r['text'],(f.name,q,r);previous.append({'file':f.name,'prior_scene':q['scene'],'new_scene':r['scene'],'kind':r['kind'],'entity_id':r['entity_id'],'japanese':r['japanese'],'text':r['text'],'raw_hex_same':True})
excluded=[]
for sn in sorted(map(int,proof['scenes'])):
 selected=set(proof['scenes'][str(sn)]['selected_enemy_ids']);allowed=set(usage[sn]);allnames=scene.lines(jp_scenes[sn])
 for loc,x in allnames.items():
  if loc[0]not in ['enemy','ability']or x.entity_id in [None,65535]:continue
  if loc[0]=='enemy'and x.entity_id in selected or loc[0]=='ability'and x.entity_id in allowed:continue
  name=kernel.original_text(x.display_entry())
  if not name:continue
  excluded.append({'scene':sn,'kind':loc[0],'slot':loc[1],'entity_id':x.entity_id,'japanese':name,'japanese_hex':x.raw.hex(' ').upper(),'reason':'선택한8진형의 적/호출 기술에 속하지 않아 저장 묶음만으로 번역 범위에 넣지 않음.'})
checks={'selected_formations':source['selected_formations'],'source_scenes':[154,155,156,157],'raw_variant_rows':len(rows),'selected_unique_coordinates':len(groups),'suggestions':33,'held_internal_transition_labels':6,'stats':dict(stats),'AI_93_message_count_in_selected_formation_and_actor_scripts_only':message_count,'no_AI_message_translation_rows_in_this_scope':True,'dynamic_Godo_calls':dynamic,'ordinary_ability_names_AI_called':26,'screen_visible_names_verified_count':0,'all3_source_scene_bytes_equal':proof['source_scenes_all3_equal'],'all3_selected_current_text_and_hex_equal':True,'official_exact_raw_JP_term_candidate_rows':len(refs['exact_term_rows']),'official_exact_term_row_count_is_not_same_enemy_attack_confirmation_count':True,'whole_same_event_dialogue_transplants':0,'previous_same_kind_entity_JP_and_hex_consistency_checks':previous,'native_font_read_only_evidence':fontproof,'name_capacity':capacity,'native_mapping_error_rows':[q for q in capacity if any('error'in d for d in q['by_disc'].values())],'fixed_slot_overflows':[],'excluded_stored_rows':excluded,'world_map_Yuffie_first_encounter':{'formation':None,'status':'미확인 큐. 모델 일치나 공략 글만으로 진형을 배정하지 않음.'},'apply':False,'runtime_checked':False,'build_or_ROM_patch_applied':False}
for n,o in [('suggestions.json',suggestions),('held.json',held),('checks.json',checks)]:dump(n,o)
print('suggestions',len(suggestions),'held',len(held),'stats',dict(stats),'prior consistency',len(previous),'glyph_errors',len(checks['native_mapping_error_rows']),'excluded_stored',len(excluded))
for q in checks['native_mapping_error_rows']:print('MAP',q['scene'],q['text'],q['by_disc']['1'])
