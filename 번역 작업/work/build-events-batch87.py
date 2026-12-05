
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
data=json.loads((workspace/"events-extraction-chocobo-prison-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in {'CHORACE.DAT','CHORACE2.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-87.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'CHORACE.DAT':'첫 방문 병사와 남아 있는 배신 대화 참조','CHORACE2.DAT':'키스톤 인도와 강요된 동행'}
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
assert set(plans)==expected and len(plans)==105 and stats['ask']==0,(len(plans),dict(stats),set(plans)^expected)
lookup={(r['field'],r['string_id']):r for r in exports}
all_discs=[json.loads((workspace/f'events-extraction-chocobo-prison-disc{d}.json').read_text(encoding='utf-8'))for d in [1,2,3]]
variants=[];diffs={};held=[]
stored={'CHORACE.DAT':[*range(13,40),*range(41,45),*range(49,59)],'CHORACE2.DAT':list(range(1,7))}
assert len(stored['CHORACE.DAT'])==41
for n,rs in data.items():
 ds=[x[n]for x in all_discs]
 for a,b,c in zip(*ds,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']
  key=(n,a['string_id'])
  if key in lookup:
   r=lookup[key];r['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])};r['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
   if a['string_id']in stored[n]:
    r['status']='draft_stored_reference_without_observed_controller_call'
    r['checks'].append('원본 MES 참조는 있으나 이 맵에서 관찰한 제어 흐름의 해당 대화 호출은 미확인. 정상 노출이나 별도 배신 사건으로 확정하지 않음.')
  else:
   held.append({'field':n,'discs':[1,2,3],'string_id':a['string_id'],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'current_basis_disc':1,'current':a['korean'],'current_by_disc':{str(i+1):d['korean']for i,d in enumerate([a,b,c])},'text':'','apply':False,'status':'held_no_direct_mes_ask_reference','reason':'원문·현재를 모두 읽었으나 직접 MES/ASK/지도명 참조가 없어 적용 보류. CHORACE의 키 마테리아와 마린 초기 문구를 정상 판본의 추가 발언으로 합치지 않음.'})
  if len({q['korean']for q in [a,b,c]})>1:variants.append({'field':n,'string_id':a['string_id'],'direct':bool(a['original_references']),'current_by_disc':{str(i+1):d['korean']for i,d in enumerate([a,b,c])}})
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(ds[0],ds[1])if a['korean']!=b['korean']],'D2_vs_D3':[]}
assert len(variants)==68 and sum(x['direct']for x in variants)==66 and len(held)==16
assert all(re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
shared=[];different=[]
for(n,i),a in lookup.items():
 if n!='CHORACE.DAT'or i==0:continue
 j=i+1 if i>=54 else i;b=lookup['CHORACE2.DAT',j]
 if i in [29,53,56]:
  assert a['japanese']!=b['japanese']and a['text']==b['text'];different.append([i,j])
 else:
  assert a['japanese']==b['japanese']and a['japanese_hex']==b['japanese_hex']and a['text']==b['text'];shared.append([i,j])
assert len(shared)==45 and len(different)==3
b=lambda i:lookup['CHORACE2.DAT',i]
assert b(53)['japanese'].split('{NEW}\n')[-1]==b(54)['japanese'].split('{NEW}\n')[-1]
assert b(53)['text'].split('{NEW}\n')[-1]==b(54)['text'].split('{NEW}\n')[-1]
assert b(48)['text'].endswith('{CLOUD}! 아…」')and'나…'not in b(48)['text']
assert b(17)['text'].startswith('바레트\n')and'{BARRET}'not in b(17)['text']
assert '밝히지 않겠다'in b(37)['text']and'못한다'not in b(37)['text']
assert'월급'in b(31)['text']and'안 되는 거 아닐까'in b(32)['text']
assert'하고 싶지는 않아요'in b(51)['text']and b(51)['text'].endswith('수법은……」')
assert b(34)['text'].count('〜')==b(36)['text'].count('〜')==1
assert sum(r['status']=='draft_stored_reference_without_observed_controller_call'for r in exports)==47
checks={'count':105,'maps':2,'read_slots':121,'held':16,'ask':0,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'JP_hex_refs_event_all3_identical':True,'current_basis_disc':1,'current_by_disc_in_exports':True,'current_variants':variants,'current_variant_direct':66,'current_variant_held':2,'current_differences':diffs,'current_D2_D3_same':True,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'controls_indent_punctuation_original_latin_numbers':'passed','same_original_JP_hex_KO_pairs':shared,'actual_JP_diff_same_KO_pairs':different,'source_reference_review_locations':105,'stored_controller_path_unconfirmed':stored,'stored_location_count':47,'context_or_main_controller_locations':58,'runtime_completion_claimed':False,'official_raw_rows_read':180,'original_Reeve_unique_JP_rows_read':29,'modern_same_event_full_codepoint_exact_verified':0,'Marlene48_fragment_preserved':True,'hardcoded_Barret17_not_name_insert':True,'Cait37_volitional_refusal_not_inability':True,'new_field_total_after_publish':5931,'percent_after_publish':round(5931/13118*100,2),'battle_unchanged':598,'acquisition_unchanged':197,'no_build_or_runtime':True}
for name,obj in [('events-batch-87-proposals.json',exports),('events-batch-87-held.json',held),('events-batch-87-checks.json',checks)]:
 (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD16','STORED47','SHARED45 JPDIFF3','CURRENT_VARIANTS68(66direct2held)')
for x in warns:print(x)
