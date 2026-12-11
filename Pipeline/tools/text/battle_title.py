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


def assembler():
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
    m.label('color');li(m,t1,1);m.imm(0x28,t1,sp,0x130)
    jump(m,0x800dc32c,0x26100001)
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
    d.label('ordinary');d.reg(0x21,v1,s1);jump(d,0x800dc620)
    d.label('color');jump(d,0x800dc6b4,0x26100002)
    d.data('banks',b''.join(pack('<HHhh',*row) for row in glyph_table()))
    return tuple(code.binary(BASE+begin).ljust(end-begin,b'\0') for code,(begin,end) in zip((m,d),SPANS))

def apply(data):
    if data[8:11] != b"\x1f\x8b\x08":
        raise ValueError("battle title: BATTLE.X gzip header changed")
    raw = gzip.decompress(data[8:])
    if len(raw) != unpack_from("<I", data)[0]:
        raise ValueError("battle title: BATTLE.X raw size differs from its header")
    result = bytearray(raw)
    for (start, end), expected, replacement in zip(SPANS, ANCHORS, assembler(), strict=True):
        if len(replacement) != end-start:
            raise ValueError("battle title glyph routine exceeds its original code range")
        original = raw[start:end]
        if original != replacement and sha256(original).hexdigest() != expected:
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
