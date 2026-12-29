"""Build the shared name font track and its three original-disc overlays."""
from hashlib import sha256
import gzip
import json
import re

from build.cache import key as cache_key, remember

from common.disc import DATA_SECTOR, RAW_SECTOR, Disc, image_path
from build.relocate import kernel_records
from font import name_keyboard, name_keyboard_ext, name_mode, name_render, name_runtime, name_save, world_names, small_latin, small_resource, small_runtime, small_png
from font.dialogue import install_shop_eot
from font.psx_pages import dialogue_source
from text import battle_title, default_names, field_edits, kernel, kernel_ui, menu_catalog, command_ui

FONT_FILE = "FF7-Korean-Font.bin"
FONT_LBA = 317741


def menu_view(project, asset):
    """User files contain Japanese/Korean only; protected English stays internal."""
    base = project / "Pipeline" / "편집할 파일"
    relative = menu_catalog.edit_path(asset)
    values = json.loads((base / relative).read_text(encoding="utf-8-sig"))
    defaults = menu_catalog.default_view(asset)
    expected = {jp for jp in defaults if re.search("[ぁ-ヶ一-龯]", jp)}
    if (not isinstance(values, dict) or values.keys() != expected
            or any(not isinstance(text, str) for text in values.values())):
        raise ValueError(f"{relative}: edit only Korean values beside the original Japanese keys")
    defaults.update(values)
    return defaults


def menu_views(project, *, cache=None):
    result = {}
    for asset in dict.fromkeys(slot.asset for slot in menu_catalog.SLOTS):
        relative = menu_catalog.edit_path(asset)
        version = cache_key(cache.files((project / "Pipeline/편집할 파일" / relative,))) if cache else None
        result[asset] = remember(cache, "메뉴 편집 읽기", asset, version, menu_view, project, asset)
        if not cache:
            menu_catalog.compile_view(asset, result[asset])
    return result



def small_context(project, stock_window, japanese_window, current_window, font, charset, *,
                  commands=None, coin_caption="", battle_status=()):
    from text.command_ui import command_texts, native_limit_text

    resource = small_resource.build(project, stock_window, japanese_window, charset,
                                    current_window=current_window, font=font, glyph_overrides=small_png.changes(project))
    commands = command_texts(project) if commands is None else commands
    # The full small-font bank is menu-only. Battle status popups must be
    # complete even when only the resident fallback is available.
    battle_text = (*commands, coin_caption, *battle_status)
    fallback = resource.fallback(battle_text)
    menu_codes, _ = menu_catalog.font_context(
        stock_window, japanese_window, font,
        {char: charset.codes[char] for char in menu_catalog.EXTENDED_MENU_GLYPHS})
    expected = {resource.glyph_index(menu_codes[c]) for text in battle_text for c in text}
    if set(fallback.ids) != expected:
        raise ValueError("resident battle glyph IDs differ from the actual command, caption or status codec")
    limit_label = native_limit_text(commands)
    atlas = small_latin.atlas(current_window)[0]
    tile = small_latin.tile(atlas, small_latin.J_TILE)
    stock_j = bytes(tile[i] | tile[i + 1] << 4 for i in range(0, 64, 2))
    bank_sectors = (name_runtime.GLYPH_COUNT + name_runtime.GLYPHS_PER_SECTOR - 1) // name_runtime.GLYPHS_PER_SECTOR
    bank_lba = FONT_LBA + name_keyboard_ext.LOAD_SIZE // DATA_SECTOR + bank_sectors
    return {"bank_lba": bank_lba, "stock_j": stock_j,
            "fallback": fallback.entries, "sidecar": fallback.sidecar, "limit_label": limit_label}, resource


def apply(project, number, disc, font, changes, font_source=None, *, cache=None, command_plans=None):
    """Return normal assets, relocated KERNEL records, shared track and evidence."""
    assets = {(folder, name): data for folder, name, data in changes}
    if len(assets) != len(changes):
        raise ValueError("multiple changes target the same name-build asset")
    initial_keys = set(assets)
    window_key = ("INIT", "WINDOW.BIN")
    window = assets[window_key] if window_key in assets else disc.file(*window_key)[1]
    kernel_key = ("INIT", "KERNEL.BIN")
    original_kernel = assets.pop(kernel_key)
    glyph_source = font_source or dialogue_source(project / "Pipeline")
    from text import scene
    scene_input = assets[scene.ASSET] if scene.ASSET in assets else disc.file(*scene.ASSET)[1]
    commands = remember(cache, "공용 전투 명령", "명령",
                        cache_key(cache.sources, command_plans) if cache else None,
                        command_ui.command_texts, project, command_plans)
    views = menu_views(project, cache=cache)
    battle_view = views["BATTLE.X"]
    coin_caption = battle_view[menu_catalog.COIN_CAPTION]
    battle_status = tuple(dict.fromkeys(battle_view[row["jp"]] for row in menu_catalog.EXTRA_TABLES["extra_slots"]
                                        if row["asset"] == "BATTLE.X" and row.get("table") == "status.txt"))
    png_root = project / "Pipeline/편집할 파일/INIT/WINDOW.BIN"
    glyph_inputs = cache.files((*cache.font_inputs, *png_root.rglob("*.png"))) if cache else None

    def font_assets():
        stock = disc.file(*window_key)[1]
        with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
            reference = Disc(stream).file(*window_key)[1]
        updated = install_shop_eot(small_png.apply_window(project, window))
        native, _ = field_edits.native_codes(stock, reference, font)
        charset = name_runtime.build_charset(native, glyph_source, reference)
        small, resource = small_context(project, stock, reference, updated, font, charset,
                                        commands=commands, coin_caption=coin_caption, battle_status=battle_status)
        return (stock, reference, updated, (charset.codes, charset.rare, charset.records), small,
                (resource.records, resource.sidecar, resource.raw16, resource.labels,
                 resource.rare, resource.label_ids, resource.metadata))

    version = cache_key(cache.disc_version(number), font, glyph_inputs, window, commands, coin_caption, battle_status) if cache else None
    stock, reference, window, charset_data, small, small_data = remember(
        cache, "공유 글꼴 자원", number, version, font_assets)
    assets[window_key] = window
    charset = name_runtime.Charset(*charset_data)
    small_bank = small_resource.SmallResource(*small_data)
    characters = name_keyboard_ext.ordered_characters(charset)
    bank_lba = FONT_LBA + name_keyboard_ext.LOAD_SIZE // DATA_SECTOR
    command_entries = kernel.strings(kernel.archive(original_kernel)[17].data, 32, True)
    command_codes, _ = kernel_ui.font_context(stock, reference, font)
    if [entry.raw for entry in command_entries] != [b"".join(command_codes[c] for c in text) for text in commands]:
        raise ValueError("current command consumer hooks require the matching approved32-label codec")
    original_kernel, compaction = remember(cache, "KERNEL 본문 정리", number,
                                           cache_key(original_kernel) if cache else None,
                                           small_runtime.compact_kernel_text, original_kernel)
    scene_ordinals = remember(cache, "SCENE 사용 글리프", number, cache_key(scene_input) if cache else None,
                              scene.extended_ordinals, scene_input)
    kernel_ordinals = remember(cache, "KERNEL 사용 글리프", number,
                               cache_key(original_kernel) if cache else None,
                               kernel.extended_ordinals, original_kernel)
    scalar_ordinals = tuple(sorted(set(scene_ordinals) | set(kernel_ordinals)))
    tile = name_runtime.scratch_tile(window)
    resident_key = cache_key(original_kernel, bank_lba, tile, small, scalar_ordinals) if cache else None

    def runtime_addresses():
        members = [chunk.data for chunk in kernel.archive(original_kernel)]
        return name_runtime.plan_resident_kernel(members, bank_lba, tile, b"", small, scalar_ordinals)[1]

    runtime = remember(cache, "KERNEL 런타임 주소", number, resident_key, runtime_addresses)
    executable_key = (None, f"SLPS_010.{56 + number}")
    executable = assets[executable_key] if executable_key in assets else disc.file(*executable_key)[1]
    executable, draw_code, render_report = remember(
        cache, "ROOT 렌더러", number, cache_key(executable, runtime) if cache else None,
        name_render.patch_executable, executable, runtime)
    packed_kernel, runtime = remember(cache, "KERNEL 상주 코드", number,
                                      cache_key(resident_key, draw_code, charset.rare) if cache else None,
                                      name_runtime.kernel_payload, original_kernel, charset, bank_lba, tile,
                                      draw_code=draw_code, file_limit=24576, small=small, scalar_ordinals=scalar_ordinals)
    def install_executable():
        patched, money = small_runtime.patch_money_layout(executable)
        patched, loader = small_runtime.patch_executable(patched, runtime)
        patched, mode = name_mode.patch_executable(patched, runtime)
        patched, table = name_mode.patch_name_table(patched, FONT_LBA, name_keyboard_ext.LOAD_SIZE)
        return patched, money, loader, mode, table

    version = cache_key(executable, runtime, FONT_LBA, name_keyboard_ext.LOAD_SIZE) if cache else None
    patched, money_layout, small_loader_report, mode_report, table_report = remember(
        cache, "ROOT 이름 연결", number, version, install_executable)
    assets[executable_key] = patched
    save_key = ("MENU", "SAVEMENU.MNU")
    save_menu = assets[save_key] if save_key in assets else disc.file(*save_key)[1]
    assets[save_key], save_report = remember(
        cache, "저장 메뉴 이름", number, cache_key(save_menu, runtime) if cache else None,
        name_save.patch_menu, save_menu, runtime)
    world_key = ("WORLD", "WORLD.BIN")
    world = assets[world_key] if world_key in assets else disc.file(*world_key)[1]
    world_version = cache_key(world, runtime["world_named_copy"], runtime["world_party_copy"]) if cache else None
    assets[world_key], world_report = remember(cache, "WORLD 이름 출력", number, world_version,
                                                world_names.patch_world, world, runtime)
    menu_key = ("MENU", "NAMEMENU.MNU")
    # Fixed name-prompt glyphs must survive all temporary keyboard aliases.
    index, count = kernel.TABLES["battle"]
    prompt = kernel.strings(kernel.archive(original_kernel)[index].data, count)[10].raw
    fixed = prompt + b"".join(charset.codes[char]
                              for text in menu_catalog.compile_view("NAMEMENU.MNU", views["NAMEMENU.MNU"]).values()
                              for char in text)
    protected = tuple(sorted({fixed[i + 1] for i in range(len(fixed) - 1)
                              if fixed[i] == 0xFE and 0 < fixed[i + 1] < 0xB4}))
    _, initial = default_names.load(project)
    keyboard_version = cache_key(assets[menu_key], charset.codes, charset.rare, characters,
                                 runtime, protected, initial[0][1]) if cache else None
    menu = remember(cache, "이름 키보드", number, keyboard_version, name_keyboard_ext.bundle,
                    assets[menu_key], charset, characters, runtime, protected, unnamed_name=initial[0][1])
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
        menu_font_key = cache_key(codes, metric) if cache else None
        for asset, view in views.items():
            key = menu_catalog.asset_path(asset, number)
            raw = menu if key == menu_key else assets.get(key)
            menu_version = cache_key(cache.disc_version(number), raw, view, menu_font_key,
                                     *(runtime[k] for k in ("equipment_mixed", "custom_button_draw", "small_draw",
                                                           "native_limit_getter")),
                                     key in initial_keys) if cache else None

            def patch_menu():
                values = menu_catalog.compile_view(asset, view)
                for slot in menu_catalog.slots(asset):
                    if slot.font == "large" and menu_catalog.small_output(slot):
                        for character in values[slot.japanese]:
                            small_bank.glyph_index(codes[character])
                stock = disc.file(*key)[1]
                reference_data = original.file(*key)[1]
                current = stock if raw is None else raw
                if asset == "BATTLE.X":
                    current, reference_data, stock_data = (gzip.decompress(data[8:])
                                                           for data in (current, reference_data, stock))
                else:
                    stock_data = stock
                updated = menu_catalog.apply_asset(asset, current, reference_data, stock_data,
                                                   codes, metric, view,
                                                   mixed_draw_address=runtime["equipment_mixed"],
                                                   custom_button_draw_address=runtime["custom_button_draw"],
                                                   current_small_draw=runtime["small_draw"],
                                                   extras_only=key in initial_keys, values=values)
                if asset == "BATTLE.X":
                    packed = gzip.compress(updated, compresslevel=9, mtime=0)
                    if len(packed) > len(stock) - 8:
                        raise ValueError("BATTLE.X: updated literal text exceeds the overlay allocation")
                    output = stock[:8] + packed + bytes(len(stock) - 8 - len(packed))
                    if gzip.decompress(output[8:]) != updated:
                        raise ValueError("BATTLE.X: literal text failed its compression round-trip")
                    updated = output
                updated, kernel_calls = kernel_ui.patch_asset(asset, updated)
                updated, command_calls = command_ui.patch_asset(asset, updated, runtime["small_draw"],
                                                                runtime["native_limit_getter"])
                return updated, kernel_calls, command_calls

            updated, kernel_calls, command_calls = remember(
                cache, "메뉴 최종", (number, asset), menu_version, patch_menu)
            if key == menu_key:
                menu = updated
            else:
                assets[key] = updated
            menu_report.append({"asset": asset, "slots": len(menu_catalog.slots(asset)),
                                "editable_rows": len([jp for jp in view if re.search("[ぁ-ヶ一-龯]", jp)]),
                                "kernel_ui_calls": kernel_calls, "command_calls": command_calls})
    assets[menu_key] = menu[:len(assets[menu_key])]
    battle_key = ("BATTLE", "BATTLE.X")
    battle = assets[battle_key] if battle_key in assets else disc.file(*battle_key)[1]
    version = cache_key(battle, runtime["small_draw"], runtime["native_limit_getter"]) if cache else None
    assets[battle_key], battle_commands = remember(
        cache, "전투 명령 출력", number, version, command_ui.patch_asset,
        "BATTLE.X", battle, runtime["small_draw"], runtime["native_limit_getter"])
    assets[battle_key] = battle_title.apply(assets[battle_key], runtime)
    small_data = small_bank.raw_data
    track_version = cache_key(charset.records, menu, FONT_LBA, small_data) if cache else None
    resource, resource_report = remember(cache, "공유 글꼴 트랙", "Font BIN", track_version,
                                         name_runtime.resource_bytes, charset, menu, FONT_LBA, small_data)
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
    records = remember(cache, "KERNEL 재배치", number,
                       cache_key(cache.disc_version(number), packed_kernel) if cache else None,
                       kernel_records, disc, packed_kernel)
    return revised, records, resource, report


def cue_tail(source, filename=FONT_FILE):
    size = source.stat().st_size
    if size % RAW_SECTOR:
        raise ValueError("the original disc is not a complete raw-sector image")
    return name_runtime.track2_cue(filename, size // RAW_SECTOR, FONT_LBA)
