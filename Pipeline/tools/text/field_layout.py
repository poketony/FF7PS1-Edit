"""Measure active editor text against native FIELD window definitions."""
from collections import defaultdict
from struct import error, unpack_from
from text import review
from text.ff7tools import field as script


def request_preserves_slot(event, graph, offset, slot):
    """Trace past a request only when nested actors cannot resize this slot."""
    code = event.scriptCode
    # Follow actor entries, not caller fallthrough, for the initial request.
    def target(at):
        actor = code[at + 1]
        if actor >= len(event.actorScripts):
            return None
        return event.actorScripts[actor][code[at + 2] & 31]

    seen = set()
    pending = [target(offset)]
    while pending:
        address = pending.pop()
        if address in seen:
            continue
        if address not in graph:
            return False
        seen.add(address)
        block = graph[address]
        pending.extend(block.succ)
        for at in block.instructions:
            op = code[at]
            if op in (1, 2, 3):
                pending.append(target(at))
            elif op in WINDOW_STATE_BARRIERS - {0x4A} or op in (7, 8, 9):
                return False
            elif op in (script.Op.WSIZE, script.Op.WSIZW, script.Op.WREST, 0x55) and code[at + 1] == slot:
                return False
    return True


def window_definitions(layout, event, graph, observers=(), *, causes=None, audit=False):
    """Trace sizes within each script. A request can change the window state."""
    refs = [ref for group in layout.references.values() for ref in group if ref["opcode"] in ("mes", "ask")]
    refs.extend(observers)
    result = {}
    code, base = event.scriptCode, event.scriptBaseAddress
    # MENU2 (0x800CBE28) only toggles the menu button. Keep the stricter
    # editing boundary when deciding whether an operand may be rewritten.
    barriers = WINDOW_STATE_BARRIERS - {0x4A} if audit else WINDOW_STATE_BARRIERS
    predecessors = {address: set() for address in graph}
    owners = {}
    for address, block in graph.items():
        for offset in block.instructions:
            owners[offset + base + 28] = address
        for successor in block.succ:
            predecessors.setdefault(successor, set()).add(address)
    for ref in refs:
        message = 28 + int(ref["script_offset"], 16)
        found, unknown, seen = {}, False, set()
        stack = [(owners[message], message - 28 - base)]
        while stack:
            address, before = stack.pop()
            if (address, before) in seen:
                continue
            seen.add((address, before))
            block = graph[address]
            resolved = False
            for offset in reversed(block.instructions):
                if offset >= before:
                    continue
                if code[offset] in (script.Op.WSIZE, script.Op.WSIZW, script.Op.WREST) and code[offset + 1] == ref["window"]:
                    if code[offset] == script.Op.WREST:
                        # FieldWindowReset at 0x800CD448 supplies a size, not
                        # editable WSIZE operands. Never write into WREST.
                        slot = ref["window"]
                        reset = (8, 8 if slot == 1 else 149, 304, 73)
                        found[offset + base + 28] = reset if audit and 0 <= slot < 4 else None
                        if causes is not None:
                            causes[message].add("창 초기화 WREST")
                    else:
                        raw_at = offset + base + 28
                        found[raw_at] = unpack_from("<4h", layout.raw, raw_at + 2)
                    resolved = True
                    break
                if (code[offset] in (1, 2, 3)
                        and request_preserves_slot(event, graph, offset, ref["window"])):
                    continue
                if code[offset] in barriers or (audit and code[offset] == 0x55 and code[offset + 1] == ref["window"]):
                    if causes is not None:
                        causes[message].add("다른 처리 호출 " + script.opcodes[code[offset]][0].upper())
                    unknown = True
                    resolved = True
                    break
            if not resolved:
                if address in event.scriptEntryAddresses or not predecessors[address]:
                    unknown = True
                    if causes is not None:
                        causes[message].add("스크립트 진입 전 설정" if address in event.scriptEntryAddresses else "선행 경로 없음")
                for previous in predecessors[address]:
                    stack.append((previous, len(code)))
        result[message] = (sorted(found.items()), unknown or not found)
    return result

# Actor requests and field-to-module transitions can hide writes to window state.
WINDOW_STATE_BARRIERS = {0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x0E, 0x20, 0x21, 0x49, 0x4A, 0x60, 0x70}
MAX_WINDOW = (304, 217)
ROW_HEIGHT = 16
BODY_MARGIN = 16
# The Japanese renderer starts each row at x=8 and wraps past window width - 3.
WRAP_MARGIN = 11
REVIEW_MARGIN = 20  # 8px left inset and 12px breathing room on the right.
FRAME_HEIGHT = 9
STYLE_WIDTH_ONLY = "특수 표시·닫힘 설정이 있는 창은 가로만 조정"


def script_graph(layout):
    event = script.EventSection(layout.raw[28:28 + layout.pointers[1] - layout.pointers[0]])
    return event, script.buildCFG(event.scriptCode, event.scriptBaseAddress, event.scriptEntryAddresses)


def numeric_display_calls(graph, code, base):
    """Follow locally set number/clock modes across branches of a script."""
    modes = defaultdict(set)
    pending = set(graph)
    result = set()
    while pending:
        address = pending.pop()
        enabled = modes[address].copy()
        block = graph[address]
        for offset in block.instructions:
            opcode = code[offset]
            if opcode == 0x36 and code[offset + 2]:
                enabled.add(code[offset + 1])
            elif opcode in (0x36, script.Op.WREST):
                enabled.discard(code[offset + 1])
            elif opcode in (script.Op.MES, script.Op.ASK):
                slot = code[offset + (2 if opcode == script.Op.ASK else 1)]
                if slot in enabled:
                    result.add(base + offset)
        for successor in block.succ:
            if successor in graph and not enabled <= modes[successor]:
                modes[successor].update(enabled)
                pending.add(successor)
    return result


def window_usage(layout, *, include_choices=False, editable=None, horizontal=None, linked=None):
    """Return safe size groups and window notes by script-call offset."""
    calls = [(index, ref) for index, refs in layout.references.items() for ref in refs
             if ref["opcode"] in ("mes", "ask")]
    if not calls:
        return {}, {}

    try:
        event, graph = script_graph(layout)
        code, base = event.scriptCode, event.scriptBaseAddress + 28
        offsets = {offset for block in graph.values() for offset in block.instructions}
        observers = [{"script_offset": hex(base + offset - 28), "window": code[offset + 1],
                      "opcode": script.opcodes[code[offset]][0]}
                     for offset in offsets if code[offset] in (0x51, 0x55)
                     or horizontal is not None and (code[offset] == 0x37
                         or code[offset] == 0x36 and code[offset + 2])]
        # WMOVE/WROW and actual number/clock commands can consume a size.
        definitions = window_definitions(layout, event, graph, observers)
    except (AssertionError, IndexError, KeyError, ValueError, error):
        return {}, {28 + int(ref["script_offset"], 16):
                    "선택지" if ref["opcode"] == "ask" and not include_choices
                    else "창 설정 확인 불가" for _, ref in calls}

    if editable is not None:
        editable.update(editable_windows(layout, definitions))

    # A custom mode can be inherited even when another script defines the size.
    numeric = {code[offset + 1] for offset in offsets if code[offset] == 0x36 and code[offset + 2]}
    styled = {code[offset + 1] for offset in offsets
              if code[offset] == 0x52 and any(code[offset + 2:offset + 4])}
    direct_numbers = set()
    if numeric:
        for block in graph.values():
            enabled = set()
            for offset in block.instructions:
                opcode = code[offset]
                if opcode == 0x36 and code[offset + 2]:
                    enabled.add(code[offset + 1])
                elif opcode in (0x36, script.Op.WREST):
                    enabled.discard(code[offset + 1])
                elif opcode in WINDOW_STATE_BARRIERS:
                    enabled.clear()
                elif opcode == script.Op.MES and code[offset + 1] in enabled:
                    direct_numbers.add(base + offset)

    inherited = set()
    blocked = defaultdict(set)
    users = defaultdict(list)
    reasons = {}
    width_users = defaultdict(list)
    width_blocked = set()
    unsafe_calls = set()
    numeric_calls = (numeric_display_calls(graph, code, base)
                     if horizontal is not None and numeric else set())
    for index, ref in calls + [(None, ref) for ref in observers]:
        at = 28 + int(ref["script_offset"], 16)
        windows, unknown = definitions[at]
        window = ref["window"]
        tokens = layout.strings[index] if index is not None and index < len(layout.strings) else None
        if horizontal is not None and 0 <= window < 4:
            reachable = [address for address, geometry in windows if geometry is not None]
            unsafe = (ref["opcode"] not in ("mes", "ask") or at in numeric_calls or not tokens
                      or (b"\xfe\xe0", False) in tokens)
            if unsafe:
                unsafe_calls.add(at)
                width_blocked.update(reachable)
            else:
                for address in reachable:
                    width_users[address].append((at, index))
        shared_reason = None
        if ref["opcode"] == "ask" and not include_choices:
            reasons[at] = "선택지"
            shared_reason = "선택지와 창 설정 공유"
        elif ref["opcode"] in ("wmove", "wrow"):
            shared_reason = "창 이동·행 수 설정과 공유"
        elif tokens is not None and (b"\xfe\xe0", False) in tokens:
            reasons[at] = "스크롤 제어"
            shared_reason = "스크롤 대사와 창 설정 공유"

        if not 0 <= window < 4 or unknown:
            inherited.add(window)
            reasons.setdefault(at, "창 설정 확인 불가")
            continue
        sizes = [address for address, geometry in windows if geometry is not None]
        if not sizes:
            reasons.setdefault(at, "기본 창 크기 사용")
            continue
        if len(windows) != 1 or shared_reason or tokens is None:
            reasons.setdefault(at, "창 설정 확인 불가")
            for address in sizes:
                blocked[address].add(shared_reason or "분기에 따라 공유되는 창 설정")
            continue
        users[(window, sizes[0])].append((at, index))

    unsafe_slots = numeric | inherited
    if not include_choices:
        unsafe_slots |= styled
    groups = {}
    for (window, address), uses in users.items():
        for at, _ in uses:
            if at in direct_numbers:
                reasons[at] = "숫자/시계 표시"
            elif window in numeric:
                reasons[at] = "숫자/시계 설정 상속 가능"
            elif window in inherited:
                reasons[at] = "창 설정 상속 확인 불가"
            elif address in blocked:
                reasons[at] = " · ".join(sorted(blocked[address]))
            elif window in styled:
                reasons[at] = STYLE_WIDTH_ONLY if include_choices else "특수 표시·닫힘 설정 상속 가능"
        if window not in unsafe_slots and address not in blocked:
            groups[address] = uses
    for at in direct_numbers:
        if at in reasons and reasons[at] in ("창 설정 확인 불가", "기본 창 크기 사용"):
            reasons[at] = "숫자/시계 표시"
    if horizontal is not None:
        for address, (consumers, _) in (linked or {}).items():
            if any(at in unsafe_calls for at, _ in consumers):
                width_blocked.add(address)
            else:
                width_users[address].extend(consumers)
        horizontal.update((address, uses) for address, uses in width_users.items()
                          if address not in width_blocked)
    return groups, reasons


def ordinary_windows(layout, changed):
    """Group only MES calls whose shared size operands are safe to change."""
    if not any(ref["opcode"] == "mes" for index in changed for ref in layout.references.get(index, ())):
        return {}
    groups, _ = window_usage(layout)
    return {address: uses for address, uses in groups.items() if any(index in changed for _, index in uses)}


# Cross-actor WSIZE consumers in the International scripts. Offsets are relative
# to the event section, like script_offset. Store the links, never the translation
# or its pixel width. Each tuple is slot, setters, (MES offset, text ID), allow height.
INHERITED_WINDOWS = {
    "MDS5_3.DAT": (
        (0, (0x39A,), ((0x29B, 3),), False),
        (0, (0x337,), ((0x2BA, 3),), False),
    ),
    "MDS5_4.DAT": ((0, (0x6A4,), ((0x6C9, 6),), True),),
    "MDS5_DK.DAT": ((1, (0x32C,), ((0x355, 5), (0x41C, 3)), False),),
    "UJUNON2.DAT": ((0, (0xB76,), ((0xD51, 29),), True),),
    # Actor 4 positions four simultaneous windows using five animation poses.
    "ONNA_52.DAT": (
        (0, (0x74A, 0x75C, 0x76E, 0x780, 0x78C), ((0x6E6, 48), (0x70B, 49)), False),
        (1, (0x7A0, 0x7B2, 0x7C4, 0x7D6, 0x7E2), ((0x6EF, 48), (0x714, 49)), False),
        (2, (0x7F3, 0x805, 0x817, 0x829, 0x835), ((0x6F8, 48), (0x71D, 49)), False),
        (3, (0x846, 0x858, 0x86A, 0x87C, 0x888), ((0x701, 48), (0x726, 49)), False),
    ),
    # At 0xC01 actor 6 script 5 completes before variable 5:3 becomes 2.
    # Actor 11 script 5 then uses slot 2. Other branches use different setters.
    "COLNE_6.DAT": ((2, (0x814,), ((0xE14, 26),), False),),
    "ASTAGE_A.DAT": ((2, (0x6A7,), ((0x6EE, 9),), False),),
    "CHRIN_2.DAT": ((1, (0xC2F,), ((0xC86, 16),), False),),
    # The later sequence runs 11:13 -> 12:14 -> 13:12 after the choice.
    "MDS7PB_2.DAT": (
        (3, (0x1081,), ((0x10CA, 21),), False),
        (3, (0xCF0,), ((0x1178, 30),), True),
    ),
}


def inherited_windows(layout, name):
    """Use only instruction boundaries and matching slot/message identities."""
    links = INHERITED_WINDOWS.get(name)
    if not links or layout.warning:
        return
    event, graph = script_graph(layout)
    starts = {event.scriptBaseAddress + i for b in graph.values() for i in b.instructions}
    for slot, setters, calls, grow_height in links:
        if not all(off in starts and layout.raw[off + 28:off + 30] == bytes((script.Op.WSIZE, slot))
                   for off in setters):
            raise ValueError(f"{name}: 상속 대사창 설정 위치가 바뀌었습니다.")
        for off, index in calls:
            if off not in starts or layout.raw[off + 28:off + 31] != bytes((script.Op.MES, slot, index)):
                raise ValueError(f"{name} #{index}: 상속 대사창 호출 위치가 바뀌었습니다.")
        yield tuple(off + 28 for off in setters), [(off + 28, i) for off, i in calls], grow_height


def ordinary_geometry(layout, address):
    x, y, width, height = unpack_from("<4h", layout.raw, address + 2)
    # FieldDialogSetSize clamps negative x to 8 before its right-edge check.
    if -width < x < 320 and 0 <= y < 240 and 0 < width <= 312 and 0 < height <= MAX_WINDOW[1]:
        return width, height
    return None


def encoded_extent(tokens, advances, added, align_quotes):
    """Measure actual encoded lines/pages without changing the string or controls."""
    if align_quotes:
        from text.line_layout import continuation_spaces
        indents = dict(continuation_spaces(tokens, add_missing=True, glyphs=added))
    else:
        indents = {}
    # Substitution values are not known at build time. Reserve full native
    # glyph cells for a legacy six-glyph name or each byte of a STR slice.
    cell = max(13, max(advances.values()))
    used = widest = 0
    rows = most_rows = 1
    fixed = False
    for position, (raw, glyph) in enumerate(tokens):
        if position in indents:
            used += advances[b"\x3f"]
            if indents[position]:
                continue
        if raw == b"\xe7":
            widest = max(widest, used)
            used = 0
            rows += 1
            most_rows = max(most_rows, rows)
        elif raw == b"\xe8":
            widest = max(widest, used)
            used = 0
            rows = 1
        elif raw == b"\xfe\xe9":
            fixed = not fixed
        elif glyph:
            if raw not in advances:
                return None
            used += 13 if fixed else advances[raw]
        elif 0xEA <= raw[0] <= 0xF5:
            used += 6 * cell
        elif 0xF6 <= raw[0] <= 0xF9:
            used += 16
        elif raw.startswith(b"\xfe\xe2"):
            used += int.from_bytes(raw[4:6], "little") * cell
        elif raw in (b"\xfe\xde", b"\xfe\xe1"):
            # u16 decimal, divisor 10000. The JP overlay's digit table at
            # 0x800D63A8 uses 33..3C. RNUM may also emit padding.
            widest_digit = max(advances.get(bytes([i]), cell) for i in range(0x33, 0x3D))
            if raw == b"\xfe\xe1":
                widest_digit = max(widest_digit, advances.get(b"\x00", cell))
            used += 5 * (13 if fixed else widest_digit)
        elif raw == b"\xfe\xdf":
            used += 4 * cell  # u16, hexadecimal starts at 0x1000 (0x800CFEFC).
        elif not (raw.startswith(b"\xfe\xdd") or raw[0] == 0xFE and 0xD2 <= raw[1] <= 0xDC):
            return None
    return max(widest, used) + BODY_MARGIN, most_rows * ROW_HEIGHT + FRAME_HEIGHT


def width_only_group(layout, calls, notes):
    # ASK uses explicit row numbers; WMODE changes appearance and close behavior.
    return any(layout.raw[at] == script.Op.ASK or notes.get(at) == STYLE_WIDTH_ONLY for at, _ in calls)


def editable_windows(layout, definitions):
    windows = {}
    for index, refs in layout.references.items():
        addresses = set()
        for ref in refs:
            if ref["opcode"] not in ("mes", "ask"):
                break
            at = 28 + int(ref["script_offset"], 16)
            found, unknown = definitions[at]
            if unknown or not found or any(geometry is None or ordinary_geometry(layout, address) is None
                                           for address, geometry in found):
                break
            addresses.update(address for address, _ in found)
        else:
            if addresses:
                windows[index] = sorted(addresses)
    return windows


def message_extent(layout, index, raw, advances, added, align_quotes):
    tokens = (review.read_string(raw + b"\xff", 0, len(raw) + 1) if raw is not None else
              layout.strings[index] if index < len(layout.strings) else None)
    if tokens is None:
        return None
    quotes = align_quotes and all(ref["opcode"] == "mes" for ref in layout.references[index])
    return encoded_extent(tokens, advances, added, quotes)


def _message_shape(tokens):
    rows, controls = [1], [[]]
    for raw, glyph in tokens:
        if raw == b"\xe7":
            rows[-1] += 1
        elif raw == b"\xe8":
            rows.append(1)
            controls.append([])
        elif not glyph:
            controls[-1].append(raw)
    return rows, controls


def resize_ordinary(layout, texts, advances, added, manual, fixed, label, *, align_quotes=False,
                    line_edits=(), edited=(), requested=None, sizing=None):
    result = {}
    locations = set()
    reported = set()
    dimensions = {}
    verified_reflow = set()
    changed = texts.keys() | set(line_edits) | set(edited)
    address_by_message = {} if requested or sizing is not None else None
    horizontal = {}
    groups, notes = window_usage(layout, include_choices=True, editable=address_by_message,
                                 horizontal=horizontal)

    def measure(index):
        if index not in dimensions:
            dimensions[index] = message_extent(layout, index, texts.get(index), advances, added, align_quotes)
        return dimensions[index]

    for address, calls in groups.items():
        if not any(index in changed for _, index in calls):
            continue
        width_only = width_only_group(layout, calls, notes)
        if any(measure(index) is None for _, index in calls):
            continue
        geometry = ordinary_geometry(layout, address)
        if geometry is None:
            continue
        if not width_only:
            locations.update(at for at, _ in calls)
        width = manual.get(address + 6, geometry[0])
        height = manual.get(address + 8, geometry[1])
        limits = (width, height) if address in fixed else MAX_WINDOW
        margin = REVIEW_MARGIN - BODY_MARGIN if width_only else 0
        sizes = {index: (dimensions[index][0] + margin, dimensions[index][1]) for _, index in calls}
        for index in sorted(sizes.keys() - reported):
            needed_width, needed_height = sizes[index]
            if (needed_width > limits[0] and (address not in horizontal or address in fixed)
                    or needed_height > limits[1]):
                print(f"경고 | {label} #{index}: 대사창에 {needed_width}×{needed_height}px 필요 "
                      f"(한도 {limits[0]}×{limits[1]}px). 기존 크기 설정을 유지합니다.", flush=True)
                reported.add(index)

        # Styled text windows may reflow if every consumer is a plain MES,
        # and the edited text fits without altering the window or its controls.
        if (width_only and address not in fixed
                and all(layout.raw[at] == script.Op.MES for at, _ in calls)
                and all(dimensions[i][0] <= width and dimensions[i][1] <= height for i in sizes)):
            for at, index in calls:
                if notes.get(at) != STYLE_WIDTH_ONLY or index not in line_edits or index not in texts:
                    continue
                raw = texts[index]
                old_rows, old_controls = _message_shape(layout.strings[index])
                new_rows, new_controls = _message_shape(review.read_string(raw + b"\xff", 0, len(raw) + 1))
                if new_controls == old_controls and max(new_rows) <= max(old_rows):
                    verified_reflow.add(at)

        # Legacy per-message overrides stay exact. Guarded batch dimensions are minimums.
        if address in fixed:
            continue
        new_width = max(width, *(size[0] for size in sizes.values()))
        # If review padding cannot fit, still prevent wrapping when the text fits the screen.
        if width_only and MAX_WINDOW[0] < new_width <= MAX_WINDOW[0] + REVIEW_MARGIN - WRAP_MARGIN:
            new_width = MAX_WINDOW[0]
        new_height = height if width_only else max(height, *(size[1] for size in sizes.values()))
        if new_width > max(width, MAX_WINDOW[0]) or new_height > MAX_WINDOW[1]:
            continue
        # FieldDialogSetSize keeps x/y unless it must shift the window back inside the screen.
        if new_width > width:
            result[address + 6] = new_width
        if new_height > height:
            result[address + 8] = new_height

    # A special mode elsewhere using the same slot does not make this literal
    # size special. Only consumers that can reach this size can veto widening.
    # Never use this more permissive pass to change height, position, or text.
    for address, calls in horizontal.items():
        if address in fixed or not any(index in changed for _, index in calls):
            continue
        geometry = ordinary_geometry(layout, address)
        sizes = [measure(index) for _, index in calls]
        if geometry is None or any(size is None for size in sizes):
            continue
        need = max(size[0] for size in sizes) + REVIEW_MARGIN - BODY_MARGIN
        width = result.get(address + 6, manual.get(address + 6, geometry[0]))
        new_width = min(MAX_WINDOW[0], need)
        if new_width > width:
            result[address + 6] = new_width
        for _, index in calls:
            # Report only hard overflow, not a reduced optional right margin.
            if measure(index)[0] - BODY_MARGIN + WRAP_MARGIN > max(width, MAX_WINDOW[0]) and index not in reported:
                print(f"경고 | {label} #{index}: 대사창 가로 한도 {MAX_WINDOW[0]}px까지 넓혀도 "
                      "한 줄에 들어가지 않습니다.", flush=True)
                reported.add(index)

    for index, wanted in (requested or {}).items():
        addresses = address_by_message.get(index)
        if not addresses:
            raise ValueError(f"{label} #{index}: 직접 바꿀 수 있는 창 크기 설정을 찾지 못했습니다.")
        needed = measure(index)
        width = wanted[0]
        if needed is not None:
            padded = needed[0] + REVIEW_MARGIN - BODY_MARGIN
            if padded <= MAX_WINDOW[0]:
                width = max(width, padded)
            else:
                print(f"경고 | {label} #{index}: 오른쪽 여백까지 {padded}px 필요 (한도 304px).", flush=True)
                if padded - REVIEW_MARGIN + WRAP_MARGIN <= MAX_WINDOW[0]:
                    width = MAX_WINDOW[0]
        for address in addresses:
            for offset, value, original in zip((address + 6, address + 8), (width, wanted[1]),
                                                ordinary_geometry(layout, address), strict=True):
                result[offset] = max(value, result.get(offset, manual.get(offset, original)))

    if sizing is not None:
        ordinary = {at for address, calls in groups.items() if address not in fixed
                    and not width_only_group(layout, calls, notes) for at, _ in calls}
        for index, refs in layout.references.items():
            calls = [28 + int(ref["script_offset"], 16) for ref in refs if ref["opcode"] in ("mes", "ask")]
            if not calls or (all(at in ordinary for at in calls) and index not in (requested or {})):
                continue
            geometries = []
            for address in address_by_message.get(index, ()):
                width, height = ordinary_geometry(layout, address)
                geometries.append((result.get(address + 6, manual.get(address + 6, width)),
                                   result.get(address + 8, manual.get(address + 8, height))))
            needed = measure(index)
            if needed is not None:
                needed = (needed[0] + REVIEW_MARGIN - BODY_MARGIN, needed[1])
            sizing[index] = (tuple(sorted(set(geometries))), needed)

    allowed_reflow = locations | verified_reflow
    for index in sorted(line_edits):
        refs = layout.references.get(index, ())
        if not refs or any(ref["opcode"] != "mes" or 28 + int(ref["script_offset"], 16) not in allowed_reflow
                           for ref in refs):
            raise ValueError(f"{label} #{index}: 일반 대사창으로 확인할 수 없어 기존 줄바꿈을 유지해야 합니다.")
    return result
