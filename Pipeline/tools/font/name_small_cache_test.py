"""NAME cache pixels, exact VRAM restoration and actual worst-frame budget."""
from struct import pack, unpack_from
import json

from font import name_keyboard_ext as keyboard, name_render, name_runtime, name_small_cache as cache
from font import small_latin, small_render, small_resource, small_resource_test
from font.small_font_codebook import NativeSmall
from font.stage import window_sections
from common.disc import Disc, PatchedDisc, image_path
from text import kernel, default_names, menu_catalog, menu_ui
from font.psx_pages import dialogue_source, read_glyph_source

BASE, GP, SP, STOP = 0x80000000, 0x80062B94, 0x801FE000, 0x80008000
OT = 0x80095000


def verify(project, arbitrary=False):
    from unicorn import UC_HOOK_CODE
    from unicorn import mips_const as reg

    resource, charset, executable, window = small_resource_test.source(project)
    if arbitrary:
        j = bytearray(small_latin.tile(small_latin.atlas(window)[0], small_latin.J_TILE))
        j[0] = 15
        resource, charset, executable, window = small_resource_test.source(
            project, small_resource_test.arbitrary_overrides(resource), {0x2D: bytes(j), 0x44: bytes(64)})
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        original = Disc(stream)
        stock_window = original.file("INIT", "WINDOW.BIN")[1]
        stock_menu = original.file("MENU", "NAMEMENU.MNU")[1]
        core = default_names.edit_menu(project, 1, original, font)[2]
        disc = PatchedDisc(stream, (project / "빌드 결과" / "FF7-Korean-Revision-Disc1.ppf").read_bytes())
        block, count = kernel.TABLES["battle"]
        prompt = kernel.strings(kernel.archive(disc.file("INIT", "KERNEL.BIN")[1])[block].data, count)[10].raw
    with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
        japanese = Disc(stream)
        japanese_menu = japanese.file("MENU", "NAMEMENU.MNU")[1]
        japanese_window = japanese.file("INIT", "WINDOW.BIN")[1]
    runtime = name_runtime.runtime_metadata(0x80063704)
    runtime.update(draw=0x800A4000, header=0x800A3000, preview_range=0x800A3010,
                   small_mode=True, rebuild_blob=0x800AB000)
    executable, shared, report = name_render.patch_executable(executable, runtime)
    atlas = small_latin.atlas(window)[0]
    j = small_latin.tile(atlas, small_latin.J_TILE)
    stock_j = bytes(j[i] | j[i + 1] << 4 for i in range(0, 64, 2))
    fallback = resource.fallback(small_resource_test.COMMANDS)
    code, entries = small_render.build(0x800A6000, runtime, report["entries"]["packet_room"],
                                      stock_j, fallback.entries, fallback.sidecar)
    runtime.update(entries)
    cache_code, cache_entries = cache.build(runtime, report["entries"]["packet_room"])
    assert len(cache_code) <= 1216 and cache.RECT + 8 <= keyboard.MENU_RAM + keyboard.LOAD_SIZE
    assert cache.ADDRESS + len(cache_code) <= cache.LIMIT
    hangul = keyboard.ordered_characters(charset)
    bitmap = [char for char in hangul if resource.record(resource.label_index(char))[0] in (0, 3)]
    characters = bitmap[:90] + [char for char in hangul if char not in bitmap[:90]]
    bundle = bytearray(keyboard.bundle(core, charset, characters, runtime))
    view = menu_catalog.default_view("NAMEMENU.MNU")
    view.update(json.loads((project / "Pipeline/편집할 파일/MENU/NAMEMENU.MNU.json").read_text(encoding="utf-8-sig")))
    label_codes, metric = menu_catalog.font_context(stock_window, japanese_window, font,
                                                   {char: charset.codes[char] for char in "튜험"})
    metric.update(menu_ui.advances(window))
    bundle = menu_catalog.apply_asset("NAMEMENU.MNU", bytes(bundle), japanese_menu, stock_menu,
                                      label_codes, metric, view, extras_only=True,
                                      current_small_draw=runtime["small_draw"])
    assert bundle[cache.ADDRESS - keyboard.MENU_RAM:cache.ADDRESS - keyboard.MENU_RAM + len(cache_code)] == cache_code
    assert unpack_from("<4H", bundle, cache.RECT - keyboard.MENU_RAM) == cache.RECTANGLE
    native = NativeSmall(executable)
    cpu = native.cpu
    cpu.mem_write(keyboard.MENU_RAM - BASE, bytes(bundle))
    cpu.mem_write(runtime["draw"] - BASE, shared)
    cpu.mem_write(0xA6000, code)
    cpu.mem_write(small_render.BANK - BASE, resource.raw_data)
    cpu.mem_write(runtime["header"] + 24 - BASE, pack("<I", 1))
    cpu.mem_write(0xA0000, window_sections(window)[-1])
    cpu.mem_write(0x70628, pack("<I", 0x800A0000))
    cpu.mem_write(0xA1000, prompt + b"\xFF")
    # Nonzero synthetic VRAM proves exact backup, not an assumed blank restore.
    original_vram = bytes((i * 29 + 7) & 255 for i in range(512))
    vram = bytearray(original_vram)
    state = {"stores": 0, "loads": 0, "syncs": 0, "events": [], "draws": 0}
    saved = tuple(getattr(reg, "UC_MIPS_REG_" + name) for name in
                  ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "FP"))
    canaries = {register: 0x12345000 + i for i, register in enumerate(saved)}
    word = lambda address: unpack_from("<I", cpu.mem_read(address - BASE, 4))[0]

    def hook(current, pc, size, user):
        if pc in (keyboard.STORE_IMAGE, keyboard.LOAD_IMAGE):
            rectangle = current.reg_read(reg.UC_MIPS_REG_A0)
            assert unpack_from("<4H", current.mem_read(rectangle - BASE, 8)) == cache.RECTANGLE
            pointer = current.reg_read(reg.UC_MIPS_REG_A1)
            if pc == keyboard.STORE_IMAGE:
                assert pointer == cache.BACKUP
                current.mem_write(pointer - BASE, bytes(vram))
                state["stores"] += 1
                state["events"].append("store")
            else:
                assert pointer in (cache.WORK, cache.BACKUP)
                vram[:] = bytes(current.mem_read(pointer - BASE, 512))
                state["loads"] += 1
                state["events"].append("load")
            current.reg_write(reg.UC_MIPS_REG_V0, 0)
            current.reg_write(reg.UC_MIPS_REG_PC, current.reg_read(reg.UC_MIPS_REG_RA))
        elif pc == keyboard.DRAW_SYNC:
            assert current.reg_read(reg.UC_MIPS_REG_A0) == 0
            state["syncs"] += 1
            state["events"].append("sync")
            current.reg_write(reg.UC_MIPS_REG_V0, 0)
            current.reg_write(reg.UC_MIPS_REG_PC, current.reg_read(reg.UC_MIPS_REG_RA))
        elif pc == 0x80015224:
            current.reg_write(reg.UC_MIPS_REG_V0, 0x800A1000)
            current.reg_write(reg.UC_MIPS_REG_PC, current.reg_read(reg.UC_MIPS_REG_RA))
        elif pc == 0x80033EB0:
            raise AssertionError("NAME small cache attempted disc I/O")
        elif pc == runtime["small_draw"]:
            state["draws"] += 1
    cpu.hook_add(UC_HOOK_CODE, hook)

    def call(entry, args=(), check_saved=True, end=STOP):
        for register, value in canaries.items():
            cpu.reg_write(register, value)
        for name, value in zip(("A0", "A1", "A2", "A3"), args):
            cpu.reg_write(getattr(reg, "UC_MIPS_REG_" + name), value)
        for name, value in (("GP", GP), ("SP", SP), ("RA", STOP)):
            cpu.reg_write(getattr(reg, "UC_MIPS_REG_" + name), value)
        if not check_saved:
            cpu.reg_write(reg.UC_MIPS_REG_FP, 0)
        cpu.emu_start(entry, end, count=5_000_000)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) == end
        assert cpu.reg_read(reg.UC_MIPS_REG_GP) == GP and cpu.reg_read(reg.UC_MIPS_REG_SP) == SP
        if check_saved:
            assert all(cpu.reg_read(register) == value for register, value in canaries.items())

    latin = keyboard.latin_keys(core, charset)
    mappings = 0
    for page in range(keyboard.LATIN_PAGE + 1):
        cpu.mem_write(keyboard.PAGE_NUMBER - BASE, pack("<I", page))
        before_loads = state["loads"]
        call(cache_entries["prepare"])
        mapping = bytes(cpu.mem_read(cache.MAP - BASE, 90))
        expected = []
        for cell in range(90):
            if page < keyboard.HANGUL_PAGES:
                position = page * 90 + cell
                raw = charset.codes[characters[position]]
            else:
                raw = latin[cell] if cell < len(latin) and latin[cell] != b"\xFF" else None
            if raw is not None:
                glyph_id = resource.glyph_index(raw)
                if resource.record(glyph_id)[0] in (0, 3) and len(expected) < 16:
                    expected.append((cell, glyph_id))
        assert word(cache.STATE + 4) == len(expected)
        assert mapping == bytes(next((slot for slot, pair in enumerate(expected) if pair[0] == cell), 255)
                                for cell in range(90))
        for slot, (_, glyph_id) in enumerate(expected):
            actual = bytes(value >> shift & 15 for y in range(8)
                           for value in vram[y * 64 + slot * 4:y * 64 + slot * 4 + 4] for shift in (0, 4))
            assert actual == small_resource.unpack2(resource.raw16[glyph_id * 16:(glyph_id + 1) * 16])
            pointer = name_render.BUFFER_START
            for address, value in ((0x80062DA4, pointer), (GP + 0x2C0, OT), (OT, 0xFFFFFF),
                                   (name_render.GAME_STATE, 1)):
                cpu.mem_write(address - BASE, pack("<I", value))
            x, y = 48 + expected[slot][0] % 10 * 20, 94 + expected[slot][0] // 10 * 14
            call(cache_entries["draw"], (x, y, slot))
            assert word(0x80062DA4) == pointer + 16
            packet = bytes(cpu.mem_read(pointer - BASE, 16))
            assert packet[3] == 3 and unpack_from("<I", packet, 4)[0] == 0x75000000
            assert unpack_from("<hh", packet, 8) == (x, y)
            assert packet[12:14] == bytes((128 + slot * 8, 128))
            assert unpack_from("<H", packet, 14)[0] == 0x79D0
            mappings += 1
        assert state["loads"] - before_loads == bool(expected)
        same = state["loads"]
        call(cache_entries["prepare"])
        assert state["loads"] == same, "unchanged pages must not upload every frame"
    assert state["stores"] == 1 and bytes(cpu.mem_read(cache.BACKUP - BASE, 512)) == original_vram
    call(cache_entries["restore"])
    assert bytes(vram) == original_vram and word(cache.STATE + 8) == word(cache.STATE + 12) == 0
    restored = state["loads"]
    call(cache_entries["restore"])
    assert state["loads"] == restored

    # Real cursor + the native frame: all90 keys are new bitmaps, six ASCII
    # preview cells, actual sidebar/prompt, portrait, underline and four windows.
    page = 0
    cpu.mem_write(keyboard.PAGE_NUMBER - BASE, pack("<I", page))
    pending = b"\xB4" * 6 + b"\xFF"
    cpu.mem_write(keyboard.NAME_BUFFER - BASE, pending)
    cpu.mem_write(keyboard.NAME_TEXT - BASE, pending)
    cpu.mem_write(keyboard.STATE - BASE, pack("<II", page, 0) + pending + b"\0" + pack("<I", 1))
    start, end = name_render.BUFFER_START, name_render.BUFFER_MIDDLE
    cpu.mem_write(start - BASE, bytes(0x6000))
    cpu.mem_write(end - BASE, b"\xA7" * 16)
    for address, value in ((0x80062DA4, start), (0x80062E54, OT), (GP + 0x2C0, OT),
                           (name_render.GAME_STATE, 1), (OT, 0xFFFFFF)):
        cpu.mem_write(address - BASE, pack("<I", value))
    cpu.mem_write(GP + 0xB8 - BASE, b"\xFF\0")
    call(0x8001EAFC, (20, 96))
    assert word(0x80062DA4) == start + 32
    state["draws"] = 0
    call(0x801D0EC0, check_saved=False, end=0x801D11F0)
    frame_bytes = word(0x80062DA4) - start
    assert state["draws"] == 74 + 7, "all90 keys and seven sidebar labels must be drawn"
    assert frame_bytes < 12288, frame_bytes
    assert bytes(cpu.mem_read(end - BASE, 16)) == b"\xA7" * 16
    # The backup is restored through the actual EXIT-connected helper, not reset.
    call(cache_entries["restore"])
    assert bytes(vram) == original_vram
    return {"arbitrary_shadow_variant": arbitrary, "cache_code_bytes": len(cache_code), "state_end": hex(cache.RECT + 8),
            "pages": keyboard.LATIN_PAGE + 1, "cached_glyph_pixels_and_actual_sprites": mappings, "backup_restore_bytes": 512,
            "same_page_uploads": 0, "no_disc_io": True, "real_sdk_frame_bytes": frame_bytes,
            "frame_capacity": 12288, "frame_margin": 12288 - frame_bytes,
            "full_frame_90_bitmap_keys_and_cursor": True, "windows": 4, "rom_writes": 0}
