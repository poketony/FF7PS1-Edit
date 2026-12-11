"""Keep battle title measurement and sprites on the same native WINDOW font banks."""
import gzip
from hashlib import sha256
from struct import pack, unpack_from

from font.psx_test import Program

BASE = 0x800A0000
SPANS = ((0x3C290, 0x3C320), (0x3C3C0, 0x3C620))
ANCHORS = (
    "a758725532650cdb43d1883214ce42075bdad0edd673886e1bb8c88729675c95",
    "f05764cf61730aa01e8ca339f094932977cf4857349f6af553988fd2c82f6dca",
)


def emit_arena_check(p, pointer, flag, base, limit, packet_bytes, fail):
    """Check that this packet fits the current native battle frame's arena."""
    p.constant(flag, 0x800F8764)
    p.imm(0x23, flag, flag, 0)
    p.emit(0)  # R3000 load delay
    p.constant(base, 0x80168000)
    p.branch(flag, 0, "arena_base")
    p.constant(base, 0x80184000)
    p.label("arena_base")
    p.reg(0x2B, flag, pointer, base)
    p.branch(flag, 0, fail, equal=False)
    p.imm(0x0C, flag, pointer, 3)
    p.branch(flag, 0, fail, equal=False)
    p.constant(limit, 0x1C000 - packet_bytes)
    p.reg(0x21, base, base, limit)
    p.reg(0x2B, flag, base, pointer)
    p.branch(flag, 0, fail, equal=False)


def assembler(runtime=None, *, guard_fd_fe=True):
    v0,v1,a0,a1,a2,a3,t0,t1,t2,t3,t4,t5=range(2,14)
    s0,s1,s2,s3,s4,s5,s6,fp,sp=16,17,18,19,20,21,22,30,29
    def jump(p,addr,delay=0): p.emit(0x08000000|(addr>>2&0x03ffffff),delay)
    def load(p,op,dst,src,off=0):p.imm(op,dst,src,off);p.emit(0)
    def add(p,dst,src,n):p.imm(9,dst,src,n)
    def li(p,dst,n):p.imm(0xd,dst,0,n)
    def glyph_table(): return ((0,0x100,0,0),(0xe7,0x100,132,0),(0x1b9,0x110,0,0),
                               (0x2a0,0x110,132,0),(0x372,0x100,132,-64),(0x444,0x110,132,-64))
    m=Program()
    li(m,v0,0xf8); m.branch(v1,v0,'color')
    add(m,t0,v1,-0xfa);m.imm(0xb,t1,t0,5)
    m.branch(t1,0,'plain')
    add(m,t0,t0,1);m.shift(0,t0,t0,1)
    m.address(t1,'metrics')
    m.reg(0x21,t1,t1,t0)
    load(m,0x25,t0,t1)
    add(m,s0,s0,1);load(m,0x24,v1,s0)
    m.reg(0x21,t0,t0,v1);m.reg(0x21,t0,t0,a0)
    m.branch(0,0,'finish')
    m.label('plain');m.reg(0x21,t0,a0,v1)
    m.label('finish');load(m,0x24,v1,t0)
    m.shift(2,v0,v1,5)
    jump(m,0x800dc320)
    m.label("color")
    if runtime is None:
        li(m,t1,1);m.imm(0x28,t1,sp,0x130)
        jump(m,0x800dc32c,0x26100001)
    else:
        jump(m,runtime["battle_title_measure"])
    m.data('metrics',pack('<6H',*(row[0] for row in glyph_table())))
    d=Program()
    li(d,v0,0xf8);d.branch(v1,v0,'color')
    add(d,t0,v1,-0xfa);d.imm(0xb,t1,t0,5)
    d.branch(t1,0,'plain')
    add(d,t0,t0,1);add(d,s0,s0,1);load(d,0x24,v1,s0)
    d.branch(0,0,'glyph')
    d.label('plain');li(d,t0,0)
    d.label('glyph');d.shift(0,t0,t0,3);d.address(t1,'banks');d.reg(0x21,t1,t1,t0)
    load(d,0x25,t0,t1,0);load(d,0x25,a0,t1,2);load(d,0x21,s4,t1,4);load(d,0x21,t5,t1,6);li(d,s5,0)
    d.constant(t1,0x80070628);load(d,0x23,t1,t1)
    d.reg(0x21,t0,t0,t1);d.reg(0x21,t0,t0,v1)
    # Preserve the measured width across the native palette helper.
    load(d,0x24,s1,t0)
    # Same floor(index / 21) and remainder as the original sprite routines.
    li(d,t1,21);d.reg(0x1b,0,v1,t1);d.emit(0,0)
    d.reg(0x12,t2,0);d.reg(0x10,t3,0)
    for reg,dst in ((t2,s4),(t3,s5)):
        d.shift(0,t4,reg,1);d.reg(0x21,t4,t4,reg);d.shift(0,t4,t4,2);d.reg(0x21,dst,dst,t4)
    add(d,a1,s6,0x1f0)
    d.emit(0x0c000000|(0x8004646c>>2&0x3ffffff),0)
    d.reg(0x21,s3,v0);d.branch(t5,0,'ordinary')

    # FD/FE occupy the texture page at VRAM x832 rather than x896.
    # Bundle page switch, raw sprite, and page restore in one ordering-table packet.
    li(d,a0,0);li(d,a1,1);li(d,a2,0x3d)
    d.emit(0x0c000000|(0x80044b9c>>2&0x3ffffff),0)
    d.constant(t5,0x80164070);load(d,0x23,a1,t5)
    if guard_fd_fe:
        emit_arena_check(d, a1, t3, t2, t4, 28, "fd_fe_skip")
    d.constant(t0,0x06000000);d.imm(0x2b,t0,a1,0)
    d.imm(0x2b,v0,a1,4);add(d,v0,v0,1);d.imm(0x2b,v0,a1,24)
    d.constant(t0,0x65000000);d.imm(0x2b,t0,a1,8)
    d.shift(2,t0,s1,5);d.reg(0x21,s2,s2,t0)
    d.imm(0xc,s1,s1,31)
    load(d,0x23,t0,sp,0x120);d.reg(0x21,t0,t0,s2);d.imm(0x29,t0,a1,12)
    load(d,0x23,t0,sp,0x128);add(d,t0,t0,6);d.imm(0x29,t0,a1,14)
    d.imm(0x28,s5,a1,16);d.imm(0x28,s4,a1,17);d.imm(0x29,s3,a1,18)
    d.constant(t0,0x000c000c);d.imm(0x2b,t0,a1,20)
    add(d,t0,a1,28);d.imm(0x2b,t0,t5,0);d.reg(0x21,a0,fp)
    d.emit(0x0c000000|(0x800465cc>>2&0x3ffffff),0)
    d.reg(0x21,s2,s2,s1);jump(d,0x800dc6b4,0x26100001)
    if guard_fd_fe:
        # Keep the glyph's bearing, advance and token consumption, without
        # writing packet words or linking them into the ordering table.
        d.label("fd_fe_skip")
        d.shift(2,t0,s1,5);d.reg(0x21,s2,s2,t0)
        d.imm(0xc,s1,s1,31);d.reg(0x21,s2,s2,s1)
        jump(d,0x800dc6b4,0x26100001)
    d.label('ordinary');d.reg(0x21,v1,s1);jump(d,0x800dc620)
    d.label("color")
    if runtime is None:
        jump(d,0x800dc6b4,0x26100002)
    else:
        jump(d,runtime["battle_title_draw"])
    d.data('banks',b''.join(pack('<HHhh',*row) for row in glyph_table()))
    return tuple(code.binary(BASE+begin).ljust(end-begin,b'\0') for code,(begin,end) in zip((m,d),SPANS))

def runtime_code(address, renderer):
    """Connect the battle title's F8 paths to the resident glyph cache and sprite writer."""
    from font.name_render import PACKET_BYTES

    p = Program()
    v0, v1, a0, a1, a2, a3, t0, t1, t2, t3, t4 = range(2, 13)
    s0, s1, s2, s6, sp, fp = 16, 17, 18, 22, 29, 30

    def jump(target):
        p.emit(0x08000000 | (target >> 2 & 0x03FFFFFF), 0)

    def call(target):
        p.emit(0x0C000000 | (target >> 2 & 0x03FFFFFF), 0)

    def load(op, target, source, offset):
        p.imm(op, target, source, offset)
        p.emit(0)

    p.label("battle_title_measure")
    p.reg(0x21, t4, a0)
    p.reg(0x21, a0, s0)
    call(renderer["find"])
    p.reg(0x21, a0, t4)
    p.branch(v0, 0, "measure_color")
    p.imm(9, s0, s0, 2)
    p.reg(0x21, v0, 0)
    jump(0x800DC320)

    p.label("measure_color")
    p.imm(0x0D, t1, 0, 1)
    p.imm(0x28, t1, sp, 0x130)
    p.imm(9, s0, s0, 1)
    jump(0x800DC32C)

    p.label("battle_title_draw")
    p.reg(0x21, a0, s0)
    call(renderer["find"])
    # The native F8 color command still consumes two bytes.
    p.branch(v0, 0, "draw_color")
    p.reg(0x21, s1, v1)
    p.reg(0x21, a3, v0)

    # The battle frame initializes one of two adjacent 112 KiB primitive arenas.
    # Reserve within the current arena, then let the shared renderer link the packet.
    p.constant(t0, 0x80164070)
    load(0x23, t1, t0, 0)
    emit_arena_check(p, t1, t3, t2, t3, PACKET_BYTES, "draw_advance")
    p.imm(9, t2, t1, PACKET_BYTES)
    p.imm(0x2B, t2, t0, 0)
    p.imm(0x2B, fp, sp, 16)
    p.imm(0x2B, t1, sp, 20)
    load(0x23, a0, sp, 0x120)
    p.reg(0x21, a0, a0, s2)
    load(0x23, a1, sp, 0x128)
    p.imm(9, a1, a1, 6)
    p.imm(9, a2, s6, 0x1F0)
    call(renderer["draw"])

    p.label("draw_advance")
    p.reg(0x21, s2, s2, s1)
    p.imm(9, s0, s0, 3)
    jump(0x800DC6B4)
    p.label("draw_color")
    p.imm(9, s0, s0, 2)
    jump(0x800DC6B4)
    return p.binary(address), {key: address + p.labels[key] * 4
                               for key in ("battle_title_measure", "battle_title_draw")}


def apply(data, runtime):
    if data[8:11] != b"\x1f\x8b\x08":
        raise ValueError("battle title: BATTLE.X gzip header changed")
    raw = gzip.decompress(data[8:])
    if len(raw) != unpack_from("<I", data)[0]:
        raise ValueError("battle title: BATTLE.X raw size differs from its header")
    result = bytearray(raw)
    previous_stock = assembler(guard_fd_fe=False)
    previous_runtime = assembler(runtime, guard_fd_fe=False)
    for (start, end), expected, previous, legacy, replacement in zip(
            SPANS, ANCHORS, previous_stock, previous_runtime, assembler(runtime), strict=True):
        if len(replacement) != end-start:
            raise ValueError("battle title glyph routine exceeds its original code range")
        original = raw[start:end]
        if original not in (previous, legacy, replacement) and sha256(original).hexdigest() != expected:
            raise ValueError("battle title: the original glyph routine changed")
        result[start:end] = replacement
    if result == raw:
        return data
    zipped = gzip.compress(result, compresslevel=9, mtime=0)
    if len(zipped) > len(data)-8:
        raise ValueError("battle title patch exceeds the original BATTLE.X allocation")
    if gzip.decompress(zipped) != result:
        raise ValueError("battle title patch failed its gzip round-trip")
    return data[:8] + zipped.ljust(len(data)-8, b"\0")
