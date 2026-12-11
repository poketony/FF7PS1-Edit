"""Exercise the native MIM upload tail without issuing GPU commands."""
from struct import pack, unpack
from unittest import TestCase

from font.field_runtime import MIM_UPLOAD_SYNC, MIM_UPLOAD_TAIL, guard_mim_upload

try:
    from unicorn import Uc, UC_ARCH_MIPS, UC_HOOK_CODE, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn.mips_const import (
        UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3,
        UC_MIPS_REG_PC, UC_MIPS_REG_RA, UC_MIPS_REG_SP, UC_MIPS_REG_V0,
    )
except ImportError:
    Uc = None


class FieldTextureGuardTest(TestCase):
    def run_uploads(self, third):
        if Uc is None:
            self.skipTest("the optional Unicorn package is not installed")
        cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0, 0x200000)
        cpu.mem_write(MIM_UPLOAD_TAIL & 0x1FFFFF, guard_mim_upload())
        sp = 0x801FF000
        cpu.reg_write(UC_MIPS_REG_SP, sp)
        # These are the native globals already parsed from the two MIM
        # texture headers: width is doubled for LoadTImage(mode=1).
        cpu.mem_write(0xD6F08, pack("<II5H", 0x80129618, 327692, 384, 0, 1280, 256, 0xFFFF))
        cpu.mem_write(0xD6F38, pack("<II5H", 0x80179624, *third, 0xFFFF))
        trace = []

        def record(c, pc, size, data):
            if pc == MIM_UPLOAD_SYNC:
                c.emu_stop()  # both branches rejoin the original final sync here
                return
            if pc == 0x800434F8:
                args = tuple(c.reg_read(reg) for reg in
                             (UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3))
                trace.append(args + unpack("<3I", c.mem_read((sp & 0x1FFFFF) + 0x10, 12)))
            elif pc == 0x80043C10:
                trace.append(("sync", c.reg_read(UC_MIPS_REG_A0)))
            else:
                return
            c.reg_write(UC_MIPS_REG_V0, 0x100 + len(trace))
            c.reg_write(UC_MIPS_REG_PC, c.reg_read(UC_MIPS_REG_RA))

        cpu.hook_add(UC_HOOK_CODE, record)
        cpu.emu_start(MIM_UPLOAD_TAIL, MIM_UPLOAD_SYNC + 8, count=150)
        self.assertEqual(cpu.reg_read(UC_MIPS_REG_PC), MIM_UPLOAD_SYNC)
        return trace, unpack("<H", cpu.mem_read(0xD6F48, 2))[0]

    def test_valid_and_missing_third_texture_keep_native_flow(self):
        main = (0x80129618, 1, 0, 384, 0, 1280, 256)
        self.assertEqual(self.run_uploads((98316, 384, 256, 384, 256)),
                         ([main, ("sync", 0), (0x80179624, 1, 0, 384, 256, 384, 256)], 0x103))
        self.assertEqual(self.run_uploads((0, 0, 0, 0, 0)), ([main], 0xFFFF))
        self.assertEqual(self.run_uploads((1048588, 0, 0, 2048, 512))[0][-1],
                         (0x80179624, 1, 0, 0, 0, 2048, 512))

    def test_malformed_third_texture_cannot_reach_gpu(self):
        main = (0x80129618, 1, 0, 384, 0, 1280, 256)
        # First row is the actual malformed third-block metadata from MTCRL_0.
        for header in ((0x37443B3A, 0x7221, 0x2182, 0x4A6E, 0x0988),
                       (12, 0, 0, 0, 256), (12, 0, 0, 384, 0),
                       (12, 0, 0, 2050, 256), (12, 0, 0, 384, 513)):
            with self.subTest(header=header):
                self.assertEqual(self.run_uploads(header), ([main, ("sync", 0)], 0xFFFF))
