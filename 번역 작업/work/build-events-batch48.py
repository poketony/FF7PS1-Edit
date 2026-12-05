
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
data=json.loads((workspace/"events-extraction-upper-junon-disc1.json").read_text(encoding="utf-8"))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-48.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'JUNIN1.DAT':'공항 통로 · 첫 방문과 후기 병사의 반응','JUNIN1A.DAT':'대기실 · 제복과 환영·환송 훈련'}
stats=Counter()
warns=[]
out=[]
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
    punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:]',re.sub(r"\{[^{}]*\}","",t).replace("、",",").replace("。","."))
    assert punctuation(jp)==punctuation(ko),(name,sid,punctuation(jp),punctuation(ko))
    assert jp.count("〜")==ko.count("〜"),(name,sid,"wave")
    assert [len(s)-len(s.lstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.lstrip(" ")) for s in ko.split("\n")],(name,sid,"indent")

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
    assert ko or (jp=="" and prev==""),(name,sid,"unexpected empty proposal")
    format_cell=lambda t:code(t) if t else "∅ (정상 빈 문자열)"
    out[-1][1].append("| "+" | ".join([f"**{sid}** · {location}",format_cell(jp),format_cell(prev),format_cell(ko),note,control])+" |")
    stats["keep" if ko==prev else "edit"]+=1







expected={(name,r['string_id']) for name,rs in data.items() for r in rs if r['original_references']}
assert set(plans)==expected,(expected-set(plans),set(plans)-expected)
assert len(plans)==88 and stats['ask']==3,stats
proposal=lambda n,s:rows[n,s]['korean'] if plans[n,s][0]=='@' else plans[n,s][0].replace('↵','\n')
assert proposal('JUNIN1A.DAT',30)=='' and rows['JUNIN1A.DAT',30]['japanese_hex']==''
assert rows['JUNIN1A.DAT',30]['original_references'][0]['script_offset']=='0x0725'
old=json.loads((workspace/'events-extraction-condor-disc1.json').read_text(encoding='utf-8')) if (workspace/'events-extraction-condor-disc1.json').exists() else None
if old:
    oldsave=next(r for r in old['CONVIL_1.DAT'] if r['string_id']==2)
    assert rows['JUNIN1.DAT',8]['japanese_hex']==oldsave['japanese_hex']
prior=(workspace/'events-batch-41.txt').read_text(encoding='utf-8')
assert '【세이브 포인트】↵메뉴를 열고{PURPLE}「세이브」{WHITE}를 선택하면↵게임 상태를 저장할 수 있습니다.' in prior
assert plans['JUNIN1A.DAT',33][0].split('↵')[1]==plans['JUNIN1A.DAT',50][0].split('↵')[1]
assert [s.rstrip('!') for s in plans['JUNIN1A.DAT',31][0].split('↵')[1:]]==[s.rstrip('!') for s in plans['JUNIN1A.DAT',48][0].split('↵')[1:]]
heldout=['## 미참조 5개 후보 · 적용 보류','','| ID | 일본어 | 현재 한글 | 후보 | 근거·확인 |','|---|---|---|---|---|']
held={}
for line in (workspace/'events-batch-48-held.txt').read_text(encoding='utf-8').splitlines():
    if line.startswith('['):area=line[1:-1]+'.DAT'
    elif line.strip():
        sid,proposal0,note,check=line.split('|'); sid=int(sid); r=rows[area,sid]; ko=proposal0.replace('↵','\n')
        assert not r['original_references']
        assert tokens(r['japanese'])==tokens(ko),(area,sid,'held control')
        assert punctuation(r['japanese'])==punctuation(ko),(area,sid,'held punctuation')
        assert r['japanese'].count('〜')==ko.count('〜'),(area,sid,'held wave')
        assert [len(s)-len(s.lstrip(' ')) for s in r['japanese'].split('\n')]==[len(s)-len(s.lstrip(' ')) for s in ko.split('\n')],(area,sid,'held indent')
        held[area,sid]=ko
        heldout.append('| '+' | '.join([area+'/'+str(sid),code(r['japanese']),code(r['korean']) if r['korean'] else '—',code(ko),note+' '+check])+' |')
assert len(held)==5
for sid,word in {51:'동그라미',52:'세모',53:'네모',54:'엑스'}.items():
    assert word in proposal('JUNIN1A.DAT',sid) and word in proposal('JUNIN1A.DAT',71) and word in held['JUNIN1A.DAT',69]
assert '좌향좌/우향우' in proposal('JUNIN1A.DAT',72) and '좌향좌/우향우' in held['JUNIN1A.DAT',69]
for disc in (2,3):
    other=json.loads((workspace/f'events-extraction-upper-junon-disc{disc}.json').read_text(encoding='utf-8'))
    for n,rs in data.items():
        for a,b in zip(rs,other[n],strict=True):
            for key in ('string_id','japanese','korean','japanese_hex','patched_hex','original_references'):
                assert a[key]==b[key],(disc,n,a['string_id'],key)
intro=(workspace/'events-batch-48-intro.md').read_text(encoding='utf-8').rstrip()
outro=(workspace/'events-batch-48-outro.md').read_text(encoding='utf-8').rstrip().format(count=len(plans),keep=stats['keep'],edit=stats['edit'],ask=stats['ask'],field=4057+len(plans),width=len(warns))
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines) for _,lines in out)+'\n\n'+'\n'.join(heldout)+'\n\n'+outro+'\n'
(workspace/'events-batch-48-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-48-checks.json').write_text(json.dumps({'count':len(plans),'nonempty':87,'valid_empty':1,'ask':stats['ask'],'stats':dict(stats),'held':5,'width_warnings':warns,'control_punctuation_indent_wave_checks':'passed','source_current_bytes_and_refs_three_discs':'identical','current_basis_disc':1,'empty_30':'original FF only at0x1ccb; MES0x0725; preserved empty','modern_C2210_rows_read_this_batch':193,'lyrics_official_korean':'not verified'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(plans),dict(stats),'WIDTH',len(warns),'HELD',len(held),'EMPTY',1)
for item in warns:print(item)
