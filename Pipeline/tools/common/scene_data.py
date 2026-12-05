from dataclasses import dataclass
from struct import pack_into, unpack_from
from zlib import compressobj, decompressobj


# International uses the later format described by FF7Tools and ff7-decomp's SceneContainer.
BLOCK_SIZE = 0x2000
SCENE_SIZE = 0x1E80
TABLE_SIZE = 0x40
JUMPS = (0x70, 0x71, 0x72)
MESSAGE = 0x93


def archive(data):
    if not data or len(data) % BLOCK_SIZE:
        raise ValueError("SCENE.BIN contains an incomplete block")
    groups, packed, scenes = [], [], []
    for at in range(0, len(data), BLOCK_SIZE):
        block = data[at:at + BLOCK_SIZE]
        offsets = unpack_from("<16I", block)
        starts = [value * 4 for value in offsets if value != 0xFFFFFFFF]
        if (not starts or starts[0] != TABLE_SIZE or starts != sorted(set(starts))
                or starts[-1] >= BLOCK_SIZE or offsets[len(starts):] != (0xFFFFFFFF,) * (16 - len(starts))):
            raise ValueError(f"invalid scene offsets in block {at // BLOCK_SIZE}")
        groups.append(len(starts))
        for start, end in zip(starts, starts[1:] + [BLOCK_SIZE], strict=True):
            decoder = decompressobj(wbits=31)
            scene = decoder.decompress(block[start:end], SCENE_SIZE + 1)
            if not decoder.eof or len(scene) != SCENE_SIZE or decoder.unused_data.strip(b"\xFF"):
                raise ValueError(f"invalid gzip data in scene {len(scenes)}")
            packed.append(block[start:end - len(decoder.unused_data)])
            scenes.append(scene)
    if len(scenes) != 256:
        raise ValueError(f"expected 256 scenes, found {len(scenes)}")
    return groups, packed, scenes


def block_starts(groups):
    if len(groups) > 64:
        raise ValueError("the scene index does not fit in KERNEL.BIN")
    offsets = bytearray()
    index = 0
    for count in groups:
        offsets.append(index)
        index += count
    return bytes(offsets).ljust(64, b"\xFF")


def rebuild(stock, original, changes):
    groups, packed, scenes = original
    streams = list(packed)
    for index, data in changes.items():
        encoder = compressobj(level=9, wbits=31)
        streams[index] = encoder.compress(data) + encoder.flush()
    aligned = [data + b"\xFF" * (-len(data) % 4) for data in streams]
    first = 0
    for count in groups:
        if sum(map(len, aligned[first:first + count])) + TABLE_SIZE > BLOCK_SIZE:
            break
        first += count
    else:
        return write_blocks(stock, aligned, groups, groups, changes, scenes)

    # Rebalance contiguous groups only when an edited group runs out of space.
    sizes = []
    used, count = TABLE_SIZE, 0
    for data in aligned:
        if len(data) + TABLE_SIZE > BLOCK_SIZE:
            raise ValueError("a compressed scene cannot fit in a CD block")
        if count == 16 or used + len(data) > BLOCK_SIZE:
            sizes.append(count)
            used, count = TABLE_SIZE, 0
        used += len(data)
        count += 1
    sizes.append(count)
    if len(sizes) > len(groups):
        raise ValueError("the edited scenes exceed the original SCENE.BIN allocation")
    while len(sizes) < len(groups):
        index = max(range(len(sizes)), key=sizes.__getitem__)
        sizes[index:index + 1] = [sizes[index] - 1, 1]
    return write_blocks(stock, aligned, sizes, groups, changes, scenes)


def write_blocks(stock, aligned, groups, previous, changes, scenes):
    output = bytearray()
    start = 0
    for block_number, count in enumerate(groups):
        end = start + count
        if groups == previous and changes.keys().isdisjoint(range(start, end)):
            at = block_number * BLOCK_SIZE
            output.extend(stock[at:at + BLOCK_SIZE])
        else:
            block = bytearray(b"\xFF" * TABLE_SIZE)
            for i, data in enumerate(aligned[start:end]):
                pack_into("<I", block, i * 4, len(block) // 4)
                block.extend(data)
            output.extend(block.ljust(BLOCK_SIZE, b"\xFF"))
        start = end
    actual_groups, _, actual_scenes = archive(output)
    if (len(output) != len(stock) or actual_groups != groups
            or actual_scenes != [changes.get(i, scene) for i, scene in enumerate(scenes)]):
        raise ValueError("the rebuilt battle scenes did not round-trip")
    return bytes(output), block_starts(groups)


def text_end(data, start, end, message=False):
    at = start
    while at < end:
        byte = data[at]
        if byte == 0xFF:
            return at
        if 0xEA <= byte <= 0xF1:
            at += 3
        elif not message and (byte == 0xF8 or 0xFA <= byte <= 0xFE):
            at += 2
        else:
            at += 1
    raise ValueError("unterminated battle text")


def instructions(data, start, limit):
    result = {}
    at = start
    while at < limit:
        op = data[at]
        if op == 0xFF and not data[at:limit].strip(b"\xFF"):
            break
        if op == MESSAGE:
            end = text_end(data, at + 1, limit, message=True) + 1
        elif op == 0xA0:
            end = data.index(0, at + 2, limit) + 1
        elif op >> 4 in (0, 1) or op in JUMPS:
            end = at + 3
        elif 0x60 <= op <= 0x62:
            end = at + op - 0x60 + 2
        else:
            end = at + 1
        if end > limit:
            raise ValueError("truncated battle AI instruction")
        result[at] = data[at:end]
        at = end
    return result


@dataclass(frozen=True)
class Script:
    entries: tuple
    start: int
    body: dict

    def signature(self, ignore_noops=False):
        indexes = {}
        index = 0
        for offset, code in self.body.items():
            indexes[offset - self.start] = index
            index += not (ignore_noops and code == b"\xFF")
        return tuple(
            (code[0], indexes.get(int.from_bytes(code[1:], "little"), -1)) if code[0] in JUMPS
            else (MESSAGE,) if code[0] == MESSAGE else code for code in self.body.values()
            if not ignore_noops or code != b"\xFF"
        )


def script_bank(data, actor_count):
    actor_entries = {}
    actors = unpack_from(f"<{actor_count}H", data)
    for actor, at in enumerate(actors):
        if at != 0xFFFF:
            if not actor_count * 2 <= at <= len(data) - 32 or at % 2:
                raise ValueError("invalid battle AI table offset")
            actor_entries.setdefault(at, []).append(actor)
    scripts, pointers = [], []
    tables = sorted(actor_entries)
    for at, upper in zip(tables, tables[1:] + [len(data)]):
        entries = {}
        for slot, relative in enumerate(unpack_from("<16H", data, at)):
            if relative == 0xFFFF:
                continue
            start = at + relative
            if not at + 32 <= start < upper:
                raise ValueError("invalid battle AI script offset")
            entries.setdefault(start, []).extend((actor, slot) for actor in actor_entries[at])
            pointers.append((at + slot * 2, at, start))
        starts = sorted(entries)
        for start, limit in zip(starts, starts[1:] + [upper]):
            scripts.append(Script(tuple(entries[start]), start, instructions(data, start, limit)))
    pointers.extend((actor * 2, 0, at) for at, aliases in actor_entries.items() for actor in aliases)
    return scripts, pointers


def edit_script(script, messages):
    offsets, parts = {}, []
    at = 0
    for offset, code in script.body.items():
        offsets[offset - script.start] = at
        part = b"\x93" + messages[offset] + b"\xFF" if offset in messages else code
        parts.append(part)
        at += len(part)
    for i, code in enumerate(parts):
        if code[0] in JUMPS:
            destination = int.from_bytes(code[1:], "little")
            if destination not in offsets:
                raise ValueError("a battle AI jump does not target an instruction boundary")
            parts[i] = code[:1] + offsets[destination].to_bytes(2, "little")
    end = next(reversed(script.body)) + len(next(reversed(script.body.values())))
    extra_pad = (at - (end - script.start)) % 2
    return end, b"".join(parts) + b"\xFF" * extra_pad


def edit_bank(data, actor_count, messages):
    scripts, pointers = script_bank(data, actor_count)
    output = bytearray()
    cursor = 0
    shifts = []
    for script in scripts:
        overrides = {at: messages[at] for at in script.body if at in messages}
        if not overrides:
            continue
        end, code = edit_script(script, overrides)
        output.extend(data[cursor:script.start])
        output.extend(code)
        cursor = end
        shifts.append((end, len(code) - (end - script.start)))
    output.extend(data[cursor:])
    if len(output) > len(data) and output[len(data):].strip(b"\xFF"):
        raise ValueError("the edited battle script exceeds its original bank")
    output = output[:len(data)].ljust(len(data), b"\xFF")

    def relocated(at):
        return at + sum(delta for end, delta in shifts if end <= at)

    for pointer, base, target in pointers:
        pack_into("<H", output, relocated(pointer), relocated(target) - relocated(base))
    result, _ = script_bank(output, actor_count)
    if [(s.entries, s.signature()) for s in result] != [(s.entries, s.signature()) for s in scripts]:
        raise ValueError("the edited battle AI branch targets did not round-trip")
    return bytes(output)
