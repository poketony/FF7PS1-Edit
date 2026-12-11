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

    def encode(self, previous, wanted, *, line_reflow=False):
        tokens = review.read_string(previous + b"\xff", 0, len(previous) + 1)
        return field_edits.replace_runs(tokens, {0: wanted}, self.CODES, "test", self.READ,
                                        [slice(0, len(tokens))], line_reflow=line_reflow)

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

        def group(layout, *, horizontal):
            horizontal[10] = [(22, 0)]

        with patch.object(field_layout, "ordinary_geometry", return_value=(64, 41)), \
                patch.object(field_layout, "window_usage", side_effect=group):
            self.assertEqual(line_layout.grow_for_alignment(layout, edits, w, {}, set()), {16: 67})
            self.assertEqual(line_layout.grow_for_alignment(layout, edits, w, {}, {0}), {})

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
              patch.object(field_runtime, "read_field_glyphs", return_value={}),
              patch.object(line_layout, "align_strings", return_value=(aligned.raw, 1)),
              patch.object(line_layout.lzss, "patch_literals_and_references", return_value=None),
              patch.object(line_layout.lzss, "compress", return_value=bytes(DATA_SECTOR + 20)),
              patch.object(line_layout.lzss, "compress_compact", return_value=bytes(DATA_SECTOR + 2))):
            with self.assertRaises(FieldCapacityError):
                line_layout.align_field("A.DAT", stored, stock, {}, True)
            result = line_layout.align_field("A.DAT", stored, stock, {}, True, allow_relocation=True)
        self.assertEqual(len(result), DATA_SECTOR + 6)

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
            result = field_runtime.update_dat_lengths(overlay(original + 2), [], [update])
            self.assertEqual(unpack_from("<II", gzip.decompress(result[8:]), at), (moved_to, final))
            with self.assertRaisesRegex(ValueError, "could not safely update"):
                field_runtime.update_dat_lengths(overlay(DATA_SECTOR + 1), [], [update])


if __name__ == "__main__":
    unittest.main()
