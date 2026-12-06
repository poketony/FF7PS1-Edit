import json
from gzip import decompress
from struct import unpack_from
from zlib import DEFLATED, compressobj

from text.workspace import read_manifest

from common.disc import Disc, image_path, open_base
from common.paths import EDITED
from font.psx_pages import dialogue_source, read_glyph_source
from text import field_edits, kernel, review


TABLES = (
    ("special_name", 0x12C80, 1, 8, 8),
    ("prize", 0x12DA0, 24, 16, 16),
    ("racer", 0x12F20, 33, 8, 6),
)
ASSET = ("MINI", "CHOCOBO.BIN")
KERNEL = ("INIT", "KERNEL.BIN")
SPECIAL, PRIZES, RACERS = TABLES
RACER_SPLITS = (3, 2, 4)
PRIZE_ITEMS = (
    ("accessory", 16), ("materia", 13), ("materia", 25), ("armor", 30),
    ("accessory", 27), ("materia", 7), ("materia", 31), ("armor", 31),
    ("item", 3), ("item", 5), ("item", 18), ("item", 34),
    ("item", 30), ("item", 32), ("item", 35), ("item", 31),
    ("item", 33), ("item", 6), ("item", 4), ("item", 0),
    ("item", 7), ("item", 13), ("item", 14), ("item", 1),
)


def overlay(data):
    size, = unpack_from("<I", data)
    raw = decompress(data[8:])
    if size != len(raw) or size != 0x17C98:
        raise ValueError("CHOCOBO.BIN: unexpected Japanese International overlay size")
    return raw


def render(raw, reading=None):
    # Rival names are six glyph bytes followed by two race-stat bytes.
    terminated = raw.split(b"\xff", 1)[0] + b"\xff"
    parts = review.read_string(terminated, 0, len(terminated))
    if reading is None:
        return review.render(parts).strip()
    return "".join(reading.get(code, f"<{code.hex().upper()}>") for code, _ in parts).strip()


def racer_parts(index, name):
    # The game picks the two parts independently from one group of eleven.
    split = RACER_SPLITS[index // 11]
    return name[:split], name[split:]


def eligible_racer(source, current, reading):
    japanese, korean = render(source), render(current, reading)
    return bool(review.JAPANESE.search(japanese)
                and korean and "<" not in korean)


def load_manifest(path):
    plan = {}
    items = read_manifest(path)
    if not isinstance(items, list):
        raise ValueError("the chocobo manifest must be a list of racer edits")
    for item in items:
        if item.get("kind") == "special_name":
            value = item["text"]
            jp, ko = (bytes.fromhex(item[key]) for key in ("japanese_hex", "patched_hex"))
            if ("special_name" in plan or item.get("index") != 0 or not isinstance(value, str)
                    or not value.strip() or len(jp) != SPECIAL[4] or len(ko) != SPECIAL[4]):
                raise ValueError("invalid or repeated chocobo special name")
            plan["special_name"] = jp, ko, value
            continue
        index = item["index"]
        parts = (item.get("first"), item.get("last"))
        if (type(index) is not int or not 0 <= index < RACERS[2] or index in plan
                or parts == (None, None)
                or any(value is not None and (not isinstance(value, str) or not value.strip()) for value in parts)):
            raise ValueError(f"racer {index}: invalid or repeated text edit")
        jp, ko = (bytes.fromhex(item[key]) for key in ("japanese_hex", "korean_hex"))
        plan[index] = jp, ko, parts
    return plan



def prize_version(data):
    members = kernel.archive(data)
    tables = {table: kernel.strings(members[chunk].data, count)
              for table, (chunk, count) in kernel.TABLES.items()
              if any(prize_table == table for prize_table, _ in PRIZE_ITEMS)}
    return tuple((tables[table][index].raw, tables[table][index].terminated)
                 for table, index in PRIZE_ITEMS)


def sync_prizes(raw, japanese, japanese_kernel, current_kernel):
    sync_prize_members(raw, japanese, kernel.archive(japanese_kernel), kernel.archive(current_kernel))


def sync_prize_members(raw, japanese, original_tables, current_tables):
    _, start, count, stride, _ = PRIZES
    catalog = {}
    for table in {table for table, _ in PRIZE_ITEMS}:
        chunk, table_size = kernel.TABLES[table]
        catalog[table] = tuple(kernel.strings(tables[chunk].data, table_size)
                               for tables in (original_tables, current_tables))
    if len(PRIZE_ITEMS) != count:
        raise ValueError("unexpected number of kernel prize links")
    for index, (table, item) in enumerate(PRIZE_ITEMS):
        at = start + index * stride
        stock = japanese[at:at + stride]
        originals, current = catalog[table]
        ja = render(stock)
        replacement = current[item]
        if (not originals[item].terminated or ja != kernel.original_text(originals[item])
                or not review.JAPANESE.search(ja)):
            raise ValueError(f"chocobo prize {index}: Japanese prize and kernel item differ")
        if (not replacement.terminated or len(replacement.raw) >= stride
                or not all(glyph for _, glyph in kernel.tokens(replacement.raw))):
            raise ValueError(f"chocobo prize {index}: kernel item does not fit its name slot")
        if raw[at:at + stride].split(b"\xff", 1)[0] != replacement.raw:
            raw[at:at + stride] = (replacement.raw + b"\xff").ljust(stride, b"\0")


def edit_racers(raw, japanese, codes, plan):
    _, start, count, stride, size = RACERS
    for index in range(count):
        at = start + index * stride
        source = japanese[at:at + size]
        active = bytes(raw[at:at + size])
        if japanese[at + size:at + stride] != raw[at + size:at + stride]:
            raise ValueError(f"racer {index}: race-stat bytes differ from the Japanese base")
        if index not in plan:
            continue
        jp_guard, ko_guard, edits = plan[index]
        ja = render(source)
        if source != jp_guard or active != ko_guard or not review.JAPANESE.search(ja):
            raise ValueError(f"racer {index}: source name differs or includes protected Latin text")
        fragments = []
        for part, value in zip(racer_parts(index, active), edits, strict=True):
            if value is None:
                fragments.append(part)
                continue
            try:
                encoded = b"".join(codes[char] for char in value)
            except KeyError as exc:
                raise ValueError(f"racer {index}: no native glyph for {exc.args[0]!r}") from exc
            if len(encoded) > len(part):
                raise ValueError(f"racer {index}: {value!r} exceeds its {len(part)}-byte fragment")
            fragments.append(encoded.ljust(len(part), codes[" "]))
        raw[at:at + size] = b"".join(fragments)


def edit_special(raw, japanese, codes, change):
    _, at, _, _, size = SPECIAL
    jp, ko, text = change
    if (japanese[at:at + size] != jp or raw[at:at + size] != ko
            or not review.JAPANESE.search(render(jp))):
        raise ValueError("the original chocobo special name differs")
    try:
        value = b"".join(codes[character] for character in text)
    except KeyError as error:
        raise ValueError(f"chocobo special name: no native glyph for {error.args[0]!r}") from error
    if len(value) >= size:
        raise ValueError("the chocobo special name exceeds its 8-byte slot")
    raw[at:at + size] = (value + b"\xff").ljust(size, b"\0")


def prepare_overlay(project, number, disc, font, plan, kernel_members):
    stock = disc.file(*ASSET)[1]
    current = bytearray(overlay(stock))
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        jp = Disc(stream)
        japanese = overlay(jp.file(*ASSET)[1])
        codes, _ = field_edits.native_codes(
            disc.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1], font,
        )
        sync_prize_members(current, japanese, kernel.archive(jp.file(*KERNEL)[1]), kernel_members)
    edit_racers(current, japanese, codes, plan)
    if "special_name" in plan:
        edit_special(current, japanese, codes, plan["special_name"])

    return stock, current


def edit_asset(project, number, disc, font, plan, current_kernel):
    stock, current = prepare_overlay(project, number, disc, font, plan, kernel.archive(current_kernel))
    # A smaller DEFLATE block buffer fits the Japanese loader's fixed read length.
    compressor = compressobj(9, DEFLATED, 31, memLevel=6)
    packed = stock[:8] + compressor.compress(current) + compressor.flush()
    if len(packed) > len(stock):
        raise ValueError("CHOCOBO.BIN: compressed overlay exceeds its fixed CD read length")
    packed = packed.ljust(len(stock), b"\0")
    if overlay(packed) != current:
        raise ValueError("CHOCOBO.BIN: updated names did not round-trip")
    return *ASSET, packed


def export(project, output):
    pipeline = project / "Pipeline"
    font = read_glyph_source(dialogue_source(pipeline))
    names_path = pipeline / EDITED / "INIT" / "KERNEL.BIN.json"
    if not names_path.is_file():
        names_path = pipeline / "text" / "kernel-approved.json"
    names = read_manifest(names_path)
    terms = {(entry["table"], entry["index"]): entry for entry in names}
    reference_pair = None
    for disc in (1, 2, 3):
        base = image_path(project / "OriginalROM", disc)
        jp = image_path(project / "OriginalROM-JP", disc)
        with open_base(base, disc) as stock, jp.open("rb") as reference:
            ko_disc, jp_disc = Disc(stock), Disc(reference)
            pair = (ko_disc.file(*ASSET)[1], jp_disc.file(*ASSET)[1])
            if reference_pair is None:
                reference_pair = pair
                _, reading = field_edits.native_codes(
                    ko_disc.file("INIT", "WINDOW.BIN")[1], jp_disc.file("INIT", "WINDOW.BIN")[1], font,
                )
            elif pair != reference_pair:
                raise ValueError(f"Disc {disc}: chocobo race overlay differs from Disc 1")

    current, japanese = (overlay(data) for data in reference_pair)
    entries = []
    for table, start, count, stride, length in TABLES:
        for index in range(count):
            offset = start + index * stride
            end = offset + length
            metadata = japanese[end:offset + stride]
            if metadata != current[end:offset + stride]:
                raise ValueError(f"chocobo race {table} {index}: race-stat bytes changed")
            source, active = japanese[offset:end], current[offset:end]
            ja = render(source)
            entry = {
                "table": table, "index": index, "offset": offset,
                "japanese": ja, "japanese_hex": source.hex(" "),
                "korean_patch": render(active, reading), "korean_hex": active.hex(" "),
            }
            if metadata:
                entry["race_stats_hex"] = metadata.hex(" ")
                entry["japanese_parts"] = [render(part) for part in racer_parts(index, source)]
                entry["korean_parts"] = [render(part, reading) for part in racer_parts(index, active)]
            if table == "prize":
                item = PRIZE_ITEMS[index]
                entry["kernel_table"], entry["kernel_index"] = item
                if item in terms:
                    entry["approved_kernel_name"] = terms[item]["text"]
                    if "reference" in terms[item]:
                        entry["reference"] = terms[item]["reference"]
            entries.append(entry)
    output.mkdir(parents=True, exist_ok=False)
    path = output / "chocobo-lines.jsonl"
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for entry in entries:
            stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return path
