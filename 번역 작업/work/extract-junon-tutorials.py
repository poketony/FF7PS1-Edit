from pathlib import Path
from struct import unpack_from
from hashlib import sha256
import json,sys,re
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(p/"tools"))
from common.disc import Disc,PatchedDisc,image_path
from build.current import RELEASE
from font.psx_pages import dialogue_source,read_glyph_source
from font.field_runtime import glyph_characters,read_field_glyphs
from text.legacy_codebook import large_reading
from text import review,field_edits,kernel
from text.ff7tools import field,ff7text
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

font=read_glyph_source(dialogue_source(p))
number=int(sys.argv[1])
records=[]
with image_path(p.parent/"OriginalROM-JP",number).open("rb")as j,image_path(p.parent/"OriginalROM",number).open("rb")as k:
 jp=Disc(j);base=Disc(k);ko=PatchedDisc(k,(p.parent/RELEASE/f"FF7-Korean-Revision-Disc{number}.ppf").read_bytes())
 jwin=jp.file("INIT","WINDOW.BIN")[1];stockwin=base.file("INIT","WINDOW.BIN")[1]
 native=large_reading(stockwin,jwin,font,p/"원본자료/한글패치-인코딩/ff7K(PS).tbl")
 glyphs=glyph_characters(font,field_edits.with_japanese_capitals(font,jwin))
 for area in ["MDS7_W2.DAT","JUNPB_2.DAT"]:
  lays=[review.read_field(d.file("FIELD",area)[1])for d in [jp,ko]]
  events=[field.EventSection(q.raw[28:28+q.pointers[1]-q.pointers[0]])for q in lays]
  reading=native|read_field_glyphs(lays[1].raw,glyphs)
  for block,(bj,bk)in enumerate(zip(events[0].extras,events[1].extras,strict=True)):
   if bj.startswith(b"AKAO"):continue
   opsj,tj=parse(bj);opsk,tk=parse(bk)
   rows=[];current=[]
   for i,(pos,raw)in enumerate(tj):rows.append({'index':i,'offset':pos,'japanese':ff7text.decodeKernel(bytes(raw),japanese=True),'hex':bytes(raw).hex(' ').upper()})
   for i,(pos,raw)in enumerate(tk):
    text=kernel.show(kernel.Entry(pos,bytes(raw),True,set()),reading)
    current.append({'index':i,'offset':pos,'korean':text,'hex':bytes(raw).hex(' ').upper(),'unknown':re.findall(r'<[0-9A-F]+>',text or '')})
   aligned=[(op,arg)for _,op,arg in opsj]==[(op,arg)for _,op,arg in opsk]
   records.append({'field':area,'block':block,'discs':[number],'source_sha256':sha256(bj).hexdigest(),'current_sha256':sha256(bk).hexdigest(),'source_ops':opsj,'current_ops':opsk,'source_rows':rows,'current_rows':current,'ops_aligned':aligned})
   print(area,'BLOCK',block,'SOURCE',len(rows),'CURRENT',len(current),'OPS ALIGNED',aligned,'UNKNOWN',sum(len(q['unknown'])for q in current))
Path(f"work/junon-native-tutorial-disc{number}.json").write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
