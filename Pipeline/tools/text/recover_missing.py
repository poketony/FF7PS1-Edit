"""Prepare reviewed source slots that were missing from the scalar editor."""
from collections import Counter, defaultdict

from common import scene_data
from common.disc import Disc, image_path, open_base
from font.psx_pages import dialogue_source, read_glyph_source
from font.small_font_codebook import small_reading
from text import chocobo, kernel, legacy_codebook, review, scene, workspace, world


def scene_rows(jp, ko, reading):
    originals, patched = (scene_data.archive(disc.file(*scene.ASSET)[1])[2] for disc in (jp, ko))
    for index, (original, current) in enumerate(zip(originals, patched, strict=True)):
        first, second = map(scene.lines, (original, current))
        developer = scene.developer_scene(first)
        normalized = scene.corrected_message_script(index, current, first, second, first.keys() & second.keys())
        if normalized is not current:
            second = scene.lines(normalized)
        for key in sorted(first.keys() & second.keys()):
            a, b = first[key], second[key]
            japanese = kernel.original_text(a.display_entry())
            korean = kernel.show(b.display_entry(), reading)
            try:
                state = scene.verdict(a, b, japanese, index, include_debug=True)
            except ValueError:
                continue
            debug = developer or state in ("editable_debug", "editable_debug_with_variables")
            # Equal Japanese bytes still draw with Korean glyphs. Leave the
            # editor blank when no translated text can be shown safely.
            if debug and state in ("editable", "editable_debug") and (
                a.raw == b.raw or not korean or scene.UNMAPPED.search(korean)
            ):
                korean = ""
            if (scene.editable_text(state, korean)
                    or debug and korean == "" and state in ("editable", "editable_debug")
                    or scene.damaged_message_quote(index, a, b)):
                kind, slot, actor, script = key
                row = {"kind": kind, "scene": index, "slot": slot, "actor": actor, "script": script,
                       "japanese_hex": a.raw.hex(" ").upper(), "patched_hex": b.raw.hex(" ").upper(),
                       "text": korean or ""}
                if debug:
                    row["debug"] = True
                yield row


def kernel_rows(jp, ko, reading):
    originals, patched = (kernel.archive(disc.file("INIT", "KERNEL.BIN")[1]) for disc in (jp, ko))
    for table, (block, count) in kernel.TABLES.items():
        if table == "command":
            # Its shared 8px table is approved and rebuilt as a whole.
            continue
        first, second = (kernel.strings(chunks[block].data, count) for chunks in (originals, patched))
        for i, (a, b) in enumerate(zip(first, second, strict=True)):
            japanese = kernel.original_text(a)
            state = kernel.table_status(table, i, a, b, japanese, originals, patched)
            small = table == "battle" and i in (43, 44, 45)
            korean = kernel.show(b, small_reading() if small else reading, small)
            if kernel.editable_text(state, korean):
                yield {"table": table, "index": i, "japanese_hex": a.raw.hex(" ").upper(),
                       "patched_hex": b.raw.hex(" ").upper(), "text": korean}


def world_rows(jp, ko, reading):
    originals, patched = (world.strings(world.module(disc.file(*world.ASSET)[1])) for disc in (jp, ko))
    for index, (source, current) in enumerate(zip(originals, patched, strict=True)):
        japanese, korean = world.display(source), world.display(current, reading)
        if world.editable_text(japanese, korean):
            yield {"index": index, "japanese_hex": review.join_bytes(source),
                   "patched_hex": review.join_bytes(current), "text": korean}


def chocobo_rows(jp, ko, reading):
    original, current = (chocobo.overlay(disc.file(*chocobo.ASSET)[1]) for disc in (jp, ko))
    for table, start, count, stride, size in (chocobo.SPECIAL, chocobo.RACERS):
        for index in range(count):
            at = start + index * stride
            source, active = original[at:at + size], current[at:at + size]
            if original[at + size:at + stride] != current[at + size:at + stride]:
                continue
            if not chocobo.eligible_racer(source, active, reading):
                continue
            if table == "special_name":
                yield {"kind": table, "index": index, "japanese_hex": source.hex(" "),
                       "patched_hex": active.hex(" "), "text": chocobo.render(active, reading)}
            else:
                yield {"index": index, "japanese_hex": source.hex(" "), "korean_hex": active.hex(" ")}


def candidates(project):
    pipeline = project / "Pipeline"
    font = read_glyph_source(dialogue_source(pipeline))
    tbl = pipeline / "원본자료/한글패치-인코딩/ff7K(PS).tbl"
    result = {"scene": {}, "kernel": {}, "world": {}, "chocobo": {}}
    for number in (1, 2, 3):
        original = image_path(project / "OriginalROM-JP", number)
        patched = image_path(project / "OriginalROM", number)
        with original.open("rb") as a, open_base(patched, number) as b:
            jp, ko = Disc(a), Disc(b)
            window, japanese_window = (disc.file("INIT", "WINDOW.BIN")[1] for disc in (ko, jp))
            reading = legacy_codebook.large_reading(window, japanese_window, font, tbl)
            for kind, scan in (("scene", scene_rows), ("kernel", kernel_rows), ("world", world_rows),
                               ("chocobo", chocobo_rows)):
                rows = scan(jp, ko, reading)
                for row in rows:
                    key = tuple(row.items())
                    seed = result[kind].setdefault(key, {**row, "discs": []})
                    seed["discs"].append(number)
    # The race loader shares one overlay and manifest across the three discs.
    result["chocobo"] = {key: row for key, row in result["chocobo"].items() if row["discs"] == [1, 2, 3]}
    return {kind: list(rows.values()) for kind, rows in result.items()}


def merge(view, metadata, candidates, label, sources=None):
    kind, rows = metadata["kind"], metadata["rows"]
    baseline = workspace.compile_view(view, metadata, label)
    covered = defaultdict(set)
    for info in rows.values():
        seed = info["seed"]
        key, = workspace._keys([seed], kind)
        covered[key].update(seed.get("discs", (1, 2, 3)) if kind == "chocobo" else seed["discs"])
    keys = workspace._keys(candidates, kind)
    repeated = Counter(keys)
    added = []
    for key, seed in zip(keys, candidates, strict=True):
        discs = sorted(set(seed["discs"]) - covered[key])
        if not discs:
            continue
        identifier = key
        if repeated[key] > 1 or discs != [1, 2, 3] or key in rows:
            identifier += "-D" + "-".join(map(str, discs))
        if identifier in rows:
            raise ValueError(f"{label}: duplicate source ID {identifier}")
        seed = {**seed, "discs": discs}
        info = workspace._scalar_info(seed, kind, sources)
        if not info["editable"]:
            raise ValueError(f"{label} [{identifier}]: the recovered source is protected")
        rows[identifier] = {**info, "emit": False}
        view[identifier] = {"일본어": info["japanese"], "번역문": info["baseline"]}
        covered[key].update(discs)
        added.append(identifier)
    if workspace.compile_view(view, metadata, label) != baseline:
        raise ValueError(f"{label}: recovery changed existing build inputs")
    return added


def prepare(project):
    recovered = candidates(project)
    edited = project / "Pipeline/편집할 파일"
    pending = []
    for relative, kind in workspace.KINDS.items():
        if kind not in recovered:
            continue
        path = edited / relative
        meta = workspace.metadata_path(path)
        before_view, before_meta = path.read_bytes(), meta.read_bytes()
        view, metadata = workspace.parse_view(path, before_view), workspace.parse_view(meta, before_meta)
        if kind == "chocobo":
            with workspace.Sources(project) as sources:
                added = merge(view, metadata, recovered[kind], path.name, sources)
        else:
            added = merge(view, metadata, recovered[kind], path.name)
        pending.append((path, meta, before_view, before_meta, view, metadata, added))
    for path, meta, before_view, before_meta, view, metadata, added in pending:
        if path.read_bytes() != before_view or meta.read_bytes() != before_meta:
            raise ValueError(f"{path.name}: the editor changed while preparing missing text")
    for path, meta, before_view, before_meta, view, metadata, added in pending:
        if added:
            if path.read_bytes() != before_view or meta.read_bytes() != before_meta:
                raise ValueError(f"{path.name}: the editor changed before saving missing text")
            workspace._write_json(meta, metadata)
            try:
                workspace._write_json(path, view)
            except OSError:
                workspace._write_text(meta, before_meta.decode('utf-8'), newline='')
                raise
    return {path.name: added for path, _, _, _, _, _, added in pending}
