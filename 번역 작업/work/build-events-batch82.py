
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
data=json.loads((workspace/"events-extraction-corel-prison-disc1.json").read_text(encoding="utf-8"))

data={n:rs for n,rs in data.items()if n in ['JAIL1.DAT', 'JAIL2.DAT', 'JAIL3.DAT', 'JAIL4.DAT', 'JAILIN1.DAT', 'JAILIN2.DAT', 'JAILIN3.DAT', 'JAILIN4.DAT', 'JAILPB.DAT']}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-82.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'JAIL1.DAT':'감옥 도착과 바레트의 고립','JAIL2.DAT':'감옥의 주민·거짓말과 참가 허가','JAIL3.DAT':'사막의 방향과 보스의 상태','JAIL4.DAT':'감옥 지도명','JAILIN1.DAT':'지하실','JAILIN2.DAT':'바레트의 과거와 동료들의 선택','JAILIN3.DAT':'잠깐의 휴식','JAILIN4.DAT':'코츠의 규칙과 에스트','JAILPB.DAT':'프리즌 펍'}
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
    punctuation_exceptions={('JAIL1.DAT',12),('JAIL2.DAT',7)}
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
    if name=='JAIL2.DAT'and sid==4:
        checks.append('원작 창200×57/현재 창100×25. 원작3줄 안내를 복원했으므로 창 크기·줄 넘김·표시 방식 검수 필요. 문구를 폭에 맞춰 축약하지 않음.')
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
assert set(plans)==expected and len(plans)==139 and stats['ask']==3
numeric_exceptions={('JAIL2.DAT',3),('JAILIN2.DAT',12),('JAILIN2.DAT',17),('JAILIN2.DAT',22),('JAILIN4.DAT',26)}
assert all((r['field'],r['string_id'])in numeric_exceptions or re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text'])for r in exports)
lookup={(r['field'],r['string_id']):r for r in exports}
for key in ['japanese','japanese_hex','text']:
 assert lookup['JAIL2.DAT',12][key]==lookup['JAILIN1.DAT',1][key]
 assert len({lookup[m,0][key]for m in ['JAIL1.DAT','JAIL2.DAT','JAIL3.DAT','JAIL4.DAT']})==1
for a,b in [(17,18),(19,20),(21,22)]:
 x,y=lookup['JAIL2.DAT',a],lookup['JAIL2.DAT',b]
 assert bytes.fromhex(x['japanese_hex']).endswith(bytes.fromhex(y['japanese_hex'])[1:])
 assert '「'+x['text'].rsplit('\n',1)[-1].lstrip(' ')==y['text']
assert re.findall('ー{2,}',lookup['JAILIN4.DAT',25]['japanese'])==re.findall('ー{2,}',lookup['JAILIN4.DAT',25]['text'])==['ーー']
assert '{BARRET}' not in lookup['JAILIN2.DAT',19]['text'] and '다인 씨'not in lookup['JAILIN2.DAT',19]['text']
assert '다인 씨' in lookup['JAILIN2.DAT',30]['text']
assert '안 되겠군'in lookup['JAILIN2.DAT',23]['text'] and '돈도 안 되는데'in lookup['JAILIN2.DAT',34]['text']
assert all('에스트'in r['text'] for r in exports if r['field']=='JAILIN4.DAT'and'エスト'in r['japanese'])
previous={(r['field'],r['string_id']):r for r in json.loads((workspace/'events-batch-80-proposals.json').read_text(encoding='utf-8'))}
a=lookup['JAIL2.DAT',4]['text'];b=previous['GLDST.DAT',37]['text']
assert a==b.split('……')[0]+'.'
acquisition=sum(bool(re.search('手に[い入]れた!',r['japanese']))for r in exports);assert acquisition==0
variants=[];diffs={}
for n,rs in data.items():
 ds=[json.loads((workspace/f'events-extraction-corel-prison-disc{d}.json').read_text(encoding='utf-8'))[n]for d in [1,2,3]]
 for a,b,c in zip(*ds,strict=True):
  for k in ['string_id','japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  key=n,a['string_id']
  if key in lookup:
   lookup[key]['current_by_disc']={str(i+1):d['korean']for i,d in enumerate([a,b,c])}
   lookup[key]['current_windows_by_disc']={str(i+1):d['patched_windows']for i,d in enumerate([a,b,c])}
   if len({q['korean']for q in [a,b,c]})>1:variants.append((n,a['string_id'],a['korean'],b['korean'],c['korean']))
 diffs[n]={'D1_vs_D2':[a['string_id']for a,b in zip(ds[0],ds[1])if a['korean']!=b['korean']],'D2_vs_D3':[b['string_id']for b,c in zip(ds[1],ds[2])if b['korean']!=c['korean']]}
assert len(variants)==107
assert diffs['JAIL1.DAT']['D1_vs_D2']==diffs['JAILIN4.DAT']['D1_vs_D2']==[]
assert len(diffs['JAIL1.DAT']['D2_vs_D3'])==16 and len(diffs['JAILIN4.DAT']['D2_vs_D3'])==37
held=[]
for n,rs in data.items():
 for r in rs:
  if not r['original_references']:held.append({'field':n,'discs':[1,2,3],'string_id':r['string_id'],'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'current_basis_disc':1,'current':r['korean'],'status':'held_no_direct_mes_ask_reference','text':'','apply':False,'reason':'원문·현재 읽음. 직접 MES/ASK 참조 검출 없음. 이름 입력 표지·간판 표지·시험문구 등을 실제 대사로 활성화하지 않음. 단순 무참조만으로 게임 기능 자체가 없다고 단정하지 않음.'})
assert len(held)==3
for r in held:
 r['current_by_disc']={str(d):next(x['korean']for x in json.loads((workspace/f'events-extraction-corel-prison-disc{d}.json').read_text(encoding='utf-8'))[r['field']]if x['string_id']==r['string_id'])for d in [1,2,3]}

varianttable=['## 현재 한글의 디스크별 차이','','본문은1번 기준. 직접107개와 보류1개의 판별 변이를 모두 읽고 아래에 보존한다. JAIL1·JAILIN4는1·2번이 같고3번만 다르며, 나머지는2·3번이 같다. 이 표는 현재 추출값으로 실제 구동 오류를 증명하지 않는다.','','| 맵/ID |1번|2번|3번|','|---|---|---|---|']
for n,sid,*texts in variants:varianttable.append('| '+n+'/'+str(sid)+' | '+' | '.join(code(t)if t else '∅'for t in texts)+' |')
for r in held:
 if len(set(r['current_by_disc'].values()))>1:
  varianttable.append('| '+r['field']+'/'+str(r['string_id'])+' (보류) | '+' | '.join(code(r['current_by_disc'][str(d)])for d in [1,2,3])+' |')
intro=(workspace/'events-batch-82-intro.md').read_text(encoding='utf-8').rstrip()
outro=f"""## 확인 기록과 다음 범위

9개 맵142슬롯 전체와 관련 다인66슬롯의 원문·현재1번을 읽었고, 현재 판별108개(직접107·보류1)를 모두 확인했다. 이번 초안은 JAIL 직접139개만 포함해 수정{stats['edit']}개·유지{stats['keep']}개이며 무참조3개는 보류했다. DYNE63개는83번에서 별도 작성하므로 아직 완료 수에 더하지 않았다. 원본 JP·바이트·참조·전체 이벤트는3판 동일하다. ASK3곳·3선택 문자열의 순서·행 번호·4칸, 제어·이름·줄·페이지·대기·색·원래 영어를 대조했다. 부호 조정2곳과 수량 한글 표기5곳은 각 근거에 남겼다.

같은 빈 용기 문구1쌍, 지도명4개, 거짓말의 마지막 구절3쌍을 JP·hex·한국어로 대조했다. 원작에 없는 현행 이름 매크로1개를 제거했고 에스트의 이름은 공식 표기로 연결했다. 기존15·16번의 보호 대사2개는 전체 맥락 분신 재독 뒤 본 세션이 검증해7연결 파일의 제안 열만 바꿨다. 그 수정의 신규 ID 증가는0이다.

추정 창 경계는{len(warns)}곳이다. 원래 긴소리 ー·기본 이름의 조사·실제 시선·움직임·선택 커서와 문구 노출은 사용자가 게임에서 검수해야 한다. 폭 때문에 문장을 축약한 대안은 확정하지 않았다. 현재 미해석 글리프0은 현행 추출의 수치이며, 새 제안의 실제 적용·글리프 매핑 검증과 구별한다.

필드 고유 ID는5,617/13,118개,42.82%다. 기존 누적5,628개·출력별 표시행5,633개와 구별한다. 전투565개·튜토리얼360개·手にいれた 계열 획득171개는 그대로다. 다음은83번 다인의 대화·결말과 실제 전투 문구, 초코보 대기실·경주 및 남은 골드 소서 시설이다. ROM 빌드·게임 실행은 하지 않았다.
"""
result=intro+'\n\n'+'\n\n'.join('\n'.join(lines)for _,lines in out)+'\n\n'+'\n'.join(varianttable)+'\n\n'+outro
(workspace/'events-batch-82-review.md').write_text(result,encoding='utf-8')
for r in exports:
 if 'コーツ'in r['japanese']or r['field']=='JAILPB.DAT'and r['string_id']==0:
  r['status']='draft_needs_official_term_confirmation'
  r['checks'].append('코츠 또는 시설명의 동일 대상 관련 정식 발매작 한국어 직접 근거 미확보. 잠정 표기를 확정하지 않음.')
r=lookup['JAIL2.DAT',4]
r['status']='draft_needs_window_layout_review'
r['window_review']={'original':[200,57],'current':[100,25],'source_and_proposal_lines':3,'shortening_not_finalized':True}
(workspace/'events-batch-82-proposals.json').write_text(json.dumps(exports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(workspace/'events-batch-82-held.json').write_text(json.dumps(held,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
checks={'count':139,'maps':9,'extracted_prison_slots':142,'related_dyne_read_slots_not_counted':66,'held':3,'ask_calls':stats['ask'],'ask_strings':3,'acquisition':acquisition,'stats':dict(stats),'width_warnings':warns,'controls_indent_original_latin_checks':'passed','punctuation_exceptions':sorted(punctuation_exceptions),'numeric_semantic_exceptions':sorted(numeric_exceptions),'source_strings_bytes_refs_event_three_discs':'identical','current_by_disc_differences':diffs,'current_all_variants':108,'current_direct_variants':len(variants),'current_held_variants':1,'current_basis_disc':1,'current_by_disc_in_exports':True,'unmapped_current_direct_glyphs':sum(bool(rows[r['field'],r['string_id']]['unmapped_korean_glyphs'])for r in exports),'proposed_text_encoding_checked':False,'modern_same_event_full_exact_verified':0,'same_empty_container_pair':1,'same_name_four_maps':True,'same_suffix_source_hex_KR_pairs':3,'current_added_name_macro_removed':['JAILIN2.DAT/19'],'source_honorific_present_only_30_not_19':True,'original_long_shout_preserved':'ーー','prior_protection_echo_aligned_rows':2,'prior_echo_coverage_increase':0,'battle_rows_new':0,'no_rom_build_or_execution':True}
assert len(variants)==107
(workspace/'events-batch-82-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELDS',len(plans),dict(stats),'WIDTH',len(warns),'HELD3','DIRECTVARIANTS',len(variants))
for row in warns:print(row)
