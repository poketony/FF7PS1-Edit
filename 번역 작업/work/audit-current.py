
from pathlib import Path
from collections import defaultdict, Counter
import json, re, sys, struct, csv
project=Path("C:/Users/JO/Desktop/FF7PS1-Edit")
pipeline=project/"Pipeline"
sys.path.insert(0,str(pipeline/"tools"))
from common.disc import Disc, image_path
from common import scene_data
from common.paths import WORK
from text import review, field_edits, scene
from text.ff7tools import field,ff7text
from font.psx_pages import dialogue_source, read_glyph_source

named=set(sys.argv[1:]) or {"MD1STIN.DAT","MD1_1.DAT","MD1_2.DAT","NRTHMK.DAT","ELEVTR1.DAT","NMKIN_1.DAT","NMKIN_2.DAT","NMKIN_3.DAT","NMKIN_4.DAT","NMKIN_5.DAT","MD8_4.DAT","MD8_1.DAT","MD8_2.DAT"}
data=defaultdict(dict)
for line in (pipeline/WORK/"Text-Review/field-lines.jsonl").open(encoding="utf-8"):
    row=json.loads(line)
    if row["field"] in named and 1 in row["discs"]:
        data[row["field"]][row["string_id"]]=row
with image_path(project/"OriginalROM-JP",1).open("rb") as j, image_path(project/"OriginalROM",1).open("rb") as k:
    jp, ko=Disc(j),Disc(k)
    print("root",jp.root.keys())
    fs=jp.directory(*jp.root["FIELD"])
    print("related files",[(n,v) for n,v in fs.items() if not n.endswith((".DAT",".MIM",".BSX"))][:30])
    print("init", jp.directory(*jp.root["INIT"]).keys())
    maplist=jp.file("FIELD","FIELD.BIN")[1]
    import zlib
    unpacked = zlib.decompress(maplist[8:], wbits=31)
    print("field bin",len(unpacked),[(w,unpacked.lower().find(w)) for w in (b"md1stin",b"nmkin_1",b"elevtr1")])
    for length in [8,9,12,16,32]:
        if maplist.find(b"md1stin")%length==2:
            print("possible map length", length)
    print("maplist first bytes",maplist[:180])
    maps=maplist[2:].splitlines()
    jpwin=jp.file("INIT","WINDOW.BIN")[1]
    kowin=ko.file("INIT","WINDOW.BIN")[1]
    ft=read_glyph_source(dialogue_source(pipeline))
    codes, reading=field_edits.native_codes(kowin,jpwin,ft)
    print("KO mappings",len(codes),len(reading))
    out={}
    extract_checks=Counter()
    for name in sorted(named):
        print("\n===",name,fs.get(name))
        lay=review.read_field(jp.file("FIELD",name)[1])
        patched=review.read_field(ko.file("FIELD",name)[1])
        print("warnings",lay.warning,patched.warning)
        rowmap=data[name]
        for i,r in rowmap.items():
            tok=lay.strings[i]
            if tok is None:
                extract_checks["unread_slot"]+=1
                continue
            hx=review.join_bytes(tok)
            assert hx == r["japanese_hex"], (i, name, hx,r["japanese_hex"])
            assert lay.references.get(i,[]) == r["original_references"], (name,i)
            extract_checks["identical"]+=1
            if r["original_references"] or r["patched_references"]:
                kraw=patched.strings[i] if i<len(patched.strings) else None
                r["legacy_ko"]="".join(reading.get(raw, review.render([(raw, glyph)], reading)) if glyph else review.render([(raw, glyph)], reading) for raw,glyph in kraw) if kraw is not None else None
                r["patched_control_bytes"]=[raw.hex(" ").upper() for raw,glyph in kraw if not glyph] if kraw is not None else None
                r["legacy_raw_equal"]=patched.references.get(i,[])==lay.references.get(i,[])
                r["control_bytes"]=[raw.hex(" ").upper() for raw, glyph in tok if not glyph]
                r["original_latin"]=[g for g in r["original_latin"]]
                print(i, "jp:",r["japanese"].replace("\n","↵"),"ko:", (r["legacy_ko"] or "").replace("\n","↵"),"controls:",r["control_bytes"],"op",[(a["script_offset"],a["opcode"]) for a in r["original_references"]], "latin",r["original_latin"])
        event=lay.raw[28:lay.table]
        _, actors, _, _, extras=struct.unpack_from("<HBBHH", event)
        entries_at=32+len(range(actors))*8+extras*4
        at=entries_at+actors*64
        labels=defaultdict(list)
        for actor in range(actors):
            aname=event[32+actor*8:40+actor*8].rstrip(b"\0").decode("shift_jis","replace")
            for index,pointer in enumerate(struct.unpack_from("<32H",event,entries_at+64*actor)):
                labels[pointer].append(f"{aname}:{index}")
        script=defaultdict(list)
        for _ in range(len(event)):
            if at>=len(event):
                break
            opcode=event[at]
            size=field.instructionSize(event,at)
            if size<1: print("invalid",hex(at)); break
            chunk=bytes(event[at:at+size])
            record=(hex(at),field.opcodes[opcode][0],chunk.hex(" ").upper(),labels.get(at,[]))
            script["all"].append(record)
            if opcode in (0x21,0x22,0x38,0x48,0x49,0x60,0x70,0xf8,0xf9):
                dest = struct.unpack_from("<H",chunk,1)[0] if opcode==0x60 else struct.unpack_from("<H",chunk,2)[0] if opcode in (0x22,0x70) else "-"
                print("script",*record,dest,[maplist[i:i+10] for i in ([2+dest*9] if opcode==0x60 else [])])
            at+=size
        out[name]={"rows":rowmap,"script":script["all"]}
    sc=scene_data.archive(jp.file("BATTLE","SCENE.BIN")[1])[2]
    for i in range(74,83):
        print("battle",i,sc[i][:8].hex(" "),sc[i][8:0x118].hex(" "))
    print("checks",extract_checks)
    (Path("work")/"audited.json").write_text(json.dumps(out,ensure_ascii=False),encoding="utf-8")





