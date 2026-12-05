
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
data=json.loads((workspace/"events-extraction-gold-battle-square-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in ["COLOIN1.DAT","COLOIN2.DAT","COLOSS.DAT"]}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-81.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'COLOIN1.DAT':'투기장 이용객·접수·경품표와 후기 대화','COLOIN2.DAT':'총상의 증언과 디오의 체포 명령','COLOSS.DAT':'사건 발견·관람객과 도전 보상'}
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
    compared_jp=jp
    punctuation_exceptions={('COLOIN1.DAT',9),('COLOIN1.DAT',75)}
    assert (name,sid) in punctuation_exceptions or punctuation(compared_jp)==punctuation(ko),(name,sid,punctuation(compared_jp),punctuation(ko))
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
        assert original_indent==translated_indent,(name,sid,original_indent,translated_indent)
        if name=='COLOIN1.DAT'and sid in [45,46,47]:
            # FIXED is a zero-width prefix; the original price choices use two spaces.
            assert all(len(q.removeprefix('{FIXED}'))-len(q.removeprefix('{FIXED}').lstrip(' '))>=2 for q in original[-lines:]),(name,sid)
        else:
            assert all(n>=3 for n in original_indent),(name,sid,original_indent)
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














expected={(n,r['string_id'])for n,rs in data.items()for r in rs if r['original_references']}
assert set(plans)==expected and len(plans)==118 and stats['ask']==14
numeric_exceptions={('COLOIN1.DAT',1),('COLOIN1.DAT',9),('COLOIN1.DAT',10),('COLOIN1.DAT',22),('COLOIN1.DAT',23),('COLOSS.DAT',14)}
assert all((r['field'],r['string_id'])in numeric_exceptions or re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={(r['field'],r['string_id']):r for r in exports}
previous={(r['field'],r['string_id']):r for r in json.loads((workspace/'events-batch-80-proposals.json').read_text(encoding='utf-8'))}
pairs=[(('COLOIN1.DAT',75+i),('GLDST.DAT',13+i))for i in range(4)]+[(('COLOSS.DAT',15+i),('GAMES.DAT',32+i))for i in range(3)]+[(('COLOIN2.DAT',15),('GAMES.DAT',31)),(('COLOIN1.DAT',34),('GLDST.DAT',40))]
for a,b in pairs:
 assert all(lookup[a][k]==previous[b][k]for k in ['japanese','japanese_hex','text']),(a,b)
assert lookup['COLOIN1.DAT',26]['japanese'].split('」')[0]==lookup['COLOIN1.DAT',27]['japanese'].split('」')[0]
assert lookup['COLOIN1.DAT',26]['text'].split('」')[0]==lookup['COLOIN1.DAT',27]['text'].split('」')[0]
assert all(lookup['COLOIN1.DAT',0][k]==lookup['COLOIN2.DAT',16][k]for k in ['japanese','japanese_hex','text'])
for sid in [45,46,47]:
 a,b=lookup['COLOIN1.DAT',sid]['japanese'],lookup['COLOIN1.DAT',sid]['text']
 assert re.findall(r' {2,}',a)==re.findall(r' {2,}',b)
assert lookup['COLOIN1.DAT',17]['text'].split('\n')[-1]==lookup['COLOIN1.DAT',18]['text'].split('\n')[-1]
assert '발차기'in lookup['COLOIN1.DAT',21]['text'] and '인생은 도박'in lookup['COLOIN1.DAT',73]['text']
acquisition=sum(bool(re.search('手に[い入]れた!',r['japanese']))for r in exports);assert acquisition==20
variants=[];diffs={}
for n,rs in data.items():
 ds=[json.loads((workspace/f'events-extraction-gold-battle-square-disc{d}.json').read_text(encoding='utf-8'))[n]for d in [1,2,3]]
 for a,b,c in zip(*ds,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  key=n,a['string_id']
  if key in lookup:
   lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
   lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
   if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(ds[0],ds[1])if a['korean']!=b['korean']],'D2_vs_D3':[b['string_id']for b,c in zip(ds[1],ds[2])if b['korean']!=c['korean']]}
assert all(not v['D2_vs_D3']for v in diffs.values()) and len(variants)==17
held=[]
for n,rs in data.items():
 for r in rs:
  if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current_basis_disc':1,'current':r['korean'],'status':'held_no_direct_mes_ask_reference','text':'','apply':False,'reason':'원문·현재 읽음. 직접 MES/ASK 참조 검출 없음. 이름 입력 표지·간판 표지·시험문구 등을 실제 대사로 활성화하지 않음. 단순 무참조만으로 게임 기능 자체가 없다고 단정하지 않음.'})
assert len(held)==3
for r in held:
 r['current_by_disc']={str(d):next(x['korean']for x in json.loads((workspace/f'events-extraction-gold-battle-square-disc{d}.json').read_text(encoding='utf-8'))[r['field']]if x['string_id']==r['string_id'])for d in [1,2,3]}

varianttable=['## 현재 한글의 디스크별 차이','','본문은1번 기준. 직접 참조의 판별 변이17개와 보류 변이1개를 모두 읽고 아래에 보존한다.2·3번은 서로 같다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
for r in held:
 if len(set(r['current_by_disc'].values()))>1:
  varianttable.append('| '+r['field']+'/'+str(r['string_id'])+' (보류) | '+' | '.join(code(r['current_by_disc'][str(d)])for d in [1,2,3])+' |')
intro=(workspace/'events-batch-81-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

3개 맵121슬롯의 일본어·현재1번 전문과2·3번 변이18개를 읽었다. 직접 참조118개를 검토해 수정{stats['edit']}개·유지{stats['keep']}개로 작성했고 무참조3개는 보류했다. 직접 참조 변이는17개이며 보류 COLOSS/1의 당당/당당당도 따로 읽어 보존했다. 원본 JP·바이트·참조·전체 이벤트는3판 동일하다. ASK 호출14곳·선택 문자열11개와 제어·이름·줄·페이지·들여쓰기·끝 공백·원래 영어를 대조했다. 가격표3개의 여러 칸 정렬 공백과 숫자를 보존했다. 부호 조정2곳·수량 한글 표기6곳의 근거를 명시했다.80번과 원문·바이트·제안이 같은9쌍 및 같은 지도명1쌍을 확인했다.

手にいれた 계열 획득20개는 사용자 지정 손에 넣었다!를 사용하고 원작의 느낌표가2개면2개를 유지했다. もらった의 받았다와 구별한다. 추정 창 경계는{len(warns)}곳이며, 원작 고정 폭 상품표의 실제 가격 열과 공식 문구가 포함된 행의 표시도 사용자가 확인해야 한다. 폭에 맞추기 위한 축약안은 확정하지 않았다.

필드 고유 ID는5,478/13,118개,41.76%다. 기존 누적5,489개·출력별 표시행5,494개와 구별한다. 전투565개·튜토리얼360개는 변동 없고 手にいれた 계열 획득 검토는171개다. 다음은 코렐 프리즌과 다인·초코보 경주, 남은 골드 소서 시설의 대사와 선택지다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+outro
(workspace/'events-batch-81-review.md').write_text(result,encoding='utf-8')
pending_sids={45,46,47,52,54,56,58,61,62,63,64,65,66,67,69,71,72,73,74}
for r in exports:
 if r['field']=='COLOIN1.DAT'and r['string_id']in pending_sids or r['field']=='COLOSS.DAT'and r['string_id']==23:
  r['status']='draft_needs_official_term_confirmation'
  r['checks'].append('동일 대상 관련 정식 발매작의 한국어 직접 근거 미확보인 이름을 포함. 잠정 표기이며 자동 확정하지 않음.')
(workspace/'events-batch-81-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-81-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':118,'maps':3,'extracted_slots':121,'held':3,'ask_calls':stats['ask'],'ask_strings':11,'acquisition':acquisition,'stats':dict(stats),'width_warnings':warns,'controls_indent_original_latin_checks':'passed','fixed_price_table_multi_spaces':'preserved all3tables','punctuation_exceptions':sorted(punctuation_exceptions),'numeric_semantic_exceptions':sorted(numeric_exceptions),'source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_all_variants':18,'current_direct_variants':len(variants),'current_held_variants':1,'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'modern_same_event_full_exact_verified':0,'reused_source_hex_text_pairs_with80':len(pairs),'same_map_label_pair':1,'battle_rows_new':0,'no_rom_build_or_execution':True}
assert len(variants)==17
(workspace/'events-batch-81-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD3','DIRECTVARIANTS',len(variants),'HAND_ACQUISITION',acquisition)
for row in warns:print(row)
