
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
data=json.loads((workspace/"events-extraction-ship-hold-disc1.json").read_text(encoding="utf-8"))
data={n:rs for n,rs in data.items()if n=="SHPIN_2.DAT"}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-64.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'SHPIN_2.DAT':'유피와 에어리스, 일하는 사람들'}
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
    assert punctuation(jp)==punctuation(ko),(name,sid,punctuation(jp),punctuation(ko))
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
assert set(plans)==expected and len(plans)==25 and stats['ask']==2
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
lookup={r['string_id']:r for r in exports}
assert lookup[3]['text'].split(chr(10),1)[1]==lookup[4]['text'].split('{NEW}')[1].removeprefix(chr(10))
assert '한 번만이라도'in lookup[13]['text']and'한 번만이라도'in lookup[14]['text']
assert lookup[17]['text'].count('약속')==2 and sum('손에 넣었다!'in r['text']for r in exports)==2
for r in exports:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
prior=json.loads((workspace/'events-extraction-junon-bars-disc1.json').read_text(encoding='utf-8'))
assert rows['SHPIN_2.DAT',24]['japanese_hex']==prior['JUNPB_2.DAT'][38]['japanese_hex']
diffs={}
for n,rs in data.items():
 d2=json.loads((workspace/'events-extraction-ship-hold-disc2.json').read_text(encoding='utf-8'))[n];d3=json.loads((workspace/'events-extraction-ship-hold-disc3.json').read_text(encoding='utf-8'))[n]
 for a,b,c in zip(rs,d2,d3,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']and b['patched_hex']==c['patched_hex']
 diffs[n]=[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']]
assert len(diffs['SHPIN_2.DAT'])==19
allrows=json.loads((workspace/'events-extraction-ship-hold-disc1.json').read_text(encoding='utf-8'))
held=[]
for n,i,t in [('SHPIN_2.DAT',25,'『전체화』 마테리아를\n제자리에 돌려놓았다……'),('SHPIN_22.DAT',0,'운반선')]:
 r=allrows[n][i];assert not r['original_references'];held.append({'field':n,'discs':[1,2,3],'string_id':i,'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'proposal':t,'text':'','status':'unreferenced_held','apply':False})
intro=(workspace/'events-batch-64-intro.md').read_text(encoding='utf-8').rstrip()
appendix='## 미참조 후보 · 적용 보류\n\n| 위치 | 일본어 | 현재 한글 | 검토 후보 | 상태 |\n|---|---|---|---|---|\n'
for r in held:appendix+='| '+' | '.join([r['field']+'/'+str(r['string_id']),code(r['japanese']),code(allrows[r['field']][r['string_id']]['korean'])if allrows[r['field']][r['string_id']]['korean']else'—',code(r['proposal']),'직접참조 없음·적용text비움'])+' |\n'
outro=f"""## 확인 기록과 다음 범위

두 맵27슬롯을 읽고 직접 참조 **25개**를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK2회·획득2개다. 미참조 후보2개는 작성률에 넣지 않는다. 원문·바이트·참조는 세 디스크가 같고 현재19개는1번과2·3번이 다르다. 미해석 글리프0개이며, 정상1번 현재를 표에 사용했다.

원래 이름·선택지·페이지·원작 행/들여쓰기·부호·늘임·말줄임·반복 문구를 대조했다. 원문8의 하이데커 표기 변이는 원문 열에 남겼고 공식 이름을 제안에 사용했다. 현재 창과 글꼴 기준 경계 확인 후보는 {len(warns)}곳이다. 실제 출력·발성·선택지 커서는 구동 검수 사항이다.

필드 고유 ID는 **4,471 /13,118개,34.08%**, 누적 필드 행 집계는4,482개다. 획득 알림은128개에2개를 더해130개, 전투469개·튜토리얼360개는 그대로다. SHPIN_3의 원문·현재56개도 읽었으나 아직 번역하지 않았으므로 이 작성 수에는 포함하지 않았다. 다음은 기관실의 세피로스·제노바와 이후 일행의 확인 대화다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+appendix+'\n'+outro
(workspace/'events-batch-64-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-64-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-64-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':25,'maps':2,'read_slots':27,'held':2,'held_ids':[['SHPIN_2.DAT',25],['SHPIN_22.DAT',0]],'ask':stats['ask'],'acquisition':2,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed','source_strings_bytes_refs_three_discs':'identical','current_D2_D3':'identical','current_D1_vs_D2_ids':diffs,'current_basis_disc':1,'unmapped_current_glyphs':0,'raw_capacity_hex_link':['SHPIN_2/24','JUNPB_2/38'],'aerith_promise':'choice-dependent; not universal story event','unverified_chief_title':'チーフ→반장 provisional workplace title, not asserted military rank','other_fully_read_not_yet_drafted':{'SHPIN_3.DAT':{'disc1_source_and_current_read':56,'source_all3_same':True,'other_discs_current_not_yet_fully_read':True}}}
(workspace/'events-batch-64-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns))
for row in warns:print(row)
