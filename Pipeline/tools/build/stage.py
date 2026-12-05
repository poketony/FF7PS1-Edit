from os.path import relpath
from pathlib import Path
from struct import unpack_from

from common.disc import (
    RAW_SECTOR, Disc, checksummed_sector, image_path, open_base, ppf_records, write_image,
)
from build.cache import digest, file_keys, key, remember
from common.paths import EDITED
from opening import stage as opening
from text import legacy


STEM = "FF7-Korean-Revision"
PPF_HEADER = b"PPF30\x02" + b"FF7 International Korean revision".ljust(50, b" ") + bytes(4)


class PreparedDiscs(dict):
    def __init__(self):
        super().__init__()
        self.font_track = b""
        self.name_metadata = []


def dialogue_files(disc, number, opening_only, opening_override):
    directory, filename = "FIELD", opening.NAME
    _, source = disc.file(directory, filename)
    revised = opening.apply(source, number) if opening_override is None else opening_override
    dialogue = {filename: revised}
    if not opening_only:
        names = ["COLNE_6.DAT", "MD1_1.DAT", "MDS7PLR2.DAT"]
        if number == 1:
            names.append("NRTHMK.DAT")
        for filename in names:
            _, source = disc.file(directory, filename)
            dialogue[filename] = legacy.apply(source, number, filename)
    return dialogue


def prepared_dialogue(project, number, disc, opening_only, reviewed_dialogue):
    revised = None
    if reviewed_dialogue:
        if opening_only:
            raise ValueError("choose the opening-only build or the reviewed dialogue build")
        from text.approved import apply_opening_dialogue

        data = disc.file("FIELD", opening.NAME)[1]
        revised = apply_opening_dialogue(project, number, disc, opening.apply(data, number))
    return dialogue_files(disc, number, opening_only, revised)


def records_for_disc(disc, number, opening_only, graphics, opening_override=None, field_payloads=None, *, cache=None):
    boot = disc.sector(16)
    if boot != checksummed_sector(boot):
        raise ValueError(f"Disc {number}: invalid source sector checksum")
    fields = dialogue_files(disc, number, opening_only, opening_override) if field_payloads is None else field_payloads
    changes = []
    resized_fields = {}
    resized_dialogue = []
    resized_backgrounds = []
    seen = set()
    assets = [("FIELD", name, replacement) for name, replacement in fields.items()]
    assets.extend(graphics)
    for folder, name, replacement in assets:
        if (folder, name) in seen:
            raise ValueError(f"{folder}/{name}: multiple changes target the same asset")
        seen.add((folder, name))
        lba, source = disc.file(folder, name)
        if len(replacement) != len(source):
            if folder == "FIELD" and name.endswith(".MIM"):
                resized_backgrounds.append((lba, len(source), len(replacement)))
            elif folder != "FIELD" or not name.endswith(".DAT") or name not in fields:
                raise ValueError(f"{folder}/{name}: the file allocation would change")
            else:
                resized_dialogue.append((lba, len(source), len(replacement)))
            resized_fields[name] = len(replacement)
        changes.append((lba, replacement))
    if resized_fields:
        changes.append(disc.resize_files("FIELD", resized_fields))
    if resized_dialogue or resized_backgrounds:
        from font.field_runtime import FIELD_OVERLAY, update_dat_lengths
        from graphics.field_background import update_mim_lengths

        address, stock = disc.file("FIELD", FIELD_OVERLAY)
        current = fields.get(FIELD_OVERLAY, stock)
        if resized_dialogue:
            version = key(current, resized_dialogue) if cache else None
            current = remember(cache, "FIELD 로더 길이", number, version, update_dat_lengths,
                               current, resized_dialogue)
        if resized_backgrounds:
            version = key(current, resized_backgrounds) if cache else None
            current = remember(cache, "배경 로더 길이", number, version, update_mim_lengths,
                               current, resized_backgrounds)
        changes = [(lba, data) for lba, data in changes if lba != address]
        changes.append((address, current))

    result = bytearray()
    for lba, replacement in sorted(changes, key=lambda edit: edit[0]):
        version = key(cache.sources[number - 1], replacement) if cache else None
        result.extend(remember(cache, "PPF 섹터", (number, lba), version, ppf_records,
                               disc, lba, replacement))
    return result


def field_plan_for_cache(path):
    from text.field_edits import load_manifest

    return {number: dict(maps) for number, maps in load_manifest(path).items()}


def prepare(project, opening_only=False, graphics_edits=None, reviewed_dialogue=False,
            field_edits=None, font_source=None, kernel_edits=None, default_names=False,
            scene_edits=None, world_edits=None, chocobo_edits=None, *, cache=None):
    if graphics_edits:
        from graphics import stage as graphics
        if isinstance(graphics_edits, Path):
            graphics_edits = (graphics_edits,)
    edits = {}
    kernel_plan = {}
    scene_plan = {}
    world_plan = {}
    font = None
    if default_names or any(value is not None for value in (field_edits, kernel_edits, scene_edits, world_edits, chocobo_edits)):
        from font.psx_pages import dialogue_source, read_glyph_source
        font = read_glyph_source(font_source or dialogue_source(project / "Pipeline"))
    if default_names or field_edits is not None:
        from text import field_edits as field_text
    if reviewed_dialogue:
        from font import dialogue, small_latin
        from text import line_layout, menu_ui

        comma_path = project / "Pipeline" / EDITED / "INIT" / "WINDOW.BIN" / "쉼표.png"
        comma = dialogue.read_comma(comma_path) if comma_path.is_file() else None

    if field_edits is not None:
        manifests = (field_edits,) if isinstance(field_edits, Path) else field_edits
        from text.workspace import metadata_path

        for manifest in manifests:
            metadata = metadata_path(manifest)
            version = key(digest(manifest), digest(metadata) if metadata else None) if cache else None
            field_plan = remember(cache, "FIELD 편집 읽기", manifest.name, version, field_plan_for_cache, manifest)
            for number, fields in field_plan.items():
                for name, rows in fields.items():
                    combined = edits.setdefault(number, {}).setdefault(name, {})
                    if combined.keys() & rows.keys():
                        raise ValueError(f"Disc {number} {name}: repeated edit across field manifests")
                    combined.update(rows)
    if default_names or kernel_edits is not None or scene_edits is not None:
        from text import kernel
    if default_names:
        from text import default_names as names
    if kernel_edits is not None:
        kernel_plan = kernel.load_manifest(kernel_edits)
    if scene_edits is not None:
        from text import scene
        scene_plan = scene.load_manifest(scene_edits)
    if world_edits is not None:
        from text import world
        world_plan = world.load_manifest(world_edits)
    if chocobo_edits is not None:
        from text import chocobo
        chocobo_plan = chocobo.load_manifest(chocobo_edits)

    source = project / "OriginalROM"
    edited = project / "Pipeline" / EDITED
    if cache:
        sources = cache.sources
        font_key = key(font)
        names_key = file_keys((edited / "INIT/기본 이름.json",))
        menu_key = file_keys([*(edited / "MENU").glob("*.json"), edited / "ROOT/SLPS.json"])
        small_font_key = file_keys((edited / "INIT/WINDOW.BIN").rglob("*.png"))
        graphics_keys = {path: file_keys([path, *path.parent.rglob("*.png")]) for path in graphics_edits or ()}
    prepared = PreparedDiscs()
    for number in (1, 2, 3):
        print(f"Disc {number}: rebuilding edits from the source ROM", flush=True)
        path = image_path(source, number)
        with open_base(path, number) as stream:
            disc = Disc(stream)
            disc_key = key(sources[number - 1], sources[number + 2], font_key) if cache else None
            changes = []
            for manifest in graphics_edits or ():
                version = key(sources, graphics_keys[manifest]) if cache else None
                changes.extend(remember(cache, "그래픽", (number, str(manifest)), version,
                                        graphics.edits_for_disc, project, disc, number, manifest))
            version = key(disc_key, opening_only, reviewed_dialogue) if cache else None
            fields = remember(cache, "오프닝", number, version, prepared_dialogue,
                              project, number, disc, opening_only, reviewed_dialogue)
            if reviewed_dialogue:
                version = key(disc_key, menu_key) if cache else None
                menu_assets = remember(cache, "메뉴", number, version, menu_ui.edits_for_disc,
                                       project, number, disc, font=font)
                for folder, name, data in menu_assets:
                    if folder is None:
                        data = small_latin.patch_menu_renderer(data)
                    changes.append((folder, name, data))
            if default_names:
                version = key(disc_key, names_key) if cache else None
                changes.append(remember(cache, "기본 이름", number, version, names.edit_menu,
                                        project, number, disc, font))
            scene_index = None
            if number in scene_plan:
                version = key(disc_key, repr(scene_plan[number])) if cache else None
                battle_asset, scene_index = remember(cache, "SCENE", number, version, scene.edit_asset,
                                                     project, number, disc, font, scene_plan[number])
                changes.append(battle_asset)
            if number in world_plan:
                version = key(disc_key, repr(world_plan[number]), reviewed_dialogue) if cache else None
                changes.extend(remember(cache, "WORLD", number, version, world.edit_assets,
                                        project, number, disc, font, world_plan[number], align_quotes=reviewed_dialogue))
            kernel_asset = None
            window_asset = None
            if number in kernel_plan or default_names or scene_index is not None:
                plan = kernel_plan.get(number, {})
                version = key(disc_key, repr(plan), default_names, names_key, scene_index) if cache else None
                kernel_asset = remember(cache, "KERNEL", number, version, kernel.edit_asset,
                                        project, number, disc, font, plan, default_names, scene_index)
                changes.append(kernel_asset)
                if any("싸" in text for _, _, text in plan.get("command", {}).values()):
                    window_asset = kernel.edit_command_font(disc)
            if reviewed_dialogue:
                window = window_asset[2] if window_asset is not None else disc.file("INIT", "WINDOW.BIN")[1]
                with image_path(project / "OriginalROM-JP", number).open("rb") as reference:
                    japanese_window = Disc(reference).file("INIT", "WINDOW.BIN")[1]
                updated_window = dialogue.edit_window(window, comma)
                window_asset = ("INIT", "WINDOW.BIN", small_latin.restore_window(updated_window, japanese_window))
            if window_asset is not None:
                changes.append(window_asset)
            if number in edits or default_names:
                fields = field_text.apply(project, number, disc, fields, font, edits.get(number, {}),
                                          fix_names=default_names,
                                          display_window=window_asset[2] if window_asset is not None else None,
                                          align_quotes=reviewed_dialogue, cache=cache)
            if reviewed_dialogue:
                line_layout.align_fields(disc, fields, font, cache=cache)
            if chocobo_edits is not None:
                kernel_data = kernel_asset[2] if kernel_asset else disc.file(*chocobo.KERNEL)[1]
                version = key(disc_key, repr(chocobo_plan), kernel_data) if cache else None
                changes.append(remember(cache, "초코보", number, version, chocobo.edit_asset,
                                        project, number, disc, font, chocobo_plan, kernel_data))
            name_records = b""
            if default_names:
                from font import name_build

                if cache:
                    from text.menu_catalog import SLOTS

                    runtime_assets = {("MENU", slot.asset) for slot in SLOTS if slot.asset != "ROOT"}
                    runtime_assets.update({(None, f"SLPS_010.{56 + number}"), ("INIT", "WINDOW.BIN"),
                                           ("INIT", "KERNEL.BIN"), ("WORLD", "WORLD.BIN"),
                                           ("BATTLE", "SCENE.BIN"), ("BATTLE", "BATTLE.X")})
                    runtime_input = [change for change in changes if change[:2] in runtime_assets]
                    other_assets = [change for change in changes if change[:2] not in runtime_assets]
                    version = key(disc_key, menu_key, names_key, small_font_key, runtime_input)
                    runtime_output, name_records, track, evidence = cache.remember(
                        "이름·메뉴 런타임", number, version, name_build.apply,
                        project, number, disc, font, runtime_input, font_source,
                    )
                    changes = runtime_output + other_assets
                else:
                    changes, name_records, track, evidence = name_build.apply(
                        project, number, disc, font, changes, font_source,
                    )
                if prepared.font_track and prepared.font_track != track:
                    raise ValueError("the three name overlays disagree on the shared font track")
                prepared.font_track = track
                prepared.name_metadata.append(evidence)
            records = records_for_disc(disc, number, opening_only, changes, field_payloads=fields, cache=cache)
            records.extend(name_records)
            prepared[number] = (path, records)
    return prepared


def build(project, output, ppf=False, opening_only=False, graphics_edits=None, reviewed_dialogue=False,
          field_edits=None, font_source=None, kernel_edits=None, default_names=False,
          scene_edits=None, world_edits=None, chocobo_edits=None):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    prepared = prepare(project, opening_only, graphics_edits, reviewed_dialogue,
                       field_edits, font_source, kernel_edits, default_names, scene_edits, world_edits, chocobo_edits)
    output.mkdir(parents=True, exist_ok=False)
    playlist = []
    if prepared.font_track:
        from font.name_build import FONT_FILE
        (output / FONT_FILE).write_bytes(prepared.font_track)
    for number, (source, records) in prepared.items():
        stem = f"{STEM}-Disc{number}"
        if ppf:
            binary = relpath(source.resolve(), output.resolve())
            (output / f"{stem}.ppf").write_bytes(PPF_HEADER + records)
        else:
            binary = f"{stem}.bin"
            write_image(source, output / binary, records)
        cue = f'FILE "{binary}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
        if prepared.font_track:
            from font.name_build import cue_tail
            cue += cue_tail(source)
        (output / f"{stem}.cue").write_text(cue, encoding="utf-8", newline="\n")
        playlist.append(f"{stem}.cue")
    verify(prepared, output, ppf, check_playlist=False)
    (output / f"{STEM}.m3u").write_text("\n".join(playlist) + "\n", encoding="utf-8", newline="\n")


def compare_span(source, image, length):
    while length:
        chunk = min(length, 4 * 1024 * 1024)
        stock = source.read(chunk)
        if len(stock) != chunk or image.read(chunk) != stock:
            raise ValueError(f"unexpected image difference before byte {source.tell():#x}")
        length -= chunk


def verify(prepared, output, ppf=False, check_playlist=True, tails=None):
    if check_playlist:
        playlist = (output / f"{STEM}.m3u").read_text(encoding="utf-8").splitlines()
        if playlist != [f"{STEM}-Disc{number}.cue" for number in prepared]:
            raise ValueError("the M3U does not point to the verified discs in order")
    track = getattr(prepared, "font_track", b"")
    if track:
        from font.name_build import FONT_FILE
        if (output / FONT_FILE).read_bytes() != track:
            raise ValueError("the shared name font track differs from the verified build")
    for number, (base, records) in prepared.items():
        stem = f"{STEM}-Disc{number}"
        cue = (output / f"{stem}.cue").read_text(encoding="utf-8").splitlines()
        name = relpath(base.resolve(), output.resolve()) if ppf else f"{stem}.bin"
        expected_cue = [f'FILE "{name}" BINARY', "  TRACK 01 MODE2/2352", "    INDEX 01 00:00:00"]
        if track:
            from font.name_build import cue_tail
            expected_cue.extend(cue_tail(base).splitlines())
        if cue != expected_cue:
            raise ValueError(f"{stem}: unexpected CUE references")
        if ppf:
            if (output / f"{stem}.ppf").read_bytes() != PPF_HEADER + records:
                raise ValueError(f"{stem}: unexpected PPF contents")
            continue
        updates = {}
        cursor = 0
        while cursor < len(records):
            address, size = unpack_from("<QB", records, cursor)
            lba, at = divmod(address, RAW_SECTOR)
            cursor += 9
            updates.setdefault(lba, []).append((at, records[cursor:cursor + size]))
            cursor += size
        with base.open("rb") as source, (output / name).open("rb") as image:
            for lba, chunks in sorted(updates.items()):
                compare_span(source, image, lba * RAW_SECTOR - source.tell())
                sector = bytearray(source.read(RAW_SECTOR))
                for offset, data in chunks:
                    sector[offset:offset + len(data)] = data
                if image.read(RAW_SECTOR) != sector or checksummed_sector(sector) != sector:
                    raise ValueError(f"{stem}: sector {lba} differs or has an invalid checksum")
            compare_span(source, image, base.stat().st_size - source.tell())
            tail = tails.get(number, b"") if tails else b""
            if image.read(len(tail)) != tail or image.read(1):
                raise ValueError(f"{stem}: unexpected data after the original track")
            disc = Disc(image)
            opening.verify_output(disc.file("FIELD", opening.NAME)[1])
        print(f"{stem}: {len(updates)} verified Mode 2 sectors")
