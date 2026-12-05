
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
data=json.loads((workspace/"events-extraction-north-corel-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in ["NCOREL.DAT","NCOIN1.DAT","NCOIN2.DAT","NCOIN3.DAT","NCOINN.DAT"]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-75.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'NCOREL.DAT':'마을의 비난과 후기 일행 대화','NCOIN1.DAT':'기관차를 잊지 못하는 운전사','NCOIN2.DAT':'책임을 돌아보는 노인과 빛나는 돌','NCOIN3.DAT':'유품과 남은 사랑','NCOINN.DAT':'여관의 숙박과 구조 뒤 대화'}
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
    compared_jp=jp.replace("キー・ストーン","キーストーン")if(name,sid)==("NCOREL.DAT",24)else jp
    assert punctuation(compared_jp)==punctuation(ko),(name,sid,punctuation(compared_jp),punctuation(ko))
    assert jp.count("〜")==ko.count("〜"),(name,sid,"wave")
    assert [len(s)-len(s.lstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.lstrip(" ")) for s in ko.split("\n")],(name,sid,"indent")
    assert [len(s)-len(s.rstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.rstrip(" ")) for s in ko.split("\n")],(name,sid,"trailing spaces")

    assert r["original_latin"]==literal(ko),(name,sid,r["original_latin"],literal(ko))
    for ask in r["ask"]:
        raw=bytes.fromhex(ask["bytes"])
        assert raw[0]==0x48 and raw[3]==sid, (name,sid,raw)
        original,translated=(text.rsplit("{NEW}",1)[-1].removeprefix("\n").split("\n") for text in (jp,ko))
        start,end=raw[4:6]
        lines=end-start+1
        original_indent=[len(s)-len(s.lstrip(" ")) for s in original[-lines:]]
        translated_indent=[len(s)-len(s.lstrip(" ")) for s in translated[-lines:]]
        assert original_indent==translated_indent and all(n>=3 for n in original_indent),(name,sid,original_indent)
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











expected={(name,r['string_id'])for name,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==96 and stats['ask']==3
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
lookup={(r['field'],r['string_id']):r for r in exports}
for r in exports:
    if (r['field'],r['string_id'])==('NCOREL.DAT',24):
        assert re.findall(r'\d+',r['japanese'])==['10000']and re.findall(r'\d+',r['text'])==['1']and '1만 길'in r['text']
        r['numeric_equivalence']={'source':10000,'proposal':'1만','value':10000}
    else:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
assert lookup['NCOREL.DAT',0]['text']=='북 코렐'
assert '관심 없어'in lookup['NCOREL.DAT',34]['text']
for sid in [3,44]:assert '소용없어'in lookup['NCOREL.DAT',sid]['text']
assert lookup['NCOREL.DAT',12]['text'].startswith('「')and '」'not in lookup['NCOREL.DAT',12]['text']
assert lookup['NCOIN1.DAT',0]['text']==lookup['NCOIN2.DAT',0]['text']=='텐트 안'
assert '치이지'in lookup['NCOIN1.DAT',6]['text']and '고물이라도 주워야'in lookup['NCOREL.DAT',17]['text']
assert '목숨을 건졌네'in lookup['NCOIN2.DAT',3]['text']
assert '미딜】{WHITE}로'in lookup['NCOREL.DAT',52]['text']
assert sum('손에 넣었다!'in r['text']for r in exports)==3
assert data['NCOREL.DAT'][39]['japanese_hex']==data['NCOIN2.DAT'][8]['japanese_hex']
assert data['NCOREL.DAT'][47]['japanese_hex']==data['NCOIN2.DAT'][10]['japanese_hex']

diffs={};variants=[]
for n,rs in data.items():
    d2=json.loads((workspace/'events-extraction-north-corel-disc2.json').read_text(encoding='utf-8'))[n];d3=json.loads((workspace/'events-extraction-north-corel-disc3.json').read_text(encoding='utf-8'))[n]
    for a,b,c in zip(rs,d2,d3,strict=True):
        for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
        key=n,a['string_id']
        if key in lookup:
            lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
            lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
            if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
    diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']],'D2_vs_D3':[a['string_id']for a,b in zip(d2,d3)if a['korean']!=b['korean']]}
assert diffs['NCOREL.DAT']=={'D1_vs_D2':[0,6,7,14,22,24,28,29,51,55,57],'D2_vs_D3':[]}
assert len(variants)==11
held=[]
for n,rs in data.items():
    for r in rs:
        if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'status':'held_no_direct_reference','text':'','apply':False,'reason':'원본 직접 참조 검출 없음. 빈 인용부호·아동 예비 문구·바깥 알테마 알림을 활성화하지 않음.'})
assert [(r['field'],r['string_id'])for r in held]==[('NCOREL.DAT',11),('NCOREL.DAT',37),('NCOREL.DAT',38),('NCOREL.DAT',39),('NCOREL.DAT',40),('NCOREL.DAT',47)]
heldtable=['## 직접 참조 없는 보류6개','','원문과 현재를 읽고 보존했으며 번역 완료·적용 대상으로 세지 않는다. 같은 원문이 실제 텐트 안에서 호출되는 경우와 구별한다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:heldtable.append('| '+r['field']+'/'+str(r['string_id'])+' | '+code(r['japanese'])+' | '+(code(r['current'])if r['current']else '—')+' | 직접 참조 없음·미적용 |')
varianttable=['## 현재 한글의 디스크별 차이','','대표1번과 다른 두 판의 본문·창 자료를 보존한다. 빈 문자열은 ∅, 공백은 ␠로 구별한다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
intro=(workspace/'events-batch-75-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

다섯 지도102슬롯을 모두 읽고 직접 참조 **96개**를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK3회와 획득 알림3개다. 원문·원본 이벤트·참조는 세 디스크가 같고 현재 NCOREL11항목에 차이가 있다. 이름·영문·제어·부호·들여쓰기 대조를 통과했고 키스톤의 고유명사 내부 중점과10000길→1만 길은 명시한 예외다. 글꼴 추정 창 경계 후보는 **{len(warns)}곳**이며 문구를 줄여 확정하지 않았다.

필드 고유 ID는 **5,065/13,118개,38.61%**, 기존 누적 행5,076개·출력별 표시행5,081개다. 전투553개·튜토리얼360개는 변동 없고 획득 알림은148개다. 기존 상점 시설명13행과 근거 설명 정정은 신규 번역 수에 더하지 않았다. 다음은 후기 마을 NCOREL2·3, 케이블카 ROPEST와 과거 회상 COREL1·2·3·CORELIN의 현재 대조·초안이다. 이7지도는 목록상117슬롯·106직접 참조이며 과거 회상23슬롯 일본어를 맥락용으로 읽은 것과 현재 대조 완료는 구별한다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+'\n'.join(heldtable)+'\n\n'+outro
(workspace/'events-batch-75-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-75-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-75-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':96,'maps':5,'read_slots':102,'held':6,'ask':stats['ask'],'acquisition':3,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed_with_named_exceptions','punctuation_exception':{'NCOREL/24':'same proper noun キー・ストーン→official 키스톤;internal middle dot omitted,raw source preserved'},'numeric_equivalence':{'NCOREL/24':'10000gil=1만gil'},'source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_glyphs':0,'barret3_addressee':'Cid after failed materia mission apology43,not first return village confession','original_12_missing_close_quote_kept':True,'inn_price':50,'inn_paid_subtraction_site':'0x055E','same_raw_unused_and_used_pairs':[['NCOREL/39','NCOIN2/8'],['NCOREL/47','NCOIN2/10']],'unverified_official_names':['ミディール','アルテマ materia'],'official_names':['북 코렐','케이블카','키스톤','버기카','무기 상점','도구 상점','에텔','카타스트로피'],'modern_scene_rows_read':{'C2520_MAIN_1100':13,'C2520_MAIN_1300':17},'old_shop_corrections':13,'old_shop_coverage_increase':0,'battle_rows_new':0}
(workspace/'events-batch-75-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held))
for row in warns:print(row)
