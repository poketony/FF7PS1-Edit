from pathlib import Path
import json,re
w=Path('work');d=json.loads((w/'parallel-178-mideel-village-disc1.json').read_text(encoding='utf-8-sig'));p={};m=None
for l in(w/'parallel-178-mideel-village-plan.txt').read_text(encoding='utf-8-sig').splitlines():
 if l.startswith('['):m=l[1:-1];m=m if m.endswith('.DAT')else m+'.DAT';continue
 if not l:continue
 i,t,r=l.split('|',2);p[m,int(i)]=(t.replace('↵','\n'),r)
punc=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
for m,rs in d.items():
 for r in rs:
  jp=r['japanese'];ko=p[m,r['string_id']][0];fail=[]
  if punc(jp)!=punc(ko):fail.append(('punct',punc(jp),punc(ko)))
  if re.findall(r'\{[^{}]*\}|\n',jp)!=re.findall(r'\{[^{}]*\}|\n',ko):fail.append('token')
  for f in[lambda s:len(s)-len(s.lstrip(' ')),lambda s:len(s)-len(s.rstrip(' '))]:
   if list(map(f,jp.splitlines()))!=list(map(f,ko.splitlines())):fail.append('space')
  if jp.count('〜')!=ko.count('〜'):fail.append('wave')
  if fail:print(m,r['string_id'],fail,'\nJP',jp.replace('\n','↵'),'\nKO',ko.replace('\n','↵'))
print('PLAN',len(p))
