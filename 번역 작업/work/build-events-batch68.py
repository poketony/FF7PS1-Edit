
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
data=json.loads((workspace/"events-extraction-costa-town-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n=="DEL2.DAT"}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-68.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'DEL2.DAT':'시가지의 일행과 관광 안내·상점·주민'}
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
    if sid in [0,4,7,9,26]:
        assert jp.count('コスタ・デル・ソル')==1 and ko.count('코스타 델 솔')==1
        assert [q for q in punctuation(jp)if q!='·']==punctuation(ko)
        checks.append('원작 지명 중점2개를 공식 코스타 델 솔 띄어쓰기로 표기.')
    else:assert punctuation(jp)==punctuation(ko),(name,sid,punctuation(jp),punctuation(ko))
    if sid==39:assert jp.count('ー')==ko.count('ー')==4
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
assert set(plans)==expected and len(plans)==53 and stats['ask']==3
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
for r in exports:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
lookup={r['string_id']:r for r in exports}
assert lookup[35]['text']==lookup[45]['text'] and rows['DEL2.DAT',35]['japanese_hex']==rows['DEL2.DAT',45]['japanese_hex']
assert lookup[18]['text'].split('\n',1)[1]==lookup[46]['text']
assert bytes.fromhex(rows['DEL2.DAT',18]['japanese_hex']).endswith(bytes.fromhex(rows['DEL2.DAT',46]['japanese_hex']))
assert lookup[18]['japanese'].split('\n',1)[1]==lookup[46]['japanese']
assert lookup[18]['japanese']!=lookup[46]['japanese']
assert lookup[46]['current']=='' and lookup[46]['text']=='「가르르르……」'
assert '조금만, 돈을 벌게 해 줘'in lookup[30]['text'] and '매상금'in lookup[29]['text']
assert 'BAR'in lookup[6]['text'] and '할아버지, 더워어'in lookup[15]['text']
diffs={}
for n,rs in data.items():
    d2=json.loads((workspace/'events-extraction-costa-town-disc2.json').read_text(encoding='utf-8'))[n];d3=json.loads((workspace/'events-extraction-costa-town-disc3.json').read_text(encoding='utf-8'))[n]
    for a,b,c in zip(rs,d2,d3,strict=True):
        for k in ['string_id','japanese','japanese_hex','original_references','korean','patched_hex']:assert a[k]==b[k]==c[k]
    diffs[n]=[]
held=[]
for n,rs in data.items():
    for r in rs:
        if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'status':'held_no_direct_reference','text':'','apply':False,'reason':'MES/ASK/지도명 직접 참조 없음. 13은 자기소개,40은 직접18·46과 같은 으르렁거림이지만 별개 미참조 슬롯이라 적용하지 않음.'})
assert [r['string_id']for r in held]==[13,40]
heldtable=['## 직접 참조 없는 보류2개','','원문을 읽었지만 번역 완료·적용 대상으로 세지 않는다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:heldtable.append('| '+r['field']+'/'+str(r['string_id'])+' | '+code(r['japanese'])+' | '+(code(r['current'])if r['current']else '—')+' | 직접 참조 없음·미적용 |')
intro=(workspace/'events-batch-68-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

시가지55슬롯의 원문·현재를 모두 읽고 직접 참조 **53개**를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK3회다. 원문·바이트·참조·현재는 세 디스크가 같다. 현재 빈 문자열46을 복원했고 같은 소리 본문2쌍도 대조했다. 기존 창과 글꼴 추정 경계 확인 후보는 {len(warns)}곳이다. 추정만으로 문구를 줄이지 않았다.

필드 고유 ID는 **4,647/13,118개,35.42%**, 누적 필드 행 집계는4,658개다. 전투483개·튜토리얼360개·획득 알림132개는 변동 없다. 해변 DEL3의89슬롯은 원문·현재를 모두 읽었으나85개 직접 참조의 번역은 다음 원고다. 나머지 실내5개 지도124슬롯·120직접 참조는 아직 전문 독해 전이다. 코스타 남은 직접 참조는 모두205개다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(heldtable)+'\n\n'+outro
(workspace/'events-batch-68-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-68-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-68-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':53,'maps':1,'read_slots':55,'held':2,'ask':stats['ask'],'acquisition':0,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed with documented Costa name punctuation differences on0/4/7/9/26','source_current_strings_bytes_refs_three_discs':'identical','current_basis_disc':1,'unmapped_current_glyphs':0,'source_active_current_empty_id':46,'same_sound_body_pairs':[[18,46],[35,45]],'whole_payload_different_name_prefix':[18,46],'women_dialogue_order':[[19,20,21,22,23,24,25],[33,34,35,36,37,38,39],[41,42,43,44,45,46,47]],'raw_whole_string_official_match_claim':False,'battle_rows_new':0}
(workspace/'events-batch-68-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held))
for row in warns:print(row)
