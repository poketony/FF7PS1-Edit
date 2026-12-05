from pathlib import Path
import csv,json
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스');refs=[]
for ed in['Remake','Rebirth']:
 with(p/(ed+'.csv')).open(encoding='utf-8-sig',newline='')as f:rr=list(csv.DictReader(f))
 refs +=[{'edition':ed,'csv_row':i,**r}for i,r in enumerate(rr,2)]
for q in ['ホーリー','白マテリア','黒マテリア','ブーゲンハーゲン','ホーホーホウ','ホーホー','ふみ外し','踏み外し','7日間','セフィロスを止め','その方法','未来と','俺たちでしょ','俺たちって','あとは俺','頭がパンク']:
 rr=[r for r in refs if q in r['jp_text']];print('\nPHRASE',q,'COUNT',len(rr))
 for r in rr[:16]:print(r['edition'],r['file'],r['id'],r.get('jp_actor'),repr(r['jp_text']),repr(r['kr_text']))
