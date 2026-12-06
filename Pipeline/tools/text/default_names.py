from hashlib import sha256

from common.disc import Disc, image_path
from common.paths import EDITED
from font.name_keyboard import install_name_keyboard
from font.name_menu import install_name_menu_rendering
from text import field_edits, review
from text.ff7tools import ff7text


INPUT = "INIT/기본 이름.json"
MENU_OFFSET = 0x8E34
NAME_SIZE = 12
PARTY_OFFSET = 0x10
PARTY_STRIDE = 0x84
MENU_SHA256 = "5417baddc1c1ecd41adcb543bc943e821806c4b5bb433d5e0fce7be4e60e4c0c"

# Japanese International slot order and the short names used in the official Korean scripts.
NAMES = (
    ("クラウド", "클라우드"), ("バレット", "바레트"), ("ティファ", "티파"),
    ("エアリス", "에어리스"), ("レッド⑬", "레드 XIII"), ("ユフィ", "유피"),
    ("ケット・シー", "캐트시"), ("ヴィンセント", "빈센트"), ("シド", "시드"),
    ("チョコボ", "초코보"),
)

# Keep Cloud's unnamed role and the Kalm Sephiroth slot in the initial party.
INIT = (
    ("元ソルジャー", "전직 솔저"), NAMES[1], NAMES[2], NAMES[3], NAMES[4], NAMES[5],
    ("", ""), ("セフィロス", "세피로스"), NAMES[8],
)


def default_view():
    rows = dict.fromkeys((*NAMES, *INIT))
    return {f"{index:03d}": {"일본어": japanese, "번역문": korean}
            for index, (japanese, korean) in enumerate(row for row in rows if row[0])}


def load(project):
    from text.workspace import read_view

    path = project / "Pipeline" / EDITED / INPUT
    reference = default_view()
    view = read_view(path) if path.is_file() else reference
    if not isinstance(view, dict) or view.keys() != reference.keys():
        raise ValueError(f"{path.name}: 기본 이름 ID를 유지하세요")
    names = {"": ""}
    for key, original in reference.items():
        entry = view[key]
        if not isinstance(entry, dict) or entry.keys() != original.keys() or entry["일본어"] != original["일본어"]:
            raise ValueError(f"{path.name} [{key}]: 일본어와 원문 구조를 유지하세요")
        text = entry["번역문"]
        if (not isinstance(text, str) or not text or text != text.strip() or not text.isprintable()
                or (len(text) > 5 and text != "레드 XIII")):
            raise ValueError(f"{path.name} [{key}]: 기본 이름은 최대 5글자입니다")
        names[entry["일본어"]] = text
    return tuple((japanese, names[japanese]) for japanese, _ in NAMES), tuple(
        (japanese, names[japanese]) for japanese, _ in INIT)


def official_name(text, codes):
    if text in ("레드 XIII", "레드 ⑬"):
        # E6 is the game's existing condensed Latin XIII sprite, shown as ⑬ by FF7Tools.
        return b"".join(codes[char] for char in "레드 ") + b"\xE6"
    return b"".join(codes[char] for char in text)


def patch_slots(base, reference, offset, stride, names, codes):
    if offset + stride * (len(names) - 1) + NAME_SIZE > min(len(base), len(reference)):
        raise ValueError("the default-name table is truncated")
    result = bytearray(base)
    for index, (japanese, korean) in enumerate(names):
        at = offset + stride * index
        original = reference[at:at + NAME_SIZE]
        stock = base[at:at + NAME_SIZE]
        if b"\xFF" not in original or ff7text.decodeKernel(original, japanese=True) != japanese:
            raise ValueError(f"default name #{index}: the Japanese name differs")
        if b"\xFF" not in stock:
            raise ValueError(f"default name #{index}: the Korean name lacks an end marker")
        try:
            encoded = official_name(korean, codes) + b"\xFF"
        except KeyError as exc:
            raise ValueError(f"default name #{index}: no native glyph for {exc.args[0]!r}") from exc
        if len(encoded) > NAME_SIZE:
            raise ValueError(f"default name #{index}: the Korean name does not fit")
        old_end = stock.index(0xFF) + 1
        used = max(old_end, len(encoded))
        if any(value not in (0, 0xFF) for value in stock[old_end:used]):
            raise ValueError(f"default name #{index}: the replacement overlaps non-padding bytes")
        result[at:at + used] = encoded.ljust(used, b"\xFF")
    return bytes(result)


def verify_roman(window, japanese_window):
    if b"\xE6" not in review.identical_glyphs(japanese_window, window):
        raise ValueError("the unchanged native XIII glyph is missing")


def edit_menu(project, number, disc, font):
    source = disc.file("MENU", "NAMEMENU.MNU")[1]
    if sha256(source).hexdigest() != MENU_SHA256:
        raise ValueError(f"Disc {number}: unexpected Korean naming screen")
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        original = Disc(stream)
        reference = original.file("MENU", "NAMEMENU.MNU")[1]
        japanese_window = original.file("INIT", "WINDOW.BIN")[1]
    window = disc.file("INIT", "WINDOW.BIN")[1]
    verify_roman(window, japanese_window)
    codes, _ = field_edits.native_codes(window, japanese_window, font)
    names, _ = load(project)
    renamed = patch_slots(source, reference, MENU_OFFSET, NAME_SIZE, names, codes)
    menu = install_name_menu_rendering(renamed)
    return "MENU", "NAMEMENU.MNU", install_name_keyboard(menu, codes, window, japanese_window)
