from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import json,re,csv,sys
w=Path('work');pre='parallel-178-mideel-village-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/(pre+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
basewidth=width
def width(t):
 if '{PARTY #1}'not in t:return basewidth(t)
 return max(basewidth(t.replace('{PARTY #1}',name))for name in['클라우드','바레트','티파','에어리스','레드 XIII','시드','유피','빈센트','캐트시'])
D=[L(pre+f'disc{d}.json')for d in(1,2,3)];selection={m:L('whole-field-remaining-inventory-173.json')['remaining_ids_by_map'][m]for m in D[0]};keys={(m,i)for m,ids in selection.items()for i in ids};assert len(keys)==129
cache_files=[pre+f'{kind}disc{d}.json'for d in(1,2,3)for kind in['','topology-','scripts-']];before={n:sha256((w/n).read_bytes()).hexdigest()for n in cache_files}
allref=[];counts={};csvhash={}
for e in['Remake','Rebirth']:
 p=pipeline/f'원본자료/리메이크-리버스/{e}.csv';csvhash[str(p)]=sha256(p.read_bytes()).hexdigest()
 with p.open(encoding='utf-8-sig',newline='')as f:rr=list(csv.DictReader(f))
 counts[e]=len(rr)
 for n,r in enumerate(rr,2):allref.append({'edition':e,'csv_row':n,**r})
rids={'$ev_slum7_0030_0110_pmn_0','$tk_slum7_6623_0020_dh20_0','$ev_mako5_8010_0140_blt_0','$ev_mako5_8010_0140_blt_1','$pv_town7_0170_0030_big_0','$ev_pslm7_0630_0060_nay_0','$C3010_MAIN_0700_0200_00_zax','$C2110_MAIN_1800_1200_00_red','$C3110_MAIN_0600_1500_00_mma','$C3340_MAIN_0500_0100_00_set','$C3340_MAIN_0500_0110_00_set','$C2910_MAIN_2200_1400_00_bgh','$C2910_MAIN_2200_1500_00_bgh','$C2910_MAIN_2300_0600_00_tif','$C2410_MAIN_2700_1100_00_red','$C2910_MAIN_3100_0310_00_tif','$C2910_MAIN_3100_0400_00_tif','$C2910_MAIN_3100_0410_00_tif','$C2910_MAIN_3100_0500_00_tif','$C2910_MAIN_3100_0600_00_tif','$C2810_MAIN_1500_0110_00_blt','$C2810_MAIN_1500_0310_00_tif','$Item_M_MAG_009','$ba_mako5_5010_4130_0010_blt_0','$ev_sbil0_7170_0005_blt_0'}
refs=[r for r in allref if r['id']in rids and r['kr_text']];ref_for=defaultdict(list)
plans={};m=None
for line in(w/(pre+'plan.txt')).read_text(encoding='utf-8-sig').splitlines():
 if line.startswith('['):m=line[1:-1];m=m if m.endswith('.DAT')else m+'.DAT';continue
 if not line.strip():continue
 i,t,why=line.split('|',2);k=m,int(i);assert k not in plans;plans[k]=(t.replace('↵','\n'),why)
assert set(plans)==keys
prior=set()
for f in w.glob('events-batch-*-proposals.json'):
 data=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(data,list):prior|={(r.get('field'),r.get('string_id'))for r in data if isinstance(r,dict)}
assert not keys&prior
punc=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
rows=[];stats=Counter();variants=[];hexonly=[];warnings=[];exact=[];asks=[];phrase_candidates=[]
uncertain={('ITOWN1A.DAT',1):'원문 ぺっぴんさん은 3장 모두 같음. 문맥상 예쁜 아가씨로 읽었으나 원문의 가나를 고치거나 오타로 확정하지 않음.',('ITOWN1A.DAT',2):'ライフストロンガー는 ライフストリーム와 실제 글자가 다름. 라이프 스트롱거 잠정 음역; 오칭 가능성/의도는 확정하지 않음.',('ITOWN1A.DAT',8):'개를 향한 말이며, 티파 자신의 상실감이 겹쳐 들릴 수 있음. 바보의 대상을 새로 명시하지 않음.',('ITOWN1A.DAT',32):'주민이 추측하는 수호신을 특정 인물/정체로 확정하지 않음.',('ITOWN1B.DAT',2):'남편의 실종과 아내의 추측이다. 마법의 문/다른 나라 이동이나 사망을 확정하지 않음.',('ITOWN1B.DAT',5):'アルね 외국인풍 말투의 한국어 재현 수위 잠정. 다른 담당 ITOWN_M 상인과 말투 연결 검토 필요.',('ITOWN1B.DAT',6):'のことね/ちょー/アルね 말투 재현 잠정. 특정 한국 지역 방언을 추가하지 않았으며 5와 함께 검토 필요.',('ITOWN1B.DAT',30):'원작 ふういん=봉인 잠정(현재 표기). 현대 ふうじる=봉인은 다른 일본어/기능이므로 동일 마테리아의 공식 출전으로 쓸 수 없음.'}
for m,ids in selection.items():
 for i in ids:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,why=plans[m,i];check=[]
  assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert r['original_references']
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  assert tokens(jp)==tokens(ko)and punc(jp)==punc(ko)and latin(jp)==latin(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'form')
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  assert jp.count('〜')==ko.count('〜'),(m,i,'wave')
  spoken=jp
  for word in['ミディール','ライフストリーム','ライフストロンガー','オッケー','ドクター','エネルギー','ソルジャー','サービス','アクセサリー']:spoken=spoken.replace(word,'')
  assert spoken.count('ー')==ko.count('ー'),(m,i,'long',spoken.count('ー'),ko.count('ー'))
  matched=[q for q in allref if q['jp_text']==jp]
  for body in re.findall(r'「([^」]*)」',jp):matched +=[q for q in allref if q['jp_text']==body]
  if matched:exact.append({'field':m,'string_id':i,'rows':matched})
  # Literal complete display lines, never whitespace/punctuation normalization.
  for line in jp.splitlines():
   body=re.sub(r'\{[^{}]*\}','',line).strip(' 「」')
   if len(body)>=5 and re.search('[ぁ-んァ-ヶ一-龥]',body):
    candidates=[q for q in allref if body in q['jp_text']]
    if candidates:phrase_candidates.append({'field':m,'string_id':i,'raw_line':line,'literal_search_body':body,'rows':candidates})
  currents={d:v['korean']for d,v in by.items()};hexes={d:v['patched_hex']for d,v in by.items()}
  if len(set(currents.values()))>1:variants.append([m,i]);check.append('현재 해독문이 디스크별로 달라 current_by_disc에 모두 보존. D1 표시가 어색해도 실기 오류로 확정하지 않음.')
  elif len(set(hexes.values()))>1:hexonly.append([m,i]);check.append('현재 해독문은 같지만 디스크별 hex가 다름. 문구와 바이트 동일성 구별.')
  if(m,i)in uncertain:check.append(uncertain[m,i])
  if 'ミディール'in jp:check.append('미딜은 기존 잠정 표기. 두 CSV/확인한 공식 관련작 소개에서 이 장소의 직접 한국어 출전을 확인하지 못함.')
  if 'ミメットの野菜'in jp:check.append('미매트의 야채는 기발행81 및 현재 한글과 연결한 잠정 표기. 두 CSV의 직접 일본어 이름/공식 관련작 한국어 실물 출전 미확인.')
  if 'ライフストリーム'in jp:ref_for[m,i]+=[q for q in refs if q['id']=='$tk_slum7_6623_0020_dh20_0']
  if '魔晄中毒'in jp:ref_for[m,i]+=[q for q in refs if q['id']in['$ev_slum7_0030_0110_pmn_0','$C3010_MAIN_0700_0200_00_zax']]
  if 'メテオ'in jp:ref_for[m,i]+=[q for q in refs if q['id']=='$C3340_MAIN_0500_0110_00_set']
  if(m,i)in[('ITHILL.DAT',5),('ITHILL.DAT',9),('ITHILL.DAT',10),('ITOWN1B.DAT',12)]:ref_for[m,i]+=[q for q in refs if q['id']in['$C2910_MAIN_3100_0310_00_tif','$C2910_MAIN_3100_0410_00_tif','$C2910_MAIN_3100_0500_00_tif','$C2910_MAIN_3100_0600_00_tif']];check.append('리버스 곤가가 체험/코스모 캐니언 회고와 기억·온기라는 연결은 있으나 원작 미딜의 동시 사건이 아님. 일본어 문구도 달라 전체 대사를 이식하지 않음.')
  for ask in r['ask']:asks.append({'field':m,'string_id':i,**ask})
  win0=[x['width']for v in by.values()for x in v['patched_windows']]or[x[1][2]for v in by.values()for x in v['reference_windows']if x];win=min(win0,default=320);px=width(ko);oldpx=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warnings.append([m,i,px,win,oldpx]);check.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 폭 때문에 표현·조사·줄·창을 바꾸지 않았고 실제 화면 미검수. PARTY #1은 가능한 기본 이름 중 최댓값으로 계산.')
  stats['keep'if ko==r['korean']else'edit']+=1
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':currents,'current_hex_by_disc':hexes,'current_windows_by_disc':{d:v['patched_windows']for d,v in by.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':why,'checks':check,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':ref_for[m,i],'status':'draft','final_wording_held':False,'apply':False})
assert len(rows)==129 and len(asks)==3
idx={(r['field'],r['string_id']):r for r in rows};manifest={}
for m,rs in D[0].items():
 valid=[r['string_id']for r in rs if r['original_slot_exists']];manifest[m]={'valid_original_slots':valid,'JP_and_current_all3_read':selection[m],'unread_stored_slots':sorted(set(valid)-set(selection[m]))}
scripts=L(pre+'scripts-disc1.json');context={}
for m,ids in selection.items():
 a=scripts[m].splitlines();context[m]={}
 for i in ids:
  r=idx[m,i];item={'refs':r['original_references'],'excerpts':[]}
  for ref in r['original_references']:
   for j,t in enumerate(a):
    if t.lower().startswith(ref['script_offset'][2:].lower()+':'):item['excerpts'].append('\n'.join(a[max(0,j-5):j+7]))
  assert len(item['excerpts'])==len(r['original_references']),(m,i)
  context[m][i]=item
checks={'rows':129,'fields':4,'stats':dict(stats),'ASK_string_ids':[[q['field'],q['string_id']]for q in asks],'ASK_calls':asks,'item_get_fixed_template_rows':0,'other_item_notifications':[['ITOWN1A.DAT',39,'ひろった','주웠다'],['ITOWN1B.DAT',30,'もらった','받았다']],'original_JP_hex_refs_all3_equal':True,'current_text_variants':variants,'current_same_decoded_hex_variants':hexonly,'current_unmapped_glyphs':0,'source_controls_LF_NEW_names_English_numbers_leading_trailing_structural_spaces_punctuation_waves_expressive_long_marks_preserved':True,'ordinary_Korean_internal_spacing_distinguished_from_source_structural_spaces':True,'exact_whole_or_closed_speech_candidates':exact,'literal_complete_line_candidate_count':len(phrase_candidates),'same_event_full_utterance_transplants':0,'official_reference_rows':len(refs),'width_warnings':warnings,'width_over_count':sum(z[2]>z[3]for z in warnings),'proposed_encoding_checked':False,'runtime_checked':False,'human_JP129_current_all3_read':True,'stored_total':129,'stored_unread':sum(len(x['unread_stored_slots'])for x in manifest.values()),'existing_published_overlap':0,'apply':False,'no_build_or_execution':True}
evidence={'selection':selection,'read_manifest_by_map':manifest,'reference_table_rows':counts,'official_rows':refs,'source_cache_sha256':before,'reference_csv_sha256':csvhash,'source_index_sha256':sha256((pipeline/'검수·보관/Text-Review/field-lines.jsonl').read_bytes()).hexdigest(),'script_context_all129':context,'speaker_warning':'호출 엔트리와 실제 화자는 별개. ITOWN1A/42는dic/0에서MES되어도원문시드헤더유지. 무기명주민에게고유이름을추가하지않음. 파티멤버별질문/반응은대체분기이지연속합창아님.','unconfirmed_names':['ミディール→미딜','ミメットの野菜→미매트의 야채','ふういん→봉인','ライフストロンガー→라이프 스트롱거'],'excluded_false_equivalence':{'ふうじる':'현대 공식 봉인은 일본어와 마테리아 기능이 다른 항목이므로 원작ふういん의 동일어 출전으로 인용하지 않음.','Rebirth_Gongaga':'같은 티파의 라이프 스트림 체험과 기억/온기라는 주제가 연결되지만 원작 미딜과 사건/일본어가 다름. 곤가가의 필러 싸움을 원작 설명에 추가하지 않음.'},'literal_complete_line_candidates':phrase_candidates,'whole_or_closed_speech_exact_candidates':exact,'primary_web_context':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','use':'원작 인물소개에서 클라우드의 정체 혼란, 티파의 기억에 대한 불안, 동료들의 동기 변화를 확인. 대사의 현재 정보와 후반 진실을 구별.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/tifa.html','use':'현대판 티파 소개는 판본을 분리해서 참고. 원작 미딜 사건의 직접 출전이나 동일 대사 증거로 쓰지 않음.'},{'url':'https://www.jp.square-enix.com/ccffvii_reunion/','use':'공식 관련 전작 소개 확인. 네 잠정 이름의 직접 한국어 명칭은 이 소개에서 확인하지 못함.'}],'excluded_web_results':'검색에 나온 미검증 미래 작품/미래 발매 제목을 근거에서 배제. 팬 위키/공략을 공식 한국어 출전으로 사용하지 않음.','actual_human_reading':'129개 JP 및 현행 D1 전문, 현행 D2/3의 49개 문구 차이를 직접 읽음. 원시 CSV는 두 표 전체를 검색/직접 후보를 열어 문구와 문맥을 검토했으며 52,190개 전행을 문학적으로 통독했다고 주장하지 않음. 각 MES/ASK 주소와 전후 스크립트를 따로 저장함.','no_existing_output_or_shared_ledger_written':True,'apply':False,'no_build_or_execution':True}
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in before.items())and all(sha256(Path(n).read_bytes()).hexdigest()==h for n,h in csvhash.items())
checks['source_cache_hashes_unchanged']=before;checks['reference_CSV_hashes_unchanged']=csvhash
for n,o in[('suggestions.json',rows),('checks.json',checks),('evidence.json',evidence),('official-references.json',refs)]:save(n,o)
print('178 draft',len(rows),dict(stats),'stored129/unread',checks['stored_unread'],'variants',len(variants),'hexonly',len(hexonly),'width warnings/over',len(warnings),checks['width_over_count'],'official',len(refs),'exact',len(exact),'line candidates',len(phrase_candidates))
for r in phrase_candidates:print('CANDIDATE',r['field'],r['string_id'],repr(r['literal_search_body']),[(q['edition'],q['id'],q['jp_text'],q['kr_text'])for q in r['rows']])
