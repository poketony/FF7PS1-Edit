from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,csv,sys
w=Path('work');pre='parallel-181-mideel-shops-'
L=lambda n:json.loads((w/(pre+n)).read_text(encoding='utf-8-sig'))
def save(n,obj):(w/(pre+n)).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
D={d:L(f'disc{d}.json')for d in [1,2,3]};T={d:L(f'topology-disc{d}-181.json')for d in [1,2,3]};S={d:L(f'scripts-disc{d}-181.json')for d in [1,2,3]}
scope={'ITOWN2.DAT':sorted(set(range(25))-{14}),'ITOWN_I.DAT':list(range(33)),'ITOWN_M.DAT':list(range(33)),'ITOWN_W.DAT':list(range(79))}
P={}
for l in(w/(pre+'plan.txt')).read_text(encoding='utf-8').splitlines():
 if l.startswith('['):f=l[1:-1]+'.DAT'
 elif l:
  i,t,n=l.split('|',2);key=(f,int(i));assert key not in P;P[key]=(t.replace('↵','\n'),n)
assert len(P)==169 and set(P)=={(f,i)for f,ids in scope.items()for i in ids}
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
helper=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(helper[helper.index('font=read_glyph_source'):helper.index('load=lambda n:')])
refs=[];refcount={};refhash={};refbase=pipeline/'원본자료/리메이크-리버스'
for edition in ['Remake','Rebirth']:
 p=refbase/(edition+'.csv');refhash[edition]=sha256(p.read_bytes()).hexdigest()
 with p.open(encoding='utf-8-sig',newline='')as f:rr=list(csv.DictReader(f))
 refcount[edition]=len(rr);refs += [{'edition':edition,'csv_record':i+2,**r}for i,r in enumerate(rr)]
assert sum(refcount.values())==52190
need={'$tk_slum7_6623_0020_dh20_0','$C2410_MAIN_2700_1100_00_red','$C2510_MAIN_2800_0700_00_red','$tk_slum7_6790_0110_cc45_0','$menu_Loading_Tips_Materia_Title','$Item_M_MAG_009','$COSTT_NPC_10_0600_17200_00_sma','$C3210_MAIN_1500_0500_00_cid'}
selected=[r for r in refs if r['id']in need and r['kr_text']and not r['kr_text'].startswith('$')];refkey={r['id']:r for r in selected};assert set(refkey)==need
source_hash={str(p):sha256(p.read_bytes()).hexdigest()for d in[1,2,3]for p in[w/(pre+f'disc{d}.json'),w/(pre+f'topology-disc{d}-181.json'),w/(pre+f'scripts-disc{d}-181.json')]}
prior=set()
for p in w.glob('events-batch-*-proposals.json'):
 z=json.loads(p.read_text(encoding='utf-8-sig'))
 if isinstance(z,list):prior|={(r.get('field'),r.get('string_id'))for r in z if isinstance(r,dict)}
assert not set(P)&prior,'overlaps published source coordinates'
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
lexical_long=['こんちくしょー','ちくしょー','チクショー','ライフストリーム','ストリーム','ミディール']
rows=[];stats=Counter();variants=[];hexvariants=[];asks=[];acq=[];warnings=[];rawexact=[];modern_candidates=[];provisionals=[]
for f,ids in scope.items():
 for i in ids:
  B={str(d):next(r for r in D[d][f]if r['string_id']==i)for d in [1,2,3]};r=B['1'];jp=r['japanese'];ko,reason=P[f,i];basis=1 if f=='ITOWN2.DAT'else 2;current=B[str(basis)]['korean']
  for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(q[k],sort_keys=True,ensure_ascii=False)for q in B.values()})==1,(f,i,k)
  assert not any(q['unmapped_korean_glyphs']for q in B.values())
  assert tokens(jp)==tokens(ko),(f,i,'tokens');assert punct(jp)==punct(ko),(f,i,'punct',punct(jp),punct(ko))
  assert latin(jp)==latin(ko),(f,i,'English');assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(f,i,'digits');assert jp.count('〜')==ko.count('〜'),(f,i,'waves')
  v=jp
  for lexical in lexical_long:v=v.replace(lexical,'')
  assert v.count('ー')==ko.count('ー'),(f,i,'expressive_long_marks',v,ko)
  for fn in [lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(f,i,'line-edge spaces')
  if len({b['korean']for b in B.values()})>1:variants.append([f,i])
  elif len({b['patched_hex']for b in B.values()})>1:hexvariants.append([f,i])
  checks=[]
  for ask in r['ask']:
   raw=bytes.fromhex(ask['bytes']);assert raw[0]==0x48 and raw[3]==i
   lo,hi=raw[4:6];n=hi-lo+1;pp=[v.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n')for v in [jp,ko]]
   assert all(len(v)>=hi+1 for v in pp),(f,i,'ASK extent')
   assert [len(v)-len(v.lstrip(' '))for v in pp[0][lo:hi+1]]==[len(v)-len(v.lstrip(' '))for v in pp[1][lo:hi+1]]
   asks.append({'field':f,'string_id':i,**ask,'choice_rows_zero_based':[lo,hi],'choice_count':n});checks.append('ASK '+ask['bytes']+'; 원문 보기 수·순서·들여쓰기 보존.')
  refs_for=[]
  if 'ライフストリーム'in jp or 'ストリーム'in jp:refs_for+=['$tk_slum7_6623_0020_dh20_0','$C2410_MAIN_2700_1100_00_red']
  if 'ウェポン'in jp:refs_for+=['$C2510_MAIN_2800_0700_00_red'];checks.append('현대 웨폰과 원작 개체의 모습·등장 사건은 다름. 이름으로 동일 장면을 판정하지 않음.')
  if 'チョコボ'in jp:refs_for+=['$tk_slum7_6790_0110_cc45_0']
  if 'マテリア'in jp:refs_for+=['$menu_Loading_Tips_Materia_Title']
  if f=='ITOWN_I.DAT'and i in[5,7]:refs_for+=['$COSTT_NPC_10_0600_17200_00_sma'];checks.append('원작へい、らっしゃい! ≠ Rebirthへいらっしゃい！. 화자·가게·사건도 다르다. 어서 옵쇼는 상인 말투의 인간 검토 적용이며 전문 동일 이식 아님.')
  if '{CID}'in jp:refs_for+=['$C3210_MAIN_1500_0500_00_cid']
  provisional=[]
  if 'ミディール'in jp:provisional.append('미딜의 동일 지명 공식 관련작 한국어 직접 출전 미확보')
  if 'ミメット'in jp:provisional.append('미매트의 야채: 기존81 동일 대상 잠정 표기; 관련 공식 한국어 직접 미확보')
  if 'ふういん'in jp:
   provisional.append('봉인: 원작ふういん은 현대ふうじる와 다른 마테리아; 동일 JP 공식 근거로 확정 불가');refs_for+=['$Item_M_MAG_009'];checks.append('Remakeふうじる→봉인은 비교 제외 근거로 보관. 원작ふういん의 공식 명칭 근거로 채택하지 않음.')
  if '呪いの指輪'in jp:provisional.append('저주의 반지: Crisis Core 계열도 조사했으나 공식 한국어 화면/원시행 직접 미확보')
  if f=='ITOWN_M.DAT'and i in[5,6,7,8]:provisional.append('ITOWN1B 마테리아 상인과 동일 인물 및 외국인풍 표지 네 재현 잠정. 한국 지역 방언 부여 없음.')
  if f=='ITOWN_W.DAT'and i in[42,43,46]:provisional.append('무기 상인 화자로 전후 문답상 추정. line02는 호출 actor여서 화자 이름 확정 근거 아님.')
  if provisional:provisionals.append([f,i]);checks+=provisional
  if len({b['korean']for b in B.values()})>1:checks.append('세장 현행 문구가 달라 current_by_disc/hex 전부 보존. D1의 읽기 어려운 현행 추출을 게임 화면 오류로 단정하지 않음.')
  if '手にいれた'in jp:
   assert '손에 넣었다'in ko;acq.append([f,i,'手にいれた'])
  if re.search(r'もらっ(?:た|てしまった)',jp):
   assert '받았다'in ko or '받아 버렸다'in ko;acq.append([f,i,'もらった'if'もらった'in jp else'もらってしまった'])
  original_wins={d:b['reference_windows']for d,b in B.items()};current_wins={d:b['patched_windows']for d,b in B.items()}
  ow=[q[1][2]for b in B.values()for q in b['reference_windows']if q];cw=[q['width']for b in B.values()for q in b['patched_windows']]
  omin=min(ow)if ow else None;cmin=min(cw)if cw else None;bound=min(cw+ow)if cw+ow else 320;px=width(ko);cp=width(current)
  if px>bound or(ko!=current and px>bound-16):
   warnings.append({'field':f,'string_id':i,'proposal_px_estimate':px,'original_min_width':omin,'current_min_width':cmin,'minimum_source_or_current_width':bound,'current_basis_px':cp,'over_minimum':px>bound,'default_320_used':not bool(ow+cw)});checks.append(f'기본 이름 글꼴 추정 {px}px / 원본 최소 창 {omin}px / 현행 최소 창 {cmin}px. 합친 최소값 {bound}px 기준 경고; 표현·조사·줄·창을 폭 맞춤으로 변경하지 않음.')
  exact=[]
  for label,part in [('whole_payload',jp)]+[('closed_speech_body',z)for z in re.findall(r'「([^「」]*)」',jp)]:
   for o in refs:
    if o['jp_text']==part and o['kr_text']and not o['kr_text'].startswith('$'):
     q={'comparison_scope':label,'source_part':part,**{k:o[k]for k in ['edition','csv_record','file','id','jp_actor','kr_actor','jp_text','kr_text']}};exact.append(q);rawexact.append({'field':f,'string_id':i,**q})
  modern_candidates += [{'field':f,'string_id':i,**q}for q in r['modern_candidates']]
  rows.append({'field':f,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':basis,'current':current,'current_by_disc':{d:b['korean']for d,b in B.items()},'current_hex_by_disc':{d:b['patched_hex']for d,b in B.items()},'original_windows_by_disc':original_wins,'current_windows_by_disc':current_wins,'current_references_by_disc':{d:b['patched_references']for d,b in B.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[refkey[k]for k in dict.fromkeys(refs_for)],'raw_exact_candidates':exact,'status':'draft-provisional'if provisional else'draft','final_wording_held':bool(provisional),'apply':False})
  stats['keep'if ko==current else'edit']+=1
assert len(rows)==169 and len(variants)==143
assert len(acq)==5 and not any(t[2]=='手にいれた'for t in acq)
assert all(sha256(Path(k).read_bytes()).hexdigest()==v for k,v in source_hash.items())
reading={f:{'header_slots_by_disc':{str(d):T[d][f]['original_string_count']for d in[1,2,3]},'cached_ids':[r['string_id']for r in D[1][f]],'source_read_ids':ids,'current_all3_read_ids':ids,'unread_cached_ids':[r['string_id']for r in D[1][f]if r['string_id']not in ids]}for f,ids in scope.items()}
identity={f:{'all3_original_field_sha_equal':len({T[d][f]['original_field_sha256']for d in[1,2,3]})==1,'original_field_sha256_by_disc':{str(d):T[d][f]['original_field_sha256']for d in[1,2,3]},'current_field_equals_original_by_disc':{str(d):T[d][f]['current_field_sha256']==T[d][f]['original_field_sha256']for d in[1,2,3]}}for f in scope}
checks={'rows':169,'stats':dict(stats),'source_original_reference_ids_complete':True,'published_coordinate_overlap':0,'original_JP_hex_refs_all3_equal':True,'source_field_identity':identity,'source_current_unmapped_glyphs':0,'current_text_variants':variants,'current_same_decoded_hex_variants':hexvariants,'all3_current_read_and_retained':True,'controls_LF_NEW_names_original_English_digits_spaces_punctuation_waves_expressive_long_marks_preserved':True,'form_check_failures':[],'lexical_long_vowel_classification':lexical_long,'ASK_calls':asks,'ASK_call_count':len(asks),'acquisitions':acq,'hand_acquisition_formula_rows':0,'receive_acquisition_rows':5,'raw_exact_candidates':rawexact,'same_event_full_dialogue_transplants':0,'normalization_as_sole_exact_proof':False,'official_raw_reference_rows':len(selected),'width_warnings':warnings,'width_over_count':sum(z['over_minimum']for z in warnings),'width_method':'기본 이름 글꼴 추정; 원본/reference_windows와 현행/patched_windows 별도 보존하고 양측 최소값으로 경고','reading_by_map':reading,'source_cache_sha256':source_hash,'reference_csv_sha256':refhash,'source_cache_and_official_CSV_unchanged':True,'final_wording_held':provisionals,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
contexts={}
for f,lo,hi in [('ITOWN2.DAT',0x0764,0x085f),('ITOWN_I.DAT',0x0630,0x068e),('ITOWN_M.DAT',0x0630,0x0695),('ITOWN_W.DAT',0x0681,0x078a),('ITOWN_W.DAT',0x0b5f,0x0be1),('ITOWN_W.DAT',0x11de,0x1232),('ITOWN_I.DAT',0x09c0,0x0b70)]:contexts[f'{f}/{lo:04x}-{hi:04x}']='\n'.join(l for l in S[1][f].splitlines()if lo<=int(l[:4],16)<=hi)
evidence={'scope':scope,'reading_by_map':reading,'source_read':169,'current_disc1_read':169,'current_disc2_read':169,'current_disc3_read':169,'source_cached_slots':170,'source_header_slots':170,'unread_stored_ids':[['ITOWN2.DAT',14]],'all3_source_JP_hex_refs_equal':True,'source_field_identity':identity,'current_basis_choice':{'ITOWN2.DAT':1,'ITOWN_I.DAT':2,'ITOWN_M.DAT':2,'ITOWN_W.DAT':2,'why':'상점세맵D1현행FIELD는원본JP와같고한글글리프현행추출은자연한문장이아님. 읽을수있는D2/3를대조기준으로쓰되모든디스크문구/hex/windows보존.실제화면오류단정아님.'},'source_cache_sha256':source_hash,'reference_table_rows':refcount,'reference_csv_sha256':refhash,'official_rows':selected,'raw_whole_payload_or_closed_speech_exact_candidates':rawexact,'fuzzy_modern_candidates_human_examined':modern_candidates,'fuzzy_policy':'후보탐색만보조.쉼·부호·가나차이를원문일치로바꾸지않음.코스타인사는말투참고이며미딜동일인물/사건주장안함.','context_script_excerpts':contexts,'whole_scripts_claimed_read':False,'receive_vs_hand_acquisition':{'手にいれた':'손에 넣었다! 이번0개','もらった':'받았다! 초코보3개','もらってしまった':'받아 버렸다! 반지2개'},'same_source_repetition':'I/M9..32 및 W55..78 원문전문을직접대조뒤같은제안.손님1/4의실제쉼/말줄임변이는보존.공동판촉·시스템반응의의도적반복유지.','lexical_long_vowel_decision':'미딜·라이프스트림의외래어장음과ちくしょー계열(ちくしょう구어표기)은단어발음구성으로분류.知ーらない/取れねー/あちゃー/とれねー/えーっ/来てちょー표현용늘임6곳은ー보존.욕설에의미없는한글장음기호삽입안함.','cross_agent_connections':[{'source':'178 ITOWN1A/39','target':'181 ITOWN_W/15-17','shared':'낡아 빠진 열쇠','basis':'같은물건사용·파손흐름.앞담당동의및본체178반영확인.공식명칭직접근거는아님.'},{'source':'178 ITOWN1B/5-6','target':'181 ITOWN_M/5-8','shared':['어서 와요, 네.','마음 편히 쉬어 가는 가게.','항상 고마워요, 네!','또 와 주세요ー, 네'],'basis':'특유어법/소개/퇴점인사대조.전체문구일치아님.동일화자잠정.','actual_differences':['1B5에는こうゆう時こそ추가','用とようの漢字かな差','1B6にはお店、品モノないけど추가']}],'provisional_terms':['미딜','미매트의 야채','봉인(ふういん)','저주의 반지','낡아 빠진 열쇠'],'related_works_search_limit':{'queries':['site.square-enix.com 呪いの指輪 クライシス','크라이시스 코어 저주의 반지','리유니온 저주의 반지 스크린샷','크라이시스 코어 呪いの指輪 한국어','미메트 야채 파이널'],'result':'공략결과는확인했으나공식한국어화면/원시행직접미확보.공략한국어를공식확정출전으로바꾸지않음.모든공식작의표기부재주장안함.'},'web_primary_sources':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','use':'원작시드공백기리더십/티파불안감추기/레드어린본모습참고.개별대사정답확정근거와구별.'}],'narrative_decisions':{'ITOWN2':'분노→분출위협→동료살리려는다급한명령.시드가둘을버리기로했다는새도덕판결없음.아까그거대상확정유보.','Tifa':'동물에게장난/문파손후발뺌의소소한면도살림.상인존대와혼잣말·동물반말구분.','Cid':'욕설만으로목소리만들지않음.애정/발뺌/사과/동료걱정을함께살림.','stockpiler':'재난을견디려는개인의돈·물건집착.작품정답/붕괴의인과응보주장안함.','shopkeepers':'아이템현금판촉/무기박애판촉/마테리아약한외국인표지구분.공동품절농담구조보존.','dream_door':'다른세계소망과주관적기대.현대판실제복수세계장치로설정확정안함.'},'full_history_clone':True,'root_only_shared_outputs_and_progress':True,'no_build_or_execution':True,'apply':False}
save('suggestions.json',rows);save('checks.json',checks);save('evidence.json',evidence);save('official-references.json',selected)
print('181 rows',len(rows),dict(stats),'ASK',len(asks),'acquisition',len(acq),'width',len(warnings),sum(x['over_minimum']for x in warnings),'variants',len(variants),'hexonly',len(hexvariants),'rawexact',len(rawexact),'officialrows',len(selected),'provisional',len(provisionals))
