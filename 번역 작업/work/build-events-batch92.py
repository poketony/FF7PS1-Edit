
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
data=json.loads((workspace/"events-extraction-gondola-interior-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in {'BWHLIN.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-92.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'BWHLIN.DAT':'곤돌라 내부와 네 데이트'}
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
    punctuation_exceptions=set()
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
assert set(plans)==expected and len(plans)==61 and stats['ask']==0,(len(plans),dict(stats),set(plans)^expected)
lookup={(r['field'],r['string_id']):r for r in exports};all_discs=[json.loads((workspace/f'events-extraction-gondola-interior-disc{d}.json').read_text(encoding='utf-8'))for d in[1,2,3]]
held=[]
for a,b,c in zip(*(d['BWHLIN.DAT']for d in all_discs),strict=True):
 for k in ['japanese','japanese_hex','original_references','korean']:assert a[k]==b[k]==c[k],(a['string_id'],k)
 key='BWHLIN.DAT',a['string_id'];cur={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
 if key in lookup:
  r=lookup[key];r['current_by_disc']=cur;r['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
 else:held.append({'field':'BWHLIN.DAT','discs':[1,2,3],'string_id':a['string_id'],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'current':a['korean'],'current_by_disc':cur,'text':'','apply':False,'status':'held_no_direct_mes_ask_reference','reason':'원문·현재를 읽었으나 직접 MES/ASK 참조가 없어 보류. 공백·디버그·대기·미참조 반응과 X/Y좌표를 실제 발화로 활성화하지 않음. 전역 미사용 확정 주장은 아님.'})
assert [r['string_id']for r in held]==[10,11,12,17,58,66]
assert all(re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup['BWHLIN.DAT',0]['status']='draft_original_map_name_current_blank'
refs=json.loads((workspace/'gondola-interior-official-references-92.json').read_text(encoding='utf-8'));assert len(refs)==169;refindex={r['id']:r for r in refs}
pairing={2:['3600_0800_00_tif'],4:['3300_0200_00_art'],6:['3300_0900_00_art'],24:['3300_1000_00_art'],25:['3300_1100_00_art'],26:['3300_1200_00_art'],27:['3300_1210_00_art'],28:['3300_1300_00_art'],29:['3300_1400_00_art'],30:['3300_1410_00_art'],32:['3300_1600_00_art'],34:['3300_1500_00_art'],35:['3300_1700_00_cld'],36:['3300_1800_00_art'],37:['3300_1500_00_art'],60:['3800_3400_00_yfi','3800_3500_00_yfi'],64:['3800_3700_00_yfi'],65:['3800_3800_00_cld']}
proof=[]
for i,ids in pairing.items():
 r=lookup['BWHLIN.DAT',i];r['official_reference_rows']=[{k:refindex['$C3230_MAIN_'+s][k]for k in['edition','file','id','jp_actor','kr_actor','jp_text','kr_text']}for s in ids]
 body=r['japanese'].split('\n',1)[1];ko=r['text'].split('\n',1)[1]
 proof.append({'original_field':'BWHLIN.DAT','string_id':i,'original_body_with_controls':body,'proposed_KO_with_controls':ko,'official_rows':r['official_reference_rows'],'exact_full_utterance_claim':False,'judgment':r['reason'],'original_differences_and_checks':r['checks']})
assert lookup['BWHLIN.DAT',34]['text']=='{AERITH}\n「널 만나고 싶어」'
assert lookup['BWHLIN.DAT',37]['text']=='{AERITH}\n「널……만나고 싶어」'
assert lookup['BWHLIN.DAT',35]['text']=='{CLOUD}\n「난 여기 있어」'
assert'진짜'not in lookup['BWHLIN.DAT',34]['text']and'진짜'not in lookup['BWHLIN.DAT',37]['text']
assert lookup['BWHLIN.DAT',65]['text']=='{CLOUD}\n「………………뭐라고」'and refindex['$C3230_MAIN_3800_3800_00_cld']['jp_text']=='ナントカ'and refindex['$C3230_MAIN_3800_3800_00_cld']['kr_text']=='뭐라고'
for i in[62,64,65]:assert'뭐라고'in lookup['BWHLIN.DAT',i]['text']
assert'둘 중 한 명'in lookup['BWHLIN.DAT',40]['text']and'둘 중 한 명'in lookup['BWHLIN.DAT',41]['text']
assert'보여 주고 싶었어'in lookup['BWHLIN.DAT',52]['text']and'불꽃놀이'in lookup['BWHLIN.DAT',55]['text']
assert lookup['BWHLIN.DAT',36]['text'].count('(')==1 and lookup['BWHLIN.DAT',36]['text'].count(')')==1
assert lookup['BWHLIN.DAT',56]['text'].count('〜')==3
flow=json.loads((workspace/'gondola-interior-original-flow-92.json').read_text(encoding='utf-8'));assert len({r['event_sha256']for r in flow.values()})==1
checks={'count':61,'read_slots':67,'held':6,'held_ids':[10,11,12,17,58,66],'ask_calls':0,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'source_JP_hex_refs_current_event_all3_identical':True,'current_basis_disc':1,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'official_raw_rows_read':169,'direct_reference_pairings':len(proof),'all_original_punctuation_controls_latin_numbers':'passed','Aeris_meet_repetition_same_KO_original_ellipsis_distinguished':True,'Aeris_original_search_then_meet_order_preserved':True,'no_added_true_real_word':True,'Aeris_original_explicit_I_and_knowing_parenthesis_preserved':True,'Yuffie_wordplay_official_same_word':True,'Barret_either_two_40_41_same_KO':True,'Barret_past_wish52_and_fireworks55_restored':True,'original_Marlene_vs_modern_Myrna_date_distinguished':True,'Tifa_unspoken_content_not_completed':True,'original_map_name_current_blank':True,'proposed_glyph_encoding_checked':False,'new_field_rows':61,'field_total_after_publish':6223,'percent_after_publish':round(6223/13118*100,2),'battle_unchanged':598,'no_build_or_runtime':True}
for name,obj in [('events-batch-92-proposals.json',exports),('events-batch-92-held.json',held),('events-batch-92-checks.json',checks),('gondola-direct-comparison-92.json',proof)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD',len(held),'OFFICIAL',len(refs),'COMPARISONS',len(proof))
for x in warns:print(x)
