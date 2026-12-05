from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,re,sys
w=Path('work');pre='parallel-175-highwind-bridge-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'));rows=L(pre+'suggestions.json');checks=L(pre+'checks.json');e=L(pre+'evidence.json');refs=L(pre+'official-references.json');scope=L('parallel-translation-assignments-174.json')['next_highwind_jobs']['175']['maps'];D=[L(f'events-extraction-highwind-disc{d}.json')for d in(1,2,3)]
assert len(rows)==108 and len({(r['field'],r['string_id'])for r in rows})==108 and {r['string_id']for r in rows}==set(scope['FSHIP_23.DAT']);assert all(r['field']=='FSHIP_23.DAT'and not r['apply']for r in rows)
T=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t.replace('{NEW}\n','{NEW}'));P=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'));A=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t));stats=Counter();variants=[];hexvariants=[];asks=[]
for r in rows:
 i=r['string_id'];b={str(d+1):next(z for z in D[d]['FSHIP_23.DAT']if z['string_id']==i)for d in range(3)}
 for k in['japanese','japanese_hex','original_references']:assert len({json.dumps(x[k],ensure_ascii=False,sort_keys=True)for x in b.values()})==1 and r[k]==b['1'][k]
 assert r['current_by_disc']=={d:x['korean']for d,x in b.items()}and r['current_hex_by_disc']=={d:x['patched_hex']for d,x in b.items()};assert all(not x['unmapped_korean_glyphs']for x in b.values());jp=r['japanese'];ko=r['text'];assert T(jp)==T(ko)and P(jp)==P(ko)and A(jp)==A(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko)and jp.count('〜')==ko.count('〜')
 for f in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:assert list(map(f,jp.split('\n')))==list(map(f,ko.split('\n')))
 if len(set(r['current_by_disc'].values()))>1:variants.append(i)
 elif len(set(r['current_hex_by_disc'].values()))>1:hexvariants.append(i)
 for a in r['ask']:
  raw=bytes.fromhex(a['bytes']);assert raw[0]==0x48 and raw[3]==i and tuple(raw[4:6])==(2,3);assert ko.split('\n')[-2:]==['    간다','    안 간다'];asks.append([i,a['at'],a['bytes']])
 stats['keep'if ko==r['current']else'edit']+=1
q={r['string_id']:r for r in rows};assert q[37]['text'].count('「')==1 and q[37]['text'].count('」')==0
assert all(q[i]['text'].count('「')==q[i]['text'].count('」')==1 for i in[82,115]);assert A(q[56]['text'])==['ZZZZZZZZ','ZZZZ'];assert q[80]['text'].split('\n')[1]==q[81]['text'].split('\n')[1];assert q[93]['text'].split('{NEW}')[0]==q[94]['text'].split('{NEW}')[0];assert q[25]['text'].split('「')[1].rstrip('」')in q[26]['text'];assert q[10]['text'].endswith('중도 하차를 할 수 없다고!」')
assert e['same_original_train_quote_reference']['field']=='GNINN.DAT'and e['same_original_train_quote_reference']['string_id']==179;assert len(refs)==21 and stats==checks['stats']and len(variants)==78 and len(hexvariants)==12 and len(asks)==3
base=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스');assert all(sha256((base/(ed+'.csv')).read_bytes()).hexdigest()==h for ed,h in e['reference_csv_sha256'].items());assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in e['source_cache_hashes'].items())
# 폭은 저장된 제안 전문을 다시 계산하며, 문구나 창은 변경하지 않는다.
pipeline=base.parent.parent;sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text
s=(w/'build-events-batch147.py').read_text(encoding='utf-8-sig');exec(s[s.index('font=read_glyph_source'):s.index('load=lambda n:')]);warn=[]
for r in rows:
 i=r['string_id'];b=[next(z for z in d['FSHIP_23.DAT']if z['string_id']==i)for d in D];wins=[a['width']for z in b for a in z['patched_windows']]or[a[1][2]for z in b for a in z['reference_windows']if a];win=min(wins,default=320);px=width(r['text']);cur=width(r['current'])
 if px>win or(r['text']!=r['current']and px>win-16):warn.append(['FSHIP_23.DAT',i,px,win,cur])
assert warn==checks['width_warnings']and len(warn)==26 and sum(a[2]>a[3]for a in warn)==10
v={'independent_saved_file_reread':True,'rows':108,'stats':dict(stats),'scope_original_reference_ids_complete':True,'existing_published_coordinate_overlap_at_draft_creation':0,'all3_source_JP_hex_refs_equal':True,'all_current_disc_text_hex_retained':True,'current_text_variants':78,'same_current_text_hex_variants':12,'unmapped_current_glyphs':0,'controls_LF_NEW_names_original_English_digits_spaces_punctuation_waves_preserved':True,'source_expressive_long_marks_preserved_lexical_vowels_classified':True,'ASK_calls':asks,'ASK37_unclosed_82_115_closed_preserved':True,'original_Z8_Z4_and_LV3_to7_preserved':True,'same_first_lines_and_original_train_quote_link_checked':True,'official_raw_rows':21,'raw_whole_payload_exact_candidates':1,'closed_speech_raw_exact_candidates':2,'same_event_full_dialogue_transplants':0,'same_named_airship_title_official_adoption':1,'source17_punctuation_only_candidates_human_assessed':4,'width_warnings':26,'width_over_count':10,'final_wording_held':[['FSHIP_23.DAT',113]],'header_slots':117,'source_current_review_cache_slots':116,'source_current_text_read':108,'unread_cached_ids':[0,71,72,95,98,99,100,101],'direct_read_empty_unreferenced_slot60':True,'source_cache_CSV_hashes_unchanged':True,'existing_outputs_shared_ledger_Pipeline_ROM_PPF_not_written':True,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
v['file_sha256']={f.name:sha256(f.read_bytes()).hexdigest()for f in w.glob(pre+'*')if f.is_file()and not f.name.endswith('final-validation.json')};(w/(pre+'final-validation.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('175 독립검증 통과:108·수정103/유지5·공식21·ASK3·폭26/초과10·보류113·미독해8/빈1')
