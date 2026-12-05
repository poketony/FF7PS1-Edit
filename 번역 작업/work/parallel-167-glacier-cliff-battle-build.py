from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
from struct import unpack_from
import json,csv,re,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from common import scene_data
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import native_fonts
from text import scene,kernel
w=Path('work');prefix='parallel-167-glacier-cliff-battle-'
def load(n):return json.loads((w/n).read_text(encoding='utf-8-sig'))
def dump(n,x):
 f=w/(prefix+n);assert not f.exists(),f;f.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
source=load(prefix+'source-evidence.json');proof=load(prefix+'AI-evidence.json');choices=load(prefix+'choices.json')
inputs=[prefix+'source-evidence.json',prefix+'AI-evidence.json',prefix+'choices.json',prefix+'extraction/scene-lines.jsonl',prefix+'extraction/summary.json','glacier-cliff-scope-165.json']+[f'glacier-cliff-{k}-disc{d}-165.json'for k in ['topology','event-scripts']for d in [1,2,3]]
inputhash={n:sha256((w/n).read_bytes()).hexdigest()for n in inputs}
rawrows=[json.loads(l)for l in(w/(prefix+'extraction/scene-lines.jsonl')).read_text(encoding='utf-8-sig').splitlines()]
key=lambda r:tuple(r.get(k)for k in ['scene','kind','slot','actor','script']);groups=defaultdict(list)
for r in rawrows:groups[key(r)].append(r)
assert len(rawrows)==322 and len(groups)==161 and len(choices)==81
refs=[];exactcounts={};tablecounts={};tablehash={};names=set(choices)
selected_ids={'$M_CMD_003_atk004','$bt_Morbol_AtkSmellyBreath','$menu_EnemyBookTipsText_EN2016_00_Morbol_Standard','$menu_EnemyBookText_EN2016_00_Morbol_Standard','$WORLD_MGV_01_0600_5000_00_msg','$WORLD_MGV_01_0600_5200_00_msg','$GONGE_QST_06_0700_1300_00_mib','$menu_Loading_Location_FifthAvenue2_Text','$ba_mako1_5010_3000_0010_cld_0'}
for ed in ['Remake','Rebirth']:
 f=p/'원본자료/리메이크-리버스'/f'{ed}.csv';tablehash[ed]=sha256(f.read_bytes()).hexdigest();rs=list(csv.DictReader(f.open(encoding='utf-8-sig',newline='')));tablecounts[ed]=len(rs);exactcounts[ed]={n:0 for n in choices}
 for rownum,r in enumerate(rs,2):
  valid=bool(r['kr_text']and r['kr_text']!=r['id'])
  if r['jp_text']in names and valid:
   exactcounts[ed][r['jp_text']]+=1;refs.append({'edition':ed,'csv_row':rownum,**r,'match':'raw_whole_Japanese_name','exact_full_Japanese_text':True,'same_original_event_utterance':False})
  elif r['id']in selected_ids and valid:
   refs.append({'edition':ed,'csv_row':rownum,**r,'match':'manually_reviewed_variant_or_vocabulary','exact_full_Japanese_text':False,'same_original_event_utterance':False})
assert tablecounts=={'Remake':29868,'Rebirth':22322}
usage={};messageusage={};allformations={};archives=[];font=read_glyph_source(dialogue_source(p));codes_by_disc={};fontproof=[]
def tiles(raw):
 widths,banks=native_fonts(raw);res={};at=0
 for bank,count,img in banks:
  for i in range(count):
   token=bytes([i])if bank=='base'else bytes.fromhex(bank)+bytes([i]);x=i%21*12;y=i//21*12;res[token]=(img.crop((x,y,x+12,y+12)).tobytes(),widths[at+i])
  at+=count
 return res
for d in [1,2,3]:
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as j,image_path(p.parent/'OriginalROM',d).open('rb')as k:
  jd=Disc(j);jp=jd.file('INIT','WINDOW.BIN')[1];base=Disc(k).file('INIT','WINDOW.BIN')[1];cur=PatchedDisc(k,(p.parent/RELEASE/f'FF7-Korean-Revision-Disc{d}.ppf').read_bytes()).file('INIT','WINDOW.BIN')[1];scenes=scene_data.archive(jd.file('BATTLE','SCENE.BIN')[1])[2];archives.append(scenes)
  for sn,info in proof['scenes'].items():assert sha256(scenes[int(sn)]).hexdigest()==info['original_sha256']
  bc,_=scene.battle_codes(base,jp,font);cc,_=scene.battle_codes(cur,jp,font);bt=tiles(base);ct=tiles(cur);inherit={}
  for char,raw in bc.items():
   if char not in cc and bt[raw]==ct[raw]:cc[char]=raw;inherit[char]=raw.hex().upper()
  codes_by_disc[d]=cc;fontproof.append({'disc':d,'current_window_sha256':sha256(cur).hexdigest(),'base_window_sha256':sha256(base).hexdigest(),'jp_window_sha256':sha256(jp).hexdigest(),'unchanged_bitmap_width_inherited_mapping':inherit,'changed_slots':[v.hex().upper()for v in bt if bt[v]!=ct[v]],'manual_visual_glyph_override_used':False,'runtime_checked':False})
scenes=archives[0]
for sn,info in proof['scenes'].items():
 n=int(sn);raw=scenes[n];assert raw==archives[1][n]==archives[2][n];calls=defaultdict(list);messages=[]
 for bank in ['scripts','formation_scripts']:
  offset=0xe80 if bank=='scripts'else 0xc80
  for sc in info[bank]:
   for at,code in sc['instructions'].items():
    b=bytes.fromhex(code)
    if b[0]==0x93:messages.append({'bank':bank,'entries':sc['entries'],'address_in_bank':at,'offset_in_scene':hex(offset+int(at,16)),'raw_instruction':code,'runtime_display_verified':False})
   for c in sc['calls_92']:
    q=c['immediate_last_two_pushes']
    if q is not None:
     assert q['mode']==32
     calls[q['value']].append({'bank':bank,'entries':sc['entries'],'at_in_bank':c['at'],'offset_in_scene':c['offset_in_scene'],'action_mode':q['mode'],'immediate_attack_ID':q['value'],'raw_previous_instructions':c['previous_instructions'],'runtime_display_verified':False})
    else:
     assert n==168 and c['at']=='0x0081'and sc['entries']==[[0,1]]
     # The single dynamic attack call reads local word 0x0020. Both branches store constants first.
     assert sc['instructions']['0x0045']=='61 A1 02'and sc['instructions']['0x0048']=='90'and sc['instructions']['0x0042']=='12 20 00'
     assert sc['instructions']['0x004f']=='61 18 02'and sc['instructions']['0x0052']=='90'and sc['instructions']['0x004c']=='12 20 00'
     assert sc['instructions']['0x006e']=='61 A1 02'and sc['instructions']['0x0071']=='90'and sc['instructions']['0x006b']=='12 20 00'
     assert sc['instructions']['0x0078']=='61 18 02'and sc['instructions']['0x007b']=='90'and sc['instructions']['0x0075']=='12 20 00'
     for i in [536,673]:calls[i].append({'bank':bank,'entries':sc['entries'],'at_in_bank':c['at'],'offset_in_scene':c['offset_in_scene'],'action_mode':32,'immediate_attack_ID':None,'resolved_attack_ID':i,'local_variable_address':'0x0020','finite_possible_IDs':[536,673],'resolution':'원시 분기들이 로컬0020에 0x0218 또는0x02A1을 저장한 뒤 6020/022000/92로 실행. 단순 마지막 상수 검색이 아닌 저장·읽기 관계 확인.','raw_previous_instructions':c['previous_instructions'],'runtime_display_verified':False})
 usage[n]=dict(calls);messageusage[n]=messages
 fs={}
 for form in source['selected_formations']:
  if form//4!=n:continue
  at=0x118+(form%4)*0x60;members=[]
  for e_at in range(at,at+0x60,0x10):
   eid=unpack_from('<H',raw,e_at)[0]
   if eid==65535:continue
   flags=unpack_from('<I',raw,e_at+12)[0];members.append({'entity_id':eid,'offset_in_scene':hex(e_at),'raw_16_bytes':raw[e_at:e_at+16].hex(' ').upper(),'initial_flags':hex(flags),'visible_bit1':bool(flags&1),'targetable_bit8':bool(flags&8),'main_script_active_bit16':bool(flags&16)})
  fs[str(form)]=members
 allformations[sn]=fs
prior=[];priorhash={};priorfiles=[]
for f in w.glob('*proposals*.json'):
 try:old=json.loads(f.read_text(encoding='utf-8-sig'))
 except (ValueError,OSError):continue
 if not isinstance(old,list):continue
 battle=[r for r in old if isinstance(r,dict)and r.get('scene')is not None]
 if battle:priorfiles.append(f.name);priorhash[f.name]=sha256(f.read_bytes()).hexdigest();prior += [(f.name,r)for r in battle]
publishedkeys={key(r)for _,r in prior};overlaps=[];sameprior=[];suggestions=[];held=[];capacity=[];stats=Counter()
held_no_calls={30,533,534,535,669,670,671,672,676,688,570};held_internal_even_if_called={334,336,682}
for loc,variant in groups.items():
 r=dict(next(q for q in variant if 1 in q['discs']))
 for field in ['japanese','japanese_hex','entity_id','formations','status']:assert all(q[field]==r[field]for q in variant),(loc,field)
 r['discs']=sorted({d for q in variant for d in q['discs']});assert r['discs']==[1,2,3]
 r.update(apply=False,current_basis_disc=1,current_by_disc={str(d):q['korean']for q in variant for d in q['discs']},current_hex_by_disc={str(d):q['patched_hex']for q in variant for d in q['discs']},same_source_hex_formations_all3=True)
 assert len(set(r['current_by_disc'].values()))==len(set(r['current_hex_by_disc'].values()))==1
 n=r['scene'];eid=r['entity_id'];info=proof['scenes'][str(n)];raw=scenes[n];line=scene.lines(raw)[(r['kind'],r['slot'],r['actor'],r['script'])];assert line.raw==bytes.fromhex(r['japanese_hex'])
 owners=[{'actor':e['actor'],'enemy_id':e['entity_id'],'stored_attack_IDs':e['stored_attack_ids'],'manipulate_berserk_attack_IDs':e['manipulate_berserk_attack_ids'],'status_immunity_raw':raw[0x298+e['actor']*0xb8+0xb0:0x298+e['actor']*0xb8+0xb4].hex(' ').upper()}for e in info['enemy_records']if (e['entity_id']==eid if r['kind']in ['enemy','enemy_message']else eid in e['stored_attack_ids'])]
 calls=usage[n].get(eid,[])if r['kind']=='ability'else[]
 manip=[e for e in owners if eid in e['manipulate_berserk_attack_IDs']]if r['kind']=='ability'else[]
 r['source_usage_evidence']={'selected_formations':r['formations'],'formation_members':{str(f):allformations[str(n)][str(f)]for f in r['formations']},'owners':owners,'AI_calls':calls,'manipulate_berserk_table_owners':manip,'runtime_display_verified':False,'configuration_and_AI_not_observed_runtime':True,'whole_AI_file':prefix+'AI-evidence.json'}
 r['source_name_or_message_offset_in_scene']=hex(line.offset)
 if r['kind']=='ability':
  at=0x4c0+r['slot']*28;r['source_attack_record']={'offset':hex(at),'raw_28_bytes':raw[at:at+28].hex(' ').upper(),'display_name_flag_interpretation':'원시 레코드만 보존. AI 호출과 화면 이름 노출은 구별하며 게임 구동 검수 미실시.'}
 if r['kind']=='enemy_message':
  matching=[q for q in messageusage[n]if q['offset_in_scene']==hex(line.offset)];assert len(matching)==1;r['source_AI_message']=matching[0]
 ko,level,reason=choices[r['japanese']];r.update(text=ko,reason=reason,evidence_level=level,review_status='draft_'+level,new_coverage=True,checks=['원본 3장·정적 진형/AI 연결 확인. 실제 화면의 이름 노출·폭 및 조우 실행은 미검수.'],official_reference_rows=[])
 for q in refs:
  jp=r['japanese'];qid=q['id'];scope=None;same=False
  if q['jp_text']==jp:
   same=jp in ['ケアルガ','ブリザド','ブリザラ','バイオラ','モルボル'];scope='같은 마법/적의 공식 이름 전문'if same else'다른 시전자의 동명 기술 어휘. 같은 원작 사건·적의 직접 재현으로 단정하지 않음.'
  elif jp=='臭い息'and qid in ['$M_CMD_003_atk004','$bt_Morbol_AtkSmellyBreath','$menu_EnemyBookTipsText_EN2016_00_Morbol_Standard','$menu_EnemyBookText_EN2016_00_Morbol_Standard']:scope='같은 몰볼/적의 기술. 원작 臭い息와 현대 くさい息는 한자/히라가나 차이가 있어 원시 완전 일치 아님.';same=True
  elif 'ゴーレム'in jp and qid in ['$WORLD_MGV_01_0600_5000_00_msg','$WORLD_MGV_01_0600_5200_00_msg']:scope='구성 어휘 ゴーレム/골렘만 참고. 같은 아이스 골렘/공격 이름 전문 아님.'
  elif jp=='遠吠え'and qid=='$GONGE_QST_06_0700_1300_00_mib':scope='모그리 이야기의 일반 동사 어휘만 참고. 같은 적 기술명 아님.'
  elif jp=='激震'and qid=='$menu_Loading_Location_FifthAvenue2_Text':scope='다른 사건의 激震/격렬한 지진이라는 강도 어휘만 참고. 같은 보스 기술명 아님.'
  elif jp=='サソリの尾'and qid=='$ba_mako1_5010_3000_0010_cld_0':scope='전갈의 꼬리라는 명사구 어휘만 참고. 같은 공격/적이라고 주장하지 않음.'
  if scope:r['official_reference_rows'].append({**q,'same_named_entity_or_skill':same,'scope':scope})
 r['protected_token_check']={'original_Latin':re.findall('[A-Za-z]+',r['japanese']),'proposed_Latin':re.findall('[A-Za-z]+',ko),'same_Latin':re.findall('[A-Za-z]+',r['japanese'])==re.findall('[A-Za-z]+',ko),'original_structural_tokens':re.findall(r'\{[^}]*\}|[0-9!?。()\n]',r['japanese']),'proposed_structural_tokens':re.findall(r'\{[^}]*\}|[0-9!?。()\n]',ko)}
 assert r['protected_token_check']['same_Latin']and r['protected_token_check']['original_structural_tokens']==r['protected_token_check']['proposed_structural_tokens'],loc
 matches=[(fn,q)for fn,q in prior if all(q.get(k)==r[k]for k in ['kind','entity_id','japanese','japanese_hex'])]
 for fn,q in matches:
  assert q.get('text')==ko,(loc,fn,q.get('text'),ko)
  sameprior.append({'file':fn,'prior_coordinate':list(key(q)),'new_coordinate':list(loc),'entity_id':eid,'japanese':r['japanese'],'text':ko,'same_kind_entity_JP_hex':True})
 r['previous_same_kind_entity_JP_hex']=[{'file':fn,'scene':q['scene'],'text':q.get('text')}for fn,q in matches]
 c={'coordinate':list(loc),'entity_id':eid,'text':ko,'by_disc':{}}
 for d,codes in codes_by_disc.items():
  missing=sorted(set(ch for ch in ko if ch not in codes));stock=bytes.fromhex(r['current_hex_by_disc'][str(d)]);padding=len(stock)-len(stock.rstrip(b'\xe4'))if r['kind']=='enemy'else 0
  try:
   encoded=scene.encode(ko,bytes.fromhex(r['japanese_hex']),codes,str(loc));size=len(encoded)+padding+1;limit=256 if r['kind']=='enemy_message'else 32
   c['by_disc'][str(d)]={'encoded_bytes':len(encoded),'preserved_enemy_trailing_padding_bytes':padding,'bytes_including_terminator':size,'fixed_slot_or_buffer_bytes':limit,'fits':size<=limit};assert size<=limit,(loc,ko,size)
  except ValueError as e:
   c['by_disc'][str(d)]={'automatic_native_mapping_unresolved_chars':missing,'error':str(e),'capacity_verified':False,'not_claimed_actual_glyph_absent':True}
 capacity.append(c)
 if any('error'in q for q in c['by_disc'].values()):r['checks'].append('자동 네이티브 매핑 미결 문자가 있음. 실제 글리프가 없다고 단정하지 않으며 문구를 줄이거나 교체하지 않음. 전체 슬롯 용량 검증은 해당 행 미완료.');r['review_status']+='__needs_glyph_mapping'
 holdreason=None
 if r['kind']=='enemy_message':
  holdreason='선택 적 밴더스내치의 AI에 상속 저장된 조건부 초코보 안내. 초기 스크립트가 동료 적ID339~352를 비교하고 조건이 없으면 0x70 분기로 문자열을 건너뜀. 이번 선택 진형에 그 ID가 없으므로 이 구간의 실제 초코보 출력으로 집계하지 않음.'
 elif r['kind']=='enemy'and eid in [213,214]:holdreason='선택 진형에 존재하는 좌우 보조 적. 원시 초기 플래그와 AI는 기록하되 일반 적 이름의 실제 표시 여부가 확인되지 않아 보류.'
 elif r['kind']=='ability'and eid in held_internal_even_if_called:holdreason='AI 호출은 확인되나 소멸/파괴 연출용 내부 이름인지 일반 기술 표시명인지 미확정하여 보류. 정적 호출을 화면 표시 관찰로 승격하지 않음.'
 elif r['kind']=='ability'and eid in held_no_calls:
  assert not calls and not manip,(loc,calls,manip)
  holdreason='선택 적의 저장 공격표에는 있으나 이 원시 AI의 직접/유한값 해석 호출 및 조종·버서크 후보 경로를 확인하지 못함. 저장만 된 이름을 이번 구간의 실제 표시 기술명으로 확정하지 않고 보류.'
 elif r['kind']=='ability':assert calls or manip,(loc,eid)
 if loc in publishedkeys:overlaps.append(r);holdreason='이미 발행된 같은 scene/kind/slot/actor/script 좌표이므로 새 집계 제외.'
 if holdreason:
  r.update(candidate_text=ko,text='',new_coverage=False,review_status='held_'+level,hold_reason=holdreason);r['checks'].append(holdreason);held.append(r)
 else:suggestions.append(r);stats[r['kind']]+=1;stats['keep'if ko==r['korean']else'edit']+=1
assert len(suggestions)+len(held)==161 and len(suggestions)==126 and len(held)==35 and not overlaps,(len(suggestions),len(held),len(overlaps))
# Additional original-only evidence: IDs which the conditional Chocobo code tests, and unselected stored slots.
chocobo={}
for n,raw in enumerate(scenes):
 for loc,line in scene.lines(raw).items():
  if loc[0]=='enemy'and line.entity_id in range(339,353):chocobo.setdefault(str(line.entity_id),[]).append({'scene':n,'slot':loc[1],'japanese':kernel.original_text(line.display_entry()),'japanese_hex':line.raw.hex(' ').upper()})
assert set(map(int,chocobo))=={339,340,341,342,343,344,347,349,350}
excluded=[];unresolved_manip=[]
for sn,info in proof['scenes'].items():
 n=int(sn);selected=set(info['selected_enemy_ids']);owned={a for e in info['enemy_records']for a in e['stored_attack_ids']};storedids={line.entity_id for loc,line in scene.lines(scenes[n]).items()if loc[0]=='ability'}
 for e in info['enemy_records']:
  for aid in e['manipulate_berserk_attack_ids']:
   if aid not in storedids:unresolved_manip.append({'scene':n,'actor':e['actor'],'enemy_id':e['entity_id'],'candidate_attack_ID':aid,'reason':'조종/버서크 후보 표에 있으나 같은 장면 이름 슬롯에서 해당 ID가 없음. 다른 저장 묶음의 기술명을 가져와 이번 표시명으로 채우지 않음.'})
 for loc,line in scene.lines(scenes[n]).items():
  if loc[0]not in ['enemy','ability']or line.entity_id in [None,65535]:continue
  if loc[0]=='enemy'and line.entity_id in selected or loc[0]=='ability'and line.entity_id in owned:continue
  jp=kernel.original_text(line.display_entry())
  if jp:excluded.append({'scene':n,'kind':loc[0],'slot':loc[1],'entity_id':line.entity_id,'japanese':jp,'japanese_hex':line.raw.hex(' ').upper(),'reason':'같은 장면 저장 묶음이지만 선택41진형의 적/저장 공격 소속에서 제외.'})
extra={'conditional_enemy_IDs_without_original_name_record':sorted(set(range(339,353))-set(map(int,chocobo))),'conditional_name_lookup_basis':'Disc1 원본 전체 이름 슬롯만 참고 조회. 비교 상수14개 중 실재 이름 레코드는9종이며 나머지5개는 이 조회에서 미발견. 선택 진형에는 비교상수14개 모두 없음.','formation_members':allformations,'conditional_chocobo_enemy_IDs_original_name_evidence':chocobo,'chocobo_condition_interpretation':'AI2080(동료마스크)와4120(개체ID)를 마스킹해 0x0153~0x0160 비교 누적. 누적값0이면 초기 스크립트 상대0x0133의 종료로 점프. 이41진형에는339~352가 없음. 런타임 실행/전역상태 전체에 대한 보장은 아니며 이번 정적 설정 범위에서 보류.','single_dynamic_attack_call_finite_resolution':usage[168][536]+usage[168][673],'unresolved_manipulate_berserk_table_IDs':unresolved_manip,'excluded_unselected_stored_rows':excluded,'runtime_checked':False,'apply':False}
checks={'selected_formations':source['selected_formations'],'direct_formations':source['direct_formations'],'configured_random_formations':source['configured_random_formations'],'source_scenes':sorted(map(int,proof['scenes'])),'raw_variant_rows':len(rawrows),'selected_unique_coordinates':len(groups),'suggestions':len(suggestions),'held':len(held),'stats':dict(stats),'held_kinds':dict(Counter(r['kind']for r in held)),'held_ability_IDs':sorted({r['entity_id']for r in held if r['kind']=='ability'}),'enemy_messages_93_saved_count':sum(len(v)for v in messageusage.values()),'enemy_messages_proposed_count':0,'all3_original_scene_bytes_equal':True,'all3_selected_source_ID_JP_hex_formations_equal':True,'all3_current_decoded_text_and_hex_equal':True,'screen_visible_names_verified_count':0,'encounter_runtime_observed_count':0,'protected_tokens_Latin_numbers_macros_linebreak_punctuation_preserved':True,'original_Latin_only_W':sorted({s for r in rawrows for s in re.findall('[A-Za-z]+',r['japanese'])}),'reference_tables_scanned':tablecounts,'reference_csv_sha256':tablehash,'raw_exact_name_matches_by_edition':exactcounts,'official_reference_rows_saved':len(refs),'normalization_as_sole_match_proof':False,'official_same_skill_nonexact_JP':'原作 臭い息 / Remake くさい息 → 썩은 입김. 한자/히라가나 차이를 보존해 명칭 대응만 채택.','previous_battle_proposal_files_scanned':priorfiles,'existing_published_coordinate_overlap_count':len(overlaps),'prior_same_kind_entityID_JP_hex_checks':sameprior,'prior_battle_proposal_sha256':priorhash,'native_font_evidence':fontproof,'name_capacity':capacity,'capacity_passed_rows':sum(all('error'not in q for q in c['by_disc'].values())for c in capacity),'native_mapping_unresolved_rows':[c for c in capacity if any('error'in q for q in c['by_disc'].values())],'fixed_slot_overflows':[],'source_input_sha256':inputhash,'source_inputs_unchanged':all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in inputhash.items()),'prior_proposals_unchanged':all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in priorhash.items()),'HYOU14_original_extraction_failed_not_empty':True,'field_lines_not_translated_here':True,'apply':False,'build_or_ROM_patch_applied':False,'runtime_checked':False}
assert checks['source_inputs_unchanged']and checks['prior_proposals_unchanged']
for n,x in [('suggestions.json',suggestions),('held.json',held),('official-references.json',refs),('supplemental-source-evidence.json',extra),('checks.json',checks)]:dump(n,x)
print('draft',len(suggestions),'held',len(held),'stats',dict(stats),'heldkinds',checks['held_kinds'],'capacity pass',checks['capacity_passed_rows'],'mapping unresolved',len(checks['native_mapping_unresolved_rows']),'officialrefs',len(refs),'prior checks',len(sameprior),'excluded',len(excluded),'unresolvedmanip',unresolved_manip)
for r in checks['native_mapping_unresolved_rows']:print(r['coordinate'],r['text'],r['by_disc']['1'])
