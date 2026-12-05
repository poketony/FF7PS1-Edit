from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,re
w=Path('work');pre='parallel-178-mideel-village-';L=lambda n:json.loads((w/(pre+n)).read_text(encoding='utf-8-sig'))
rs=L('suggestions.json');e=L('evidence.json');c=L('checks.json');D=[L(f'disc{d}.json')for d in(1,2,3)];ix={(r['field'],r['string_id']):r for r in rs}
assert len(ix)==len(rs)==129
assert dict(Counter(r['field']for r in rs))=={'ITHILL.DAT':13,'ITOWN12.DAT':28,'ITOWN1A.DAT':50,'ITOWN1B.DAT':38}
protected=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).translate(str.maketrans({'、':',','。':'.','・':'·'})))
english=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
asks=[];variants=[];hexonly=[];allrefs=0
for r in rs:
 k=r['field'],r['string_id'];j=r['japanese'];t=r['text'];assert t and r['apply']is False and r['status']=='draft'
 assert r['discs']==[1,2,3]and protected(j)==protected(t)and punctuation(j)==punctuation(t)
 assert english(j)==english(t)and re.findall(r'\d+',j)==re.findall(r'\d+',t)
 assert j.count('〜')==t.count('〜')
 for a,b in zip(j.split('\n'),t.split('\n'),strict=True):
  assert len(a)-len(a.lstrip(' '))==len(b)-len(b.lstrip(' '))
  assert len(a)-len(a.rstrip(' '))==len(b)-len(b.rstrip(' '))
 by=[next(q for q in d[k[0]]if q['string_id']==k[1])for d in D]
 for n,q in enumerate(by,1):
  assert q['japanese']==j and q['japanese_hex']==r['japanese_hex']and q['original_references']==r['original_references']
  assert q['korean']==r['current_by_disc'][str(n)]and q['patched_hex']==r['current_hex_by_disc'][str(n)]and not q['unmapped_korean_glyphs']
 assert r['controls']==by[0]['control_bytes']and r['ask']==by[0]['ask'];allrefs+=len(r['original_references'])
 if len({q['korean']for q in by})>1:variants.append(list(k))
 elif len({q['patched_hex']for q in by})>1:hexonly.append(list(k))
 for a in r['ask']:
  raw=bytes.fromhex(a['bytes']);assert raw[0]==0x48 and raw[3]==r['string_id'];assert raw[4]==0 and raw[5]+1==len(t.split('\n'));asks.append([*k,a['at'],raw[4],raw[5]])
 assert len(e['script_context_all129'][k[0]][str(k[1])]['excerpts'])==len(r['original_references'])
assert len(asks)==3 and variants==c['current_text_variants']and hexonly==c['current_same_decoded_hex_variants']
assert len(variants)==49 and len(hexonly)==8 and c['stored_unread']==0
assert '자기 자신의 힘으로'in ix['ITHILL.DAT',6]['text']and '아니었어.'in ix['ITHILL.DAT',6]['text']
assert '라이프 스트롱거'in ix['ITOWN1A.DAT',2]['text']and '라이프 스트림'not in ix['ITOWN1A.DAT',2]['text']
assert '5할 더'in ix['ITOWN1B.DAT',8]['text']and '농담이야'in ix['ITOWN1B.DAT',8]['text']and '할인'not in ix['ITOWN1B.DAT',8]['text']
assert ix['ITOWN1B.DAT',29]['text']==' 공짜로 먹기만 했다.'
assert '줄 것 같지 않은'in ix['ITOWN1B.DAT',37]['text']
assert '주웠다!!'in ix['ITOWN1A.DAT',39]['text']and '『봉인』 마테리아를 받았다!'in ix['ITOWN1B.DAT',30]['text']
assert '항상 고마워요, 네!'in ix['ITOWN1B.DAT',6]['text']
assert c['width_over_count']==sum(a[2]>a[3]for a in c['width_warnings'])==17 and len(c['width_warnings'])==35
prior=set()
for f in w.glob('events-batch-*-proposals.json'):
 data=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(data,list):prior|={(q.get('field'),q.get('string_id'))for q in data if isinstance(q,dict)}
assert not set(ix)&prior
for p,h in e['source_cache_sha256'].items():assert sha256((w/p).read_bytes()).hexdigest()==h
for p,h in e['reference_csv_sha256'].items():assert sha256(Path(p).read_bytes()).hexdigest()==h
assert len(e['manual_literal_candidate_assessment'])==4 and len(e['official_rows'])==25 and c['same_event_full_utterance_transplants']==0
out={'result':'PASS','draft_ids':129,'fields':dict(Counter(r['field']for r in rs)),'source_ref_calls':allrefs,'ASK_calls':asks,'current_text_variant_ids':49,'current_same_decoded_hex_variant_ids':8,'current_unmapped_glyphs':0,'stored129_read129_unread0':True,'source3_and_all_display_control_punctuation_structural_whitespace_checks_passed':True,'ordinary_Korean_internal_spacing_allowed':True,'official_raw_tables_scanned':e['reference_table_rows'],'manual_context_candidates_reviewed':4,'official_same_event_full_utterance_transplants':0,'same_shopkeeper_voice_connection_with181':True,'human_JP129_current_all3_and_KO129_readback':True,'all_original_reference_neighborhoods_read':True,'width_warnings':35,'width_over':17,'proposed_encoding_checked':False,'runtime_checked':False,'published_overlap_at_validation':0,'source_cache_and_referenceCSV_hashes_unchanged':True,'apply':False,'build_or_game_execution':False,'draft_artifact_sha256':{pre+n:sha256((w/(pre+n)).read_bytes()).hexdigest()for n in['suggestions.json','checks.json','evidence.json','official-references.json','notes.md']}}
(w/(pre+'final-validation.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(out,ensure_ascii=False,indent=2))
