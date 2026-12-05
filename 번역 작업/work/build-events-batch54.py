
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
data={n:rs for n,rs in data.items() if n == "JUNPB_2.DAT"}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-54.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'JUNPB_2.DAT':'고수의 집 · 복습과 마테리아 강의'}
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
    punctuation=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·+→]',re.sub(r"\{[^{}]*\}","",t).replace("、",",").replace("。",".").replace("・","·"))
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







expected={(name,r['string_id'])for name,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==36 and stats['ask']==5
ko=lambda i:rows['JUNPB_2.DAT',i]['korean'] if plans['JUNPB_2.DAT',i][0]=='@'else plans['JUNPB_2.DAT',i][0].replace('↵','\n')
assert ko(37)=='『적의 기술』 마테리아를 손에 넣었다!'
assert ko(38)=='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'
assert all(x in ko(5)for x in ['【액티브】','【웨이트】','【추천】'])
assert '200개에' in ko(32)and '장착한 개수를 더한 만큼' in ko(32)
for i,gaps in [(13,[1,4,2,1,2,1,1,4,1,2]),(16,[2]*9)]:
 text=ko(i)
 found=[len(re.search(r'\{WHITE\}( +)',line)[1])for line in text.split('\n')]
 assert found==gaps,(i,found)
source=next(iter(data.values()))
assert all(not r['unmapped_korean_glyphs']for r in source)
for num in [2,3]:
 other=json.loads((workspace/f'events-extraction-junon-bars-disc{num}.json').read_text(encoding='utf-8'))['JUNPB_2.DAT']
 for a,b in zip(source,other,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references','korean','patched_hex']:assert a[k]==b[k],(num,a['string_id'],k)
held={}
for line in(workspace/'events-batch-54-held.txt').read_text(encoding='utf-8').splitlines():
 if line and not line.startswith('['):
  i,proposal,reason,check=line.split('|');i=int(i);held[i]=[proposal.replace('↵','\n'),reason,check]
assert set(held)=={4,11,23}
held_lines=[]
for i,(proposal,reason,check)in held.items():
 r=rows['JUNPB_2.DAT',i];assert not r['original_references'] and r['korean'].strip()==''
 assert tokens(r['japanese'])==tokens(proposal),(i,'held controls')
 assert punctuation(r['japanese'])==punctuation(proposal),(i,'held punctuation')
 held_lines.append('| '+' | '.join([f'JUNPB_2.DAT /{i}',code(r['japanese']),code(r['korean'])if r['korean']else'—',code(proposal),reason+' '+check])+' |')
intro=(workspace/'events-batch-54-intro.md').read_text(encoding='utf-8').rstrip()
outro=(workspace/'events-batch-54-outro.md').read_text(encoding='utf-8').rstrip().format(count=len(plans),edit=stats['edit'],ask=stats['ask'],width=len(warns))
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+outro+'\n'+'\n'.join(held_lines)+'\n'
(workspace/'events-batch-54-review.md').write_text(result,encoding='utf-8')
exports=[]
for(n,i),columns in plans.items():
 r=rows[n,i];q={'field':n,'string_id':i,'discs':[1,2,3],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'text':ko(i),'reason':columns[1],'checks':columns[2:]}
 if i==13:q.update(text='',proposal=ko(i),status='held_original_mechanics_conflict',alternative_fury_clause='리미트 게이지 증가량 2배, 명중률 감소.',apply=False)
 else:q.update(status='draft',apply=False)
 exports.append(q)
for i,(proposal,reason,check)in held.items():exports.append({'field':'JUNPB_2.DAT','string_id':i,'text':'','proposal':proposal,'status':'held_no_direct_reference','apply':False,'reason':reason,'checks':[check]})
(workspace/'junon-tutorial-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':36,'maps':1,'read_slots':39,'unread_slots':[],'held_referenced':[13],'held_unreferenced':[4,11,23],'ask_calls':5,'ask_unique_ids':[3,19,26,34],'choice_counts':[9,11,6,3],'acquisition':1,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_wave_english_math_checks':'passed','state_column_spaces':[1,4,2,1,2,1,1,4,1,2],'element_column_spaces':[2]*9,'source_and_current_all_three_discs':'identical','unmapped_current_glyphs':0,'full_raw_exact_modern_matches':sum(bool(r.get('exact_body_candidates'))for r in source),'interpretation_flags':['Cloud lecturing boast and split-personality metajoke not medical diagnosis','materia capacity200unequipped plusworn;ecology rationale not objective storage law','fury damage double sourcephrase held, correction is text emendation','unreferenced experience retention not asserted actual PS1 mechanic','advanced hall/mystify/All/AddedEffect same-item officialKO still provisional']}
(workspace/'events-batch-54-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'ASK',stats['ask'],'HELD',13,sorted(held))
for row in warns:print(row)
