from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
import json,csv,re,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from common import scene_data
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import native_fonts
from text import kernel,scene
w=Path('work');prefix='parallel-160-temple-battle-'
def load(n):return json.loads((w/n).read_text(encoding='utf-8-sig'))
def dump(n,x):
 f=w/(prefix+n);assert not f.exists(),f;f.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
inputs=['temple-battle-extraction160/scene-lines.jsonl','temple-battle-extraction160/summary.json','temple-battle-source-evidence160.json','temple-battle-AI-evidence160.json']
inputhash={n:sha256((w/n).read_bytes()).hexdigest()for n in inputs}
proof=load('temple-battle-AI-evidence160.json');source=load('temple-battle-source-evidence160.json');assert source['selected_formations']==proof['selected_formations']==[644,645,648,649,652]
choices={
'ポイズンフロッグ':('포이즌 프로그','provisional_enemy','원문의 poison/frog 구성에 맞는 현행 이름을 유지. 같은 적의 정식 한국어 직접 근거는 미확인.'),
'ジェミニスミー':('제미니스미','provisional_enemy','원문의 ス는 즈가 아닌 스이며 이름의 장모음을 별도 대시로 남기지 않는 잠정 음역. 현행 제미니즈미-를 교정. 실존 인물·다른 판본의 이름 유래를 확정하지 않음.'),
'デモンズゲイト':('데몬즈 게이트','provisional_enemy','자연스러운 현행 이름 유지. 스퀘어 에닉스의 Rebirth 공식 OST Disc7/2에도 원시 일본어 デモンズゲイト가 동일하게 나오나 한국어 이름의 직접 출전은 아님. 영상 제목만으로 정식 한국어를 확인했다고 하지 않음.'),
'カエルパンチ':('개구리 펀치','generic','같은 원작 공격ID511·일본어·hex의 앞선 곤가가 초안과 현행 유지. 같은 적의 공식 전체 기술명이라는 주장은 하지 않음.'),
'カエルのうた':('개구리의 노래','generic','같은 원작 공격ID72·일본어·hex의 앞선 곤가가 초안과 현행 유지. の의 관계를 살린 이름이며 원문에 없는 효과는 덧붙이지 않음.'),
'ポイゾナ':('포이즈나','official_magic','Remake Resident_TxtRes.csv/$M_MAG_002_heal001의 원시 전체 마법명 ポイゾナ와 정식 포이즈나를 직접 확인. 마법 이름 채택이며 적·전투 사건의 전체 대응은 아님.'),
'トード':('토드','provisional_magic','トード를 음역한 잠정 마법명. 현재 추출 트-말을 그대로 최종 문구로 두지 않되 실제 게임 화면의 오류를 본 것은 아님. 같은 마법의 공식 한국어 직접 근거 미확인.'),
'魅惑':('유혹','generic','상대를 홀리는 의미가 분명한 현재 명칭 유지. 매혹도 가능한 뜻 번역이나 불필요하게 바꾸지 않음. 동일 기술의 공식 한국어 출전은 미확인.'),
'コールドブレス':('콜드 브레스','provisional_ability','원문의 cold/breath를 살린 현행 이름 유지. 같은 기술의 정식 한국어 직접 출전 미확인.'),
'落石':('낙석','generic','원문 뜻과 맞는 현행 유지. Rebirth의 다리가 끊어진 대화·채들리 지형 설명에서 落石→낙석이라는 어휘는 확인했으나 데몬즈 게이트의 같은 공격명 근거는 아님.'),
'落盤':('낙반','generic','천장이나 지층이 무너지는 뜻의 낙반으로 현행 유지. 落石과 다른 원문이므로 두 이름을 낙석 하나로 합치지 않음. 같은 공격의 공식 한국어는 미확인.'),
'石化アイ':('석화의 눈','provisional_ability','石化와 アイ를 eye로 읽는 뜻 번역. 한국어 아이가 어린이를 뜻하는 말로 먼저 읽히는 모호함을 피하고 석화의 눈으로 제시. 카타카나는 원래 영어 보존 대상이 아니며 같은 기술의 정식 한국어는 미확인. 석화 아이라는 음역 대안도 기록.'),
'デモンズクラッシュ':('데몬즈 크래시','provisional_ability','데몬즈 계열의 이름을 유지하고 현행 크래쉬를 크래시로 다듬은 잠정 음역. 원시 가타카나를 특정 영문 철자나 현대판 기술의 동일성으로 확정하지 않음.'),
'エンシャントドラゴン':('에인션트 드래곤','provisional_enemy','원문에 맞는 현재 이름을 잠정 유지. 같은 적의 정식 한국어 직접 자료 미확인. 고대종이라는 별도 종족명으로 바꾸지 않음.'),
'ヘクトアイズ':('헥토아이즈','provisional_enemy','ヘクト의 음을 헥토로 옮겨 헤크트 아이즈를 다듬은 잠정 표기. 다른 FF의 동명 몬스터나 팬 표기를 이 적의 직접 공식 한국어 출전으로 승격하지 않음.'),
'角':('뿔','generic','원문 뜻·현행과 앞선 같은 공격ID485·일본어·hex의 네 초안 모두 뿔로 일치. 일반 신체 부위 이름을 불필요하게 재창작하지 않음.'),
'サザンクロス':('서던 크로스','provisional_ability','サザンクロス의 음역을 서던 크로스로 정리. 현행 서젼 크로스의 부정확한 소리를 바로잡되 같은 기술의 정식 한국어 직접 근거는 아직 미확인.'),
'眼力':('안력','generic','눈의 힘을 뜻하는 현행 한자음 이름 유지. 원문이 같은 네 공격ID629~632는 모두 같은 한국어로 남기되 실제 슬롯·ID·AI호출은 각각 보존. 효과나 대상 범위를 이름에 보태지 않음.'),
'レッドドラゴン':('레드 드래곤','provisional_enemy','red/dragon 구성에 맞는 자연스러운 현행 이름 유지. 원작과 현대의 같은 적을 연상할 수 있으나 이번에 한국어 이름의 1차 직접 자료는 확보하지 못해 잠정으로 표시.'),
'ドラゴンファング':('드래곤 팡','provisional_ability','같은 원작 공격ID579·일본어·hex의 니블 전투 초안 드래곤 팡과 일치. 현재 추출문과 구별하되 실제 화면에서 오독을 봤다고 주장하지 않음. 같은 기술의 공식 전체명은 미확인.'),
'テイルアタック':('테일 어택','provisional_ability','같은 원작 공격ID322·일본어·hex의 주논 전투 초안 테일 어택과 일치. 원문의 tail/attack 구성을 살리며 적의 몸동작을 새로 해설하지 않음.'),
'レッドドラゴンブレス':('레드 드래곤 브레스','provisional_ability','적 이름 레드 드래곤과 브레스를 같은 띄어쓰기로 연결한 잠정 기술명. 같은 대상의 정식 한국어 전체명은 미확인.')}
rawrows=[json.loads(l)for l in(w/inputs[0]).read_text(encoding='utf-8-sig').splitlines()];groups=defaultdict(list);key=lambda r:tuple(r.get(k)for k in['scene','kind','slot','actor','script'])
for r in rawrows:groups[key(r)].append(r)
assert len(rawrows)==54 and len(groups)==27
allrefs=[];csvcounts={};csvhash={};exact=[]
for edition in['Remake','Rebirth']:
 f=p/'원본자료/리메이크-리버스'/f'{edition}.csv';csvhash[edition]=sha256(f.read_bytes()).hexdigest();rs=list(csv.DictReader(f.open(encoding='utf-8-sig',newline='')));csvcounts[edition]=len(rs)
 for num,r in enumerate(rs,2):
  if r['jp_text']in choices and r['kr_text']:
   q={'edition':edition,'csv_row':num,**{k:r.get(k)for k in['file','id','jp_actor','kr_actor','jp_text','kr_text']},'match':'raw_whole_name'};allrefs.append(q);exact.append(q)
  elif edition=='Rebirth'and r['id']in['$C1910_MAIN_3500_0200_00_tif','$WORLD_CDV_01_0100_18310_00_chd']:
   assert'落石'in r['jp_text']and'낙석'in r['kr_text'];allrefs.append({'edition':edition,'csv_row':num,**{k:r.get(k)for k in['file','id','jp_actor','kr_actor','jp_text','kr_text']},'match':'substring_vocabulary_not_same_attack'})
assert csvcounts=={'Remake':29868,'Rebirth':22322}and len(exact)==1 and exact[0]['id']=='$M_MAG_002_heal001'and len(allrefs)==3
usage={};messagecount=0
for sn,info in proof['scenes'].items():
 calls=defaultdict(list)
 for bank in['scripts','formation_scripts']:
  for sc in info[bank]:
   messagecount+=sc['message_93_count']
   for c in sc['calls_92']:
    q=c['immediate_last_two_pushes'];assert q is not None and q['mode']==32
    calls[q['value']].append({'bank':bank,'entries':sc['entries'],'at_in_bank':c['at'],'offset_in_scene':c['offset_in_scene'],'action_mode':q['mode'],'immediate_attack_ID':q['value'],'raw_previous_instructions':c['previous_instructions'],'runtime_display_verified':False})
 usage[int(sn)]=dict(calls)
assert messagecount==0
font=read_glyph_source(dialogue_source(p));codes_by_disc={};fontproof=[];jp_scenes=None
for d in[1,2,3]:
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as j,image_path(p.parent/'OriginalROM',d).open('rb')as k:
  jd=Disc(j);jp=jd.file('INIT','WINDOW.BIN')[1];base=Disc(k).file('INIT','WINDOW.BIN')[1];cur=PatchedDisc(k,(p.parent/RELEASE/f'FF7-Korean-Revision-Disc{d}.ppf').read_bytes()).file('INIT','WINDOW.BIN')[1];scenes=scene_data.archive(jd.file('BATTLE','SCENE.BIN')[1])[2]
  for sn,info in proof['scenes'].items():assert sha256(scenes[int(sn)]).hexdigest()==info['original_sha256']
  if d==1:jp_scenes=scenes
  bc,_=scene.battle_codes(base,jp,font);cc,_=scene.battle_codes(cur,jp,font)
  def tiles(raw):
   widths,banks=native_fonts(raw);res={};at=0
   for bank,count,img in banks:
    for i in range(count):
     token=bytes([i])if bank=='base'else bytes.fromhex(bank)+bytes([i]);x=i%21*12;y=i//21*12;res[token]=(img.crop((x,y,x+12,y+12)).tobytes(),widths[at+i])
    at+=count
   return res
  bt=tiles(base);ct=tiles(cur);inherit={}
  for char,raw in bc.items():
   if char not in cc and bt[raw]==ct[raw]:cc[char]=raw;inherit[char]=raw.hex().upper()
  codes_by_disc[d]=cc;fontproof.append({'disc':d,'current_window_sha256':sha256(cur).hexdigest(),'base_window_sha256':sha256(base).hexdigest(),'jp_window_sha256':sha256(jp).hexdigest(),'unchanged_bitmap_width_inherited_mapping':inherit,'changed_slots':[v.hex().upper()for v in bt if bt[v]!=ct[v]],'manual_visual_glyph_override_used':False,'runtime_checked':False})
suggestions=[];held=[];capacity=[];stats=Counter()
for loc,variant in groups.items():
 r=dict(next(q for q in variant if 1 in q['discs']))
 for f in['japanese','japanese_hex','entity_id','formations','status']:assert all(q[f]==r[f]for q in variant),(loc,f)
 r['discs']=sorted({d for q in variant for d in q['discs']});assert r['discs']==[1,2,3]
 r.update(apply=False,current_basis_disc=1,current_by_disc={str(d):q['korean']for q in variant for d in q['discs']},current_hex_by_disc={str(d):q['patched_hex']for q in variant for d in q['discs']},same_source_hex_formations_all3=True)
 assert len(set(r['current_by_disc'].values()))==len(set(r['current_hex_by_disc'].values()))==1
 sn=r['scene'];i=r['entity_id'];info=proof['scenes'][str(sn)]
 owners=[{'actor':e['actor'],'enemy_id':e['entity_id']}for e in info['enemy_records']if(e['entity_id']==i if r['kind']=='enemy'else i in e['stored_attack_ids'])]
 calls=usage[sn].get(i,[])if r['kind']=='ability'else[]
 if r['kind']=='ability':assert calls
 r['source_usage_evidence']={'selected_formations':r['formations'],'owners':owners,'AI_calls':calls,'runtime_display_verified':False,'target_resolution':'AI 표적 식 전체는 temple-battle-AI-evidence160.json. 정적 호출과 실행 중 표적·이름 표시는 구별.'}
 r['source_name_offset_in_scene']=hex(0x298+r['slot']*0xb8 if r['kind']=='enemy'else 0x880+r['slot']*0x20)
 if r['kind']=='ability':
  at=0x4c0+r['slot']*28;r['source_attack_record']={'offset':hex(at),'raw_28_bytes':jp_scenes[sn][at:at+28].hex(' ').upper(),'display_name_flag_interpretation':'원시 레코드만 보존. 실제 이름 표시 여부 미확정.'}
 if r['kind']=='ability'and i in[534,535]:
  r.update(text='',candidate_text='전진'if i==534 else'후퇴',reason='원본 AI에서 모드0x20 호출은 확인됨. ぜんしん/こうたい의 짝과 이동 문맥을 전진/후퇴로 읽는 참고안이며 실제 표시명인지 미확인. 일반 공격 이름으로 확정하지 않고 별도 보류.',checks=['히라가나 원문을 임의로 前進/後退 한자로 고쳐 쓰지 않음.','AI 호출이 곧 화면 이름 표시를 뜻하지 않음.'],evidence_level='internal_movement_label_unresolved',review_status='held_screen_name_unverified',new_coverage=False,official_reference_rows=[]);held.append(r);continue
 ko,level,reason=choices[r['japanese']];r.update(text=ko,reason=reason,evidence_level=level,review_status='draft_'+level,new_coverage=True,checks=['정적 원본/AI 확인. 실제 화면의 이름 노출·폭은 미검수.'],official_reference_rows=[])
 for q in allrefs:
  if q['jp_text']==r['japanese']or(r['japanese']=='落石'and'落石'in q['jp_text']):r['official_reference_rows'].append({**q,'exact_full_Japanese_text':q['jp_text']==r['japanese'],'same_named_magic':r['japanese']=='ポイゾナ','same_original_event_utterance':False,'scope':'같은 마법의 정식 이름 전문'if r['japanese']=='ポイゾナ'else'다른 사건의 일반 어휘. 같은 공격명 직접 근거 아님'})
 if r['japanese']=='石化アイ':r['checks'].append('직접 공식 전체명 미확인. 음역 대안 석화 아이와 비교 후 본체 최종 선택.')
 assert not re.findall(r'\{[^}]*\}|[A-Za-z0-9!?「」]',r['japanese'])
 c={'scene':sn,'kind':r['kind'],'slot':r['slot'],'entity_id':i,'text':ko,'by_disc':{}}
 for d,codes in codes_by_disc.items():
  try:
   n=len(scene.encode(ko,bytes.fromhex(r['japanese_hex']),codes,str(loc)));c['by_disc'][str(d)]={'encoded_name_bytes':n,'slot_bytes_with_terminator':32,'fits_fixed_slot_with_terminator':n+1<=32};assert n+1<=32
  except ValueError as e:c['by_disc'][str(d)]={'error':str(e)}
 capacity.append(c)
 if any('error'in v for v in c['by_disc'].values()):r['checks'].append('현행 네이티브 글리프 자동 매핑 미결. 첫 실패 문자와 전체 길이 검증 미완료를 checks에 기록.');r['review_status']+='__needs_glyph_mapping'
 suggestions.append(r);stats[r['kind']]+=1;stats['keep'if ko==r['korean']else'edit']+=1
assert len(suggestions)==25 and len(held)==2 and stats['enemy']==6 and stats['ability']==19
newkeys={key(r)for r in suggestions};previous=[];priorhash={}
for f in w.glob('*proposals*.json'):
 try:old=json.loads(f.read_text(encoding='utf-8-sig'))
 except (ValueError,OSError):continue
 if not isinstance(old,list):continue
 assert not newkeys&{key(r)for r in old if isinstance(r,dict)},f.name
 for q in old:
  if not isinstance(q,dict)or q.get('scene')is None:continue
  for r in suggestions:
   if all(q.get(k)==r[k]for k in['kind','entity_id','japanese','japanese_hex']):
    assert q.get('text')==r['text'],(f.name,q,r);previous.append({'file':f.name,'prior_scene':q['scene'],'new_scene':r['scene'],'kind':r['kind'],'entity_id':r['entity_id'],'japanese':r['japanese'],'text':r['text'],'raw_hex_same':True});priorhash[f.name]=sha256(f.read_bytes()).hexdigest()
assert len(previous)==8
excluded=[]
for sn in sorted(map(int,proof['scenes'])):
 selected=set(proof['scenes'][str(sn)]['selected_enemy_ids']);allowed=set(usage[sn])
 for loc,v in scene.lines(jp_scenes[sn]).items():
  if loc[0]not in['enemy','ability']or v.entity_id in[None,65535]:continue
  if loc[0]=='enemy'and v.entity_id in selected or loc[0]=='ability'and v.entity_id in allowed:continue
  text=kernel.original_text(v.display_entry())
  if text:excluded.append({'scene':sn,'kind':loc[0],'slot':loc[1],'entity_id':v.entity_id,'japanese':text,'japanese_hex':v.raw.hex(' ').upper(),'reason':'같은 저장 장면에 있으나 선택5진형의 적/호출 기술이 아니므로 제외.'})
web=[{'url':'https://www.jp.square-enix.com/music/lineup/item/SQEX-11110-6.html','publisher':'SQUARE ENIX MUSIC','directly_checked':'Rebirth OST Disc7/2의 일본어 트랙명 デモンズゲイト','scope':'현대 작품의 동일 원시 일본어 이름 재현. 한국어 적 이름이나 전투 기술 표기의 증거 아님.'},{'url':'https://www.youtube.com/watch?v=uTuxIZ44ZTY','publisher':'허룡의 게임플레이 게시물','directly_checked':'본체가 제공한 검색 제목 후보','scope':'영상 화면 직접 확인 전의 후보. 정식 한국어 근거로 채택하지 않음.'}]
checks={'selected_formations':source['selected_formations'],'source_scenes':[161,162,163],'raw_variant_rows':54,'selected_unique_coordinates':27,'suggestions':25,'held_internal_movement_labels':2,'stats':dict(stats),'ordinary_ability_names_AI_called':19,'selected_AI_93_message_count':messagecount,'screen_visible_names_verified_count':0,'all3_source_scene_bytes_equal':proof['source_scenes_all3_equal'],'all3_selected_JP_hex_entityID_formations_equal':True,'all3_selected_current_text_and_hex_equal':True,'original_English_names_controls_numbers_newlines_none_in_27_names':True,'official_exact_whole_JP_name_candidate_rows':1,'official_same_named_magic':1,'official_general_vocabulary_sentence_rows':2,'same_event_full_utterance_transplants':0,'official_reference_rows_saved':3,'reference_tables_scanned':csvcounts,'reference_csv_sha256':csvhash,'normalization_as_sole_match_proof':False,'previous_same_kind_entity_JP_hex_consistency_checks':previous,'previous_matched_proposal_hashes_unchanged':priorhash,'name_capacity':capacity,'native_mapping_error_rows':[c for c in capacity if any('error'in v for v in c['by_disc'].values())],'fixed_slot_overflows':[],'native_font_read_only_evidence':fontproof,'excluded_stored_rows':excluded,'official_web_sources':web,'source_input_sha256':inputhash,'source_inputs_unchanged':all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in inputhash.items()),'random_encounter_forms632_to643_not_translated_in_this_task':True,'world_map_first_Yuffie_not_in_this_task':True,'apply':False,'runtime_checked':False,'build_or_ROM_patch_applied':False}
assert checks['source_inputs_unchanged']and all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in priorhash.items())
for n,x in[('suggestions.json',suggestions),('held.json',held),('official-references.json',allrefs),('checks.json',checks)]:dump(n,x)
print('25draft +2held',dict(stats),'capacity fits',sum(all('error'not in q for q in c['by_disc'].values())for c in capacity),'mapping unresolved',len(checks['native_mapping_error_rows']),'old identical8','excluded',len(excluded))
for c in checks['native_mapping_error_rows']:print(c['scene'],c['kind'],c['slot'],c['text'],c['by_disc']['1'])
