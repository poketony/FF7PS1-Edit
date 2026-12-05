from pathlib import Path
from collections import defaultdict,Counter
import csv,json,re,sys
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline");sys.path.insert(0,str(p/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene
w=Path("work");data=[json.loads(l)for l in(w/"corel-train-battle-79/scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
groups=defaultdict(list)
for r in data:groups[r["scene"],r["kind"],r["slot"],r["actor"],r["script"]].append(r)
choices=json.loads((w/"corel-train-battle-decisions-79.json").read_text(encoding="utf-8"))
assert len(groups)==16 and set(choices)=={r["japanese"]for r in data}
font=read_glyph_source(dialogue_source(p))
with image_path(p.parent/"OriginalROM-JP",2).open("rb")as j,image_path(p.parent/"OriginalROM",2).open("rb")as k:
 codes,_=scene.battle_codes(Disc(k).file("INIT","WINDOW.BIN")[1],Disc(j).file("INIT","WINDOW.BIN")[1],font)
exports=[];counts=Counter();capacity=[];name_groups=defaultdict(list)
for key,rs in groups.items():
 for field in ["japanese","korean","japanese_hex","patched_hex","entity_id","formations","status"]:assert all(r[field]==rs[0][field]for r in rs),(key,field)
 discs=sorted({d for r in rs for d in r["discs"]});assert discs==[1,2,3]
 r=dict(next(q for q in rs if 2 in q["discs"]));r["discs"]=discs;ko,note=choices[r["japanese"]]
 assert r["status"]=="editable"
 assert re.findall(r"[A-Za-z]+",r["japanese"])==re.findall(r"[A-Za-z]+",ko)
 assert re.findall(r"\{[^}]+\}",r["japanese"])==re.findall(r"\{[^}]+\}",ko)
 try:
  encoded=scene.encode(ko,bytes.fromhex(r["japanese_hex"]),codes,str(key));n=len(encoded)
  assert n<32,(key,n)
  capacity.append({"scene":r["scene"],"kind":r["kind"],"slot":r["slot"],"encoded_bytes":n,"limit_with_terminator":32})
 except ValueError as error:
  capacity.append({"scene":r["scene"],"kind":r["kind"],"slot":r["slot"],"error":str(error)})
 r.update(text=ko,reason=note,apply=False,review_status="draft",same_selected_source_current_all3=True)
 if "error"in capacity[-1]:r["review_status"]="draft_needs_glyph_mapping";r["checks"]=[capacity[-1]["error"],"필요한 글리프 코드 확보 뒤 인코딩 길이 재확인. 번역문을 임의로 축약해 확정하지 않음."]
 exports.append(r);counts["edit"if ko!=r["korean"]else"keep"]+=1;counts[r["kind"]]+=1
 name_groups[r["kind"],r["entity_id"]].append(r)
for key,rs in name_groups.items():
 assert len({r["japanese_hex"]for r in rs})==1 and len({r["text"]for r in rs})==1,key

old=json.loads((w/'corel-mountain-battle-proposals-74.json').read_text(encoding='utf-8'))
key=lambda r:tuple(r.get(k)for k in ['scene','kind','slot','actor','script'])
old={key(r):r for r in old}
shared=[]
for r in exports:
 if key(r)in old:
  q=old[key(r)]
  for k in ['japanese','japanese_hex','entity_id','text']:assert r[k]==q[k]
  r['prior_output']='74-코렐산의-조우와-둥지-전투.md';r['new_coverage']=False;shared.append(key(r))
 else:r['new_coverage']=True
assert len(shared)==4 and sum(r['new_coverage']for r in exports)==12
assert all(r['formations']==[812]for r in exports if r['scene']==203)
selected_refs={'$bt_AirBuster_Machinegun07','$bt_AirBuster_Grenade04'}
refs=[];lookup_terms={r['japanese']for r in exports};raw_exact_counts={}
for ed in ['Remake','Rebirth']:
 hits=[]
 with(p/f'원본자료/리메이크-리버스/{ed}.csv').open(encoding='utf-8-sig',newline='')as f:
  for r in csv.DictReader(f):
   if r['jp_text']in lookup_terms:hits.append(r['id'])
   if r['id']in selected_refs:refs.append({'edition':ed,**r})
 raw_exact_counts[ed]=hits
assert len(refs)==2
(w/'corel-train-official-references-79.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2)+chr(10),encoding='utf-8')
checks={'selected_locations':16,'new_locations':12,'prior_same_locations':4,'raw_variant_rows':32,'kinds':{'enemy':counts['enemy'],'ability':counts['ability'],'ai':0},'stats':{'edit':counts['edit'],'keep':counts['keep']},'basis_disc':2,'selected_source_current_bytes_formations_equal_all3':True,'same_entity_name_consistent':True,'english_and_variables_preserved':True,'name_capacity':capacity,'native_glyph_errors':[r for r in capacity if'error'in r],'official_source_rows':2,'raw_exact_term_hits':raw_exact_counts,'formations':list(range(808,813)),'scenes':[202,203],'new_battle_reviewed_rows':12,'battle_total_after_publish':565,'new_field_rows':0,'field_unique_total':5220,'field_percent':39.79,'build_or_runtime':False}
(w/'corel-train-battle-proposals-79.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+chr(10),encoding='utf-8')
(w/'corel-train-battle-checks-79.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+chr(10),encoding='utf-8')
code=lambda x:chr(96)+x.replace(chr(10),'↵')+chr(96)
lines=['## 전투 문자열 대조','','| 장면 · 종류 · 슬롯 / 엔티티 | 실제 진형 | 일본어 | 현재 한글 | 제안 | 판단 근거 | 신규 |','|---|---|---|---|---|---|---|']
for r in exports:
 lines.append('| '+' | '.join([f'{r["scene"]} · {r["kind"]} · {r["slot"]} / {r["entity_id"]}',','.join(map(str,r['formations'])),code(r['japanese']),code(r['korean']),code(r['text']),r['reason'],'새 검토'if r['new_coverage']else'74번 재수록'])+' |')
intro=(w/'corel-train-battle-intro-79.md').read_text(encoding='utf-8').rstrip()
errors=checks['native_glyph_errors']
checktext='16개 모두 기본 문자 대응표 인코딩과 이름 슬롯32바이트 제한을 확인했다.'if not errors else f'{16-len(errors)}개는 인코딩과 슬롯32바이트 제한을 확인했고 {len(errors)}개는 글리프 확인 보류다. 개별 제안 JSON의 오류를 확인한다.'
outro=f"""## 확인 기록과 다음 범위

원문·현재16개 위치를 읽고 작성했다. 수정{counts['edit']}개·유지{counts['keep']}개이며 이 중4개는74번과 같은 위치의 재수록이다. 새 검토는12개다. {checktext} 실제 화면 노출·동작·AI 사용은 사용자 구동 검수와 별도 확인 사항이다.

전투 누적 검토는553개에서565개로 늘었다. 필드 고유ID5,220/13,118개,39.79%와 튜토리얼360개·획득151개는 변동 없다. 다음은 골드 소서 첫 방문·캐트시와의 만남·동료별 선택 및 사건의 원문·현재 대조다. 이전 미니게임·일반 조우의 잔여도 전체 과제로 계속 추적한다. ROM 빌드·게임 실행은 하지 않았다.
"""
(w/'corel-train-battle-review-79.md').write_text(intro+chr(10)*2+chr(10).join(lines)+chr(10)*2+outro,encoding='utf-8')
print('LOCATIONS16 NEW12 REPRINT4',dict(counts),'GLYPH_ERRORS',errors)
for r in exports:print(r['scene'],r['kind'],r['slot'],r['japanese'],'=>',r['text'])
