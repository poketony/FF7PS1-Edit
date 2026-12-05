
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
data=json.loads((workspace/"events-extraction-corel-train-ride-disc2.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in ["ZCOAL_1.DAT","ZCOAL_2.DAT","ZCOAL_3.DAT"]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-78.txt").read_text(encoding="utf-8-sig").splitlines():
    if line.startswith("["):
        section=line[1:-1]+".DAT"
    elif line.strip():
        sid,*columns=line.split("|")
        key=(section,int(sid))
        assert key not in plans, key
        plans[key]=columns
font=read_glyph_source(dialogue_source(pipeline))
with image_path(pipeline.parent/"OriginalROM-JP",2).open("rb") as j, image_path(pipeline.parent/"OriginalROM",2).open("rb") as k:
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






titles={'ZCOAL_1.DAT':'기관차 추격·시드의 실토와 조작','ZCOAL_2.DAT':'적 열차의 전투와 시간 경고','ZCOAL_3.DAT':'운전사와 마지막 제동 소동'}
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
    assert ko != "" or (sid==207 and jp=="" and prev=="")
    format_cell=lambda t:code(t) if t else "—"
    out[-1][1].append("| "+" | ".join([f"**{sid}** · {location}",format_cell(jp),format_cell(prev),format_cell(ko),note,control])+" |")
    stats["keep" if ko==prev else "edit"]+=1
    exports.append({'field':name,'discs':[1,2,3],'string_id':sid,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':2,'current':prev,'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'status':'draft','apply':False})














expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==49 and stats['ask']==0
assert all(re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={(r['field'],r['string_id']):r for r in exports}
for n in data:
 r=lookup[n,207];assert r['japanese']==r['current']==r['text']==''
 r['status']='empty_original_timer_slot_preserved'
assert lookup['ZCOAL_2.DAT',210]['text']==lookup['ZCOAL_3.DAT',210]['text']
assert len({lookup[n,8]['text']for n in data})==1
for n,sid in [('ZCOAL_1.DAT',205),('ZCOAL_3.DAT',222)]:
 r=lookup[n,sid];assert re.findall(r' {2,}',r['japanese'])==re.findall(r' {2,}',r['text'])
assert all('가속'in lookup['ZCOAL_3.DAT',i]['text']for i in [216,221,228])
assert '운전사를 죽여 놓고'in lookup['ZCOAL_3.DAT',218]['text']
assert '잘 봐'in lookup['ZCOAL_3.DAT',229]['text']
variants=[];diffs={}
for n,rs in data.items():
 ds=[json.loads((workspace/f'events-extraction-corel-train-ride-disc{d}.json').read_text(encoding='utf-8'))[n]for d in [1,2,3]]
 for a,b,c in zip(*ds,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  key=n,a['string_id']
  if key in lookup:
   lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
   lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
   if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(ds[0],ds[1])if a['korean']!=b['korean']],'D2_vs_D3':[b['string_id']for b,c in zip(ds[1],ds[2])if b['korean']!=c['korean']]}
assert diffs['ZCOAL_3.DAT']['D2_vs_D3']==[8,226]
held=[]
for n,rs in data.items():
 for r in rs:
  if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current_basis_disc':2,'current':r['korean'],'status':'held_no_direct_reference_current_not_individually_reread','text':'','apply':False,'reason':'동일ID공유일본어는72번과대조됨;이번에는새지도별현재개별재독생략·직접참조검출없음·미적용.'})
assert len(held)==713
varianttable=['## 현재 한글의 디스크별 차이','','본문은2번 기준. 직접 참조의 판별 변이를 모두 읽고 아래에 보존한다.1번 해독의 글리프 매칭 수치와 정상 한국어 여부는 구별한다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
intro=(workspace/'events-batch-78-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

직접 참조49개를 검토했다. 실제 문구46개와 빈 타이머 슬롯3개이며,수정{stats['edit']}개·유지{stats['keep']}개다. 현재 변이{len(variants)}개를 읽었고 원본 JP/바이트/참조/이벤트3동일을 확인했다. 제어·방향·버튼·표 정렬 공백·이름·페이지·미완·숫자를 대조했다. 추정 창 경계는{len(warns)}곳이며 표현을 줄여 확정하지 않았다.

전체 필드 고유 ID는5,220/13,118개,39.79%다. 기존 누적5,231개·출력별 표시행5,236개와 구별한다. 전투553개·튜토리얼360개·획득151개는 변동 없다. 다음은 열차의 실제 호출 전투 진형808~812의 문구와 기술명이며, 코렐 마황로 앞813은74번에서 이미 검토했다. 골드 소서 첫 방문과 동료 선택 분기로도 이어 간다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+outro
(workspace/'events-batch-78-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-78-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-78-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':49,'nonempty':46,'empty_timer_slots':3,'maps':3,'extracted_slots':762,'held_current_not_individually_reread':713,'ask':stats['ask'],'acquisition':0,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_alignment_checks':'passed','source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_direct_variants':len(variants),'current_basis_disc':2,'current_by_disc_in_exports':True,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'button_bytes':{'triangle':'F7','cross':'F9'},'timer_blank_ids':[[n,207]for n in data],'modern_same_event_full_exact_verified':0,'battle_rows_new':0,'next_battle_formations':[808,809,810,811,812],'source_shared_table_id_not_list_position':True,'retro_76_ellipsis_explanation_only':{'id':'CORELIN/10','actual_U2026_count':4,'translation_unchanged':True,'coverage_increase':0}}
(workspace/'events-batch-78-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'EMPTY3','HELD713','VARIANTS',len(variants))
for row in warns:print(row)
