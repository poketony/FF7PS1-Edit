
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
data=json.loads((workspace/"events-extraction-junon-docks-disc1.json").read_text(encoding="utf-8"))
data["JUNDOC1B.DAT"]=json.loads((workspace/"events-extraction-junon-docks-disc2.json").read_text(encoding="utf-8"))["JUNDOC1B.DAT"]
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-62.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'JUNDOC1A.DAT':'환송 공연과 출항, 후기 운반선','JUNDOC1B.DAT':'후기 선원의 낭만과 연애 푸념'}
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
    if (name,sid)==('JUNDOC1A.DAT',39):
        assert jp.count('・')==2 and ko.count('·')==0
        assert [x for x in punctuation(jp)if x!='·']==punctuation(ko)
        checks.append('공식 코스타 델 솔의 띄어쓰기에 따라 원작 지명 중점2개를 한국어 공백으로 표기. 문장 전체 글자일치 아님.')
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
    exports.append({'field':name,'discs':[1,2,3],'string_id':sid,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':2 if name=='JUNDOC1B.DAT'else 1,'current':prev,'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'status':'draft','apply':False})








expected={(name,r['string_id'])for name,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==44 and stats['ask']==0
for r in exports:
 assert not rows[r['field'],r['string_id']]['unmapped_korean_glyphs']
 assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
assert sum('손에 넣었다!'in r['text']for r in exports)==3
prior=json.loads((workspace/'events-extraction-upper-junon-disc1.json').read_text(encoding='utf-8'))
for a,b in [(10,55),(11,56)]:
 assert rows['JUNDOC1A.DAT',a]['japanese_hex']==prior['JUNIN1A.DAT'][b]['japanese_hex']
old=json.loads((workspace/'events-extraction-junon-parade-disc1.json').read_text(encoding='utf-8'))
assert rows['JUNDOC1A.DAT',26]['japanese_hex']==old['JUNONR2.DAT'][12]['japanese_hex']
diffs={}
for n,rs in data.items():
 d1=json.loads((workspace/'events-extraction-junon-docks-disc1.json').read_text(encoding='utf-8'))[n]
 d2=json.loads((workspace/'events-extraction-junon-docks-disc2.json').read_text(encoding='utf-8'))[n]
 d3=json.loads((workspace/'events-extraction-junon-docks-disc3.json').read_text(encoding='utf-8'))[n]
 for a,b,c in zip(d1,d2,d3,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']and b['patched_hex']==c['patched_hex']
 diffs[n]=[a['string_id']for a,b in zip(d1,d2)if a['korean']!=b['korean']]
assert diffs=={'JUNDOC1A.DAT':[],'JUNDOC1B.DAT':list(range(5))}
held=rows['JUNDOC1A.DAT',12];assert not held['original_references']
held_proposal=' 사장 호감도 {NUM}!   '
assert tokens(held['japanese'])==tokens(held_proposal)and held_proposal.startswith(' ')and held_proposal.endswith('   ')
held_export={'field':'JUNDOC1A.DAT','discs':[1,2,3],'string_id':12,'japanese':held['japanese'],'japanese_hex':held['japanese_hex'],'text':'','proposal':held_proposal,'status':'unreferenced_held','apply':False,'reason':'세 디스크 직접 참조 없음. NUM와 원작 머리1칸·끝3칸 보존한 검토 후보.'}
intro=(workspace/'events-batch-62-intro.md').read_text(encoding='utf-8').rstrip()
appendix='## 미참조 후보 · 적용 보류\n\nA/12 `'+held['japanese']+'` → `'+held_proposal+'`. 세 디스크에서 직접 호출을 확인하지 못했다. 적용용 text는 빈 값이다.\n'
outro=f"""## 확인 기록과 남은 사항

두 맵45슬롯의 일본어·현재를 읽고 직접 참조 **44개**를 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK0개, 획득3개다. 미참조 A/12는 보류하며 작성률에 넣지 않는다. 원작·참조·바이트는 세 디스크가 같고, 후기 B의 현재만1번과2·3번에 차이가 있어 정상2번을 표에 썼다. 미해석 글리프0개가 현재 내용의 정상 여부를 보증하지 않음도 기록했다.

버튼4개·방향 색·이름 삽입·페이지·원작 줄/들여쓰기·늘임·숫자·HP와 보상 문구를 확인했다. 현재 창과 글꼴에 따른 경계 확인 후보는 {len(warns)}곳이다. 실제 출력과 대사 연출은 미검수다. 원본 항구 스크립트에는 BATTLE/MGAME 직접 호출이 없으며 전투 문구 수는 추가하지 않았다.

필드 고유 ID는 **4,400 /13,118개,33.54%**, 누적 필드 행 집계는4,411개다. 전투469개·튜토리얼360개는 그대로다. 획득 알림은125개에3개를 더해128개다. 다음은 운반선 안의 일행과 세피로스의 흔적을 읽고 번역한다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+appendix+'\n'+outro
(workspace/'events-batch-62-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-62-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-62-held.json').write_text(json.dumps([held_export],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':44,'maps':2,'read_slots':45,'held':1,'held_ids':[['JUNDOC1A.DAT',12]],'ask':0,'acquisition':3,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed','source_strings_bytes_refs_three_discs':'identical','current_D2_D3':'identical','current_D1_vs_D2_ids':diffs,'current_basis_disc':{'JUNDOC1A.DAT':1,'JUNDOC1B.DAT':2},'unmapped_current_glyphs':0,'linked_raw_japanese_hex_pairs':[['JUNDOC1A/10','JUNIN1A/55'],['JUNDOC1A/11','JUNIN1A/56'],['JUNDOC1A/26','JUNONR2/12']],'rejected_raw_body_candidates':'上出来だ candidates are Cloud in different events; not Rufus equivalents','unverified_official_same_item_KR':['フォースイーター','銀縁メガネ'],'battle_call_found':False}
(workspace/'events-batch-62-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns))
for row in warns:print(row)
