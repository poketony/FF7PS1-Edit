from pathlib import Path
from collections import Counter
from struct import unpack_from
import json,sys

pipeline=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(pipeline))
from common.disc import Disc, PatchedDisc, image_path
from font.psx_pages import read_glyph_source
from font.stage import dialogue_slots,packed_dialogue_repertoire
from text import review,field_edits,kernel
from text.ff7tools import field,ff7text

def event(disc,name):
    lay=review.read_field(disc.file("FIELD",name)[1])
    return field.EventSection(lay.raw[28:28+lay.pointers[1]-lay.pointers[0]])

button={2:"UP",3:"DOWN",4:"LEFT",5:"RIGHT",6:"MENU",7:"CANCEL",9:"OK",10:"PREV",12:"NEXT"}
def parse(extra):
    ops=[]
    texts=[]
    i=0
    while i<len(extra):
        at=i
        op=extra[i]
        i+=1
        if op==0x11:
            ops.append((at,op,"end"))
            break
        if op==0x10:
            end=extra.index(0xff,i)
            texts.append((at,extra[i:end]))
            i=end+1
            ops.append((at,op,"text"))
            continue
        if op==0:
            args=unpack_from("<H",extra,i)
            i+=2
        elif op==0x12:
            args=unpack_from("<HH",extra,i)
            i+=4
        else:
            args=button[op]
        ops.append((at,op,args))
    assert ops[-1][1]==0x11
    return ops,texts

out={}
font=read_glyph_source(pipeline/"Work/Font-Dialogue")
with image_path(pipeline.parent/"OriginalROM-JP",1).open("rb") as j,image_path(pipeline.parent/"OriginalROM",1).open("rb") as k:
    jp=Disc(j)
    base=Disc(k)
    ko=PatchedDisc(k,(pipeline/"Work/Opening-Translation-Test/FF7-Korean-Revision-Disc1.ppf").read_bytes())
    jpwin=jp.file("INIT","WINDOW.BIN")[1]
    stockwin=base.file("INIT","WINDOW.BIN")[1]
    _,known=field_edits.native_codes(stockwin,jpwin,font)
    slots={bytes.fromhex(code): value for code,value in dialogue_slots(stockwin,packed_dialogue_repertoire(font)).items()}
    shared={raw:review.render([(raw,True)]) for raw in review.identical_glyphs(jpwin,stockwin)}
    reading=shared | slots | known | review.D_ROP_READINGS
    for area in ("MDS7PB_1.DAT","MDS7PB_2.DAT","MDS7_W2.DAT"):
        a,b=event(jp,area),event(ko,area)
        for block, (block_j,block_k) in enumerate(zip(a.extras,b.extras,strict=True)):
            if block_j.startswith(b"AKAO"):
                continue
            orig,seq_j=parse(block_j)
            legacy,seq_k=parse(block_k)
            basic_j=[(code,operand) for _,code,operand in orig]
            basic_k=[(code,operand) for _,code,operand in legacy]
            aligned=basic_j==basic_k
            print("MAP",area,"block",block,"syllable commands",len(seq_j),len(seq_k),"aligned",aligned,"binary-identical",block_j==block_k)
            if not aligned:
                print(" command differences",[t for t in zip(basic_j,basic_k) if t[0]!=t[1]][:5])
            records=[]
            for index,(pos,raw) in enumerate(seq_j):
                raw=bytes(raw)
                japanese=ff7text.decodeKernel(raw,japanese=True)
                print(" JP",index,f"0x{pos:04x}",japanese)
                records.append(dict(index=index,offset=pos,jp=japanese,raw=raw.hex()))
            legacy_records=[]
            for index,(pos,raw) in enumerate(seq_k):
                raw=bytes(raw)
                korean=kernel.show(kernel.Entry(pos,raw,True,set()),reading)
                print(" KR",index,f"0x{pos:04x}",korean)
                legacy_records.append(dict(index=index,offset=pos,ko=korean,raw=raw.hex()))
            out[area,str(block)]=dict(aligned=aligned,left=len(seq_j),right=len(seq_k),rows=records,legacy=legacy_records,ops=orig,legacy_ops=legacy)
Path("work/sector7-tutorial-extract.json").write_text(json.dumps([dict(area=area,block=block,**value) for (area,block),value in out.items()],ensure_ascii=False), encoding="utf-8")
