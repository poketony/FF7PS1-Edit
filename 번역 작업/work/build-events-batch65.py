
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
data={n:rs for n,rs in data.items()if n=="SHPIN_3.DAT"}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-65.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'SHPIN_3.DAT':'기관실과 이후 일행의 해석'}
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
    if sid==36:
        assert jp.count('・')==2 and [x for x in punctuation(jp)if x!='·']==punctuation(ko)
        checks.append('공식 코스타 델 솔의 공백으로 원작 지명 중점2개를 표기. 원문 전체 글자일치 판정 아님.')
    elif sid==46:
        assert punctuation(jp)==['「','」','「','…','…','.',',','」']
        assert punctuation(ko)==['「','」','「','…','…','.','」']
        checks.append('原約束の地へ、だからな의 생략 목적/이유를 한국어로 풀어 쓰며 쉼표1개 생략. 원문 부호 차이 명시.')
    else:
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
assert set(plans)==expected and len(plans)==56 and stats['ask']==5
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
lookup={r['string_id']:r for r in exports}
for r in exports:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
assert sum('손에 넣었다!'in r['text']for r in exports)==2
for i in [30,31,32,33,34]:assert '때가 되었다'in lookup[i]['text']
for i in [5,16,35]:assert '때가……되었다'in lookup[i]['text']
assert lookup[37]['japanese'].count('「')==lookup[37]['text'].count('「')==1
assert lookup[37]['japanese'].count('」')==lookup[37]['text'].count('」')==2
choices=[]
for i in range(37,42):choices.append(lookup[i]['text'].splitlines()[-2:])
assert all(q==['    해 볼게','    귀찮아']for q in choices)
prior=json.loads((workspace/'events-extraction-ship-hold-disc1.json').read_text(encoding='utf-8'))
assert rows['SHPIN_3.DAT',54]['japanese_hex']==prior['SHPIN_2.DAT'][24]['japanese_hex']
diffs={}
for n,rs in data.items():
 d2=json.loads((workspace/'events-extraction-ship-hold-disc2.json').read_text(encoding='utf-8'))[n];d3=json.loads((workspace/'events-extraction-ship-hold-disc3.json').read_text(encoding='utf-8'))[n]
 for a,b,c in zip(rs,d2,d3,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']and b['patched_hex']==c['patched_hex']
 diffs[n]=[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']]
assert len(diffs['SHPIN_3.DAT'])==49
intro=(workspace/'events-batch-65-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

기관실56개 원문·현재·제안을 모두 읽어 직접 참조 **56개**를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK5회·획득2개다. 원문·바이트·참조는 세 디스크가 같고 현재49개는1번과2·3번이 다르다. 미해석 글리프0개이며 실제 첫 항해의1번 현재를 기준으로 한다. 원문에 없는 화자 이름이나 정상 따옴표를 추가하지 않았다.

같은 핵심 인용·다섯 공통 선택지·소지 한도·획득 본문과 원작 모든 제어를 대조했다.36지명 중점과46의 한국어 접속에 따른 쉼표 차이는 개별 기록했다. 현재 창과 글꼴 기준 경계 확인 후보는 {len(warns)}곳이다. 실제 화면·발성·선택지·추정 화자는 구동 검수 사항이다.

필드 고유 ID는 **4,527 /13,118개,34.51%**, 누적 필드 행 집계는4,538개다. 획득 알림132개·전투469개·튜토리얼360개다. 원본 기관실의 실제 BATTLE0x12BA가 진형488을 호출함을 읽었지만, 보스와 조우의 전투 문구는 아직 작성하지 않았으므로 여기의 전투 수에 가산하지 않았다. 다음은 진형488과 저장 조우484–487의 실제 활성 조건을 확인해 전투 문구를 검토한다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+outro
(workspace/'events-batch-65-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-65-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':56,'maps':1,'read_slots':56,'held':0,'ask':stats['ask'],'acquisition':2,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed with documented36and46differences','source_strings_bytes_refs_three_discs':'identical','current_D2_D3':'identical','current_D1_vs_D2_ids':diffs,'current_basis_disc':1,'unmapped_current_glyphs':0,'time_phrase_reference':['Rebirth','8800-FOREE_TxtRes.csv','$C3340_MAIN_1900_1600_00_sep','さあ\\u3000時は満ちた','자, 때가 되었다'],'raw_whole_string_official_match_claim':False,'same_core_original_ids':[5,16,30,31,32,33,34,35],'source_missing_open_quote_id':37,'source_scope_is_character_understanding':[42,43,44,45,46,47],'speaker_unlabelled_held_ontology':5,'source_boss_formation':488,'battle_rows_new':0}
(workspace/'events-batch-65-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns))
for row in warns:print(row)
