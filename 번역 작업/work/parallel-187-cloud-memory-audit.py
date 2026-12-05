from pathlib import Path
import json,re
w=Path('work');pre='parallel-187-cloud-memory-';D=json.loads((w/(pre+'disc2.json')).read_text(encoding='utf-8-sig'));sel=json.loads((w/'parallel-translation-assignments-185187.json').read_text(encoding='utf-8-sig'))['jobs']['187']['maps'];P={};m=None
for l in(w/(pre+'plan.txt')).read_text(encoding='utf-8-sig').splitlines():
 if l.startswith('['):m=l[1:-1];continue
 if l.strip():i,t,n=l.split('|',2);k=m,int(i);assert k not in P;P[k]=(t.replace('↵','\n'),n)
assert set(P)=={(m,i)for m,ids in sel.items()for i in ids}
p=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+]',re.sub(r'\{[^{}]*\}','',t).translate(str.maketrans({'、':',','。':'.','・':'·'})))
lexical=['マインドフィールド','ソルジャー','ライフストリーム','キーストーン','ゴールドソーサー','モンスター','エネルギー']
fail=0
for m,ids in sel.items():
 for i in ids:
  r=next(r for r in D[m]if r['string_id']==i);j=r['japanese'];k=P[m,i][0];err=[]
  if p(j)!=p(k):err.append(('PUNC',p(j),p(k)))
  if re.findall(r'\{[^{}]*\}|\n',j)!=re.findall(r'\{[^{}]*\}|\n',k):err.append('CODE')
  if j.count('〜')!=k.count('〜'):err.append('WAVE')
  b=j
  for s in lexical:b=b.replace(s,'')
  if b.count('ー')!=k.count('ー'):err.append(('LONG',b.count('ー'),k.count('ー')))
  for f in[lambda t:len(t)-len(t.lstrip(' ')),lambda t:len(t)-len(t.rstrip(' '))]:
   if list(map(f,j.split('\n')))!=list(map(f,k.split('\n'))):err.append('SPACES')
  if re.findall(r'\d+',j)!=re.findall(r'\d+',k):err.append(('NUM',re.findall(r'\d+',j),re.findall(r'\d+',k)))
  if err:fail+=1;print(m,i,err,'\nJP',j.replace('\n','↵'),'\nKO',k.replace('\n','↵'))
print('PLAN',len(P),'FAIL',fail)
