from pathlib import Path
p=Path("work/extract-events.py")
s=p.read_text(encoding="utf-8-sig")
s=s.replace("from font.psx_pages import read_glyph_source","from font.psx_pages import read_glyph_source\nfrom font.field_runtime import glyph_characters\nfrom font.stage import dialogue_slots,packed_dialogue_repertoire")
s=s.replace('codes, native=field_edits.native_codes(kowin,jpwin,font)', '''stockwin=Disc(k).file("INIT","WINDOW.BIN")[1]
    _, known=field_edits.native_codes(stockwin,jpwin,font)
    slots={bytes.fromhex(code): value for code,value in dialogue_slots(stockwin,packed_dialogue_repertoire(font)).items()}
    shared={raw:review.render([(raw,True)]) for raw in review.identical_glyphs(jpwin,stockwin)}
    native=shared | slots | known | review.D_ROP_READINGS
    glyphs=glyph_characters(font,field_edits.with_japanese_capitals(font,jpwin))''')
s=s.replace("font=(native,font[0])","font=(native,glyphs)")
p.write_text(s,encoding="utf-8")

