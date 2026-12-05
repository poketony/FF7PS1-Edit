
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
data=json.loads((workspace/"events-extraction-costa-interiors-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in ["DELINN.DAT","DELPB.DAT"]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-70.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'DELINN.DAT':'여관의 직원·바레트·에어리스','DELPB.DAT':'바르 델 솔의 손님과 직원'}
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
assert set(plans)==expected and len(plans)==63 and stats['ask']==7
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
lookup={(r['field'],r['string_id']):r for r in exports}
for r in exports:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
for sid in [30,31,35]:assert '잘 모르겠어'in lookup['DELINN.DAT',sid]['text']
assert lookup['DELINN.DAT',33]['text'].endswith('잘못했네요」') and lookup['DELINN.DAT',38]['text'].endswith('됐어요!」')
for sid in [7,8,12]:assert '하룻밤에 200길이에요'in lookup['DELINN.DAT',sid]['text']
for sid in [7,8,12,15]:assert '마음이 바뀌었어'in lookup['DELINN.DAT',sid]['text']
assert '{PAUSE}'in lookup['DELINN.DAT',6]['text']and '{PAUSE}'in lookup['DELINN.DAT',7]['text']
assert '내일'in lookup['DELINN.DAT',17]['text'] and '먼저 가셨어요'in lookup['DELINN.DAT',19]['text']
assert '〜'not in lookup['DELINN.DAT',25]['text']
assert lookup['DELPB.DAT',6]['text'].splitlines()[0]==lookup['DELPB.DAT',18]['text'].splitlines()[0]
assert '가족'not in lookup['DELPB.DAT',18]['text']
assert '버둥거릴'in lookup['DELPB.DAT',16]['text'] and '소리칠'in lookup['DELPB.DAT',16]['text']
assert lookup['DELPB.DAT',12]['current']==' ' and lookup['DELPB.DAT',0]['text']=='술집'
assert '바르 델 솔'in lookup['DELPB.DAT',9]['text'] and '있는 거지'in lookup['DELPB.DAT',13]['text']
diffs={};variants=[]
for n,rs in data.items():
    d2=json.loads((workspace/'events-extraction-costa-interiors-disc2.json').read_text(encoding='utf-8'))[n];d3=json.loads((workspace/'events-extraction-costa-interiors-disc3.json').read_text(encoding='utf-8'))[n]
    for a,b,c in zip(rs,d2,d3,strict=True):
        for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
        key=n,a['string_id']
        if key in lookup:
            lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
            lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
            if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
    diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']],'D2_vs_D3':[a['string_id']for a,b in zip(d2,d3)if a['korean']!=b['korean']]}
assert diffs['DELINN.DAT']=={'D1_vs_D2':[],'D2_vs_D3':[]}
assert diffs['DELPB.DAT']=={'D1_vs_D2':[8,11,12,13,18],'D2_vs_D3':[11]}
held=[]
for n,rs in data.items():
    for r in rs:
        if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'status':'held_no_direct_reference','text':'','apply':False,'reason':'원본 MES/ASK/지도명 직접 참조 없음. 저장 안내39·배웅40을 활성 이벤트로 추가하지 않음.'})
assert [(r['field'],r['string_id'])for r in held]==[('DELINN.DAT',39),('DELINN.DAT',40)]
heldtable=['## 직접 참조 없는 보류2개','','원문을 읽었지만 번역 완료·적용 대상으로 세지 않는다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:heldtable.append('| '+r['field']+'/'+str(r['string_id'])+' | '+code(r['japanese'])+' | '+(code(r['current'])if r['current']else '—')+' | 직접 참조 없음·미적용 |')
varianttable=['## 현재 한글의 디스크별 차이','','대표1번과 다른 두 판의 본문을 모두 남긴다. 빈 문자열은 ∅, 공백 한 칸은 ␠로 구별한다. 창 추정은1번 대표이며 판별 창 자료도 JSON에 보존한다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
intro=(workspace/'events-batch-70-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

두 지도65슬롯의 원문·현재를 모두 읽고 직접 참조 **63개**를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK7회다. 원문·원본 이벤트 데이터·참조는 세 디스크가 같고 현재 술집5개에 차이가 있다. 현재1번 대표와 판별 변이를 함께 보존했다. 글꼴 추정에 따른 창 경계 확인 후보는 {len(warns)}곳이며 문구를 줄여 확정하지 않았다.

필드 고유 ID는 **4,795/13,118개,36.55%**, 누적 필드 행 집계는4,806개다. 전투483개·튜토리얼360개·획득 알림132개는 변동 없다. 코스타 남은 실내3개 지도59슬롯·57직접 참조는 아직 전문 독해 전이다. DELMIN1/11·15의 원문과 판별 차이만 부분 독해했으며 다음에 별장과 실내 일행·주민 대화를 읽는다. 이전 미니게임·UI·일반 조우의 누락도 전체 완료 전에 다시 점검한다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+'\n'.join(heldtable)+'\n\n'+outro
(workspace/'events-batch-70-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-70-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-70-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':63,'maps':2,'read_slots':65,'held':2,'ask':stats['ask'],'acquisition':0,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed','source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_glyphs':0,'same_phrase_わからないよ':[30,31,35],'same_hotel_charge':200,'late_rest_has_no_gold_check_or_subtraction':True,'waiting_tokens_kept':[6,7],'source_active_pb12_current_disc1_single_space':True,'official_bar_name_reference':['Rebirth','8300-CORLE_TxtRes.csv','$COSTT_NPC_10_0200_7000_00_mfa','バール・デル・ソル','바르 델 솔'],'unverified_official_names':['ムッキー','アイシクルロッジ'],'raw_whole_string_official_match_claim':False,'battle_rows_new':0}
(workspace/'events-batch-70-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held))
for row in warns:print(row)
