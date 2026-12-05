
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
data=json.loads((workspace/"events-extraction-gold-entry-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in ["GLDST.DAT","GLDINFO.DAT","GLDGATE.DAT","GAMES.DAT"]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-80.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'GLDST.DAT':'케이블카·입장권·GP와 디오','GLDINFO.DAT':'골드 소서 안내판','GLDGATE.DAT':'첫 방문의 감정·동료 선택·데이트와 추격','GAMES.DAT':'캐트시의 점괘·일방적인 합류와 방문객'}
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
    punctuation_exceptions={('GLDST.DAT',13),('GAMES.DAT',41),('GAMES.DAT',0),('GAMES.DAT',5),('GAMES.DAT',7),('GAMES.DAT',20),('GLDINFO.DAT',8)}
    assert (name,sid) in punctuation_exceptions or punctuation(compared_jp)==punctuation(ko),(name,sid,punctuation(compared_jp),punctuation(ko))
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
assert set(plans)==expected and len(plans)==140 and stats['ask']==9
numeric_exceptions={('GLDST.DAT',43),('GLDGATE.DAT',24),('GLDGATE.DAT',26),('GLDGATE.DAT',50)}
assert all((r['field'],r['string_id'])in numeric_exceptions or re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={(r['field'],r['string_id']):r for r in exports}
for i in range(4):
 a,b=lookup['GLDST.DAT',13+i],lookup['GAMES.DAT',41+i]
 assert a['japanese']==b['japanese'] and a['japanese_hex']==b['japanese_hex'] and a['text']==b['text']
for sid in [15,16,17,18]:assert lookup['GLDGATE.DAT',sid]['text'].endswith('     함께 간다\n     함께 가지 않는다')
assert '파란색' in lookup['GAMES.DAT',10]['text'] and lookup['GAMES.DAT',18]['text'].startswith('{CLOUD}')
variants=[];diffs={}
for n,rs in data.items():
 ds=[json.loads((workspace/f'events-extraction-gold-entry-disc{d}.json').read_text(encoding='utf-8'))[n]for d in [1,2,3]]
 for a,b,c in zip(*ds,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  key=n,a['string_id']
  if key in lookup:
   lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
   lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
   if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(ds[0],ds[1])if a['korean']!=b['korean']],'D2_vs_D3':[b['string_id']for b,c in zip(ds[1],ds[2])if b['korean']!=c['korean']]}
assert all(not v['D2_vs_D3']for v in diffs.values()) and len(variants)==3
held=[]
for n,rs in data.items():
 for r in rs:
  if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current_basis_disc':1,'current':r['korean'],'status':'held_no_direct_mes_ask_reference','text':'','apply':False,'reason':'원문·현재 읽음. 직접 MES/ASK 참조 검출 없음. 이름 입력 표지·간판 표지·시험문구 등을 실제 대사로 활성화하지 않음. 단순 무참조만으로 게임 기능 자체가 없다고 단정하지 않음.'})
assert len(held)==15
varianttable=['## 현재 한글의 디스크별 차이','','본문은1번 기준. 직접 참조의 판별 변이3개를 모두 읽고 아래에 보존한다.2·3번은 서로 같다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
intro=(workspace/'events-batch-80-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

4개 맵155슬롯의 원문·현재1번 전문 및2·3번 변이3개를 읽었다. 직접 참조140개를 검토해 수정{stats['edit']}개·유지{stats['keep']}개로 작성했고 직접 참조 없는15개는 별도 보류했다. 원본 JP·바이트·참조·이벤트는3판 동일하다. ASK 호출9곳·선택지8개 문자열, 제어·이름·줄·페이지·들여쓰기·끝 공백·실제 원래 영어를 대조했다. 한국어 문법과 공식 어휘에 따라 조정한 부호7곳과 수량의 한글 표기4곳은 각 근거에 남겼다. 같은 추격 대사4쌍은 원문·바이트·제안 동일을 확인했다.

추정 창 경계는{len(warns)}곳이다. 공식 표현을 폭 때문에 줄여 확정하지 않았으며, 아래 경고 행은 사용자의 실제 표시 검수가 필요하다. 전체 필드 고유 ID는5,360/13,118개,40.86%다. 기존 누적5,371개·출력별 표시행5,376개와 구별한다. 전투565개·튜토리얼360개·획득151개는 변동 없다. 다음은 골드 소서 다른 시설·방문객 및 투기장 사건과 코렐 프리즌이다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+outro
(workspace/'events-batch-80-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-80-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-80-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':140,'maps':4,'extracted_slots':155,'held':15,'ask_calls':stats['ask'],'ask_strings':8,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'controls_indent_original_latin_checks':'passed','punctuation_exceptions':sorted(punctuation_exceptions),'numeric_semantic_exceptions':sorted(numeric_exceptions),'source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_direct_variants':len(variants),'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'modern_same_event_full_exact_verified':0,'reused_source_hex_text_pairs':4,'battle_rows_new':0,'no_rom_build_or_execution':True}
(workspace/'events-batch-80-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD15','VARIANTS',len(variants))
for row in warns:print(row)
