from pathlib import Path
from hashlib import sha256
import json,re,copy
w=Path('work');L=lambda n:json.loads((w/n).read_text(encoding='utf-8-sig'))
p=L('event-translation-progress.json');a=L('translation-progress-audit.json');old=L('whole-field-remaining-inventory-161.json');assert len(p['outputs'])==184 and p['unique_field_coverage']==a
source=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl');assert sha256(source.read_bytes()).hexdigest()==old['source_index_sha256'];src=set();names={}
with source.open(encoding='utf-8-sig')as f:
 for r in map(json.loads,f):
  if r['original_references']:
   src.add((r['field'],r['string_id']))
   if any(q['opcode']=='mpnam'for q in r['original_references']):names.setdefault(r['field'],set()).add(r['japanese'])
base_remaining={(m,i)for m,ids in old['remaining_ids_by_map'].items()for i in ids};base=src-base_remaining;assert len(src)==13118 and len(base)==9641
manual=set();files=[];hashes={}
for path in sorted(w.glob('events-batch-*.txt')):
 match=re.match(r'events-batch-(\d+)',path.name)
 if not match or int(match[1])>184:continue
 field=None;files.append(path.name);hashes[path.name]=sha256(path.read_bytes()).hexdigest()
 for line in path.read_text(encoding='utf-8-sig').splitlines():
  if line.startswith('[')and line.endswith(']'):
   field=line[1:-1];field=field if field.endswith('.DAT')else field+'.DAT'
  elif field:
   m=re.match(r'^(\d+)\|',line)
   if m and(field,int(m[1]))in src:manual.add((field,int(m[1])))
published=base|manual;remain=src-published;assert len(published)==11497==a['translated_unique_ids']and len(remain)==1621 and len(manual)==11414
by={}
for m,i in sorted(remain):by.setdefault(m,[]).append(i)
nontext={(r['field'],r['string_id'])for r in a['reviewed_nontext_reference_locations']};assert nontext<=remain
result={'basis_output':184,'source_unique_ids':13118,'published_draft_unique_ids':11497,'remaining_indexed_ids_without_translation_draft':1621,'includes_resolved_nontext_ids_count':3,'remaining_indexed_ids_excluding_already_classified_nontext':1618,'remaining_maps':len(by),'remaining_ids_by_map':by,'remaining_map_name_metadata':{m:sorted(names.get(m,[]))for m in by},'resolved_nontext_ids':a['reviewed_nontext_reference_locations'],'unread_extraction_fields':old['unread_extraction_fields'],'manual_unique':len(manual),'opening_unique_unchanged_from_verified161':83,'counting_method':'原本참조13118집합과161독립검증9641집합,현재발행번호184이하수동TXT11414고유ID합집합으로재계산.초기83는불변02와161검증계승.메타데이터스캔은미독해대사독해로세지않음.'.replace('原本','원본'),'source_index_sha256':old['source_index_sha256'],'manual_files_used':files,'manual_file_sha256':hashes,'pending_worker_suggestions_not_counted':True,'not_whole_task_percent':True,'new_translation_coverage':0,'no_build_or_execution':True}
assert len(result['unread_extraction_fields'])==85;dest=w/'whole-field-remaining-inventory-184.json';assert not dest.exists();dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');p['whole_field_remaining_inventory_184']={'source_unique':13118,'draft_unique':11497,'remaining_indexed':1621,'remaining_nontext':3,'remaining_prose_references':1618,'remaining_maps':len(by),'failed_fields':85,'independently_reconciled':True,'file':str(dest),'new_coverage':0};(w/'event-translation-progress.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('독립재집계',len(published),'남은',len(remain),'비문장3제외',len(remain-nontext),'지도',len(by),'미추출85유지')
