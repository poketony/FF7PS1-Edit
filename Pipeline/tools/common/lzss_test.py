"""Byte-for-byte regression fixtures captured from the original FF7 compressor."""
from hashlib import sha256, shake_256
from unittest import TestCase, main

from common import lzss


CASES = (
    ("empty", b""),
    ("zero-prefill", bytes(129)),
    ("overlap", b"Aba" * 51 + b"Abc" * 43),
    ("window", b"abcdefghi" + b"z" * 4086 + b"abcdefghi" + b"y" * 4087 + b"abcdefghi"),
    ("mixed", shake_256(b"deterministic FF7 LZSS test").digest(6900) + b"foo bar " * 77 + bytes(77)),
)

GOLDEN = (
    ('empty', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'),
    ('zero-prefill', '37dd39d01d79da14719185eee0a3944bbefbfd317596f40b587e296aacf6c1f8', '37dd39d01d79da14719185eee0a3944bbefbfd317596f40b587e296aacf6c1f8'),
    ('overlap', 'f3d7052b9c36de2d8e9445ea6a42fa6ba272492bee8420052318ec60cbb11a78', 'f3d7052b9c36de2d8e9445ea6a42fa6ba272492bee8420052318ec60cbb11a78'),
    ('window', 'fab06c54e6791033199e14187c39184cf5246936d7958222eabe19542e59a30b', 'fab06c54e6791033199e14187c39184cf5246936d7958222eabe19542e59a30b'),
    ('mixed', '47b25bd6ab0b46d441572564c7a383d60a4aea58b0a7f74746741fae107af5e0', '47b25bd6ab0b46d441572564c7a383d60a4aea58b0a7f74746741fae107af5e0'),
)


class LZSSTest(TestCase):
    def test_greedy_and_compact_streams_are_unchanged(self):
        for (name, raw), (expected_name, greedy, compact) in zip(CASES, GOLDEN, strict=True):
            self.assertEqual(name, expected_name)
            for compress, expected in ((lzss.compress, greedy), (lzss.compress_compact, compact)):
                with self.subTest(case=name, compressor=compress.__name__):
                    packed = compress(raw)
                    self.assertEqual(sha256(packed).hexdigest(), expected)
                    self.assertEqual(lzss.decompress(packed), raw)
                    self.assertEqual(compress(bytearray(raw)), packed)

    def test_current_window_slot_is_excluded(self):
        raw = b"xyz" + b"a" * (lzss.WSIZE - 3) + b"xyz"
        padded = bytes(lzss.MAX_REF_LEN) + raw
        self.assertEqual(lzss._match(padded, lzss.MAX_REF_LEN + lzss.WSIZE), (0, 0))


if __name__ == "__main__":
    main()
