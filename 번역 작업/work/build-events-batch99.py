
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
data={}
for kind in ['gongaga','gongaga-house','gongaga-extra']:
    data.update(json.loads((workspace/f'events-extraction-{kind}-disc1.json').read_text(encoding='utf-8')))
data={n:rs for n,rs in data.items()if n in {'GON_I.DAT','GON_WA1.DAT','GON_WA2.DAT','GNINN.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-99.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'GON_I.DAT':'아이템점','GON_WA1.DAT':'무기점1층','GON_WA2.DAT':'무기점2층','GNINN.DAT':'여관과 신전 사건 뒤 귀환'}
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
assert set(plans)==expected and len(plans)==55,(len(plans),set(plans)^expected)
lookup={(r['field'],r['string_id']):r for r in exports}
all_discs=[]
for d in [1,2,3]:
 all_data={}
 for kind in ['gongaga','gongaga-house','gongaga-extra']:all_data.update(json.loads((workspace/f'events-extraction-{kind}-disc{d}.json').read_text('utf-8')))
 all_discs.append(all_data)
evidence=json.loads((workspace/'gongaga-reading-evidence-99.json').read_text('utf-8'))
refs=json.loads((workspace/'gongaga-modern-voice-terms-99.json').read_text('utf-8'))
flow=json.loads((workspace/'gongaga-original-flow-98.json').read_text('utf-8'))
held=[];variants={}
for n,rs in data.items():
 assert evidence['current_maps'][n]['complete_current_human_read']
 assert len(evidence['current_maps'][n]['slot_reading_proof'])==199
 assert len({flow[str(d)][n]['event_sha256']for d in [1,2,3]})==1
 variants[n]=[]
 for a,b,c in zip(*(d[n]for d in all_discs),strict=True):
  for k in ['japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']
  key=n,a['string_id'];by_disc={str(i+1):q['korean']for i,q in enumerate([a,b,c])}
  if a['korean']!=b['korean']:variants[n].append(a['string_id'])
  if key in lookup:
   assert a['korean']==b['korean']==c['korean'],key
   r=lookup[key];r['current_by_disc']=by_disc;r['current_windows_by_disc']={str(i+1):q['patched_windows']for i,q in enumerate([a,b,c])};r['reading_evidence']='work/gongaga-reading-evidence-99.json'
  else:
   held.append({'field':n,'discs':[1,2,3],'string_id':a['string_id'],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'current':a['korean'],'current_by_disc':by_disc,'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','referenced_in_region_maps':[other for other,rr in all_discs[0].items()if rr[a['string_id']]['original_references']],'reason':'이 맵의 직접 참조가 없는 공통 저장 슬롯. 같은 지역 다른 맵의 실제 호출과 구별하며 새로 활성화하지 않음. 현재의 깨진 추출을 활성 화면의 문제로 확정하지 않음.'})
assert len(held)==741
for r in exports:
 assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text']),(r['field'],r['string_id'])
 r['official_reference_rows']=[]
 if r['field']=='GNINN.DAT'and r['string_id']==176:
  q=next(q for q in refs if q['id']=='$C3010_MAIN_2600_0900_00_ntk')
  r['official_reference_rows'].append({'edition':q['edition'],'file':q['file'],'id':q['id'],'japanese':q['jp_text'],'korean':q['kr_text'],'scope':'흑 마테리아 이름의 공식 근거. 같은 대화 장면으로 취급하지 않음.'})
 if r['field']=='GNINN.DAT'and r['string_id']>=159:r['scene_phase']='고대종의 신전 사건 뒤 곤가가 여관. 앞선 잭스 부모의 집 첫 방문과 구별.'
 if r['field']=='GNINN.DAT'and r['string_id']in [173,183]:r['checks'].append('같은 いやだ를 싫어로 연결.183의 말줄임은 별도 보존.')
 if r['field']=='GNINN.DAT'and r['string_id']in [183,197]:r['checks'].append('怖い의 무서워/무서운 핵심어를 연결. 같은 장면의 의도적 반복은 남김.')
for i in [67,68,69]:
 rr=[lookup[n,i]for n in ['GON_I.DAT','GON_WA2.DAT','GNINN.DAT']]
 assert len({r['japanese_hex']for r in rr})==1 and len({r['japanese']for r in rr})==1 and len({r['text']for r in rr})==1
for i,n in [(63,'GON_I.DAT'),(60,'GON_WA2.DAT'),(61,'GON_WA1.DAT'),(62,'GNINN.DAT')]:
 assert lookup[n,i]['text'].split('\n')[-2:]==['    이야기를 듣고 싶다','    별다른 볼일은 없다']
a=lookup['GNINN.DAT',74];b=lookup['GNINN.DAT',84]
assert a['text'].replace('80','300')==b['text']
assert '세피로스가 가까이 오면'in lookup['GNINN.DAT',175]['text']
assert '믿고 있는 거잖아'in lookup['GNINN.DAT',187]['text']and'믿자고'not in lookup['GNINN.DAT',187]['text']
assert lookup['GNINN.DAT',183]['text'].count('무서워')==2 and'무서운'in lookup['GNINN.DAT',197]['text']
assert lookup['GNINN.DAT',184]['text'].count('돌아가?')==2
assert lookup['GNINN.DAT',181]['text'].count('〜')==2
assert '손에 넣었다!'in lookup['GNINN.DAT',12]['text']
assert stats['ask']==7
checks={'count':55,'maps':4,'read_slots':796,'shared_JP_unique_rows_read_previously':199,'current_read_method':'기독해현재와슬롯별글자단위동일대조+새현재70개/변형1개출력독해. 독해근거JSON에모든796슬롯저장.','held':741,'ask_calls':7,'acquisition':1,'stats':dict(stats),'width_warnings':warns,'JP_hex_refs_event_all3_same_for4maps':True,'current_direct_all3_same':True,'current_D2_D3_same':True,'current_D1_vs_D2_D3_variant_ids':variants,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'official_selected_raw_rows_human_read':10,'unusable_truncated_modern_output_not_counted':True,'story67_68_69_same_JP_hex_KO_all3maps':True,'common_menu_tail_same_JP_and_KO':True,'same_sleep_price_text_except_actual_80_300':True,'original_fear_and_refusal_recurrences_preserved':True,'Sephiroth_approach_subject_corrected_175':True,'Barret_replies_to_Tifa_trust_187':True,'punctuation_exceptions':[],'all_punctuation_controls_latin_numbers_indent_checked':True,'proposed_glyph_encoding_checked':False,'new_field_rows':55,'field_total_after_publish':6534,'percent_after_publish':round(6534/13118*100,2),'battle_unchanged':598,'acquisition_total_after_publish':231,'no_build_or_runtime':True}
for name,obj in [('events-batch-99-proposals.json',exports),('events-batch-99-held.json',held),('events-batch-99-checks.json',checks)]: (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD',len(held),'READCURRENT',796)
for r in warns:print(r)
