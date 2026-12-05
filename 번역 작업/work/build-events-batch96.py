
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
data=json.loads((workspace/"events-extraction-gold-games-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in {'JET.DAT','JETIN1.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-96.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'JET.DAT':'스피드 스퀘어와 디오','JETIN1.DAT':'슈팅 코스터 승강장과 경품'}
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
    punctuation_exceptions={("JETIN1.DAT",7),("JETIN1.DAT",24)}
    assert (name,sid) in punctuation_exceptions or punctuation(compared_jp)==punctuation(ko),(name,sid,punctuation(compared_jp),punctuation(ko))
    if (name,sid)in punctuation_exceptions:
        assert punctuation(compared_jp).count(',')==punctuation(ko).count(',')+(-1 if sid==7 else 1)
        assert [c for c in punctuation(compared_jp)if c!=',']==[c for c in punctuation(ko)if c!=',']
        checks.append('한국어 감탄 뒤 쉼표1개 추가. 원문 열·바이트·다른 부호와 제어는 보존.' if sid==7 else '앞서 검토한 같은 문구처럼 캐트시 뒤 쉼표1개 생략. 원문 열·바이트·다른 부호와 제어는 보존.')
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
assert set(plans)==expected and len(plans)==59,(len(plans),set(plans)^expected)
lookup={(r['field'],r['string_id']):r for r in exports}
all_discs=[json.loads((workspace/f'events-extraction-gold-games-disc{d}.json').read_text(encoding='utf-8'))for d in [1,2,3]]
held=[];variants=[]
for n,rs in data.items():
 for a,b,c in zip(*(d[n]for d in all_discs),strict=True):
  for k in ['japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k],(n,a['string_id'],k)
  key=n,a['string_id'];by_disc={str(i+1):q['korean']for i,q in enumerate([a,b,c])}
  if len(set(by_disc.values()))>1:variants.append(key)
  assert a['korean']==c['korean'],key
  if key in lookup:
   r=lookup[key];r['current_by_disc']=by_disc;r['current_windows_by_disc']={str(i+1):q['patched_windows']for i,q in enumerate([a,b,c])}
   if len(set(by_disc.values()))>1:r['checks'].append('현행 D1·D3은 같고 D2만 네 번째 페이지 적을 때엔으로 차이. 세 디스크 전문을 읽음.')
  else:held.append({'field':n,'discs':[1,2,3],'string_id':a['string_id'],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'current':a['korean'],'current_by_disc':by_disc,'text':'','apply':False,'status':'held_no_direct_mes_ask_reference','reason':'원문과 현행 공란·공백을 읽었으나 직접 MES/ASK 참조가 없어 적용 보류. 전역 미사용 확정은 아님.'})
assert variants==[('JETIN1.DAT',4),('JETIN1.DAT',7)]
assert {(r['field'],r['string_id'])for r in held}=={('JET.DAT',3),('JET.DAT',4),('JET.DAT',15),('JET.DAT',17),('JETIN1.DAT',4),('JETIN1.DAT',9),('JETIN1.DAT',12)}
for r in exports:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text']),(r['field'],r['string_id'])
old80={(r['field'],r['string_id']):r for r in json.loads((workspace/'events-batch-80-proposals.json').read_text(encoding='utf-8'))}
for here,there in [(24,13),(25,14),(26,15),(27,16)]:
 a=lookup['JETIN1.DAT',here];b=old80['GLDST.DAT',there];assert all(a[k]==b[k]for k in ['japanese','japanese_hex','text'])
old88={(r['field'],r['string_id']):r for r in json.loads((workspace/'events-batch-88-proposals.json').read_text(encoding='utf-8'))}
a=lookup['JETIN1.DAT',11];b=old88['GHOTIN_1.DAT',15];assert all(a[k]==b[k]for k in ['japanese','japanese_hex','text'])
assert lookup['JETIN1.DAT',7]['text'].count('♥')==1 and lookup['JETIN1.DAT',7]['text'].count('{NEW}')==4
assert not lookup['JETIN1.DAT',6]['text'].endswith('」')and not lookup['JETIN1.DAT',15]['text'].endswith('」')
assert '점이었습니다'in lookup['JETIN1.DAT',13]['text']and'점입니다'in lookup['JETIN1.DAT',14]['text']
assert '고장이'in lookup['JETIN1.DAT',8]['text']and'수리'in rows['JETIN1.DAT',8]['korean']
for sid in [5]:assert lookup['JET.DAT',sid]['text'].count('ー')==rows['JET.DAT',sid]['japanese'].count('ー')==2
for sid in [19,20,21,22,23]:assert '손에 넣었다!!'in lookup['JETIN1.DAT',sid]['text']
refs=[]
for fn in ['jet-official-candidates-96.json','jet-official-broader-96.json','jet-dio-first-encounter-reviewed-96.json']:
 raw=json.loads((workspace/fn).read_text(encoding='utf-8'));refs+=raw['read_rows']if isinstance(raw,dict)else raw
unique={(r['edition'],r['file'],r['id']):r for r in refs}
for r in exports:
 r['official_reference_rows']=[]
 for q in unique.values():
  if (r['field']=='JET.DAT'and r['string_id']==22 and q['id']=='$C2610_MAIN_0300_0800_00_dio')or('黒マテリア'in r['japanese']and'黒マテリア'in q['jp_text'])or(r['field']=='JET.DAT'and r['string_id']==37 and 'スピードスクエア'in q['jp_text']):
   r['official_reference_rows'].append({'edition':q['edition'],'file':q['file'],'id':q['id'],'japanese':q['jp_text'],'korean':q['kr_text'],'scope':'공식 고유명사·직함 또는 관련 장면 말투. 원작 문장 전체 엄격 일치 주장이 아님.'})
 r['provisional_names']=[q for q in ['ディオちゃん','シューティングコースター','1/35神羅兵','超合金スイーパー','マサムネブレード','アンブレラ','方天画戟']if q in r['japanese']]
 if r['field']=='JET.DAT'and r['string_id']==22:r['nickname_status']='needs_localization_review; official 본명·직함 verified, ちゃん 별칭 translation provisional'
flow=json.loads((workspace/'games-original-flow-94.json').read_text(encoding='utf-8'))
for n in data:assert len({flow[str(d)][n]['event_sha256']for d in [1,2,3]})==1
acq=sum('手にいれた!'in r['japanese']or'手に入れた!'in r['japanese']for r in exports);assert acq==5
checks={'count':59,'maps':2,'read_slots':66,'held':7,'held_ids':[[r['field'],r['string_id']]for r in held],'ask_calls':stats['ask'],'acquisition':acq,'stats':dict(stats),'width_warnings':warns,'JP_hex_refs_event_all3_identical':True,'current_D1_D3_identical':True,'current_D2_variant_ids':[['JETIN1.DAT',4],['JETIN1.DAT',7]],'current_basis_disc':1,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'official_raw_rows_consulted_deduplicated':len(unique),'Dio_candidate_rows':142,'Dio_raw_rows_read_this_batch':20,'Dio_other122_not_claimed_read':True,'same_JP_hex_KO_with80_chase':[[24,13],[25,14],[26,15],[27,16]],'same_GP_JP_hex_KO_with88':True,'punctuation_exceptions':[['JETIN1.DAT',7,'감탄 앗 뒤 쉼표1개 추가'],['JETIN1.DAT',24,'앞선 같은 대사처럼 캐트시 뒤 쉼표1개 생략']],'original_Male_label_before_Dio_intro_preserved':True,'Dio_nickname_pending_review':True,'records_are_personal_top3':True,'reward_verb_moratta_distinguished':True,'proposed_glyph_encoding_checked':False,'new_field_rows':59,'field_total_after_publish':6384,'percent_after_publish':round(6384/13118*100,2),'battle_unchanged':598,'no_build_or_runtime':True}
for name,obj in [('events-batch-96-proposals.json',exports),('events-batch-96-held.json',held),('events-batch-96-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD',len(held),'ACQUISITION',acq,'OFFICIAL_READ',len(unique))
for x in warns:print(x)
