from pathlib import Path
from hashlib import sha256
from copy import deepcopy
import json,re
root=Path.cwd();w=root/'work';out=root/'outputs'
assert str(root).replace('\\','/').endswith('/FF7PS1-Edit/번역 작업')
changes={
80:('GLDST.DAT',40,' 현재 보유 GP\n {RNUM} GP','88번 GHOTIN_1/15·91번 BIGWHEEL/36과 일본어·바이트가 같은 잔액 표시. 현재 보유 GP로 연결하고 두 줄 앞1칸·{RNUM}·GP를 보존.'),
81:('COLOIN1.DAT',34,' 현재 보유 GP\n {RNUM} GP','80번 GLDST/40·88번 GHOTIN_1/15와 일본어·바이트가 같은 잔액 표시. 같은 현재 보유 GP로 연결하고 원래 공백·제어를 보존.'),
88:('GHOTIN_1.DAT',12,'{YUFFIE}\n「그렇게, 느긋하게 있어도 돼〜?\n {CAIT SITH}를 쫓아야 하잖아?」','유피의 놀리듯 재촉하는 말투와 첫 질문의 물결표를 유지. 둘째 문장은80·81·91번과 실제 일본어·바이트가 같아 기존 쫓아야 하잖아?로 연결.'),
91:('BIGWHEEL.DAT',33,'{YUFFIE}\n「그렇게, 느긋하게 있어도 돼?\n {CAIT SITH}를 쫓아야 하잖아?」','80번 GLDST/15·GAMES/43,81번 COLOIN1/77과 전체 일본어·바이트가 같아 같은 한국어로 연결.88번 호텔의 첫 질문 장단 차이는 보존하고 동일 둘째 문장도 같게 옮김.')}
# Above is a raw script string: restore the intended newline escapes in text values below.
changes={n:(f,s,t.replace('\\n','\n'),r)for n,(f,s,t,r)in changes.items()}
intro_swaps={
88:('이 네 줄을 모두 같은 명령형으로 만들지 않았다.','이 네 줄을 모두 같은 명령형으로 만들지 않았다. 유피의 첫 질문은80·81번과 실제 장단이 다르지만, 같은 둘째 문장은 쫓아야 하잖아?로 연결했다. 첫 질문의 물결표를 지우지 않으면서 동일한 추격 독촉도 달리 옮기지 않는다.'),
91:('유피의 이번 いいのか에는 호텔 い〜の의 늘임이 없다. 이 차이를 삭제해 엄격 일치라고 판정하지 않았다. 공통 추격 권유의 마지막 한국어는 세 경우 모두 호텔과 같게 맞췄다.','유피의 이번 いいのか에는 호텔 い〜の의 늘임이 없다. 첫 질문의 실제 차이를 보존하되, 둘째 문장 {CAIT SITH}を追うんじゃないのか?는 글자와 바이트가 같으므로80·81번의 쫓아야 하잖아?로 연결했다. 첫 질문에 차이가 있다는 이유로 같은 둘째 문장을 달리 옮기지 않는다. 공통 추격 권유의 마지막 한국어는 세 경우 모두 호텔과 같게 맞췄다.')}
paths={n:{'json':w/f'events-batch-{n}-proposals.json','plan':w/f'events-batch-{n}.txt','review':w/f'events-batch-{n}-review.md','output':next(out.glob(f'{n}-*'))}for n in changes}
for n in intro_swaps:paths[n]['intro']=w/f'events-batch-{n}-intro.md'
paths[80]['checks']=w/'events-batch-80-checks.json'
files={p for d in paths.values()for p in d.values()}
before_bytes={p:p.read_bytes()for p in files}
before_json={n:json.loads(paths[n]['json'].read_text(encoding='utf-8-sig'))for n in changes}
source_paths=[]
for stem in ['gold-entry','gold-battle-square','gold-night']:
 source_paths.extend(w/f'events-extraction-{stem}-disc{d}.json'for d in [1,2,3])
source_sha={str(p.relative_to(root)):sha256(p.read_bytes()).hexdigest()for p in source_paths}
sources={(stem,d):json.loads((w/f'events-extraction-{stem}-disc{d}.json').read_text(encoding='utf-8-sig'))for stem in ['gold-entry','gold-battle-square','gold-night']for d in [1,2,3]}
for n,(f,s,_,_)in changes.items():
 r=next(q for q in before_json[n]if(q['field'],q['string_id'])==(f,s))
 stem='gold-entry'if n==80 else'gold-battle-square'if n==81 else'gold-night'
 for d in [1,2,3]:
  q=next(q for q in sources[stem,d][f]if q['string_id']==s)
  for k in ['japanese','japanese_hex','original_references']:assert r[k]==q[k],(n,d,k)
  assert r['current_by_disc'][str(d)]==q['korean']

# Every edit below preserves the file's existing BOM and newline convention.
def read(p):return p.read_bytes().decode('utf-8-sig')
def write(p,t):
 raw=before_bytes[p];bom=b'\xef\xbb\xbf'if raw.startswith(b'\xef\xbb\xbf')else b''
 if b'\r\n'in raw and'\r\n'not in t:t=t.replace('\n','\r\n')
 p.write_bytes(bom+t.encode('utf-8'))
def code(t):return '`'+re.sub(r'(?m)^ +',lambda m:'␠'*len(m.group()),t).replace('\n','↵')+'`'
records=[]
for n,(f,s,t,reason)in changes.items():
 rows=deepcopy(before_json[n]);r=next(q for q in rows if(q['field'],q['string_id'])==(f,s));old=deepcopy(r)
 assert t!=r['text']
 assert re.findall(r'\{[^{}]+\}|\n|[〜!?「」]',r['text'])==re.findall(r'\{[^{}]+\}|\n|[〜!?「」]',t)
 r['text']=t;r['reason']=reason
 write(paths[n]['json'],json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 lines=read(paths[n]['plan']).splitlines(keepends=True);sec='';hits=0
 for i,line in enumerate(lines):
  body=line.rstrip('\r\n');eol=line[len(body):]
  if body.startswith('['):sec=body[1:-1]
  if sec==f.removesuffix('.DAT')and body.startswith(str(s)+'|'):
   cells=body.split('|');assert cells[1]=='@'or cells[1].replace('↵','\n')==old['text']
   cells[1]=t.replace('\n','↵');cells[2]=reason;lines[i]='|'.join(cells)+eol;hits+=1
 assert hits==1,(n,hits)
 write(paths[n]['plan'],''.join(lines))
 for kind in ['review','output']:
  path=paths[n][kind];txt=read(path);lines=txt.splitlines(keepends=True);heading='';hits=0
  for i,line in enumerate(lines):
   body=line.rstrip('\r\n');eol=line[len(body):]
   if body.startswith('## '):heading=body
   if f in heading and body.startswith(f'| **{s}** ·'):
    cells=body.split(' | ');assert len(cells)==6,(n,kind,len(cells))
    assert cells[1]==code(old['japanese'])and cells[2]==code(old['current'])and cells[3]==code(old['text'])
    cells[3]=code(t);cells[4]=reason;lines[i]=' | '.join(cells)+eol;hits+=1
  assert hits==1,(n,kind,hits)
  txt=''.join(lines)
  if n in intro_swaps:
   a,b=intro_swaps[n];assert txt.count(a)==1;txt=txt.replace(a,b)
  write(path,txt)
 if n in intro_swaps:
  path=paths[n]['intro'];txt=read(path);a,b=intro_swaps[n];assert txt.count(a)==1;write(path,txt.replace(a,b))
 assert paths[n]['output'].read_bytes()==paths[n]['review'].read_bytes()
 records.append({'batch':n,'field':f,'string_id':s,'japanese':old['japanese'],'japanese_hex':old['japanese_hex'],'original_references':old['original_references'],'current_unchanged':old['current'],'before':old['text'],'after':t,'reason':reason,'JP_current_hex_refs_controls_unchanged':True})
checks_path=paths[80]['checks'];checks=json.loads(read(checks_path));assert checks['stats']=={'edit':119,'keep':21,'ask':9};checks['stats']['edit']=120;checks['stats']['keep']=20
checks['retrospective_same_GP_wording_96']={'field':'GLDST.DAT','string_id':40,'previous_keep_became_edit':True,'new_field_coverage':0}
write(checks_path,json.dumps(checks,ensure_ascii=False,indent=2)+'\n')

# Verify every source/current and unrelated proposal field, as well as the two exact links.
after_json={n:json.loads(paths[n]['json'].read_text(encoding='utf-8-sig'))for n in changes}
for n,(f,s,_,_)in changes.items():
 for a,b in zip(before_json[n],after_json[n],strict=True):
  assert a.keys()==b.keys()
  changed=[k for k in a if a[k]!=b[k]]
  assert set(changed)==({'text','reason'}if(a['field'],a['string_id'])==(f,s)else set()),(n,a['string_id'],changed)
 assert paths[n]['output'].read_bytes()==paths[n]['review'].read_bytes()
for p in source_paths:assert sha256(p.read_bytes()).hexdigest()==source_sha[str(p.relative_to(root))]
lookup={n:{(r['field'],r['string_id']):r for r in rows}for n,rows in after_json.items()}
gp=[lookup[n][f,s]for n,f,s in [(80,'GLDST.DAT',40),(81,'COLOIN1.DAT',34),(88,'GHOTIN_1.DAT',15),(91,'BIGWHEEL.DAT',36)]]
assert all(len({r[k]for r in gp})==1 for k in ['japanese','japanese_hex','text'])
base=[lookup[n][f,s]for n,f,s in [(80,'GLDST.DAT',15),(80,'GAMES.DAT',43),(81,'COLOIN1.DAT',77),(91,'BIGWHEEL.DAT',33)]]
assert all(len({r[k]for r in base})==1 for k in ['japanese','japanese_hex','text'])
u=lookup[88]['GHOTIN_1.DAT',12]
assert u['japanese']!=base[0]['japanese']and u['text']!=base[0]['text']
assert u['japanese'].splitlines()[-1]==base[0]['japanese'].splitlines()[-1]
assert u['japanese_hex'].rsplit(' E7 ',1)[-1]==base[0]['japanese_hex'].rsplit(' E7 ',1)[-1]
assert u['text'].splitlines()[-1]==base[0]['text'].splitlines()[-1]
assert u['text'].splitlines()[1]==next(r for r in before_json[88]if(r['field'],r['string_id'])==('GHOTIN_1.DAT',12))['text'].splitlines()[1]
file_audit=[{'path':str(p.relative_to(root)),'before_sha256':sha256(before_bytes[p]).hexdigest(),'after_sha256':sha256(p.read_bytes()).hexdigest()}for p in sorted(files)]
assert all(r['before_sha256']!=r['after_sha256']for r in file_audit)
report={'scope':'기존 동일 표현 정합성 수정4곳. 신규 커버리지0. 원본·파이프라인·패치·진행률 파일은 수정하지 않음.','changes':records,'protected_fields_verified':'모든 제안의 일본어·현재·원문hex·MES/ASK참조·제어와 다른 제안은 그대로.4개 제안의 text/reason만 변경.','source_snapshots_all3_verified':source_sha,'GP_full_JP_hex_KO_same_locations':[[80,'GLDST.DAT',40],[81,'COLOIN1.DAT',34],[88,'GHOTIN_1.DAT',15],[91,'BIGWHEEL.DAT',36]],'Yuffie_full_JP_hex_KO_same_locations':[[80,'GLDST.DAT',15],[80,'GAMES.DAT',43],[81,'COLOIN1.DAT',77],[91,'BIGWHEEL.DAT',33]],'Yuffie88_actual_difference':'첫 질문い〜の 대いいのか와한국어〜는보존. 둘째 문장 JP/hex/Korean만 정확히 연결.','same_Yuffie_clause_Japanese':u['japanese'].splitlines()[-1],'same_Yuffie_clause_hex':u['japanese_hex'].rsplit(' E7 ',1)[-1],'modern_reference_scope':'91번 공식 참고 자료의 유피 말투 및 직원 안내 일부를 다시 읽음. 이번 수정은 원작 동일 문구의 연결이며 새로운 공식판 문장 전재나 엄격 일치 판정을 주장하지 않음.','width_check':'새 폭 추정은 실행하지 않음. 기존 경계 확인 사항과 사용자 실제 표시 검수는 유지.','batch80_stats_after':checks['stats'],'progress_audit_not_written':True,'new_field_rows':0,'no_build_or_runtime':True,'changed_files':file_audit}
(w/'gold-repeated-text-retrospective-96.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
md=['# 골드 소서 반복 문구 재검토 · 96','','같은 원문을 다르게 옮긴 네 위치만 수정했다. 신규 번역 ID는0개다. 기존 수동 계획·제안JSON·검토표·출력본을 동기화하고,88·91번의 설명도 실제 같은 절과 다른 첫 질문을 구별하도록 보완했다.','','| 위치 | 이전 제안 | 수정 제안 | 근거 |','|---|---|---|---|']
for r in records:md.append('| '+' | '.join([f"{r['batch']} · {r['field']}/{r['string_id']}",code(r['before']),code(r['after']),r['reason']])+' |')
md+=['','GP 안내의 소지한과 보유는 모두 의미가 맞지만, 같은 잔액창에 이유 없이 두 표현을 섞지 않고88·91번의 현재 보유 GP로 맞췄다. 원래 두 줄 앞 공백1칸·RNUM·GP를 보존했다.','','유피는 캐트시를 쫓기로 한 일을 상기시키며 따진다.80·81번의 쫓아야 하잖아?가 이미 자연스러워91번을 그 표현에 맞췄다.88번 첫 질문은 い〜の라서 원작 장단과 한국어물결표를 유지했다. 하지만 둘째 문장 {CAIT SITH}を追うんじゃないのか?는 실제 글자와 바이트가 같아 같은 한국어로 연결했다. 전체 문자열의 차이를 같은 절을 다르게 쓰는 이유로 삼지 않았다.','','원본 추출9파일의 해당 줄을 세 디스크에서 대조했다. 일본어·hex·참조·현재 한글·제어는 수정 전후 동일하며 다른 제안의 내용도 보호했다. 출력과 검토표의 바이트가 같고,실제 수동 계획도 같은 제안이다.80번 GP는 현행 유지에서 수정으로 바뀌므로 해당 배치의 수정/유지 통계만120/20으로 바로잡았다. 전체 커버리지·진행률·원본·파이프라인·패치는 수정하지 않았다. 새 폭 추정·ROM 빌드·게임 실행은 하지 않았다.','','## 변경 파일의 해시','','| 파일 | 변경 전 SHA-256 | 변경 후 SHA-256 |','|---|---|---|']
for r in file_audit:md.append('| '+' | '.join([r['path'],r['before_sha256'],r['after_sha256']])+' |')
(w/'gold-repeated-text-retrospective-96.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
print('CHANGED_ROWS',len(records),'CHANGED_FILES',len(file_audit),'NEW_COVERAGE',0,'BATCH80_STATS',checks['stats'])
for r in records:print(r['batch'],r['field'],r['string_id'],repr(r['after']))
