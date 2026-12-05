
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
data=json.loads((workspace/"events-extraction-cargo-ship-disc1.json").read_text(encoding="utf-8"))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-63.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'SHIP_1.DAT':'변장한 일행과 갑판의 사람들','SHIP_2.DAT':'함교를 엿보는 바레트와 긴급 방송'}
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
    if (name,sid)==('SHIP_1.DAT',18):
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
    exports.append({'field':name,'discs':[1,2,3],'string_id':sid,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'status':'draft','apply':False})









expected={(name,r['string_id'])for name,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==46 and stats['ask']==4
for r in exports:
 assert not rows[r['field'],r['string_id']]['unmapped_korean_glyphs']
 if (r['field'],r['string_id'])==('SHIP_1.DAT',9):
  assert re.findall(r'\d+',r['japanese'])==['1','250']and re.findall(r'\d+',r['text'])==['250']and '한 병'in r['text']
  r['checks'].append('원문1本은 같은 수량 한 병으로 읽음. 가격250은 그대로.')
 else:assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])
lookup={(r['field'],r['string_id']):r for r in exports}
for a,b in [(6,7)]:
 x,y=lookup['SHIP_1.DAT',a]['text'],lookup['SHIP_1.DAT',b]['text'];assert x.split('」')[-1]==y.split('」')[-1]
assert lookup['SHIP_2.DAT',2]['text'].count('으하')==4 and lookup['SHIP_2.DAT',2]['text'].count('으그그극')==2
x=lookup['SHIP_2.DAT',4]['text'].split('{NEW}');assert x[0].splitlines()[1:]==x[1].removeprefix(chr(10)).splitlines()[1:]
prior=json.loads((workspace/'events-extraction-upper-junon-disc1.json').read_text(encoding='utf-8'))
assert rows['SHIP_1.DAT',37]['japanese_hex']==prior['JUNIN1.DAT'][8]['japanese_hex']
r=lookup['SHIP_1.DAT',37];assert not rows['SHIP_1.DAT',37]['patched_references'];r['status']='draft_source_only_current_call_removed';r['integration_note']='현재 슬롯00·호출부재. 초안은원작번역이며현재즉시적용/호출복원확정안아님.'
diffs={}
for n,rs in data.items():
 d2=json.loads((workspace/'events-extraction-cargo-ship-disc2.json').read_text(encoding='utf-8'))[n]
 d3=json.loads((workspace/'events-extraction-cargo-ship-disc3.json').read_text(encoding='utf-8'))[n]
 for a,b,c in zip(rs,d2,d3,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean']and b['patched_hex']==c['patched_hex']
 diffs[n]=[a['string_id']for a,b in zip(rs,d2)if a['korean']!=b['korean']]
assert sum(map(len,diffs.values()))==36
intro=(workspace/'events-batch-63-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

원문46개와1번 현재46개를 모두 읽어 **46개 직접 참조 ID**의 초안을 작성했다. 수정{stats['edit']}개·유지{stats['keep']}개, ASK4회다. 미참조 후보는 없다. 저장 안내37의 현재 호출 제거는 원작 번역과 적용 검토를 구별해 표시했다. 유피·에어리스 이름이 없는 줄의 화자는 확정하지 않았고 새 이름표도 넣지 않았다.

원문·바이트·참조는 세 디스크가 같고 현재36개는1번과2·3번이 다르다.2·3번끼리는 같다. 원래 영어·단위·가격·모든 제어·반복 대사·공백·문장부호를 확인했다. 원작1本의 한 병 표기와 공식 지명의 중점 차이는 명시했다. 현재 창과 글꼴 기준 경계 확인 후보는 {len(warns)}곳이다. 실제 출력·연출·선택지 커서·농담 전달은 구동 검수 사항이다.

필드 고유 ID는 **4,446 /13,118개,33.89%**, 누적 필드 행 집계는4,457개다. 전투469개·튜토리얼360개·획득128개는 그대로다. 다음은 SHPIN_2의 멀미와 선창, SHPIN_3의 세피로스와 제노바 장면 및 실제 전투 문구를 읽는다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+outro
(workspace/'events-batch-63-review.md').write_text(result,encoding='utf-8')
(workspace/'events-batch-63-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':46,'maps':2,'read_slots':46,'held':0,'source_only_current_call_removed':[['SHIP_1.DAT',37]],'ask':stats['ask'],'acquisition':0,'stats':dict(stats),'width_warnings':warns,'control_punctuation_indent_checks':'passed with documented proper-name punctuation change','source_strings_bytes_refs_three_discs':'identical','current_D2_D3':'identical','current_D1_vs_D2_ids':diffs,'current_basis_disc':1,'unmapped_current_glyphs':0,'native_number_word_rendering':[['SHIP_1/9','1本','한 병']],'pun_adaptations':[['SHIP_1/10','mast/must','돛대/필수품 풀이형'],['SHIP_1/11','ship/疾風怒涛','배/배로 + 몰아치다']],'speaker_unconfirmed_unlabelled':['SHIP_1/14','SHIP_1/18','SHIP_1/25','SHIP_2/4'],'raw_savepoint_hex_link':['SHIP_1/37','JUNIN1/8'],'native_calls_preserved':'original controls only; no ROM applied'}
(workspace/'events-batch-63-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns))
for row in warns:print(row)
