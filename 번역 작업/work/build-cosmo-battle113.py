from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
import json,re,sys
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(p/'tools'))
from common.disc import Disc,PatchedDisc,image_path
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'));data=[json.loads(l)for l in(w/'cosmo-battle-113/scene-lines.jsonl').read_text('utf-8').splitlines()];groups=defaultdict(list)
for r in data:groups[tuple(r[k]for k in ['scene','kind','slot','actor','script'])].append(r)
choices=load('cosmo-battle-decisions-113.json');refs=load('cosmo-battle-official-references-113.json');proof=load('cosmo-battle-AI-evidence-113.json');font=read_glyph_source(dialogue_source(p));assert set(choices)=={r['japanese']for r in data}
positive={'ギ族の亡霊':['$C2910_MAIN_6100_0100_00_bgh'],'スティンガー':['$Item_W_TSW_0005'],'ギ・ナタタク':['$C2910_MAIN_7700_3400_00_ntk'],'死の宣告':['$status_icon_name_028'],'ホールトウィップ':['$bt_BloodTaste_Drain'],'ドレイン':['$bt_BrainPod_DrainHP'],'ファイラ':['$bt_HedgehogPie_TripleFira'],'アスピル':['$bt_PC0003_Burst001'],'デバリア':['$M_MAG_011_atk001']}
provisional={'ステルシーステップ','スティンガー','ソウルファイア','トリプルアタック','毒のキバ','ホールトウィップ','くしざし','地獄のヤリ','スティング','スティングボム','乱れ突き','ドレイン'}
codes_by_disc={};font_proof=[]
for d in [1,2,3]:
 with image_path(p.parent/'OriginalROM-JP',d).open('rb')as j,image_path(p.parent/'OriginalROM',d).open('rb')as k:
  jp=Disc(j).file('INIT','WINDOW.BIN')[1];base=Disc(k).file('INIT','WINDOW.BIN')[1];current=PatchedDisc(k,(p.parent/RELEASE/f'FF7-Korean-Revision-Disc{d}.ppf').read_bytes()).file('INIT','WINDOW.BIN')[1]
  base_codes,_=scene.battle_codes(base,jp,font);codes,_=scene.battle_codes(current,jp,font);codes_by_disc[d]=codes
  font_proof.append({'disc':d,'base_window_sha256':sha256(base).hexdigest(),'current_window_sha256':sha256(current).hexdigest(),'base_and_current_native_codes_same':base_codes==codes,'base_code_count':len(base_codes),'current_code_count':len(codes)})
usage={}
for n,info in proof['scenes'].items():
 used={};manip={v for a in info['enemy_records']for v in a['manipulate_berserk_attack_ids']}
 for key in ['scripts','formation_scripts']:
  for s in info[key]:
   assert s['message_93_count']==0
   for call in s['calls_92']:
    q=call['immediate_last_two_pushes'];assert q is not None
    if q['mode']==32:used.setdefault(q['value'],[]).append({'bank':key,'entries':s['entries'],'at':call['at'],'offset_in_scene':call['offset_in_scene']})
 usage[int(n)]={'AI_calls':used,'manipulate_berserk_ids':sorted(manip)}
exports=[];held=[];capacity=[];counts=Counter();by_entity=defaultdict(list)
for key,rs in groups.items():
 for f in ['japanese','korean','japanese_hex','patched_hex','entity_id','formations','status']:assert all(r[f]==rs[0][f]for r in rs),(key,f)
 r=dict(rs[0]);r['discs']=sorted({d for q in rs for d in q['discs']});assert r['discs']==[1,2,3]and r['status']=='editable'
 ko,note=choices[r['japanese']];u=usage[r['scene']];called=r['entity_id']in u['AI_calls'];manipulated=r['entity_id']in u['manipulate_berserk_ids']
 r.update(apply=False,current_basis_disc=1,current_by_disc={str(d):q['korean']for q in rs for d in q['discs']},same_selected_source_current_hex_all3=True)
 if r['kind']=='ability':
  r['source_usage_evidence']={'AI_calls':u['AI_calls'].get(r['entity_id'],[]),'in_selected_manipulate_berserk_table':manipulated,'runtime_display_verified':False}
  if not called and not manipulated:
   assert r['scene']==138 and r['entity_id']==548
   r.update(text='',candidate_text=ko,reason='소울 파이어 저장 목록의548은 선택 원본 AI의 모든92호출과 조종/버서크 목록에서 직접 사용을 확인하지 못해 보류.924·925의 같은 일본어는 실제 호출이 있으므로 빙의로 번역. 전역 미사용·절대 노출 없음이라고 단정하지 않음.',new_coverage=False,review_status='held_stored_name_no_selected_AI_or_manipulate_call');held.append(r);continue
 assert re.findall(r'[A-Za-z]+',r['japanese'])==re.findall(r'[A-Za-z]+',ko)
 assert re.findall(r'\{[^}]+\}',r['japanese'])==re.findall(r'\{[^}]+\}',ko)
 assert re.findall(r'[「」!?()…:]',r['japanese'])==re.findall(r'[「」!?()…:]',ko)
 cap={'scene':r['scene'],'kind':r['kind'],'slot':r['slot'],'entity_id':r['entity_id'],'by_disc':{}}
 for d,codes in codes_by_disc.items():
  try:
   n=len(scene.encode(ko,bytes.fromhex(r['japanese_hex']),codes,str(key)));assert n<32,(key,d,n);cap['by_disc'][str(d)]={'encoded_bytes':n,'limit_with_terminator':32}
  except ValueError as e:cap['by_disc'][str(d)]={'error':str(e)}
 capacity.append(cap)
 r.update(text=ko,reason=note,review_status='draft_needs_official_term_confirmation'if r['japanese']in provisional else'draft',new_coverage=True,checks=[],official_reference_rows=[])
 for q in refs:
  if q['id']in positive.get(r['japanese'],[]):
   name_actor=r['kind']=='enemy'and r['japanese']==q['jp_actor']and ko==q['kr_actor']
   r['official_reference_rows'].append({'edition':q['edition'],'file':q['file'],'id':q['id'],'jp_actor':q['jp_actor'],'kr_actor':q['kr_actor'],'japanese':q['jp_text'],'korean':q['kr_text'],'exact_full_Japanese_name':r['japanese']==q['jp_text'],'name_confirmed_by_matching_actor':name_actor,'scope':'원시 전체 명칭 일치·같은 화자명 확인·다른 대상의 구성 어휘 참고를 구별.'})
 if r['japanese']=='ニーズヘッグ':r['related_title_name_evidence']=load('cosmo-battle-related-title-name-113.json')
 if r['entity_id']in [813,334]:r['checks'].append('원본 AI 실제 호출 확인. 내부 기술명과 실제 화면에 표시되는 이름은 구별하며 구동 검수 남음.')
 errors=[(d,a['error'])for d,a in cap['by_disc'].items()if'error'in a]
 if errors:r['checks'].append('현재 네이티브 글꼴 매핑 첫 실패: '+' / '.join('디스크'+d+': '+e for d,e in errors));r['review_status']='draft_needs_glyph_mapping_and_term_confirmation'if r['japanese']in provisional else'draft_needs_glyph_mapping'
 exports.append(r);counts['edit'if ko!=r['korean']else'keep']+=1;counts[r['kind']]+=1;by_entity[r['kind'],r['entity_id']].append(r)
for key,rs in by_entity.items():assert len({r['japanese_hex']for r in rs})==len({r['text']for r in rs})==1,key
assert len(groups)==41 and len(exports)==40 and len(held)==1 and counts['enemy']==11 and counts['ability']==29
old=next(r for r in load('lower-junon-battle-proposals.json')if r['japanese']=='消える');new=next(r for r in exports if r['entity_id']==334);assert old['japanese_hex']==new['japanese_hex']and old['text']==new['text']=='사라지기'
keys={tuple(r[k]for k in ['scene','kind','slot','actor','script'])for r in exports}
for f in w.glob('*proposals*.json'):
 if f.name=='cosmo-battle-proposals-113.json':continue
 try:prior=json.loads(f.read_text('utf-8-sig'))
 except ValueError:continue
 if isinstance(prior,list):assert not keys&{tuple(r.get(k)for k in ['scene','kind','slot','actor','script'])for r in prior if isinstance(r,dict)},f.name
assert {r['text']for r in exports if r['japanese']=='乗り移り'}=={'빙의'}
checks={'selected_locations':41,'drafted_locations':40,'held_locations':1,'raw_variant_rows':len(data),'stats':{k:counts[k]for k in ['edit','keep']},'kinds':{k:counts[k]for k in ['enemy','ability']},'source_current_hex_formations_all3_equal':True,'source_entire_scenes135_138_all3_equal':True,'AI_all92_immediate_arguments_checked':True,'AI_93_messages':0,'AI_usage':usage,'held_attack_ids':[548],'native_font_sources':font_proof,'name_capacity':capacity,'native_mapping_error_rows':[q for q in capacity if any('error'in a for a in q['by_disc'].values())],'official_raw_rows_read':9,'same_id_name_bytes_and_translation_consistent':True,'same334_JP_hex_KO_as_lower_junon':True,'punctuation_numbers_controls_english_preserved':True,'proper_name_middle_dot_conversion':'ギ・ナタタク는 공식 기 나타타쿠의 어절 띄어쓰기 사용.原표시 제어 코드가 아닌 일본어 이름 내부 부호.','provisional_term_locations':sum(r['japanese']in provisional for r in exports),'new_battle_rows':40,'new_battle_total_after_publish':668,'field_unique_unchanged':7062,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
for n,obj in [('cosmo-battle-proposals-113.json',exports),('cosmo-battle-held-113.json',held),('cosmo-battle-checks-113.json',checks)]: (w/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(' 초안',len(exports),'분류',dict(counts),'보류',len(held),'글리프 첫실패',len(checks['native_mapping_error_rows']))
for q in checks['native_mapping_error_rows']:print(q['scene'],q['kind'],q['slot'],q['by_disc'])
