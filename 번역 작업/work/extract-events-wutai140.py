
from pathlib import Path
from collections import Counter, defaultdict
from struct import unpack_from
import csv,json,sys,re
from hashlib import sha256
from textwrap import dedent

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline/"tools"))
from build.current import RELEASE
from common.disc import Disc,PatchedDisc,image_path
from common.paths import WORK
from text import review,field_edits
from font.psx_pages import dialogue_source, read_glyph_source
from font.field_runtime import glyph_characters
from text.legacy_codebook import large_reading

disc_number=int(sys.argv[1])
with image_path(pipeline.parent/'OriginalROM-JP',disc_number).open('rb')as inventory_stream:
    inventory_disc=Disc(inventory_stream)
    available=inventory_disc.directory(*inventory_disc.root['FIELD'])
areas=set(sys.argv[2:])or {'UTAPB.DAT', 'YOUGAN2.DAT', 'DATIAO_8.DAT', 'UTA_WA.DAT', 'UTTMPIN2.DAT', 'UTMIN2.DAT', 'DATIAO_7.DAT', 'DATIAO_4.DAT', 'DATIAO_6.DAT', 'DATIAO_1.DAT', 'YUFY1.DAT', 'UTTMPIN3.DAT', 'UUTAI1.DAT', 'UTMIN1.DAT', 'UTTMPIN1.DAT', 'YOUGAN.DAT', 'DATIAO_3.DAT', 'YOUGAN3.DAT', 'UTTMPIN4.DAT', 'UUTAI2.DAT', 'YUFY2.DAT', 'DATIAO_5.DAT', '5TOWER.DAT', 'UTA_IM.DAT', 'DATIAO_2.DAT'}
assert not Path(f'work/events-extraction-wutai-disc{disc_number}.json').exists()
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
topology={}
scripts={}
with image_path(pipeline.parent/"OriginalROM-JP",disc_number).open("rb") as j, image_path(pipeline.parent/"OriginalROM",disc_number).open("rb") as k:
    jp=Disc(j)
    patched=pipeline.parent/RELEASE/f"FF7-Korean-Revision-Disc{disc_number}.ppf"
    ko=PatchedDisc(k,patched.read_bytes())
    jpwin=jp.file("INIT","WINDOW.BIN")[1]
    kowin=ko.file("INIT","WINDOW.BIN")[1]
    stockwin=Disc(k).file("INIT","WINDOW.BIN")[1]
    native=large_reading(stockwin,jpwin,font,pipeline/"원본자료/한글패치-인코딩/ff7K(PS).tbl")
    glyphs=glyph_characters(font,field_edits.with_japanese_capitals(font,jpwin))
    print("decoded native glyphs",len(native))
    equal=review.identical_glyphs(jpwin,kowin)
    for area in sorted(areas):
        a,b=jp.file("FIELD",area)[1],ko.file("FIELD",area)[1]
        lay=review.read_field(a)
        base=lay.pointers[0]
        triggers=lay.raw[28+lay.pointers[4]-base:28+lay.pointers[5]-base]
        gateway_ids=[] if len(triggers)<344 else [unpack_from("<H",triggers,i+18)[0] for i in range(56,56+12*24,24)]
        if lay.warning:print("MAP_WARNING",area,lay.warning)
        ev=lay.raw[28:28+lay.pointers[1]-base]
        _,actor_count,_,script_table,extra_count=unpack_from('<HBBHH',ev)
        first=32+actor_count*8+extra_count*4+actor_count*64
        body=review.field.disassemble(ev[first:script_table],first)
        scripts[area]=body
        topology[area]={"gateways":gateway_ids,"original_field_sha256":sha256(a).hexdigest(),"current_field_sha256":sha256(b).hexdigest(),"original_event_sha256":sha256(ev).hexdigest(),"original_warning":lay.warning,"original_string_count":len(lay.strings),"current_string_count":len(review.read_field(b).strings),"event_actor_names":[ev[32+i*8:40+i*8].rstrip(bytes([0])).decode('ascii',errors='replace') for i in range(actor_count)],"script_jumps_and_battles":[line for line in body.splitlines() if re.search(r'\b(mjump|batle|btlon|btlmd|btltb|mgame)\b',line,re.I)]}

        for row in review.review_lines(area,[disc_number],a,b,equal,modern,font=(native,glyphs)):
            sid=row["string_id"]
            refs=row["original_references"]
            old=stock.get((area,sid))
            if old:
                assert old["japanese_hex"]==row["japanese_hex"],(area,sid)
                assert old["original_references"]==refs,(area,sid)
            tokens=lay.strings[sid] if sid<len(lay.strings)else None
            row['original_slot_exists']=sid<len(lay.strings)
            row["control_bytes"]=[t.hex(" ").upper() for t,g in tokens or [] if not g]
            row["ask"]=[{"at":q["script_offset"],"bytes":bytes(lay.raw[28+int(q["script_offset"],16):35+int(q["script_offset"],16)]).hex(" ").upper()} for q in refs if q["opcode"]=="ask"]
            row["reference_windows"]=[review.adjacent_window(lay,q) for q in refs]
            text=row["japanese"] or ""
            body=re.findall(r"「([^」]*)」",text)
            row["exact_body_candidates"]={
                t:exact[t] for t in [text]+[s.replace("\n ","<br>") for s in body] if t and t in exact}
            folio[area].append(row)
print('TOTAL',sum(len(x)for x in folio.values()),'REFS',sum(bool(r['original_references'])for rs in folio.values()for r in rs))
Path(f"work/events-extraction-wutai-disc{disc_number}.json").write_text(json.dumps(folio,ensure_ascii=False),encoding="utf-8")



Path(f"work/wutai-topology-disc{disc_number}-140.json").write_text(json.dumps(topology,ensure_ascii=False,indent=2),encoding="utf-8")
Path(f"work/wutai-event-scripts-disc{disc_number}-140.json").write_text(json.dumps(scripts,ensure_ascii=False,indent=2),encoding="utf-8")
