from pathlib import Path
from collections import Counter
from hashlib import sha256
import csv,json,re
w=Path('work');load=lambda n:json.loads((w/n).read_text('utf-8-sig'))
ds=[load(f'events-extraction-cosmo-disc{d}.json')for d in (1,2,3)]
ts=[load(f'cosmo-topology-disc{d}-102.json')for d in (1,2,3)]
ss=[load(f'cosmo-event-scripts-disc{d}-102.json')for d in (1,2,3)]
selected=['COS_BTM.DAT','COSIN1_1.DAT','COSMO.DAT','COS_TOP.DAT']
inventory={};external=set()
for m,rs in ds[0].items():
 for a,b,c in zip(*(x[m]for x in ds),strict=True):
  for k in ('string_id','japanese','japanese_hex','original_references'):assert a[k]==b[k]==c[k],(m,k)
 assert len({t[m]['original_event_sha256']for t in ts})==1,m
 assert ss[0][m]==ss[1][m]==ss[2][m]
 jumps=[{'at':l.split(':')[0],'target':int.from_bytes(bytes.fromhex(l.split('mjump ',1)[1])[:2],'little')}for l in ss[0][m].splitlines()if 'mjump 'in l]
 gateways=sorted({i for i in ts[0][m]['gateways']if i!=32767})
 external.update(i for i in gateways+[q['target']for q in jumps]if not 0x20d<=i<=0x226)
 text_diffs={str(d+1):[a['string_id']for a,b in zip(rs,ds[d][m])if a['korean']!=b['korean']]for d in (1,2)}
 byte_diffs={str(d+1):[a['string_id']for a,b in zip(rs,ds[d][m])if a['patched_hex']!=b['patched_hex']]for d in (1,2)}
 inventory[m]={'slots':len(rs),'direct':sum(bool(r['original_references'])for r in rs),'no_direct_ids':[r['string_id']for r in rs if not r['original_references']],'original_event_sha256':ts[0][m]['original_event_sha256'],'original_and_references_all3_equal':True,'current_text_diff_vs_disc1':text_diffs,'current_byte_diff_vs_disc1':byte_diffs,'gateway_ids':gateways,'script_map_jumps':jumps,'original_all_slots_human_read':True,'current_all_slots_human_read':m in selected,'source_unread_ids':[],'current_unread_ids':[]if m in selected else[r['string_id']for r in rs]}
 assert all(r['japanese']is not None for r in rs),m
plan={'scope':'코스모 캐니언 지역26맵의 원문·현재 한글·원본 호출. 세 디스크 비교. ROM 빌드·실행 없음.','map_inventory_basis':['전체 필드 색인의 지역 지도명·인접 연속ID와 원본 게이트·mjump 대조','https://wiki.ffrtt.ru/index.php/FF7/Field/Field_ID'],'maps':inventory,'maps_total':len(inventory),'slots_total':sum(v['slots']for v in inventory.values()),'direct_total':sum(v['direct']for v in inventory.values()),'original_human_read_slots':469,'current_human_read_slots':sum(inventory[m]['slots']for m in selected),'selected_batch_102_maps':selected,'planned_direct_102':85,'published_direct':0,'remaining_direct':449,'external_jump_ids':sorted(external),'external_jump_names':{'18':'WM17: 월드 연결, 원래 전체 색인의 필드 해석 실패 범위와 별도 월드 문구 구분','74':'FSHIP_3: 비공정 연결, 후속 전체 목표에 포함','742':'MD_E1: 전환 맵, 이번 지역85행에 넣지 않음'},'unread_note':'일본어469슬롯은 본 세션이 전문을 직접 읽었다. 현재 한글은 이번 네 맵87슬롯만 전문을 읽었고 나머지는 아직 읽지 않은 것으로 표시. byte 동일성과 text 동일성을 별도로 기록한다.','whole_source_unread_fields_note':'원래 Text-Review에는 읽지 못한 필드가85개 있어 전체 진행 분모13118이 모든 원문을 포괄한다고 주장하지 않는다. 이번 지역26개에는 원본 해석 실패가 없다.','proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
assert plan['maps_total']==26 and plan['slots_total']==469 and plan['direct_total']==449 and plan['current_human_read_slots']==87
original_index=Path(r'C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/검수·보관/Text-Review/field-lines.jsonl')
indexed={}
for line in original_index.open(encoding='utf-8-sig'):
 r=json.loads(line)
 if r['field']in inventory and r['original_references']:
  indexed[r['field'],r['string_id']]=r
assert len(indexed)==449
for m,rs in ds[0].items():
 for r in rs:
  if r['original_references']:
   old=indexed[m,r['string_id']]
   assert old['japanese']==r['japanese']and old['japanese_hex']==r['japanese_hex']and old['original_references']==r['original_references']
plan['source_index_sha256']=sha256(original_index.read_bytes()).hexdigest()
plan['source_caches_sha256']={f'events-extraction-cosmo-disc{d}.json':sha256((w/f'events-extraction-cosmo-disc{d}.json').read_bytes()).hexdigest()for d in (1,2,3)}
plan['selected_current_all3_text_and_bytes_equal']=all(ds[0][m][i]['korean']==ds[1][m][i]['korean']==ds[2][m][i]['korean']and ds[0][m][i]['patched_hex']==ds[1][m][i]['patched_hex']==ds[2][m][i]['patched_hex']for m in selected for i in range(len(ds[0][m])))
assert plan['selected_current_all3_text_and_bytes_equal']
relations=[]
for m,i,n,j in [('COS_BTM.DAT',61,'BUGIN1A.DAT',13),('COSIN1_1.DAT',12,'COSIN3.DAT',18)]:
 a=ds[0][m][i];b=ds[0][n][j]
 assert a['japanese']==b['japanese']and a['japanese_hex']==b['japanese_hex']
 relations.append({'first':[m,i],'second':[n,j],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'identical_original_text_and_bytes':True,'later_proposal_must_match':True})
plan['same_original_callbacks']=relations
raw=[];counts={}
root=Path(r'C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline/원본자료/리메이크-리버스')
for ed in ('Remake','Rebirth'):
 with (root/(ed+'.csv')).open(encoding='utf-8-sig',newline='')as f:rows=list(csv.DictReader(f))
 counts[ed]={'total_scanned_rows':len(rows),'csv_sha256':sha256((root/(ed+'.csv')).read_bytes()).hexdigest()}
 for r in rows:
  retain=(ed=='Rebirth'and r['file']=='8600-COSME_TxtRes.csv'and(any(r['id'].startswith('$C2910_MAIN_'+x+'_')for x in ('0800','0900','1000','1700','4200','5000','7700'))or r['id']=='$C2910_MAIN_3100_1600_00_csr'))or(ed=='Remake'and any(t in r['jp_text']for t in ('至上の幸福','星命学')))
  if retain:raw.append({'edition':ed,**r})
plan['official_reference_reading_note']='대조표 전체는 검색·스캔했고 저장된 선택 원시행만 이번 독해 범위다. 공백·부호 정규화 결과로 대사 일치를 단정하지 않는다.'
for fn,obj in [('cosmo-reading-plan-102.json',plan),('cosmo-original-callbacks-102.json',relations),('cosmo-official-references-102.json',raw),('cosmo-reference-query-counts-102.json',counts)]:
 (w/fn).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('코스모 준비',plan['maps_total'],'맵',plan['direct_total'],'직접참조 / 원문독해',469,'현재독해',87,'공식원시행',len(raw),'외부연결',sorted(external))
