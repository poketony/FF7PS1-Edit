from pathlib import Path
import json,re
from collections import Counter
from hashlib import sha256
w=Path('work');pr='parallel-170-whirlwind-core-';L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
rr=L(pr+'suggestions.json');chk=L(pr+'checks.json');ev=L(pr+'evidence.json');D=[L(pr+f'disc{d}.json')for d in(1,2,3)];keys={(r['field'],r['string_id'])for r in rr};assert len(rr)==len(keys)==81
inv=L('whole-field-remaining-inventory-161.json')['remaining_ids_by_map'];assert keys=={(m,i)for m in ['TRNAD_51.DAT','TRNAD_52.DAT','TRNAD_53.DAT']for i in inv[m]}
control=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t.replace('{NEW}\n','{NEW}'))
punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
lexical=['スカーレット','ルーファウス','ナンバー','パーフェクト','コピー','ライフストリーム','プレッシャー','モンスター','レポート']
stats=Counter();currvariants=[];hexonly=[]
for r in rr:
 m=r['field'];i=r['string_id'];by=[next(t for t in d[m]if t['string_id']==i)for d in D];b=by[0];jp=r['japanese'];ko=r['text']
 assert all(r[k]==b[k]for k in ['japanese','japanese_hex','original_references'])and b['original_references']
 assert all(len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by})==1 for k in ['japanese','japanese_hex','original_references'])
 assert control(jp)==control(ko)and punctuation(jp)==punctuation(ko)
 assert jp.count('〜')==ko.count('〜')and re.findall(r'\d+',jp)==re.findall(r'\d+',ko)
 assert re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',jp))==re.findall(r'[A-Za-z]+',re.sub(r'\{[^{}]*\}','',ko))
 for fn in [lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n')))
 cleaned=jp
 for word in lexical:cleaned=cleaned.replace(word,'')
 assert cleaned.count('ー')==ko.count('ー'),(m,i,'expressive long vowel')
 assert not any(v['unmapped_korean_glyphs']for v in by)and not r['ask']and r['apply']is False
 assert r['current_by_disc']=={str(d+1):v['korean']for d,v in enumerate(by)}and r['current_hex_by_disc']=={str(d+1):v['patched_hex']for d,v in enumerate(by)}
 if len({v['korean']for v in by})>1:currvariants.append([m,i])
 elif len({v['patched_hex']for v in by})>1:hexonly.append([m,i])
 stats['keep'if ko==r['current']else'edit']+=1
q={(r['field'],r['string_id']):r for r in rr}
assert'내가…………{PAUSE}하겠습니다'in q['TRNAD_51.DAT',37]['text']and'고마웠어.\n 그리고……미안합니다'in q['TRNAD_51.DAT',43]['text']
assert'끝내 되지는 못했습니다'in q['TRNAD_51.DAT',47]['text']and'클라우드를 부르는 티파의 외침'in q['TRNAD_51.DAT',63]['reason']
assert q['TRNAD_52.DAT',16]['text'].count('세피로스')==3 and q['TRNAD_51.DAT',73]['text'].count('ー')==5
assert q['TRNAD_51.DAT',28]['text'].replace('{BARRET}','{RED XIII}')==q['TRNAD_51.DAT',29]['text']
assert len(currvariants)==0 and len(hexonly)==17 and stats==Counter({'edit':62,'keep':19})
assert all(sha256((w/n).read_bytes()).hexdigest()==h for n,h in ev['source_cache_hashes'].items())
assert all(sha256(Path(n).read_bytes()).hexdigest()==h for n,h in ev['reference_csv_sha256'].items())
report={'independent_saved_file_reread':True,'rows':81,'stats':dict(stats),'all_selected_original_JP_hex_refs_same_3discs':True,'source_controls_LF_pages_PAUSE_names_colors_English_digits_spaces_punctuation_waves_expressive_long_marks_preserved':True,'normal_lexical_long_vowels_not_forced_into_Korean':lexical,'ask_calls':0,'acquisitions':0,'official_reference_rows':len(ev['official_rows']),'raw_exact_candidates':0,'same_event_full_transplants':0,'current_unmapped':0,'current_text_variants':currvariants,'same_current_text_hex_variants':hexonly,'width_warnings':len(chk['width_warnings']),'width_over_count':chk['width_over_count'],'speaker_held':chk['speaker_judgment_held'],'final_wording_held':[],'stored':95,'actually_source_current_read':81,'unread_stored':14,'source_cache_hashes_unchanged':True,'reference_CSV_hashes_unchanged':True,'root_adjustment47_and_metadata63_applied':True,'only_clone_prefix_written':True,'proposed_encoding_checked':False,'runtime_checked':False,'apply':False,'no_build_or_execution':True}
(w/(pr+'final-validation.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('170 최종 독립검사 통과',report['rows'],dict(stats),'폭',report['width_warnings'],report['width_over_count'],'화자보류2/문구보류0')
for key in [('TRNAD_51.DAT',47),('TRNAD_51.DAT',63)]:print(key,q[key]['text'],q[key]['reason'])
