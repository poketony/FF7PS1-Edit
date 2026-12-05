import json
from struct import pack, pack_into, unpack

from font import psx_pages as pages


LOAD = 0x80010000
SCREEN_X = 32
SCREEN_Y = 12
FIRST_TEXTURE_X = 640
CLUT_Y = 0
CLUT_X = 896
GP0 = 0x1F801810
FRAMEBUFFER_WORDS = pages.IMAGE_WIDTH * pages.IMAGE_HEIGHT // 2
GREEN = 0x0228E038
RED = 0x022830E0


class Program:
    """Encode the few little-endian R3000 opcodes used by the hardware test."""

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


def draw_commands(bank):
    texture_page = (FIRST_TEXTURE_X // 64) + bank // 2
    clut = (CLUT_Y << 6) | ((CLUT_X + 16 * (bank % 2)) >> 4)
    return (
        0xE1000400 | texture_page,
        0x02181410, 0, (240 << 16) | 320,  # RGB555 background 0x0C42
        0x65000000, SCREEN_X | (SCREEN_Y << 16), clut << 16,
        (pages.IMAGE_HEIGHT << 16) | pages.IMAGE_WIDTH,
    )


def upload_commands(textures):
    result = bytearray()
    for page, texture in enumerate(textures):
        result.extend(pack("<3I", 0xA0000000, FIRST_TEXTURE_X + page * 64, (pages.IMAGE_HEIGHT << 16) | 64))
        result.extend(texture)
    result.extend(pack("<3I", 0xA0000000, CLUT_X | (CLUT_Y << 16), 0x00010020))
    result.extend(pages.palette())
    return bytes(result)


def native_commands(x, y, original):
    tpage = (x // 64) | ((y // 256) << 4)
    uv = (x % 64 * 4) | ((y % 256) << 8)
    pos = x | (y << 16)
    dimensions = (12 << 16) | 3

    def upload(tile):
        return (0xA0000000, pos, dimensions, *unpack("<18I", tile), 0x01000000)

    def draw(column, plane):
        clut = (CLUT_Y << 6) | ((CLUT_X + 16 * plane) >> 4)
        return (0x65000000, (SCREEN_X + column * 12) | (SCREEN_Y << 16), uv | (clut << 16), 0x000C000C)

    prefix = (
        0xE1000400 | tpage, 0x02181410, 0, (240 << 16) | 320,
        *upload(original), *draw(0, 0),
        0xA0000000, pos, dimensions,
    )
    suffix = (
        0x01000000, *draw(1, 1), *draw(2, 0),
        *upload(original), *draw(3, 1), *draw(4, 0),
    )
    return prefix, suffix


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


def make_program(banks, textures, show_bank, native_test=None):
    # The program uses saved registers for GPU state while its two routines
    # use only argument and temporary registers.
    gpu, descriptors, remaining, expected = 16, 17, 18, 19
    hash_value, read_mask, prime = 21, 22, 23
    value, count, status = 8, 9, 10
    a0, a1, ra = 4, 5, 31
    program = Program()
    program.emit(0x40806000)  # mtc0 $zero,$12: run the standalone test without interrupts
    program.constant(gpu, GP0)
    for word in (0, 0x03000001, 0x05000000, 0x06C60260, 0x07040010, 0x08000001, 0x04000001):
        program.constant(value, word)
        program.imm(0x2B, value, gpu, 4)
    gpu_init = (0xE3000000, 0xE4000000 | (239 << 10) | 319, 0xE5000000, 0xE6000000)
    program.constant(a0, len(gpu_init))
    program.address(a1, "gpu_init")
    program.call("send")
    upload = upload_commands(textures)
    program.constant(a0, len(upload) // 4)
    program.address(a1, "upload")
    program.call("send")
    if native_test is not None:
        program.address(a0, "new_glyph")
        program.address(a1, "stock_tile")
        program.address(6, "native_upload_payload")
        program.call("merge_tile")

    program.constant(read_mask, 1 << 27)
    program.constant(prime, 0x01000193)
    program.address(descriptors, "descriptors")
    tests = [(draw_commands(bank), pages.fingerprint(plane)) for bank, plane in enumerate(banks)]
    program.constant(remaining, len(tests) + (native_test is not None))
    program.label("check_page")
    program.imm(0x23, a0, descriptors, 0)
    program.imm(0x09, a1, descriptors, 4)
    program.call("send")
    program.imm(0x23, expected, a1, 0)
    program.imm(0x09, descriptors, a1, 4)
    program.constant(a0, 3)
    program.address(a1, "read_command")
    program.call("send")
    program.constant(hash_value, 0x811C9DC5)
    program.constant(count, FRAMEBUFFER_WORDS)
    program.label("wait_for_pixels")
    program.imm(0x23, status, gpu, 4)
    program.emit(0)
    program.reg(0x24, status, status, read_mask)
    program.branch(status, 0, "wait_for_pixels")
    program.imm(0x23, value, gpu, 0)
    program.imm(0x09, count, count, -1)
    program.reg(0x26, hash_value, hash_value, value)
    program.reg(0x19, 0, hash_value, prime)
    program.reg(0x12, hash_value, 0)
    program.branch(count, 0, "wait_for_pixels", equal=False)
    program.branch(hash_value, expected, "failed", equal=False)
    program.imm(0x09, remaining, remaining, -1)
    program.branch(remaining, 0, "check_page", equal=False)

    program.constant(a0, 8)
    program.address(a1, "selected")
    program.call("send")
    program.constant(a0, 3)
    program.address(a1, "pass_bar")
    program.call("send")
    program.branch(0, 0, "show")
    program.label("failed")
    program.constant(a0, 3)
    program.address(a1, "fail_bar")
    program.call("send")
    program.label("show")
    program.constant(value, 0x03000000)
    program.imm(0x2B, value, gpu, 4)
    program.label("stop")
    program.branch(0, 0, "stop")

    program.label("send")
    program.label("wait_for_fifo")
    program.imm(0x23, status, gpu, 4)
    program.emit(0)
    program.shift(2, status, status, 25)
    program.imm(0x0C, status, status, 1)
    program.branch(status, 0, "wait_for_fifo")
    program.imm(0x23, value, a1, 0)
    program.imm(0x09, a1, a1, 4)
    program.imm(0x2B, value, gpu, 0)
    program.imm(0x09, a0, a0, -1)
    program.branch(a0, 0, "wait_for_fifo", equal=False)
    program.reg(0x08, 0, ra)
    program.emit(0)
    if native_test is not None:
        emit_merge_tile(program)

    program.data("gpu_init", pack("<4I", *gpu_init))
    program.data("read_command", pack("<3I", 0xC0000000, SCREEN_X | (SCREEN_Y << 16),
                                      (pages.IMAGE_HEIGHT << 16) | pages.IMAGE_WIDTH))
    program.data("selected", pack("<8I", *draw_commands(show_bank)))
    program.data("pass_bar", pack("<3I", GREEN, (32 << 16) | 16, (176 << 16) | 16))
    program.data("fail_bar", pack("<3I", RED, (32 << 16) | 16, (176 << 16) | 16))
    program.data("descriptors", b"".join(pack(f"<{len(commands) + 2}I", len(commands), *commands, expected)
                                        for commands, expected in tests))
    if native_test is not None:
        x, y, stock, packed, expected = native_test
        prefix, suffix = native_commands(x, y, stock)
        program.emit(len(prefix) + 18 + len(suffix), *prefix)
        program.data("native_upload_payload", bytes(72))
        program.emit(*suffix, expected)
        program.data("stock_tile", stock)
        program.data("new_glyph", packed)
    program.data("upload", upload)
    return program.executable()


def build(source, output, show_bank, native_project=None):
    banks, textures, report = pages.pack_pages(source)
    if not 0 <= show_bank < len(banks):
        raise ValueError(f"select a display bank between 0 and {len(banks) - 1}")
    native_test = None
    if native_project is not None:
        from font import cache_probe

        (x, y, stock, composite, packed), native = cache_probe.prepare(native_project, source)
        expected = cache_probe.expected_screen(stock, composite)
        native_test = (x, y, stock, packed, expected)
        report["native_cache_probe"] = native | {
            "framebuffer_fingerprint": f"{expected:08x}", "merge": "R3000 runtime",
        }
    exe = make_program(banks, textures, show_bank, native_test)
    output.mkdir(parents=True, exist_ok=False)
    (output / "FF7-font-test.exe").write_bytes(exe)
    (output / "textures.4bpp").write_bytes(b"".join(textures))
    (output / "cluts.rgb555").write_bytes(pages.palette())
    report.update({
        "display_bank": show_bank,
        "framebuffer_fingerprints": [f"{pages.fingerprint(bank):08x}" for bank in banks],
        "executable": "FF7-font-test.exe",
    })
    (output / "gpu-test.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return output / "FF7-font-test.exe"
