import csv
import json
import re
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import file_digest, sha256
from pathlib import Path
from struct import error, unpack_from
from unicodedata import normalize

from common import lzss
from common.disc import Disc, PatchedDisc, image_path, open_base
from font.stage import native_fonts
from text.ff7tools import ff7text, field


REFERENCE = Path("codex-lab/원본자료/리메이크-리버스")
CONTROL = re.compile(r"(?<!\\)\{[^{}]*\}")
LATIN = re.compile(r"[A-Za-z]+(?:[ ._'/-]+[A-Za-z0-9]+)*")
JAPANESE = re.compile(r"[\u3041-\u309f\u30a0-\u30ff\u3400-\u9fff]")
OUTPUT = "field-lines.jsonl"
DRAFT = "field-edits.json"


@dataclass
class FieldStrings:
    raw: bytearray
    pointers: tuple
    table: int
    end: int
    extras_at: int
    extras: tuple
    spans: list
    strings: list
    references: dict
    warning: str | None


def read_string(binary, start, end):
    """Split one byte string into glyphs and complete field control tokens."""
    tokens = []
    while start < end:
        code = binary[start]
        if code == 0xFF:
            return tokens
        is_glyph = code < 0xE7 or 0xFA <= code < 0xFE
        width = 2 if code >= 0xFA else 1
        if code == 0xFE:
            if start + 1 >= end:
                break
            argument = binary[start + 1]
            is_glyph = argument < 0xD2
            width = {0xDD: 4, 0xE2: 6}.get(argument, 2)
        if start + width > end:
            break
        tokens.append((bytes(binary[start:start + width]), is_glyph))
        start += width
    raise ValueError("field string is missing an end marker")


def editable_glyph(token):
    raw, is_glyph = token
    return is_glyph and not (0xE0 <= raw[0] <= 0xE3)


def glyph_runs(tokens, printable=editable_glyph):
    start = None
    for index, token in enumerate(tokens):
        if printable(token):
            if start is None:
                start = index
        elif start is not None:
            yield slice(start, index)
            start = None
    if start is not None:
        yield slice(start, len(tokens))


def find_references(script, first, entry_points):
    refs = defaultdict(list)
    position = 0
    offsets = sorted(entry_points)
    while position < len(script):
        address = first + position
        opcode = script[position]
        try:
            width = field.instructionSize(script, position)
        except IndexError:
            width = 0
        if width <= 0 or position + width > len(script):
            return refs, f"unsupported script instruction at {address:#06x}"
        if opcode in (field.Op.MES, field.Op.MPNAM, field.Op.ASK):
            if opcode == field.Op.MPNAM:
                string_id, window = script[position + 1], None
            else:
                window_position = position + (1 if opcode == field.Op.MES else 2)
                window, string_id = script[window_position:window_position + 2]
            label = bisect_right(offsets, address) - 1
            refs[string_id].append({
                "opcode": field.opcodes[opcode][0],
                "script_offset": f"{address:#06x}", "window": window,
                "preceding_entries": entry_points[offsets[label]] if label >= 0 else [],
            })
        position += width
    return refs, None


def read_field(data):
    size, = unpack_from("<I", data)
    if not 0 < size <= len(data) - 4:
        raise ValueError("not a field LZSS stream")
    raw = lzss.decompress(data[4:4 + size])
    pointers = unpack_from("<7I", raw)
    base = pointers[0]
    if base != 0x80115000 or list(pointers) != sorted(pointers) or pointers[-1] - base + 28 > len(raw):
        raise ValueError("invalid map section pointers")
    header = 28
    event = raw[header:header + pointers[1] - base]
    version, actors, _, table, extras = unpack_from("<HBBHH", event)
    actors_at = 32
    extras_at = actors_at + actors * 8
    entries_at = extras_at + extras * 4
    first = entries_at + actors * 64
    extra_offsets = unpack_from(f"<{extras}I", event, extras_at)
    end = min(extra_offsets, default=len(event))
    if version != 0x0502 or not 32 <= first <= table <= end <= len(event):
        raise ValueError("invalid map event or string table")

    strings = []
    spans = []
    if table + 4 <= end:
        first_offset, = unpack_from("<H", event, table + 2)
        count = first_offset // 2 - 1
        if count < 1 or table + first_offset > end:
            raise ValueError("invalid map string count")
        offsets = unpack_from(f"<{count}H", event, table + 2)
        for offset in offsets:
            try:
                if offset < first_offset or table + offset >= end:
                    raise ValueError("invalid map string offset")
                tokens = read_string(event, table + offset, end)
                start = header + table + offset
                strings.append(tokens)
                spans.append(slice(start, start + sum(len(token) for token, _ in tokens)))
            except ValueError:
                strings.append(None)
                spans.append(None)

    entries = defaultdict(list)
    for actor in range(actors):
        at = actors_at + actor * 8
        name = bytes(event[at:at + 8]).rstrip(b"\0").decode("shift_jis", errors="replace")
        for index, address in enumerate(unpack_from("<32H", event, entries_at + actor * 64)):
            if first <= address < table:
                entries[address].append([name, index])
    refs, warning = find_references(event[first:table], first, entries)
    return FieldStrings(raw, pointers, header + table, header + end, header + extras_at,
                        extra_offsets, spans, strings, refs, warning)


def field_data(data):
    layout = read_field(data)
    return layout.strings, layout.references, layout.warning


def adjacent_window(layout, ref):
    if ref["opcode"] not in ("mes", "ask"):
        return None
    message = 28 + int(ref["script_offset"], 16)
    at = message - 10
    if at < 28:
        return None
    raw = layout.raw
    window = ref["window"]
    if (ref["opcode"] == "ask" and raw[message - 4] == 0x80
            and (raw[at] not in (0x2F, 0x50) or raw[at + 1] != window)):
        at -= 4  # ASK may clear its answer variable after setting the window.
    if at < 28 or raw[at] not in (0x2F, 0x50) or raw[at + 1] != window:
        return None
    return at, unpack_from("<4h", raw, at + 2)


def identical_glyphs(japanese, patched):
    _, jp_banks = native_fonts(japanese)
    _, ko_banks = native_fonts(patched)
    equal = set()
    for (bank, count, jp), (_, _, ko) in zip(jp_banks, ko_banks, strict=True):
        prefix = b"" if bank == "base" else bytes.fromhex(bank)
        for index in range(count):
            x, y = (index % 21) * 12, (index // 21) * 12
            box = (x, y, x + 12, y + 12)
            if jp.crop(box).tobytes() == ko.crop(box).tobytes():
                equal.add(prefix + bytes((index,)))
    return equal


def join_bytes(tokens):
    return b"".join(raw for raw, _ in tokens).hex(" ").upper() if tokens is not None else None


def render(tokens, known=None):
    if tokens is None:
        return None
    parts = []
    for raw, is_glyph in tokens:
        if is_glyph and isinstance(known, dict):
            parts.append(known.get(raw) or f"<{raw.hex().upper()}>")
            continue
        if is_glyph and known is not None and raw not in known:
            parts.append(f"<{raw.hex().upper()}>")
            continue
        try:
            parts.append(ff7text.decodeField(raw + b"\xFF", japanese=True))
        except (IndexError, ValueError, error):
            if known is None:
                return None
            parts.append(f"<{raw.hex().upper()}>")
    return "".join(parts)


def matching_keys(text):
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]*>", "", text)
    text = normalize("NFKC", CONTROL.sub("", text))
    parts = [re.sub(r'[\s、,「」『』"]+', "", part) for part in re.split(r"[\n。!?…]+", text)]
    full = "".join(parts)
    keys = {full: "whole_text"} if len(JAPANESE.findall(full)) >= 8 else {}
    for part in parts:
        if len(JAPANESE.findall(part)) >= 5:
            keys.setdefault(part, "sentence")
    return keys


def load_references(root):
    index = defaultdict(list)
    for edition in ("Remake", "Rebirth"):
        path = root / f"{edition}.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.DictReader(stream)
            if not {"file", "id", "jp_actor", "kr_actor", "jp_text", "kr_text"} <= set(rows.fieldnames or []):
                raise ValueError(f"{path.name}: missing Japanese or Korean script columns")
            for row in rows:
                if not row["kr_text"]:
                    continue
                for jp, scope in matching_keys(row["jp_text"] or "").items():
                    index[jp].append((scope, {
                        "edition": edition, "file": row["file"], "id": row["id"],
                        "japanese_speaker": row["jp_actor"], "korean_speaker": row["kr_actor"],
                        "japanese": row["jp_text"], "korean": row["kr_text"],
                    }))
    return index


def lookup_modern(original, modern):
    found = {}
    for key, scope in matching_keys(original or "").items():
        for match_scope, candidate in modern.get(key, []):
            identifier = candidate["edition"], candidate["file"], candidate["id"]
            found.setdefault(identifier, {
                **candidate, "matched_key": key,
                "match_scope": "whole_text" if scope == match_scope == "whole_text" else "sentence",
                "exact_japanese": original == candidate["japanese"],
            })
    return list(found.values())


def review_lines(asset, discs, jp_file, ko_file, equal, modern, include_runs=False, font=None):
    source, jp_uses, jp_warning = field_data(jp_file)
    layout = read_field(ko_file)
    target, ko_uses, ko_warning = layout.strings, layout.references, layout.warning
    if font is not None:
        from font.field_runtime import read_field_glyphs

        native, glyphs = font
        reading = native | read_field_glyphs(layout.raw, glyphs)
    count = max(len(source), len(target), max(jp_uses, default=-1) + 1, max(ko_uses, default=-1) + 1)
    for i in range(count):
        jp = source[i] if i < len(source) else None
        ko = target[i] if i < len(target) else None
        original = render(jp)
        uses = jp_uses.get(i, [])
        patched_uses = ko_uses.get(i, [])
        original_bytes, patched_bytes = join_bytes(jp), join_bytes(ko)
        if original_bytes == patched_bytes == "" and not (uses or patched_uses):
            continue
        literal = normalize("NFKC", CONTROL.sub("", original or ""))
        latin = LATIN.findall(literal)
        signatures = Counter((ref["opcode"], ref["window"]) for ref in uses)
        patched_signatures = Counter((ref["opcode"], ref["window"]) for ref in patched_uses)
        if original is None or ko is None:
            status = "undecoded"
        elif latin and not JAPANESE.search(literal):
            status = "keep_original_latin"
        elif latin:
            status = "keep_latin_fragments"
        elif jp_warning or ko_warning:
            status = "verify_script"
        elif signatures != patched_signatures or len(source) != len(target):
            status = "verify_string_alignment"
        elif not uses:
            status = "no_script_reference"
        else:
            status = "review"
        row = {
            "field": asset, "discs": discs, "string_id": i,
            "japanese": original, "patched_display_partial": render(ko, equal),
            "japanese_hex": original_bytes, "patched_hex": patched_bytes,
            "original_references": uses, "patched_references": patched_uses,
            "original_script_warning": jp_warning, "patched_script_warning": ko_warning,
            "status": status, "original_latin": latin,
            "same_bytes": original_bytes is not None and original_bytes == patched_bytes,
            "modern_candidates": lookup_modern(original, modern) if uses else [],
        }
        if font is not None:
            row["korean"] = render(ko, reading)
            row["unmapped_korean_glyphs"] = sorted({
                raw.hex().upper() for raw, is_glyph in ko or () if is_glyph and not reading.get(raw)
            })
        if font is not None or include_runs:
            windows = []
            for ref in patched_uses:
                attached = adjacent_window(layout, ref)
                if attached is not None:
                    _, (x, y, width, height) = attached
                    windows.append({
                        "message_offset": ref["script_offset"], "window": ref["window"],
                        "x": x, "y": y, "width": width, "height": height,
                    })
            row["patched_windows"] = windows
        if include_runs and status == "review" and JAPANESE.search(literal):
            row["replace_runs"] = [
                {"run": index, "current": render(ko[span], equal), "text": ""}
                for index, span in enumerate(glyph_runs(ko))
            ]
        yield row


def export(project, output, only, references=None, for_build=False, revision=None):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    if revision is not None and for_build:
        raise ValueError("use --for-build with the original Korean base or --revision to extract a built patch")
    from build.stage import STEM
    from font.field_runtime import glyph_characters
    from font.psx_pages import dialogue_source, read_glyph_source
    from text.field_edits import with_japanese_capitals
    from text.legacy_codebook import large_reading

    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    table_path = project / "Pipeline" / "원본자료" / "한글패치-인코딩" / "ff7K(PS).tbl"
    if for_build:
        if not only:
            raise ValueError("choose at least one --field for the editable draft")
        from build.stage import prepared_dialogue
        from text import review_page

    references = references or project / REFERENCE
    modern = load_references(references)
    variants = {}
    disc_report = {}
    windows = {}
    readings = {}
    missing = []
    requested = {Path(name).name.upper() for name in only}
    for number in (1, 2, 3):
        japanese = image_path(project / "OriginalROM-JP", number)
        patched = image_path(project / "OriginalROM", number)
        with japanese.open("rb") as source, open_base(patched, number) as target:
            digest = file_digest(source, "sha256").hexdigest()
            jp, base = Disc(source), Disc(target)
            overlay = (revision / f"{STEM}-Disc{number}.ppf").read_bytes() if revision is not None else None
            ko = PatchedDisc(target, overlay) if overlay is not None else base
            executable = f"SLPS_010.{56 + number}"
            if executable not in jp.root or executable not in ko.root:
                raise ValueError(f"Disc {number} is not the Japanese International release")
            jp_window = jp.file("INIT", "WINDOW.BIN")[1]
            ko_window = ko.file("INIT", "WINDOW.BIN")[1]
            if for_build:
                windows[number] = ko_window
            equal = identical_glyphs(jp_window, ko_window)
            stock_window = base.file("INIT", "WINDOW.BIN")[1]
            font_key = (sha256(stock_window).digest(), sha256(jp_window).digest())
            if font_key not in readings:
                readings[font_key] = (
                    large_reading(stock_window, jp_window, font, table_path),
                    glyph_characters(font, with_japanese_capitals(font, jp_window)),
                )
            revised = prepared_dialogue(project, number, ko, False, True) if for_build else {}
            jp_fields = jp.directory(*jp.root["FIELD"])
            ko_fields = ko.directory(*ko.root["FIELD"])
            fields = requested or {name for name in jp_fields.keys() | ko_fields.keys() if name.endswith(".DAT")}
            for asset in sorted(fields):
                if asset not in jp_fields or asset not in ko_fields:
                    missing.append({"field": asset, "disc": number, "reason": "file missing from one or both discs"})
                    continue
                jp_file = jp.read(*jp_fields[asset])
                ko_file = revised[asset] if asset in revised else ko.read(*ko_fields[asset])
                key = (asset, sha256(jp_file).digest(), sha256(ko_file).digest(), frozenset(equal), font_key)
                if key not in variants:
                    variants[key] = ([], jp_file, ko_file)
                variants[key][0].append(number)
            disc_report[number] = {"japanese_image": japanese.name, "sha256": digest,
                                   "patched_image": patched.name, "same_bitmap_slots": len(equal)}
            if overlay is not None:
                disc_report[number]["revision_sha256"] = sha256(overlay).hexdigest()

    output.mkdir(parents=True, exist_ok=False)
    transcript = output / OUTPUT
    statuses = Counter()
    candidates = 0
    drafts = {}
    protected = []
    referenced = 0
    unmapped = 0
    fields_with_lines = set()
    with transcript.open("w", encoding="utf-8", newline="\n") as stream:
        for (asset, _, _, equal, font_key), (discs, jp, ko) in sorted(variants.items(), key=lambda pair: pair[0][:3]):
            try:
                for row in review_lines(asset, discs, jp, ko, equal, modern,
                                        include_runs=for_build, font=readings.get(font_key)):
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                    if row.get("replace_runs"):
                        draft = {key: row[key] for key in (
                            "field", "discs", "string_id", "japanese", "japanese_hex", "patched_hex",
                            "patched_display_partial", "patched_references", "modern_candidates", "replace_runs",
                            "patched_windows",
                        )}
                        draft_key = json.dumps({key: value for key, value in draft.items() if key != "discs"},
                                               ensure_ascii=False)
                        if draft_key not in drafts:
                            drafts[draft_key] = {**draft, "discs": []}
                        drafts[draft_key]["discs"].extend(row["discs"])
                    if for_build and row["original_latin"]:
                        protected.append(row)
                    statuses[row["status"]] += 1
                    candidates += bool(row["modern_candidates"])
                    referenced += bool(row["original_references"])
                    unmapped += bool(row.get("unmapped_korean_glyphs"))
                    fields_with_lines.add(asset)
            except (IndexError, ValueError, error) as exc:
                missing.append({"field": asset, "discs": discs, "reason": str(exc),
                                "file_sizes": [len(jp), len(ko)]})
    summary = {
        "discs": disc_report, "line_count": sum(statuses.values()), "line_status_counts": dict(statuses),
        "fields_with_lines": len(fields_with_lines), "lines_with_original_script_references": referenced,
        "lines_with_modern_match_candidates": candidates, "unread_fields": missing,
        "modern_inputs": {
            name: {"file": f"{name}.csv", "sha256": sha256((references / f"{name}.csv").read_bytes()).hexdigest()}
            for name in ("Remake", "Rebirth")
        },
    }
    summary["lines_with_unmapped_korean_glyphs"] = unmapped
    if for_build:
        editable = list(drafts.values())
        for row in editable:
            row["discs"].sort()
        (output / DRAFT).write_text(json.dumps(editable, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        review_page.write(output, editable, protected, windows)
        summary["editable_lines"] = len(drafts)
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return transcript
