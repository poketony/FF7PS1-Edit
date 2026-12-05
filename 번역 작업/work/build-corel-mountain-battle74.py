from pathlib import Path
from collections import defaultdict,Counter
import csv,json,re,sys
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline");sys.path.insert(0,str(p/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene
w=Path("work");data=[json.loads(l)for l in(w/"corel-mountain-battle-74/scene-lines.jsonl").read_text(encoding="utf-8").splitlines()]
groups=defaultdict(list)
for r in data:groups[r["scene"],r["kind"],r["slot"],r["actor"],r["script"]].append(r)
choices=json.loads((w/"corel-mountain-battle-decisions-74.json").read_text(encoding="utf-8"))
assert len(groups)==70 and set(choices)=={r["japanese"]for r in data}
font=read_glyph_source(dialogue_source(p))
with image_path(p.parent/"OriginalROM-JP",1).open("rb")as j,image_path(p.parent/"OriginalROM",1).open("rb")as k:
 codes,_=scene.battle_codes(Disc(k).file("INIT","WINDOW.BIN")[1],Disc(j).file("INIT","WINDOW.BIN")[1],font)
exports=[];counts=Counter();capacity=[];name_groups=defaultdict(list)
for key,rs in groups.items():
 for field in ["japanese","korean","japanese_hex","patched_hex","entity_id","formations","status"]:assert all(r[field]==rs[0][field]for r in rs),(key,field)
 discs=sorted({d for r in rs for d in r["discs"]});assert discs==[1,2,3]
 r=dict(rs[0]);r["discs"]=discs;ko,note=choices[r["japanese"]]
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
 if "error"in capacity[-1]:r["review_status"]="draft_needs_glyph_mapping";r["checks"]=[capacity[-1]["error"],"웰 글리프 코드 확보 뒤 인코딩 길이 재확인. 번역문을 축약하거나 스월로 확정하지 않음."]
 exports.append(r);counts["edit"if ko!=r["korean"]else"keep"]+=1;counts[r["kind"]]+=1
 name_groups[r["kind"],r["entity_id"]].append(r)
for key,rs in name_groups.items():
 assert len({r["japanese_hex"]for r in rs})==1 and len({r["text"]for r in rs})==1,key
selected_refs={"$WORLD_MGV_01_0400_3200_00_msg","$WORLD_CDV_02_0400_2800_00_msg","$en_Bomb_Standard","$bt_Bomb_FireBall","$bt_VagidPolice_Needle","$bt_VagidPolice_Fly_Needle","$bt_SampleH0512OPT_Bodyblow01_Normal","$bt_SampleH0512OPT_Bodyblow01_Mutant","$bt_AirBuster_Machinegun07","$bt_AirBuster_Grenade04","$M_MAG_006_atk001","$en_WholeEater_Subspecies","$menu_EnemyBookText_EN2100_00_Levrikon_Standard","$bt_Bomb_Bomb"}
refs=[]
for ed in ["Remake","Rebirth"]:
 with(p/f"원본자료/리메이크-리버스/{ed}.csv").open(encoding="utf-8-sig",newline="")as f:
  for r in csv.DictReader(f):
   if r["id"]in selected_refs:refs.append({"edition":ed,**r})
(w/"corel-mountain-official-references-74.json").write_text(json.dumps(refs,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
checks={"selected_unique_rows":len(exports),"raw_extracted_variant_rows":len(data),"kinds":{"enemy":counts["enemy"],"ability":counts["ability"],"ai_messages":0},"stats":{"edit":counts["edit"],"keep":counts["keep"]},"all_selected_source_current_bytes_formations_same_all3":True,"english_variables_preserved":True,"same_entity_name_bytes_and_translation_consistent":True,"name_capacity":capacity,"native_glyph_errors":[r for r in capacity if"error"in r],"official_reference_rows":len(refs),"source_scene_ids":sorted({r["scene"]for r in exports}),"formations":list(range(492,516))+[813],"new_field_rows":0,"new_battle_rows":70,"battle_total":553,"field_unique_total":4969,"field_percent":37.88,"build_or_runtime":False}
(w/"corel-mountain-battle-proposals-74.json").write_text(json.dumps(exports,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
(w/"corel-mountain-battle-checks-74.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
code=lambda x:chr(96)+x.replace(chr(10),"↵")+chr(96)
lines=["## 전투 문자열 대조","","| 장면 · 종류 · 슬롯 / 엔티티 | 실제 진형 | 일본어 | 현재 한글 | 제안 | 판단 근거 |","|---|---|---|---|---|---|"]
for r in exports:
 lines.append("| "+" | ".join([f'{r["scene"]} · {r["kind"]} · {r["slot"]} / {r["entity_id"]}',','.join(map(str,r["formations"])),code(r["japanese"]),code(r["korean"]),code(r["text"]),r["reason"]])+" |")
intro=(w/"corel-mountain-battle-intro-74.md").read_text(encoding="utf-8").rstrip()
outro=f"""## 확인 기록과 다음 범위

선택한 적 이름17개·기술명53개를 모두 읽고70개를 작성했다. 수정{counts['edit']}개·유지{counts['keep']}개다. 원본/현재/바이트/소속 진형의 선택 행은 세 디스크가 같고 같은 적·기술ID의 같은 이름은 한국어도 통일했다. AI 대사0개이며 보관 묶음에만 있는 다른 적 문구는 포함하지 않았다. 기본 문자 대응표로68개는 인코딩과 슬롯32바이트 제한을 확인했다. 스웰 플로트2개는 웰(U+C6F0) 코드 미확보로 인코딩·길이 확인을 보류했다. 해당 제안은 글리프 확인 필요 상태이며 미적용이다. 실제 전투창 표시·동작과 내부 기술명의 노출은 사용자 구동 검수 사항이다.

누적 전투 검토는483개에서 **553개**가 됐다. 필드 고유 ID **4,969/13,118개,37.88%**와 튜토리얼360개·획득145개는 변동 없다. 다음은 북코렐 주민·숙소·케이블카와 바레트의 과거 대화를 읽고 작성한다. 이전 미니게임·UI·일반 조우의 잔여도 계속 추적한다. ROM 빌드·게임 실행은 하지 않았다.
"""
(w/"corel-mountain-battle-review-74.md").write_text(intro+chr(10)*2+chr(10).join(lines)+chr(10)*2+outro,encoding="utf-8")
print("ROWS",len(exports),dict(counts),"CAPACITY_ERRORS",checks["native_glyph_errors"],"OFFICIAL_ROWS",len(refs))
