from pathlib import Path
from hashlib import sha256
import json,sys
p=Path('../Pipeline').resolve();sys.path.insert(0,str(p/'tools'))
from build.current import RELEASE
from common.disc import Disc,PatchedDisc,image_path
from font.psx_pages import read_glyph_source,dialogue_source
from text import world,review
font=read_glyph_source(dialogue_source(p));out=[];hashes={}
for number in (1,2,3):
 with image_path(p.parent/'OriginalROM-JP',number).open('rb') as j,image_path(p.parent/'OriginalROM',number).open('rb') as k:
  jp=Disc(j);ko=PatchedDisc(k,(p.parent/RELEASE/f'FF7-Korean-Revision-Disc{number}.ppf').read_bytes())
  jdata=jp.file(*world.ASSET)[1];kdata=ko.file(*world.ASSET)[1]
  jwindow=jp.file('INIT','WINDOW.BIN')[1];kwindow=ko.file('INIT','WINDOW.BIN')[1]
  _,reading,_=world.fonts(kwindow,jwindow,font)
  jscript=world.reviewed_scripts(jp);kscript=world.reviewed_scripts(ko)
  hashes[number]={'original':sha256(jdata).hexdigest(),'patched':sha256(kdata).hexdigest()}
  def refs(scripts,index):
   return [{'file':n,'offset':hex(at),'type':'choice' if opcode==world.CHOICE else 'message','window':loc[-4:] if loc else None} for n,(*_,calls) in scripts.items() for at,opcode,loc in calls.get(index,())]
  for index,(ja,ka) in enumerate(zip(world.strings(world.module(jdata)),world.strings(world.module(kdata)),strict=True)):
   out.append({'index':index,'disc':number,'japanese':world.display(ja),'korean':world.display(ka,reading),'japanese_hex':review.join_bytes(ja),'patched_hex':review.join_bytes(ka),'original_references':refs(jscript,index),'patched_references':refs(kscript,index)})
w=Path('work')
(w/'world-current-lines.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in out),encoding='utf-8')
(w/'world-current-summary.json').write_text(json.dumps(hashes,ensure_ascii=False,indent=2),encoding='utf-8')
print('world entries',len(out),'each disc',len(out)//3)
for r in out:
 if r['disc']==1:print(r['index'],r['japanese'].replace('\n','↵'),' | ',r['korean'].replace('\n','↵'),'uses',len(r['original_references']))
