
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
data={}
for kind in ['gongaga','gongaga-house','gongaga-extra','gongaga-mayor']:
    data.update(json.loads((workspace/f'events-extraction-{kind}-disc1.json').read_text(encoding='utf-8')))
data={n:rs for n,rs in data.items()if n in {'GONJUN1.DAT','GONJUN2.DAT','GNMK.DAT','GNMKF.DAT','GOSON.DAT'}}
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-100.txt").read_text(encoding="utf-8-sig").splitlines():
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






titles={'GONJUN1.DAT':'정글 갈림길과 바레트','GONJUN2.DAT':'턱스와 매복의 의문','GNMK.DAT':'마황로의 스칼렛','GNMKF.DAT':'마황로 바깥','GOSON.DAT':'촌장의 집'}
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
    if name=='GONJUN2.DAT'and sid in [114,117,118,119,120,198]:
        assert punctuation(compared_jp).count(',')==punctuation(ko).count(',')+1,(name,sid)
        assert [c for c in punctuation(compared_jp)if c!=',']==[c for c in punctuation(ko)if c!=','],(name,sid)
        checks.append('레노의 일본어 종결 앞 쉼표1개는 한국어 고 어미를 갈라 놓지 않도록 생략. 원문열·제어와 다른 부호는 보존.')
    else:
        assert punctuation(compared_jp)==punctuation(ko),(name,sid,punctuation(compared_jp),punctuation(ko))
    assert jp.count("〜")==ko.count("〜"),(name,sid,"wave")
    assert [len(s)-len(s.lstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.lstrip(" ")) for s in ko.split("\n")],(name,sid,"indent")
    assert [len(s)-len(s.rstrip(" ")) for s in jp.split("\n")]==[len(s)-len(s.rstrip(" ")) for s in ko.split("\n")],(name,sid,"trailing spaces")

    literal_jp=jp
    assert literal(literal_jp)==literal(ko),(name,sid,literal(literal_jp),literal(ko))
    for ask in r["ask"]:
        raw=bytes.fromhex(ask["bytes"])
        assert raw[0]==0x48 and raw[3]==sid, (name,sid,raw)
        original,translated=(text.rsplit("{NEW}",1)[-1].removeprefix("\n").split("\n") for text in (jp,ko))
        start,end=raw[4:6]
        lines=end-start+1
        original_indent=[len(s)-len(s.lstrip(" ")) for s in original[-lines:]]
        translated_indent=[len(s)-len(s.lstrip(" ")) for s in translated[-lines:]]
        assert original_indent==translated_indent,(name,sid,original_indent,translated_indent)
        assert all(n>=3 for n in original_indent) or "{FIXED}" in jp,(name,sid,original_indent)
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
assert set(plans)==expected and len(plans)==79,(len(plans),set(plans)^expected)
lookup={(r['field'],r['string_id']):r for r in exports};all_discs=[]
for d in [1,2,3]:
 all_data={}
 for kind in ['gongaga','gongaga-house','gongaga-extra','gongaga-mayor']:all_data.update(json.loads((workspace/f'events-extraction-{kind}-disc{d}.json').read_text('utf-8')))
 all_discs.append(all_data)
evidence=json.loads((workspace/'gongaga-reading-evidence-100.json').read_text('utf-8'));refs=json.loads((workspace/'gongaga-modern-voice-terms-100.json').read_text('utf-8'));flow=json.loads((workspace/'gongaga-original-flow-100.json').read_text('utf-8'))
held=[];variants={}
for n,rs in data.items():
 assert evidence['current_maps'][n]['complete_current_human_read']and len(evidence['current_maps'][n]['slot_reading_proof'])==199
 assert len({flow[str(d)][n]['event_sha256']for d in [1,2,3]})==1
 variants[n]=[]
 for a,b,c in zip(*(d[n]for d in all_discs),strict=True):
  for k in ['japanese','japanese_hex','original_references']:assert a[k]==b[k]==c[k]
  assert b['korean']==c['korean'];key=n,a['string_id'];by_disc={str(i+1):q['korean']for i,q in enumerate([a,b,c])}
  if a['korean']!=b['korean']:variants[n].append(a['string_id'])
  if key in lookup:
   r=lookup[key];r['current_by_disc']=by_disc;r['current_windows_by_disc']={str(i+1):q['patched_windows']for i,q in enumerate([a,b,c])};r['reading_evidence']='work/gongaga-reading-evidence-100.json'
   if a['korean']!=b['korean']:r['checks'].append('현행 디스크1과2·3의 추출이 다름. 양쪽 전문을 별표와 current_by_disc에 저장. 실제 화면 미확인.')
  else:
   held.append({'field':n,'discs':[1,2,3],'string_id':a['string_id'],'japanese':a['japanese'],'japanese_hex':a['japanese_hex'],'current':a['korean'],'current_by_disc':by_disc,'text':'','apply':False,'status':'held_no_local_direct_mes_ask_reference','referenced_in_region_maps':[other for other,rr in all_discs[0].items()if rr[a['string_id']]['original_references']],'reason':'이 맵의 직접 참조가 없는 공통 저장 슬롯. 다른 맵의 실제 호출과 구별하고 새로 활성화하지 않음. 현재 추출의 깨진 텍스트를 활성 화면 문제로 확정하지 않음.'})
assert len(held)==916 and sum(map(len,variants.values()))==13
for r in exports:
 assert re.findall(r'\d+',r['japanese'])==re.findall(r'\d+',r['text']),(r['field'],r['string_id'])
 r['official_reference_rows']=[]
 chosen=[]
 if r['field']=='GONJUN1.DAT'and r['string_id']==143:chosen=['$ev_mako1_0090_0040_cld_0','$ev_slu5b_2010_0150_cld_0','$C2910_MAIN_4200_1200_00_cld']
 if r['field']=='GONJUN2.DAT'and r['string_id']in [107,108,110,116]:chosen=['$CHADL_QST_04_1700_0200_00_eln']
 if r['field']=='GONJUN2.DAT'and r['string_id']in [113,114,117,118,119,120,198]:chosen=['$ba_slu7p_5010_1020_0030_ren_0','$ev_slu5b_0210_0030_ren_0','$C3310_MAIN_2700_1310_00_ren']
 if r['field']=='GNMK.DAT'and r['string_id']==9:chosen=['$C2010_MAIN_3850_2410_00_chd','$WORLD_CDV_01_0100_25400_00_chd']
 if r['field']=='GNMK.DAT'and r['string_id']in [146,156]:chosen=['$tk_slu5b_49_4310_0020_soc_0','$C2510_MAIN_1500_0100_00_ruf','$C2710_MAIN_5300_0100_00_scr']
 if r['field']=='GNMK.DAT'and r['string_id']in [150,157]:chosen=['$mv_slu5b_1020_0030_5m04_0']
 if r['field']=='GNMK.DAT'and r['string_id']in [152,154]:chosen=['$name_hyd']
 for q in refs:
  if q['id']in chosen:
   assert q['usable_KR'];r['official_reference_rows'].append({'edition':q['edition'],'file':q['file'],'id':q['id'],'japanese':q['jp_text'],'korean':q['kr_text'],'scope':'같은 어휘·고유명사·화자 말투의 참고. 전체 일본어와 사건이 같다는 판정으로 확대하지 않음.'})
# 101 정정: 조직명 근거를 새로 대조하되 당시119개 원시행 기록과 구별한다.
term_refs=json.loads((workspace/'turks-official-term-references-101.json').read_text('utf-8'))
term_ids=['$ev_slum7_8010_0040_cld_0','$C2110_MAIN_1600_1600_00_eln']
term_row=lookup['GONJUN2.DAT',98]
assert '턱스는 어떻게,'in term_row['text']and'터크스'not in term_row['text']
for q in term_refs:
 if q['id']in term_ids:
  term_row['official_reference_rows'].append({'edition':q['edition'],'file':q['file'],'id':q['id'],'japanese':q['jp_text'],'korean':q['kr_text'],'scope':'조직명 タークス의 정식 한국어 턱스 근거. 전체 사건·문장 글자 단위 일치의 근거로 확대하지 않음.'})
assert len(term_row['official_reference_rows'])==2
old98=json.loads((workspace/'events-batch-98-proposals.json').read_text('utf-8'));broken=next(r for r in old98 if r['field']=='GONGAGA.DAT'and r['string_id']==76)
assert all(lookup['GNMK.DAT',76][k]==broken[k]for k in ['japanese','japanese_hex','text'])
notices=[lookup[n,10]for n in ['GONJUN1.DAT','GNMK.DAT']];assert all(r['text']=='마테리아를 더 지닐 수 없습니다.\n마테리아를 하나 버려 주세요.'for r in notices)
assert len({r['japanese']for r in notices})==1 and len({r['japanese_hex']for r in notices})==1
for i in [146,156]:assert '빅하고 라지하고 휴즈한'in lookup['GNMK.DAT',i]['text']and not re.search(r'BIG|LARGE|HUGE',lookup['GNMK.DAT',i]['text'])
assert '궁극의 병기'in lookup['GNMK.DAT',148]['text']and'궁극의 병기'in lookup['GNMK.DAT',156]['text']and'완벽한 병기'in lookup['GNMK.DAT',152]['text']and'완벽한 병기'in lookup['GNMK.DAT',156]['text']
assert lookup['GNMK.DAT',2]['text']==lookup['GNMKF.DAT',2]['text']
assert '루드'==lookup['GONJUN2.DAT',138]['text'].split('\n')[0]
assert lookup['GONJUN2.DAT',112]['text'].count('왔어요!')==2
assert '청 주임님을 좋아해'in lookup['GONJUN2.DAT',107]['text']
assert '일은 제대로 한다'in lookup['GONJUN2.DAT',115]['text']
assert '만들 수 있을 것 같거든'in lookup['GNMK.DAT',148]['text']and'예산이\n 아〜주 넉넉하게 들어오거든'in lookup['GNMK.DAT',150]['text']
assert lookup['GNMK.DAT',158]['text'].count('시시한')==2
assert all('손에 넣었다!'in lookup[n,i]['text']for n,i in [('GONJUN1.DAT',11),('GNMK.DAT',9),('GOSON.DAT',13)])
assert stats['ask']==3
checks={'count':79,'maps':5,'read_slots':995,'shared_JP_unique_rows_read_previously':199,'held':916,'ask_calls':3,'acquisition':3,'stats':dict(stats),'width_warnings':warns,'source_JP_hex_refs_events_all3_same_for5maps':True,'current_D2_D3_same':True,'current_D1_vs_D2_D3_variant_ids':variants,'current_direct_variant_count':13,'unmapped_current_direct_glyphs_by_disc':{str(d+1):sum(bool(all_discs[d][r['field']][r['string_id']]['unmapped_korean_glyphs'])for r in exports)for d in range(3)},'official_raw_rows_consulted_including_reuse':len(refs),'unused_empty_KR_reference_ids':[q['id']for q in refs if not q['usable_KR']],'first10_maps_omitted_GOSON_found_and_added':True,'region_maps':11,'region_direct_ids':205,'region_shared_JP_unique_rows':199,'region_current_read_slots':2189,'new_current_strings_printed_read_in100':97,'current_variant_strings_read_in100':13,'same_broken_reactor_phrase_JP_hex_KO_with98':True,'same_capacity_warning_JP_hex_KO':True,'Scarlet_Cloud_big_large_huge_original_JP_same_phrase_KO_linked':True,'Reno_source_deliberate_end_tag_repetition_preserved':True,'Red_two_original_voice_branches_preserved':True,'Rude138_explicit_speaker_not_actor_name':True,'punctuation_exceptions':[{'field':'GONJUN2.DAT','string_id':i,'change':'일본어 문장 끝と 직전 쉼표1개를 한국어 고와 갈라놓지 않도록 생략.'}for i in [114,117,118,119,120,198]],'all_other_punctuation_controls_latin_numbers_indent_checked':True,'proposed_glyph_encoding_checked':False,'new_field_rows':79,'field_total_after_publish':6613,'percent_after_publish':round(6613/13118*100,2),'battle_unchanged':598,'acquisition_total_after_publish':234,'no_build_or_runtime':True}
checks['official_Turks_term_correction_101']={'term':'턱스','additional_raw_term_rows':2,'source':'work/turks-official-term-references-101.json','prior_raw119_record_preserved':True,'no_new_field_coverage':True}
for name,obj in [('events-batch-100-proposals.json',exports),('events-batch-100-held.json',held),('events-batch-100-checks.json',checks)]: (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD',len(exports),dict(stats),'WIDTH',len(warns),'HELD',len(held),'CURRENT_VARIANTS',13)
for r in warns:print(r)
