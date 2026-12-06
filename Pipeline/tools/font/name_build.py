"""Build the shared name font track and its three original-disc overlays."""
from hashlib import sha256
import json
import re

from common.disc import DATA_SECTOR, RAW_SECTOR, Disc, image_path
from build.relocate import kernel_records
from font import name_keyboard, name_keyboard_ext, name_mode, name_render, name_runtime, name_save, world_names, small_latin, small_resource, small_runtime, small_png
from font.psx_pages import dialogue_source
from text import default_names, field_edits, kernel, kernel_ui, menu_catalog, command_ui

FONT_FILE = "FF7-Korean-Font.bin"
FONT_LBA = 317741


def menu_views(project):
    """User files contain Japanese/Korean only; protected English stays internal."""
    result = {}
    base = project / "Pipeline" / "편집할 파일"
    for asset in dict.fromkeys(slot.asset for slot in menu_catalog.SLOTS):
        relative = "ROOT/SLPS.json" if asset == "ROOT" else f"MENU/{asset}.json"
        values = json.loads((base / relative).read_text(encoding="utf-8-sig"))
        defaults = menu_catalog.default_view(asset)
        expected = {jp for jp in defaults if re.search("[ぁ-ヶ一-龯]", jp)}
        if (not isinstance(values, dict) or values.keys() != expected
                or any(not isinstance(text, str) for text in values.values())):
            raise ValueError(f"{relative}: edit only Korean values beside the original Japanese keys")
        defaults.update(values)
        menu_catalog.compile_view(asset, defaults)
        result[asset] = defaults
    return result



def small_context(project, stock_window, japanese_window, current_window, font, charset):
    from text.command_ui import command_texts, native_limit_text

    resource = small_resource.build(project, stock_window, japanese_window, charset,
                                    current_window=current_window, font=font, glyph_overrides=small_png.changes(project))
    commands = command_texts(project)
    fallback = resource.fallback(commands)
    command_codes, _ = kernel_ui.font_context(stock_window, japanese_window, font)
    if set(fallback.ids) != {resource.glyph_index(command_codes[c]) for text in commands for c in text}:
        raise ValueError("resident command glyph IDs differ from the actual command codec")
    limit_label = native_limit_text(commands)
    atlas = small_latin.atlas(current_window)[0]
    tile = small_latin.tile(atlas, small_latin.J_TILE)
    stock_j = bytes(tile[i] | tile[i + 1] << 4 for i in range(0, 64, 2))
    bank_lba = FONT_LBA + name_keyboard_ext.LOAD_SIZE // DATA_SECTOR + len(name_runtime.packed_bank(charset)) // DATA_SECTOR
    return {"bank_lba": bank_lba, "stock_j": stock_j,
            "fallback": fallback.entries, "sidecar": fallback.sidecar, "limit_label": limit_label}, resource


def apply(project, number, disc, font, changes, font_source=None):
    """Return normal assets, relocated KERNEL records, shared track and evidence."""
    assets = {(folder, name): data for folder, name, data in changes}
    if len(assets) != len(changes):
        raise ValueError("multiple changes target the same name-build asset")
    initial_keys = set(assets)
    window = assets.get(("INIT", "WINDOW.BIN"), disc.file("INIT", "WINDOW.BIN")[1])
    window = small_png.apply_window(project, window)
    assets["INIT", "WINDOW.BIN"] = window
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        reference = Disc(stream).file("INIT", "WINDOW.BIN")[1]
    native, _ = field_edits.native_codes(disc.file("INIT", "WINDOW.BIN")[1], reference, font)
    charset = name_runtime.build_charset(native, font_source or dialogue_source(project / "Pipeline"), reference)
    characters = name_keyboard_ext.ordered_characters(charset)
    bank_lba = FONT_LBA + name_keyboard_ext.LOAD_SIZE // DATA_SECTOR
    original_kernel = assets.pop(("INIT", "KERNEL.BIN"))
    command_entries = kernel.strings(kernel.archive(original_kernel)[17].data, 32, True)
    command_texts = command_ui.command_texts(project)
    command_codes, _ = kernel_ui.font_context(disc.file("INIT", "WINDOW.BIN")[1], reference, font)
    if [entry.raw for entry in command_entries] != [b"".join(command_codes[c] for c in text) for text in command_texts]:
        raise ValueError("current command consumer hooks require the matching approved32-label codec")
    original_kernel, compaction = small_runtime.compact_kernel_text(original_kernel)
    small, small_bank = small_context(project, disc.file("INIT", "WINDOW.BIN")[1], reference, window, font, charset)
    from text import scene
    scalar_ordinals = tuple(sorted(set(scene.extended_ordinals(assets.get(scene.ASSET, disc.file(*scene.ASSET)[1])))
                                   | set(kernel.extended_ordinals(original_kernel))))
    tile = name_runtime.scratch_tile(window)
    _, runtime = name_runtime.kernel_payload(original_kernel, charset, bank_lba, tile, file_limit=24576, small=small, scalar_ordinals=scalar_ordinals)
    executable_key = (None, f"SLPS_010.{56 + number}")
    executable = assets.get(executable_key, disc.file(*executable_key)[1])
    executable, draw_code, render_report = name_render.patch_executable(executable, runtime)
    packed_kernel, runtime = name_runtime.kernel_payload(original_kernel, charset, bank_lba, tile,
                                                       draw_code=draw_code, file_limit=24576, small=small, scalar_ordinals=scalar_ordinals)
    executable, money_layout = small_runtime.patch_money_layout(executable)
    executable, small_loader_report = small_runtime.patch_executable(executable, runtime)
    executable, mode_report = name_mode.patch_executable(executable, runtime)
    executable, table_report = name_mode.patch_name_table(executable, FONT_LBA, name_keyboard_ext.LOAD_SIZE)
    assets[executable_key] = executable
    save_key = ("MENU", "SAVEMENU.MNU")
    save_menu = assets.get(save_key, disc.file(*save_key)[1])
    assets[save_key], save_report = name_save.patch_menu(save_menu, runtime)
    world_key = ("WORLD", "WORLD.BIN")
    world = assets.get(world_key, disc.file(*world_key)[1])
    assets[world_key], world_report = world_names.patch_world(world, runtime)
    menu_key = ("MENU", "NAMEMENU.MNU")
    # Fixed name-prompt glyphs must survive all temporary keyboard aliases.
    index, count = kernel.TABLES["battle"]
    prompt = kernel.strings(kernel.archive(original_kernel)[index].data, count)[10].raw
    views = menu_views(project)
    fixed = prompt + b"".join(charset.codes[char]
                              for text in menu_catalog.compile_view("NAMEMENU.MNU", views["NAMEMENU.MNU"]).values()
                              for char in text)
    protected = tuple(sorted({fixed[i + 1] for i in range(len(fixed) - 1)
                              if fixed[i] == 0xFE and 0 < fixed[i + 1] < 0xB4}))
    _, initial = default_names.load(project)
    menu = name_keyboard_ext.bundle(assets[menu_key], charset, characters, runtime, protected,
                                    unnamed_name=initial[0][1])
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        original = Disc(stream)
        latin_keys = name_keyboard_ext.latin_keys(assets[menu_key], charset)
        symbols = name_keyboard.source_coverage(original.file(*menu_key)[1], disc.file(*menu_key)[1],
                                               charset, latin_keys)
        codes, metric = menu_catalog.font_context(disc.file("INIT", "WINDOW.BIN")[1], reference, font,
                                                  {char: charset.codes[char] for char in menu_catalog.EXTENDED_MENU_GLYPHS})
        from text.menu_ui import advances
        metric.update(advances(window))
        menu_report = []
        for asset, view in views.items():
            values = menu_catalog.compile_view(asset, view)
            for slot in menu_catalog.slots(asset):
                if slot.font == "large" and menu_catalog.small_output(slot):
                    for character in values[slot.japanese]:
                        small_bank.glyph_index(codes[character])
            key = executable_key if asset == "ROOT" else ("MENU", asset)
            raw = menu if key == menu_key else assets.get(key, disc.file(*key)[1])
            updated = menu_catalog.apply_asset(asset, raw, original.file(*key)[1], disc.file(*key)[1],
                                               codes, metric, view,
                                               mixed_draw_address=runtime["equipment_mixed"],
                                               custom_button_draw_address=runtime["custom_button_draw"],
                                               current_small_draw=runtime["small_draw"],
                                               extras_only=key in initial_keys)
            updated, kernel_calls = kernel_ui.patch_asset(asset, updated)
            updated, command_calls = command_ui.patch_asset(asset, updated, runtime["small_draw"],
                                                            runtime["native_limit_getter"])
            if key == menu_key:
                menu = updated
            else:
                assets[key] = updated
            menu_report.append({"asset": asset, "slots": len(menu_catalog.slots(asset)),
                                "editable_rows": len([jp for jp in view if re.search("[ぁ-ヶ一-龯]", jp)]),
                                "kernel_ui_calls": kernel_calls, "command_calls": command_calls})
    assets[menu_key] = menu[:len(assets[menu_key])]
    battle_key = ("BATTLE", "BATTLE.X")
    assets[battle_key], battle_commands = command_ui.patch_asset(
        "BATTLE.X", assets.get(battle_key, disc.file(*battle_key)[1]),
        runtime["small_draw"], runtime["native_limit_getter"])
    resource, resource_report = name_runtime.resource_bytes(charset, menu, FONT_LBA, small_bank.raw_data)
    if resource_report["bank_lba"] != bank_lba:
        raise ValueError("name menu and font bank use different physical LBAs")
    if resource_report["small_bank_lba"] != small["bank_lba"]:
        raise ValueError("small glyph loader and shared track use different LBAs")
    report = {"small_font": small_bank.metadata, "small_loader": small_loader_report,
              "kernel_text_compaction": compaction, "money_layout": money_layout,
              "battle_command_calls": battle_commands, "disc": number, "save_name_bytes": name_runtime.PARTY_NAME_BYTES,
              "party_name_cells": name_keyboard_ext.PARTY_NAME_CELLS,
              "chocobo_name_bytes": name_runtime.NAME_BYTES, "chocobo_name_cells": name_keyboard_ext.CHOCOBO_NAME_CELLS,
              "keyboard_hangul": len(characters), "display_hangul": len(characters) + len(charset.rare),
              "display_only_rare_hangul": len(charset.rare), "hangul_pages": name_keyboard_ext.HANGUL_PAGES,
              "latin_page": name_keyboard_ext.LATIN_PAGE + 1, "original_name_symbols": symbols,
              "existing_expanded_symbols": list(name_keyboard.RESTORED_SYMBOLS.values()),
              "latin_keys": sum(code != bytes((name_keyboard.SPACE_CODE,)) for code in latin_keys),
              "latin_selectable_cells": len(latin_keys),
              "latin_space_cells": [(cell // 10 + 1, cell % 10 + 1)
                                    for cell, code in enumerate(latin_keys) if code == bytes((name_keyboard.SPACE_CODE,))],
              "keyboard_y_shift": name_keyboard_ext.KEY_Y - 98, "order": "Hangul Unicode dictionary order",
              "first_page": "".join(characters[:90]), "protected_prompt_slots": protected,
              "runtime": runtime, "renderer": render_report, "mode_hooks": mode_report,
              "name_loader": table_report, "save_preview": save_report, "world_names": world_report, "resource": resource_report,
              "kernel_sha256": sha256(packed_kernel).hexdigest(), "menu_catalog": menu_report}
    revised = [(folder, name, data) for (folder, name), data in assets.items()]
    return revised, kernel_records(disc, packed_kernel), resource, report


def cue_tail(source, filename=FONT_FILE):
    size = source.stat().st_size
    if size % RAW_SECTOR:
        raise ValueError("the original disc is not a complete raw-sector image")
    return name_runtime.track2_cue(filename, size // RAW_SECTOR, FONT_LBA)
