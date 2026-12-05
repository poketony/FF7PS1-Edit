
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text


workspace=Path("work")
data=json.loads((workspace/"events-extraction-gongaga-disc1.json").read_text(encoding="utf-8"))

data.update(json.loads((workspace/"events-extraction-gongaga-house-disc1.json").read_text(encoding="utf-8")))
data={n:rs for n,rs in data.items()if n in {'GONGAGA.DAT','GOMIN.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-98.txt").read_text(encoding="utf-8-sig").splitlines():
    if line.startswith("["):
        section=line[1:-1]+".DAT"
    elif line.strip():
        sid,*columns=line.split("|")
        key=(section,int(sid))
        assert key not in plans, key
        plans[key]=columns
font=read_glyph_source(dialogue_source(pipeline))
with image_path(pipeline.parent/"OriginalROM-JP",1).open("rb") as j, image_path(pipeline.parent/"OriginalROM",1).open("rb") as k:
    jwin=Disc(j).file("INIT","WINDOW.BIN")[1]
    kwin=Disc(k).file("INIT","WINDOW.BIN")[1]
    metrics=native_fonts(kwin)[0]
    native=field_edits.native_codes(kwin,jwin,font)[0]
for rune in "『』「」!?、, .:〜…":
    try:
        native.setdefault(rune,ff7text.encode(rune,True,True)[:-1])
    except ValueError:
        pass
offsets={}
base=0
for label,*_,size in NATIVE_BANKS:
    offsets[b"" if label=="base" else bytes.fromhex(label)]=base
    base+=size
widths=dict(zip(font[0],font[2],strict=True))
for c,raw in native.items():
    if raw[:-1] in offsets:
        widths[c]=ff7text.charWidth(offsets[raw[:-1]]+raw[-1],False,metrics)
def width(text):
    text=text.replace("{CLOUD}","클라우드").replace("{BARRET}","바레트").replace("{TIFA}","티파").replace("{AERITH}","에어리스").replace("{RED XIII}","레드 XIII").replace("{CID}","시드").replace("{YUFFIE}","유피").replace("{VINCENT}","빈센트").replace("{CAIT SITH}","캐트시")
    lines=re.sub(r"\{[^{}]*\}","",text).split("\n")
    return max(sum(widths.get(c,12) for c in line) for line in lines)
def tokens(t):
    return re.findall(r"\{[^{}]*\}|\n|[〇△☐✕♥]",t.replace("{NEW}\n","{NEW}"))
def code(text):
    text=re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),text)
    return chr(96)+text.replace("\n","↵")+chr(96)






titles={'GONGAGA.DAT':'곤가가 마을의 반응과 재방문','GOMIN.DAT':'잭스 부모의 집'}
stats=Counter()
warns=[]
out=[]
exports=[]
inline=lambda t:re.sub(r"(?m)^ +",lambda m:"␠"*len(m.group()),t).replace("\n","↵")
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r"\{[^{}]*\}","",t))
for (name,sid), (proposal,note,*checks) in plans.items():
    r=rows[name,sid]
    jp=r["japanese"]
    prev=r["korean"]
    ko=prev if proposal=="@" else proposal.replace("↵","\n")
    if "手にいれた!" in jp or "手に入れた!" in jp:
        assert "손에 넣었다!" in ko,(name,sid,ko)
    assert tokens(jp)==tokens(ko),(name,sid,tokens(jp),tokens(ko))
    punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·]',re.sub(r"\{[^{}]*\}","",t).replace("、",",").replace("。",".").replace("・","·"))
    compared_jp=jp
    if (name,sid)==('GONGAGA.DAT',92):
        assert punctuation(compared_jp).count(',')==punctuation(ko).count(',')+1
        assert [c for c in punctuation(compared_jp)if c!=',']==[c for c in punctuation(ko)if c!=',']
        checks.append('친구와 붙여 쓰는 한국어 서술격 어미 사이의 쉼표1개 생략. 원문·다른 부호와 제어는 보존.')
    else:
        assert punctuation(compared_jp)==punctuation(ko),(name,sid,punctuation(compared_jp),punctuation(ko))
    assert jp.count("〜")==ko.count("〜"),(name,sid,"wave")
    assert [len(s)-len(s.lstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.lstrip(" ")) for s in ko.split("\n")],(name,sid,"indent")
    assert [len(s)-len(s.rstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.rstrip(" ")) for s in ko.split("\n")],(name,sid,"trailing spaces")

    literal_jp=jp
    assert literal(literal_jp)==literal(ko),(name,sid,literal(literal_jp),literal(ko))
    for ask in r["ask"]:
        raw=bytes.fromhex(ask["bytes"])
        assert raw[0]==0x48 and raw[3]==sid, (name,sid,raw)
        original,translated=(text.rsplit("{NEW}",1)[-1].removeprefix("\n").split("\n") for text in (jp,ko))
        start,end=raw[4:6]
        lines=end-start+1
        original_indent=[len(s)-len(s.lstrip(" ")) for s in original[-lines:]]
        translated_indent=[len(s)-len(s.lstrip(" ")) for s in translated[-lines:]]
        assert original_indent==translated_indent,(name,sid,original_indent,translated_indent)
        assert all(n>=3 for n in original_indent) or "{FIXED}" in jp,(name,sid,original_indent)
        if len(original)-lines!=start:
            checks.append("원본 ASK 행 번호와 문자열에서 센 표시 줄은 차이가 있다. 원본 바이트와 들여쓰기를 모두 유지하고 커서 위치를 확인.")
        checks.append(f'ASK {ask["bytes"]}.')
        stats["ask"]+=1
    if jp.count("♥"):
        checks.append(f"원본 하트 D9 {jp.count('♥')}개 보존.")
    if r["unmapped_korean_glyphs"]:
        checks.append("현행 추출에서 미해석 글리프 있음.")
    if proposal!="@":
        widths_found=[w["width"] for w in r["patched_windows"]] or [win[1][2] for win in r["reference_windows"] if win]
        display=min(widths_found,default=320)
        proposed,current=width(ko),width(prev)
        if proposed>display-16 and proposed>current:
            warns.append((name,sid,proposed,display,current))
            checks.append(f"기본 이름 기준 글꼴 추정 {proposed}px / 현행 창 {display}px. 창 경계 확인.")
    if (not out or out[-1][0]!=name):
        out.append((name,[f"## {titles[name]} · {name}","",
            "| ID · 원본 주소 | 일본어 | 현재 한글 | 번역안 | 판단 근거 | 제어 및 확인 |",
            "|---|---|---|---|---|---|"]))
    location=" · ".join(q["opcode"]+" "+q["script_offset"] for q in r["original_references"])
    control=code(" ".join(r["control_bytes"])) if r["control_bytes"] else "—"
    if checks:
        control+=" · "+" ".join(checks)
    assert ko != ""
    format_cell=lambda t:code(t) if t else "—"
    out[-1][1].append("| "+" | ".join([f"**{sid}** · {location}",format_cell(jp),format_cell(prev),format_cell(ko),note,control])+" |")
    stats["keep" if ko==prev else "edit"]+=1
    exports.append({'field':name,'discs':[1,2,3],'string_id':sid,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'status':'draft','apply':False})























expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==71,(len(plans),set(plans)^expected)
lookup={(r['field'],r['string_id']):r for r in exports}
all_discs=[]
for d in [1,2,3]:
 all_data={}
 for kind in ['gongaga','gongaga-house','gongaga-extra']:all_data.update(json.loads((workspace/f'events-extraction-{kind}-disc{d}.json').read_text(encoding='utf-8')))
 all_discs.append(all_data)
held=[]
for n,rs in data.items():
 for a,b,c in zip(*(d[n]for d in all_discs),strict=True):
  for k in ['japanese','japanese_hex','original_references','korean']:assert a[k]==b[k]==c[k],(n,a['string_id'],k)
  key=n,a['string_id'];by_disc={str(i+1):q['korean']for i,q in enumerate([a,b,c])}
  if key in lookup:
   r=lookup[key];r['current_by_disc']=by_disc;r['current_windows_by_disc']={str(i+1):q['patched_windows']for i,q in enumerate([a,b,c])}
  else:
   held.append({'field':n,'discs':[1,2,3],'string_id':a['string_id'],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'current':a['korean'],'current_by_disc':by_disc,'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','referenced_in_region_maps':[other for other,rr in all_discs[0].items()if rr[a['string_id']]['original_references']],'reason':'이 맵에서는 직접 MES/ASK가 없는 공통 저장 문자열. 원문·현재를 모두 읽었으나 새로 활성화하지 않음. 다른 지도에서의 실제 호출·이미 번역 여부와 구별. 현재 추출의 뒤섞인 한글을 활성 화면 문제로 확정하지 않음.'})
assert len(held)==327
for r in exports:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text']),(r['field'],r['string_id'])
a=lookup['GONGAGA.DAT',42];b=lookup['GOMIN.DAT',77];assert all(a[k]==b[k]for k in ['japanese','japanese_hex','text'])
for n,i in [('GONGAGA.DAT',31),('GONGAGA.DAT',32)]:assert '1ST'in lookup[n,i]['text']and'퍼스트'not in lookup[n,i]['text']
assert all('솔저 잭스'in lookup['GOMIN.DAT',i]['text']for i in [19,21,80])
assert '질투……시샘……'in lookup['GONGAGA.DAT',37]['text']and'장하다 장해'in lookup['GONGAGA.DAT',53]['text']
assert '뿐이야'in lookup['GONGAGA.DAT',53]['text']and'말이야'in lookup['GOMIN.DAT',17]['text']
assert '10년 가까이'in lookup['GOMIN.DAT',18]['text']and'10년이나'in lookup['GOMIN.DAT',83]['text']and'6,7년'in lookup['GOMIN.DAT',23]['text']
assert lookup['GONGAGA.DAT',58]['text'].endswith('제 남편은……」')
assert '손주'in lookup['GONGAGA.DAT',72]['text']and'손자'not in lookup['GONGAGA.DAT',72]['text']
assert '모든 게'in lookup['GONGAGA.DAT',91]['text']and'가장 소중한 친구'in lookup['GONGAGA.DAT',92]['text']
assert lookup['GONGAGA.DAT',93]['text'].count('{CYAN}')==3 and lookup['GONGAGA.DAT',93]['text'].count('{WHITE}')==2
assert '여기 있어 봤자'in lookup['GONGAGA.DAT',191]['text']and'고민만 할 뿐'in lookup['GONGAGA.DAT',191]['text']and'그때 가서 생각하자고'in lookup['GONGAGA.DAT',191]['text']
assert lookup['GONGAGA.DAT',191]['text'].count('{NEW}')==4 and '쥐어패서'in lookup['GONGAGA.DAT',191]['text']
assert lookup['GONGAGA.DAT',196]['text'].endswith('찾으러 가볼까?」')
retro=json.loads((workspace/'aerith-first-love-retrospective-98.json').read_text(encoding='utf-8'))
old18=next(r for r in retro['changes']if r['string_id']==18)
assert '初めて好きになった人'in lookup['GONGAGA.DAT',29]['japanese']
assert bytes.fromhex(lookup['GONGAGA.DAT',29]['japanese_hex']).endswith(bytes.fromhex(old18['japanese_hex'])[3:])
assert '처음으로 좋아하게 된 사람'in lookup['GONGAGA.DAT',29]['text']and'처음으로 좋아하게 된 사람'in old18['after_proposal']
refs=[]
for fn in ['gongaga-modern-parents-scene-98.json','gongaga-first-love-honorifics-98.json','aerith-first-love-official-scene-98.json','gongaga-village-terms-98.json','gongaga-Cosmo-place-references-98.json','gongaga-official-first-lookup-98.json']:
 vals=json.loads((workspace/fn).read_text(encoding='utf-8'))
 for q in vals:refs.append(dict(edition=q.get('edition','Remake'),**{k:v for k,v in q.items()if k!='edition'}))
unique={(q['edition'],q['file'],q['id']):q for q in refs}
unusable=[{'edition':q['edition'],'file':q['file'],'id':q['id'],'japanese':q['jp_text'],'korean':q['kr_text']}for q in unique.values()if not q['kr_text']or q['kr_text']==q['id']]
assert any(q['id']=='$C2710_MAIN_3900_0100_00_tif'for q in unusable)
for r in exports:
 r['official_reference_rows']=[]
 for q in unique.values():
  if not q['kr_text']or q['kr_text']==q['id']:continue
  valid=(r['field']=='GONGAGA.DAT'and r['string_id']==29 and q['id']=='$ev_slu5b_2520_0150_art_0')or(r['field']=='GONGAGA.DAT'and r['string_id']==39 and q['id']in ['$C3410_MAIN_0800_1200_00_art','$C3410_MAIN_0800_1300_00_art'])or('ソルジャー'in r['japanese']and q['id']=='$C2710_MAIN_3400_0310_00_zaf')or('ザックス'in r['japanese']and q['id']=='$C2710_MAIN_3400_0800_00_zam')or(r['field']=='GONGAGA.DAT'and r['string_id']==89 and q['id']in ['$ev_mako5_8010_0140_blt_0','$C2910_MAIN_1700_0300_00_bgh','$C2910_MAIN_1700_0400_00_bgh'])or(r['field']=='GONGAGA.DAT'and r['string_id']==93 and q.get('query')in ['コンドルフォート','コレル','ジュノン'])
  if valid:r['official_reference_rows'].append({'edition':q['edition'],'file':q['file'],'id':q['id'],'japanese':q['jp_text'],'korean':q['kr_text'],'scope':'같은 인물·소재의 공식 이름/어휘 또는 실제 공원 첫사랑 구절. 전체 일본어 문장 codepoint 일치 주장 아님.'})
flow=json.loads((workspace/'gongaga-original-flow-98.json').read_text(encoding='utf-8'))
for n in data:assert len({flow[str(d)][n]['event_sha256']for d in [1,2,3]})==1
assert stats['ask']==2
checks={'count':71,'maps':2,'read_slots':398,'shared_JP_unique_rows_read':199,'held':327,'ask_calls':2,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'JP_hex_refs_current_event_all3_identical_for2maps':True,'current_basis_disc':1,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'modern_raw_rows_consulted_deduplicated':len(unique),'unusable_official_KR_rows_excluded':unusable,'first_love_exact_JP_hex_phrase_with11_not_whole_string':True,'first_love_same_official_KR_with11':True,'Cloud_Aerith_namecall_JP_hex_KO_same_pair':[['GONGAGA.DAT',42],['GOMIN.DAT',77]],'same_SOLDIER_Zack_term':[19,21,80],'original_1ST_English_preserved':[31,32],'original_93_three_CYAN_two_WHITE_preserved':True,'narrative_visit_phases_separated':True,'parent_question_and_party_routes_need_human_reading_evidence':False,'human_reading_evidence':'work/gongaga-reading-evidence-98.json','punctuation_exception':['GONGAGA.DAT',92,'友/copula 사이 쉼표1개 생략'],'all_other_punctuation_and_controls_checked':True,'proposed_glyph_encoding_checked':False,'new_field_rows':71,'field_total_after_publish':6479,'percent_after_publish':round(6479/13118*100,2),'battle_unchanged':598,'no_build_or_runtime':True}
evidence=json.loads((workspace/'gongaga-reading-evidence-98.json').read_text(encoding='utf-8'))
assert evidence['house_parent_shared_question_ids']==[22,23]
route_notes={
 ('GOMIN.DAT',23):'부모의 질문22·23은 두 경로가 공유. 에어리스는25→22→23→81, 티파 단독 경로는21→22→23→24. 에어리스 경로에 동행한 티파는 이후21을 말하지만24를 덧붙이지 않음.',
 ('GOMIN.DAT',24):'이 부정은 여자 친구냐는 부모 질문에 대한 답. 바깥46·48의 잭스를 모른다는 부정과 구별.',
 ('GONGAGA.DAT',37):'첫 선택 뒤38, 둘째 뒤39와40.41은 진행값 비교를 거치는 추가 반응이며 항상 붙지 않음.',
 ('GONGAGA.DAT',41):'0x0781의 값0x78 비교를 거친 추가 반응. 수치의 의미를 확인하지 않은 호감도 문턱으로 단정하지 않음.',
 ('GONGAGA.DAT',53):'첫 선택54/둘째55.56·57은0x0bd2 비교를 거쳐 나오는 추가 대사로 항상 붙는다고 단정하지 않음.',
 ('GONGAGA.DAT',56):'0x0bd2 비교 뒤의 추가 반응.53의 모든 선택에서 무조건 말한다고 하지 않음.',
 ('GONGAGA.DAT',57):'56과 같은 조건의 후속 대사.',
}
for r in exports:
 key=r['field'],r['string_id']
 if key in route_notes:r['checks'].append(route_notes[key])
 if r['field']=='GONGAGA.DAT'and 189<=r['string_id']<=196:
  r['scene_phase']='고대종의 신전 사건 뒤 곤가가 재방문. 첫 잭스 부모 방문과 구별.'
  r['checks'].append(r['scene_phase'])
 elif r['field']=='GONGAGA.DAT'and 89<=r['string_id']<=94:
  r['scene_phase']='마을 주민의 후기 반응·진행값별 대사. 같은 시점에 전부 이어지는 장면으로 보지 않음.'
 r['reading_evidence']='work/gongaga-reading-evidence-98.json'
checks['route_condition_notes_recorded']=True
checks['water_tower_callback_51_not_same_JP']=True
for name,obj in [('events-batch-98-proposals.json',exports),('events-batch-98-held.json',held),('events-batch-98-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD',len(held),'OFFICIAL_READ',len(unique),'UNUSABLE_KR',len(unusable))
for x in warns:print(x)
