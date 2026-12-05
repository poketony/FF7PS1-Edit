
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
data=json.loads((workspace/"events-extraction-gold-night-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in {'GLDELEV.DAT','GHOTEL.DAT','GHOTIN_1.DAT','GHOTIN_3.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-88.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'GLDELEV.DAT':'에스트의 승강기 설명','GHOTEL.DAT':'고스트 호텔 입구','GHOTIN_1.DAT':'호텔 접수와 광고','GHOTIN_3.DAT':'호텔 상점'}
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
    punctuation_exceptions={('GLDELEV.DAT',2),('GHOTIN_1.DAT',10)}
    assert (name,sid) in punctuation_exceptions or punctuation(compared_jp)==punctuation(ko),(name,sid,punctuation(compared_jp),punctuation(ko))
    if (name,sid)in punctuation_exceptions:
        assert punctuation(compared_jp).count(',')==punctuation(ko).count(',')+1
        assert [c for c in punctuation(compared_jp)if c!=',']==[c for c in punctuation(ko)if c!=',']
        checks.append('한국어 문장의 자연스러운 호흡을 위해 원작 쉼표1개를 생략. 원문 열과 바이트는 그대로 보존하고 다른 부호·제어는 모두 대조.')
    assert jp.count("〜")==ko.count("〜"),(name,sid,"wave")
    assert [len(s)-len(s.lstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.lstrip(" ")) for s in ko.split("\n")],(name,sid,"indent")
    assert [len(s)-len(s.rstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.rstrip(" ")) for s in ko.split("\n")],(name,sid,"trailing spaces")

    assert literal(jp)==literal(ko),(name,sid,literal(jp),literal(ko))
    for ask in r["ask"]:
        raw=bytes.fromhex(ask["bytes"])
        assert raw[0]==0x48 and raw[3]==sid, (name,sid,raw)
        original,translated=(text.rsplit("{NEW}",1)[-1].removeprefix("\n").split("\n") for text in (jp,ko))
        start,end=raw[4:6]
        lines=end-start+1
        original_indent=[len(s)-len(s.lstrip(" ")) for s in original[-lines:]]
        translated_indent=[len(s)-len(s.lstrip(" ")) for s in translated[-lines:]]
        assert original_indent==translated_indent,(name,sid,original_indent,translated_indent)
        assert all(n>=3 for n in original_indent),(name,sid,original_indent)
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
assert set(plans)==expected and len(plans)==24 and stats['ask']==2,(len(plans),dict(stats),set(plans)^expected)
assert all((r['field'],r['string_id'])==('GHOTIN_1.DAT',7)or re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={(r['field'],r['string_id']):r for r in exports};assert'하룻밤 5GP'in lookup['GHOTIN_1.DAT',7]['text']
all_discs=[json.loads((workspace/f'events-extraction-gold-night-disc{d}.json').read_text(encoding='utf-8'))for d in [1,2,3]]
variants=[];diffs={}
for n,rs in data.items():
 ds=[z[n]for z in all_discs]
 for a,b,c in zip(*ds,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']
  r=lookup[n,a['string_id']];r['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])};r['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
  if a['korean']!=b['korean']:variants.append({'field':n,'string_id':a['string_id'],'current_by_disc':r['current_by_disc']})
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(ds[0],ds[1])if a['korean']!=b['korean']],'D2_vs_D3':[]}
assert len(variants)==1 and(variants[0]['field'],variants[0]['string_id'])==('GHOTIN_1.DAT',11)
assert all(r['original_references']for rs in data.values()for r in rs)
for key in [('GHOTIN_1.DAT',5),('GHOTIN_1.DAT',6),('GHOTIN_1.DAT',16),('GHOTIN_3.DAT',1)]:lookup[key]['status']='draft_needs_official_nickname_confirmation'
for key in [('GHOTEL.DAT',0),('GHOTIN_1.DAT',0),('GHOTIN_1.DAT',1)]:lookup[key]['status']='draft_original_edition_name_distinguished_from_Rebirth'
assert lookup['GHOTIN_1.DAT',4]['japanese']=='「いらっしゃいませ」'and lookup['GHOTIN_1.DAT',4]['text']=='「어서 오십시오」'
lookup['GHOTIN_1.DAT',4]['reason']+=' Rebirth $C2610_MAIN_1800_0300_00_sma의 실제 같은 인사 본문·공식 어서 오십시오와도 일치. 개별 직원의 인물 동일성은 미확인으로 남김.'
proof=json.loads((workspace/'elevator-riding-instructions-echo-88.json').read_text(encoding='utf-8'));old=json.loads((workspace/'events-batch-85-proposals.json').read_text(encoding='utf-8'));old={r['string_id']:r for r in old if r['field']=='CRCIN_2.DAT'}
pages=lambda t:t.split('{NEW}\n')
for p in proof:
 a=pages(lookup['GLDELEV.DAT',2]['text'])[p['elevator_page']-1];b=pages(old[p['prior_waitroom_id']]['text'])[p['prior_page']-1]
 if p['elevator_page']!=1:b=b.removeprefix('에스트\n')
 assert a==b,p
assert lookup['GLDELEV.DAT',2]['text'].count('{NEW}')==12 and'SELECT'in lookup['GLDELEV.DAT',2]['text']and'START'in lookup['GLDELEV.DAT',2]['text']
assert lookup['GHOTIN_1.DAT',16]['text'].count('\n')==3
assert'NO.'not in lookup['GHOTIN_1.DAT',17]['text']and'제3호'in lookup['GHOTIN_1.DAT',17]['text']
assert'거북 도락'in lookup['GHOTIN_1.DAT',17]['text']
checks={'count':24,'maps':4,'read_slots':24,'held':0,'ask_calls':2,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'JP_hex_refs_event_all3_identical':True,'current_basis_disc':1,'current_variant_ids':variants,'current_D2_D3_same':True,'current_by_disc_in_exports':True,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'controls_indent_original_latin_numbers':'passed_with_documented1夜semanticexception','punctuation_exceptions':sorted(punctuation_exceptions),'numeric_semantic_exception':['GHOTIN_1.DAT',7,'1夜→하룻밤'],'instruction13pages':{'JP_same_with85':11,'JP_different_with85':2,'all_KO_same':13,'pages2_12_JP_same_with86':True},'poster3_footer_JP_KO_same_with19':True,'greeting4_body_exact_with_modern':True,'greeting4_speaker_role_compatible_individual_identity_unconfirmed':True,'official_raw_rows_read':112,'nickname_confirmation_rows':4,'original_modern_hotel_name_different':True,'proposed_glyph_encoding_checked':False,'new_field_rows':24,'field_total_after_publish':5955,'percent_after_publish':round(5955/13118*100,2),'battle_unchanged':598,'no_build_or_runtime':True}
for name,obj in [('events-batch-88-proposals.json',exports),('events-batch-88-held.json',[]),('events-batch-88-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD0','CURRENT_VARIANT1')
for x in warns:print(x)
