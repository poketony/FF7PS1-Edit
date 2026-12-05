from pathlib import Path
w=Path('work');p=w/'parallel-178-mideel-village-plan.txt';m=None;rr={}
for l in(w/'parallel-178-mideel-village-reason-review.txt').read_text(encoding='utf-8-sig').splitlines():
 if l.startswith('['):m=l[1:-1];continue
 if l:i,r=l.split('|',1);rr[m,int(i)]=r
out=[]
for l in p.read_text(encoding='utf-8-sig').splitlines():
 if l.startswith('['):m=l[1:-1];m=m if m.endswith('.DAT')else m+'.DAT'
 elif l:
  i,t,r=l.split('|',2);l='|'.join([i,t,rr.get((m,int(i)),r)])
 out.append(l)
p.write_text('\n'.join(out)+'\n',encoding='utf8');print('readable reasons',len(rr))
