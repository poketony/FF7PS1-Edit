"""Human-readable text inputs; original bytes and layout guards stay in tools."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from contextlib import ExitStack
from copy import deepcopy
import json
from os import replace
from pathlib import Path
from struct import error as StructError, unpack_from
import re
from tempfile import NamedTemporaryFile
from unicodedata import normalize

COLUMNS = {"일본어", "번역문"}
UNUSED_FIELD = "미사용 대사.toml"
SHARED = "공유"
WINDOW_SIZE = "창 크기"
_FIELD_ID = re.compile(r"(?P<number>[0-9]{3})(?:-D[123](?:-[123])*)?")
TAG = re.compile(r"(?<!\\)\{[^{}]*\}")
UNMAPPED = re.compile(r"<[0-9A-F]{2,}>")
KINDS = {"BATTLE/SCENE.BIN.json": "scene", "INIT/KERNEL.BIN.json": "kernel",
         "WORLD/WORLD.BIN.json": "world", "MINI/CHOCOBO.BIN.json": "chocobo"}
VARIABLES = {"STR": "문자열", "CHAR": "인물", "ITEM": "아이템", "NUM": "수치",
             "TARGET": "대상", "ATTACK": "기술", "ID": "식별값", "ELEMENT": "속성", "COLOR": "색상"}


def field_path(directory, name):
    """Resolve an existing field view, defaulting to TOML for new fields."""
    json_path = directory / f"{name}.json"
    toml_path = json_path.with_suffix(".toml")
    if toml_path.is_file():
        if json_path.is_file():
            raise ValueError(f"{name}: JSON과 TOML 중 편집 파일 하나만 남겨 주세요")
        return toml_path
    return json_path if json_path.is_file() else toml_path


def field_paths(directory):
    names = {path.stem for pattern in ("*.DAT.json", "*.DAT.toml") for path in directory.glob(pattern)}
    return [field_path(directory, name) for name in sorted(names)]


def metadata_path(path):
    path = Path(path).resolve()
    for parent in path.parents:
        if parent.name == "Pipeline":
            try:
                relative = path.relative_to(parent / "편집할 파일")
            except ValueError:
                return None
            if relative.parts[0] == "FIELD" and relative.suffix == ".toml":
                relative = relative.with_suffix(".json")
            return parent / "tools" / "text" / "metadata" / relative
    return None


def _aliases(*texts):
    aliases = {}
    counts = Counter()
    for text in texts:
        for tag in TAG.findall(text):
            head, *arguments = tag[1:-1].split()
            if head in VARIABLES and arguments and tag not in aliases:
                counts[head] += 1
                aliases[tag] = "{" + VARIABLES[head] + str(counts[head]) + "}"
    return aliases


def _visible(text, aliases):
    return TAG.sub(lambda match: aliases.get(match.group(), match.group()), text)


def _split_runs(text, parts, label, flexible_layout=False, *, line_reflow=False):
    run_pattern = "(.*?)" if flexible_layout or line_reflow else r"([^\r\n]*?)"
    pattern = "^" + "".join(re.escape(part) if isinstance(part, str) else run_pattern for part in parts) + "$"
    match = re.fullmatch(pattern, text, re.S)
    if match is None:
        raise ValueError(f"{label}: 줄바꿈·페이지·이름·색상 태그와 고정 문자는 유지하세요")
    runs = list(match.groups())
    if (not any(run.strip() for run in runs)
            or any((not (flexible_layout or line_reflow) and "\n" in run) or "\r" in run
                   or TAG.search(run.replace("{NEW}", "") if flexible_layout else run) for run in runs)):
        raise ValueError(f"{label}: 원래 구분자 사이의 번역문만 수정하세요")
    return [normalize("NFC", run) for run in runs]


def _line_parts(parts):
    """Make native line breaks editable while leaving the display newline after {NEW} fixed."""
    result = []
    for part in parts:
        pieces = [None] if part is None else re.split(r"(?<!\{NEW\})(\n)", part)
        for piece in pieces:
            if piece == "\n":
                piece = None
            if piece == "":
                continue
            if not result or piece is not None or result[-1] is not None:
                result.append(piece)
    return result


def _latin_words(text):
    return re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", normalize("NFKC", TAG.sub("", text)))


def _preserved_latin(japanese, baseline):
    available = Counter(word.casefold() for word in _latin_words(japanese))
    preserved = []
    for word in _latin_words(baseline):
        if available[word.casefold()]:
            preserved.append(word)
            available[word.casefold()] -= 1
    return preserved


def _field_runs(text, parts, label, seed, flexible=False):
    """Allow line reflow only after the exact control layout has failed."""
    try:
        return _split_runs(text, parts, label, flexible)
    except ValueError:
        if flexible:
            raise
        runs = _split_runs(text, _line_parts(parts), label, line_reflow=True)
        seed["line_reflow"] = True
        return runs


def _compile_field(translated, info, seed, label):
    try:
        runs = _field_runs(translated, info["parts"], label, seed, seed.get("flexible_layout", False))
    except ValueError:
        original = info.get("source_layout")
        if original is None:
            raise
        # Keep reviewed legacy pages/colors valid; only an exact Japanese
        # control skeleton may select the original template instead.
        seed.pop("line_reflow", None)
        seed["japanese_layout"] = True
        if original.get("japanese_parentheses"):
            seed["japanese_parentheses"] = True
        runs = _field_runs(translated, original["parts"], label, seed)
    seed.pop("replace", None)
    seed.pop("replace_runs", None)
    seed["rewrite_runs"] = runs
    if info["latin"]:
        seed["preserve_latin"] = info["latin"]
    else:
        seed.pop("preserve_latin", None)


def compile_view(view, metadata, label="text"):
    rows = metadata["rows"]
    if not isinstance(view, dict) or view.keys() != rows.keys():
        raise ValueError(f"{label}: 원문 ID를 추가·삭제·변경하지 마세요")
    result = []
    allowed = COLUMNS | {WINDOW_SIZE} if metadata["kind"] == "field" else COLUMNS
    for key, info in rows.items():
        value = view[key]
        row_label = f"{label} [{key}]"
        if not isinstance(value, dict) or not COLUMNS <= value.keys() <= allowed:
            raise ValueError(f"{row_label}: 이 항목에서 지원하는 편집 값만 사용하세요")
        if value["일본어"] != info["japanese"] or not isinstance(value["번역문"], str):
            raise ValueError(f"{row_label}: 일본어 원문은 수정하지 마세요")
        translated = normalize("NFC", value["번역문"])
        size = value.get(WINDOW_SIZE)
        # Both spellings use the native CE glyph. Skip unedited, inactive rows
        # before copying the potentially large list of unused dialogue variants.
        unchanged = translated.replace("ㆍ", "・") == info["baseline"].replace("ㆍ", "・")
        emit = info.get("emit", True)
        if unchanged and not emit and size is None:
            continue
        seed = deepcopy(info["seed"])
        if seed.get("unreferenced") and size is not None:
            raise ValueError(f"{row_label}: 미사용 대사에는 표시할 창이 없습니다")
        if size is not None:
            if ("string_id" not in seed or not isinstance(size, list) or len(size) != 2
                    or any(type(n) is not int or not 0 < n <= limit for n, limit in zip(size, (304, 217)))):
                raise ValueError(f"{row_label}: 창 크기는 [가로, 세로]를 304×217px 이내로 입력하세요")
            seed["editor_window"] = size
        if unchanged:
            if not emit:
                seed["window_only"] = True
            result.append(seed)
            continue
        if not info["editable"]:
            raise ValueError(f"{row_label}: 원래 영문 또는 대응이 미확인인 문구는 보호됩니다")
        if metadata["kind"] == "field" and "tutorial_block" not in seed:
            _compile_field(translated, info, seed, row_label)
        elif metadata["kind"] == "chocobo" and seed.get("kind") != "special_name":
            if translated.count("｜") != 1:
                raise ValueError(f"{row_label}: 앞뒤 이름을 조합하는 경계 ｜를 유지하세요")
            parts = translated.split("｜")
            if any(not part.strip() for part in parts):
                raise ValueError(f"{row_label}: 이름의 앞부분과 뒷부분을 모두 입력하세요")
            for name, part, previous in zip(("first", "last"), parts, info["parts"], strict=True):
                if part != previous:
                    seed[name] = part
        else:
            controls = info["controls"]
            shown = TAG.findall(translated)
            if shown != [first for first, _ in controls]:
                raise ValueError(f"{row_label}: 이름·수치·색상 태그는 유지하세요")
            originals = iter(second for _, second in controls)
            seed["text"] = TAG.sub(lambda _: next(originals), translated)
        result.append(seed)
    return result


def _expand_field_rows(rows, label):
    result = dict(rows)
    for key, row in rows.items():
        if not isinstance(row, dict) or SHARED not in row:
            continue
        target = row[SHARED]
        source = rows.get(target) if isinstance(target, str) else None
        own_id = _FIELD_ID.fullmatch(key)
        target_id = _FIELD_ID.fullmatch(target) if isinstance(target, str) else None
        if (not row.keys() <= {SHARED, WINDOW_SIZE} or own_id is None or target_id is None
                or own_id["number"] != target_id["number"]
                or not isinstance(source, dict) or not COLUMNS <= source.keys() <= COLUMNS | {WINDOW_SIZE}):
            raise ValueError(f"{label} [{key}]: 같은 대사 번호의 일본어·번역문 본문을 직접 참조하세요")
        result[key] = {column: source[column] for column in ("일본어", "번역문")}
        if WINDOW_SIZE in row:
            result[key][WINDOW_SIZE] = row[WINDOW_SIZE]
    return result


def parse_view(path, raw, *, expand_shared=True):
    text = raw.decode("utf-8-sig")
    if Path(path).suffix == ".toml":
        import tomllib

        rows = tomllib.loads(text)
        return _expand_field_rows(rows, Path(path).name) if expand_shared else rows
    return json.loads(text)


def read_view(path):
    return parse_view(path, path.read_bytes())


def window_rows(view, metadata):
    """Keep only the row coordinates needed after publication."""
    return {key: (seed["string_id"], seed["discs"], WINDOW_SIZE in view[key])
            for key, info in metadata["rows"].items()
            if "string_id" in (seed := info["seed"]) and not seed.get("unreferenced")}


def read_manifest(path, *, windows=None):
    path = Path(path)
    value = read_view(path)
    if isinstance(value, list):
        return value
    meta = metadata_path(path)
    if meta is None or not meta.is_file():
        raise ValueError(f"{path.name}: 이 편집 파일의 원문 확인 정보가 없습니다")
    metadata = json.loads(meta.read_text(encoding="utf-8"))
    if metadata.get("version") != 1:
        raise ValueError(f"{path.name}: 지원하지 않는 편집 형식입니다")
    compiled = compile_view(value, metadata, path.name)
    if windows is not None:
        windows.update(window_rows(value, metadata))
    return compiled


def _toml_string(value):
    def quoted(line):
        return json.dumps(line, ensure_ascii=False).replace("\x7f", r"\u007f")

    if "\n" not in value:
        return quoted(value)
    lines = "\n".join(quoted(line)[1:-1] for line in value.split("\n"))
    return '"""\n' + lines + '"""'


def format_field_view(view):
    return "\n".join(
        f'[{_toml_string(key)}]\n'
        f'"일본어" = {_toml_string(row["일본어"])}\n'
        f'"번역문" = {_toml_string(row["번역문"])}\n'
        + (f'"창 크기" = {json.dumps(row[WINDOW_SIZE])}\n' if WINDOW_SIZE in row else "")
        for key, row in view.items()
    )


# Only FIELD's flat text and shared rows are handled here. Consume each
# complete quoted value before looking for headings or comments.
_FIELD_LINES = re.compile(r"""(?mx)
^\ufeff?[ \t]*\[(?P<key>"(?:[^"\\\r\n]|\\.)*"|'[^'\r\n]*'|[0-9A-Za-z_-]+)\][ \t]*(?=\#|\r?$)
| ^[ \t]*(?P<column>"(?:일본어|번역문|공유)"|'(?:일본어|번역문|공유)')[ \t]*=[ \t]*
  (?P<value>
      \"\"\"(?:\\[\s\S]|"(?!"")|[^"\\])*\"\"\"{1,3}
    | '''(?:'(?!'')|[^'])*''[']{1,3}
    | "(?:\\[^\r\n]|[^"\\\r\n])*"
    | '[^'\r\n]*'
  )
| ^\ufeff?[ \t]*\#\ (?:창\ 자동\ 조정\ \|\ |창\ 크기\ (?:안내|자동\ 갱신)\ \|\ |"창\ 크기"\ =\ )[^\r\n]*(?:\r?\n|$)
""")
_FIELD_NOTE = "# 창 자동 조정 | "


def _field_positions(text):
    import tomllib

    headers, columns, notes = {}, {}, []
    key = None
    for match in _FIELD_LINES.finditer(text):
        header, column, _ = match.groups()
        start = match.start() + (text[match.start()] == "\ufeff")
        if header is not None:
            if header[0] not in ("'", '"'):
                key = header
            elif "\\" not in header:
                key = header[1:-1]
            else:
                key = next(iter(tomllib.loads(f"[{header}]")))
            headers[key] = start
        elif column is not None and key is not None:
            columns[key, column[1:-1]] = match.span("value")
        elif column is None:
            notes.append((start, match.end()))
    return headers, columns, notes


def _field_assignment(text, columns, key, column):
    start, stop = columns[key, column]
    return text.rfind("\n", 0, start) + 1, stop


def _replace_spans(text, edits):
    # Build once so a large FIELD file with many notes does not grow quadratically.
    parts, end = [], 0
    for start, stop, replacement in sorted(edits):
        parts.extend((text[end:start], replacement))
        end = stop
    parts.append(text[end:])
    return "".join(parts)


def render_window_notes(text, notes):
    headers, _, existing = _field_positions(text)
    newline = "\r\n" if "\r\n" in text else "\n"
    edits = [(start, end, "") for start, end in existing if text.startswith(_FIELD_NOTE, start)]
    for key, note in notes.items():
        if key not in headers:
            raise ValueError(f"[{key}]: 창 주석을 붙일 TOML 제목을 찾지 못했습니다")
        at = headers[key]
        edits.append((at, at, _FIELD_NOTE + note + newline))
    return _replace_spans(text, edits)


def render_window_sizes(text, reports):
    headers, _, existing = _field_positions(text)
    newline = "\n" if "\r\n" not in text else "\r\n"
    prefix = "# 창 크기 자동 갱신 | "
    sample = '# "창 크기" = '
    edits = [(start, end, "") for start, end in existing if text.startswith((prefix, "# 창 크기 안내 | ", sample), start)]
    for key, (summary, geometry) in reports.items():
        body = prefix + summary + newline
        if geometry is not None:
            body += sample + json.dumps(geometry) + "  # 직접 지정 · 빌드가 유지" + newline
        end = text.find("\n", headers[key])
        at = len(text) if end < 0 else end + 1
        edits.append((at, at, (newline if end < 0 else "") + body))
    return _replace_spans(text, edits)


def write_view(path, value, *, window_notes=None):
    if path.suffix != ".toml":
        _write_json(path, value)
        return

    raw = path.read_bytes() if path.is_file() else None
    if raw is None:
        text = format_field_view(value)
    else:
        stored = parse_view(path, raw, expand_shared=False)
        previous = _expand_field_rows(stored, path.name)
        text = raw.decode("utf-8")
        headers, columns, _ = _field_positions(text)
        if headers.keys() != previous.keys() or previous.keys() - value.keys():
            raise ValueError(f"{path.name}: 기존 TOML 대사 제목과 주석을 보존할 수 없습니다")
        newline = "\r\n" if "\r\n" in text else "\n"
        edits = []
        for key, row in previous.items():
            if SHARED in stored[key]:
                source, row = value[stored[key][SHARED]], value[key]
                if any(row[column] != source[column] for column in COLUMNS):
                    start, stop = _field_assignment(text, columns, key, SHARED)
                    body = format_field_view({key: {column: row[column] for column in COLUMNS}}).split("\n", 1)[1].rstrip("\n")
                    edits.append((start, stop, body.replace("\n", newline)))
                continue
            for column in ("일본어", "번역문"):
                if row[column] != value[key][column]:
                    if (key, column) not in columns:
                        raise ValueError(f"{path.name} [{key}]: 수정할 {column} 값을 찾지 못했습니다")
                    start, end = columns[key, column]
                    edits.append((start, end, _toml_string(value[key][column]).replace("\n", newline)))
        text = _replace_spans(text, edits)
        added = {key: row for key, row in value.items() if key not in previous}
        if added:
            text += ("" if text.endswith(newline * 2) else newline if text.endswith(newline) else newline * 2)
            text += format_field_view(added).replace("\n", newline)

    if window_notes is not None:
        text = render_window_notes(text, window_notes)
    updated = text.encode("utf-8")
    if parse_view(path, updated) != value:
        raise ValueError(f"{path.name}: 저장 후 TOML 본문을 대조할 수 없습니다")
    if raw != updated:
        _write_text(path, text, newline="", expected=raw)


def _write_json(path, value):
    _write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def _write_text(path, text, *, newline=None, expected=...):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", newline=newline, dir=path.parent, prefix="." + path.name,
                            suffix=".tmp", delete=False) as stream:
        pending = Path(stream.name)
        try:
            stream.write(text)
            stream.close()
            if expected is not ... and (path.read_bytes() if path.is_file() else None) != expected:
                raise ValueError(f"{path.name}: 저장 중 바뀐 편집 파일을 보존합니다")
            replace(pending, path)
        finally:
            stream.close()
            pending.unlink(missing_ok=True)


def _reference_keys(layout):
    event = layout.raw[28:layout.table]
    _, actors, _, _, extras = unpack_from("<HBBHH", event)
    entries_at = 32 + actors * 8 + extras * 4
    first = entries_at + actors * 64
    points = defaultdict(list)
    for actor in range(actors):
        name = bytes(event[32 + actor * 8:40 + actor * 8]).rstrip(b"\0")
        for script, address in enumerate(unpack_from("<32H", event, entries_at + actor * 64)):
            if first <= address < len(event):
                points[address].append((actor, name, script))
    offsets = sorted(points)
    contexts = defaultdict(list)
    for index, references in layout.references.items():
        for ref in references:
            address = int(ref["script_offset"], 0)
            before = bisect_right(offsets, address) - 1
            identity = tuple(points[offsets[before]]) if before >= 0 else ()
            contexts[identity].append((address, index, ref))
    result = defaultdict(Counter)
    for identity, calls in contexts.items():
        for ordinal, (_, index, ref) in enumerate(sorted(calls, key=lambda call: call[0])):
            result[index][ref["opcode"], ref["window"], identity, ordinal] += 1
    return dict(result)


def pairing_warnings():
    # Fixed exceptions for the supported JP/Korean discs, independent of review exports.
    path = Path(__file__).with_name("metadata") / "field_pairing_warnings.json"
    rows = json.loads(path.read_bytes())
    if len(rows) != 85:
        raise ValueError(f"{path.name}: 원본 대사 대응 예외 85건을 확인하세요")
    return rows


class Sources:
    def __init__(self, project):
        self.project = project
        self.stack = ExitStack()
        self.discs = {}
        self.fields = {}
        self.reference_maps = {}
        self.blocked = {(disc, row["field"], row["string_id"])
                        for row in pairing_warnings() for disc in row["discs"]}
        from font.psx_pages import dialogue_source, read_glyph_source
        self.font = read_glyph_source(dialogue_source(project / "Pipeline"))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stack.close()

    def disc(self, number):
        if number not in self.discs:
            from build.stage import STEM, prepared_dialogue
            from common.disc import Disc, PatchedDisc, image_path
            from font.field_runtime import glyph_characters
            from font.name_keyboard import LATIN_CODES, letter_glyph
            from font.stage import native_fonts
            from string import ascii_uppercase
            from text import field_edits, legacy_codebook
            from text.ff7tools.ff7text import normalCharsJP
            ko = Disc(self.stack.enter_context(image_path(self.project / "OriginalROM", number).open("rb")))
            jp = Disc(self.stack.enter_context(image_path(self.project / "OriginalROM-JP", number).open("rb")))
            patch = self.project / "빌드 결과" / f"{STEM}-Disc{number}.ppf"
            built = PatchedDisc(ko.stream, patch.read_bytes()) if patch.is_file() else ko
            window, japanese = ko.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1]
            native, _ = field_edits.native_codes(window, japanese, self.font)
            reading = legacy_codebook.large_reading(
                window, japanese, self.font,
                self.project / "Pipeline" / "원본자료" / "한글패치-인코딩" / "ff7K(PS).tbl")
            korean_banks, japanese_banks = native_fonts(window)[1], native_fonts(japanese)[1]
            for letter, code in zip(ascii_uppercase, LATIN_CODES, strict=True):
                reference = bytes((normalCharsJP.index(letter),))
                if letter_glyph(korean_banks, code) != letter_glyph(japanese_banks, reference):
                    raise ValueError(f"원래 대문자 {letter}의 글리프 대응이 다릅니다")
                reading[code] = letter
            lookup = glyph_characters(self.font, field_edits.with_japanese_capitals(self.font, japanese))
            self.discs[number] = (jp, ko, built, native, reading, lookup,
                                  prepared_dialogue(self.project, number, ko, False, True))
        return self.discs[number]

    def field(self, number, name):
        key = number, name
        if key not in self.fields:
            from font.field_runtime import read_field_glyphs
            from text import field_edits, review
            jp, ko, built, _, reading, lookup, prepared = self.disc(number)
            original = review.read_field(jp.file("FIELD", name)[1])
            base = review.read_field(field_edits.restore_split_messages(
                name, prepared.get(name) or ko.file("FIELD", name)[1]))
            current = review.read_field(field_edits.restore_split_messages(
                name, built.file("FIELD", name)[1]))
            current_reading = reading | read_field_glyphs(current.raw, lookup)
            self.fields[key] = original, base, current, reading, current_reading
            self.reference_maps[key] = tuple(_reference_keys(layout) for layout in (original, base, current))
        return self.fields[key]

    def clear_fields(self):
        self.fields.clear()
        self.reference_maps.clear()


def _field_info(seed, sources, emit=True):
    from text import field_edits, review

    if "tutorial_block" in seed:
        return _scalar_info(seed, "tutorial", sources)
    number, name, index = seed["discs"][0], seed["field"], seed["string_id"]
    original, base, current, reading, current_reading = sources.field(number, name)
    source = field_edits.legacy_composite(number, name, index, original, base)
    if source is None:
        source = original.strings[index]
    if (review.join_bytes(source) != seed["japanese_hex"].upper()
            or bytes(base.raw[base.spans[index]]) != bytes.fromhex(seed["patched_hex"])):
        raise ValueError(f"{name} #{index}: 기존 입력과 디스크의 원문 대응이 일치하지 않습니다")
    target = [] if seed.get("duplicate_of") is not None or seed.get("restore_call") else base.strings[index]
    template, spans, _ = field_edits.rewrite_template(
        source, target, reading, seed.get("japanese_layout", False), seed.get("japanese_parentheses", False),
        seed.get("allow_empty_runs", False), seed.get("flexible_layout", False))
    japanese = review.render(source)
    translated = review.render(current.strings[index], current_reading)
    if japanese is None or translated is None or UNMAPPED.search(translated):
        raise ValueError(f"{name} #{index}: 판독되지 않은 문자는 편집 형식으로 옮기지 않습니다")
    aliases = _aliases(japanese, translated)
    parts = []
    at = 0
    for span in spans:
        parts.extend((_visible(review.render(template[at:span.start], reading), aliases), None))
        at = span.stop
    parts.append(_visible(review.render(template[at:], reading), aliases))
    translated = "" if seed.get("restore_call") else _visible(translated, aliases)
    if not translated.strip() and (not target or all(glyph and raw in (b"\x3f", b"\xe4") for raw, glyph in target)):
        # The Korean patch left these called messages blank. Their Japanese
        # template becomes active only after the user supplies a translation.
        seed = {**seed, "japanese_layout": True}
        translated = ""
    else:
        _split_runs(translated, parts, f"{name} #{index}", seed.get("flexible_layout", False))
    literal = normalize("NFKC", review.CONTROL.sub("", japanese))
    return {"japanese": _visible(japanese, aliases), "baseline": translated, "seed": seed,
            "parts": parts, "latin": review.LATIN.findall(literal), "emit": emit,
            "editable": bool(review.JAPANESE.search(literal))}


def _part_text(raw, reading=None):
    from text import review

    data = raw.split(b"\xff", 1)[0] + b"\xff"
    return review.render(review.read_string(data, 0, len(data)), reading).rstrip()


def _scalar_info(seed, kind, sources):
    from text import chocobo, review
    from text.ff7tools import ff7text

    if kind == "chocobo" and seed.get("kind") == "special_name":
        japanese = chocobo.render(bytes.fromhex(seed["japanese_hex"]))
        return {"japanese": japanese, "baseline": seed["text"], "seed": seed,
                "controls": [], "latin": [], "editable": True}
    if kind == "chocobo":
        number, index = 1, seed["index"]
        jp, ko, _, native, reading, _, _ = sources.disc(number)
        japanese = chocobo.overlay(jp.file(*chocobo.ASSET)[1])
        raw = bytearray(chocobo.overlay(ko.file(*chocobo.ASSET)[1]))
        guard = (bytes.fromhex(seed["japanese_hex"]), bytes.fromhex(seed["korean_hex"]),
                 (seed.get("first"), seed.get("last")))
        chocobo.edit_racers(raw, japanese, native, {index: guard})
        _, start, _, stride, length = chocobo.RACERS
        at = start + index * stride
        original_parts = [_part_text(part) for part in chocobo.racer_parts(index, japanese[at:at + length])]
        parts = [_part_text(part, reading) for part in chocobo.racer_parts(index, bytes(raw[at:at + length]))]
        return {"japanese": "｜".join(original_parts), "baseline": "｜".join(parts),
                "parts": parts, "seed": seed, "latin": _preserved_latin("｜".join(original_parts), "｜".join(parts)),
                "editable": True}
    raw = bytes.fromhex(seed["japanese_hex"])
    translated = seed["text"]
    if kind == "world":
        from text import world

        japanese = review.render(review.read_string(raw + b"\xff", 0, len(raw) + 1))
        editable = world.editable_text(japanese, translated)
    else:
        japanese = ff7text.decodeKernel(raw, japanese=True)
        editable = bool(review.JAPANESE.search(review.CONTROL.sub("", japanese)))
    aliases = _aliases(japanese, translated)
    controls = [(aliases.get(tag, tag), tag) for tag in TAG.findall(translated)]
    return {"japanese": _visible(japanese, aliases), "baseline": _visible(translated, aliases),
            "seed": seed, "controls": controls, "latin": _preserved_latin(japanese, translated),
            "editable": editable}


def _keys(rows, kind):
    if kind == "field":
        repeated = Counter(row["string_id"] for row in rows)
        return [f"{row['string_id']:03d}" + (
            "-D" + "-".join(map(str, row["discs"])) if repeated[row["string_id"]] > 1 else "")
                for row in rows]
    if kind == "kernel":
        labels = {"command": "명령", "ability": "마법·기술", "item": "아이템", "weapon": "무기",
                  "armor": "방어구", "accessory": "액세서리", "materia": "마테리아",
                  "key_item": "중요아이템", "battle": "전투", "summon": "소환"}
        return [f"{labels.get(row['table'], row['table'])}-{row['index']:03d}" for row in rows]
    if kind == "scene":
        labels = {"enemy": "적이름", "ability": "기술명", "formation_message": "편성대사", "enemy_message": "적대사"}
        return [f"{row['scene']:03d}-{labels[row['kind']]}-" + (
            f"{row['slot']:02d}" if row['actor'] is None else
            f"{row['actor']:02d}-{row['script']:02d}-{row['slot']:02d}") for row in rows]
    return ["특별 출전자" if kind == "chocobo" and row.get("kind") == "special_name" else
            f"{row['index']:03d}" for row in rows]


def _view(metadata):
    return {key: {"일본어": info["japanese"], "번역문": info["baseline"]}
            for key, info in metadata["rows"].items()}


def migrate(project):
    edited = project / "Pipeline" / "편집할 파일"
    paths = field_paths(edited / "FIELD")
    paths.extend(edited / relative for relative in KINDS)
    pending = []
    with Sources(project) as sources:
        for path in paths:
            raw = path.read_bytes()
            seeds = parse_view(path, raw)
            if isinstance(seeds, dict):
                read_manifest(path)
                continue
            if not isinstance(seeds, list):
                raise ValueError(f"{path.name}: 예상하지 못한 기존 형식입니다")
            relative = path.relative_to(edited).as_posix()
            kind = "field" if relative.startswith("FIELD/") else KINDS[relative]
            metadata = {"version": 1, "kind": kind, "rows": {}}
            keys = _keys(seeds, kind)
            repeated = Counter(keys)
            for key, seed in zip(keys, seeds, strict=True):
                if repeated[key] > 1:
                    key += "-D" + "-".join(map(str, seed["discs"]))
                if key in metadata["rows"]:
                    raise ValueError(f"{path.name}: 중복된 원문 ID입니다")
                info = _field_info(seed, sources) if kind == "field" else _scalar_info(seed, kind, sources)
                metadata["rows"][key] = info
            view = _view(metadata)
            if compile_view(view, metadata, path.name) != seeds:
                raise ValueError(f"{path.name}: 무수정 변환 결과가 기존 입력과 다릅니다")
            pending.append((path, raw, metadata, view))
            sources.clear_fields()
    for path, before, metadata, view in pending:
        if path.read_bytes() != before:
            raise ValueError(f"{path.name}: 준비 중 편집 내용이 바뀌어 보존합니다")
        _write_json(metadata_path(path), metadata)
        _write_json(path, view)
    return {"converted_files": len(pending),
            "field_rows": sum(len(meta["rows"]) for _, _, meta, _ in pending if meta["kind"] == "field"),
            "rows": sum(len(meta["rows"]) for _, _, meta, _ in pending)}


def add_field(project, name, sources=None):
    from text import field_edits, review

    if sources is None:
        with Sources(project) as context:
            return add_field(project, name, context)
    name = Path(name.upper()).name
    if not re.fullmatch(r"[A-Z0-9_]+\.DAT", name):
        raise ValueError("FIELD의 원본 DAT 파일명을 지정하세요")
    path = field_path(project / "Pipeline" / "편집할 파일" / "FIELD", name)
    meta_path = metadata_path(path)
    before = path.read_bytes() if path.exists() else None
    meta_before = meta_path.read_bytes() if meta_path.exists() else None
    if before is not None:
        if meta_before is None:
            raise ValueError(f"{path.name}: 먼저 기존 텍스트 편집 파일을 준비하세요")
        metadata = json.loads(meta_before.decode("utf-8"))
        view = parse_view(path, before)
        compile_view(view, metadata, path.name)
    else:
        if meta_before is not None:
            raise ValueError(f"{path.name}: 기존 내부 정보와 사용자 파일의 대응을 확인하세요")
        metadata, view = {"version": 1, "kind": "field", "rows": {}}, {}
    covered = {(disc, info["seed"]["string_id"]) for info in metadata["rows"].values() if "string_id" in info["seed"]
               for disc in info["seed"]["discs"]}
    pending = []
    skipped = Counter()
    for disc in (1, 2, 3):
        try:
            original, base, current, _, reading = sources.field(disc, name)
        except (KeyError, ValueError, IndexError, StructError):
            skipped["field_unavailable"] += 1
            continue
        if original.warning or base.warning or current.warning:
            skipped["field_correspondence_warning"] += 1
            continue
        for index, jp in enumerate(original.strings):
            if (disc, index) in covered:
                continue
            if index > 255:
                skipped["unsupported_index"] += 1
                continue
            if index >= len(base.strings) or index >= len(current.strings):
                skipped["unreadable"] += 1
                continue
            ko = base.strings[index]
            if jp is None or ko is None or current.strings[index] is None:
                skipped["unreadable"] += 1
                continue
            refs, uses = original.references.get(index, ()), base.references.get(index, ())
            active = current.references.get(index, ())
            composite = field_edits.legacy_composite(disc, name, index, original, base)
            if composite is not None:
                jp, refs = composite, uses
            signatures = lambda entries: Counter((ref["opcode"], ref["window"]) for ref in entries)
            restore_call = field_edits.missing_save_help(name, base, index) and not active
            text = review.render(jp)
            literal = normalize("NFKC", review.CONTROL.sub("", text or ""))
            if (not refs or (not restore_call and (signatures(refs) != signatures(uses) or signatures(refs) != signatures(active)))
                    or not review.JAPANESE.search(literal)):
                skipped["unconfirmed_or_protected"] += 1
                continue
            reference_maps = sources.reference_maps[disc, name]
            identity = reference_maps[0].get(index)
            if (not identity or any(not key[2] for key in identity)
                    or (not restore_call and any(mapping.get(index) != identity for mapping in reference_maps[1:]))
                    ) and not (composite is not None and reference_maps[1].get(index)
                               == reference_maps[2].get(index)):
                skipped["different_actor_script_reference"] += 1
                continue
            if UNMAPPED.search(review.render(current.strings[index], reading) or ""):
                skipped["unmapped"] += 1
                continue
            seed = {"field": name, "string_id": index, "discs": [disc],
                    "japanese_hex": review.join_bytes(jp), "patched_hex": review.join_bytes(ko)}
            if restore_call:
                seed.update(restore_call=True, japanese_layout=True)
            if composite is not None:
                seed.update(legacy_composite=[133, 134], japanese_layout=True, flexible_layout=True)
            try:
                info = _field_info(seed, sources, emit=False)
            except ValueError:
                skipped["unconfirmed_view"] += 1
                continue
            # Coalesce identical rows across discs; keep genuinely different variants separate.
            equivalent = next((previous for previous in pending
                               if previous[0] == index and all(previous[1][key] == info[key]
                                   for key in ("japanese", "baseline", "parts", "latin"))
                               and all(previous[1]["seed"][key] == seed[key]
                                   for key in ("japanese_hex", "patched_hex"))), None)
            if equivalent:
                equivalent[1]["seed"]["discs"].append(disc)
            else:
                pending.append((index, info))
    for index, info in pending:
        key = f"{index:03d}"
        if key in metadata["rows"] or sum(other == index for other, _ in pending) > 1:
            key += "-D" + "-".join(map(str, info["seed"]["discs"]))
        if key in metadata["rows"]:
            raise ValueError(f"{path.name}: 원문 ID 충돌을 확인하세요")
        metadata["rows"][key] = info
        view[key] = {"일본어": info["japanese"], "번역문": info["baseline"]}
    compile_view(view, metadata, path.name)
    if pending:
        if ((path.read_bytes() if path.exists() else None) != before
                or (meta_path.read_bytes() if meta_path.exists() else None) != meta_before):
            raise ValueError(f"{path.name}: 준비 중 바뀐 편집 파일을 보존합니다")
        from text.field_notes import window_notes

        notes = window_notes(sources, name, metadata, view) if path.suffix == ".toml" else None
        _write_json(meta_path, metadata)
        write_view(path, view, window_notes=notes)
    return {"field": name, "added_rows": len(pending), "view_rows": len(metadata["rows"]),
            "disc_rows": sum(len(info["seed"]["discs"]) for _, info in pending), "skipped": dict(skipped)}


def all_fields(project):
    migration = migrate(project)
    results = []
    with Sources(project) as sources:
        names = set()
        for disc in (1, 2, 3):
            jp, ko, _, _, _, _, _ = sources.disc(disc)
            names.update(name for name in jp.directory(*jp.root["FIELD"]).keys()
                         & ko.directory(*ko.root["FIELD"]).keys() if name.endswith(".DAT"))
        for number, name in enumerate(sorted(names), 1):
            results.append(add_field(project, name, sources))
            sources.clear_fields()
            if number % 100 == 0:
                print(f"FIELD {number}/{len(names)}: 원문 대응 확인", flush=True)
    counts = Counter()
    for result in results:
        counts.update(result["skipped"])
    report = {"migration": migration, "fields_checked": len(results),
              "prepared_fields": sum(bool(row["view_rows"]) for row in results),
              "total_view_rows": sum(row["view_rows"] for row in results),
              "added_rows": sum(row["added_rows"] for row in results),
              "added_disc_rows": sum(row["disc_rows"] for row in results),
              "skipped": dict(counts), "fields": results}
    _write_json(project / "codex-lab/보고서/텍스트-편집-준비.json", report)
    return {key: value for key, value in report.items() if key != "fields"}


def main():
    cli = argparse.ArgumentParser(description="일본어 원문과 반영할 번역문으로 텍스트 작업 파일을 준비합니다.")
    cli.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    selection = cli.add_mutually_exclusive_group()
    selection.add_argument("--field", help="원문 대응이 확인된 미수정 대사를 추가할 FIELD 파일명")
    selection.add_argument("--share-field-duplicates", action="store_true",
                           help="내용이 같은 디스크별 동일 대사 번호를 공통 본문으로 연결")
    selection.add_argument("--all-fields", action="store_true", help="디스크 전체의 안전한 미수정 대사를 준비합니다")
    selection.add_argument("--audit-windows", action="store_true", help="발행된 세 디스크의 대사창을 검사합니다")
    selection.add_argument("--annotate-windows", action="store_true", help="FIELD TOML의 창 자동 조정 주석을 갱신합니다")
    selection.add_argument("--missing-text", action="store_true",
                           help="편집 목록에 빠진 커널·전투·월드맵·초코보 문구를 추가합니다")
    args = cli.parse_args()
    try:
        if args.all_fields:
            result = all_fields(args.project)
        elif args.missing_text:
            from text.recover_missing import prepare

            result = prepare(args.project)
        elif args.share_field_duplicates:
            from text.field_shared import share_duplicates

            result = share_duplicates(args.project)
        elif args.audit_windows:
            from text.coverage import window_report

            result = window_report(args.project)
        elif args.annotate_windows:
            from text.field_notes import annotate_fields

            result = annotate_fields(args.project)
        elif args.field:
            migrate(args.project)
            result = add_field(args.project, args.field)
        else:
            result = migrate(args.project)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, KeyError, IndexError) as error:
        cli.exit(1, f"{error}\n")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    main()
