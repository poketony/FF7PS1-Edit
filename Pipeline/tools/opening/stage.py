from hashlib import sha256

from common.field import edit_text, field_text


CREDITS = {
    1: ("db", "5003140019001801ac0040031d",
        "3827a1233312c15978c91e2741c49f58b9a9b339f4dad6aa6ee79597aa67a646"),
    2: ("ce", "500314001e001801a00040031d",
        "1afe3b049bfb36bd8cd5f1489aca0c6ac58d6168be26ea6872a9b338410b32aa"),
}
NAME = "MD1STIN.DAT"
START = 28 + 0x3D4
STOCK_SCRIPT = bytes.fromhex("f835da000000c8007000000000000000000103c3f9da")


def verify_reference(data):
    field, _ = field_text(data)
    if field[START - 1] != 0xCE or field[START:START + len(STOCK_SCRIPT)] != STOCK_SCRIPT:
        raise ValueError("the Japanese opening does not match the expected International script")


def verify_output(data):
    field, slots = field_text(data)
    target = START + 1 + field[START + 1]
    if (field[START] != 0x10 or field[target:target + len(STOCK_SCRIPT)] != STOCK_SCRIPT
            or field[slots[29]]):
        raise ValueError("opening no longer skips the credits and reaches the original movie")


def apply(data, disc_no):
    field, slots = field_text(data)
    branch, sequence, digest = CREDITS[min(disc_no, 2)]
    sequence = bytes.fromhex(sequence)
    end = START + len(sequence)
    if (field[START - 1:end + 2] != bytes.fromhex(branch) + sequence + b"\xf8\x35"
            or sha256(field[slots[29]]).hexdigest() != digest):
        raise ValueError(f"Disc {disc_no}: unexpected credits script")
    field[START:end] = bytes((0x10, len(sequence) - 1)).ljust(len(sequence), b"\x5f")
    result = edit_text(data, field, slots, {29: b""}, NAME)
    verify_output(result)
    return result
