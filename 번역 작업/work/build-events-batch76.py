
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
data=json.loads((workspace/"events-extraction-corel-ropeway-memory-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in ["ROPEST.DAT","COREL1.DAT","COREL2.DAT","COREL3.DAT","CORELIN.DAT"]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-76.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'ROPEST.DAT':'케이블카 앞의 고백과 동료의 반응','COREL2.DAT':'탄광 마을의 옛 모습','CORELIN.DAT':'마황로 건설을 둘러싼 논쟁','COREL3.DAT':'불타 버린 마을의 서술','COREL1.DAT':'아직 끝나지 않았다는 다인'}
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












expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==52 and stats['ask']==1
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
assert all(re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={(r['field'],r['string_id']):r for r in exports}
assert lookup['ROPEST.DAT',22]['text']=='{AERITH}\n「{BARRET}, 왜 그래?」'
assert '아내 미나'in lookup['CORELIN.DAT',6]['text']
assert '전부 내 탓이야'in lookup['ROPEST.DAT',15]['text']
assert '전부, 내 탓이야'in lookup['ROPEST.DAT',21]['text']
assert '많은 마을 사람들'in lookup['COREL3.DAT',3]['text']
assert '코렐 마을의 우리에게 떠넘겼지'in lookup['ROPEST.DAT',16]['text']
assert '동정 같은 건 안 해!'in lookup['ROPEST.DAT',28]['text']
variants=[];diffs={}
for n,rs in data.items():
 d2=json.loads((workspace/'events-extraction-corel-ropeway-memory-disc2.json').read_text(encoding='utf-8'))[n]
 d3=json.loads((workspace/'events-extraction-corel-ropeway-memory-disc3.json').read_text(encoding='utf-8'))[n]
 for a,b,c in zip(rs,d2,d3,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']
  key=n,a['string_id']
  if key in lookup:
   lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
   lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
   if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']],'D2_vs_D3':[]}
held=[]
for n,rs in data.items():
 for r in rs:
  if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'status':'held_no_direct_reference','text':'','apply':False,'reason':'原本直接参照なし;대사와현재는읽고보존하되활성화하지않음.'})
assert len(held)==7
varianttable=['## 현재 한글의 디스크별 차이','','대표1번과 다른 두 판 본문은 아래에 보존하고 창 자료는 JSON에 둔다.2·3번에는 해독 결과 문장이 성립하지 않는 곳도 있으므로 교정의 원문으로 삼지 않는다. 미해석 글리프0이라는 수치는 의미가 정상이라는 판정과 다르다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
heldtable=['## 직접 참조 없는 보류7개','','아래 원문·현재를 읽었지만 완료수와 적용 대상에서 제외한다. 제안은 확정하지 않으며 같은 뜻의 실제 대사와 합치지 않는다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:heldtable.append('| '+r['field']+'/'+str(r['string_id'])+' | '+code(r['japanese'])+' | '+(code(r['current'])if r['current']else '∅')+' | 직접 참조 없음·미적용 |')
intro=(workspace/'events-batch-76-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

원문·현재59슬롯 전문을 읽고 직접 참조52개를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개,ASK1회이며 새 획득·전투·튜토리얼은 없다. 현재1번과2·3번이 다른 직접참조는{len(variants)}개다. 제어·이름·줄/페이지·숫자·들여쓰기·부호 대조를 통과했고 추정 창 경계는{len(warns)}곳이다. 표현을 줄여 해결하지 않았다.

필드 고유 ID는5,117/13,118개,39.01%다. 기존 누적5,128개·출력별 표시행5,133개와 구별한다. 전투553개·튜토리얼360개·획득148개는 변동 없다. 다음은 후기 북 코렐 NCOREL2·3의58슬롯54직접참조다. 이 두 지도는 아직 현재 대조·초안으로 완료 처리하지 않는다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+'\n'.join(heldtable)+'\n\n'+outro
(workspace/'events-batch-76-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-76-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-76-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':52,'maps':5,'read_slots':59,'held':7,'ask':1,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed','numeric_exceptions':[],'source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_direct_variants':len(variants),'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_glyphs':0,'semantic':{'barret15':'answers Aerith23 question;causalだからpreserved','yuffie28':'original blaming stance vs modern defending stance','responsibility':'Shinra deflection and military arson distinguished from Barret guilt','no_speaker_prefix_added':[10,19]},'battle_rows_new':0,'modern_scene_rows_read':30}
(workspace/'events-batch-76-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held),'CURRENT_VARIANTS',len(variants))
for row in warns:print(row)
