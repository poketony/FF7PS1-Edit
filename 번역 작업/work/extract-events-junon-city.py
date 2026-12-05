
from pathlib import Path
from collections import Counter, defaultdict
from struct import unpack_from
import csv,json,sys,re

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from build.current import RELEASE
from common.disc import Disc,PatchedDisc,image_path
from common.paths import WORK
from text import review,field_edits
from font.psx_pages import dialogue_source, read_glyph_source
from font.field_runtime import glyph_characters
from font.stage import dialogue_slots,packed_dialogue_repertoire

disc_number=int(sys.argv[1])
areas=set(sys.argv[2:]) or {"JUNON.DAT","JUNONR3.DAT","JUNONL1.DAT","JUNONL2.DAT","JUNONL3.DAT","JUNELE1.DAT","JUNELE2.DAT","JUNINN.DAT","JUN_A.DAT","JUN_I1.DAT","JUN_I2.DAT","JUN_M.DAT","JUN_W.DAT","JUN_WA.DAT"}
modern=review.load_references(pipeline/"원본자료/리메이크-리버스")
exact=defaultdict(list)
for edition in ("Remake","Rebirth"):
    with (pipeline/f"원본자료/리메이크-리버스/{edition}.csv").open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            exact[row["jp_text"]].append([edition,row["file"],row["id"],row["jp_actor"],row["kr_text"]])
font=read_glyph_source(dialogue_source(pipeline))
stock={}
stats=Counter()
with (pipeline/WORK/"Text-Review/field-lines.jsonl").open(encoding="utf-8-sig") as f:
    for r in map(json.loads,f):
        if r["original_references"]:
            stats['indexed_ref_rows']+=1
            if disc_number in r["discs"] and r["field"] in areas:
                stock[r['field'],r['string_id']]=r
folio=defaultdict(list)
with image_path(pipeline.parent/"OriginalROM-JP",disc_number).open("rb") as j, image_path(pipeline.parent/"OriginalROM",disc_number).open("rb") as k:
    jp=Disc(j)
    patched=pipeline.parent/RELEASE/f"FF7-Korean-Revision-Disc{disc_number}.ppf"
    ko=PatchedDisc(k,patched.read_bytes())
    jpwin=jp.file("INIT","WINDOW.BIN")[1]
    kowin=ko.file("INIT","WINDOW.BIN")[1]
    stockwin=Disc(k).file("INIT","WINDOW.BIN")[1]
    _, known=field_edits.native_codes(stockwin,jpwin,font)
    slots={bytes.fromhex(code): value for code,value in dialogue_slots(stockwin,packed_dialogue_repertoire(font)).items()}
    shared={raw:review.render([(raw,True)]) for raw in review.identical_glyphs(jpwin,stockwin)}
    native=shared | slots | known | review.D_ROP_READINGS
    glyphs=glyph_characters(font,field_edits.with_japanese_capitals(font,jpwin))
    print("decoded native glyphs",len(native))
    equal=review.identical_glyphs(jpwin,kowin)
    for area in sorted(areas):
        a,b=jp.file("FIELD",area)[1],ko.file("FIELD",area)[1]
        lay=review.read_field(a)
        base=lay.pointers[0]
        triggers=lay.raw[28+lay.pointers[4]-base:28+lay.pointers[5]-base]
        gateway_ids=[] if len(triggers)<344 else [unpack_from("<H",triggers,i+18)[0] for i in range(56,56+12*24,24)]
        print("MAP",area,"gateways",gateway_ids,"origin warn",lay.warning)
        for row in review.review_lines(area,[disc_number],a,b,equal,modern,font=(native,glyphs)):
            sid=row["string_id"]
            refs=row["original_references"]
            old=stock.get((area,sid))
            if old:
                assert old["japanese_hex"]==row["japanese_hex"],(area,sid)
                assert old["original_references"]==refs,(area,sid)
            tokens=lay.strings[sid]
            row["control_bytes"]=[t.hex(" ").upper() for t,g in tokens or [] if not g]
            row["ask"]=[{"at":q["script_offset"],"bytes":bytes(lay.raw[28+int(q["script_offset"],16):35+int(q["script_offset"],16)]).hex(" ").upper()} for q in refs if q["opcode"]=="ask"]
            row["reference_windows"]=[review.adjacent_window(lay,q) for q in refs]
            text=row["japanese"] or ""
            body=re.findall(r"「([^」]*)」",text)
            row["exact_body_candidates"]={
                t:exact[t] for t in [text]+[s.replace("\n ","<br>") for s in body] if t and t in exact}
            folio[area].append(row)
            pos=";".join(q["script_offset"]+" "+q["opcode"]+" "+','.join(x[0]+':'+str(x[1]) for x in q["preceding_entries"][:3]) for q in refs)
            print(sid,pos,text.replace("\n","↵"),"|",str(row["korean"]).replace("\n","↵"), "|",row["control_bytes"],row["ask"], "exact",row["exact_body_candidates"],"current",row["unmapped_korean_glyphs"])
            for ref in row["modern_candidates"]:
                if ref["file"].startswith(("020-TOWN8","030-SLUM7","Resident")):
                    print("  near",ref["id"],ref["japanese"],ref["korean"])
print(stats)
Path(f"work/events-extraction-junon-city-disc{disc_number}.json").write_text(json.dumps(folio,ensure_ascii=False),encoding="utf-8")


