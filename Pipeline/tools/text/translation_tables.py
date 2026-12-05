"""Read the supplied editor tables losslessly; this is not a game decoder.

The files are CP949 hex=value tables. Empty values and editor placeholders are
preserved. Font context and engine controls must be checked by the caller.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re


@dataclass(frozen=True)
class Table:
    path: Path
    entries: dict
    lines: dict
    sha256: str

    def summary(self):
        banks = Counter("base" if len(raw) == 1 else f"{raw[0]:02X}" for raw in self.entries)
        aliases = defaultdict(list)
        for raw, text in self.entries.items():
            aliases[text].append(raw.hex().upper())
        return {"file": self.path.name, "encoding": "cp949", "sha256": self.sha256,
                "entries": len(self.entries), "banks": dict(banks),
                "empty_entries": [raw.hex().upper() for raw, text in self.entries.items() if not text],
                "repeated_values": {text: values for text, values in aliases.items() if len(values) > 1}}


def read_table(path):
    path = Path(path)
    raw = path.read_bytes()
    entries, lines = {}, {}
    for number, line in enumerate(raw.decode("cp949").splitlines(), 1):
        if not line:
            continue
        key, separator, value = line.partition("=")
        if not separator or not re.fullmatch(r"(?:[0-9a-fA-F]{2}){1,2}", key):
            raise ValueError(f"{path.name}:{number}: expected one/two-byte hex=value")
        code = bytes.fromhex(key)
        if code in entries:
            raise ValueError(f"{path.name}:{number}: duplicate byte code")
        entries[code], lines[code] = value, number
    if not entries:
        raise ValueError(f"{path.name}: empty translation table")
    return Table(path, entries, lines, sha256(raw).hexdigest())
