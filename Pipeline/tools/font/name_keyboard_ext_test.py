"""Actual R3000 lookup and saved-name boundary checks for the extended keyboard."""
import json
from pathlib import Path
from struct import pack, unpack_from

from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
from unicorn import mips_const as mips
from unicorn.mips_const import (UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2,
    UC_MIPS_REG_V0, UC_MIPS_REG_V1, UC_MIPS_REG_RA, UC_MIPS_REG_SP,
    UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
    UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_GP)

from common.disc import Disc, PatchedDisc, image_path
from font import name_keyboard_ext as keyboard
from font.name_runtime import build_charset
from font.psx_pages import dialogue_source, read_glyph_source
from text.field_edits import native_codes



def verify_ui(menu, charset, characters, project=None):
    from font import name_keyboard, name_page_cache, name_render, name_runtime, name_build, name_small_cache
    from font.small_latin import encode_latin
    from text import default_names, kernel, menu_catalog, menu_ui

    project = Path(project) if project is not None else Path(__file__).resolve().parents[3]
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    with image_path(project / "OriginalROM", 1).open("rb") as stream, image_path(project / "OriginalROM-JP", 1).open("rb") as jp:
        stock = Disc(stream)
        stock_window = stock.file("INIT", "WINDOW.BIN")[1]
        stock_menu = stock.file("MENU", "NAMEMENU.MNU")[1]
        japanese = Disc(jp)
        current = PatchedDisc(stream, (project / "빌드 결과" / "FF7-Korean-Revision-Disc1.ppf").read_bytes())
        window = current.file("INIT", "WINDOW.BIN")[1]
        japanese_window = japanese.file("INIT", "WINDOW.BIN")[1]
        japanese_menu = japanese.file("MENU", "NAMEMENU.MNU")[1]
        prompt_block, prompt_count = kernel.TABLES["battle"]
        prompt = kernel.strings(kernel.archive(current.file("INIT", "KERNEL.BIN")[1])[prompt_block].data, prompt_count)[10].raw
    view = menu_catalog.default_view("NAMEMENU.MNU")
    view_path = project / "Pipeline" / "편집할 파일" / "MENU" / "NAMEMENU.MNU.json"
    view.update(json.loads(view_path.read_text(encoding="utf-8-sig")))
    translations = menu_catalog.compile_view("NAMEMENU.MNU", view)
    fixed = prompt + b"".join(charset.codes[char] for text in translations.values() for char in text)
    protected = tuple(sorted({fixed[i + 1] for i in range(len(fixed) - 1)
                              if fixed[i] == 0xFE and 0 < fixed[i + 1] < 0xB4}))
    label_codes, metric = menu_catalog.font_context(stock_window, japanese_window, font,
                                                   {char: charset.codes[char] for char in "튜험"})
    metric.update(menu_ui.advances(window))

    cached, stop, stack = 0x80000000, 0x80008000, 0x801FFE00
    rebuild = 0x80081000
    small, _ = name_build.small_context(project, stock_window, japanese_window, window, font, charset)
    _, resident = name_runtime.runtime_bytes(0x80063704, 317797, small=small)
    runtime = dict(resident, rebuild_blob=rebuild)
    large_draws = {keyboard.DRAW_STRING}
    small_draw = runtime["small_draw"]
    cache_code, cache_entries = name_small_cache.build(runtime, name_render.build(runtime)[1]["packet_room"])
    names, initial = default_names.load(project)
    bundle = keyboard.bundle(menu, charset, characters, runtime, protected, unnamed_name=initial[0][1])
    bundle = menu_catalog.apply_asset("NAMEMENU.MNU", bundle, japanese_menu, stock_menu,
                                      label_codes, metric, view, extras_only=True, current_small_draw=small_draw)
    assert len(bundle) == keyboard.LOAD_SIZE
    blocks = [
        (keyboard.LOOKUP, keyboard.lookup_program(), keyboard.NAME_POLICY),
        (keyboard.NAME_POLICY, keyboard.policy_program(), keyboard.INSERT),
        (keyboard.INSERT, keyboard.insert_program(), keyboard.SCAN),
        (keyboard.SCAN, keyboard.scan_program(), keyboard.DELETE),
        (keyboard.DELETE, keyboard.delete_program(), keyboard.PAGE_ACTION),
        (keyboard.PAGE_ACTION, keyboard.page_action_program(), keyboard.UNDERLINE),
        (keyboard.UNDERLINE, keyboard.underline_program(), keyboard.CLAMP),
        (keyboard.CLAMP, keyboard.clamp_program(), keyboard.CARET),
        (keyboard.CARET, keyboard.caret_program(), keyboard.DRAW_KEY),
        (keyboard.DRAW_KEY, keyboard.draw_key_program(runtime), keyboard.DRAW_NAME),
        (keyboard.DRAW_NAME, keyboard.draw_name_program(), keyboard.CACHE_INIT),
        (keyboard.FRAME, keyboard.frame_program(runtime), keyboard.INDICATOR),
        (keyboard.INDICATOR, keyboard.indicator_program(), keyboard.EXIT),
        (keyboard.EXIT, keyboard.exit_program(runtime), name_small_cache.ADDRESS),
        (name_small_cache.ADDRESS, cache_code, name_small_cache.LIMIT),
        *name_page_cache.programs(protected),
    ]
    for address, code, limit in blocks:
        assert address + len(code) <= limit
        assert bundle[address - keyboard.MENU_RAM:address - keyboard.MENU_RAM + len(code)] == code
    occupied = sorted((address, address + len(code)) for address, code, _ in blocks)
    assert all(left[1] <= right[0] for left, right in zip(occupied, occupied[1:]))
    latin = keyboard.latin_keys(menu, charset)
    symbols = name_keyboard.source_coverage(japanese_menu, stock_menu, charset, latin)
    assert len(symbols) == 19 and symbols["XIII"] == "E6"
    space = bytes((name_keyboard.SPACE_CODE,))
    space_cells = [cell for cell, code in enumerate(latin) if code == space]
    assert space_cells == [*range(26, 30), *range(62, 70)]
    regions = [
        (keyboard.RARE_DATA, len(charset.records)),
        (keyboard.KEY_TABLE, len(characters) * 2), (keyboard.LATIN_TABLE, len(latin) * 4),
        (keyboard.BACKUPS, name_page_cache.MAX_CACHE * name_page_cache.BACKUP_BYTES),
        (keyboard.CACHE_PAGE, 4), (keyboard.CACHE_COUNT, 4),
        (keyboard.NAME_SNAPSHOT, keyboard.PARTY_NAME_BYTES + 1), (name_page_cache.CACHE_VALID, 4),
        (keyboard.KEY_ALIASES, 90 * 2), (keyboard.NAME_TEXT, 13),
        (keyboard.FORBIDDEN, name_page_cache.LAST_SLOT + 1),
        (keyboard.RECTANGLE, 8), (keyboard.TILE_BUFFER, 72), (keyboard.INDICATOR_TEXT, 6),
        (name_small_cache.STATE, 16), (name_small_cache.MAP, 90),
        (name_small_cache.BACKUP, 512), (name_small_cache.WORK, 512), (name_small_cache.RECT, 8),
    ]
    occupied = sorted((address, address + size) for address, size in regions)
    assert all(left[1] <= right[0] for left, right in zip(occupied, occupied[1:]))
    assert occupied[-1][1] <= keyboard.MENU_RAM + keyboard.LOAD_SIZE
    assert bundle[keyboard.RARE_DATA - keyboard.MENU_RAM:keyboard.RARE_DATA - keyboard.MENU_RAM + len(charset.records)] == charset.records
    keys = keyboard.key_words(characters, charset)
    keys_at = keyboard.KEY_TABLE - keyboard.MENU_RAM
    assert bundle[keys_at:keys_at + len(keys)] == keys
    assert unpack_from("<I", bundle, keyboard.CACHE_PAGE - keyboard.MENU_RAM)[0] == 0xFFFFFFFF
    damaged = bytearray(menu)
    damaged[0x12EC] ^= 1
    for core in (damaged, menu.ljust(0xC801, b"\0")):
        try:
            keyboard.bundle(core, charset, characters, runtime)
        except ValueError:
            pass
        else:
            raise AssertionError("bundle accepted a mismatched native core")

    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(keyboard.MENU_RAM - cached, bundle)
    saved = (mips.UC_MIPS_REG_S0, mips.UC_MIPS_REG_S1, mips.UC_MIPS_REG_S2,
             mips.UC_MIPS_REG_S3, mips.UC_MIPS_REG_S4, mips.UC_MIPS_REG_S5,
             mips.UC_MIPS_REG_S6, mips.UC_MIPS_REG_S7, mips.UC_MIPS_REG_FP, mips.UC_MIPS_REG_GP)
    canaries = {register: 0x24680000 + i for i, register in enumerate(saved)}
    volatile = tuple(getattr(mips, "UC_MIPS_REG_" + name) for name in (
        "V0", "V1", "A0", "A1", "A2", "A3", "T0", "T1", "T2", "T3", "T4",
        "T5", "T6", "T7", "T8", "T9"))
    events, draws, small_draws, page_modes = [], [], [], []
    underlines = []
    execution_end = [stop]
    rows = lambda page: keyboard.LATIN_ROWS if page == keyboard.LATIN_PAGE else 9
    read_byte = lambda address: bytes(cpu.mem_read(address - cached, 1))[0]
    read_word = lambda address: unpack_from("<I", bytes(cpu.mem_read(address - cached, 4)))[0]
    pending = charset.codes[charset.rare[0]] + charset.codes[charset.rare[-1]]
    assert len(pending) == 6
    cpu.mem_write(keyboard.NAME_BUFFER - cached, pending + b"\xff" + b"\xa5" * (15 - len(pending)) + b"\x06")

    def name_unchanged():
        assert bytes(cpu.mem_read(keyboard.NAME_BUFFER - cached, 17)) == pending + b"\xff" + b"\xa5" * (15 - len(pending)) + b"\x06"

    def valid_cells(page):
        if page == keyboard.LATIN_PAGE:
            return [i for i, code in enumerate(latin) if code != space]
        return list(range(keyboard.KEYS_PER_PAGE))

    def aliases(page):
        valid = set(valid_cells(page))
        cpu.mem_write(keyboard.KEY_ALIASES - cached, pack("<90H", *(
            0xFE | (i + 1) << 8 if i in valid else 0xFFFF for i in range(90))))
        cpu.mem_write(keyboard.NAME_TEXT - cached, b"\xfe\x61\xfe\x62\xff")

    def native_return():
        address = cpu.reg_read(mips.UC_MIPS_REG_RA)
        for i, register in enumerate(volatile):
            cpu.reg_write(register, 0xA6000000 + i)
        cpu.reg_write(mips.UC_MIPS_REG_PC, address)

    def string_at(address):
        result = bytearray()
        for i in range(32):
            byte = read_byte(address + i)
            if byte == 0xFF:
                return bytes(result)
            result.append(byte)
        raise AssertionError("draw call lacks a string terminator")

    def native_hook(current, pc, size, user):
        # Native loop fragments alternate end addresses in the same decoded block.
        if pc == execution_end[0]:
            current.emu_stop()
            return
        if pc == keyboard.CACHE_INIT:
            page = read_word(keyboard.PAGE_NUMBER)
            assert read_byte(keyboard.MENU_RAM + 0x9703) < rows(page)
            assert read_byte(keyboard.MENU_RAM + 0x9705) == rows(page)
            assert bytes(cpu.mem_read(keyboard.MENU_RAM + 0x96FE - cached, 2)) == pack("<H", rows(page))
            events.append("cache")
            aliases(page)
            name_unchanged()
            native_return()
        elif pc == cache_entries["prepare"]:
            events.append("small_cache")
            cpu.mem_write(name_small_cache.STATE + 12 - cached, bytes(4))
            name_unchanged()
            native_return()
        elif pc == cache_entries["restore"]:
            events.append("small_restore")
            name_unchanged()
            native_return()
        elif pc in large_draws or pc in (0x80027300, small_draw):
            packet = (
                current.reg_read(mips.UC_MIPS_REG_A0), current.reg_read(mips.UC_MIPS_REG_A1),
                string_at(current.reg_read(mips.UC_MIPS_REG_A2)),
                current.reg_read(mips.UC_MIPS_REG_A3))
            if pc in large_draws or packet[2]:
                (draws if pc in large_draws else small_draws).append(packet)
            name_unchanged()
            native_return()
        elif pc == 0x800269E0:
            assert current.reg_read(mips.UC_MIPS_REG_A0) == 0
            assert current.reg_read(mips.UC_MIPS_REG_A1) == 1
            assert current.reg_read(mips.UC_MIPS_REG_A2) == 0x7F
            rectangle = current.reg_read(mips.UC_MIPS_REG_A3)
            assert bytes(cpu.mem_read(rectangle - cached, 8)) == pack("<4H", 0, 0, 256, 256)
            page_modes.append(0x7F)
            native_return()
        elif pc == keyboard.RESTORE:
            events.append("restore")
            native_return()
        elif pc == rebuild:
            events.append("rebuild")
            assert current.reg_read(mips.UC_MIPS_REG_A0) == keyboard.RARE_DATA
            assert bytes(cpu.mem_read(keyboard.RARE_DATA - cached, len(charset.records))) == charset.records
            name_unchanged()
            native_return()
        elif pc == 0x8001D458:
            underlines.append((current.reg_read(mips.UC_MIPS_REG_A0),
                               current.reg_read(mips.UC_MIPS_REG_A3)))
            native_return()
        elif pc == 0x8001EAFC:
            draws.append((current.reg_read(mips.UC_MIPS_REG_A0), current.reg_read(mips.UC_MIPS_REG_A1)))
            native_return()

    cpu.hook_add(UC_HOOK_CODE, native_hook)

    def execute(address, arguments=(), registers=None, end=stop, check_saved=True,
                expected_saved=None, stack_at=stack, stack_after=stack, check_name=True):
        for register, value in canaries.items():
            cpu.reg_write(register, value)
        for register, value in zip((mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_A1, mips.UC_MIPS_REG_A2), arguments):
            cpu.reg_write(register, value)
        for register, value in (registers or {}).items():
            cpu.reg_write(register, value)
        expected = canaries | {r: v for r, v in (registers or {}).items() if r in canaries}
        expected.update(expected_saved or {})
        cpu.reg_write(mips.UC_MIPS_REG_SP, stack_at)
        cpu.reg_write(mips.UC_MIPS_REG_RA, stop)
        execution_end[0] = end
        cpu.emu_start(address, end, count=100_000)
        assert cpu.reg_read(mips.UC_MIPS_REG_PC) == end, hex(address)
        assert cpu.reg_read(mips.UC_MIPS_REG_SP) == stack_after, hex(address)
        if check_saved:
            assert all(cpu.reg_read(register) == value for register, value in expected.items()), hex(address)
        if check_name:
            name_unchanged()

    def set_page(page, row):
        cpu.mem_write(keyboard.PAGE_NUMBER - cached, pack("<I", page))
        cpu.mem_write(keyboard.MENU_RAM + 0x96F8 - cached, b"\xa5" * 16)
        cpu.mem_write(keyboard.MENU_RAM + 0x9703 - cached, bytes((row,)))

    clamp_cases = navigation_cases = 0
    for page in range(keyboard.LATIN_PAGE + 1):
        for row in (0, rows(page) - 1, rows(page), 255):
            set_page(page, row)
            execute(keyboard.CLAMP)
            expected = bytearray(b"\xa5" * 16)
            expected[6:8] = pack("<H", rows(page))
            expected[11] = min(row, rows(page) - 1)
            expected[13] = rows(page)
            assert bytes(cpu.mem_read(keyboard.MENU_RAM + 0x96F8 - cached, 16)) == expected
            clamp_cases += 1
        for direction in (-1, 0, 1):
            set_page(page, 255)
            execute(keyboard.PAGE_ACTION, (direction & 0xFFFFFFFF,))
            wanted = keyboard.LATIN_PAGE if direction == 0 else (page + direction) % (keyboard.LATIN_PAGE + 1)
            assert read_word(keyboard.PAGE_NUMBER) == wanted
            assert read_byte(keyboard.MENU_RAM + 0x9703) == rows(wanted) - 1
            navigation_cases += 1
        # Execute the native patched shoulder-button and side-button call sites.
        for site, direction, target in ((0xA10, -1, 0xABC), (0xA50, 1, 0xABC),
                                        (0xD00, -1, 0xE8C), (0xD10, 1, 0xE8C), (0xD24, 0, 0xE8C)):
            set_page(page, 255)
            execute(keyboard.MENU_RAM + site, end=keyboard.MENU_RAM + target)
            wanted = keyboard.LATIN_PAGE if direction == 0 else (page + direction) % (keyboard.LATIN_PAGE + 1)
            assert read_word(keyboard.PAGE_NUMBER) == wanted
            assert read_byte(keyboard.MENU_RAM + 0x9703) == rows(wanted) - 1
            navigation_cases += 1

    key_draws = side_button_draws = 0
    cpu.mem_write(stack - 0x40 - cached, b"\xa5" * 16)
    cpu.mem_write(stack - cached, b"\x5a" * 16)
    for page in range(keyboard.LATIN_PAGE + 1):
        set_page(page, 255)
        events.clear()
        small_draws.clear()
        page_modes.clear()
        execute(keyboard.FRAME, expected_saved={mips.UC_MIPS_REG_S7: keyboard.MENU_RAM + 0x8EEC})
        assert events == ["cache", "small_cache"]
        indicator = [] if page == keyboard.LATIN_PAGE else [(240, 96, encode_latin(f"{page + 1:02d}/{keyboard.HANGUL_PAGES:02d}"), 7)]
        assert small_draws == indicator
        assert page_modes == ([] if page == keyboard.LATIN_PAGE else [0x7F])
        assert read_byte(keyboard.MENU_RAM + 0x9703) == rows(page) - 1
        draws.clear()
        small_draws.clear()
        # Actual native nine-row loop, including its FRAME and DRAW_KEY trampolines.
        execute(keyboard.MENU_RAM + 0xEC0, end=keyboard.MENU_RAM + 0xF9C, check_saved=False)
        def key_code(cell):
            if page < keyboard.HANGUL_PAGES:
                return charset.codes[characters[page * 90 + cell]]
            return latin[cell]
        wanted = [(48 + cell % 10 * 20, 96 + cell // 10 * 14, key_code(cell), 7)
                  for cell in valid_cells(page)]
        if page == keyboard.LATIN_PAGE:
            assert small_draws == wanted, "blank Latin input cells must not queue draw calls"
        else:
            assert small_draws[-len(wanted):] == wanted, (page, small_draws[:2], wanted[:2], len(small_draws))
        assert draws == [], "original 8px grid keys must not call the large renderer"
        assert all(y + 8 <= 218 for _, y, _, _ in wanted)
        key_draws += len(wanted)
        draws.clear()
        execute(keyboard.DRAW_NAME, end=keyboard.MENU_RAM + 0x10E8)
        assert draws == [(100, 52, b"\xfe\x61", 7), (113, 52, b"\xfe\x62", 7)]
        draws.clear()
        small_draws.clear()
        execute(keyboard.MENU_RAM + 0xF9C, end=keyboard.MENU_RAM + 0x100C, check_saved=False)
        labels = ("이전", "다음", "영숫자", *(translations[jp] for jp in ("スペース", "さくじょ", "けってい", "デフォルト")))
        expected = [(304, 96 + row * 14, b"".join(label_codes[char] for char in label),
                     6 if page == keyboard.LATIN_PAGE and row == 2 else 7)
                    for row, label in zip((0, 1, 2, 4, 5, 7, 8), labels)]
        assert small_draws == expected, (page, small_draws, expected)
        assert draws == [], "original 8px sidebar must not call the large renderer"
        side_button_draws += len(small_draws)
        assert bytes(cpu.mem_read(stack - 0x40 - cached, 16)) == b"\xa5" * 16
        assert bytes(cpu.mem_read(stack - cached, 16)) == b"\x5a" * 16

    for site, offset, target in ((0xB04, 98, 0xB18), (0xC1C, 97, 0xC30)):
        for row in range(9):
            draws.clear()
            execute(keyboard.MENU_RAM + site, registers={mips.UC_MIPS_REG_V0: row,
                    mips.UC_MIPS_REG_A0: 68}, end=keyboard.MENU_RAM + target)
            assert draws == [(68, row * 14 + offset)]

    # Execute the actual underline and preview loops together on a mixed name.
    for target, limit, tokens, edit_name in (
            (0, 5, (b"\xfe\x61", b"A"), pending[:3] + b"A"),
            (0, 5, (b"\xfe\x61",) * 5, b"\xfe\x61" * 5),
            (0, 5, tuple(bytes((c,)) for c in b"ABCDEF"), b"ABCDEF"),
            (9, 3, (b"\xfe\x61",) * 3, b"\xfe\x61" * 3),
            (9, 3, tuple(bytes((c,)) for c in b"ABCDEF"), b"ABCDEF")):
        cpu.mem_write(keyboard.NAME_TARGET - cached, pack("<I", target))
        raw_name = b"".join(tokens)
        cpu.mem_write(keyboard.NAME_TEXT - cached, raw_name + b"\xff")
        # The underline calculation reads the edit buffer, whose rare glyphs
        # may occupy more bytes than the cache's two-byte preview aliases.
        original = pending
        pending = edit_name
        cpu.mem_write(keyboard.NAME_BUFFER - cached, pending + b"\xff" + b"\xa5" * (15 - len(pending)) + b"\x06")
        draws.clear()
        underlines.clear()
        execute(keyboard.MENU_RAM + 0x1034, end=keyboard.MENU_RAM + 0x10E8, check_saved=False)
        assert [x for x, _ in underlines] == list(range(100, 100 + limit * 13, 13))
        assert [x for x, color in underlines if color != 0xFFFFFF] == [100 + 13 * min(len(tokens), limit - 1)]
        assert draws == [(100 + 13 * i, 52, token, 7) for i, token in enumerate(tokens)]
        pending = original
        cpu.mem_write(keyboard.NAME_BUFFER - cached, pending + b"\xff" + b"\xa5" * (15 - len(pending)) + b"\x06")

    # RESET must restore every party member and Chocobo from the default table.
    name_at = keyboard.NAME_BUFFER - cached
    for index, (_, label) in enumerate(names):
        cpu.mem_write(keyboard.MENU_RAM + 0x8FFC - cached, pack("<I", index))
        encoded = default_names.official_name(label, charset.codes)
        execute(keyboard.MENU_RAM + 0xE84, end=keyboard.MENU_RAM + 0xE8C, check_name=False)
        assert bytes(cpu.mem_read(name_at, len(encoded) + 1)) == encoded + b"\xFF"
        assert read_byte(keyboard.NAME_BYTES) == len(encoded)
        tail = max(7, len(encoded) + 1)
        assert bytes(cpu.mem_read(name_at + tail, 16 - tail)) == b"\xA5" * (16 - tail)
        cpu.mem_write(name_at, pending + b"\xff" + b"\xa5" * 9 + b"\x06")

    # Exercise native opening, space, and confirm call sites and their destinations.
    slot = keyboard.PARTY_NAMES - cached
    mirror = slot + 6 * 0x84
    stable_temp = keyboard.RACE_NAME - cached
    cpu.mem_write(keyboard.NAME_TARGET - cached, bytes(4))
    unnamed = default_names.official_name(initial[0][1], charset.codes)
    cpu.mem_write(slot, (unnamed + b"\xff").ljust(12, b"\xa5"))
    execute(keyboard.MENU_RAM + 0x5C0, end=keyboard.MENU_RAM + 0x5C8, check_name=False)
    cloud = default_names.official_name(names[0][1], charset.codes)
    assert bytes(cpu.mem_read(name_at, len(cloud) + 1)) == cloud + b"\xff"
    for target, sample in ((0, b"ABCDEF"), (1, charset.codes["、"] + charset.codes[charset.rare[0]]),
                           (2, b"\xfa\x10" * 5), (9, b"\xfd\xcb" * 3)):
        cpu.mem_write(keyboard.NAME_TARGET - cached, pack("<I", target))
        dest = stable_temp if target == 9 else slot + 0x84 * target
        if target != 9:
            cpu.mem_write(dest, (sample + b"\xff").ljust(12, b"\xa5") + b"\x5a" * 8)
            execute(keyboard.MENU_RAM + 0x5C0, end=keyboard.MENU_RAM + 0x5C8, check_name=False)
            assert bytes(cpu.mem_read(name_at, len(sample) + 1)) == sample + b"\xff"
        else:
            cpu.mem_write(name_at, sample + b"\xff")
        original_slot = bytes(cpu.mem_read(dest, 20))
        cpu.mem_write(mirror, b"\xa5" * 12 + b"\x5a" * 8)
        execute(keyboard.MENU_RAM + 0xD5C, end=keyboard.MENU_RAM + 0xE8C, check_name=False)
        assert bytes(cpu.mem_read(dest, len(sample) + 1)) == sample + b"\xff"
        assert bytes(cpu.mem_read(dest + len(sample) + 1, 19 - len(sample))) == original_slot[len(sample) + 1:]
        if target == 0:
            assert bytes(cpu.mem_read(mirror, len(sample) + 1)) == sample + b"\xff"
            assert bytes(cpu.mem_read(mirror + 11, 2)) == b"\xa5\x5a"
    cpu.mem_write(name_at, b"\xFF" * 11 + b"\xA5" * 5 + b"\0")
    execute(keyboard.MENU_RAM + 0xD38, end=keyboard.MENU_RAM + 0xE8C, check_name=False)
    assert bytes(cpu.mem_read(name_at, 2)) == space + b"\xFF"
    cpu.mem_write(name_at, pending + b"\xff" + b"\xa5" * 9 + b"\x06")

    # The original main function already owns a 0x20-byte frame at EXIT.
    events.clear()
    caller_s0, caller_s1 = 0x12345678, 0x24681357
    cpu.mem_write(stack - 0x20 - cached, b"\xa5" * 0x20)
    cpu.mem_write(stack - 0x10 - cached, pack("<III", caller_s0, caller_s1, stop))
    execute(keyboard.MENU_RAM + 0x1498, stack_at=stack - 0x20,
            expected_saved={mips.UC_MIPS_REG_S0: caller_s0, mips.UC_MIPS_REG_S1: caller_s1})
    assert events == ["restore", "small_restore", "rebuild"]
    assert bytes(cpu.mem_read(stack - 0x20 - cached, 16)) == b"\xa5" * 16
    return {
        "clamp_boundary_cases": clamp_cases, "navigation_cases_including_native_callers": navigation_cases,
        "native_key_draw_calls": key_draws, "hangul_keys_drawn": len(characters),
        "latin_cells_drawn": len(valid_cells(keyboard.LATIN_PAGE)),
        "latin_space_cells": [(cell // 10 + 1, cell % 10 + 1) for cell in space_cells],
        "latin_space_cells_do_not_draw": True, "original_symbols": symbols, "page_frames_and_indicators": keyboard.LATIN_PAGE + 1,
        "cursor_y_paths": 18, "side_button_native_draw_calls": side_button_draws,
        "korean_sidebar_labels": list(labels), "sidebar_small_font_calls": side_button_draws,
        "page_indicator_small_font_calls": keyboard.HANGUL_PAGES,
        "page_indicator_mode_arguments_verified": keyboard.HANGUL_PAGES,
        "latin_page_only_highlight": True,
        "default_button_names_restored": len(default_names.NAMES),
        "native_open_space_confirm_and_save_slot_guards": True,
        "keyboard_down_from_previous_pixels": 2, "frame_stack_guards_preserved": True,
        "pending_six_byte_name_and_adjacent_bytes_preserved": True,
        "exit_restore_then_rebuild_and_native_stack_return": True,
        "helper_and_data_regions_fit_without_overlap": True,
        "external_native_draw_and_page_cache_hooks": True, "name_small_cache_hook_order": True,
    }


def verify(project, charset=None):
    source = dialogue_source(project / "Pipeline")
    with image_path(project / "OriginalROM", 1).open("rb") as stream, image_path(project / "OriginalROM-JP", 1).open("rb") as jp:
        disc = Disc(stream)
        if charset is None:
            codes, _ = native_codes(disc.file("INIT", "WINDOW.BIN")[1], Disc(jp).file("INIT", "WINDOW.BIN")[1], read_glyph_source(source))
            charset = build_charset(codes, source, Disc(jp).file("INIT", "WINDOW.BIN")[1])
        current = PatchedDisc(stream, (project / "빌드 결과" / "FF7-Korean-Revision-Disc1.ppf").read_bytes())
        from text import default_names

        menu = default_names.edit_menu(project, 1, disc, read_glyph_source(source))[2]
    characters = keyboard.ordered_characters(charset)
    assert characters == sorted(c for c in charset.codes if "가" <= c <= "힣" and c not in charset.rare)
    assert sum(len(charset.codes[c]) == 1 for c in characters) == 189
    assert sum(len(charset.codes[c]) == 2 for c in characters) == 981
    assert characters[:3] == ["가", "각", "간"]
    cached, stop, stack = 0x80000000, 0x80008000, 0x801FFE00
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(keyboard.MENU_RAM - cached, menu)
    programs = ((keyboard.LOOKUP, keyboard.lookup_program(), keyboard.NAME_POLICY),
        (keyboard.NAME_POLICY, keyboard.policy_program(), keyboard.INSERT),
                (keyboard.INSERT, keyboard.insert_program(), keyboard.SCAN),
                (keyboard.SCAN, keyboard.scan_program(), keyboard.DELETE),
                (keyboard.DELETE, keyboard.delete_program(), keyboard.PAGE_ACTION))
    for address, code, end in programs:
        assert address + len(code) <= end
        cpu.mem_write(address - cached, code)
    cpu.mem_write(keyboard.KEY_TABLE - cached, keyboard.key_words(characters, charset))
    cpu.mem_write(keyboard.LATIN_TABLE - cached, keyboard.latin_words(menu, charset))
    saved = (UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
             UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_GP)
    canaries = {register: 0x13570000 + i for i, register in enumerate(saved)}

    def run(address, *arguments):
        for register, value in canaries.items():
            cpu.reg_write(register, value)
        for register, value in zip((UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2), arguments):
            cpu.reg_write(register, value)
        cpu.reg_write(UC_MIPS_REG_SP, stack)
        cpu.reg_write(UC_MIPS_REG_RA, stop)
        cpu.emu_start(address, stop, count=5000)
        assert cpu.reg_read(UC_MIPS_REG_SP) == stack
        assert all(cpu.reg_read(register) == value for register, value in canaries.items())
        return cpu.reg_read(UC_MIPS_REG_V0), cpu.reg_read(UC_MIPS_REG_V1)

    edit_at = keyboard.NAME_BUFFER - cached

    def reset(target=0):
        cpu.mem_write(keyboard.NAME_TARGET - cached, pack("<I", target))
        cpu.mem_write(edit_at, b"\xFF" * 11 + b"\xA5" * 5 + b"\0")

    keys = [(i // 90, i % 90, charset.codes[char]) for i, char in enumerate(characters)]
    keys.extend((keyboard.LATIN_PAGE, cell, code)
                for cell, code in enumerate(keyboard.latin_keys(menu, charset)))
    insertions = deletions = 0
    for page, cell, code in keys:
        assert len(code) in (1, 2)
        row, column = divmod(cell, 10)
        packed = int.from_bytes(code.ljust(4, b"\xFF"), "little")
        assert run(keyboard.LOOKUP, page, column, row)[0] == packed, (page, cell, code)
        for target, copies in ((0, 5), (9, 3)):
            reset(target)
            for count in range(1, copies + 1):
                run(keyboard.INSERT, packed)
                expected = code * count + b"\xFF"
                assert bytes(cpu.mem_read(edit_at, len(expected))) == expected
                assert run(keyboard.SCAN)[0] == count
                insertions += 1
            before = bytes(cpu.mem_read(edit_at, 17))
            run(keyboard.INSERT, packed)
            assert bytes(cpu.mem_read(edit_at, 17)) == before
            for count in range(copies - 1, -1, -1):
                run(keyboard.DELETE)
                expected = code * count + b"\xFF"
                assert bytes(cpu.mem_read(edit_at, len(expected))) == expected
                assert bytes(cpu.mem_read(edit_at + 11, 5)) == b"\xA5" * 5
                deletions += 1
    pair = next(raw for page, _, raw in keys if page < keyboard.LATIN_PAGE and len(raw) == 2)
    space = b"\x3F"  # Verified against the original side-button word.
    for target, mixed in ((0, (pair, space, pair, space, pair)), (9, (pair, space, pair))):
        reset(target)
        for code in mixed:
            value = (run(keyboard.LOOKUP, keyboard.LATIN_PAGE, 6, 2)[0]
                     if code == space else int.from_bytes(code.ljust(4, b"\xff"), "little"))
            run(keyboard.INSERT, value)
        raw = b"".join(mixed)
        before = bytes(cpu.mem_read(edit_at, 17))
        assert before[:len(raw) + 1] == raw + b"\xff"
        run(keyboard.INSERT, 0xFFFFFFB4)
        assert bytes(cpu.mem_read(edit_at, 17)) == before
        for count in (len(mixed) - 1, len(mixed) - 2):
            run(keyboard.DELETE)
            remaining = b"".join(mixed[:count]) + bytes((0xFF,))
            assert bytes(cpu.mem_read(edit_at, len(remaining))) == remaining
    for page, column, row in ((keyboard.HANGUL_PAGES - 1, 0, 9),
                              (keyboard.LATIN_PAGE, 0, keyboard.LATIN_ROWS),
                              (keyboard.LATIN_PAGE + 1, 0, 0), (0xFFFFFFFF, 0, 0)):
        assert run(keyboard.LOOKUP, page, column, row)[0] == 0xFFFFFFFF

    # Old names still carry F8 codes and can be edited without rewriting them.
    for rare in (charset.rare[0], charset.rare[-1], "、", "。", "．", "ー"):
        raw = charset.codes[rare]
        reset()
        cpu.mem_write(keyboard.NAME_BUFFER - cached, raw * 2 + b"\xFF")
        cpu.mem_write(keyboard.NAME_BUFFER - cached + 16, b"\x06")
        assert run(keyboard.SCAN)[0] == 2
        run(keyboard.DELETE)
        assert run(keyboard.SCAN)[0] == 1
        key, _ = run(keyboard.LOOKUP, 0, 0, 0)
        run(keyboard.INSERT, key)
        expected = raw + charset.codes[characters[0]] + b"\xFF"
        assert bytes(cpu.mem_read(keyboard.NAME_BUFFER - cached, len(expected))) == expected
        run(keyboard.DELETE)
        run(keyboard.DELETE)
        assert bytes(cpu.mem_read(keyboard.NAME_BUFFER - cached, 1)) == b"\xFF"
        assert bytes(cpu.mem_read(edit_at + 11, 5)) == b"\xA5" * 5
    reset()
    run(keyboard.INSERT, 0xFFFFFFFF)
    assert bytes(cpu.mem_read(keyboard.NAME_BUFFER - cached, 7)) == b"\xFF" * 7
    return {"hangul_keys": len(characters), "one_byte_keys": 189, "two_byte_keys": 981,
            "pages": keyboard.HANGUL_PAGES, "latin_page": keyboard.LATIN_PAGE + 1,
            "insertions": insertions, "whole_character_deletions": deletions,
            "glyph_limits_and_overflow_rejected": 2 * len(keys), "mixed_names_with_grid_spaces": 2, "caller_saved_abi_and_name_canaries": "passed",
            "saved_rare_name_delete_and_edit": "passed",
            "stable_ordinal_alphabetical_order_separate": True,
            "first_page": "".join(characters[:90]),
            "ui_regressions": verify_ui(menu, charset, characters, project)}


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parents[3]), ensure_ascii=False, indent=2))
