"""Page-cache CPU checks with GPU transfers mocked; no gameplay or ROM writes."""

from pathlib import Path
from struct import pack, unpack, unpack_from

from common.disc import Disc, image_path
from font import name_keyboard_ext as ext, name_page_cache as cache, name_runtime
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import window_sections
from text.field_edits import native_codes


def verify(project, charset=None, characters=None):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
    from unicorn import mips_const as reg

    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        window = Disc(stream).file("INIT", "WINDOW.BIN")[1]
    if charset is None:
        with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
            japanese = Disc(stream).file("INIT", "WINDOW.BIN")[1]
        source = dialogue_source(project / "Pipeline")
        codes, _ = native_codes(window, japanese, read_glyph_source(source))
        charset = name_runtime.build_charset(codes, source, japanese)
    if characters is None:
        characters = ext.ordered_characters(charset)
    metrics = window_sections(window)[-1]
    texture = window_sections(window)[2]
    header = 8 + unpack_from("<I", texture, 8)[0]
    _, left, top, width_words, height = unpack_from("<I4H", texture, header)
    assert (left, top, width_words, height) == (832, 388, 64, 120)
    pixels = texture[header + 12:]
    original = {}
    for slot in range(210):
        x, y = slot % 21 * 3, slot // 21 * 12
        original[slot] = b"".join(pixels[(y + row) * 128 + x * 2:(y + row) * 128 + x * 2 + 6]
                                   for row in range(12))
    vram = dict(original)
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    base = 0x80000000
    metric_ram = 0x800A0000
    stop, stack = 0x80081000, 0x801FF000
    protected = (2, 5, 8, 0xB3)
    blocks = cache.programs(protected)
    for address, code, limit in blocks:
        assert address + len(code) <= limit
        cpu.mem_write(address - base, code)
    cpu.mem_write(ext.LOOKUP - base, ext.lookup_program())
    cpu.mem_write(ext.KEY_TABLE - base, ext.key_words(characters, charset))
    cpu.mem_write(ext.RARE_DATA - base, charset.records)
    cpu.mem_write(ext.FONT_WIDTH_POINTER - base, pack("<I", metric_ram))
    cpu.mem_write(metric_ram - base, metrics)
    calls = []
    temp_regs = [getattr(reg, "UC_MIPS_REG_" + name) for name in
                 ("A0", "A1", "A2", "A3", "T0", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "V1")]
    def external(current, pc, size, user):
        if pc not in (ext.STORE_IMAGE, ext.LOAD_IMAGE, ext.DRAW_SYNC):
            return
        args = [current.reg_read(getattr(reg, "UC_MIPS_REG_A" + str(i))) for i in range(2)]
        if pc == ext.DRAW_SYNC:
            assert args[0] == 0
            calls.append(("sync",))
        else:
            x, y, w, h = unpack("<4h", bytes(current.mem_read(args[0] - base, 8)))
            assert w == 3 and h == 12
            assert (x - 832) % 3 == 0 and (y - 388) % 12 == 0
            slot = (y - 388) // 12 * 21 + (x - 832) // 3
            assert cache.FIRST_SLOT <= slot <= cache.LAST_SLOT, slot
            if pc == ext.STORE_IMAGE:
                current.mem_write(args[1] - base, vram[slot])
                calls.append(("store", slot))
            else:
                vram[slot] = bytes(current.mem_read(args[1] - base, 72))
                calls.append(("load", slot))
        returned = current.reg_read(reg.UC_MIPS_REG_RA)
        for i, register in enumerate(temp_regs):
            current.reg_write(register, 0xBA000000 + i)
        current.reg_write(reg.UC_MIPS_REG_V0, 0)
        current.reg_write(reg.UC_MIPS_REG_PC, returned)
    for address in (ext.STORE_IMAGE, ext.LOAD_IMAGE, ext.DRAW_SYNC):
        cpu.hook_add(UC_HOOK_CODE, external, begin=address, end=address)

    saved = [getattr(reg, "UC_MIPS_REG_" + name) for name in
             ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "FP")]
    canaries = {register: 0x12340000 + n for n, register in enumerate(saved)}
    def run(entry, value=0):
        for register, expected in canaries.items():
            cpu.reg_write(register, expected)
        cpu.reg_write(reg.UC_MIPS_REG_A0, value)
        cpu.reg_write(reg.UC_MIPS_REG_SP, stack)
        cpu.reg_write(reg.UC_MIPS_REG_GP, 0x80070000)
        cpu.reg_write(reg.UC_MIPS_REG_RA, stop)
        cpu.emu_start(entry, stop, count=2_000_000)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) == stop, hex(cpu.reg_read(reg.UC_MIPS_REG_PC))
        assert cpu.reg_read(reg.UC_MIPS_REG_SP) == stack
        assert all(cpu.reg_read(register) == value for register, value in canaries.items())
        return cpu.reg_read(reg.UC_MIPS_REG_V0)

    def word(raw):
        return int.from_bytes((raw + b"\xFF" * 4)[:4], "little")
    def count():
        return unpack_from("<I", bytes(cpu.mem_read(ext.CACHE_COUNT - base, 4)))[0]
    def name(raw):
        assert len(raw) <= ext.PARTY_NAME_BYTES
        cpu.mem_write(ext.NAME_BUFFER - base, raw.ljust(ext.PARTY_NAME_BYTES + 1, b"\xFF"))
    def current():
        n = count()
        assert n <= cache.MAX_CACHE
        rows = bytes(cpu.mem_read(ext.BACKUPS - base, n * cache.BACKUP_BYTES))
        result = {}
        for at in range(0, len(rows), cache.BACKUP_BYTES):
            slot, width, ordinal = unpack_from("<BBH", rows, at)
            assert slot not in result and slot not in protected and slot != 0
            assert width == metrics[ext.FE_WIDTH_START + slot]
            assert rows[at + 4:at + cache.BACKUP_BYTES] == original[slot]
            record = charset.records[ordinal * 37:(ordinal + 1) * 37]
            merged = vram[slot]
            assert all(a & 0x33 == b & 0x33 for a, b in zip(merged, original[slot]))
            high = [((byte >> shift) & 15) >> 2 for byte in merged for shift in (0, 4)]
            expected = [(byte >> shift) & 3 for byte in record[:36] for shift in (0, 2, 4, 6)]
            assert high == expected, (slot, ordinal)
            assert cpu.mem_read(metric_ram - base + ext.FE_WIDTH_START + slot, 1)[0] == record[36]
            result[slot] = ordinal
        for slot in set(original) - set(result):
            assert vram[slot] == original[slot], ("native tile changed", slot)
        return result

    native_seen = 0
    # FE01 in the pending name must never become a page alias.
    pending = b"\xFE\x01" + name_runtime.encode_rare(0)
    name(pending)
    before_name = bytes(cpu.mem_read(ext.NAME_BUFFER - base, 7))
    for page in range(ext.HANGUL_PAGES):
        cpu.mem_write(ext.PAGE_NUMBER - base, bytes((page,)))
        assert run(ext.CACHE_INIT) == 1
        active = current()
        assert 1 not in active and vram[1] == original[1]
        assert bytes(cpu.mem_read(ext.NAME_BUFFER - base, 7)) == before_name
        aliases = unpack("<90H", bytes(cpu.mem_read(ext.KEY_ALIASES - base, 180)))
        for index, value in enumerate(aliases):
            position = page * 90 + index
            raw = charset.codes[characters[position]]
            assert len(raw) in (1, 2)
            assert value == int.from_bytes(raw.ljust(2, b"\xFF"), "little")
            if raw[0] == 0xFE and 1 <= raw[1] <= 0xB3:
                assert raw[1] not in active
            native_seen += 1
        text = bytes(cpu.mem_read(ext.NAME_TEXT - base, 7)).split(b"\xFF", 1)[0]
        assert text[:2] == b"\xFE\x01"
        assert len(text) == 4 and active[text[3]] == 0
        before_calls = len(calls)
        before_count = count()
        assert run(ext.CACHE_INIT) == 0
        assert len(calls) == before_calls and count() == before_count
        assert run(ext.CACHE_ADD, word(name_runtime.encode_rare(0))) == word(text[2:4])
        assert len(calls) == before_calls and count() == before_count
    assert native_seen == ext.HANGUL_KEYS

    # A pending-name edit invalidates the page even when its page number stays.
    name(name_runtime.encode_rare(1179) * 2)
    assert run(ext.CACHE_INIT) == 1
    active = current()
    text = bytes(cpu.mem_read(ext.NAME_TEXT - base, 7)).split(b"\xFF", 1)[0]
    assert len(text) == 4 and text[:2] == text[2:]
    assert active[text[1]] == 1179
    assert run(ext.CACHE_ADD, word(b"\xFE\x01")) == word(b"\xFE\x01")
    assert run(ext.CACHE_ADD, word(b"\xB4")) == word(b"\xB4")
    name(b"\xB4" * 6)
    assert run(ext.CACHE_INIT) == 1
    assert bytes(cpu.mem_read(ext.NAME_TEXT - base, 7)) == b"\xB4" * 6 + b"\xFF"
    five_pairs = b"\xFA\x10\xFB\x10\xFC\x10\xFD\x10\xFE\x10"
    name(five_pairs)
    assert run(ext.CACHE_INIT) == 1
    assert bytes(cpu.mem_read(ext.NAME_TEXT - base, 11)) == five_pairs + b"\xFF"
    before = len(calls)
    assert run(ext.CACHE_INIT) == 0 and len(calls) == before
    name(five_pairs[:-1] + b"\x11")
    assert run(ext.CACHE_INIT) == 1, "an edit after byte six did not invalidate the cache"
    run(ext.RESTORE)
    assert count() == 0 and cpu.mem_read(cache.CACHE_VALID - base, 4) == bytes(4)
    assert vram == original
    assert bytes(cpu.mem_read(metric_ram - base, len(metrics))) == metrics
    # No free native slot is a safe failure, with no writes or transfers.
    cpu.mem_write(ext.FORBIDDEN - base, bytes([1]) * 180)
    before_calls = len(calls)
    assert run(ext.CACHE_ADD, word(name_runtime.encode_rare(0))) == 0xFFFFFFFF
    assert len(calls) == before_calls and count() == 0 and vram == original
    run(ext.RESTORE)
    assert vram == original
    return {"hangul_pages": ext.HANGUL_PAGES, "native_keys": native_seen, "rare_keys": 0,
            "saved_rare_name_preview_preserved": True,
            "program_bytes": {hex(address): len(code) for address, code, _ in blocks},
            "native_page_name_caption_conflicts": "preserved", "cache_reuse": "passed",
            "pending_name_source_bytes": "unchanged", "fd_plane_and_full_tile_restore": "passed",
            "native_width_restore": "passed", "gpu_transfer_helpers_mocked": True,
            "mips_merge_and_cache_code": "executed", "gameplay_tested": False}


if __name__ == "__main__":
    import json
    print(json.dumps(verify(Path(__file__).resolve().parents[3]), ensure_ascii=False, indent=2))
