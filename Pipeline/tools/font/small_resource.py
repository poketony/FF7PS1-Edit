"""Build fixed-ID 8px resources; never edit fonts, translation files or ROMs.

Native IDs are the 1302 WINDOW slots in NATIVE_BANKS order. Name-v1 rare IDs
are 1302 + the unchanged saved-name ordinal. Flag1 calls the actual existing
single-8px renderer, so its original pixels and palette stay authoritative.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
from struct import pack
from unicodedata import normalize

from PIL import Image

from common import lzss
from font import name_runtime, small_latin
from font.name_keyboard import RESTORED_SYMBOLS
from font.psx_pages import dialogue_source, read_glyph_source
from font.rasterize import ks_hangul
from font.small_font_codebook import small_reading
from font.stage import NATIVE_BANKS
from text import legacy_codebook
from text.ff7tools.ff7text import normalCharsJP

NATIVE_COUNT = 1302
RARE_COUNT = name_runtime.RARE_COUNT
RECORD_COUNT = NATIVE_COUNT + name_runtime.GLYPH_COUNT
RECORD_BYTES = 17
MAGIC = b"F7S8"
MAGIC_WORD = 0x38533746
VERSION = 2
HEADER_BYTES = RECORDS_OFFSET = 32
SIDECAR_OFFSET = SIDECAR_COUNT = 0
USED_BYTES = RECORDS_OFFSET + RECORD_COUNT * RECORD_BYTES
LOAD_BYTES = 21 * 2048
HEADER_WORDS = (MAGIC_WORD, VERSION, RECORD_COUNT, RECORD_BYTES, RECORDS_OFFSET,
                SIDECAR_OFFSET, SIDECAR_COUNT, USED_BYTES)
FLAG_FOREGROUND, FLAG_NATIVE, FLAG_UNSUPPORTED, FLAG_RAW16 = range(4)
REFERENCE_SHA256 = {
    "font0_korean.png": "56146bb45ad786f1e77795ee7f36f815d3832c1012e5aa8112266696bdb2ce2f",
    "charmap.txt": "cc9904c6dfb1b0cd970626eda903d4b157f21dc9eef2510fde94772adfb82e9c",
}


def native_codes():
    return tuple(bytes((slot,)) if bank == "base" else bytes.fromhex(bank) + bytes((slot,))
                 for bank, _, _, _, count in NATIVE_BANKS for slot in range(count))


def encoded_index(raw):
    """Pure index arithmetic; unsupported Unicode labels still have slot IDs."""
    raw = bytes(raw)
    rare = name_runtime.decode_rare(raw)
    if rare is not None:
        return NATIVE_COUNT + rare
    first = 0
    for bank, _, _, _, count in NATIVE_BANKS:
        prefix = b"" if bank == "base" else bytes.fromhex(bank)
        if len(raw) == len(prefix) + 1 and raw[:-1] == prefix and raw[-1] < count:
            return first + raw[-1]
        first += count
    raise ValueError(f"not a native glyph or saved name-v1 rare code: {raw.hex().upper()}")


def pack2(glyph):
    if len(glyph) != 64 or any(value not in (0, 1, 15) for value in glyph):
        raise ValueError("8px glyph must contain 64 transparent/ink/shadow indices")
    values = [0 if value == 0 else 1 if value == 1 else 3 for value in glyph]
    return bytes(sum(values[start + i] << (2 * i) for i in range(4)) for start in range(0, 64, 4))


def unpack2(raw):
    if len(raw) != 16:
        raise ValueError("raw small glyph must contain 16 bytes")
    values = [(byte >> shift) & 3 for byte in raw for shift in (0, 2, 4, 6)]
    if 2 in values:
        raise ValueError("2bpp level2 is reserved; small shadows use level3")
    return bytes(0 if value == 0 else 1 if value == 1 else 15 for value in values)


def foreground(glyph):
    if len(glyph) != 64:
        raise ValueError("small foreground requires an 8x8 glyph")
    return bytes(sum((glyph[y * 8 + x] == 1) << (7 - x) for x in range(8)) for y in range(8))


def with_shadow(rows):
    """MSB-first rows, with original right/down/down-right indexed shadow."""
    if len(rows) != 8:
        raise ValueError("small foreground requires eight row bytes")
    ink = [bool(rows[y] & (0x80 >> x)) for y in range(8) for x in range(8)]
    return bytes(1 if ink[i] else 15 if ((i % 8 and ink[i - 1]) or
                 (i // 8 and ink[i - 8]) or (i % 8 and i // 8 and ink[i - 9])) else 0
                 for i in range(64))


@dataclass(frozen=True)
class Fallback:
    ids: tuple
    records: bytes
    sidecar: bytes
    # Global sidecar indices remain valid; there is no second remapping scheme.

    @property
    def entries(self):
        return b"".join(pack("<H", glyph_id) + self.records[i * RECORD_BYTES:(i + 1) * RECORD_BYTES]
                        for i, glyph_id in enumerate(self.ids))

    @property
    def raw_data(self):
        return pack("<H", len(self.ids)) + self.entries + self.sidecar


@dataclass(frozen=True)
class SmallResource:
    records: bytes
    sidecar: bytes
    raw16: bytes
    labels: tuple
    rare: tuple
    label_ids: dict
    metadata: dict

    @property
    def raw_data(self):
        if self.sidecar:
            raise ValueError("small resource v2 stores raw glyphs directly, without a sidecar")
        data = pack("<8I", *HEADER_WORDS) + self.records
        if len(data) != USED_BYTES:
            raise ValueError("small resource header/sidecar allocation changed")
        return data.ljust(LOAD_BYTES, b"\0")

    @property
    def glyphs(self):
        """All fixed-ID 64-pixel glyphs; unsupported slots are blank export seeds."""
        return tuple(unpack2(self.raw16[i * 16:(i + 1) * 16]) for i in range(RECORD_COUNT))

    @property
    def native_map(self):
        return pack(f"<{NATIVE_COUNT}H", *range(NATIVE_COUNT))

    @property
    def rare_map(self):
        return pack(f"<{RARE_COUNT}H", *range(NATIVE_COUNT, NATIVE_COUNT + RARE_COUNT))

    def record(self, glyph_id):
        if not 0 <= glyph_id < RECORD_COUNT:
            raise ValueError("small glyph ID is outside its fixed resource")
        raw = self.records[glyph_id * RECORD_BYTES:(glyph_id + 1) * RECORD_BYTES]
        if raw[0] == FLAG_UNSUPPORTED:
            raise ValueError(f"small font does not support original native label {self.labels[glyph_id]!r}")
        return raw

    def glyph_index(self, raw):
        index = encoded_index(raw)
        self.record(index)  # Required UI/name inputs must never silently draw a blank.
        return index

    def label_index(self, label):
        if label not in self.label_ids:
            raise ValueError(f"small font has no glyph label {label!r}")
        index = self.label_ids[label]
        self.record(index)
        return index

    def fallback(self, texts):
        """Select literal command-text characters; IDs stay the full-bank IDs.

        Whole-glyph labels such as XIII can be requested with label_index instead.
        """
        if isinstance(texts, str):
            texts = (texts,)
        ids = tuple(sorted({self.label_index(character) for text in texts for character in text}))
        return Fallback(ids, b"".join(self.record(index) for index in ids), self.sidecar)


def _reference(project):
    base = project / "Pipeline" / "원본자료" / "소형글꼴-참고"
    for name, digest in REFERENCE_SHA256.items():
        if sha256((base / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"the copied small-font reference changed: {name}")
    pairs = re.findall(r"'([가-힣])'\s*=\s*([0-9A-F]{2})\s+([0-9A-F]{2})",
                       (base / "charmap.txt").read_text(encoding="utf-8-sig"))
    indices = {char: (int(lead, 16) << 8 | int(trail, 16)) - 0x3700
               for char, lead, trail in pairs}
    if list(indices) != ks_hangul():
        raise ValueError("the reference no longer contains the fixed KS2350 order")
    result = {}
    with Image.open(base / "font0_korean.png") as image:
        if image.mode != "P" or image.size != (256, 2608):
            raise ValueError("the copied Korean font's 16x16 cell layout changed")
        pixels = image.tobytes()
        for char, index in indices.items():
            if index != ((len(result) // 239) << 8) + len(result) % 239 + 1:
                raise ValueError("the Korean charmap's reserved bank gaps changed")
            x, y = index % 16 * 16, index // 16 * 16 + 4
            glyph = bytes(0 if value in (0, 3) else 1 if value == 1 else 15
                          for row in range(8) for value in pixels[(y + row) * image.width + x:
                                                                                (y + row) * image.width + x + 8])
            if with_shadow(foreground(glyph)) != glyph:
                raise ValueError(f"reference foreground/shadow no longer round-trips: {char}")
            result[char] = glyph
    return result


def build(project, stock_window, japanese_window, charset, current_window=None, font=None, glyph_overrides=None):
    project = Path(project)
    current_window = stock_window if current_window is None else current_window
    source = dialogue_source(project / "Pipeline")
    font = read_glyph_source(source) if font is None else font
    reading = legacy_codebook.large_reading(stock_window, japanese_window, font,
               project / "Pipeline" / "원본자료" / "한글패치-인코딩" / "ff7K(PS).tbl")
    codes = native_codes()
    if tuple(reading) != codes or len(codes) != NATIVE_COUNT:
        raise ValueError("the native 1302 slot order changed")
    if (len(charset.rare) != RARE_COUNT or
            sha256("".join(charset.rare).encode("utf-8")).hexdigest() != name_runtime.RARE_REPERTOIRE_SHA256):
        raise ValueError("saved name-v1 rare ordinals changed")
    for ordinal, char in enumerate(charset.rare):
        if charset.codes.get(char) != name_runtime.encode_rare(ordinal):
            raise ValueError("a saved name-v1 rare byte sequence changed")
    for char in ks_hangul():
        raw = charset.codes.get(char)
        if raw is None or (name_runtime.decode_rare(raw) is None and reading.get(raw) != char):
            raise ValueError("the native name-v1 encoding changed")

    original, original_palette = small_latin.atlas(stock_window)
    current, palette = small_latin.atlas(current_window)
    japanese, japanese_palette = small_latin.atlas(japanese_window)
    if original_palette != palette or palette != japanese_palette:
        raise ValueError("the native small-font palettes changed")
    glyphs, fast, origins = {}, {}, {}
    for raw, label in small_reading().items():
        if len(raw) != 1 or label == " " and raw[0] in (4, 0x2D, 0x44):
            continue
        value = raw[0]
        slot = value + 0x40 if value < 0x29 else value + 0x17 if value < 0x33 else value
        glyph = small_latin.tile(current, slot)
        if label in glyphs and glyphs[label] != glyph:
            raise ValueError(f"the same native small Unicode label has different pixels: {label}")
        glyphs[label], fast[label], origins[label] = glyph, slot, "native small"
    glyphs["J"] = small_latin.tile(current, small_latin.J_TILE)
    fast["J"], origins["J"] = small_latin.J_SENTINEL, "native restored J"
    glyphs["싸"] = small_latin.tile(current, 0x44)
    fast["싸"], origins["싸"] = 0x44, "native fight glyph"

    # Missing symbols use the actual original Japanese 8px atlas. These are
    # source labels, never an attempt to shrink the unrelated 12px glyphs.
    for slot, label in enumerate(normalCharsJP):
        if slot < 0x33 or not label.strip():
            continue
        for key in (label, normalize("NFKC", label)):
            if key not in glyphs:
                glyphs[key] = small_latin.tile(japanese, slot)
                origins[key] = "Japanese small"
    for label, slot in ((",", 0x3D), ("~", 0xD1)):
        glyphs[label], origins[label] = small_latin.tile(japanese, slot), "Japanese symbol"
    for label, existing in (("・", "·"), ("　", " ")):
        glyphs[label], fast[label], origins[label] = glyphs[existing], fast[existing], "native symbol alias"
    reference = _reference(project)
    for label, glyph in reference.items():
        if label not in glyphs:
            glyphs[label], origins[label] = glyph, "copied Emerald"

    labels = tuple(reading.values()) + tuple(charset.rare) + tuple(RESTORED_SYMBOLS.values()) + name_runtime.SCALAR_SYMBOLS
    for slot, symbol in RESTORED_SYMBOLS.items():
        glyphs[symbol] = small_latin.tile(japanese, slot)
        origins[symbol] = "Japanese name symbol"
    for label, edited in (glyph_overrides or {}).items():
        label = label.replace("ㆍ", "・")
        if label not in labels:
            raise ValueError(f"PNG glyph has no fixed native/name-v1 ID: {label!r}")
        edited = bytes(edited)
        pack2(edited)  # Validate dimensions and all three palette indices.
        if label in fast and edited != glyphs[label]:
            raise ValueError(f"native PNG glyph must also update its WINDOW tile: {label}")
        glyphs[label], origins[label] = edited, "edited PNG" if label not in fast else origins[label]
    sidecar = b""
    records, raw16, counts, unsupported = bytearray(), bytearray(), {}, []
    exception_ids = []
    for glyph_id, label in enumerate(labels):
        if label not in glyphs:
            record, bitmap, origin = bytes((FLAG_UNSUPPORTED,)) + bytes(16), bytes(16), "unsupported"
            unsupported.append({"id": glyph_id, "code": codes[glyph_id].hex().upper(), "label": label})
        else:
            glyph, origin = glyphs[label], origins[label]
            bitmap = pack2(glyph)
            if label in fast:
                record = bytes((FLAG_NATIVE,)) + pack("<H", fast[label]) + bytes(14)
            else:
                rows = foreground(glyph)
                if with_shadow(rows) == glyph:
                    record = bytes((FLAG_FOREGROUND,)) + rows + bytes(8)
                else:
                    record = bytes((FLAG_RAW16,)) + bitmap
                    exception_ids.append(glyph_id)
        records.extend(record)
        raw16.extend(bitmap)
        counts[origin] = counts.get(origin, 0) + 1
    if len(records) != RECORD_COUNT * RECORD_BYTES or len(raw16) != RECORD_COUNT * 16:
        raise ValueError("small resource record allocation changed")
    label_ids = {}
    for index, label in enumerate(labels):
        label_ids.setdefault(label, index)
    for char, raw in charset.codes.items():
        try:
            index = encoded_index(raw)
        except ValueError:
            continue
        if labels[index] == char:
            label_ids[char] = index
    label_ids["ㆍ"] = label_ids["・"]
    result = SmallResource(bytes(records), sidecar, bytes(raw16), labels, tuple(charset.rare), label_ids, {})
    for char in ks_hangul():
        result.glyph_index(charset.codes[char])
    result.metadata.update({"record_count": RECORD_COUNT, "record_bytes": RECORD_BYTES, "version": VERSION,
        "header_words": HEADER_WORDS, "records_offset": RECORDS_OFFSET, "sidecar_offset": SIDECAR_OFFSET,
        "sidecar_labels": [], "sidecar_bytes": len(sidecar), "used_bytes": USED_BYTES,
        "load_bytes": LOAD_BYTES, "native_slots": NATIVE_COUNT, "name_v1_rare_slots": RARE_COUNT,
        "rare_repertoire_sha256": name_runtime.RARE_REPERTOIRE_SHA256, "name_v1_renumbered": False,
        "record_flag_counts": {str(flag): sum(records[i] == flag for i in range(0, len(records), RECORD_BYTES)) for flag in range(4)},
        "sources": counts, "unsupported_native": unsupported, "exception_glyph_ids": exception_ids,
        "native_marker_j_requires_existing_single_patch": "J" in fast,
        "reference_shadow_roundtrips": len(reference), "raw16_candidate_bytes": len(raw16),
        "raw_data_sha256": sha256(result.raw_data).hexdigest(),
        "copied_reference_sha256": dict(REFERENCE_SHA256)})
    result.metadata.update(records_lzss_bytes=len(lzss.compress(records)), raw16_lzss_bytes=len(lzss.compress(raw16)))
    return result
