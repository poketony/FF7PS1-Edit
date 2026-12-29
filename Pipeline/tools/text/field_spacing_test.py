"""Regression tests for FIELD whitespace, alignment and relocation."""
import gzip
from struct import pack, pack_into, unpack_from
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from common.disc import DATA_SECTOR, FIELD_RELOCATION_START
from common.field import FieldCapacityError
from font import field_runtime
from text import field_edits, line_layout, review


class FieldSpacingTest(unittest.TestCase):
    CODES = {"이": b"i", "기": b"k", "둥": b"d", " ": b"\xe4"}
    READ = {b"i": "이", b"g": "기", b"d": "둥", b"\x3f": " ", b"\xe4": " "}

    def test_inherited_window_guards(self):
        from text import field_layout as fl

        code = bytes(2) + pack("<BBhhhh", 0x50, 0, 8, 8, 90, 41) + bytes((0x40, 0, 0))
        event = SimpleNamespace(scriptBaseAddress=0, scriptCode=code)
        graph = {0: SimpleNamespace(instructions=[2, 12])}
        layout = SimpleNamespace(raw=bytes(28) + code, warning=None, strings=[[(b"x", False)]],
                                 references={0: [{"opcode": "mes", "window": 0, "script_offset": "0xc"}]})
        links = {"TEST.DAT": ((0, (2,), ((12, 0),), True),)}
        with (patch.dict(fl.INHERITED_WINDOWS, links),
              patch.object(fl, "script_graph", return_value=(event, graph)),
              patch.object(fl, "window_definitions", return_value={40: ([], True)}),
              patch.object(fl, "message_extent", return_value=(128, 57))):
            grow = line_layout.grow_for_alignment
            self.assertEqual(grow(layout, {}, {}, {}, set(), "TEST.DAT"), {36: 128, 38: 57})
            self.assertEqual(grow(layout, {}, {}, {}, {0}, "TEST.DAT"), {})
            self.assertEqual(grow(layout, {}, {}, {}, set(), "OTHER.DAT"), {})
            layout.strings[0] = [(b"\xfe\xe0", False)]
            self.assertEqual(grow(layout, {}, {}, {}, set(), "TEST.DAT"), {})
            layout.raw = layout.raw[:-1] + bytes([1])
            with self.assertRaises(ValueError):
                grow(layout, {}, {}, {}, set(), "TEST.DAT")

    def encode(self, previous, wanted, *, line_reflow=False):
        tokens = review.read_string(previous + b"\xff", 0, len(previous) + 1)
        return field_edits.replace_runs(tokens, {0: wanted}, self.CODES, "test", self.READ,
                                        [slice(0, len(tokens))], line_reflow=line_reflow)

    def test_reset_size_is_audit_only_and_menu_still_stops_tracing(self):
        from text import field_layout

        ref = {"opcode": "mes", "script_offset": "0x0004", "window": 0}
        layout = SimpleNamespace(references={0: [ref]})
        block = SimpleNamespace(instructions=[0, 2, 4], succ=set())
        event = SimpleNamespace(scriptBaseAddress=0, scriptEntryAddresses={0},
                                scriptCode=bytes.fromhex("53 00 4A 01 40 00 00"))

        def trace(audit):
            return field_layout.window_definitions(layout, event, {0: block}, audit=audit)[32]

        self.assertEqual(trace(True), ([(28, (8, 149, 304, 73))], False))
        self.assertEqual(trace(False), ([], True))
        event.scriptCode = bytes.fromhex("53 00 49 00 00 00 40 00 00")
        block.instructions = [0, 2, 6]
        ref["script_offset"] = "0x0006"
        self.assertEqual(field_layout.window_definitions(layout, event, {0: block}, audit=True)[34], ([], True))

    def test_nested_request_can_veto_window_trace(self):
        from text.field_layout import request_preserves_slot
        event = SimpleNamespace(scriptCode=bytes.fromhex("02 00 41 03 00 02 53 01"),
                                actorScripts=[[0, 3, 6]])
        graph = {i: SimpleNamespace(instructions=[i], succ=set()) for i in (3, 6)}
        self.assertTrue(request_preserves_slot(event, graph, 0, 0))
        self.assertFalse(request_preserves_slot(event, graph, 0, 1))
        del graph[6]
        self.assertFalse(request_preserves_slot(event, graph, 0, 0))

    def test_numeric_replacements_use_native_u16_limits(self):
        from text.field_layout import BODY_MARGIN, encoded_extent
        widths = {bytes([i]): 9 for i in range(0x33, 0x3D)}
        widths[b"\x00"] = 12
        for code, width in ((b"\xfe\xde", 45), (b"\xfe\xe1", 60), (b"\xfe\xdf", 52)):
            self.assertEqual(encoded_extent([(code, False)], widths, {}, False)[0], width + BODY_MARGIN)

    def test_inherited_bound_includes_default_and_row_command(self):
        from text.coverage import slot_bounds
        event = SimpleNamespace(scriptCode=pack("<BBhhhhBBB", 0x50, 0, 8, 8, 129, 89, 0x55, 0, 2))
        bounds = slot_bounds(event, {0: SimpleNamespace(instructions=[0, 10])})
        self.assertEqual(bounds[0], (129, 41))
        self.assertEqual(bounds[1], (304, 73))

    def test_old_indent_does_not_move_inside_the_sentence(self):
        self.assertEqual(self.encode(b"\x3fgd", " 이 기둥"), b"\xe4i\xe4gd")

    def test_typed_space_count_is_preserved(self):
        self.assertEqual(self.encode(b"i\x3f\x3fgd", "이  기둥"), b"i\xe4\xe4gd")
        self.assertEqual(self.encode(b"i\x3fgd", "이기둥"), b"igd")

    def test_explicit_line_break_is_preserved(self):
        self.assertEqual(self.encode(b"i\xe7\x3fgd", "이\n 기둥", line_reflow=True), b"i\xe7\xe4gd")


    def test_choice_width_is_kept_only_at_the_start_of_selectable_rows(self):
        old = b"\x3fi\xe7\x3f\x3fgi\x3fi\xe7\x3fi"
        original = review.read_string(old + b"\xff", 0, len(old) + 1)
        revised = b"\xe4i\xe7\xe4\xe4gi\xe4i\xe7\xe4i"
        self.assertEqual(field_edits.preserve_choice_indents(original, revised, {1}),
                         b"\xe4i\xe7\x3f\x3fgi\xe4i\xe7\xe4i")


class QuoteContinuationTest(unittest.TestCase):
    def locations(self, body, add_missing=True):
        raw = b"\xDDa\xE7" + body + b"\xE7\xE4b\xDE\xFF"
        return list(line_layout.continuation_spaces(
            review.read_string(raw, 0, len(raw)), add_missing=add_missing))

    def test_name_and_plain_lines_get_the_same_indent(self):
        for name in range(0xEA, 0xF6):
            with self.subTest(name=hex(name)):
                self.assertEqual(self.locations(b"\xE4" + bytes([name]) + b"a"), [(3, True), (7, True)])
                self.assertEqual(self.locations(b"\x3F" + bytes([name]) + b"a"), [(7, True)])
                self.assertEqual(self.locations(bytes([name]) + b"a"), [(3, False), (6, True)])

    def test_other_visible_controls_are_not_confused_with_formats(self):
        for code in (b"\xF6", b"\xF9", b"\xFE\xDE", b"\xFE\xDF", b"\xFE\xE1", b"\xFE\xE2\x00\x00\x02\x00"):
            with self.subTest(code=code.hex()):
                self.assertEqual(self.locations(b"\xE4" + code + b"a")[0], (3, True))
        for code in (b"\xFE\xE2\x00\x00\x00\x00", b"\xE8"):
            with self.subTest(code=code.hex()):
                self.assertFalse(any(at == 3 for at, _ in self.locations(b"\xE4" + code + b"a")))

    def test_color_and_wait_do_not_hide_an_existing_indent(self):
        self.assertEqual(self.locations(b"\xE4\xFE\xDD\x1E\x00a"), [(3, True), (7, True)])
        self.assertEqual(self.locations(b"\xFE\xD3\xE4\xEAa"), [(4, True), (8, True)])
        self.assertEqual(self.locations(b"\xFE\xDB\xFE\xE1a"), [(7, True)])
        self.assertEqual(self.locations(b"\xE4\xFE\xE0a"), [(7, True)])
        self.assertEqual(self.locations(b"\xFE\xD3\x3F\xEAa"), [(8, True)])

    def test_alignment_measurement_reserves_the_same_indent_for_a_name(self):
        from text.field_layout import encoded_extent
        raw = b"\xDDa\xE7\xE4\xEAa\xDE\xFF"
        tokens = review.read_string(raw, 0, len(raw))
        advances = {b"\xDD": 8, b"a": 12, b"\xE4": 4, b"\x3F": 8, b"\xDE": 8}
        normal = encoded_extent(tokens, advances, {}, False)
        aligned = encoded_extent(tokens, advances, {}, True)
        self.assertEqual(aligned, (normal[0] + 4, normal[1]))

    def test_alignment_can_grow_only_a_proven_unlocked_window(self):
        from text import field_layout
        raw = b"\xDDa\xE7\xE4abc\xDE"
        tokens = review.read_string(raw + b"\xff", 0, len(raw) + 1)
        layout = SimpleNamespace(warning=None, strings=[tokens], references={0: [{"opcode": "mes"}]})
        w = {key: 12 for key in (b"a", b"b", b"c", b"\xDD", b"\xDE")}
        w.update({b"\xE4": 4, b"\x3F": 8})
        edits = {0: raw.replace(b"\xE4", b"\x3F")}

        def group(layout, *, horizontal, linked=None):
            horizontal[10] = [(22, 0)]

        with patch.object(field_layout, "ordinary_geometry", return_value=(64, 41)), \
                patch.object(field_layout, "window_usage", side_effect=group):
            self.assertEqual(line_layout.grow_for_alignment(layout, edits, w, {}, set()), {16: 67})
            self.assertEqual(line_layout.grow_for_alignment(layout, edits, w, {}, {0}), {})
            layout.references[0][0]["opcode"] = "ask"
            layout.strings[0] = review.read_string(edits[0] + bytes([255]), 0, len(edits[0]) + 1)
            self.assertEqual(line_layout.grow_for_alignment(layout, {}, w, {}, set()), {16: 67})
            self.assertEqual(line_layout.grow_for_alignment(layout, {}, w, {}, {0}), {})

    def test_choice_prompt_changes_only_unselectable_in_bounds_rows(self):
        raw = b"\xDDa\xE7\xE4\xEAa\xE7\xE4b\xDE\xFF"
        tokens = review.read_string(raw, 0, len(raw))
        script = bytearray(42)
        script[28:35] = bytes((0x48, 0, 0, 3, 2, 2, 0))
        layout = SimpleNamespace(raw=script)
        refs = [{"opcode": "ask", "script_offset": "0x00"}]
        positions = dict(line_layout.continuation_spaces(tokens, add_missing=False))
        args = (layout, 3, tokens, refs, positions, {b"\xDD": 8, b"a": 12, b"b": 12,
                b"\xE4": 4, b"\x3F": 8, b"\xDE": 8})
        self.assertEqual(line_layout.choice_prompt_positions(*args, {28: (160, 57)}, {}), {3: True})
        self.assertEqual(line_layout.choice_prompt_positions(*args, {28: (113, 57)}, {}), {})
        self.assertEqual(line_layout.choice_prompt_positions(*args, {}, {}), {})
        self.assertEqual(line_layout.choice_prompt_positions(*args, {28: (160, 57)}, {b"a": "가"}), {})

    def test_choice_and_fixed_width_messages_are_unchanged(self):
        raw = b"\xDDa\xE7\xE4\xEAa\xDE\xFF"
        tokens = review.read_string(raw, 0, len(raw))
        layout = SimpleNamespace(raw=bytearray(raw), spans=[slice(0, len(raw) - 1)],
                                 strings=[tokens], references={0: [{"opcode": "ask"}]})
        self.assertEqual(line_layout.align_strings(layout, "choice"), (bytearray(raw), 0))
        fixed = b"\xDDa\xE7\xE4\xEAa\xFE\xE9\xDE\xFF"
        self.assertFalse(list(line_layout.continuation_spaces(
            review.read_string(fixed, 0, len(fixed)), add_missing=True)))


class AlignmentCapacityTest(unittest.TestCase):
    def test_only_relocation_caller_accepts_alignment_overflow(self):
        stock = pack("<I", 1).ljust(DATA_SECTOR - 12, b"\0")
        stored = stock + bytes(2)
        draft = SimpleNamespace(raw=b"before", references={0: []})
        aligned = SimpleNamespace(raw=b"indent", references=draft.references)
        with (patch.object(review, "read_field", side_effect=[draft, draft, aligned]),
              patch.object(line_layout, "align_strings", return_value=(aligned.raw, 1)),
              patch.object(line_layout.lzss, "patch_literals_and_references", return_value=None),
              patch.object(line_layout.lzss, "compress", return_value=bytes(DATA_SECTOR + 20)),
              patch.object(line_layout.lzss, "compress_compact", return_value=bytes(DATA_SECTOR + 2))):
            with self.assertRaises(FieldCapacityError):
                line_layout.align_field("A.DAT", stored, stock, {}, True)
            result = line_layout.align_field("A.DAT", stored, stock, {}, True, allow_relocation=True)
        self.assertEqual(len(result), DATA_SECTOR + 6)

    def test_published_width_uses_embedded_metrics_without_character_lookup(self):
        slot = bytes((0xFE, field_runtime.SLOTS[0]))
        native = {slot: 12}
        for magic, width, expected in ((b"KFG3", 0, 12), (b"KFG4", 0x29, 10)):
            raw = magic + pack("<IBB2x", 1, 0, width) + bytes(field_runtime.GLYPH_BYTES)
            self.assertEqual(field_runtime.field_font(raw, {}, native)[1][slot], expected)
            self.assertEqual(field_runtime.read_field_glyphs(raw, {}), {slot: None})
        self.assertEqual(native[slot], 12)

    def test_combined_dat_and_mim_updates_pack_once(self):
        at = field_runtime.FIELD_FILES + 24
        raw = bytearray(field_runtime.FIELD_FILES + field_runtime.FIELD_COUNT * 24)
        pack_into("<4I", raw, at, 100, 15, 200, 20)
        source = bytes(8) + gzip.compress(raw) + bytes(32)
        with patch.object(field_runtime, "pack_overlay", side_effect=lambda data, **_: gzip.compress(data)) as packer:
            result = field_runtime.patch_overlay(source, changes=[(100, 15, 16)], backgrounds=[(200, 20, 30)])
            self.assertEqual(unpack_from("<4I", gzip.decompress(result[8:]), at), (100, 16, 200, 30))
            self.assertEqual(len(result), len(source))
            packer.assert_called_once()
            with self.assertRaisesRegex(ValueError, "MIM entry"):
                field_runtime.patch_overlay(source, backgrounds=[(200, 20, DATA_SECTOR + 1)])

    def test_relocation_accepts_previously_resized_loader_row(self):
        at = field_runtime.FIELD_FILES + 24
        table = bytearray(field_runtime.FIELD_FILES + field_runtime.FIELD_COUNT * 24)
        lba, original, final = 100, DATA_SECTOR - 12, DATA_SECTOR + 6
        moved_to = FIELD_RELOCATION_START
        update = (lba, original, moved_to, final)

        def overlay(current):
            pack_into("<II", table, at, lba, current)
            return bytes(8) + gzip.compress(table) + bytes(32)

        with patch.object(field_runtime, "pack_overlay", side_effect=lambda raw, **_: gzip.compress(raw)):
            result = field_runtime.patch_overlay(overlay(original + 2), relocations=[update])
            self.assertEqual(unpack_from("<II", gzip.decompress(result[8:]), at), (moved_to, final))
            with self.assertRaisesRegex(ValueError, "could not safely update"):
                field_runtime.patch_overlay(overlay(DATA_SECTOR + 1), relocations=[update])


if __name__ == "__main__":
    unittest.main()
