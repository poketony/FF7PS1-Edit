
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
data=json.loads((workspace/"events-extraction-corel-mountain-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in [f"MTCRL_{i}.DAT"for i in range(6)]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-72.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={f'MTCRL_{i}.DAT':title for i,title in enumerate(['동쪽 산길의 여행자','동쪽 연결 산길','마황로와 후기 열차 추격','서쪽 다리와 과거 회상','철로 점프와 보물','아래쪽의 두 보물'])}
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
assert set(plans)==expected and len(plans)==57 and stats['ask']==0
assert all(not r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
lookup={(r['field'],r['string_id']):r for r in exports}
for sid in [2,4]:lookup['MTCRL_3.DAT',sid]['status']='draft_unused_scene_reference_only'
for r in exports:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
assert lookup['MTCRL_0.DAT',0]['text']==lookup['MTCRL_1.DAT',0]['text']
for i in [3,4,5]:assert lookup[f'MTCRL_{i}.DAT',0]['text']=='코렐산·서쪽'
assert '가는 곳마다'in lookup['MTCRL_0.DAT',10]['text']
assert '왜 그래?'in lookup['MTCRL_3.DAT',2]['text']
assert '건설 중'in lookup['MTCRL_3.DAT',8]['text']
assert '엘리노어가…'in lookup['MTCRL_3.DAT',22]['text']
for sid in [185,188]:assert '휴지 마테리아'in lookup['MTCRL_2.DAT',sid]['text']
assert lookup['MTCRL_4.DAT',8]['text']=='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'
assert lookup['MTCRL_4.DAT',1]['text'].startswith('『W 머신건』')
assert '에텔 터보'in lookup['MTCRL_4.DAT',3]['text']and '별의 펜던트'in lookup['MTCRL_5.DAT',1]['text']
assert sum('손에 넣었다!'in r['text']for r in exports)==5

diffs={};variants=[]
for n,rs in data.items():
    d2=json.loads((workspace/'events-extraction-corel-mountain-disc2.json').read_text(encoding='utf-8'))[n];d3=json.loads((workspace/'events-extraction-corel-mountain-disc3.json').read_text(encoding='utf-8'))[n]
    for a,b,c in zip(rs,d2,d3,strict=True):
        for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
        key=n,a['string_id']
        if key in lookup:
            lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
            lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
            if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
    diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']],'D2_vs_D3':[a['string_id']for a,b in zip(d2,d3)if a['korean']!=b['korean']]}
assert diffs['MTCRL_0.DAT']=={'D1_vs_D2':[0,3],'D2_vs_D3':[]}
assert diffs['MTCRL_5.DAT']=={'D1_vs_D2':[0,2],'D2_vs_D3':[]}
assert len(variants)==4
held=[]
for n,rs in data.items():
    for r in rs:
        if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current':r['korean'],'status':'held_no_direct_reference','text':'','apply':False,'reason':'원본 직접 참조 검출 없음. 다른 지역 문구·열차 본편 예비 문구·반응·메뉴를 이 지도에 활성화하지 않음.'})
assert len(held)==246
heldtable=['## 직접 참조 없는 보류246개','','원문과 현재를 읽고 보존하며 번역 완료·적용 대상으로 세지 않는다. 원문에 실제 대사처럼 보이는 내용도 직접 참조 검출과 구별한다.','','| 맵/ID | 일본어 | 현재 한글 | 처리 |','|---|---|---|---|']
for r in held:heldtable.append('| '+r['field']+'/'+str(r['string_id'])+' | '+code(r['japanese'])+' | '+(code(r['current'])if r['current']else '—')+' | 직접 참조 검출 없음·미적용 |')
varianttable=['## 현재 한글의 디스크별 차이','','현재 대표는1번이고 판별 본문·창은JSON에도 보존한다. 빈 문자열은 ∅, 공백은 ␠로 구별한다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
intro=(workspace/'events-batch-72-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

여섯 지도303슬롯을 모두 읽고 직접 참조 **57개**를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK0회와 획득 알림5개다. 원본 세 디스크는 같고 현재 네 항목에 차이가 있다. 글꼴 추정 창 경계 확인 후보는 **{len(warns)}곳**이며 문구를 줄여 확정하지 않았다.

필드 고유 ID는 **4,909/13,118개,37.42%**, 기존 누적 행 집계4,920개다. 출력별 표시행 합계는4,925개이며35번의 재수록5개를 기존 누적에서 제외한 것과 구별한다. 전투483개·튜토리얼360개는 변동 없고 획득 알림은141개다. 이 범위 활성 일반 조우 진형492~507과 직접 호출813은 확인했지만 해당 전투 텍스트의 새 번역 완료 수에는 가산하지 않았다. 다음은 코렐산6~9의 스위치·둥지·서쪽 길과 북코렐이다. 이전 미니게임·UI·조우 잔여 점검도 유지한다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+'\n'.join(heldtable)+'\n\n'+outro
(workspace/'events-batch-72-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-72-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-72-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':57,'maps':6,'read_slots':303,'held':246,'ask':stats['ask'],'acquisition':5,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed','source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_glyphs':0,'raw_match_different_speaker_rejected':['MTCRL_0/6','Remake080','$lv_slu5b_3230_0040_cld_0'],'official_names':['휴지 마테리아','에텔 터보','별의 펜던트','엘리노어','스칼렛'],'unverified_official_names':['Wマシンガン','ウィザードロッド','へんしん materia'],'original_construction_vs_modern_accident_distinguished':True,'original_internal_completed_vs_under_construction_uncertain':True,'active_encounter_formations':list(range(492,508)),'direct_battle_formations':[813],'battle_rows_new':0,'unused_scene_reference_ids':{'MTCRL_3.DAT':[2,4]}}
(workspace/'events-batch-72-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held))
for row in warns:print(row)
