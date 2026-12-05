from pathlib import Path
import csv,json
p=Path('C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스');refs=[]
for ed in['Remake','Rebirth']:
 with(p/(ed+'.csv')).open(encoding='utf-8-sig',newline='')as f:rr=list(csv.DictReader(f))
 refs +=[{'edition':ed,'csv_row':i,**r}for i,r in enumerate(rr,2)]
for q in['キーストーン','ミスリル','雷の指輪','金の腕輪','大いなる福音','ものまね','HPMPいれかえ','まほうみだれうち','ナイツオブラウンド','チョコボせんにん','チョコボ仙人','山チョコボ','川チョコボ','カラブ','ゼイオ','てきのわざ','マインドフィールド','認めてほし','本当のあなた','本当の自分','自分自身で','自分を追いつめ','また会うため','みんな、待って','みんな待って','帰ろう']:
 rr=[r for r in refs if q in r['jp_text']];print('\nPHRASE',q,'COUNT',len(rr))
 for r in rr[:7]:print(r['edition'],r['file'],r['id'],r.get('jp_actor'),repr(r['jp_text']),repr(r['kr_text']))
