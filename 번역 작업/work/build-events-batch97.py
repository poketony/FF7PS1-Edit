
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
data=json.loads((workspace/"events-extraction-mog-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in {'MOGU_1.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-97.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'MOGU_1.DAT':'모그와 마그의 작은 이야기'}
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
assert set(plans)==expected and len(plans)==24,(len(plans),set(plans)^expected)
lookup={(r['field'],r['string_id']):r for r in exports}
all_discs=[json.loads((workspace/f'events-extraction-mog-disc{d}.json').read_text(encoding='utf-8'))for d in [1,2,3]]
held=[];variants=[]
for n,rs in data.items():
 for a,b,c in zip(*(d[n]for d in all_discs),strict=True):
  for k in ['japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k],(n,a['string_id'],k)
  by_disc={str(i+1):q['korean']for i,q in enumerate([a,b,c])};assert b['korean']==c['korean']
  key=n,a['string_id']
  if len(set(by_disc.values()))>1:variants.append(a['string_id'])
  if key in lookup:
   r=lookup[key];r['current_by_disc']=by_disc;r['current_windows_by_disc']={str(i+1):q['patched_windows']for i,q in enumerate([a,b,c])}
   if len(set(by_disc.values()))>1:r['checks'].append('현재 D1 대 D2·D3 문구 차이. 세 디스크의 각 원문·현재 전문을 확인했으며 JSON current_by_disc에 원형 보존.')
  else:held.append({'field':n,'discs':[1,2,3],'string_id':a['string_id'],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'current':a['korean'],'current_by_disc':by_disc,'text':'','apply':False,'status':'held_no_direct_mes_ask_reference','reason':'0~85는 대공동·최종 결전 등 다른 장면의 저장 문자열,93은 모그의 추가 격려문이다. 원문·현재를 전부 읽었으나 이 맵 직접 MES/ASK 참조가 없어 적용 보류. 현재 추출의 뒤섞인 한글을 활성 화면 문제로 확정하지 않음. 전역 미사용 확정도 아님.'})
assert variants==[0,87,90,99,108]and len(held)==87
assert {r['string_id']for r in held}==set(range(86))|{93}
for r in exports:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text']),(r['field'],r['string_id'])
a,b=(lookup['MOGU_1.DAT',i]for i in [96,97]);assert a['japanese'].split('\n',1)[1]==b['japanese']and a['text'].split('\n',1)[1]==b['text']and bytes.fromhex(a['japanese_hex']).endswith(bytes.fromhex(b['japanese_hex']))
assert lookup['MOGU_1.DAT',95]['text']==rows['MOGU_1.DAT',95]['japanese']and lookup['MOGU_1.DAT',95]['text'].endswith('\n\n')
assert lookup['MOGU_1.DAT',110]['text']=='〜FIN〜'
assert lookup['MOGU_1.DAT',99]['text'].endswith('멋진 꿈을…….')and '꾸렴'not in lookup['MOGU_1.DAT',99]['text']
assert all('쿠뽀 열매'in lookup['MOGU_1.DAT',i]['text']for i in [90,91,102])
assert all('어엿한 수컷'in lookup['MOGU_1.DAT',i]['text']for i in [88,98])
assert all(lookup['MOGU_1.DAT',i]['text'].startswith('날았다!')for i in [98,103])
assert lookup['MOGU_1.DAT',105]['text'].startswith('   ')and'태어나면'in lookup['MOGU_1.DAT',108]['text']
context=json.loads((workspace/'games2-mog-connection-95.json').read_text(encoding='utf-8'));terms=json.loads((workspace/'mog-official-terms-97.json').read_text(encoding='utf-8'))
refs={(q['edition'],q['file'],q['id']):q for q in context+terms['rows']}
for r in exports:
 r['official_reference_rows']=[]
 for q in refs.values():
  if (r['string_id']in[90,91,102]and q['id']=='$MOGLE_QST_01_1200_0300_00_mog')or(r['string_id']in[86,87,88,89,98,107,108]and q['id']in['$MOGLE_QST_01_1100_0200_00_mog','$MOGLE_QST_01_1300_0200_00_mog']):
   r['official_reference_rows'].append({'edition':q['edition'],'file':q['file'],'id':q['id'],'japanese':q['jp_text'],'korean':q['kr_text'],'scope':'모그·마그·모그리·쿠뽀 열매의 이름과 연결되는 이야기. 원작 전체 문장 엄격 일치 주장은 아님.'})
 r['provisional_names']=[q for q in ['クピパポプポ','モーグリ山','モーグリ森']if q in r['japanese']]
flow=json.loads((workspace/'mog-original-flow-97.json').read_text(encoding='utf-8'));assert len({flow[str(d)]['MOGU_1.DAT']['event_sha256']for d in [1,2,3]})==1
assert stats['ask']==0
checks={'count':24,'maps':1,'read_slots':111,'held':87,'held_ids':list(range(86))+[93],'ask_calls':0,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'JP_hex_refs_event_all3_identical':True,'current_D2_D3_identical':True,'current_D1_variant_ids':variants,'current_direct_variant_ids':[87,90,99,108],'current_basis_disc':1,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'all111_source_current_human_read':True,'modern_context68_reused_from95':True,'additional_term_matches_read':6,'same_loneliness_suffix_JP_hex_KO':[96,97],'same_rippana_osu_phrase':[88,98],'same_tonda_cheer':[98,103],'farewell_dream_fragment_not_completed':True,'old_fable_not_universal_Moogle_setting_claim':True,'modern_Mag_encouragement_order_vs_original_two_flights_preserved':True,'modern_shop_and_7children_not_imported':True,'narrator_polite_vs_direct_Mog_wishes_distinguished':True,'original_English_CONTINUE_PUSH_START_FIN_preserved':True,'three_leading_spaces_ID105_restored':True,'proposed_glyph_encoding_checked':False,'new_field_rows':24,'field_total_after_publish':6408,'percent_after_publish':round(6408/13118*100,2),'battle_unchanged':598,'no_build_or_runtime':True}
for name,obj in [('events-batch-97-proposals.json',exports),('events-batch-97-held.json',held),('events-batch-97-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD',len(held),'ACQUISITION',0)
for x in warns:print(x)
