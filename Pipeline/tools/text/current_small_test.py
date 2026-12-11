"""Narrow real-data/MIPS regression for current-codec8px menu connections."""
import gzip
import json
from pathlib import Path
from struct import pack,unpack_from

from common.disc import Disc,image_path
from font.psx_pages import dialogue_source,read_glyph_source
from text import menu_catalog as catalog,menu_ui,kernel,command_ui


def verify(project):
    from unicorn import Uc,UC_ARCH_MIPS,UC_MODE_MIPS32,UC_MODE_LITTLE_ENDIAN,UC_HOOK_CODE
    from unicorn import mips_const as reg
    from font.small_font_codebook import NativeSmall,BASE,STACK,STOP
    project=Path(project)
    font=read_glyph_source(dialogue_source(project/'Pipeline'))
    small,mixed,custom,leaf=0x80070000,0x80070100,0x80070200,0x80070300
    report={'menus':[], 'shim_cases':0, 'commands':[]}
    for number in (1,2,3):
        with image_path(project/'OriginalROM',number).open('rb') as ks,image_path(project/'OriginalROM-JP',number).open('rb') as js:
            ko,jp=Disc(ks),Disc(js)
            from font import name_runtime
            from text.field_edits import native_codes
            window,reference_window=ko.file('INIT','WINDOW.BIN')[1],jp.file('INIT','WINDOW.BIN')[1]
            native,_=native_codes(window,reference_window,font)
            charset=name_runtime.build_charset(native,dialogue_source(project/'Pipeline'),reference_window)
            codes,metric=catalog.font_context(window,reference_window,font,
                                             {c:charset.codes[c] for c in catalog.EXTENDED_MENU_GLYPHS})
            prepared={(folder,name):data for folder,name,data in menu_ui.edits_for_disc(project,number,ko,font=font)}
            for asset in dict.fromkeys(slot.asset for slot in catalog.SLOTS):
                key=catalog.asset_path(asset,number)
                stock=ko.file(*key)[1]
                raw=prepared.get(key,stock)
                reference=jp.file(*key)[1]
                if asset=='BATTLE.X':raw,reference,stock=(gzip.decompress(data[8:]) for data in (raw,reference,stock))
                raw=bytearray(raw)
                if asset=='NAMEMENU.MNU':
                    for at,text in ((0x8EAC,'이전'),(0x8EB4,'다음'),(0x8EBC,'영숫자')):
                        word=b''.join(codes[c] for c in text)+b'\xff';raw[at:at+8]=word.ljust(8,b'\0')
                view_path=project/'Pipeline/편집할 파일'/catalog.edit_path(asset)
                view=catalog.default_view(asset);view.update(json.loads(view_path.read_text(encoding='utf-8-sig')))
                result=catalog.apply_asset(asset,bytes(raw),reference,stock,codes,metric,view,
                                            mixed_draw_address=mixed,current_small_draw=small,custom_button_draw_address=custom)
                for address in catalog.CALLS.get(asset,()):
                    at=catalog._call_offset(asset,address,result)
                    target=0x80027300 if asset=='SHOPMENU.MNU' and address in (0x230C,0x281C) else custom if asset=='CNFGMENU.MNU' and address==0xE18 else small
                    assert unpack_from('<I',result,at)[0]==0x0C000000|(target>>2&0x3FFFFFF)
                if asset=='CNFGMENU.MNU':
                    for at in (0x1DA8,0x1DC4,0x1DE0):assert result[at:at+28]==stock[at:at+28]
                for (which,source), (at,original_x,_) in catalog.BONUS_LAYOUTS.items():
                    if which==asset:assert unpack_from('<I',result,at)[0]==0x34040000|original_x
                # Known original12 consumers remain their exact native renderer.
                large_calls={'ROOT':(0x80021E7C,0x80021DD8),'MGICMENU.MNU':(0x0508,0x05A4,0x05D8,0x0604),
                             'SHOPMENU.MNU':(0x1DA0,0x1C4C,0x06CC),'EQIPMENU.MNU':(0x2100,)}
                for address in large_calls.get(asset,()):
                    at=catalog._call_offset(asset,address,result);assert result[at:at+4]==stock[at:at+4]==pack('<I',0x0C009BBC)
                if asset=='BATTLE.X':
                    packed=ko.file(*key)[1];compressed=gzip.compress(result,compresslevel=9,mtime=0)
                    assert len(compressed)<=len(packed)-8
                    result=packed[:8]+compressed+bytes(len(packed)-8-len(compressed))
                patched,detail=command_ui.patch_asset(asset,result,small,leaf)
                for at in command_ui.MENU_DRAW_CALLS.get(asset,()):assert unpack_from('<I',patched,at)[0]==0x0C000000|(small>>2&0x3FFFFFF)
                report['menus'].append({'disc':number,'asset':asset,'calls':len(catalog.CALLS.get(asset,()))})
            plans=kernel.load_manifest(project/'Pipeline/편집할 파일/INIT/KERNEL.BIN.json')
            after=kernel.edit_asset(project,number,ko,font,plans[number],defaults=True)[2]
            source=kernel.archive(ko.file('INIT','KERNEL.BIN')[1]);actual=kernel.archive(after)
            assert len(after)==20312 and len(actual[17].data)==198
            texts=command_ui.command_texts(project);assert command_ui.native_limit_text(texts)==bytes.fromhex('887E663FFF')
            expected=command_ui.command_current_encoding(kernel.archive(jp.file('INIT','KERNEL.BIN')[1])[17].data,source[17].data,texts,codes)
            assert actual[17].data==expected
            cpu=NativeSmall(ko.file(None,f'SLPS_010.{56+number}')[1]).cpu
            text=bytearray();offsets=[]
            for chunk in actual[9:]:offsets.append(len(text));text.extend(chunk.data)
            cpu.mem_write(0x63524,bytes(text));cpu.mem_write(0x69324,pack('<18H',*offsets))
            entries=kernel.strings(actual[17].data,32,True)
            for index,entry in enumerate(entries):
                for register,value in ((reg.UC_MIPS_REG_A0,5),(reg.UC_MIPS_REG_A1,index),
                                       (reg.UC_MIPS_REG_A2,8),(reg.UC_MIPS_REG_RA,STOP),(reg.UC_MIPS_REG_SP,STACK)):
                    cpu.reg_write(register,value)
                cpu.emu_start(0x80015224,STOP,count=100000)
                pointer=cpu.reg_read(reg.UC_MIPS_REG_V0)
                assert bytes(cpu.mem_read(pointer-BASE,len(entry.raw)+1))==entry.raw+b'\xff'
            original=ko.file('BATTLE','BATTLE.X')[1];battle,detail=command_ui.patch_asset('BATTLE.X',original,small,leaf)
            before_raw,after_raw=map(lambda data:gzip.decompress(data[8:]),(original,battle))
            start,end=(a-0x800A0000 for a in command_ui.LIMIT_LOOP)
            assert before_raw[start:end]==after_raw[start:end]
            assert len(battle)==len(original)
            report['commands'].append({'disc':number,'command_bytes':198,'kernel_bytes':len(after),
                                       'battle_calls':len(detail['changed_calls']),'native_getter_cases':32,
                                       'rainbow_unchanged':True})
    # Execute the actual generated dispatch programs. They may clobber v0/v1 only.
    for make,cases in ((catalog.mixed_draw_program,[(0x801D8574,small),(0x801D8584,0x80027300),(0x801D8614,small),
                                                   (0x801D8624,0x80027300),(0x801D61D4,small),(0x801D61E4,0x80027300),
                                                   (0x801D6274,small),(0x801D6284,0x80027300),(0x80063524,0x80027300)]),
                       (catalog.custom_button_draw_program,[(0x801D1FD8,small),(0x801D1F30,small),(0x801D1F68,small)])):
        address=0x80071000;code=make(address,small)
        for pointer,target in cases:
            cpu=Uc(UC_ARCH_MIPS,UC_MODE_MIPS32|UC_MODE_LITTLE_ENDIAN);cpu.mem_map(0,0x200000);cpu.mem_write(address-0x80000000,code)
            args=(12,34,pointer,6)
            for register,value in zip((reg.UC_MIPS_REG_A0,reg.UC_MIPS_REG_A1,reg.UC_MIPS_REG_A2,reg.UC_MIPS_REG_A3),args):cpu.reg_write(register,value)
            cpu.reg_write(reg.UC_MIPS_REG_RA,0x801F0000);cpu.reg_write(reg.UC_MIPS_REG_SP,0x801FE000);cpu.reg_write(reg.UC_MIPS_REG_GP,0x80062B94)
            seen=[]
            def hit(current,pc,size,user):
                if pc in (small,0x80027300):
                    seen.append((pc,tuple(current.reg_read(r) for r in (reg.UC_MIPS_REG_A0,reg.UC_MIPS_REG_A1,reg.UC_MIPS_REG_A2,reg.UC_MIPS_REG_A3))));current.emu_stop()
            cpu.hook_add(UC_HOOK_CODE,hit);cpu.emu_start(address,0x801F0000,count=1000)
            assert seen==[(target,args)] and cpu.reg_read(reg.UC_MIPS_REG_SP)==0x801FE000 and cpu.reg_read(reg.UC_MIPS_REG_GP)==0x80062B94
            report['shim_cases']+=1
    report['menu_assets']=len(report['menus']);report['native_calls_verified']=sum(item['calls'] for item in report['menus'])
    return report


if __name__=='__main__':
    print(json.dumps(verify(Path(__file__).resolve().parents[3]),ensure_ascii=False))
