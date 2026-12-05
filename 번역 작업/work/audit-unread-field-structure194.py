from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
import json,sys,struct
w=Path('work');inv=json.loads((w/'whole-field-remaining-inventory-184.json').read_text(encoding='utf8'));targets=[r['field']for r in inv['unread_extraction_fields']];assert len(targets)==85
pipeline=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline');sys.path.insert(0,str(pipeline/'tools'))
from common.disc import Disc,image_path
from text import review
records=[];images=[]
for n in(1,2,3):
 path=image_path(pipeline.parent/'OriginalROM-JP',n);before=path.stat();images.append({'disc':n,'path':str(path),'size':before.st_size,'mtime_ns':before.st_mtime_ns})
 with path.open('rb')as stream:
  d=Disc(stream)
  for m in targets:
   lba,raw=d.file('FIELD',m);tag=raw[:8].split(bytes([0]),1)[0].decode('ascii',errors='replace')
   try:
    lay=review.read_field(raw);result={'parsed':True,'stored_strings':len(lay.strings),'warning':lay.warning}
   except Exception as e:result={'parsed':False,'error_type':type(e).__name__,'error':str(e)}
   records.append({'disc':n,'field':m,'lba':lba,'size':len(raw),'sha256':sha256(raw).hexdigest(),'tag':tag,'tag_matches_filename_stem':tag.lower()==Path(m).stem.lower(),'first_u32_le':struct.unpack_from('<I',raw)[0],'first64_hex':raw[:64].hex(' ').upper(),'nonzero_bytes':sum(b!=0 for b in raw),'raw_payload_hex':raw.hex().upper(),'reader_result':result})
 after=path.stat();assert before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns
by=defaultdict(list)
for r in records:by[r['field']].append(r)
result={'audit_batch_planned':194,'scope':'summary미추출85DAT의3장255물리payload읽기와기존해독기실패재현','source_summary_file_sizes_are_JP_and_KR_not_per_disc':True,'records':records,'all3_same_per_field':{m:len({r['sha256']for r in rs})==1 for m,rs in by.items()},'counts':{'files':85,'physical_payloads':255,'size_histogram':dict(Counter(r['size']for r in records)),'filename_tag_matches':sum(r['tag_matches_filename_stem']for r in records),'parsed':sum(r['reader_result']['parsed']for r in records),'errors':dict(Counter(r['reader_result'].get('error','')for r in records))},'original_images_metadata':images,'source_and_pipeline_readonly':True,'no_translation_or_coverage_claim':True,'no_claim_of_zero_text_based_only_on_parse_failure':True,'no_build_or_execution':True}
p=w/'unread-field-structure-evidence-194.json';assert not p.exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(result['counts']);print('all3same',all(result['all3_same_per_field'].values()));print('tag_mismatch',[(r['disc'],r['field'],r['tag'])for r in records if not r['tag_matches_filename_stem']])
