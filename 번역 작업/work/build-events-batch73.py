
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
data=json.loads((workspace/"events-extraction-corel-switch-nest-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in [f"MTCRL_{i}.DAT"for i in range(6,10)]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-73.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'MTCRL_6.DAT':'스위치와 기다리는 동료들','MTCRL_7.DAT':'굴속 남자와 멈춘 일거리','MTCRL_8.DAT':'새 둥지와 보물 선택','MTCRL_9.DAT':'서쪽 지도명과 비활성 다리의 참고 대사'}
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
assert set(plans)==expected and len(plans)==60 and stats['ask']==5
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
lookup={(r['field'],r['string_id']):r for r in exports}
for r in exports:
    assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
    if r['field']=='MTCRL_9.DAT'and r['string_id']>0:
        r['status']='draft_inactive_scene_reference_only'
        r['activation']='border2 init0x0461 and main0x0465 linon00;not enabled by this translation'
for i in range(6,10):assert lookup[f'MTCRL_{i}.DAT',0]['text']=='코렐산·서쪽'
assert lookup['MTCRL_9.DAT',7]['text'].splitlines()[:2]==lookup['MTCRL_9.DAT',12]['text'].splitlines()[:2]
assert lookup['MTCRL_9.DAT',7]['text'].splitlines()[2]==lookup['MTCRL_9.DAT',12]['text'].splitlines()[2]=='   내가 받아 줄게'
for sid in [7,8]:assert '조금 쉬자'in lookup['MTCRL_6.DAT',sid]['text']
assert 'PHS'in lookup['MTCRL_6.DAT',3]['text']
assert lookup['MTCRL_8.DAT',2]['text'].endswith('귀엽네!!」')and lookup['MTCRL_8.DAT',3]['text'].endswith('귀엽네」')
assert '10개 손에 넣었다!'in lookup['MTCRL_8.DAT',17]['text']
assert sum('손에 넣었다!'in r['text']for r in exports)==4

diffs={}
for n,rs in data.items():
    d2=json.loads((workspace/'events-extraction-corel-switch-nest-disc2.json').read_text(encoding='utf-8'))[n];d3=json.loads((workspace/'events-extraction-corel-switch-nest-disc3.json').read_text(encoding='utf-8'))[n]
    for a,b,c in zip(rs,d2,d3,strict=True):
        for k in ['string_id','japanese','japanese_hex','original_references','korean']:assert a[k]==b[k]==c[k]
        key=n,a['string_id']
        if key in lookup:
            lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
            lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
    diffs[n]={'D1_vs_D2':[],'D2_vs_D3':[]}
held=[]
for n,rs in data.items():
    for r in rs:
        if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'status':'held_no_direct_reference','text':'','apply':False,'reason':'원본 직접 참조 검출 없음. 별도 반응·편성 메뉴 표제·저장 안내를 활성 대사로 추가하지 않음.'})
assert [(r['field'],r['string_id'])for r in held]==[('MTCRL_6.DAT',12),('MTCRL_6.DAT',19),('MTCRL_6.DAT',20)]
heldtable=['## 직접 참조 없는 보류3개','','원문과 현재는 읽었으며 번역 완료·적용 대상에서 제외한다. 비활성 다리의 참고 대사15개와 이 세 항목은 상태가 다르다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:heldtable.append('| '+r['field']+'/'+str(r['string_id'])+' | '+code(r['japanese'])+' | '+(code(r['current'])if r['current']else '—')+' | 직접 참조 없음·미적용 |')
intro=(workspace/'events-batch-73-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

네 지도63슬롯을 모두 읽고 직접 참조 **60개**를 작성했다. 이 중 **45개는 지도명·통상 사건,15개는 기동 영역이 꺼진 다리 대화의 참고 초안**이다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK5회·획득4개다. 이름·제어·들여쓰기·기호 대조를 통과했다. 글꼴 추정 창 경계 후보는 **{len(warns)}곳**이며 문구를 줄여 확정하지 않았다.

필드 고유 ID는 **4,969/13,118개,37.88%**, 기존 누적 행4,980개·출력별 표시행4,985개다. 이 ID 기준에는 위 비활성15개가 참고 상태로 포함된다. 전투483개·튜토리얼360개는 변동 없고 획득 알림은145개다. 코렐산10지도366슬롯/직접117개를72~73에 작성하고 미참조249개를 보류했다. 이 네 지도에서 추가로 확인한 일반 조우508~511·513~515와 직접 전투512도 아직 전투 대사 완료 수에는 가산하지 않았다. 다음은 코렐산 일반 조우·둥지와 후기 병사전의 문구를 확인하고 북코렐 주민·케이블카로 진행한다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(heldtable)+'\n\n'+outro
(workspace/'events-batch-73-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-73-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-73-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':60,'maps':4,'read_slots':63,'held':3,'ordinary_or_map_refs':45,'inactive_scene_ref_drafts':15,'inactive_scene_field':'MTCRL_9.DAT','inactive_scene_ids':list(range(1,16)),'ask':stats['ask'],'acquisition':4,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed','source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_glyphs':0,'same_catch_choices':['MTCRL_9/7','MTCRL_9/12'],'reused_fear_id_calls':['0x0543','0x05D7'],'same_rest_phrase':['MTCRL_6/7','MTCRL_6/8'],'phoenix_down_quantity':10,'phoenix_down_battle_formation':512,'unverified_official_item_names':['マインドアップ','パワーアップ'],'position_cursor_term':'위치 커서 잠정','active_encounter_formations':[508,509,510,511,513,514,515],'direct_battle_formations':[512],'battle_rows_new':0}
(workspace/'events-batch-73-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held),'INACTIVE_REFERENCE',15)
for row in warns:print(row)
