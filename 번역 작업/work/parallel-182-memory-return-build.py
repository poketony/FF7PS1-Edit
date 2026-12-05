from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import json,re,csv,sys
w=Path('work');pre='parallel-182-memory-return-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
def save(n,o):(w/(pre+n)).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')])
D=[L(pre+f'disc{d}.json')for d in(1,2,3)];inventory=L('whole-field-remaining-inventory-173.json');selection={m:inventory['remaining_ids_by_map'][m]for m in D[0]};keys={(m,i)for m,ids in selection.items()for i in ids};assert len(keys)==97
cache_files=[pre+f'{kind}disc{d}.json'for d in(1,2,3)for kind in['','topology-','scripts-']];before={n:sha256((w/n).read_bytes()).hexdigest()for n in cache_files}
allref=[];counts={};csvhash={}
for ed in['Remake','Rebirth']:
 p=pipeline/f'원본자료/리메이크-리버스/{ed}.csv';csvhash[str(p)]=sha256(p.read_bytes()).hexdigest()
 with p.open(encoding='utf-8-sig',newline='')as f:rr=list(csv.DictReader(f))
 counts[ed]=len(rr)
 allref +=[{'edition':ed,'csv_row':n,**r}for n,r in enumerate(rr,2)]
rids={'$tk_slum7_6623_0020_dh20_0','$menu_Loading_Tips_AncientSpecies_Title','$C2910_MAIN_1700_0300_00_bgh','$C2910_MAIN_5100_0100_00_bgh','$C2910_MAIN_2000_0800_00_bgh','$C2910_MAIN_7400_0200_00_bgh','$C3340_MAIN_0500_0110_00_set','$C3010_MAIN_2600_0900_00_ntk','$JNONV_NPC_10_0600_21700_00_mma','$C2910_MAIN_3100_0410_00_tif','$C2910_MAIN_3100_0500_00_tif','$C2910_MAIN_3100_0600_00_tif'}
refs=[r for r in allref if (r['id']in rids or any(k in r['id']for k in['C2810_MAIN_0800','C2810_MAIN_1400','C3210_MAIN_2600','C3510_MAIN_1300']))and r['kr_text']];ref_for=defaultdict(list)
plans={};m=None
for line in(w/(pre+'plan.txt')).read_text(encoding='utf-8-sig').splitlines():
 if line.startswith('['):m=line[1:-1];continue
 if line.strip():
  i,t,why=line.split('|',2);k=m,int(i);assert k not in plans;plans[k]=(t.replace('↵','\n'),why)
assert set(plans)==keys
prior=set()
for f in w.glob('events-batch-*-proposals.json'):
 data=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(data,list):prior|={(r.get('field'),r.get('string_id'))for r in data if isinstance(r,dict)}
assert not keys&prior
punc=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
rows=[];stats=Counter();variants=[];hexonly=[];warnings=[];exact=[];asks=[];phrases=[];windowdiff=[];unknown=[]
lexical_longs=['ブーゲンハーゲン','ホーリー','ホーホーホウ','グリーン','ライフストリーム','スクリーン','イメージ']
for m,ids in selection.items():
 for i in ids:
  by={str(d+1):next(r for r in D[d][m]if r['string_id']==i)for d in range(3)};r=by['1'];jp=r['japanese'];ko,why=plans[m,i];check=[]
  assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by.values()})==1 for k in['japanese','japanese_hex','original_references']);assert r['original_references']and r['original_slot_exists']
  assert tokens(jp)==tokens(ko),(m,i,'tokens');assert punc(jp)==punc(ko),(m,i,'punct',punc(jp),punc(ko));assert latin(jp)==latin(ko),(m,i,'Latin');assert re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'number')
  assert not any(v['unmapped_korean_glyphs']for v in by.values())
  for fn in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,'spaces')
  assert jp.count('〜')==ko.count('〜'),(m,i,'wave')
  body=jp
  for x in lexical_longs:body=body.replace(x,'')
  assert body.count('ー')==ko.count('ー'),(m,i,'long',body,ko)
  matched=[q for q in allref if q['jp_text']==jp]
  for body in re.findall(r'「([^」]*)」|『([^』]*)』',jp):
   text=next(t for t in body if t);matched +=[q for q in allref if q['jp_text']==text]
  if matched:exact.append({'field':m,'string_id':i,'rows':matched})
  for line in jp.splitlines():
   body=re.sub(r'\{[^{}]*\}','',line).strip(' 「」『』')
   if len(body)>=5 and re.search('[ぁ-んァ-ヶ一-龥]',body):
    rr=[q for q in allref if body in q['jp_text']]
    if rr:phrases.append({'field':m,'string_id':i,'raw_line':line,'literal_search_body':body,'rows':rr})
  current={d:v['korean']for d,v in by.items()};hexes={d:v['patched_hex']for d,v in by.items()}
  if len(set(current.values()))>1:variants.append([m,i]);check.append('현행 해독문이 디스크별로 달라 current_by_disc에 모두 보존. 어색한 D1 문구를 실기 오류로 단정하지 않음.')
  elif len(set(hexes.values()))>1:hexonly.append([m,i]);check.append('현행 문구는 같지만 디스크별 hex가 다름. 문구와 바이트 동일성을 구별.')
  if 'ブーゲンハーゲン'in jp:ref_for[m,i]+=[q for q in refs if q['id']=='$C2910_MAIN_1700_0300_00_bgh']
  if 'ホーホーホウ'in jp:ref_for[m,i]+=[q for q in refs if q['id']=='$C2910_MAIN_5100_0100_00_bgh'];check.append('원문 ホーホーホウ / Rebirth ホーホーホウ！: 같은 부겐하겐 시그니처 어휘 껄껄껄을 직접 확인. 원래 !/!!/무부호는 유지. 다른 사건의 전체 설명 대사 이식은 아님. 웃음의 일본어 음역 장음을 한국어에 강제하지 않음.')
  for word,rid in[('ライフストリーム','$tk_slum7_6623_0020_dh20_0'),('古代種','$menu_Loading_Tips_AncientSpecies_Title'),('黒マテリア','$C3010_MAIN_2600_0900_00_ntk'),('メテオ','$C3340_MAIN_0500_0110_00_set'),('ジュノンの港','$JNONV_NPC_10_0600_21700_00_mma')]:
   if word in jp:ref_for[m,i]+=[q for q in refs if q['id']==rid]
  if any(t in jp for t in['ホーリー','白マテリア']):unknown.append([m,i]);check.append('홀리/백 마테리아는 현재 한글을 정리한 잠정 표기. 두 원시 CSV의 ホーリー/白マテリア와 KR 홀리/백 마테리아 직접 출전 미확인. 관련 공식 웹 검색도 확인했으나 직접 표기를 찾지 못했으며 공식 확인으로 표시하지 않음.')
  if m=='WHITEBG3.DAT':ref_for[m,i]+=[q for q in refs if q['id']in['$C2810_MAIN_1400_1100_00_tif','$C2810_MAIN_1400_1500_00_tif','$C2810_MAIN_1400_1700_00_tif','$C2810_MAIN_1400_2000_00_cld','$C3210_MAIN_2600_1100_00_cld']];check.append('리버스 곤가가/골드 소서의 같은 어린 시절 회상과 비교했으나 일본어 전체 문구·관점·말하는 현재 사건이 다름. 원작의 성인 클라우드 회고와 기억 속 아버지 발화를 구별.')
  if(m,i)==('WHITE2.DAT',92):ref_for[m,i]+=[q for q in refs if 'C3510_MAIN_1300'in q['id']and q['jp_actor']=='エアリス'];check.append('원작은 セフィロスを止めることができるのは わたしだけ. 현대는 직전 黒マテリア使うはず 뒤 止められるのは わたしだけ. 실제 동사형·목적어·구문이 달라 전문 이식하지 않고 막다 어휘를 참고.')
  if(m,i)in[('WHITE2.DAT',98),('WHITE2.DAT',100)]:check.append('원문의 俺라는 메타 언급을 한국어의 혼자/너 혼자로 풀어 단독 주체를 고치는 기능을 살림. 영어 원문이나 이름 코드 변경이 아니며 새 따옴표는 추가하지 않음. 99의 반문 내가?와 함께 본체 말맛 검토 권장.')
  if(m,i)==('WHITEBG3.DAT',163):check.append('원문에 화자 헤더 없음. 실제 호출은 tcl/1 @0x03c0이며 직전162=tpa/3, 직후164=tpa/4–31과 다름. 문맥상 질책의 연속으로 읽을 수 있으나 호출 배우를 실제 화자로 단정하거나 새 헤더를 추가하지 않음.')
  for q in r['ask']:asks.append({'field':m,'string_id':i,**q})
  ow={d:[{'at':x[0],'window':x[1]}for x in v['reference_windows']if x]for d,v in by.items()};cw={d:v['patched_windows']for d,v in by.items()}
  owv=[x['window'][2]for a in ow.values()for x in a];cwv=[x['width']for a in cw.values()for x in a]
  oldmin=min(owv,default=None);curmin=min(cwv,default=None);allwidths=owv+cwv;win=min(allwidths,default=320);px=width(ko);oldpx=width(r['korean'])
  if oldmin!=curmin and oldmin is not None and curmin is not None:windowdiff.append([m,i,oldmin,curmin])
  if px>win or(ko!=r['korean']and px>win-16):warnings.append([m,i,px,win,oldpx,oldmin,curmin]);check.append(f'기본 이름 글꼴 추정 {px}px / 원본 최소 {oldmin}px / 현행 최소 {curmin}px / 보수적 최소 {win}px. 폭 때문에 문구·조사·줄·페이지·창을 바꾸지 않음. 실제 화면과 새 한글 인코딩 미검증.')
  stats['keep'if ko==r['korean']else'edit']+=1
  rows.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'original_reference_windows_by_disc':{d:v['reference_windows']for d,v in by.items()},'original_windows_by_disc':ow,'current_basis_disc':1,'current':r['korean'],'current_by_disc':current,'current_hex_by_disc':hexes,'current_windows_by_disc':cw,'current_references_by_disc':{d:v['patched_references']for d,v in by.items()},'text':ko,'reason':why,'checks':check,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':ref_for[m,i],'status':'draft','final_wording_held':False,'apply':False})
assert len(rows)==97
idx={(r['field'],r['string_id']):r for r in rows};manifest={};ctx={'WHITEBG3.DAT':[173,174,175,176]}
for m,rs in D[0].items():
 valid=[r['string_id']for r in rs if r['original_slot_exists']];extra=ctx.get(m,[]);manifest[m]={'valid_original_slots':valid,'JP_and_current_all3_reviewed_ids':selection[m],'context_JP_only_read_ids':extra,'JP_unread_stored_ids':sorted(set(valid)-set(selection[m])-set(extra)),'current_not_reviewed_stored_ids':sorted(set(valid)-set(selection[m])),'not_translated_stored_ids':sorted(set(valid)-set(selection[m]))}
scripts=L(pre+'scripts-disc1.json');context={}
for m,ids in selection.items():
 a=scripts[m].splitlines();context[m]={}
 for i in ids:
  r=idx[m,i];item={'refs':r['original_references'],'excerpts':[]}
  for q in r['original_references']:
   for j,t in enumerate(a):
    if t.lower().startswith(q['script_offset'][2:].lower()+':'):item['excerpts'].append('\n'.join(a[max(0,j-5):j+7]))
  assert len(item['excerpts'])==len(r['original_references']),(m,i)
  context[m][i]=item
checks={'rows':97,'fields':5,'stats':dict(stats),'ASK_calls':asks,'item_acquisition_rows':0,'source_original_JP_hex_refs_all3_equal':True,'current_text_variants':variants,'current_same_decoded_hex_variants':hexonly,'current_unmapped_glyphs':0,'display_controls_LF_NEW_names_colors_English_numbers_punctuation_structural_spaces_waves_expressive_longs_preserved':True,'source_Bugen_signature_laugh_translated_with_official_wording_not_forced_phonetic_dashes':True,'ordinary_Korean_internal_spacing_allowed':True,'exact_whole_or_closed_speech_candidates':exact,'literal_line_candidate_count':len(phrases),'official_same_event_full_utterance_transplants':0,'official_signature_lexical_reuse_ids':[[r['field'],r['string_id']]for r in rows if 'ホーホーホウ'in r['japanese']],'official_reference_rows':len(refs),'width_warnings':warnings,'width_over_count':sum(a[2]>a[3]for a in warnings),'original_current_minimum_window_differences':windowdiff,'conservative_width_basis':'min(all original reference windows, all patched windows), default320 only if neither exists','proposed_encoding_checked':False,'runtime_checked':False,'human_JP97_current_all3_read':True,'stored_total':sum(len(v['valid_original_slots'])for v in manifest.values()),'JP_context_only_read_count':4,'JP_unread_stored_count':sum(len(v['JP_unread_stored_ids'])for v in manifest.values()),'current_unreviewed_stored_count':sum(len(v['current_not_reviewed_stored_ids'])for v in manifest.values()),'untranslated_stored_count':sum(len(v['not_translated_stored_ids'])for v in manifest.values()),'existing_published_overlap':0,'apply':False,'no_build_or_execution':True}
evidence={'selection_inventory':'whole-field-remaining-inventory-173.json','selection':selection,'read_manifest_by_map':manifest,'source_cache_sha256':before,'reference_CSV_sha256':csvhash,'reference_table_rows':counts,'official_rows':refs,'script_context_all97':context,'whole_or_closed_exact_candidates':exact,'literal_complete_line_candidates':phrases,'provisional_terms':['ホーリー→홀리','白マテリア→백 마테리아'],'speaker_warning':'표시 헤더와 호출 엔트리는 별개. WHITE1/46 및 WHITEBG3/163의 없는 헤더는 추가하지 않음. WHITEBG3『』는 인용된 클라우드 회고로 읽으며, 성인 회고·그때의 소망·기억 속 아버지 발화를 구별. WHITE1·WHITE2는 후기 잊혀진 도시 재방문으로, 어린 시절 기억 회복 맵과 하나의 장면으로 묶지 않음.','context_only_unreferenced_examples':[{k:r[k]for k in['field','string_id','japanese']}for r in D[0]['WHITEBG3.DAT']if r['string_id']in ctx['WHITEBG3.DAT']],'context_unreferenced_warning':'173–176은 신라 빌딩 엘리베이터 관련 대사와 빈 낫표의 미참조 잔여다. 니블산 회고 뒤의 연속 사건으로 읽거나 새 번역하지 않음.','whole_ref_CSV_reading_claim':'두 CSV 전체를 검색하고 관련 원시 행/주변 장면을 직접 읽었음. 52,190행을 모두 문학적으로 통독했다는 주장은 아님.','primary_web_context':[{'url':'https://blog.playstation.com/?p=388538','date':'2024-01-29','use':'개발자 직접 인터뷰는 리메이크 시리즈에서 새 요소가 원작을 흔들며 감정과 인물 묘사를 확장한다고 설명한다. 원작과 현대판 사건·언어가 같다는 증거로 쓰지 않음.'},{'url':'https://jp.finalfantasy.com/titles/finalfantasy7/','use':'원작 클라우드 정체 혼란과 티파의 기억 불안을 확인한 전체 맥락. 실제 어린 시절 사건에 대한 자기책임감과 타인의 비난을 구별.'}],'official_related_term_search_limit':'공식 CC 리유니온 한국어 페이지 추정 URL 접근 실패, 공식 도메인 홀리/백 마테리아 직접 검색 결과 없음. 표기 직접 확인으로 기록하지 않음.','excluded_web_results':'미검증 미래 작품 Revelation 및 향후 발매 제목 관련 검색 결과는 배제. 공식 인용 원문과 독립 검증이 없는 팬 해설은 근거로 채택하지 않음.','no_shared_output_or_global_progress_written':True,'apply':False,'no_build_or_execution':True}
assert all(sha256((w/p).read_bytes()).hexdigest()==h for p,h in before.items())and all(sha256(Path(p).read_bytes()).hexdigest()==h for p,h in csvhash.items())
checks['source_cache_hashes_unchanged']=before;checks['reference_CSV_hashes_unchanged']=csvhash
for n,o in[('suggestions.json',rows),('checks.json',checks),('evidence.json',evidence),('official-references.json',refs)]:save(n,o)
print('182',len(rows),dict(stats),'stored',checks['stored_total'],'JPunread',checks['JP_unread_stored_count'],'currentunreviewed',checks['current_unreviewed_stored_count'],'var',len(variants),'hexonly',len(hexonly),'ASK',len(asks),'width',len(warnings),checks['width_over_count'],'windowdiff',len(windowdiff),'refs',len(refs),'exact',len(exact),'phrase',len(phrases))
