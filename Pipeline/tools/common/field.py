from struct import pack, unpack_from

from . import lzss


class FieldCapacityError(ValueError):
    pass


def field_text(data):
    packed, = unpack_from("<I", data)
    field = lzss.decompress(data[4:4 + packed])
    base, next_section = unpack_from("<2I", field)
    event_end = 28 + next_section - base
    version, actors, _, start, extras = unpack_from("<HBBHH", field, 28)
    if version != 0x0502 or not 28 < 28 + start < event_end <= len(field):
        raise ValueError("unexpected field event header")
    extra_offsets = unpack_from(f"<{extras}I", field, 28 + 32 + actors * 8)
    end = min((28 + offset for offset in extra_offsets), default=event_end)
    start += 28
    first, = unpack_from("<H", field, start + 2)
    count = first // 2 - 1
    offsets = unpack_from(f"<{count}H", field, start + 2)
    return field, [slice(start + off, field.index(0xFF, start + off, end)) for off in offsets]


def pack_field(data, field, name, capacity=None, *, allow_overflow=False):
    packed = lzss.compress(field)
    if capacity is not None and 4 + len(packed) > capacity:
        packed = lzss.compress_compact(field)
    encoded = pack("<I", len(packed)) + packed
    if not allow_overflow and len(encoded) > (len(data) if capacity is None else capacity):
        raise FieldCapacityError(f"{name}: data exceeds the original file allocation")
    return encoded.ljust(len(data), b"\0")


def edit_text(data, field, slots, edits, name):
    expected = [bytes(field[slot]) for slot in slots]
    for index, replacement in edits.items():
        if len(replacement) > len(expected[index]):
            raise ValueError(f"{name}: string {index} exceeds its slot")
        field[slots[index]] = replacement.ljust(len(expected[index]), b"\xff")
        expected[index] = replacement
    encoded = pack_field(data, field, name)
    restored, restored_slots = field_text(encoded)
    if restored != field or [restored[slot] for slot in restored_slots] != expected:
        raise ValueError(f"{name}: field round trip did not match")
    return encoded
