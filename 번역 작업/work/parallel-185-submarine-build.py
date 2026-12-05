from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
import json,re,csv,sys
project_root=Path(r'C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업')
w=project_root/'work'; pre='parallel-185-submarine-'
load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
write=lambda n,obj:(w/(pre+n)).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
hashfile=lambda p:sha256(p.read_bytes()).hexdigest()
assignment=load('parallel-translation-assignments-185187.json')
scope=assignment['jobs']['185']['maps']
keys={(f,i) for f,ids in scope.items() for i in ids}
data={d:load(pre+f'disc{d}.json') for d in [1,2,3]}
idx={d:{(f,r['string_id']):r for f,rs in obj.items() for r in rs} for d,obj in data.items()}
plans={}
for label in 'abc':
 field=None
 for line in (w/(pre+f'plan-{label}.txt')).read_text('utf-8-sig').splitlines():
  if line.startswith('['):field=line[1:-1]
  else:
   sid,text,reason=line.split('|',2); key=(field,int(sid));assert key not in plans
   plans[key]={'text':text.replace('↵','\n'),'reason':reason}
assert len(plans)==142 and set(plans)==keys
assert {(f,r['string_id']) for f,rs in data[1].items() for r in rs if r['original_references']}==keys
pipeline=Path(r'C:\Users\JO\Desktop\FF7PS1-Edit\Pipeline')
sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
helper=(w/'build-events-batch147.py').read_text('utf-8-sig')
exec(helper[helper.index('font=read_glyph_source'):helper.index('load=lambda n:')])
strip=lambda t:re.sub(r'\{[^{}]*\}','',t)
protected=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+．]',strip(t).replace('、',',').replace('。','.').replace('・','·'))
margins=lambda t:[(len(l)-len(l.lstrip(' ')),len(l)-len(l.rstrip(' '))) for l in t.split('\n')]
latin=lambda t:re.findall('[A-Za-z]+',strip(t))
refsroot=pipeline/'원본자료'/'리메이크-리버스'; refs=[]; refcounts={}; refhash={}
for ed in ['Remake','Rebirth']:
 p=refsroot/(ed+'.csv');refhash[ed]=hashfile(p)
 with p.open(encoding='utf-8-sig',newline='') as fh: records=list(csv.DictReader(fh))
 refcounts[ed]=len(records)
 refs.extend(dict(edition=ed,csv_record=i,**r) for i,r in enumerate(records,2))
valid=lambda r:bool(re.search('[가-힣]',r['kr_text']))
refids=['$help_message_0022_0001','$help_message_0022_0001_p','$help_message_0022_0002','$pv_town7_bike0b0030_0040_cld_0','$pv_town7_bike0b1010_0040_cld_0','$pv_pslm7_0360_0090_yfi_0','$ev_psbl0_0020_0020_yfi_0','$C3210_MAIN_1730_0500_00_cid','$CHADL_QST_06_1600_0200_00_cld','$C2210_MAIN_0800_1200_00_rgs','$CHADL_QST_04_1900_0600_00_tsu','$name_ren','$ev_slum7_4620_0090_tsu_0','$ev_slum7_4620_0110_cld_0','$C1910_MAIN_0410_0300_00_skm','$C1910_MAIN_0500_0200_00_skm']
refids += ['$COSME_QST_01_0700_'+z+'_00_'+actor for z,actor in [('0100','cld'),('0200','yfi'),('0300','cld'),('0400','yfi'),('0500','yfi')]]
refids += ['$C1910_MAIN_0700_'+z+'_00_'+actor for z,actor in [('0200','cld'),('0300','cld'),('0400','cld'),('0500','cld'),('0600','cld'),('0700','skm'),('0800','sep'),('0900','cld')]]
candidatekeys={(q['edition'],q['file'],q['id']) for key in keys for q in idx[1][key]['modern_candidates']}
selected=[r for r in refs if valid(r) and (r['id'] in refids or (r['edition'],r['file'],r['id']) in candidatekeys)]
rawmatches=[]
for key in sorted(keys):
 j=idx[1][key]['japanese']
 body=re.sub(r'^\{[^{}]*\}\n','',j).removeprefix('「').removesuffix('」')
 exact=[r for r in refs if r['jp_text']==body and valid(r)]
 if exact:rawmatches.append({'field':key[0],'id':key[1],'raw_body':body,'candidates':exact,'decision':'원시 글자 동일 후보. 역할/상대/사건을 별도로 읽으며 일반 문구만으로 동일 사건이라고 확정하지 않음.'})
checks={'rows':142,'stats':dict(Counter('keep' if plans[k]['text']==idx[1][k]['korean'] else 'edit' for k in keys)),'control_failures':[],'punctuation_failures':[],'margins_failures':[],'latin_failures':[],'digits_failures':[],'waves_failures':[],'alignment_failures':[],'untranslated_failures':[],'ASK_calls':[],'acquisitions':[],'width_warnings':[]}
rows=[]
for field,ids in scope.items():
 for sid in ids:
  key=(field,sid);r=idx[1][key];j=r['japanese'];t=plans[key]['text']
  assert all(idx[d][key]['japanese']==j and idx[d][key]['japanese_hex']==r['japanese_hex'] and idx[d][key]['original_references']==r['original_references'] for d in idx)
  for name,fn in [('control_failures',protected),('punctuation_failures',punct),('margins_failures',margins),('latin_failures',latin)]:
   if fn(j)!=fn(t):checks[name].append({'field':field,'id':sid,'source':fn(j),'draft':fn(t)})
  if re.findall(r'\d+',strip(j))!=re.findall(r'\d+',strip(t)):checks['digits_failures'].append(key)
  if j.count('〜')!=t.count('〜'):checks['waves_failures'].append(key)
  if key in [('SUBIN_1B.DAT',42),('SUBIN_1B.DAT',43)] and re.findall(r' {2,}',j)!=re.findall(r' {2,}',t):checks['alignment_failures'].append(key)
  if re.search('[ぁ-ヺ一-龯]',t):checks['untranslated_failures'].append(key)
  checks['ASK_calls'].extend(dict(field=field,string_id=sid,**a) for a in r['ask'])
  if '手にいれた!' in j:
   assert t.endswith('손에 넣었다!')
   checks['acquisitions'].append({'field':field,'string_id':sid,'MES_refs':r['original_references'],'text':t})
  original=[z[1][2] for d in idx for z in idx[d][key]['reference_windows'] if z and z[1]]
  current=[z['width'] for d in idx for z in idx[d][key]['patched_windows']]
  original_min=min(original) if original else None
  current_min=min(current) if current else None
  minimum=min(original+current,default=320);px=width(t);reviewchecks=[]
  if px>minimum or (t!=r['korean'] and px>minimum-16):
   checks['width_warnings'].append({'field':field,'string_id':sid,'estimated_max_line_px':px,'original_min_window_px':original_min,'current_min_window_px':current_min,'minimum_px':minimum})
   reviewchecks.append(f'폭 추정 {px}px / 원본 창 {original_min}px / 현행 창 {current_min}px / 두 창 최소 {minimum}px. 축약·줄·창 변경 없이 표시 검수 보류.')
  currents={str(d):idx[d][key]['korean'] for d in idx}
  if len(set(currents.values()))>1:reviewchecks.append('현행 해독문이 디스크별로 다름. 원형을 current_by_disc에 보존하며 실제 화면 오류라고 단정하지 않음.')
  if '古代種の鍵' in j or '神羅の最新潜水艦' in j:reviewchecks.append('전체 물건명의 직접 공식 한국어 출전 미확보. 기존 프로젝트/원문의 조합을 따른 잠정 표기.')
  if key==('SUBIN_1B.DAT',15):reviewchecks.append('실제 원문 レノ. 앞 SEMKIN6/49의ルード와 임의 통일하지 않음.')
  if key==('SUBIN_1B.DAT',34):reviewchecks.append('찬탄인지 건조한 빈정거림인지는 음성 없는 문구만으로 확정하지 않음.')
  if key==('SUBIN_1B.DAT',80):reviewchecks.append('耳앞4회 더듬기와ツーン의 표현용ー·두〜를 보존한 초안. 자연스러운 비명 호흡/표시 검수 필요.')
  if key==('SUBIN_3.DAT',10):reviewchecks.append('ねらいははずさない의 부정을 조준하지 않는다로 역전하지 않음. 실제 탈출 물리를 검증했다는 뜻이 아님.')
  applicable=[]
  for ref in selected:
   rid=ref['id']
   if ('ロックオン' in j and rid=='$help_message_0022_0001') or ('古代種' in j and rid=='$ev_slum7_4620_0110_cld_0') or ('ヒュージマテリア' in j and rid=='$C2210_MAIN_0800_1200_00_rgs') or ('エアポート' in j and rid=='$CHADL_QST_04_1900_0600_00_tsu') or ('ドック' in j and rid=='$CHADL_QST_06_1600_0200_00_cld') or ('レノ' in j and rid=='$name_ren'):applicable.append(ref)
   if key==('SUBIN_1B.DAT',22) and rid=='$JUNOE_QST_02_0300_0200_00_blt':applicable.append(ref)
   if key==('SUBIN_3.DAT',10) and rid=='$C3320_MAIN_0500_0200_00_cld':applicable.append(ref)
   if key in [('SUBIN_1B.DAT',9),('SUBIN_1B.DAT',18),('SUBIN_1B.DAT',35),('SUBIN_1B.DAT',98)] and rid in ['$C1910_MAIN_0700_0500_00_cld','$pv_town7_bike0b0030_0040_cld_0']:applicable.append(ref)
  rows.append({'field':field,'discs':[1,2,3],'string_id':sid,'japanese':j,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':currents['1'],'current_by_disc':currents,'current_hex_by_disc':{str(d):idx[d][key]['patched_hex'] for d in idx},'current_windows_by_disc':{str(d):idx[d][key]['patched_windows'] for d in idx},'original_reference_windows_by_disc':{str(d):idx[d][key]['reference_windows'] for d in idx},'current_references_by_disc':{str(d):idx[d][key]['patched_references'] for d in idx},'text':t,'reason':plans[key]['reason'],'checks':reviewchecks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':applicable,'reading_evidence':pre+'evidence.json','status':'draft','speaker_review_held':False,'final_wording_held':any('폭 추정' in s for s in reviewchecks),'apply':False})
checks['current_text_variant_ids']=[list(k) for k in sorted(keys) if len({idx[d][k]['korean'] for d in idx})>1]
checks['same_text_hex_variant_ids']=[list(k) for k in sorted(keys) if len({idx[d][k]['korean'] for d in idx})==1 and len({idx[d][k]['patched_hex'] for d in idx})>1]
checks['unmapped_current_glyphs']=[list(k)+[d] for d in idx for k in keys if idx[d][k]['unmapped_korean_glyphs']]
checks['width_missing_metric_characters']=sorted({ch for r in rows for ch in strip(r['text']) if ch not in widths and ch!='\n'})
checks['hard_width_warning_count']=sum(z['estimated_max_line_px']>z['minimum_px'] for z in checks['width_warnings'])
checks['source_JP_hex_refs_equal_all3']=True
checks['ASK_rows']=len({(z['field'],z['string_id']) for z in checks['ASK_calls']})
checks['acquisition_rows']=len(checks['acquisitions'])
checks['acquisition_MES_calls']=sum(len(z['MES_refs']) for z in checks['acquisitions'])
dup=defaultdict(list)
for r in rows:dup[r['japanese']].append(r)
duplicates=[]
for jp,rr in dup.items():
 if len(rr)>1:
  assert len({r['text'] for r in rr})==1
  duplicates.append({'coordinates':[[r['field'],r['string_id']] for r in rr],'japanese':jp,'korean':rr[0]['text']})
shared=load('parallel-183-underwater-reactor-suggestions.json')
share=next(r for r in shared if r['field']=='JUNIN6.DAT' and r['string_id']==1)
save=next(r for r in rows if r['field']=='SUBIN_2B.DAT' and r['string_id']==6)
assert save['japanese']==share['japanese'] and save['text']==share['text']
cache_names=[pre+f'{kind}disc{d}.json' for d in idx for kind in ['','topology-','scripts-']]
scripts={d:load(pre+f'scripts-disc{d}.json') for d in idx}
focus={'SUBIN_1A.DAT':[1,2,3,4,5,8,9,12,14],'SUBIN_1B.DAT':[3,4,6,7,9,18,35,36,37,39,44,55,56,58,59,67,74,75,85,86,95,97,98,99,100,102,103,104,105,106],'SUBIN_2A.DAT':[1,2,3,4,6,7],'SUBIN_2B.DAT':[1,2,3,4,5],'SUBIN_3.DAT':[1,9,10]}
excerpts=[]
for field,ids in focus.items():
 ls=scripts[1][field].splitlines()
 for sid in ids:
  for ref in idx[1][field,sid]['original_references'][:2]:
   pos=next(z for z,l in enumerate(ls) if l.startswith(ref['script_offset'][2:]+':'))
   excerpts.append({'field':field,'id':sid,'reference':ref,'disassembly':'\n'.join(ls[max(0,pos-5):pos+8])})
contextfile=pipeline/'검수·보관'/'Text-Review'/'field-lines.jsonl'
context=[]
with contextfile.open(encoding='utf-8-sig') as fh:
 for line in fh:
  r=json.loads(line)
  if r['original_references'] and ((r['field']=='FSHIP_4.DAT' and r['string_id'] in [62,63,65,67]) or (r['field']=='TRACKIN.DAT' and r['string_id']==23) or (r['field']=='TRACKIN2.DAT' and r['string_id']==3)):
   context.append({k:r[k] for k in ['field','string_id','discs','japanese','original_references']})
unread={f:sorted(r['string_id'] for r in rs if (f,r['string_id']) not in keys) for f,rs in data[1].items()}
topology={str(d):load(pre+f'topology-disc{d}.json') for d in idx}
evidence={'task':185,'scope':scope,'direct_rows':142,'stored_slots':sum(len(rs) for rs in data[1].values()),'excluded_unread_slots':unread,'all142_JP_and_D1_read':True,'D2_D3_35_variant_rows_read':True,'readonly_cache_sha256':{n:hashfile(w/n) for n in cache_names},'source_current_topology':topology,'reference_files':{'paths':{ed:str(refsroot/(ed+'.csv')) for ed in refcounts},'records_scanned':refcounts,'sha256':refhash,'all52190_rows_literary_read':False,'selected_rows_read':selected},'whole_raw_body_candidates':rawmatches,'candidate_decisions':[{'field':f,'id':i,'source':idx[1][f,i]['japanese'],'candidates':idx[1][f,i]['modern_candidates'],'decision':'인사/반응/안심의 일반 문구 또는 다른 장면의 시스템 선택. 원시 어휘·실제 상대/사건을 별도로 보고 같은 잠수함 사건의 정식 전문으로 확정하지 않음.'} for f,i in sorted(keys) if idx[1][f,i]['modern_candidates']],'same_JP_within185':duplicates,'same_published_save_JP_KR':{'own':['SUBIN_2B.DAT',6],'published':['JUNIN6.DAT',1],'JP_equal':True,'KR_equal':True,'source_file_sha256':hashfile(w/'parallel-183-underwater-reactor-suggestions.json')},'script_scope':{'script_characters':{f:len(s) for f,s in scripts[1].items()},'whole_scripts_human_read':False,'selected_reference_surroundings_read':excerpts,'additional_intervals_read':[{'field':'SUBIN_1B.DAT','from':'0x0a10','to':'0x0bc0'},{'field':'SUBIN_1B.DAT','from':'0x1520','to':'0x1570'},{'field':'SUBIN_1A.DAT','from':'0x0830','to':'0x0940'}],'scripts3_equal':scripts[1]==scripts[2]==scripts[3],'all_state_variables_semantically_resolved':False},'original_motion_context_only':context,'motion_source_path':str(contextfile),'motion_source_sha256':hashfile(contextfile),'published_training_context_read':{'file':str(project_root/'outputs'/'48-주논-공항-대기실과-환영-환송-훈련.md'),'coordinates':['JUNIN1A.DAT/59','JUNIN1A.DAT/73'],'raw_quote73':'いつか実戦でこのスペシャルポーズを\n 決めるであります!','KR73':'언젠가 실전에서 이 스페셜 포즈를\n 멋지게 취하겠습니다!','scope':'rg에서 반환된 좌표/JP/KR·근거를 직접 읽음. outputs48전체 통독이라고 주장하지 않음.','sha256':hashfile(project_root/'outputs'/'48-주논-공항-대기실과-환영-환송-훈련.md')},'follow_me_comparison':'기존 원본 색인에서 オレにつづけ가 활성 참조로 나오는 것은 SUBIN2B/3의 이 발화였다. 열차 회고는5의 본문이 명시하나3을 시작 대사의 글자 그대로 재현이라고 주장하지 않음.','web_sources_reused':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','scope':'앞선 작업에서 직접 읽은 공식 원작 개요와 클라우드의 정체·바레트의 동기. 이번 세부 해석은 로컬 원문 근거.'}],'held_terms':['神羅の最新潜水艦 전체 물건명','古代種の鍵 전체 물건명','潜水艦・ブリッジ 전체 장소명의 직접 공식 한국어 출전'],'same_event_official_full_transplants_confirmed':0,'source_readonly_no_ROM_build_or_execution':True,'apply':False}
write('suggestions.json',rows);write('official-references.json',selected);write('checks.json',checks);write('evidence.json',evidence)
print(json.dumps({'rows':len(rows),'stats':checks['stats'],'failures':{k:v for k,v in checks.items() if k.endswith('failures')},'variants':len(checks['current_text_variant_ids']),'hexonly':len(checks['same_text_hex_variant_ids']),'ASK':checks['ASK_rows'],'acquisition_rows':checks['acquisition_rows'],'acquisition_MES_calls':checks['acquisition_MES_calls'],'width_warnings':len(checks['width_warnings']),'hard_width':checks['hard_width_warning_count'],'missing_metric':checks['width_missing_metric_characters'],'official_rows':len(selected),'same_JP_groups':len(duplicates),'unread':unread,'raw_body_candidates':[(r['field'],r['id'],len(r['candidates'])) for r in rawmatches]},ensure_ascii=False,indent=2))
