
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
data=json.loads((workspace/"events-extraction-junon-bars-disc1.json").read_text(encoding="utf-8"))
data={n:rs for n,rs in data.items() if n in {"JUNPB_1.DAT","JUNPB_3.DAT"}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-53.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'JUNPB_1.DAT':'신라 회원제 BAR와 세 턱스','JUNPB_3.DAT':'루드의 모임과 남아 있는 취객'}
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







expected={(name,r['string_id']) for name,rs in data.items() for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==20 and stats['ask']==0
ko=lambda n,s:rows[n,s]['korean'] if plans[n,s][0]=='@' else plans[n,s][0].replace('↵','\n')
assert '그게 우리의 규칙이다' in ko('JUNPB_3.DAT',6)
assert ko('JUNPB_3.DAT',7)=='「미역……\n 미역……」'
assert all('술에 절어 있지' in ko('JUNPB_3.DAT',s)for s in (1,9))
assert ko('JUNPB_1.DAT',5).split('\n')[0]==ko('JUNPB_1.DAT',9).split('\n')[0]=='「미안해요.'
assert sum(ko(n,i).count('BAR')for n,i in plans)==2
assert not any(r['unmapped_korean_glyphs']for rs in data.values()for r in rs)
differences={}
for n,rs in data.items():
 other2=json.loads((workspace/'events-extraction-junon-bars-disc2.json').read_text(encoding='utf-8'))[n]
 other3=json.loads((workspace/'events-extraction-junon-bars-disc3.json').read_text(encoding='utf-8'))[n]
 diff=[]
 for a,b,c in zip(rs,other2,other3,strict=True):
  for key in ('string_id','japanese','japanese_hex','original_references'):assert a[key]==b[key]==c[key],(n,a['string_id'],key)
  assert b['korean']==c['korean'] and b['patched_hex']==c['patched_hex']
  if a['korean']!=b['korean']:diff.append(a['string_id'])
 differences[n]=diff
assert differences=={'JUNPB_1.DAT':[0,3],'JUNPB_3.DAT':[]},differences
intro=(workspace/'events-batch-53-intro.md').read_text(encoding='utf-8').rstrip()
outro=(workspace/'events-batch-53-outro.md').read_text(encoding='utf-8').rstrip().format(count=len(plans),keep=stats['keep'],edit=stats['edit'],width=len(warns))
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines) for _,lines in out)+'\n\n'+outro+'\n'
(workspace/'events-batch-53-review.md').write_text(result,encoding='utf-8')
checks={'count':20,'maps':2,'read_slots':21,'held':1,'held_ids':[['JUNPB_3.DAT',4]],'ask':0,'original_BAR':2,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed','source_strings_bytes_refs_three_discs':'identical','current_D2_D3':'identical','current_D1_vs_D2_ids':differences,'current_basis_disc':1,'unmapped_current_glyphs':0,'full_raw_exact_modern_matches':sum(bool(r.get('exact_body_candidates')) for rs in data.values()for r in rs),'interpretation_flags':['Rude same club rule official KR adopted manually; オレ/俺 differs, no full raw exact claim','マスク reference interpreted as helmet with modern scene; original visual confirmation pending','わかめ translated seaweed; no assertion of clinical hair growth','distinct two bar owners and closures retained']}
(workspace/'events-batch-53-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns))
for row in warns:print(row)
