from pathlib import Path
import json,csv,re
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스');allr=[]
for e in['Remake','Rebirth']:
 with(p/(e+'.csv')).open(encoding='utf-8-sig',newline='')as f:rr=list(csv.DictReader(f))
 for n,r in enumerate(rr,2):allr.append({'edition':e,'csv_row':n,**r})
phrases=['ほんとのクラウド','本当のクラウド','自分自身の力','私が見つけた','しぶとい','どこへ帰れば','希望の光','看病','ミディール','ミメット','ふういん','ライフストロンガー','不幸中の','お帰り','ひとなつっこい','死んだかと思った','魔晄中毒','ライフストリーム','メテオ']
for phrase in phrases:
 rr=[r for r in allr if phrase in r['jp_text']]
 print('\nPHRASE',phrase,'COUNT',len(rr))
 for r in rr[:14]:print(r['edition'],r['file'],r['id'],r.get('jp_actor'),repr(r['jp_text']),repr(r['kr_text']))
