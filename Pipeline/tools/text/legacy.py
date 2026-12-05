from common.field import edit_text, field_text


INTEREST = {
    1: "eae7dd2dfcb64b7be46cfabafb98e4fcb562e430093ee73f09fc1376e4906ce4fa3f2859e4fbc6066c3227de",
    2: "eae7dd2dfcb64b7be48efaba6e31e4fcb562e480093ee73f09fc1376e48ee4908ee4fa3f285ce4fbc6068e3227de",
}
# CLOUD, then "너희들 이름엔 관심 없다. / 임무가 끝나면 남이다." with the field's line controls.
INTEREST_KR = bytes.fromhex("eae7dd2dfcb64be46cfabafb98e421fb73e430793ee73ffbc18013e4fa3f2859e42a6c793ede")
CORNEO_LINES = {
    # Remake 080-SLU5B, the same bedroom confrontation and speakers.
    17: ("eae7ddd2d2fbc9a89a9bde", "eae7ddfbc9a8e4400c79de"),
    28: ("ece7ddd2d2167ae40bfa3d9a1d09de", "ece7dd0bfa3de4400c79de"),
}


def apply(data, disc_no, name):
    variant = min(disc_no, 2)
    field, slots = field_text(data)
    expected = [bytes(field[slot]) for slot in slots]
    bindings = {}

    if name == "MD1_1.DAT":
        if expected[38] != bytes.fromhex(INTEREST[variant]):
            raise ValueError(f"Disc {disc_no}: unexpected Cloud dialogue")
        bindings[38] = INTEREST_KR
        old, new = bytes.fromhex("fb5bfbd8"), bytes.fromhex("fb5b94")
        for index in (31, 32, 33, 34, 41):
            if expected[index].count(old) != (2 if index == 31 else 1):
                raise ValueError(f"Disc {disc_no}: unexpected SOLDIER wording in text {index}")
            bindings[index] = expected[index].replace(old, new)
    elif name == "NRTHMK.DAT":
        old, new = bytes.fromhex("fb325ce4a51d9b"), bytes.fromhex("fb32e45ca51d9b")
        if disc_no != 1 or expected[44].count(old) != 1:
            raise ValueError(f"Disc {disc_no}: unexpected Wedge dialogue")
        bindings[44] = expected[44].replace(old, new)
    elif name == "COLNE_6.DAT":
        for index, (old, new) in CORNEO_LINES.items():
            if expected[index] != bytes.fromhex(old):
                raise ValueError(f"Disc {disc_no}: unexpected Corneo dialogue in text {index}")
            bindings[index] = bytes.fromhex(new)
    elif name == "MDS7PLR2.DAT":
        # 機械塔 is the maintenance tower attached to the plate pillar.
        if expected[0] != bytes.fromhex("3afc05fc06fba4fba5fbc8"):
            raise ValueError(f"Disc {disc_no}: unexpected Japanese tower label")
        bindings[0] = bytes.fromhex("3ab113e471fa17fc59")
    else:
        raise ValueError(f"unexpected field {name}")

    return edit_text(data, field, slots, bindings, name)
