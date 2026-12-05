"""Verify prepared name-font builds in memory against current source and released text."""
import argparse
import gzip
from hashlib import sha256
from importlib import import_module, invalidate_caches, reload
import json
from pathlib import Path
import pickle
from struct import error as StructError, pack, unpack_from
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.disc import DATA_SECTOR, RAW_SECTOR, Disc, PatchedDisc, form1_sector, image_path, open_base


SOURCE_MODULES = (
    "font.field_names", "font.field_runtime", "font.name_menu", "text.legacy_codebook", "font.small_font_codebook", "font.small_resource",
    "font.small_runtime", "font.small_render", "font.small_latin", "font.small_png", "font.name_small_cache", "text.menu_catalog", "text.command_ui", "text.menu_ui", "font.name_save", "font.name_mode",
    "font.name_render", "font.name_runtime", "text.kernel_ui", "text.kernel",
    "font.name_keyboard", "font.name_keyboard_ext", "font.name_page_cache", "font.world_names", "font.name_build",
)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def current_sources():
    invalidate_caches()
    modules = {name: reload(import_module(name)) for name in SOURCE_MODULES}
    fingerprints = {name: sha256(Path(module.__file__).read_bytes()).hexdigest()
                    for name, module in modules.items()}
    return modules, fingerprints


def jump_destination(raw, site, base):
    instruction, delay = unpack_from("<II", raw, site - base)
    require(instruction >> 26 == 2 and delay == 0, f"missing native copy jump at {site:#x}")
    return ((site + 4) & 0xF0000000) | (instruction & 0x3FFFFFF) << 2


def field_overlay(current, revised, field_names, label):
    from font.field_runtime import FIELD_COUNT, FIELD_FILES, MAP_HEADER_RAM, OVERLAY_RAM

    before_data = current.file("FIELD", "FIELD.BIN")[1]
    after_data = revised.file("FIELD", "FIELD.BIN")[1]
    require(before_data[:8] == after_data[:8], label + ": FIELD.BIN native code/BSS bounds changed")
    before = bytearray(gzip.decompress(before_data[8:]))
    after = bytearray(gzip.decompress(after_data[8:]))
    address = jump_destination(after, field_names.PARTY_CHARACTER, OVERLAY_RAM)
    old_address = jump_destination(before, field_names.PARTY_CHARACTER, OVERLAY_RAM)
    require(address == old_address, label + ": FIELD.BIN glyph lifecycle moved")
    code, entries = field_names.copy_program(address)
    start = address - OVERLAY_RAM
    require(after[start:] == code, label + ": FIELD.BIN name-copy helper is stale or has an extra tail")
    require(address + len(code) <= MAP_HEADER_RAM, label + ": FIELD.BIN copy overlaps map RAM")
    named = jump_destination(after, field_names.NAMED_CHARACTER, OVERLAY_RAM)
    require(named == entries["named_character"], label + ": FIELD.BIN named-copy jump differs")
    before, after = before[:start], after[:start]
    for site in field_names.NAME_GATES:
        at = site - OVERLAY_RAM
        old, = unpack_from("<I", before, at)
        new, = unpack_from("<I", after, at)
        require(new == field_names.name_gate_word(field_names.NAME_BYTE_LIMIT)
                and old in (new, field_names.name_gate_word(field_names.LEGACY_NAME_BYTE_LIMIT)),
                f"{label}: unexpected FIELD name-length gate at {site:#010x}")
        before[at:at + 4] = after[at:at + 4]
    for site in (field_names.NAMED_CHARACTER, field_names.PARTY_CHARACTER):
        at = site - OVERLAY_RAM
        before[at:at + 8] = after[at:at + 8]
    actual_files = revised.directory(*revised.root["FIELD"])
    dat_sizes = {lba: size for name, (lba, size) in actual_files.items() if name.endswith(".DAT")}
    lengths = 0
    for row in range(1, FIELD_COUNT):
        at = FIELD_FILES + row * 24
        lba, size = unpack_from("<II", after, at)
        require(lba in dat_sizes and dat_sizes[lba] == size,
                f"{label}: FIELD.BIN DAT length row {row} disagrees with ISO")
        before[at + 4:at + 8] = after[at + 4:at + 8]
        lengths += 1
    require(before == after, label + ": FIELD.BIN changed outside the name-copy helper, its gates and DAT lengths")
    return lengths


def fields_unchanged(current, revised, label):
    from common import lzss

    def logical(data):
        if len(data) < 4:
            raise ValueError("not a field")
        size = unpack_from("<I", data)[0]
        if not 0 < size <= len(data) - 4:
            raise ValueError("not a field LZSS stream")
        raw = lzss.decompress(data[4:4 + size])
        if len(raw) < 36:
            raise ValueError("not a field header")
        pointers = unpack_from("<7I", raw)
        if (pointers[0] != 0x80115000 or list(pointers) != sorted(pointers)
                or pointers[-1] - pointers[0] + 28 > len(raw)
                or unpack_from("<H", raw, 28)[0] != 0x0502):
            raise ValueError("not an event field")
        event_size = pointers[1] - pointers[0]
        _, actors, _, table, extras = unpack_from("<HBBHH", raw, 28)
        extra_offsets = unpack_from(f"<{extras}I", raw, 28 + 32 + actors * 8)
        end = 28 + min(extra_offsets, default=event_size)
        table += 28
        count = 0 if table + 4 > end else unpack_from("<H", raw, table + 2)[0] // 2 - 1
        if count < 0:
            raise ValueError("invalid field string count")
        return raw, count

    before_files = current.directory(*current.root["FIELD"])
    after_files = revised.directory(*revised.root["FIELD"])
    names = sorted(name for name in before_files if name.endswith(".DAT"))
    require(set(names) == {name for name in after_files if name.endswith(".DAT")},
            label + ": FIELD.DAT path set changed")
    maps = dummy = strings = 0
    digest = sha256()
    for name in names:
        require(before_files[name][0] == after_files[name][0], f"{label} FIELD/{name}: LBA moved")
        before = current.read(*before_files[name])
        after = before if current is revised else revised.read(*after_files[name])
        try:
            old, count = logical(before)
        except (ValueError, IndexError, StructError):
            require(before == after, f"{label} FIELD/{name}: an unparsed/dummy file changed")
            dummy += 1
            continue
        try:
            new = old if before == after else logical(after)[0]
        except (ValueError, IndexError, StructError) as error:
            raise AssertionError(f"{label} FIELD/{name}: rebuilt field no longer decompresses") from error
        # Full decompressed equality protects every dialogue byte, event and glyph
        # record; script-reference disassembly is unnecessary for this comparison.
        require(old == new, f"{label} FIELD/{name}: logical event/text/glyph data changed")
        maps += 1
        strings += count
        digest.update(name.encode("ascii") + old)
    require((maps, dummy) == (702, 85), label + ": unexpected FIELD validation coverage")
    return {"maps": maps, "dummy_or_unparsed": dummy, "dialogue_rows": strings,
            "logical_sha256": digest.hexdigest()}


def font_sizes(original, revised, number, runtime, keyboard):
    """Compare native renderer call sites; never infer size from decoded words."""
    from font import small_latin, name_menu

    counts = {"original_12px_calls": 0, "original_8px_string_calls": 0, "original_8px_single_calls": 0, "original_12px_single_calls": 0}
    destinations = {0x80027300, runtime["small_draw"], runtime["equipment_mixed"], runtime["custom_button_draw"]}
    executable_name = f"SLPS_010.{56 + number}"
    assets = [(None, executable_name)] + [("MENU", name) for name in original.directory(*original.root["MENU"])
                                           if name.endswith(".MNU")]
    for folder, name in assets:
        before, after = original.file(folder, name)[1], revised.file(folder, name)[1]
        require(len(before) == len(after), f"{name}: original native asset allocation changed")
        decoder_range = None
        preview_range = None
        if name == "NAMEMENU.MNU":
            preview_range = (name_menu.DRAW_NAME - name_menu.MENU_RAM,
                             name_menu.AFTER_NAME - name_menu.MENU_RAM)
            expected = bytearray(name_menu.install_name_menu_rendering(before)[preview_range[0]:preview_range[1]])
            expected[:8] = pack("<II", 0x08000000 | keyboard.DRAW_NAME >> 2 & 0x3FFFFFF, 0)
            require(after[preview_range[0]:preview_range[1]] == expected,
                    "NAME preview rewrite differs from its verified complete 12px trampoline region")
        if folder is None:
            load = unpack_from("<I", after, 0x18)[0]
            decoder_range = (0x800 + small_latin.STRING_DRAW - load, 0x800 + small_latin.STRING_END - load)
            require(after[decoder_range[0]:decoder_range[1]] == small_latin.string_program(),
                    "native 8px J-escape decoder differs from its verified complete routine")
        start = 0x800 if folder is None else 0
        for at in range(start, len(before) - 3, 4):
            old = unpack_from("<I", before, at)[0]
            if old not in (0x0C009BBC, 0x0C009CC0, 0x0C009C0E, 0x0C009B02):
                continue
            word = unpack_from("<I", after, at)[0]
            if decoder_range and decoder_range[0] <= at < decoder_range[1]:
                # The verified 180-byte escape loop relocates this internal
                # single8 call; its external string ABI and glyph size stay8.
                require(old == 0x0C009C0E, "an unexpected font consumer is inside the original 8px decoder")
                counts["original_8px_single_calls"] += 1
                continue
            if preview_range and preview_range[0] <= at < preview_range[1]:
                # The former single12 loop is unreachable behind the verified
                # DRAW_NAME trampoline, whose actual Track2 bytes are checked.
                require(old == 0x0C009B02, "an unexpected font consumer is inside the old NAME preview loop")
                counts["original_12px_single_calls"] += 1
                continue
            if old == 0x0C009B02:
                require(word == old, f"{name} {at:#x}: an original 12px single call changed size")
                counts["original_12px_single_calls"] += 1
            elif old == 0x0C009BBC:
                require(word == old, f"{name} {at:#x}: an original 12px call changed size")
                counts["original_12px_calls"] += 1
            elif old == 0x0C009CC0:
                require(word >> 26 == 3 and ((word & 0x3FFFFFF) << 2 | 0x80000000) in destinations,
                        f"{name} {at:#x}: an original 8px string call uses an unrelated/12px renderer")
                counts["original_8px_string_calls"] += 1
            else:
                require(word == old, f"{name} {at:#x}: an original 8px single call changed size")
                counts["original_8px_single_calls"] += 1
    menu = revised.file("MENU", "NAMEMENU.MNU")[1]
    require(unpack_from("<I", menu, 0xEE4)[0] == (0x08000000 | keyboard.DRAW_KEY >> 2 & 0x3FFFFFF),
            "NAME grid does not use its current 8px helper")
    require(pack("<I", 0x0C000000 | runtime["small_draw"] >> 2 & 0x3FFFFFF) in keyboard.draw_key_program(runtime),
            "NAME grid helper no longer calls the shared 8px renderer")
    require(pack("<I", 0x0C009BBC) in keyboard.draw_name_program(),
            "NAME active preview helper must call the native 12px string renderer")
    require(unpack_from("<I", menu, 0x1104)[0] == 0x0C009BBC,
            "NAME naming prompt must retain its native 12px string renderer")
    save = revised.file("MENU", "SAVEMENU.MNU")[1]
    require(unpack_from("<I", save, 0x39F8)[0] == 0x340400EC and
            unpack_from("<I", save, 0x3A14)[0] == 0x34040106,
            "Save preview level/EXP coordinates differ from the original 8px layout")
    return counts


def baseline_assets(project, number, original, revised, font, plans):
    from common import scene_data
    from font import small_latin
    from text import default_names, kernel, menu_ui, world

    # Reuse the already prepared SCENE index; it must agree with its actual container.
    scene_index = scene_data.block_starts(scene_data.archive(revised.file("BATTLE", "SCENE.BIN")[1])[0])
    stock_index = kernel.archive(original.file("INIT", "KERNEL.BIN")[1])[2].data[kernel.SCENE_TABLE]
    kernel_asset = kernel.edit_asset(project, number, original, font, plans["kernel"].get(number, {}),
                                     defaults=True, scene_index=scene_index if scene_index != stock_index else None)
    assets = {}
    for folder, name, data in menu_ui.edits_for_disc(project, number, original, font=font):
        assets[folder, name] = small_latin.patch_menu_renderer(data) if folder is None else data
    folder, name, data = default_names.edit_menu(project, number, original, font)
    assets[folder, name] = data
    for folder, name, data in world.edit_assets(project, number, original, font,
                                               plans["world"].get(number, {}), align_quotes=True):
        assets[folder, name] = data
    assets["INIT", "KERNEL.BIN"] = kernel_asset[2]
    assets["INIT", "WINDOW.BIN"] = revised.file("INIT", "WINDOW.BIN")[1]
    return [(folder, name, data) for (folder, name), data in assets.items()], kernel_asset[2]


def verify(project, prepared):
    from build.stage import PPF_HEADER
    from build.relocate import RELOCATION_START
    from font.psx_pages import dialogue_source, read_glyph_source
    from font import small_latin
    from text import field_edits, kernel, world, command_ui, kernel_ui, default_names

    project = Path(project)
    review_path = project / "Pipeline" / "tools" / "text" / "metadata" / "small_ui_review.json"
    review_sha256 = sha256(review_path.read_bytes()).hexdigest()
    modules, source_hashes = current_sources()
    name = modules["font.name_runtime"]
    keyboard = modules["font.name_keyboard_ext"]
    builder = modules["font.name_build"]
    mode = modules["font.name_mode"]
    render = modules["font.name_render"]
    require(set(prepared) == {1, 2, 3}, "prepared build must contain all three discs")
    track = getattr(prepared, "font_track", b"")
    require(len(track) == 87 * RAW_SECTOR, "shared name/small resource must contain 87 complete sectors")
    metadata = getattr(prepared, "name_metadata", [])
    require(len(metadata) == 3 and {row.get("disc") for row in metadata} == {1, 2, 3},
            "prepared build is missing per-disc name metadata")
    metadata = {row["disc"]: row for row in metadata}
    for i in range(87):
        raw = track[i * RAW_SECTOR:(i + 1) * RAW_SECTOR]
        require(raw == form1_sector(builder.FONT_LBA + i, raw[24:24 + DATA_SECTOR]),
                f"font resource sector {i}: address/header/EDC/ECC differs from canonical Form1")
    track_data = b"".join(track[at + 24:at + 24 + DATA_SECTOR] for at in range(0, len(track), RAW_SECTOR))
    glyph_source = dialogue_source(project / "Pipeline")
    font = read_glyph_source(glyph_source)
    edited = project / "Pipeline" / "편집할 파일"
    plans = {"kernel": kernel.load_manifest(edited / "INIT" / "KERNEL.BIN.json"),
             "world": world.load_manifest(edited / "WORLD" / "WORLD.BIN.json")}
    command_texts = command_ui.command_texts(project)
    reports = []
    for number in (1, 2, 3):
        label = f"Disc {number}"
        source, records = prepared[number]
        require(Path(source).resolve() == image_path(project / "OriginalROM", number).resolve(),
                label + ": prepared source path is not this project's original ROM")
        released = project / "빌드 결과" / f"FF7-Korean-Revision-Disc{number}.ppf"
        old_ppf = released.read_bytes()
        old_hash = sha256(old_ppf).hexdigest()
        with open_base(Path(source), number) as stream:
            original = Disc(stream)
            current = PatchedDisc(stream, old_ppf)
            revised = PatchedDisc(stream, PPF_HEADER + records)
            old_window = current.file("INIT", "WINDOW.BIN")[1]
            new_window = revised.file("INIT", "WINDOW.BIN")[1]
            require(new_window == modules["font.small_png"].apply_window(project, old_window), label + ": WINDOW differs from its native small PNG edits")
            with image_path(project / "OriginalROM-JP", number).open("rb") as jp:
                japanese_disc = Disc(jp)
                japanese_window = japanese_disc.file("INIT", "WINDOW.BIN")[1]
                japanese_command = kernel.archive(japanese_disc.file("INIT", "KERNEL.BIN")[1])[17].data
            new_atlas = small_latin.atlas(new_window)[0]
            jp_atlas = small_latin.atlas(japanese_window)[0]
            require(small_latin.tile(new_atlas, small_latin.J_TILE) ==
                    modules["font.small_png"].changes(project).get("J", small_latin.tile(jp_atlas, small_latin.JP_CODES["J"])),
                    label + ": restored small Latin J differs from Japanese original")
            assets, plain_kernel = baseline_assets(project, number, original, revised, font, plans)
            expected_assets, delta, expected_track, expected = builder.apply(project, number, original,
                                                                            font, assets, glyph_source)
            wanted_kernel = PatchedDisc(stream, PPF_HEADER + delta).file("INIT", "KERNEL.BIN")[1]
            kernel_lba, actual_kernel = revised.file("INIT", "KERNEL.BIN")
            require(kernel_lba == RELOCATION_START, label + ": enlarged KERNEL uses the wrong LBA")
            require(actual_kernel == wanted_kernel,
                    f"{label}: KERNEL is stale or differs from current source "
                    f"(prepared cache={metadata[number]['runtime'].get('cache_slots')}, "
                    f"current cache={expected['runtime'].get('cache_slots')})")
            require(metadata[number]["kernel_sha256"] == sha256(actual_kernel).hexdigest(),
                    label + ": KERNEL hash disagrees with prepared metadata")
            require(metadata[number]["runtime"] == expected["runtime"],
                    label + ": resident addresses/layout metadata is stale")
            runtime = expected["runtime"]
            plain_chunks, actual_chunks = kernel.archive(plain_kernel), kernel.archive(actual_kernel)
            first = sum(len(chunk.data) for chunk in actual_chunks[9:name.KERNEL_MEMBER])
            offset = runtime["address"] - name.KERNEL_RAM - first
            require(offset >= 0 and offset % 4 == 0 and
                    offset + runtime["bytes"] == len(actual_chunks[name.KERNEL_MEMBER].data),
                    label + ": dynamic resident address does not point to the complete appended code")
            require(runtime.get("small_mode") is True, label + ": current 8px resource runtime is missing")
            native, _ = field_edits.native_codes(original.file("INIT", "WINDOW.BIN")[1], japanese_window, font)
            charset = name.build_charset(native, glyph_source, japanese_window)
            small, small_bank = builder.small_context(project, original.file("INIT", "WINDOW.BIN")[1],
                                                       japanese_window, new_window, font, charset)
            draw_code, entries = render.build(runtime)
            resident, _ = name.runtime_bytes(runtime["address"], expected["resource"]["bank_lba"],
                                             name.scratch_tile(new_window), draw_code, small=small,
                                             scalar_ordinals=runtime.get("scalar_ordinals", ()))
            small_at = (small["bank_lba"] - builder.FONT_LBA) * DATA_SECTOR
            require(track_data[small_at:small_at + len(small_bank.raw_data)] == small_bank.raw_data,
                    label + ": full 8px bank differs from source/copy references")
            require(metadata[number]["small_font"] == small_bank.metadata,
                    label + ": 8px resource metadata is stale")
            require(actual_chunks[name.KERNEL_MEMBER].data[offset:offset + len(resident)] == resident,
                    label + ": decompressed resident machine code differs from current source")
            for folder, asset, data in expected_assets:
                require(revised.file(folder, asset)[1] == data,
                        f"{label} {folder or 'ROOT'}/{asset}: code/UI differs from current source")
            executable_name = next(asset for folder, asset, _ in expected_assets if folder is None)
            executable = revised.file(None, executable_name)[1]
            load = unpack_from("<I", executable, 0x18)[0]
            for site, _, delay, target in mode.HOOKS:
                at = site - load + 0x800
                wanted = pack("<II", 0x0C000000 | runtime[target] >> 2 & 0x3FFFFFF, delay)
                require(executable[at:at + 8] == wanted, f"{label}: stale mode hook at {site:#x}")
            for site, _, target in render.HOOKS:
                at = site - load + 0x800
                require(executable[at:at + 8] == pack("<II", render.jump(entries[target]), 0),
                        f"{label}: stale renderer hook at {site:#x}")
            table_at = mode.MENU_TABLE - load + 0x800
            require(unpack_from("<II", executable, table_at) == (builder.FONT_LBA, keyboard.LOAD_SIZE),
                    label + ": native name loader still uses the old overlay")
            if "save_header_loaded" in runtime:
                save = modules["font.name_save"]
                save_menu = revised.file("MENU", "SAVEMENU.MNU")[1]
                patched_save, _ = save.patch_menu(save_menu, runtime)
                require(save_menu == patched_save,
                        label + ": resident save-preview code is present but SAVEMENU hooks are missing/stale")
            require(track == expected_track, label + ": shared resource is stale or differs between discs")
            native, _ = field_edits.native_codes(original.file("INIT", "WINDOW.BIN")[1], japanese_window, font)
            charset = name.build_charset(native, glyph_source, japanese_window)
            characters = keyboard.ordered_characters(charset)
            require(track_data[keyboard.RARE_DATA - keyboard.MENU_RAM:
                               keyboard.RARE_DATA - keyboard.MENU_RAM + len(charset.records)] == charset.records,
                    label + ": menu rare glyph blob differs from current font")
            keys = keyboard.key_words(characters, charset)
            keys_at = keyboard.KEY_TABLE - keyboard.MENU_RAM
            require(track_data[keys_at:keys_at + len(keys)] == keys,
                    label + ": native keyboard keys differ from current alphabetical order/codebook")
            latin = keyboard.latin_words(revised.file("MENU", "NAMEMENU.MNU")[1], charset)
            latin_at = keyboard.LATIN_TABLE - keyboard.MENU_RAM
            require(track_data[latin_at:latin_at + len(latin)] == latin,
                    label + ": Latin/symbol keyboard table is stale")
            unused = track_data[latin_at + len(latin):keyboard.BACKUPS - keyboard.MENU_RAM]
            require(not any(unused), label + ": old expansion keys remain in the keyboard table")
            helper = keyboard.draw_key_program(runtime)
            cache = modules["font.name_small_cache"]
            cache_code, _ = cache.build(runtime, entries["packet_room"])
            cache_at = cache.ADDRESS - keyboard.MENU_RAM
            require(track_data[cache_at:cache_at + len(cache_code)] == cache_code,
                    label + ": NAME-only 8px cache helper is stale")
            helper_at = keyboard.DRAW_KEY - keyboard.MENU_RAM
            require(track_data[helper_at:helper_at + len(helper)] == helper,
                    label + ": actual NAME grid helper does not use the verified 8px runtime")
            preview_helper = keyboard.draw_name_program()
            preview_at = keyboard.DRAW_NAME - keyboard.MENU_RAM
            require(track_data[preview_at:preview_at + len(preview_helper)] == preview_helper,
                    label + ": actual NAME preview helper does not use the verified 12px renderer")
            font_calls = font_sizes(original, revised, number, runtime, keyboard)
            prefix = revised.file("MENU", "NAMEMENU.MNU")[1]
            for index, (_, default) in enumerate(default_names.load(project)[0]):
                at = default_names.MENU_OFFSET + index * default_names.NAME_SIZE
                encoded = default_names.official_name(default, charset.codes) + b"\xFF"
                require(prefix[at:at + len(encoded)] == encoded,
                        label + f": missing default name for slot {index}")
            require(track_data[:len(prefix)] == prefix, label + ": shared bundle and ISO NAMEMENU prefix disagree")
            old_chunks = kernel.archive(current.file("INIT", "KERNEL.BIN")[1])
            command_codes, _ = kernel_ui.font_context(original.file("INIT", "WINDOW.BIN")[1], japanese_window, font)
            expected_command = command_ui.command_current_encoding(japanese_command,
                                kernel.archive(original.file("INIT", "KERNEL.BIN")[1])[17].data,
                                command_texts, command_codes)
            actual_commands = kernel.strings(actual_chunks[17].data, 32, True)
            require([(entry.raw, entry.terminated) for entry in actual_commands] ==
                    [(entry.raw, entry.terminated) for entry in kernel.strings(expected_command, 32, True)],
                    label + ": compacted command32 labels differ from the declared current codec")
            ui_differences = []
            for table, (index, count) in kernel.TABLES.items():
                before = kernel.strings(old_chunks[index].data, count, table == "command")
                after = kernel.strings(actual_chunks[index].data, count, table == "command")
                canonical = kernel.strings(plain_chunks[index].data, count, table == "command")
                for i, (a, b, c) in enumerate(zip(before, after, canonical, strict=True)):
                    require((b.raw, b.terminated) == (c.raw, c.terminated),
                            f"{label} KERNEL {table} #{i}: name runtime changed table text")
                    if (a.raw, a.terminated) != (b.raw, b.terminated):
                        require(table == "command" and 0 <= i < 32 or i in plans["kernel"].get(number, {}).get(table, {}),
                                f"{label} KERNEL {table} #{i}: unrequested text change")
                        ui_differences.append(f"{table}/{i}")
            old_world = world.strings(world.module(current.file("WORLD", "WORLD.BIN")[1]))
            new_world = world.strings(world.module(revised.file("WORLD", "WORLD.BIN")[1]))
            require(old_world == new_world, label + ": released WORLD dialogue changed")
            fields = fields_unchanged(current, revised, label)
            lengths = field_overlay(current, revised, modules["font.field_names"], label)
            reports.append({"disc": number, "kernel_lba": kernel_lba, "kernel_bytes": len(actual_kernel),
                            "resident_address": runtime["address"], "resident_bytes": len(resident),
                            "cache_slots": runtime["cache_slots"], "cache_stride": runtime["record_bytes"],
                            "kernel_sha256": sha256(actual_kernel).hexdigest(), "fields_preserved": fields,
                            "field_loader_lengths_checked": lengths, "kernel_ui_input_changes": ui_differences,
                            "window_sha256": sha256(new_window).hexdigest(), "font_sizes": font_calls,
                            "small_bank_sha256": sha256(small_bank.raw_data).hexdigest(),
                            "declared_command_codec_rows_checked": 32})
        require(sha256(released.read_bytes()).hexdigest() == old_hash,
                label + ": released PPF changed while verifying")
        print(label + ": current source code/resource and released dialogue/font preservation passed", flush=True)
    for module_name, digest in source_hashes.items():
        require(sha256(Path(modules[module_name].__file__).read_bytes()).hexdigest() == digest,
                module_name + ": source changed during verification; rebuild and verify again")
    require(sha256(review_path.read_bytes()).hexdigest() == review_sha256,
            "private small-font review JSON changed during verification")
    return {"discs": reports, "resource_sectors": 87, "private_small_review_sha256": review_sha256, "resource_sha256": sha256(track).hexdigest(),
            "current_source_sha256": source_hashes, "all_three_resources_equal": True,
            "native_small_png_edits_verified": True,
            "large_font_and_non_font_pixels_preserved": True,
            "released_story_translation_preserved": True, "writes": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    with args.prepared.open("rb") as stream:
        prepared = pickle.load(stream)
    print(json.dumps(verify(args.project, prepared), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
