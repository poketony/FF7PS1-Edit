from pathlib import Path
import json
w=Path('work');pre='parallel-187-cloud-memory-';S=json.loads((w/'parallel-translation-assignments-185187.json').read_text(encoding='utf-8-sig'))['jobs']['187']['maps'];D=[json.loads((w/(pre+f'disc{n}.json')).read_text(encoding='utf-8-sig'))for n in[1,2,3]];T=[json.loads((w/(pre+f'topology-disc{n}.json')).read_text(encoding='utf-8-sig'))for n in[1,2,3]];stats={}
for m,ids in S.items():
 by={i:[next(r for r in d[m]if r['string_id']==i)for d in D]for i in ids}
 stats[m]={'count':len(ids),'original_all3_equal':len({t[m]['original_field_sha256']for t in T})==1,'D1_current_equals_JP_full_FIELD':T[0][m]['current_field_sha256']==T[0][m]['original_field_sha256'],'D2_D3_current_FIELD_equal':T[1][m]['current_field_sha256']==T[2][m]['current_field_sha256'],'current_text_variants':sum(len({r['korean']for r in a})>1 for a in by.values()),'current_unmapped':sum(bool(r['unmapped_korean_glyphs'])for a in by.values()for r in a),'ASK_calls':sum(len(a[0]['ask'])for a in by.values())}
 for i,a in by.items():
  if a[1]['korean']!=a[2]['korean']:print('D3_DIFFERENT',m,i,a[2]['korean'].replace('\n','↵'))
  if a[0]['korean']!=a[1]['korean']and not stats[m]['D1_current_equals_JP_full_FIELD']:print('D1_DIFFERENT',m,i,a[0]['korean'].replace('\n','↵'))
print(json.dumps(stats,ensure_ascii=False,indent=2));(w/(pre+'initial-scope-checks.json')).write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
