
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
data=json.loads((workspace/"events-extraction-junon-city-disc1.json").read_text(encoding="utf-8"))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-50.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'JUNON.DAT': '알 주논 지도명', 'JUNONR3.DAT': '알 주논 연결부', 'JUNONL1.DAT': '엘 주논의 스키프 택시', 'JUNONL2.DAT': '도크와 리프트 안내', 'JUNONL3.DAT': '엘 주논 연결부', 'JUNELE1.DAT': '엘리베이터 안내원과 병사들', 'JUNELE2.DAT': '엘리베이터 지도명', 'JUN_A.DAT': '자신을 전직 솔저라 소개하는 상인', 'JUN_I1.DAT': '도구점의 여주인', 'JUN_I2.DAT': '잡화점의 직원들과 빚', 'JUN_M.DAT': '마테리아점', 'JUN_W.DAT': '헤이 요를 외치는 무기점', 'JUN_WA.DAT': '품목 수를 자랑하는 무기점', 'JUNINN.DAT': '변두리 싸구려 여관'}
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
assert set(plans)==expected,(expected-set(plans),set(plans)-expected)
assert len(plans)==62 and stats['ask']==5,stats
ko=lambda n,s:rows[n,s]['korean'] if plans[n,s][0]=='@' else plans[n,s][0].replace('↵','\n')
assert ko('JUN_A.DAT',1).split('\n')[0]==ko('JUN_A.DAT',2).split('\n')[0]
assert ko('JUNELE1.DAT',0)==ko('JUNELE2.DAT',0)
assert all(ko('JUNINN.DAT',s).split('\n')[-1]=='    볼일 없어' for s in (1,2,7))
assert '볼일 없' in ko('JUNINN.DAT',4)
old=json.loads((workspace/'events-extraction-upper-junon-disc1.json').read_text(encoding='utf-8'))
oldsave=next(r for r in old['JUNIN1.DAT'] if r['string_id']==8)
assert rows['JUNINN.DAT',8]['japanese_hex']==oldsave['japanese_hex']
assert plans['JUNINN.DAT',8][0] in (workspace/'events-batch-48.txt').read_text(encoding='utf-8')
assert rows['JUN_I2.DAT',3]['japanese'].count('♥')==ko('JUN_I2.DAT',3).count('♥')==1
assert all(ko('JUN_W.DAT',s).split('\n')[0]=='「헤이! 요!' for s in (2,3,4))
differences={}
for n,rs in data.items():
 other2=json.loads((workspace/'events-extraction-junon-city-disc2.json').read_text(encoding='utf-8'))[n]
 other3=json.loads((workspace/'events-extraction-junon-city-disc3.json').read_text(encoding='utf-8'))[n]
 diff=[]
 for a,b,c in zip(rs,other2,other3,strict=True):
  for key in ('string_id','japanese','japanese_hex','original_references'):assert a[key]==b[key]==c[key],(n,a['string_id'],key)
  assert b['korean']==c['korean'] and b['patched_hex']==c['patched_hex']
  if a['korean']!=b['korean']:diff.append(a['string_id'])
 differences[n]=diff
assert sum(map(len,differences.values()))==1 and differences['JUNONL2.DAT']==[2]
intro=(workspace/'events-batch-50-intro.md').read_text(encoding='utf-8').rstrip()
outro=(workspace/'events-batch-50-outro.md').read_text(encoding='utf-8').rstrip().format(count=len(plans),keep=stats['keep'],edit=stats['edit'],ask=stats['ask'],field=4210+len(plans),width=len(warns))
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines) for _,lines in out)+'\n\n'+outro+'\n'
(workspace/'events-batch-50-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-50-checks.json').write_text(json.dumps({'count':len(plans),'maps':len(data),'ask':stats['ask'],'stats':dict(stats),'held':0,'width_warnings':warns,'control_punctuation_indent_wave_heart_checks':'passed','source_strings_bytes_refs_three_discs':'identical','current_D2_D3':'identical','current_D1_vs_D2_ids':differences,'current_basis_disc':1,'heart_D9':1,'pending_battle_formation':763,'pending_battle_call':'JUNELE1/0x07c1 70 00 fb 02','interpretation_flags':['JUN_I1/3まけないlose/discountpun provisional','JUN_A2costume cause/modelnotvisuallyconfirmed','JUN_I2/11woman5 notassumedsamepersonasJUN_A','skifftaxi/docks officialrelatedworkKOunverified']},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(plans),'MAPS',len(data),dict(stats),'WIDTH',len(warns),'HEART',1,'PENDING BATTLE',763)
for item in warns:print(item)
