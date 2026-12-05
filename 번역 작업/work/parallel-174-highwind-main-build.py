from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,csv,re,sys,copy
w=Path('work');P='parallel-174-highwind-main-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/(P+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
plan=L('parallel-translation-assignments-174.json');scope=plan['next_highwind_jobs']['174']['maps'];D=[L(f'events-extraction-highwind-disc{d}.json')for d in(1,2,3)];T=[L(f'highwind-topology-disc{d}-174.json')for d in(1,2,3)];S=[L(f'highwind-event-scripts-disc{d}-174.json')for d in(1,2,3)];initial_hashes=copy.deepcopy(plan['cache_hashes']);assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in initial_hashes.items())
private={};field=None
for line in(w/(P+'draft.txt')).read_text(encoding='utf-8-sig').splitlines():
 if line.startswith('['):field=line[1:-1]+'.DAT'
 elif line:
  sid,text,reason=line.split('|',2);key=field,int(sid);assert key not in private;private[key]=(text.replace('↵','\n'),reason)
keys={(m,i)for m,ids in scope.items()for i in ids};assert len(keys)==128 and set(private)==keys
# 원문 코드·표시 보존과 폭 추정에만 기존 도구를 읽기 전용으로 사용한다.
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
script=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(script[script.index('font=read_glyph_source'):script.index('load=lambda n:')])
refs=[];csvhash={};csvcounts={};allrefs=[]
base=pipeline/'원본자료/리메이크-리버스';rootrefs=L('parallel-174-highwind-root-reading.json')['official_rows'];wanted={r['id']for r in rootrefs}|{'$ev_slum7_0080_0073_tif_0','$ev_sbil0_8555_0070_art_0','$en_Rufus_Standard','$name_ruf','$menu_Loading_Character_Heidegger_Title','$name_hyd','$en__Scarlet_Standard','$menu_Loading_Character_Scarlet_Title','$name_scr','$menu_Loading_Location_Midgal_Title','$Item_M_MAG_011','$C2910_MAIN_1800_0200_00_bgh','$C2910_MAIN_2000_0800_00_bgh','$C2910_MAIN_5100_0100_00_bgh','$C2710_MAIN_6100_0300_00_scr','$menu_Loading_Character_President_Title','$name_pre','$ev_sbil0_2470_0360_riv_0','$C2210_MAIN_5500_1400_00_mfa'}
for edition in['Remake','Rebirth']:
 f=base/(edition+'.csv');csvhash[edition]=sha256(f.read_bytes()).hexdigest()
 with f.open(encoding='utf-8-sig',newline='')as stream:
  data=list(csv.DictReader(stream));csvcounts[edition]=len(data)
  for rownum,r in enumerate(data,2):
   rr={'edition':edition,'csv_record':rownum,**r};allrefs.append(rr)
   if r['id']in wanted and r['kr_text']and r['kr_text']!=r['id']:refs.append(rr)
index={r['id']:r for r in refs}
assert len(allrefs)==52190 and all(any(r['id']==x for r in refs)for x in wanted)
raw=[];rows=[];counts=Counter();variants=[];hexvars=[];warnings=[];asks=[];fail=[];read_manifest={};meaning_holds=[]
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
exceptions=[{'field':'FSHIP_1.DAT','string_id':i,'source':'ホーホーホウ','proposal':'껄껄껄','reason':'기발행102~105와같은웃음의정본·같은부겐하겐정식웃음어휘.명칭장모음과표현상장음을무조건대시로남기지않는언어예외.'}for i in[9,10]]+[{'field':'FSHIP_24.DAT','string_id':31,'source':'壱番','proposal':'1번','reason':'같은1번마황로의한자숫자를한국어의통상숫자표기로옮김.수량/위치변경아님.'}]
for m,ids in scope.items():
 read_manifest[m]={'stored_source_slots':len(D[0][m]),'original_read_ids':ids,'current_all3_read_ids':ids,'unread_original_ids':[r['string_id']for r in D[0][m]if r['string_id']not in ids]}
 for i in ids:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,reason=private[m,i];checks=[];rrefs=[]
  assert r['original_references']and all(r[k]==x[k]for x in by.values()for k in['japanese','japanese_hex','original_references'])and not any(x['unmapped_korean_glyphs']for x in by.values())
  digitsjp=jp.replace('壱番','1번')if(m,i)==('FSHIP_24.DAT',31)else jp
  tests={'controls_LF_NEW_names_buttons':tokens(jp)==tokens(ko),'punctuation':punct(jp)==punct(ko),'Latin':latin(jp)==latin(ko),'digits':re.findall(r'\d+',digitsjp)==re.findall(r'\d+',ko),'waves':jp.count('〜')==ko.count('〜')}
  for label,fn in [('leading_spaces',lambda s:len(s)-len(s.lstrip(' '))),('trailing_spaces',lambda s:len(s)-len(s.rstrip(' ')))]:tests[label]=list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n')))
  if not all(tests.values()):fail.append({'field':m,'string_id':i,'failed':[k for k,v in tests.items()if not v],'JP':jp,'KO':ko,'JPpunct':punct(jp),'KOpunct':punct(ko)})
  for ask in r['ask']:
   b=bytes.fromhex(ask['bytes']);assert b[0]==0x48 and b[3]==i;start,end=b[4:6];jpl=jp.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');kol=ko.rsplit('{NEW}',1)[-1].removeprefix('\n').split('\n');assert len(jpl)==len(kol)and len(kol)>=end+1
   asks.append({'field':m,'string_id':i,**ask});checks.append('ASK '+ask['bytes']+'; 원문 보기 순서·범위 유지.')
  if len({x['korean']for x in by.values()})>1:variants.append([m,i]);checks.append('현재문이 디스크별로 다르며 current_by_disc에 보존. 실제 화면 오류로 단정하지 않음.')
  elif len({x['patched_hex']for x in by.values()})>1:hexvars.append([m,i])
  payloads=[jp]+re.findall('「([^」]*)」',jp)
  for q in allrefs:
   if q['kr_text']and q['kr_text']!=q['id']and q['jp_text']in payloads:raw.append({'field':m,'string_id':i,'edition':q['edition'],'file':q['file'],'id':q['id'],'jp_text':q['jp_text'],'kr_text':q['kr_text'],'same_event_full_utterance':False,'assessment':'같은비공정이름만직접적용'if(m,i)==('FSHIP_1.DAT',0)else'침묵은다른인물/사건·완전대사전문이식근거아님'})
  def add(*ids):
   for rid in ids:
    if rid in index and index[rid]not in rrefs:rrefs.append(index[rid])
  if'ハイウインド'in jp:add('$C2210_MAIN_0500_0100_00_tif','$C2210_MAIN_0500_0200_00_cld','$C2210_MAIN_0500_0300_00_cld')
  if'ブーゲンハーゲン'in jp:add('$C2910_MAIN_2400_0100_00_cld','$C2910_MAIN_1800_0200_00_bgh','$C2910_MAIN_2000_0800_00_bgh','$C2910_MAIN_5100_0100_00_bgh')
  if'ハイデッカー'in jp:add('$menu_Loading_Character_Heidegger_Title','$name_hyd')
  if'スカーレット'in jp:add('$name_scr','$C2710_MAIN_6100_0300_00_scr')
  if'ルーファウス'in jp:add('$en_Rufus_Standard','$name_ruf')
  if'プレジデント'in jp:add('$name_pre','$menu_Loading_Character_President_Title')
  if'リーブ'in jp:add('$menu_Loading_Character_Reeve_Title','$name_riv')
  if'ミッドガル'in jp:add('$menu_Loading_Location_Midgal_Title')
  if'バリア'in jp:add('$Item_M_MAG_011')
  if'キャノン砲'in jp:add('$C2210_MAIN_5500_1400_00_mfa')
  if(m,i)==('FSHIP_2.DAT',22):add('$ev_slum7_0080_0073_tif_0','$ev_sbil0_8555_0070_art_0')
  if(m,i)==('FSHIP_2.DAT',29):checks.append('미소의 정지 비유를31의 마음을 풀어 주자는 말과 연결. 비유의 세부 의도나 물리적 부활로 확정하지 않음; 본체 문학적 최종 재독 권고.')
  held=(m,i)in[('FSHIP_2.DAT',51),('FSHIP_24.DAT',22)]
  if held:meaning_holds.append([m,i]);checks.append('원문 일부 표현의 문맥 독해이며 최종 문구 확인 필요. 원시는 수정하지 않음.')
  winlist=[z['width']for rr in by.values()for z in rr['patched_windows']]or[z[1][2]for rr in by.values()for z in rr['reference_windows']if z];win=min(winlist,default=320);px=width(ko);oldpx=width(r['korean'])
  if px>win or(ko!=r['korean']and px>win-16):warnings.append([m,i,px,win,oldpx]);checks.append(f'기본 이름 글꼴 추정 {px}px / 기존 최소 창 {win}px. 문구·조사를 폭 때문에 줄이지 않음; 실기 확인 필요.')
  counts['keep'if ko==r['korean']else'edit']+=1
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':r['korean'],'current_by_disc':{d:x['korean']for d,x in by.items()},'current_hex_by_disc':{d:x['patched_hex']for d,x in by.items()},'current_windows_by_disc':{d:x['patched_windows']for d,x in by.items()},'current_references_by_disc':{d:x['patched_references']for d,x in by.items()},'text':ko,'reason':reason,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':rrefs,'status':'draft','speaker_review_held':False,'final_wording_held':held,'apply':False})
assert not fail,fail
assert len(rows)==128 and len(variants)==97 and not hexvars and len(asks)==2 and len(raw)==3
prior=set();prior_files={}
for f in w.glob('events-batch-*-proposals.json'):
 x=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(x,list):
  coords={(r.get('field'),r.get('string_id'))for r in x if isinstance(r,dict)};prior|=coords
assert not keys&prior
source_excerpts={}
for m,ids in {'FSHIP_2.DAT':[4,7,8,26,27,28,29,30,31,51,54,56],'FSHIP_24.DAT':[6,7,11,12,18,20,21,22,23,26,32,33]}.items():
 lines=S[0][m].splitlines();source_excerpts[m]={}
 for i in ids:
  rr=next(r for r in D[0][m]if r['string_id']==i);off=rr['original_references'][0]['script_offset'][2:];j=next(j for j,l in enumerate(lines)if l.startswith(off+':'));source_excerpts[m][str(i)]={'references':rr['original_references'],'source_script_excerpt':'\n'.join(lines[max(0,j-10):j+12])}
source_excerpts['FSHIP_2.DAT']['Tifa7_or8_branch']={'source_script_excerpt':'\n'.join(l for l in S[0]['FSHIP_2.DAT'].splitlines()if l.startswith(('073','074','075'))),'interpretation_limit':'두반응분기를확인.이플래그의값만으로특정연출·관계의정답을확정하지않음.'}
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in initial_hashes.items())and all(sha256((base/(ed+'.csv')).read_bytes()).hexdigest()==h for ed,h in csvhash.items())
evidence={'selection':scope,'reading_manifest_by_field':read_manifest,'selected_maps_stored':133,'source_full_read':128,'current_D1_full_read':128,'current_D2_D3_variants_full_read':97,'current_all3_compared':128,'unread_selected_maps':5,'other_six_maps_unread_by_this_agent':447,'whole_packet_stored':580,'whole_packet_full_read_claimed':False,'source_all3_JP_hex_refs_equal':True,'current_text_variants':variants,'current_same_decoded_hex_variants':hexvars,'cache_hashes':initial_hashes,'reference_csv_counts':csvcounts,'official_csv_hashes':csvhash,'official_rows':refs,'raw_exact_candidates':raw,'raw_full_payload_exact_coordinates':[['FSHIP_1.DAT',0]],'raw_closed_speech_exact_coordinates':[['FSHIP_24.DAT',25]],'same_event_official_full_utterance_transplants':0,'official_same_vessel_name_adopted':1,'normalization_as_sole_exact_proof':False,'script_context':source_excerpts,'linguistic_exceptions':exceptions,'source_oddity_FSHIP2_51':{'JP_all3':next(r for r in D[0]['FSHIP_2.DAT']if r['string_id']==51)['japanese'],'reading':'결국은문맥독해·結局오타로확정하거나원문수정하지않음'},'provisional_names':['ブリッジ','大空洞','セフィロス・コピー(기발행원작명칭정렬·동일JP정식표미확인)'],'web_sources':[{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','use':'본래인간인클라우드의실험뒤허위인격과동료관계·리브원격조종과스파이에서동료로의변화확인.원작개별무명발화/의식형이상학확정근거로쓰지않음.'},{'url':'https://www.jp.square-enix.com/ffvii_rebirth/character/caitsith.html','use':'현대캐트시의로봇형태·가벼운말투·정보원역할참고.원작후기같은사건/화자확정아님.'},{'url':'https://www.jp.square-enix.com/ffvii_remake/character/reeve.html','use':'리브의도시관리/슬럼환경개선/다른중역들과의거리참고.직접원작피난을현대판사건으로같게세지않음.'},{'url':'https://www.korean.go.kr/front/mcfaq/mcfaqView.do?mcfaq_seq=6672&mn_id=&pageIndex=1','use':'뱃멀미표준표기확인.'}],'full_history_clone':True,'child_agents_spawned':False,'shared_outputs_ledgers_written':False,'new_coverage_published':0,'runtime_checked':False,'proposed_encoding_checked':False,'apply':False,'no_build_or_execution':True}
checks={'direct_rows':128,'stats':dict(counts),'ask_calls':asks,'ask_row_count':2,'acquisitions':0,'source_all3_JP_hex_refs_equal':True,'current_text_variants':variants,'current_same_decoded_hex_variants':hexvars,'current_unmapped_glyphs':0,'protected_controls_LF_NEW_names_buttons_spaces_punctuation_Latin_digits_waves':True,'linguistic_exceptions':exceptions,'width_warnings':warnings,'width_over_count':sum(z[2]>z[3]for z in warnings),'official_reference_rows':len(refs),'raw_exact_candidate_rows':len(raw),'raw_exact_candidate_coordinates':2,'same_event_official_full_utterance_transplants':0,'official_name_adoption_Highwind':True,'prior_published_overlap':0,'final_wording_held':meaning_holds,'source_read':128,'current_all3_compared':128,'selected_stored':133,'unread_selected':5,'other_packet_unread':447,'source9_cache_hashes_unchanged':True,'official_csv_hashes_unchanged':True,'root_history_inherited':True,'no_child_agents':True,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
save('suggestions.json',rows);save('evidence.json',evidence);save('checks.json',checks);save('official-references.json',refs)
print('PRIVATE174',len(rows),dict(counts),'ASK',len(asks),'variant',len(variants),'hex',len(hexvars),'refs',len(refs),'width',len(warnings),'over',checks['width_over_count'],'held',meaning_holds)
