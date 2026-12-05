from pathlib import Path
from struct import unpack_from
from hashlib import sha256
import json,sys
p=Path("C:/Users/JO/Desktop/FF7PS1-Edit/Pipeline")
sys.path.insert(0,str(p/"tools"))
from build.current import RELEASE
from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from text import scene,review
from text.ff7tools import field
areas=["UJUNON1.DAT","UJUNON2.DAT","UJUNON3.DAT","UJUNON4.DAT","UJUNON5.DAT","PRISILA.DAT","JUMIN.DAT","UJUN_W.DAT"]
report={}
for disc_no in (1,2,3):
    report[str(disc_no)]={}
    with image_path(p.parent/"OriginalROM-JP",disc_no).open("rb") as handle:
        d=Disc(handle)
        for name in areas:
            raw=d.file("FIELD",name)[1];lay=review.read_field(raw)
            start=28+lay.pointers[5]-lay.pointers[0];end=28+lay.pointers[6]-lay.pointers[0];enc=lay.raw[start:end]
            assert len(enc)==48,(name,len(enc))
            tables=[sorted({value & 0x3ff for value in unpack_from("<11H",enc,base+2) if value >> 10}) for base in (0,24) if enc[base]]
            ev=lay.raw[28:28+lay.pointers[1]-lay.pointers[0]];_,actors,_,table,extras=unpack_from("<HBBHH",ev);first=32+actors*72+extras*4
            disasm=field.disassemble(ev[first:table],first)
            calls=[line for line in disasm.splitlines() if "batle " in line or "mgame " in line]
            report[str(disc_no)][name]={"original_sha256":sha256(raw).hexdigest(),"active_encounter_tables":tables,"script_battle_or_minigame_calls":calls}
            if name=="UJUNON2.DAT":
                assert bytes(lay.raw[28+0x05bd:28+0x05c1])==bytes.fromhex("70 00 e0 01")
                Path("work/ujunon2-scripts.txt").write_text(disasm,encoding="utf-8")
for name in areas:
    assert report['1'][name]['active_encounter_tables']==report['2'][name]['active_encounter_tables']==report['3'][name]['active_encounter_tables']
    assert report['1'][name]['script_battle_or_minigame_calls']==report['2'][name]['script_battle_or_minigame_calls']==report['3'][name]['script_battle_or_minigame_calls']
formations={480}
for info in report['1'].values():
    for ids in info['active_encounter_tables']:formations.update(ids)
assert formations=={480},formations
report['selected_formations']=sorted(formations)
report['naming_note']='Native disassembler mnemonic is batle, not battle; exact original bytes checked.'
Path('work/lower-junon-encounters.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
out=Path('work/lower-junon-battle')
scene.export(p.parent,out,read_glyph_source(dialogue_source(p)),formations=sorted(formations),revision=p.parent/RELEASE)
rows=[json.loads(s) for s in (out/'scene-lines.jsonl').read_text(encoding='utf-8').splitlines()]
for r in rows:print(r['discs'],r['scene'],r['kind'],r['slot'],r['entity_id'],r['japanese'],'=>',r['korean'],r['formations'])
print('ROWS',len(rows),'SELECTED',sorted(formations))
