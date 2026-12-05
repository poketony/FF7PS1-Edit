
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
data=json.loads((workspace/"events-extraction-corel-prison-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n=='DYNE.DAT'}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-83.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'DYNE.DAT':'재회·파괴 욕망과 마지막 부탁'}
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
    punctuation_exceptions={('DYNE.DAT',5)}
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
assert set(plans)==expected and len(plans)==63 and stats['ask']==0
numeric_exceptions={('DYNE.DAT',33)}
assert all((r['field'],r['string_id'])in numeric_exceptions or re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={r['string_id']:r for r in exports}
assert all(re.findall('ー{2,}',lookup[i]['japanese'])==re.findall('ー{2,}',lookup[i]['text'])for i in [62,65])
assert lookup[62]['text'].count('ー')==3 and lookup[65]['text'].count('ー')==4
assert '더러워져 버렸어'in lookup[53]['text'] and '더러워져 버렸어'in lookup[64]['text']
assert '좀 많이'in lookup[53]['text'] and '너와'in lookup[63]['text']
assert '용서해 달라고는 하지 않겠어'in lookup[10]['text']
assert lookup[56]['text'].endswith('아내의……유품……」')and'유품이다'not in lookup[56]['text']
assert lookup[60]['text'].endswith('……울리지…마…라……」')
assert lookup[43]['text'].startswith('「')and lookup[43]['text']=='「오지 마!!」'
assert '4살' in lookup[58]['text']
acquisition=0
variants=[];diffs={}
for n,rs in data.items():
 ds=[json.loads((workspace/f'events-extraction-corel-prison-disc{d}.json').read_text(encoding='utf-8'))[n]for d in [1,2,3]]
 for a,b,c in zip(*ds,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  key=a['string_id']
  if key in lookup:
   lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
   lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
   if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(ds[0],ds[1])if a['korean']!=b['korean']],'D2_vs_D3':[b['string_id']for b,c in zip(ds[1],ds[2])if b['korean']!=c['korean']]}
assert all(set(r['current_by_disc'])=={'1','2','3'}for r in exports)
assert len(variants)==0 and all(not v['D1_vs_D2']and not v['D2_vs_D3']for v in diffs.values())
held=[]
for n,rs in data.items():
 for r in rs:
  if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current_basis_disc':1,'current':r['korean'],'status':'held_no_direct_mes_ask_reference','text':'','apply':False,'reason':'원문·현재 모두 읽음. 원본3판 직접 MES/ASK 참조가 없어 미적용 보류. 이름 표지0과 대화41·42를 추측으로 활성화하지 않으며 다른 표시 경로의 유무까지 단정하지 않음.'})
assert len(held)==3
for r in held:
 r['current_by_disc']={str(d):next(x['korean']for x in json.loads((workspace/f'events-extraction-corel-prison-disc{d}.json').read_text(encoding='utf-8'))[r['field']]if x['string_id']==r['string_id'])for d in [1,2,3]}

varianttable=['## 디스크별 대조','','DYNE66슬롯의 일본어·바이트·참조와 현재 한글은3장 모두 같다. 원본 이벤트 해시도3판 동일하다. 본문 현재 열은1번 기준이며, 미참조0·41·42는 별도 보류 파일에 원문·현재를 남겼다.']
intro=(workspace/'events-batch-83-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

66슬롯의 원문·현재를 모두 읽고 직접63개를 검토했다. 수정{stats['edit']}개·유지{stats['keep']}개이며 직접 참조가 없는0·41·42는 보류했다. 원본 JP·hex·참조·전체 이벤트와 현재 한글은3판 동일하다. ASK0·신규 획득 알림0이다. 이름·줄/페이지·대기·원래 영어·앞뒤 공백·숫자·부호와 미완 구문을 대조했다. 한국어 호명 쉼표1곳과1人의 혼자서 표기1곳은 각각 근거에 남겼다.

반복되는 파괴의 목적어·마린은·이제 와서·손의 더러움을 억지로 줄이지 않았다.원문62긴소리3개·65긴소리4개 및56의 끊긴 이름·유품 명사를 보존했다. 추정 창 경계는{len(warns)}곳이며, ー글리프·개명 조사·시선·동작·실제 외침과 같은 연출은 사용자 구동 검수다. 문장을 폭 때문에 줄인 대안은 확정하지 않았다.

필드 고유 ID는5,680/13,118개,43.30%다. 기존 누적5,691개·출력별 표시행5,696개와 구별한다. 전투565개·튜토리얼360개·手にいれた 계열 획득171개는 그대로다. 다음은 원본에서 확인한 다인 진형527과 감옥·사막의 실제 조우 문구, 초코보 경주 대기실·시설과 남은 골드 소서 분기다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+outro
(workspace/'events-batch-83-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-83-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-83-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':63,'maps':1,'extracted_slots':66,'held_ids':[0,41,42],'ask_calls':0,'acquisition':0,'stats':dict(stats),'width_warnings':warns,'controls_indent_original_latin_checks':'passed','punctuation_exceptions':sorted(punctuation_exceptions),'numeric_semantic_exceptions':sorted(numeric_exceptions),'source_strings_bytes_refs_event_current_three_discs':'identical','current_by_disc_differences':diffs,'current_variants':0,'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'proposed_text_encoding_checked':False,'modern_same_event_full_exact_verified':0,'hand_dirty_literal_restored':64,'hands_shared_KR_with53':'더러워져 버렸어','fragment56_not_completed':True,'long_shouts_original_30FC_counts':{'62':3,'65':4},'unnamed43_attribution_evidence':'dyne/6MES0d73andadjacentdyneconfession;nonameprefixadded','battle_rows_new':0,'next_battle_formation':527,'no_rom_build_or_execution':True}
(workspace/'events-batch-83-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD3','VARIANTS0')
for row in warns:print(row)
