from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,re,csv,sys
base=Path(r'C:\Users\JO\Desktop\FF7PS1-Edit\번역 작업');w=base/'work';pre='parallel-180-mideel-hospital-';load=lambda n:json.loads((w/n).read_text('utf-8-sig'));put=lambda n,o:(w/(pre+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');hashfile=lambda p:sha256(p.read_bytes()).hexdigest();pipeline=Path(r'C:\Users\JO\Desktop\FF7PS1-Edit\Pipeline');scope={'ITHOS.DAT':[i for i in range(89)if i!=65],'ITMIN1.DAT':list(range(6)),'ITMIN2.DAT':list(range(11))};scopekeys={(f,i)for f,ids in scope.items()for i in ids};data={d:load(pre+f'disc{d}.json')for d in [1,2,3]};idx={d:{(f,r['string_id']):r for f,rs in x.items()for r in rs}for d,x in data.items()};P={};f=None
for line in (w/(pre+'plan.txt')).read_text('utf-8-sig').splitlines():
 if line.startswith('['):f=line[1:-1]
 else:
  i,t,n=line.split('|',2);key=(f,int(i));assert key not in P;P[key]={'text':t.replace('↵','\n'),'reason':n}
assert set(P)==scopekeys and len(P)==105
assert {(f,r['string_id'])for f,rs in data[1].items()for r in rs if r['original_references']}==scopekeys
sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
script=(w/'build-events-batch147.py').read_text('utf-8-sig');exec(script[script.index('font=read_glyph_source'):script.index('load=lambda n:')])
protect=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
strip=lambda t:re.sub(r'\{[^{}]*\}','',t)
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',strip(t).replace('、',',').replace('。','.').replace('・','·'))
margins=lambda t:[(len(l)-len(l.lstrip(' ')),len(l)-len(l.rstrip(' ')))for l in t.split('\n')]
latin=lambda t:re.findall('[A-Za-z]+',strip(t))
refsroot=pipeline/'원본자료'/'리메이크-리버스';refs=[];refcounts={};refhash={}
for ed in ['Remake','Rebirth']:
 p=refsroot/(ed+'.csv');refhash[ed]=hashfile(p)
 with p.open(encoding='utf-8-sig',newline='')as fh:rs=list(csv.DictReader(fh))
 refcounts[ed]=len(rs);refs.extend(dict(edition=ed,csv_record=i,**r)for i,r in enumerate(rs,2))
valid=lambda r:bool(re.search('[가-힣]',r['kr_text']))
# Candidate keys retain original raw JP/KR; no normalization result is proof of identical wording.
candidatekeys={(q['edition'],q['file'],q['id'])for key in scopekeys for q in idx[1][key]['modern_candidates']}
termids=['$C2210_MAIN_0500_0200_00_cld','$C2210_MAIN_0500_0300_00_cld','$C2510_MAIN_2800_0700_00_red','$C3340_MAIN_0500_0100_00_set','$menu_Loading_Character_Soldier_Title','$item_elixir']
selected=[];contexts=[]
for ed in ['Remake','Rebirth']:
 edrows=[r for r in refs if r['edition']==ed]
 for k,r in enumerate(edrows):
  term='魔晄中毒' in r['jp_text'];memory=r['jp_actor']=='ティファ' and bool(re.search('思い出|記憶',r['jp_text']));generic=r['jp_text']=='うん……';candidate=(r['edition'],r['file'],r['id'])in candidatekeys
  if valid(r)and(term or memory or generic or candidate or r['id']in termids):selected.append(r)
  if valid(r)and generic and r['jp_actor']=='ティファ':contexts.extend(edrows[max(0,k-1):k+2])
# Read supporting contexts for the exact generic Tifa response, not modern scene matches.
rawmatches=[]
for key in sorted(scopekeys):
 jp=idx[1][key]['japanese'];body=re.sub(r'^\{[^{}]*\}\n','',jp).removeprefix('「').removesuffix('」');rs=[r for r in refs if r['jp_text']==body and valid(r)]
 if rs:rawmatches.append({'field':key[0],'id':key[1],'raw_body':body,'candidates':rs,'decision':'53의うん……는 공통 응답. 같은 티파 후보의 인접 문맥은 신라/위험 회피/서로의 정체 의심/검은 망토/회상/잭스 기억으로 이번 병원 동료의 재방문 배웅과 다름. 다른 화자의 일반 응답도 이번 전문 재현으로 확정하지 않음.'})
checks={'direct_rows':105,'stats':dict(Counter('keep'if P[k]['text']==idx[1][k]['korean']else'edit'for k in scopekeys)),'control_failures':[],'punctuation_failures':[],'margin_failures':[],'latin_failures':[],'number_failures':[],'wave_failures':[],'untranslated_failures':[],'ask_calls':[],'acquisitions':[],'width_warnings':[]}
rows=[]
for f,ids in scope.items():
 for i in ids:
  k=(f,i);r=idx[1][k];t=P[k]['text'];j=r['japanese'];assert all(idx[d][k]['japanese']==j and idx[d][k]['japanese_hex']==r['japanese_hex'] and idx[d][k]['original_references']==r['original_references']for d in idx)
  for key,fn in [('control_failures',protect),('punctuation_failures',punct),('margin_failures',margins),('latin_failures',latin)]:
   if fn(j)!=fn(t):checks[key].append({'field':f,'id':i,'source':fn(j),'draft':fn(t)})
  if re.findall(r'\d+',strip(j))!=re.findall(r'\d+',strip(t)):checks['number_failures'].append(k)
  if j.count('〜')!=t.count('〜'):checks['wave_failures'].append(k)
  if re.search('[ぁ-ヺ一-龯]',t):checks['untranslated_failures'].append(k)
  asks=[dict(field=f,string_id=i,**z)for z in r['ask']];checks['ask_calls']+=asks
  if '手にいれた!'in j or'手に入れた!'in j:
   checks['acquisitions'].append({'field':f,'string_id':i,'text':t});assert t.endswith('손에 넣었다!')
  current_widths=[z['width']for z in r['patched_windows']];original_widths=[z[1][2]for z in r['reference_windows']if z and z[1]];windows=current_widths+original_widths;win=min(windows)if windows else 320;original_min=min(original_widths)if original_widths else None;current_min=min(current_widths)if current_widths else None;px=width(t);rc=[]
  if px>win or(t!=r['korean']and px>win-16):
   checks['width_warnings'].append({'field':f,'id':i,'estimated_max_line_px':px,'minimum_existing_window_px':win,'original_min_window_px':original_min,'current_min_window_px':current_min});rc.append(f'폭 추정 {px}px / 원본 창 {original_min}px / 현행 창 {current_min}px / 두 창 최소 {win}px. 문구를 줄이거나 줄·창을 바꾸지 않고 표시 검수 보류.')
  cur={str(d):idx[d][k]['korean']for d in idx}
  if len(set(cur.values()))>1:rc.append('현재 해독문은3장마다 다름. 디스크별 원형을 저장하며 실제 화면 오류로 단정하지 않음.')
  if f=='ITHOS.DAT'and i==0 or f.startswith('ITMIN')and i==0:rc.append('ミディール·治療所 명칭의 직접 공식 한국어 행 미확보. 프로젝트의 미딜/치료소 잠정 유지.')
  if f=='ITHOS.DAT'and i==70:rc.append('ゼノギアス 분할 발화. 한국어 제노기어스 직접 공식 출전 미확보·잠정 음역. 작품 간 동일 세계관이나 예언으로 확정하지 않음.')
  if f=='ITHOS.DAT'and i in[12,14,70,71,76]:rc.append('온전한 의식의 설명문으로 문장을 보충하지 않음. 소리·단편·지시 대상의 불확실성 유지.')
  if f=='ITHOS.DAT'and i in[16,64,66,69,72,73,84]:rc.append('인물의 관찰/추정/가정과 원작 후반 사실을 구별. 회복 가능성이나 내면을 번역자가 확정하지 않음.')
  applicable=[]
  for ref in selected:
   if ('魔晄中毒'in j and ref['id']in['$ev_slum7_0030_0110_pmn_0','$C3010_MAIN_0700_0200_00_zax','$C2110_MAIN_1800_1200_00_red'])or('ハイウインド'in j and ref['id']in termids[:2])or('エリクサー'in j and ref['id']=='$item_elixir')or('ソルジャー'in j and ref['id']=='$menu_Loading_Character_Soldier_Title')or('ウェポン'in j and ref['id']=='$C2510_MAIN_2800_0700_00_red')or('メテオ'in j and ref['id']=='$C3340_MAIN_0500_0100_00_set'):applicable.append(ref)
   if f=='ITHOS.DAT'and i in[29,30,54]and ref['id']in['$C1910_MAIN_8100_1200_00_tif','$C2810_MAIN_0700_0500_00_tif','$C2810_MAIN_1400_1200_00_tif','$C2810_MAIN_1400_1600_00_tif','$C3110_MAIN_3500_1210_00_tif']:applicable.append(ref)
  rows.append(dict(field=f,discs=[1,2,3],string_id=i,japanese=j,japanese_hex=r['japanese_hex'],original_references=r['original_references'],current_basis_disc=1,current=cur['1'],current_by_disc=cur,current_hex_by_disc={str(d):idx[d][k]['patched_hex']for d in idx},current_windows_by_disc={str(d):idx[d][k]['patched_windows']for d in idx},original_reference_windows_by_disc={str(d):idx[d][k]['reference_windows']for d in idx},current_references_by_disc={str(d):idx[d][k]['patched_references']for d in idx},text=t,reason=P[k]['reason'],checks=rc,controls=r['control_bytes'],ask=r['ask'],official_reference_rows=applicable,reading_evidence=pre+'evidence.json',status='draft',speaker_review_held=False,final_wording_held=any('폭 추정'in z for z in rc),apply=False))
checks['ask_row_count']=len({(r['field'],r['string_id'])for r in checks['ask_calls']});checks['ask_call_count']=len(checks['ask_calls']);checks['acquisition_count']=len(checks['acquisitions']);checks['current_text_variant_ids']=[list(k)for k in sorted(scopekeys)if len({idx[d][k]['korean']for d in idx})>1];checks['same_text_hex_variant_ids']=[list(k)for k in sorted(scopekeys)if len({idx[d][k]['korean']for d in idx})==1 and len({idx[d][k]['patched_hex']for d in idx})>1];checks['source_JP_hex_original_refs_equal_all3']=True;checks['unmapped_current_glyphs']=[list(k)+[d]for d in idx for k in sorted(scopekeys)if idx[d][k]['unmapped_korean_glyphs']];checks['width_missing_metric_characters']=sorted({ch for r in rows for ch in strip(r['text'])if ch not in widths and ch!='\n'});checks['hard_width_warning_count']=sum(z['estimated_max_line_px']>z['minimum_existing_window_px']for z in checks['width_warnings']);checks['number_language_notes']=[{'field':'ITHOS.DAT','id':70,'JP':'百億','KR':'백억','value':10000000000},{'field':'ITMIN1.DAT','id':2,'JP':'百まで生きる','KR':'백 살까지 살 테다','value':100,'note':'나이를 한국어 단위 살로 자연스럽게 표시. 고유 명칭/기계 수치의 임의 변경이 아님.'}]
scripts={d:load(pre+f'scripts-disc{d}.json')for d in idx};top={d:load(pre+f'topology-disc{d}.json')for d in idx};excerpts={}
for f,ids in {'ITHOS.DAT':[12,14,16,29,30,32,33,34,36,40,54,55,56,57,64,66,67,68,69,70,71,72,73,74,75,76,79,81,83,84,85,86,88],'ITMIN1.DAT':[1,2,3,4,5],'ITMIN2.DAT':list(range(11))}.items():
 excerpts[f]={};ls=scripts[1][f].splitlines()
 for i in ids:
  sn=[]
  for ref in idx[1][f,i]['original_references']:
   pos=next((z for z,l in enumerate(ls)if l.startswith(ref['script_offset'][2:]+':')),None)
   if pos is not None:sn.append({'reference':ref,'disassembly':'\n'.join(ls[max(0,pos-4):pos+7])})
  excerpts[f][str(i)]=sn
readonly_hashes={p.name:hashfile(p)for p in [w/(pre+f'{typ}disc{d}.json')for d in idx for typ in['','topology-','scripts-']]}
context178=load('parallel-178-mideel-village-disc1.json');contextkeys={'ITHILL.DAT':[5],'ITOWN12.DAT':[7,8,9,10,11],'ITOWN1A.DAT':[2,4,42],'ITOWN1B.DAT':[12]};contextrows=[{'field':f,'id':i,'japanese':next(r['japanese']for r in context178[f]if r['string_id']==i),'translation_ownership':'178, context read only'}for f,ids in contextkeys.items()for i in ids]
inventory=load('whole-field-remaining-inventory-173.json');assert all(set(ids).issubset(inventory['remaining_ids_by_map'][f])for f,ids in scope.items())
evidence={'task':180,'scope':scope,'direct_rows':105,'stored_slots':106,'excluded_unread_slots':{'ITHOS.DAT':[65]},'all105_original_and_D1_human_read':True,'D2_D3_17_variant_rows_human_read':True,'source_all3_JP_hex_original_refs_equal':True,'readonly_cache_sha256':readonly_hashes,'source_and_current_topology':top,'script_read_scope':{'characters':{f:len(s)for f,s in scripts[1].items()},'whole_ITHOS_disassembly_human_read':False,'whole_ITMIN2_disassembly_human_read':True,'selected_reference_surroundings_human_read':excerpts},'neighbor_context_only':contextrows,'neighbor_context_file_sha256':hashfile(w/'parallel-178-mideel-village-disc1.json'),'reference_sources':{'files':{ed:str(refsroot/(ed+'.csv'))for ed in refcounts},'records_scanned':refcounts,'sha256':refhash,'all52190_rows_literary_read':False,'selected_rows':selected,'generic53_Tifa_neighbor_contexts_read':contexts,'candidate_matching':'원시 글자 동일 후보와 공백·부호 정규화 후보를 구별한다. 정규화 후보만으로 실제 일본어 문구가 같다는 근거를 만들지 않는다.'},'raw_whole_body_candidates':rawmatches,'modern_candidate_decisions':[{'field':f,'id':i,'japanese':idx[1][f,i]['japanese'],'candidates':idx[1][f,i]['modern_candidates'],'decision':'일반적인 인사/반응/격려. 화자·상대·사건의 동일성이 확인되지 않아 이번 문구를 후대 동일 장면 인용으로 확정하지 않는다. 원문 반복과 실제 발화를 우선한다.'}for f,i in sorted(scopekeys)if idx[1][f,i]['modern_candidates']],'wording_connections':[{'field':'ITHOS.DAT','ids':[16,72,73],'modern_ids':['$C3010_MAIN_0700_0200_00_zax','$C2110_MAIN_1800_1200_00_red'],'decision':'重度の魔晄中毒→중증 마황 중독의 어휘 참고. 원작 의사와 현대 잭스/레드의 말이 실제 같은 문장·사건은 아니다.'},{'field':'ITHOS.DAT','ids':[29,30,54,55,56],'modern_ids':['$C1910_MAIN_8100_1200_00_tif','$C2810_MAIN_0700_0500_00_tif','$C2810_MAIN_1400_1200_00_tif','$C3110_MAIN_3500_1210_00_tif'],'decision':'기억·추억·정체 의심은 시리즈 연결점이지만 실제 발화와 사건이 다르다. 후대 티파의 경험/클라우드의 기억 주장을 원작 이 시점의 확신으로 만들지 않음.'}],'web_sources':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','read':'원작 개요와 클라우드·티파·시드 소개. 자체 불안/정체 문제/클라우드 이탈기 리더 역할의 정합성 확인.'},{'url':'https://www.jp.square-enix.com/archive/xenogears/','read':'공식 검색 결과의 일본어 작품 제목은 확인. 직접 연 페이지는 읽을 수 있는 본문이0줄이므로 본문 확인이나 FFVII와의 관계 설명을 읽었다고 주장하지 않음.'}],'unverified_terms':['ミディール→미딜 직접 공식 한국어 출전','治療所→치료소 시설명의 직접 공식 한국어 출전','ゼノギアス→제노기어스 직접 공식 한국어 출전과 크로스오버 의도'],'publication_basis':{'basis':173,'all105_unpublished_in_inventory':True,'inventory_sha256':hashfile(w/'whole-field-remaining-inventory-173.json')},'no_ROM_build_or_execution':True,'no_apply':True}
put('suggestions.json',rows);put('checks.json',checks);put('evidence.json',evidence);put('official-references.json',selected)
print(json.dumps({'rows':len(rows),'stats':checks['stats'],'failures':{k:v for k,v in checks.items()if k.endswith('failures')},'ask_calls':checks['ask_calls'],'acquisitions':checks['acquisitions'],'current_variants':len(checks['current_text_variant_ids']),'hex_only_variants':len(checks['same_text_hex_variant_ids']),'width_warnings':len(checks['width_warnings']),'width_above_existing':checks['hard_width_warning_count'],'glyph_missing':checks['width_missing_metric_characters'],'official_rows_stored':len(selected),'generic_context_rows':len(contexts)},ensure_ascii=False,indent=2))
