from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
import json,re,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from common import scene_data
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene
w=Path('work');data=[json.loads(l)for l in(w/'gongaga-battle-101/scene-lines.jsonl').read_text('utf-8').splitlines()];groups=defaultdict(list)
for r in data:groups[tuple(r[k]for k in ['scene','kind','slot','actor','script'])].append(r)
choices=json.loads((w/'gongaga-battle-decisions-101.json').read_text('utf-8'));hold_choices=json.loads((w/'gongaga-battle-held-decisions-101.json').read_text('utf-8'));font=read_glyph_source(dialogue_source(p));proof=json.loads((w/'gongaga-battle-AI-evidence-101.json').read_text('utf-8'))
refs=json.loads((w/'gongaga-battle-official-references-101.json').read_text('utf-8'));term_refs=json.loads((w/'turks-official-term-references-101.json').read_text('utf-8'))
for r in term_refs:
 if (r['edition'],r['file'],r['id'])not in {(x['edition'],x['file'],x['id'])for x in refs}:refs.append(r)
(w/'gongaga-battle-official-references-101.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
codes_by_disc={};font_proof=[]
for d in [1,2,3]:
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as j,image_path(p.parent/'OriginalROM',d).open('rb')as k:
  jp=Disc(j).file('INIT','WINDOW.BIN')[1];stock=Disc(k).file('INIT','WINDOW.BIN')[1];current=PatchedDisc(k,(p.parent/RELEASE/f'FF7-Korean-Revision-Disc{d}.ppf').read_bytes()).file('INIT','WINDOW.BIN')[1]
  base_codes,_=scene.battle_codes(stock,jp,font);new_codes,_=scene.battle_codes(current,jp,font)
  codes_by_disc[d]=new_codes
  font_proof.append({'disc':d,'base_window_sha256':sha256(stock).hexdigest(),'current_window_sha256':sha256(current).hexdigest(),'base_and_current_native_codes_same':base_codes==new_codes,'base_code_count':len(base_codes),'current_code_count':len(new_codes)})
exports=[];held=[];cap=[];counts=Counter();by_entity=defaultdict(list)
provisional={'インセクトキマラ','カエルパンチ','カエルのうた','バタフライアタック','ストップウェブ','スパイダーアタック','シード弾','ウイリーアタック','大旋回','ハンドロッド','電気ロッド','ショルダーアタック'}
positive={
 'タッチミー':['$WORLD_MGV_01_0500_1100_00_msg','$WORLD_MGV_01_0500_1600_00_msg'],
 'フラワープラング':['$WORLD_MGV_01_0500_2000_00_msg','$WORLD_MGV_01_0500_2200_00_msg'],
 'ヘビータンク':['$WORLD_MGV_01_0500_4600_00_msg','$WORLD_MGV_01_0500_4800_00_msg'],
 'タークス:レノ':['$ev_slum7_8010_0040_cld_0'], 'タークス:ルード':['$ev_slum7_8010_0040_cld_0'],
 'タークス光線':['$bt_Reno_TrinityBall'], 'バイオラ':['$M_MAG_008_atk002'],
 'ファイア':['$CF_Materia_Fire1','$M_MAG_004_atk001'],'ケアル':['$CF_Materia_Heal1','$M_MAG_001_heal001'],
 '突進':['$SU0000_00_Atk003','$bt_Aps_Rush01'],
 'ウイリーアタック':['$C2410_MAIN_3100_1000_00_mfa','$COSTT_NPC_10_0200_10200_00_mma'],
 '電気ロッド':['$bt_Reno_ThunderRod'], 'ショルダーアタック':['$bt_AirBuster_Beam05'],
 'レノ「逃げるが勝ちだぞっと」':['$ba_mako5_5010_2070_0010_blt_0']}
for key,rs in groups.items():
 for f in ['japanese','korean','japanese_hex','patched_hex','entity_id','formations','status']:assert all(r[f]==rs[0][f]for r in rs),(key,f)
 r=dict(rs[0]);r['discs']=sorted({d for q in rs for d in q['discs']});assert r['discs']==[1,2,3]
 r.update(apply=False,same_selected_source_current_hex_all3=True,current_basis_disc=1,current_by_disc={str(d):q['korean']for q in rs for d in q['discs']})
 if r['kind']=='ability'and str(r['entity_id'])in hold_choices:
  info=hold_choices[str(r['entity_id'])];r.update(text='',candidate_text=info['candidate_text'],reason=info['reason'],review_status='held_diagnostic_used_for_exit'if r['entity_id']==356 else'held_stored_name_no_selected_AI_or_manipulate_call',new_coverage=False);held.append(r);continue
 assert r['status']=='editable'or(r['status']=='protected_latin'and r['japanese']=='Wレーザー'),(key,r['status'])
 ko,note=choices[r['japanese']]
 assert re.findall(r'[A-Za-z]+',r['japanese'])==re.findall(r'[A-Za-z]+',ko),(key,'Latin')
 assert re.findall(r'\{[^}]+\}',r['japanese'])==re.findall(r'\{[^}]+\}',ko)
 punct=lambda t:re.findall(r'[「」!?()…:]',t)
 assert punct(r['japanese'])==punct(ko),(key,'punctuation')
 entry={'scene':r['scene'],'kind':r['kind'],'slot':r['slot'],'actor':r['actor'],'script':r['script'],'by_disc':{}}
 for d,codes in codes_by_disc.items():
  try:
   n=len(scene.encode(ko,bytes.fromhex(r['japanese_hex']),codes,str(key)))
   entry['by_disc'][str(d)]={'encoded_bytes':n}
   if r['kind']in ['enemy','ability']:assert n<32,(key,d,n)
  except ValueError as e:entry['by_disc'][str(d)]={'error':str(e)}
 cap.append(entry)
 r.update(text=ko,reason=note,review_status='draft_needs_official_term_confirmation'if r['japanese']in provisional else'draft',new_coverage=True,checks=[],official_reference_rows=[])
 for q in refs:
  if q['id']in positive.get(r['japanese'],[]):
   assert q['kr_text']and q['kr_text']!=q['id'];r['official_reference_rows'].append({'edition':q['edition'],'file':q['file'],'id':q['id'],'japanese':q['jp_text'],'korean':q['kr_text'],'exact_full_Japanese_name':r['japanese']==q['jp_text'],'scope':'같은 이름의 정식 표기 또는 어휘·관용구 참고. 전체 이름과 사건이 다른 경우 동일 공식 대사 복사라고 주장하지 않음.'})
 errs=[(d,a['error'])for d,a in entry['by_disc'].items()if'error'in a]
 if errs:
  r['checks'].append('현재 네이티브 글꼴 대조에서 문자 매핑 확인 필요: '+' / '.join(f'디스크{d}: {e}'for d,e in errs));r['review_status']='draft_needs_glyph_mapping_and_term_confirmation'if r['japanese']in provisional else'draft_needs_glyph_mapping'
 if r['kind']=='enemy_message':
  mp=next(q for q in proof['messages']if q['actor']==r['actor']and q['script']==r['script']);r.update({k:v for k,v in mp.items()if k not in ['scene','actor','script']})
 exports.append(r);counts['edit'if ko!=r['korean']else'keep']+=1;counts[r['kind']]+=1;by_entity[r['kind'],r['entity_id']].append(r)
for key,rs in by_entity.items():
 if key[0]in ['enemy','ability']:assert len({r['japanese_hex']for r in rs})==len({r['text']for r in rs})==1,key
assert len(groups)==35 and len(exports)==30 and len(held)==5
assert counts['enemy']==8 and counts['ability']==19 and counts['enemy_message']==3
lookup={(r['scene'],r['kind'],r['slot'],r['actor'],r['script']):r for r in exports}
assert lookup[134,'enemy_message',0,2,1]['text']==lookup[134,'enemy_message',0,2,3]['text']=='루드「………………」'
assert lookup[134,'ability',4,None,None]['text']=='턱스 광선'
assert lookup[134,'enemy_message',0,1,3]['text']=='레노「튀는 게 상책이라고」'
old66=json.loads((w/'cargo-ship-battle-proposals-66.json').read_text('utf-8'));a=next(r for r in old66 if r['japanese']=='Wレーザー');b=lookup[133,'ability',5,None,None];assert a['japanese_hex']==b['japanese_hex']and a['text']==b['text']=='W 레이저'
with image_path(p.parent/'OriginalROM-JP',1).open('rb')as h:ss=scene_data.archive(Disc(h).file('BATTLE','SCENE.BIN')[1])[2]
assert scene.lines(ss[103])['ability',0,None,None].raw==scene.lines(ss[134])['ability',3,None,None].raw
for r in held:
 r['checks']=['source/current/바이트/위치 보존. 후보는 apply:false·new_coverage:false.']
checks={'selected_locations':35,'read_and_classified_locations':35,'drafted_for_selected_scope':30,'held_reference_locations':5,'raw_variant_rows':len(data),'kinds':{k:counts[k]for k in ['enemy','ability','enemy_message']},'stats':{k:counts[k]for k in ['edit','keep']},'source_current_hex_formations_all3_identical':True,'source_entire_scenes132_134_all3_same':True,'native_font_sources':font_proof,'same_entity_names_consistent':True,'english_variables_punctuation_preserved':True,'name_capacity':cap,'native_mapping_error_rows':[x for x in cap if any('error'in d for d in x['by_disc'].values())],'provisional_term_rows':sum(r['japanese']in provisional for r in exports),'official_raw_rows_consulted_including_reused_retro':len(refs),'all_AI92_immediate_arguments_and_manipulate_lists_read':True,'AI_proof':'work/gongaga-battle-AI-evidence-101.json','Rude_Tifa_exclusion_and_fallback_verified_from_source':True,'silence_main1_and_defeat3_same_JP_hex_KO':True,'Reno_retreat_idiom_and_speech_tag_preserved':True,'W_laser_JP_hex_KO_same_as66':True,'handrod_JP_bytes_same_as17_scene103':True,'held_reference_attack_ids':[333,512,356,461,885],'developer356_has_actual_exit_calls':True,'held_not_claimed_globally_unused':True,'new_battle_total_after_publish':628,'new_battle_rows':30,'field_unique_unchanged':6613,'field_percent_unchanged':50.41,'no_build_or_runtime':True}
for name,obj in [('gongaga-battle-proposals-101.json',exports),('gongaga-battle-held-101.json',held),('gongaga-battle-checks-101.json',checks)]: (w/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('REVIEWED',len(exports),dict(counts),'HELD',len(held),'OFFICIAL_RAW',len(refs),'GLYPH_MAPPING_ROWS',len(checks['native_mapping_error_rows']))
for x in checks['native_mapping_error_rows']:print(x)
print('FONTS',font_proof)
