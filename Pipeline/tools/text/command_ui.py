"""Approved command labels and byte-preserving native table conversion."""
import gzip
import re
from hashlib import sha256
from pathlib import Path
from struct import pack_into, unpack_from

from common.disc import Disc, image_path
from text import kernel
from font.small_font_codebook import decode_small

JAPANESE_COMMAND_SHA256 = 'bed206082b1d55c955bddd87f0d754e96c3d0514fd66d3806c33c4bf3c53083b'
KOREAN_COMMAND_SHA256 = '60750923794510cce71750981d1a877761cb2c2dd2130e2200a7724025407322'
COMMAND_BYTES = 198


def _source(project, number):
    result = []
    for folder in ("OriginalROM-JP", "OriginalROM"):
        with image_path(Path(project) / folder, number).open("rb") as stream:
            result.append(kernel.archive(Disc(stream).file("INIT", "KERNEL.BIN")[1])[17].data)
    _verify_sources(*result)
    return result


def _verify_sources(japanese, korean):
    if (sha256(japanese).hexdigest() != JAPANESE_COMMAND_SHA256
            or sha256(korean).hexdigest() != KOREAN_COMMAND_SHA256 or len(korean) != COMMAND_BYTES):
        raise ValueError("the immutable32-command source table differs")
    for data in (japanese, korean):
        if len(kernel.strings(data, 32, True)) != 32:
            raise ValueError("the original command pointer table differs")


def command_texts(project):
    """Return the same32 guarded labels on all discs; no review-document dependency."""
    path = Path(project) / "Pipeline/편집할 파일/INIT/KERNEL.BIN.json"
    plans = kernel.load_manifest(path)
    outputs = []
    for number in (1, 2, 3):
        japanese, korean = _source(project, number)
        jp, ko = (kernel.strings(data, 32, True) for data in (japanese, korean))
        words = [decode_small(entry.raw, strict=True) for entry in ko]
        edits = plans.get(number, {}).get("command", {})
        required = {index for index, entry in enumerate(ko) if entry.raw}
        if set(edits) != required:
            raise ValueError("register every approved nonempty command label before building")
        for index, (expected_jp, expected_ko, text) in edits.items():
            if (jp[index].raw, ko[index].raw) != (expected_jp, expected_ko):
                raise ValueError(f"command #{index}: Japanese/Korean source guard differs")
            words[index] = text
        outputs.append(tuple(words))
    if len(set(outputs)) != 1:
        raise ValueError("shared command fallback requires identical approved labels on all3discs")
    return outputs[0]


def command_current_encoding(japanese, korean, texts, codes):
    """Return a198-byte FF-only pointer table: no dictionary/F9 decoding is involved."""
    _verify_sources(japanese, korean)
    if len(texts) != 32 or any(not isinstance(text, str) for text in texts):
        raise ValueError("provide exactly32 command strings")
    jp, ko = (kernel.strings(data, 32, True) for data in (japanese, korean))
    changes = {}
    for index, text in enumerate(texts):
        if bool(text) != bool(ko[index].raw) or (text and not text.strip()):
            raise ValueError(f"command #{index}: preserve original empty command slots")
        if any(ord(character) < 32 or character in "{}" for character in text):
            raise ValueError("command labels contain literal visible characters only")
        original = kernel.original_text(jp[index])
        expected_latin = re.findall(r"[A-Za-z]+", original or "")
        found = iter(re.findall(r"[A-Za-z]+", text))
        if any(not any(word == expected for word in found) for expected in expected_latin):
            raise ValueError(f"command #{index}: preserve original Latin text")
        try:
            raw = b"".join(codes[character] for character in text)
        except KeyError as error:
            raise ValueError(f"command #{index}: no current glyph for U+{ord(error.args[0]):04X}") from error
        if b"\xF9" in raw or b"\xFF" in raw:
            raise ValueError("raw command labels cannot contain dictionary or terminator bytes")
        changes[index] = raw
    result = kernel.compact_strings(COMMAND_BYTES, ko, changes, small=True)
    if len(result) != COMMAND_BYTES:
        raise ValueError("command conversion changed its native raw block size")
    actual = kernel.strings(result, 32, True)
    if any(entry.raw != changes[index] or not entry.terminated for index, entry in enumerate(actual)):
        raise ValueError("command current-codec conversion did not round-trip")
    return result


MENU_DRAW_CALLS = {"EQIPMENU.MNU": (0x2E9C,), "STATMENU.MNU": (0x1304,)}
BATTLE_DRAW_CALLS = (0x800DD7C0, 0x800DD7EC, 0x800E33C4, 0x800E3DDC)
LIMIT_GETTER_CALL = 0x800E3314
LIMIT_LOOP = (0x800E331C, 0x800E3384)
LIMIT_LOOP_SHA256 = 'ae5baeef0e75a5db70f23fd88a65301be54871a4af6d71769ce9cde6863d995d'


def native_limit_text(texts):
    """The original rainbow loop is exactly4 native8 cells and does not test FF."""
    raw = bytes.fromhex("88 7E 66 3F")
    if len(texts) != 32 or texts[20] != decode_small(raw, strict=True):
        raise ValueError("the native4-cell limit label differs from the approved command20")
    return raw + b"\xFF"


def patch_asset(asset, data, small_draw, native_limit_getter=None):
    """Patch audited name consumers only; original12px command consumers remain12px."""
    key = Path(str(asset)).name.upper()
    if key not in MENU_DRAW_CALLS and key != "BATTLE.X":
        return data, {"asset": key, "changed_calls": []}
    if not isinstance(small_draw, int) or small_draw & 3:
        raise ValueError("the current small renderer is not ready")
    compressed = key == "BATTLE.X"
    if compressed:
        if data[8:11] != b"\x1F\x8B\x08":
            raise ValueError("BATTLE.X requires its original8-byte gzip header")
        raw = gzip.decompress(data[8:])
        if len(raw) != unpack_from("<I", data)[0]:
            raise ValueError("BATTLE.X raw size differs from its header")
        base = 0x800A0000
        start, end = (at - base for at in LIMIT_LOOP)
        if sha256(raw[start:end]).hexdigest() != LIMIT_LOOP_SHA256:
            raise ValueError("the original rainbow single-cell loop changed")
        if not isinstance(native_limit_getter, int) or native_limit_getter & 3:
            raise ValueError("the original4-cell limit-label getter is not ready")
        # Exact original enum5/index20/A2=8 setup; only its JAL may differ.
        at = LIMIT_GETTER_CALL - base
        if unpack_from("<II", raw, at - 8) != (0x34040005, 0x34050014) or unpack_from("<I", raw, at + 4)[0] != 0x34060008:
            raise ValueError("the special command20 getter arguments changed")
        calls = [(at - base, 0x80027300, small_draw) for at in BATTLE_DRAW_CALLS]
        calls.append((LIMIT_GETTER_CALL - base, 0x80015224, native_limit_getter))
    else:
        raw, base = data, 0x801D0000
        calls = [(at, 0x80027300, small_draw) for at in MENU_DRAW_CALLS[key]]
    result = bytearray(raw)
    changed = []
    for at, original, target in calls:
        old, new = (0x0C000000 | (address >> 2 & 0x03FFFFFF) for address in (original, target))
        current = unpack_from("<I", result, at)[0]
        if current not in (old, new):
            raise ValueError(f"{key}: command consumer changed at {base + at:08X}")
        if current != new:
            pack_into("<I", result, at, new)
            changed.append(base + at)
    if compressed:
        if bytes(result[start:end]) != raw[start:end]:
            raise ValueError("command patch changed the rainbow loop")
        encoded = gzip.compress(bytes(result), compresslevel=9, mtime=0)
        if len(encoded) > len(data) - 8:
            raise ValueError("command patch exceeds the original BATTLE.X allocation")
        output = data[:8] + encoded + bytes(len(data) - 8 - len(encoded))
        if gzip.decompress(output[8:]) != result:
            raise ValueError("BATTLE.X command patch failed its gzip round-trip")
    else:
        output = bytes(result)
    return output, {"asset": key, "changed_calls": changed,
                    "current_small_command_calls": [base + at for at, old, _ in calls if old == 0x80027300],
                    "special_native_limit_getter": LIMIT_GETTER_CALL if compressed else None,
                    "rainbow_loop_unchanged": compressed, "file_size_preserved": len(output) == len(data),
                    "original_large_command_consumers_preserved": True}
