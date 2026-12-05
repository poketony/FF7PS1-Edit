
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
data=json.loads((workspace/"events-extraction-corel-train-aftermath-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in ["NCOREL2.DAT","NCOREL3.DAT"]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-77.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'NCOREL2.DAT':'열차 참사 뒤 주민과 일행·돌의 판매','NCOREL3.DAT':'마을의 환대와 탄광 사람의 긍지'}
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
assert set(plans)==expected and len(plans)==54 and stats['ask']==1
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
assert all(re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={(r['field'],r['string_id']):r for r in exports}
assert lookup['NCOREL2.DAT',36]['text'].startswith('「')and '」'not in lookup['NCOREL2.DAT',36]['text']
assert '50000길'in lookup['NCOREL2.DAT',36]['text']
assert '멈추지 못하는 바람에'in lookup['NCOREL2.DAT',12]['text']
assert '아무리 속죄해도 모자라'in lookup['NCOREL2.DAT',19]['text']
assert '탄광에서 태어나 탄광에서 자랐어'in lookup['NCOREL3.DAT',1]['text']
assert sum('손에 넣었다!'in r['text']for r in exports)==3
links=json.loads((workspace/'corel-train-aftermath-original-links-77.json').read_text(encoding='utf-8'))
prior={(r['field'],r['string_id']):r for r in json.loads((workspace/'events-batch-75-proposals.json').read_text(encoding='utf-8'))}
assert len(links)==21
for link in links:
 r=lookup[link['field'],link['string_id']];p=prior[link['prior_field'],link['prior_string_id']]
 for k in ['japanese','japanese_hex','text']:assert r[k]==p[k]
variants=[];diffs={}
for n,rs in data.items():
 d2=json.loads((workspace/'events-extraction-corel-train-aftermath-disc2.json').read_text(encoding='utf-8'))[n]
 d3=json.loads((workspace/'events-extraction-corel-train-aftermath-disc3.json').read_text(encoding='utf-8'))[n]
 for a,b,c in zip(rs,d2,d3,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']
  key=n,a['string_id']
  if key in lookup:
   lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
   lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
   if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']],'D2_vs_D3':[]}
assert diffs['NCOREL2.DAT']['D1_vs_D2']==[]and diffs['NCOREL3.DAT']['D1_vs_D2']==[0,7]
held=[]
for n,rs in data.items():
 for r in rs:
  if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'status':'held_no_direct_reference','text':'','apply':False,'reason':'원본 직접 참조 검출 없음;원문과 현재는 읽고 보존하되 활성화하지 않음.'})
assert len(held)==4
varianttable=['## 현재 한글의 디스크별 차이','','두 항목의 차이를 그대로 남긴다. 보이지 않는 줄 앞·뒤 공백도 ␠로 표시하며 JSON에는 원문자열을 보존한다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
heldtable=['## 직접 참조 없는 보류4개','','읽은 원문·현재를 남기되 완료수와 적용 대상에서 제외한다. 디버그처럼 보이는 선택·가게의 다른 대사를 자동으로 일반 진행에 넣지 않는다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:heldtable.append('| '+r['field']+'/'+str(r['string_id'])+' | '+code(r['japanese'])+' | '+(code(r['current'])if r['current']else '∅')+' | 직접 참조 미확인·미적용 |')
intro=(workspace/'events-batch-77-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

두 지도58슬롯 원문·현재를 모두 읽고54개를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개,ASK1회·획득3개다. 원본3동일·현재2차이·미해석0,제어·부호·숫자·선택·미완·들여쓰기 대조를 통과했다.21개 원작 재사용 한국어는 앞선 번역과 같으며 소지 실패 공통 구간도 연결했다. 추정 창 확인은{len(warns)}곳이며 문구를 줄여 확정하지 않았다.

북 코렐12지도219슬롯·직접202개를75~77번으로 대조·초안 작성했고 미참조17개를 별도 보류했다. 열차 미니게임 자체의 진입·결과 전체와 별도 표시 문구는 이 필드 대조 완료와 구별하여 추가 확인한다.

전체 필드 고유 ID는5,171/13,118개,39.42%다. 기존 누적5,182개·출력별 표시행5,187개다. 전투553개·튜토리얼360개는 변동 없으며 획득 알림은151개다. 다음은 열차 표시 문구의 자원·진입 범위 확인과 골드 소서 첫 방문·모든 동료 분기다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+'\n'.join(heldtable)+'\n\n'+outro
(workspace/'events-batch-77-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-77-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-77-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':54,'maps':2,'read_slots':58,'held':4,'ask':1,'acquisition':3,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed','numeric_exceptions':[],'source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_direct_variants':len(variants),'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_glyphs':0,'original_reused_rows':21,'unclosed_purchase_quote_preserved':True,'price':50000,'price_subtraction':'NCOREL2/0x07eb:00 50 C3 00 00','materia_shared_received_flag':'10 80 07','huge_materia_received_flag':'10 42 05','modern_same_event_full_exact_verified':0,'unconfirmed_official_terms':['キーアイテム category','アルテマ materia','ミディール place'],'battle_rows_new':0}
(workspace/'events-batch-77-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held),'CURRENT_VARIANTS',len(variants))
for row in warns:print(row)
