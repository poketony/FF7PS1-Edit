"""In-memory checks of battle title packet boundaries."""
from struct import pack, unpack
from unittest import TestCase

from text import battle_title

try:
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn.mips_const import (
        UC_MIPS_REG_FP, UC_MIPS_REG_PC, UC_MIPS_REG_S0, UC_MIPS_REG_S2,
        UC_MIPS_REG_SP, UC_MIPS_REG_V1,
    )
except ImportError:
    Uc = None


class BattleTitlePacketTest(TestCase):
    def run_packet(self, bank, frame, cursor, *, guard=True):
        if Uc is None:
            self.skipTest("the optional Unicorn package is not installed")
        cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0, 0x200000)
        spans = battle_title.assembler(guard_fd_fe=guard)
        cpu.mem_write(0xDC3C0, spans[1])
        # Stub the palette and draw-mode helpers; AddPrim records the packet
        # address in the OT, so skipped packets must leave the OT untouched.
        for address, code in ((0x44B9C, "0800e0030101023c"),
                              (0x4646C, "0800e00334420234"),
                              (0x465CC, "000085ac0800e00300000000")):
            cpu.mem_write(address, bytes.fromhex(code))

        sp, stream, metrics, ot = 0x801FF000, 0x8008D000, 0x8008E000, 0x8008F000
        for address, value in ((0x800F8764, frame), (0x80164070, cursor),
                               (0x80070628, metrics), (ot, 0x11223344),
                               (sp + 0x120, 5), (sp + 0x128, 8)):
            cpu.mem_write(address & 0x1FFFFF, pack("<I", value))
        cpu.mem_write(stream & 0x1FFFFF, bytes((bank, 1, 0xFF)))
        width = (0x372 if bank == 0xFD else 0x444) + 1
        cpu.mem_write((metrics + width) & 0x1FFFFF, bytes(((2 << 5) | 9,)))
        region = cursor & 0x1FFFFF
        cpu.mem_write(region, b"\xA5" * 40)
        for register, value in ((UC_MIPS_REG_SP, sp), (UC_MIPS_REG_S0, stream),
                                (UC_MIPS_REG_S2, 20), (UC_MIPS_REG_FP, ot),
                                (UC_MIPS_REG_V1, bank)):
            cpu.reg_write(register, value)
        stop = 0x800DC6B4
        cpu.emu_start(0x800DC3C0, stop, count=300)
        self.assertEqual(cpu.reg_read(UC_MIPS_REG_PC), stop)
        return (unpack("<I", cpu.mem_read(0x164070, 4))[0],
                unpack("<I", cpu.mem_read(ot & 0x1FFFFF, 4))[0],
                bytes(cpu.mem_read(region, 40)),
                cpu.reg_read(UC_MIPS_REG_S0), cpu.reg_read(UC_MIPS_REG_S2))

    def test_fd_fe_packets_obey_each_native_arena(self):
        for bank in (0xFD, 0xFE):
            for frame, base in ((0, 0x80168000), (1, 0x80184000)):
                last = base + 0x1C000 - 28
                with self.subTest(bank=bank, frame=frame):
                    self.assertEqual(self.run_packet(bank, frame, last),
                                     self.run_packet(bank, frame, last, guard=False))
                    for cursor in (base - 4, base + 1, last + 4, last + 28):
                        self.assertEqual(self.run_packet(bank, frame, cursor),
                                         (cursor, 0x11223344, b"\xA5" * 40, 0x8008D002, 31))
                    old = self.run_packet(bank, frame, last + 4, guard=False)
                    self.assertEqual(old[0], last + 32)
                    self.assertNotEqual(old[2][24:28], b"\xA5" * 4)
