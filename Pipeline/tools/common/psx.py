"""R3000 code generation and GPU helpers shared by patches and hardware tests."""
from struct import pack, pack_into, unpack


LOAD = 0x80010000
ADD_PRIM = 0x800465CC
POLY_PTR = 0x80062DA4

# Original Japanese executable entry points, before resident hooks.
LARGE_DRAW = 0x80026EF0
SMALL_GLYPH = 0x80027038
SMALL_DRAW = 0x80027300


def jump(address, link=False):
    return (0x0C000000 if link else 0x08000000) | ((address >> 2) & 0x03FFFFFF)


def jal(address):
    return jump(address, link=True)


class Program:
    """Encode the few little-endian R3000 opcodes used by the patches and hardware tests."""

    def __init__(self):
        self.words = []
        self.labels = {}
        self.references = []

    def emit(self, *words):
        self.words.extend(words)

    def label(self, name):
        self.labels[name] = len(self.words)

    def data(self, name, data):
        self.label(name)
        self.emit(*unpack(f"<{len(data) // 4}I", data))

    def imm(self, op, target, source, value):
        self.emit((op << 26) | (source << 21) | (target << 16) | (value & 0xFFFF))

    def reg(self, function, target, left, right=0):
        self.emit((left << 21) | (right << 16) | (target << 11) | function)

    def shift(self, function, target, source, amount):
        self.emit((source << 16) | (target << 11) | (amount << 6) | function)

    def constant(self, target, value):
        self.imm(0x0F, target, 0, value >> 16)
        self.imm(0x0D, target, target, value)

    def address(self, target, label):
        self.references.append(("absolute", len(self.words), label))
        self.constant(target, 0)

    def branch(self, left, right, label, equal=True):
        self.references.append(("relative", len(self.words), label))
        self.imm(4 if equal else 5, right, left, 0)
        self.emit(0)

    def call(self, label):
        self.references.append(("jal", len(self.words), label))
        self.emit(3 << 26, 0)

    def binary(self, load):
        words = self.words.copy()
        for mode, slot, label in self.references:
            address = load + self.labels[label] * 4
            if mode == "absolute":
                words[slot] |= address >> 16
                words[slot + 1] |= address & 0xFFFF
            elif mode == "relative":
                delta = self.labels[label] - slot - 1
                if not -32768 <= delta <= 32767:
                    raise ValueError("test branch exceeds MIPS range")
                words[slot] |= delta & 0xFFFF
            else:
                words[slot] |= address >> 2 & 0x03FFFFFF
        return pack(f"<{len(words)}I", *words)

    def executable(self):
        payload = self.binary(LOAD)
        payload = payload.ljust((len(payload) + 2047) & ~2047, b"\0")
        header = bytearray(2048)
        header[:8] = b"PS-X EXE"
        pack_into("<4I", header, 0x10, LOAD, 0, LOAD, len(payload))
        pack_into("<I", header, 0x30, 0x801FFF00)
        return header + payload


def emit_merge_tile(program):
    """Convert one 12×12 glyph in RAM into the upper plane of a native GPU tile."""
    a0, a1, a2 = 4, 5, 6
    source, old, result, partial, count = 8, 9, 10, 11, 12
    program.label("merge_tile")
    program.constant(count, 36)
    program.label("merge_four_pixels")
    program.imm(0x24, source, a0, 0)  # lbu one 2bpp byte, or four pixels
    program.imm(0x25, old, a1, 0)  # lhu one 4bpp word, or the same four pixels
    program.imm(0x0C, result, source, 3)
    program.shift(0, result, result, 2)
    for mask, amount in ((0x0C, 4), (0x30, 6), (0xC0, 8)):
        program.imm(0x0C, partial, source, mask)
        program.shift(0, partial, partial, amount)
        program.reg(0x25, result, result, partial)
    program.imm(0x0C, old, old, 0x3333)
    program.reg(0x25, result, result, old)
    program.imm(0x29, result, a2, 0)  # sh into the GPU upload payload
    for pointer, delta in ((a0, 1), (a1, 2), (a2, 2), (count, -1)):
        program.imm(0x09, pointer, pointer, delta)
    program.branch(count, 0, "merge_four_pixels", equal=False)
    program.reg(0x08, 0, 31)
    program.emit(0)
