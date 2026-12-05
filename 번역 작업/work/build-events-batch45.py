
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
data=json.loads((workspace/"events-extraction-lower-junon-45-review.json").read_text(encoding="utf-8"))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-45.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'JUMIN.DAT':'할머니 집의 휴식과 기억','UJUNON1.DAT':'언더 주논의 마을과 주민','UJUN_W.DAT':'무기 상인'}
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
    punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/]',re.sub(r"\{[^{}]*\}","",t).replace("、",",").replace("。","."))
    assert punctuation(jp)==punctuation(ko),(name,sid,punctuation(jp),punctuation(ko))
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
    assert ko != ""
    format_cell=lambda t:code(t) if t else "—"
    out[-1][1].append("| "+" | ".join([f"**{sid}** · {location}",format_cell(jp),format_cell(prev),format_cell(ko),note,control])+" |")
    stats["keep" if ko==prev else "edit"]+=1






expected={(name,r['string_id']) for name,rs in data.items() for r in rs if r['original_references']}
assert set(plans)==expected,(expected-set(plans),set(plans)-expected)
assert len(plans)==107 and stats['ask']==4,stats
assert plans['JUMIN.DAT',1][0].split('↵')[-1]==plans['JUMIN.DAT',4][0].split('↵')[-2]
assert plans['UJUNON1.DAT',52][0].split('↵')[-1][1:-2] == plans['UJUNON1.DAT',53][0].split('↵')[-2][1:]+' '+plans['UJUNON1.DAT',53][0].split('↵')[-1][1:-3]
gray_ids=[17,20,22,24,26,28,30,32]
assert sum(plans['JUMIN.DAT',sid][0].count('{GRAY}') for sid in gray_ids)==16
previous={};area=None
for line in (workspace/'events-batch-44.txt').read_text(encoding='utf-8').splitlines():
    if line.startswith('['):area=line[1:-1]+'.DAT'
    elif line.strip():
        sid,*cols=line.split('|');previous[area,int(sid)]=cols[0]
assert plans['UJUNON1.DAT',69][0]==previous['PRISILA.DAT',18]
assert plans['UJUNON1.DAT',70][0]==previous['UJUNON2.DAT',31]
prevdata=json.loads((workspace/'events-extraction-lower-junon-disc1.json').read_text(encoding='utf-8'))
assert rows['UJUNON1.DAT',70]['japanese_hex']==next(r for r in prevdata['UJUNON2.DAT'] if r['string_id']==31)['japanese_hex']
heldout=['## 미참조 부록 · 적용 보류','','JUMIN/10은 직접 호출을 확인하지 못했다. 현재 한글은 공백이며 일반 진행 노출을 주장하지 않는다.','']
for line in (workspace/'events-batch-45-held.txt').read_text(encoding='utf-8').splitlines():
    if line.startswith('['):
        area=line[1:-1]+'.DAT';heldout+=['### '+area,'','| ID | 일본어 | 현재 한글 | 후보 | 근거·확인 |','|---|---|---|---|---|']
    elif line.strip():
        sid,proposal,note,check=line.split('|');r=rows[area,int(sid)];ko=proposal.replace('↵','\n');jp=r['japanese']
        assert not r['original_references'];assert tokens(jp)==tokens(ko);assert punctuation(jp)==punctuation(ko)
        heldout.append('| '+' | '.join([sid,code(jp),code(r['korean']) if r['korean'] else '—',code(ko),note+' '+check])+' |')
intro=(workspace/'events-batch-45-intro.md').read_text(encoding='utf-8').rstrip()
outro=(workspace/'events-batch-45-outro.md').read_text(encoding='utf-8').rstrip().format(count=len(plans),keep=stats['keep'],edit=stats['edit'],ask=stats['ask'],field=3933+len(plans),width=len(warns))
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines) for _,lines in out)+'\n\n'+'\n'.join(heldout)+'\n\n'+outro+'\n'
(workspace/'events-batch-45-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-45-checks.json').write_text(json.dumps({'count':len(plans),'ask':stats['ask'],'stats':dict(stats),'held':1,'width_warnings':warns,'control_punctuation_indent_checks':'passed','gray_original_tokens':16,'mixed_current_discs':'D1 firstvisit/inn/weapon;D2 UJUNON1 16/17,49–59,63–68'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(plans),dict(stats),'ASK',stats['ask'],'WIDTH',len(warns),'HELD',1)
for item in warns:print(item)
