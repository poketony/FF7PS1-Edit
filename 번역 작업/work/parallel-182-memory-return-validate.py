from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,re
w=Path('work');pre='parallel-182-memory-return-';L=lambda n:json.loads((w/(pre+n)).read_text(encoding='utf-8-sig'))
rs=L('suggestions.json');e=L('evidence.json');c=L('checks.json');D=[L(f'disc{d}.json')for d in[1,2,3]];T=[L(f'topology-disc{d}.json')for d in[1,2,3]];equality=L('field-byte-equality.json');ix={(r['field'],r['string_id']):r for r in rs}
sel=json.loads((w/'whole-field-remaining-inventory-173.json').read_text(encoding='utf-8-sig'))['remaining_ids_by_map'];keys={(m,i)for m in D[0]for i in sel[m]};assert set(ix)==keys and len(rs)==97
assert dict(Counter(r['field']for r in rs))=={'LIFE.DAT':1,'LIFE2.DAT':1,'WHITE1.DAT':55,'WHITE2.DAT':25,'WHITEBG3.DAT':15}
tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
punc=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).translate(str.maketrans({'、':',','。':'.','・':'·'})))
latin=lambda t:re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',t))
var=[];hx=[];allrefs=0;ask=[];widths={};acq=[]
for r in rs:
 k=r['field'],r['string_id'];j=r['japanese'];t=r['text'];assert t and r['apply']is False and r['status']=='draft'
 assert r['discs']==[1,2,3]and tokens(j)==tokens(t)and punc(j)==punc(t)and latin(j)==latin(t)and re.findall(r'\d+',j)==re.findall(r'\d+',t)
 assert j.count('〜')==t.count('〜')
 for a,b in zip(j.split('\n'),t.split('\n'),strict=True):
  assert len(a)-len(a.lstrip(' '))==len(b)-len(b.lstrip(' '))
  assert len(a)-len(a.rstrip(' '))==len(b)-len(b.rstrip(' '))
 by=[next(q for q in d[k[0]]if q['string_id']==k[1])for d in D];ow=[];cw=[]
 for n,q in enumerate(by,1):
  assert q['japanese']==j and q['japanese_hex']==r['japanese_hex']and q['original_references']==r['original_references']and q['original_slot_exists']
  assert q['korean']==r['current_by_disc'][str(n)]and q['patched_hex']==r['current_hex_by_disc'][str(n)]and not q['unmapped_korean_glyphs']
  assert q['reference_windows']==r['original_reference_windows_by_disc'][str(n)]and q['patched_windows']==r['current_windows_by_disc'][str(n)]
  ow +=[x[1][2]for x in q['reference_windows']if x];cw +=[x['width']for x in q['patched_windows']]
 assert r['controls']==by[0]['control_bytes']and r['ask']==by[0]['ask'];ask+=r['ask'];allrefs+=len(r['original_references'])
 assert by[1]['korean']==by[2]['korean']and by[1]['patched_hex']==by[2]['patched_hex']
 if len({q['korean']for q in by})>1:var.append(list(k))
 elif len({q['patched_hex']for q in by})>1:hx.append(list(k))
 widths[k]=(min(ow,default=None),min(cw,default=None),min(ow+cw,default=320))
 assert len(e['script_context_all97'][k[0]][str(k[1])]['excerpts'])==len(r['original_references'])
 if re.search('手に[い入]れた|もらった|ひろった',j):acq.append(k)
assert var==c['current_text_variants']and len(var)==94 and hx==c['current_same_decoded_hex_variants']==[] and not ask and not acq
assert not any(latin(r['japanese'])for r in rs)
for a in c['width_warnings']:
 om,cm,mm=widths[a[0],a[1]];assert a[3]==mm and a[5:]==[om,cm]
assert len(c['width_warnings'])==41 and c['width_over_count']==sum(a[2]>a[3]for a in c['width_warnings'])==16
assert all(a==b for a,b,_ in widths.values())
for m in['WHITE1.DAT','WHITE2.DAT','WHITEBG3.DAT']:
 assert T[0][m]['original_field_sha256']==T[0][m]['current_field_sha256']
 assert len({d[m]['original_field_sha256']for d in T})==1
 assert T[1][m]['current_field_sha256']==T[2][m]['current_field_sha256']!=T[1][m]['original_field_sha256']
 assert all(equality['discs'][str(n)][m]['original_field_sha256']==T[n-1][m]['original_field_sha256']and equality['discs'][str(n)][m]['current_field_sha256']==T[n-1][m]['current_field_sha256']for n in[1,2,3])
assert c['proposal_equal_current_by_disc']=={'1':3,'2':20,'3':20}
assert sum(len(v['valid_original_slots'])for v in e['read_manifest_by_map'].values())==523
assert sum(len(v['JP_unread_stored_ids'])for v in e['read_manifest_by_map'].values())==422
assert sum(len(v['current_not_reviewed_stored_ids'])for v in e['read_manifest_by_map'].values())==426
assert ix['WHITEBG3.DAT',163]['original_references'][0]['preceding_entries']==[['tcl',1]]and ix['WHITEBG3.DAT',163]['text'].startswith('「')
assert ix['WHITE1.DAT',46]['text'].startswith('「')and '연〜한 녹색'in ix['WHITE1.DAT',46]['text']and '연〜한 녹색'in ix['WHITE2.DAT',91]['text']
assert '붙잡'in ix['WHITEBG3.DAT',159]['current_by_disc']['2']and '붙잡'not in ix['WHITEBG3.DAT',159]['text']
assert '같은' in ix['WHITEBG3.DAT',169]['text']and ix['WHITEBG3.DAT',172]['text'].endswith('나를……』')
assert all('끝났어'in ix['WHITE1.DAT',i]['text']for i in[47,50])
assert len(c['official_signature_lexical_reuse_ids'])==6 and all('껄껄껄'in ix[tuple(k)]['text']for k in c['official_signature_lexical_reuse_ids'])
prior=set()
for f in w.glob('events-batch-*-proposals.json'):
 d=json.loads(f.read_text(encoding='utf-8-sig'))
 if isinstance(d,list):prior|={(r.get('field'),r.get('string_id'))for r in d if isinstance(r,dict)}
assert not keys&prior
for p,h in e['source_cache_sha256'].items():assert sha256((w/p).read_bytes()).hexdigest()==h
for p,h in e['reference_CSV_sha256'].items():assert sha256(Path(p).read_bytes()).hexdigest()==h
assert len(e['manual_candidate_assessment'])==7 and sum(x['candidate_rows']for x in e['manual_candidate_assessment'])==29
c['proposal_diff_count_by_disc']={str(d):97-c['proposal_equal_current_by_disc'][str(d)]for d in[1,2,3]}
(w/(pre+'checks.json')).write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
out={'result':'PASS','scope97_matches_inventory173_exactly':True,'fields':dict(Counter(r['field']for r in rs)),'stored_total':523,'target_JP_current_all3_read':97,'extra_context_JP_only_read':4,'JP_unread_stored':422,'current_unreviewed_stored':426,'source_ref_calls':allrefs,'source_JP_hex_refs_equal_all3':True,'current_text_variants':94,'current_same_decoded_hex_variants':0,'unmapped_current_glyphs':0,'display_controls_raw_LF_NEW_names_colors_English_numbers_punctuation_structural_spaces_verified':True,'ASK_calls':0,'acquisition_rows':0,'original_display_English_rows':0,'signature_lexical_reuses':6,'whole_or_closed_exact_candidates':0,'manual_literal_candidate_groups':7,'literal_candidates_including22header_matches':29,'same_event_full_utterance_transplants':0,'official_raw_rows':len(e['official_rows']),'provisional_terms':['홀리','백 마테리아'],'original_and_patched_window_sources_preserved_separately':True,'minimum_window_differences':0,'conservative_width_warnings':41,'width_over':16,'field_full_bytes_check':{'WHITE1_D1_original_equal':True,'WHITE2_D1_original_equal':True,'WHITEBG3_D1_original_equal':True,'D2_D3_current_equal':True},'readable_current_basis_recommendation':2,'proposal_equal_current_by_disc':c['proposal_equal_current_by_disc'],'proposal_diff_by_disc':c['proposal_diff_count_by_disc'],'speaker163_original_call':'tcl/1 @0x03c0; displayed speaker unlabelled; actual speaker not fixed','human_all97_KO_readback_and_all_refs_neighborhoods_read':True,'source_cache_and_CSV_hashes_unchanged':True,'existing_published_overlap':0,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_game_execution':True,'artifact_sha256':{pre+n:sha256((w/(pre+n)).read_bytes()).hexdigest()for n in['suggestions.json','checks.json','evidence.json','official-references.json','notes.md','field-byte-equality.json']}}
(w/(pre+'final-validation.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(out,ensure_ascii=False,indent=2))
