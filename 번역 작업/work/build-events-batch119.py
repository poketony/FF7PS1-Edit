
from pathlib import Path
from collections import Counter
import json,re,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import NATIVE_BANKS,native_fonts
from text import field_edits,review
from text.ff7tools import ff7text


workspace=Path("work")
data={'SININB33.DAT':json.loads((workspace/'events-extraction-nibel-revisit-disc1.json').read_text('utf-8'))['SININB33.DAT']}
data.update(json.loads((workspace/'events-extraction-vincent-cave-context-disc1.json').read_text('utf-8')))
rows={(name,row["string_id"]):row for name,block in data.items() for row in block}
plans={}
for line in (workspace/"events-batch-119.txt").read_text(encoding="utf-8-sig").splitlines():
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

load=lambda n:json.loads((workspace/n).read_text(encoding='utf-8-sig'))
all_discs=[]
for d in [1,2,3]:
 dd={'SININB33.DAT':load(f'events-extraction-nibel-revisit-disc{d}.json')['SININB33.DAT']};dd.update(load(f'events-extraction-vincent-cave-context-disc{d}.json'));all_discs.append({m:{r['string_id']:r for r in rs}for m,rs in dd.items()})
refs=load('nibel-official-references-119.json');ref_index={r['id']:r for r in refs}
ref_ids={('SININB33.DAT',0):['$ev_slu5b_3210_0010_mom_1'],('SININB33.DAT',4):['$C1910_MAIN_6700_0200_00_sep'],('SININB33.DAT',6):['$C3110_MAIN_5400_3100_00_vin'],('BLACKBGC.DAT',0):['$ev_slu5b_4040_0120_sep_0','$ev_slu5b_4040_0120_sep_1'],('ZZ4.DAT',12):['$C3110_MAIN_5400_3100_00_vin'],('ZZ4.DAT',20):['$bt_Nero_DarkPillar']}
expected={(m,i)for m,rs in all_discs[0].items()for i,r in rs.items()if r['original_references']}
assert set(plans)==expected and len(expected)==31
assert len(rows)==34 and sum(len(d)for d in all_discs[0].values())==34
stats=Counter();warns=[];exports=[]
literal=lambda t:re.findall(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*",re.sub(r'\{[^{}]*\}','',t))
punct=lambda t:re.findall(r'[「」『』【】!?…,().&/:%·ー]',re.sub(r'\{[^{}]*\}','',t).replace('、',',').replace('。','.').replace('・','·'))
raw_tokens=lambda t:re.findall(r'\{[^{}]*\}|\n|[〇△☐✕♥]',t)
for (m,i),(proposal,note,*checks)in plans.items():
 r=rows[m,i];jp=r['japanese'];prev=r['korean'];ko=prev if proposal=='@'else proposal.replace('↵','\n')
 assert ko and raw_tokens(jp)==raw_tokens(ko),(m,i,'제어/줄')
 assert punct(jp)==punct(ko),(m,i,'부호',punct(jp),punct(ko))
 for label,fn in [('앞공백',lambda s:len(s)-len(s.lstrip(' '))),('뒤공백',lambda s:len(s)-len(s.rstrip(' ')))]:assert list(map(fn,jp.split('\n')))==list(map(fn,ko.split('\n'))),(m,i,label)
 assert literal(jp)==literal(ko)and re.findall(r'\d+',jp)==re.findall(r'\d+',ko),(m,i,'영어/숫자')
 if '手にいれた'in jp:
  assert '손에 넣었다'in ko and jp.endswith('…')and ko.endswith('…')and not ko.endswith('!');stats['acquisition']+=1
 assert not r['ask']
 by_disc={str(d+1):all_discs[d][m][i]for d in range(3)}
 for k in ['japanese','japanese_hex','original_references']:assert len({json.dumps(v[k],ensure_ascii=False,sort_keys=True)for v in by_disc.values()})==1,(m,i,k)
 assert not any(v['unmapped_korean_glyphs']for v in by_disc.values())
 windows=[win['width']for v in by_disc.values()for win in v['patched_windows']]
 if not windows:windows=[win[1][2]for v in by_disc.values()for win in v['reference_windows']if win]
 display=min(windows,default=320);proposed=width(ko);current=width(prev)
 if ko!=prev and proposed>display-16 and proposed>current:warns.append([m,i,proposed,display,current]);checks.append(f'기본 이름 기준 글꼴 추정 {proposed}px / 세 디스크 최소 현행 창 {display}px. 조사·공식 문구를 줄이지 않고 폭 검수 보류.')
 stats['keep'if ko==prev else'edit']+=1
 exports.append({'field':m,'discs':[1,2,3],'string_id':i,'japanese':jp,'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_basis_disc':1,'current':prev,'current_by_disc':{d:v['korean']for d,v in by_disc.items()},'current_hex_by_disc':{d:v['patched_hex']for d,v in by_disc.items()},'current_windows_by_disc':{d:v['patched_windows']for d,v in by_disc.items()},'current_references_by_disc':{d:v['patched_references']for d,v in by_disc.items()},'text':ko,'reason':note,'checks':checks,'controls':r['control_bytes'],'ask':r['ask'],'official_reference_rows':[ref_index[key]for key in ref_ids.get((m,i),[])],'official_reference_use_note':'일본어 실제 어구·화자·상대·사건을 대조. BLACKBGC/0의 두 공식 어구만 글자 단위 일치이며 표시 부호를 원작대로 둠. 다른 행은 명칭 또는 말투 참고.','reading_evidence':'work/nibel-reading-plan-119.json','status':'draft','apply':False})
lookup={(r['field'],r['string_id']):r for r in exports}
assert stats=={'edit':28,'keep':3,'acquisition':2}
q=lookup['BLACKBGC.DAT',0];official0=ref_index['$ev_slu5b_4040_0120_sep_0'];official1=ref_index['$ev_slu5b_4040_0120_sep_1'];assert q['text']=='「'+official0['kr_text']+'.\n '+official1['kr_text']+'!」'
assert q['japanese'].split('\n')[0][1:-1]==official0['jp_text']and q['japanese'].split('\n')[1][1:-2]==official1['jp_text']
assert lookup['SININB33.DAT',6]['text'].split('\n')[-1][1:-1]==lookup['ZZ4.DAT',12]['text'].split('\n')[-1][1:-1].replace('………','……')
assert '모두의 곁에 있을 수 없었지'in lookup['ZZ4.DAT',11]['text']and len(lookup['ZZ4.DAT',11]['text'].splitlines())==len(lookup['ZZ4.DAT',11]['japanese'].splitlines())
assert '아이도 안아 주지 못해'in lookup['ZZ4.DAT',12]['text']and'자격'not in lookup['ZZ4.DAT',12]['text']
assert '들었어요'not in lookup['ZZ4.DAT',17]['text']and'그 아인'not in lookup['ZZ4.DAT',17]['text']
assert '태어난다'in lookup['BLACKBGC.DAT',2]['text']and'생겼다'not in lookup['BLACKBGC.DAT',2]['text']
held=[]
for m,rs in all_discs[0].items():
 for i,r in rs.items():
  if not r['original_references']:held.append({'field':m,'string_id':i,'japanese':r['japanese'],'japanese_hex':r['japanese_hex'],'original_references':r['original_references'],'current_by_disc':{str(d+1):all_discs[d][m][i]['korean']for d in range(3)},'text':'','reason':'전체 원문·현행을 읽었으나 이 지도 직접 호출이 없어 보류. 지도 밖 사용 가능성을 배제하지 않음.9번은직접호출10번과일본어·바이트가같지만새완료행으로세지않음.','status':'held_not_called_here','apply':False})
assert {(r['field'],r['string_id'])for r in held}=={('ZZ4.DAT',3),('ZZ4.DAT',9),('ZZ4.DAT',13)}
variants={}
for key in ['korean','patched_hex','patched_windows']:
 loc=[]
 for m,rs in all_discs[0].items():
  for i,r in rs.items():
   vals=[d[m][i][key]for d in all_discs]
   if any(v!=vals[0]for v in vals[1:]):loc.append([m,i])
 variants[key]=loc
uncertain={('SININB33.DAT',2):'연출dic호출로비명의실제화자미확정.',('BLACKBGC.DAT',1):'장면연결상빈센트의내면으로읽지만원문에는이름표없음.그녀의행복을위한체념은문맥해석.',('ZZ4.DAT',1):'l1의호명음성을뒤이은재회로루크레치아라고읽는문맥판단.이름표추가안함.',('ZZ4.DAT',2):'1번과같은익명음성의화자판단.',('ZZ4.DAT',18):'사망대답의동기가연민·보호인지원문에명시되지않음.',('ZZ4.DAT',19):'관련FFXV정식한국어명칭표·게임표시미확보.데스 페널티잠정.'}
for key,note in uncertain.items():lookup[key]['status']='draft_with_recorded_uncertainty';lookup[key]['uncertainties']=[note]
for r in exports:
 if'루크레치아'in r['text']:r.setdefault('uncertainties',[]).append('동일인한국어표기루크레치아잠정.관련작의정식한국어직접출전미확인.')
win=min([v['width']for vs in q['current_windows_by_disc'].values()for v in vs],default=320)
checks={'direct_rows':31,'stats':dict(stats),'acquisition':2,'ask_calls':0,'held':3,'source_current_records_read':34,'new_region_source_read':0,'region_source_valid_read':532,'region_source_verified_nontext':2,'region_unread':5239,'outside_region_source_current_read':27,'original_all3_equal':True,'source_controls_newlines_punctuation_indent_english_numbers':True,'official_raw_rows':6,'modern_recall_scene_rows_read':len(load('nibel-sephiroth-modern-recall-reading-119.json')['rows']),'comparison_pairs':3,'exact_official_utterance_segments':2,'raw_full_entry_exact_official':0,'exact_match_basis':'원시문자열을원작두발화어구로구획하고공식두행과직접==비교.문장부호/래퍼차이는별도기록.','same_Japanese_guilt_nominal_Korean_body':'그것이, 내 죄','Lucrecia_middle_line_restored':True,'birth_not_pregnancy':True,'intimate_voice_no_sudden_honorifics':True,'intentional_failed_to_act_repetition_preserved':True,'current_variants_within_read34':variants,'recorded_uncertain_locations':[[m,i]for m,i in uncertain],'provisional_name_affected_locations':[[r['field'],r['string_id']]for r in exports if'루크레치아'in r['text']],'width_warnings':warns,'official_recall_width_check':{'field':'BLACKBGC.DAT','string_id':0,'proposal_max_px':width(q['text']),'minimum_existing_window_px':win,'available_estimate_px':win-16,'official_phrase_unshortened':True,'raw_window_exceeded':width(q['text'])>win,'runtime_checked':False},'proposed_glyph_encoding_checked':False,'runtime_checked':False,'apply':False}
for name,obj in [('events-batch-119-proposals.json',exports),('events-batch-119-held.json',held),('events-batch-119-checks.json',checks)]: (workspace/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('31검토',dict(stats),'폭',len(warns),'보류',len(held),'공식',checks['official_recall_width_check'])
for r in warns:print('폭',r)
print('현재차이수',{k:len(v)for k,v in variants.items()})
