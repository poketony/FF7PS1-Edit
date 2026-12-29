"""Annotate the actual field editing files with build-time window exclusions."""
from collections import Counter, defaultdict
import json
from struct import error

from build.cache import identity, key
from text import field_layout, review, workspace
from text.field_edits import restore_split_messages


WIDTH_ONLY = "가로만 자동 조정"


def field_data(disc, name, directories):
    if directories is None:
        return disc.file("FIELD", name)[1]
    if disc not in directories:
        directories[disc] = disc.directory(*disc.root["FIELD"])
    return disc.read(*directories[disc][name])


def _disc_reasons(sources, number, name, manifest, directories):
    try:
        _, ko, _, _, _, _, prepared = sources.disc(number)
        data = prepared.get(name) or field_data(ko, name, directories)
        layout = review.read_field(restore_split_messages(name, data))
    except (KeyError, ValueError, IndexError, error):
        return None

    if layout.warning:
        return None
    horizontal = {}
    groups, exclusions = field_layout.window_usage(layout, include_choices=True, horizontal=horizontal)
    fixed = {adjacent[0] for edit in manifest if number in edit["discs"] and "string_id" in edit and
             (edit.get("window_size") or edit.get("window_width"))
             for ref in layout.references.get(edit["string_id"], ())
             if (adjacent := review.adjacent_window(layout, ref)) is not None}

    reasons = defaultdict(set)
    for address, uses in horizontal.items():
        if address not in groups and field_layout.ordinary_geometry(layout, address) is not None:
            for at, _ in uses:
                exclusions[at] = "수동 고정 크기" if address in fixed else WIDTH_ONLY
    for address, uses in groups.items():
        reason = ""
        if address in fixed:
            reason = "수동 고정 크기"
        elif field_layout.ordinary_geometry(layout, address) is None:
            reason = "창 크기·위치 확인 불가"
        elif field_layout.width_only_group(layout, uses, exclusions):
            reason = WIDTH_ONLY
        for at, _ in uses:
            exclusions[at] = reason
    for index, refs in layout.references.items():
        reasons[index] = {("장소명" if ref["opcode"] == "mpnam"
                           else exclusions.get(28 + int(ref["script_offset"], 16), "창 설정 확인 불가"))
                          for ref in refs}
    return reasons


def _display(reasons):
    if reasons == {""}:
        return "자동 조정 가능"
    excluded = " · ".join(sorted(reasons - {"", WIDTH_ONLY}))
    if not excluded:
        return WIDTH_ONLY if reasons == {WIDTH_ONLY} else "호출에 따라 가로만 자동 조정"
    if reasons & {"", WIDTH_ONLY}:
        return "일부 호출만 자동 조정 (" + excluded + ")"
    return excluded + " · 자동 조정 제외"


def window_notes(sources, name, metadata, view, *, directories=None):
    if metadata.get("unreferenced"):
        return {}
    manifest = workspace.compile_view(view, metadata, name)
    discs = {disc for row in metadata["rows"].values() if "string_id" in row["seed"] for disc in row["seed"]["discs"]}
    uses = {number: _disc_reasons(sources, number, name, manifest, directories) for number in sorted(discs)}
    notes = {}
    for key, row in metadata["rows"].items():
        seed = row["seed"]
        if "tutorial_block" in seed:
            notes[key] = "별도 튜토리얼 · 자동 조정 제외"
            continue
        by_status = defaultdict(list)
        for disc in seed["discs"]:
            reasons = uses[disc]
            status = ({"창 설정 확인 불가"} if reasons is None else
                      reasons.get(seed["string_id"], {"필드 대사창 호출 확인 안 됨"}))
            by_status[_display(status)].append(str(disc))
        if by_status.keys() == {"자동 조정 가능"}:
            continue
        if len(by_status) == 1:
            notes[key] = next(iter(by_status))
        else:
            notes[key] = " / ".join("디스크 " + "·".join(disc_ids) + " " + status
                                    for status, disc_ids in by_status.items())
    return notes


def size_reports(rows, name, sizing):
    reports = {}
    for key, (index, discs, manual) in rows.items():
        sizes = [sizing.get((disc, name), {}).get(index) for disc in discs]
        if not any(size is not None for size in sizes):
            continue
        by_summary = defaultdict(list)
        presets = []
        for disc, size in zip(discs, sizes, strict=True):
            geometry, needed = size or ((), None)
            current = ", ".join(f"{w}×{h}px" for w, h in geometry) or "크기를 직접 바꿀 수 있는 설정 없음"
            minimum = f" · 권장 {needed[0]}×{needed[1]}px" if needed is not None else ""
            applied = "적용 " + current if geometry else current
            by_summary[applied + minimum].append(str(disc))
            if geometry:
                presets.append(tuple(map(max, zip(*geometry, strict=True))))
        summary = " / ".join("디스크 " + "·".join(discs) + ": " + note
                             for note, discs in by_summary.items())
        preset = None
        if len(presets) == len(sizes) and not manual:
            preset = tuple(map(max, zip(*presets, strict=True)))
        reports[key] = summary, preset
    return reports


def _changed_reports(path, rows, sizing):
    reports = size_reports(rows, path.stem, sizing)
    text = path.read_bytes().decode("utf-8")
    # Cache only the computed notes. Never restore dialogue from a cache.
    return reports if workspace.render_window_sizes(text, reports) != text else None


def refresh_build_sizes(windows, sizing, cache):
    by_name = defaultdict(dict)
    for (disc, name), sizes in sizing.items():
        by_name[name][disc, name] = sizes
    updated = 0
    for path, rows in windows.items():
        if path.stem not in by_name:
            continue
        meta = workspace.metadata_path(path)
        expected = cache.seen_files.get(path), cache.seen_files.get(meta)
        if (identity(path), identity(meta)) != expected:
            continue
        sizes = by_name[path.stem]
        version = key(cache.files((path, meta)), sorted(sizes.items()))
        reports = cache.remember("필드 창 안내", path.name, version, _changed_reports, path, rows, sizes)
        if reports is None:
            continue
        raw = path.read_bytes()
        new = workspace.render_window_sizes(raw.decode("utf-8"), reports)
        if new.encode("utf-8") != raw and (identity(path), identity(meta)) == expected:
            workspace._write_text(path, new, newline="", expected=raw)
            written = identity(path)
            if path.read_bytes() == new.encode("utf-8") and identity(path) == written:
                cache.seen_files[path] = written
                updated += 1
    return updated


def annotate_fields(project, names=None):
    from font.field_runtime import field_font
    from font.stage import advances

    directory = project / "Pipeline/편집할 파일/FIELD"
    counts = Counter()
    directories = {}
    with workspace.Sources(project) as sources:
        fonts = {}
        for path in workspace.field_paths(directory):
            if path.suffix != ".toml" or (names is not None and path.stem not in names):
                continue
            raw = path.read_bytes()
            meta_path = workspace.metadata_path(path)
            meta_raw = meta_path.read_bytes()
            metadata = json.loads(meta_raw)
            view = workspace.parse_view(path, raw)
            notes = window_notes(sources, path.stem, metadata, view, directories=directories)
            sizing = {}
            discs = {disc for key in notes for disc in metadata["rows"][key]["seed"]["discs"]
                     if "string_id" in metadata["rows"][key]["seed"]}
            for disc in sorted(discs):
                _, _, built, _, _, lookup, _ = sources.disc(disc)
                if disc not in fonts:
                    fonts[disc] = advances(built.file("INIT", "WINDOW.BIN")[1])
                try:
                    layout = review.read_field(restore_split_messages(path.stem, field_data(built, path.stem, directories)))
                except (KeyError, ValueError, IndexError, error):
                    continue
                if layout.warning:
                    continue
                glyphs, widths = field_font(layout.raw, lookup, fonts[disc])
                sizes = {}
                field_layout.resize_ordinary(layout, {}, widths, glyphs, {}, set(), path.name,
                                             sizing=sizes)
                sizing[disc, path.stem] = sizes
            reports = size_reports(workspace.window_rows(view, metadata), path.stem, sizing)
            text = workspace.render_window_sizes(workspace.render_window_notes(raw.decode("utf-8"), notes), reports)
            annotated = workspace.parse_view(path, text.encode("utf-8"))
            if (view != annotated or workspace.compile_view(annotated, metadata, path.name) != workspace.read_manifest(path)
                    or workspace.render_window_sizes(workspace.render_window_notes(text, notes), reports) != text):
                raise ValueError(f"{path.name}: 주석 전후의 원문·번역문 또는 컴파일 입력이 다릅니다")
            counts.update(files=1, rows=len(view), annotated_rows=len(notes))
            if raw != text.encode("utf-8"):
                if path.read_bytes() != raw or meta_path.read_bytes() != meta_raw:
                    print(f"{path.name}: 편집 중인 파일의 창 크기 안내 갱신을 건너뜁니다.", flush=True)
                    counts["skipped_files"] += 1
                    continue
                workspace._write_text(path, text, newline="", expected=raw)
                counts["updated_files"] += 1
    return dict(counts)
